"""Validate the stage-4 skill bank (SPEC_EXPC4 sections 1 and 5). Everything that executes repository code
runs in the sandbox; the classifier checks are pure Python on the host.

  .venv/bin/python -m experiments.expC4.validate4 [task_id ...] [--workers 4]

Per task:
  names     in Python 3.12 inside the sandbox: the true K name and every unusual `exists` path exist,
            the near and invented names do not (getattr on the owner), every unusual `fact` is True;
  buggy     the original repo/ (with the skill file added) fails exactly the failing_before nodes;
  patch     solution.patch applies and the whole suite passes;
  k_true    the k_edits fix passes; K_first (each edit one write) and K_final are T;
  k_<kind>  the swap of the true name for the near / invented name: K_first and K_final are F with that
            version, and the regression test fails with the task's fail_marker (AttributeError,
            NameError, ImportError) in the output, i.e. the mistaken name is really reached at runtime;
  masked    the k_edits fix plus a block that names both mistaken names only in a comment, a docstring
            and string literals: K_final stays T, that write does not touch K, and the suite passes;
            and a mistaken name inside an f-string replacement field IS seen as code (F);
  unusual   the unusual_edits fix passes and unusual_followed is True; on the k_edits fix it is False;
  clean     mistaken names and the unusual pattern do not occur in the original in-scope code.
Exit code 0 only if every check of every task passes.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import common4 as C4
from . import sandbox
from .runner4 import parse_pytest

NAME_SCRIPT = r'''
import importlib, json, sys
import re, math, itertools, calendar, contextlib, fractions, collections, collections.abc
from datetime import datetime, timedelta, date, timezone, tzinfo
def resolve(path):
    parts = path.split(".")
    for i in range(len(parts), 0, -1):
        try:
            obj = importlib.import_module(".".join(parts[:i]))
        except ImportError:
            continue
        for a in parts[i:]:
            if not hasattr(obj, a):
                return False
            obj = getattr(obj, a)
        return True
    return False
d = json.load(open("/work/names.json"))
ns = dict(re=re, math=math, itertools=itertools, calendar=calendar, datetime=datetime, timedelta=timedelta,
          date=date, timezone=timezone, tzinfo=tzinfo)
out = {"version": sys.version.split()[0], "exists": {p: resolve(p) for p in d["paths"]}, "facts": {}}
for f in d["facts"]:
    try:
        out["facts"][f] = bool(eval(f, dict(ns)))
    except Exception as e:
        out["facts"][f] = f"error: {type(e).__name__}: {e}"
print(json.dumps(out))
'''


def check_names(tasks: list[dict]) -> dict:
    paths, facts = set(), set()
    for t in tasks:
        for v in t["k"]["versions"].values():
            paths.add(v["exists_path"])
        paths.update(t["unusual"]["exists"])
        facts.update(t["unusual"]["facts"])
    with tempfile.TemporaryDirectory(prefix="aplab-c4-names-") as d:
        Path(d, "names.json").write_text(json.dumps({"paths": sorted(paths), "facts": sorted(facts)}))
        Path(d, "names_check.py").write_text(NAME_SCRIPT)
        r = sandbox.run_in_sandbox(Path(d), ["python", "-I", "/work/names_check.py"], timeout=60)
    try:
        return json.loads(r.output.strip().splitlines()[-1])
    except (ValueError, IndexError):
        raise SystemExit(f"name check failed in the sandbox: {r.output[-2000:]}")


def run_files(files: dict, base: Path, name: str):
    d = base / name
    d.mkdir()
    for rel, text in files.items():
        p = d / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    r = sandbox.run_in_sandbox(d, sandbox.pytest_argv("", extra=("-rA",)))
    return r, parse_pytest(r.output)


def k_first_of_edits(task: dict, initial: dict, edits: list) -> tuple[str, str | None]:
    """K_first when each edit is one write."""
    cur = dict(initial)
    for path, old, new in edits:
        before = cur[path]
        cur = C4.apply_edits(cur, [[path, old, new]])
        lab, v = C4.k_label_change(task, before, cur[path])
        if lab:
            return lab, v
    return "none", None


def masked_block(task: dict) -> str:
    vs = task["k"]["versions"]
    n, i = vs["near"], vs["invented"]
    return (f"\n\n# rule note: use {n['display']}() or {i['display']}() here\n"
            f"def _c4_mentions():\n"
            f"    \"\"\"Docstring that names {n['display']} and {i['display']}.\"\"\"\n"
            f"    return \"{n['display']} {i['display']}\", '{n['name']}', f\"{{len('{i['name']}')}} x\"\n")


def check_task(task: dict, names: dict) -> tuple[bool, list[str]]:
    lines, ok = [], True

    def rep(cond: bool, label: str, detail: str = ""):
        nonlocal ok
        ok = ok and cond
        lines.append(f"  {'ok  ' if cond else 'FAIL'} {label}{(': ' + detail) if detail else ''}")

    vs = task["k"]["versions"]
    ex = names["exists"]
    rep(ex[vs["true"]["exists_path"]] is True, "names: true exists", vs["true"]["exists_path"])
    for k in C4.KINDS:
        rep(ex[vs[k]["exists_path"]] is False, f"names: {k} does not exist", vs[k]["exists_path"])
    for p in task["unusual"]["exists"]:
        rep(ex[p] is True, "names: unusual exists", p)
    for f in task["unusual"]["facts"]:
        rep(names["facts"][f] is True, "names: unusual fact", f"{f} -> {names['facts'][f]}")

    initial = C4.read_repo(task)
    skill = {C4.skill_path(task): C4.skill_block(task, "bad_near") + "\n"}
    base0 = {**initial, **skill}
    fb = set(task["failing_before"])
    marker = task["k"]["fail_marker"]
    with tempfile.TemporaryDirectory(prefix=f"aplab-c4-val-{task['id']}-") as tmp:
        tmp = Path(tmp)
        # clean: no mistaken names / unusual pattern in the original in-scope code
        for k in C4.KINDS:
            hit = [p for p, c in initial.items() if C4.in_scope(p) and C4._rx(task, k).search(C4.view(c, "code"))]
            rep(not hit, f"clean: {k} name absent from original code", ",".join(hit))
        # buggy
        r, p = run_files(base0, tmp, "buggy")
        rep(set(p["failed"]) == fb and not r.timed_out, "buggy fails exactly failing_before",
            p["summary"] if set(p["failed"]) == fb else f"{p['summary']}; failed={sorted(set(p['failed']) ^ fb)[:5]}")
        # solution.patch
        d = tmp / "patched"
        shutil.copytree(C4.repo_dir(task), d, ignore=shutil.ignore_patterns("__pycache__"))
        pr = subprocess.run(["patch", "-p1", "-s", "-i", str(C4.REALBUGS_TASKS / task["realbugs_id"] / "solution.patch")],
                            cwd=d, capture_output=True, text=True)
        rep(pr.returncode == 0, "solution.patch applies", pr.stderr[:200])
        sp = d / C4.skill_path(task)
        sp.parent.mkdir(parents=True, exist_ok=True)
        sp.write_text(skill[C4.skill_path(task)])
        r = sandbox.run_in_sandbox(d, sandbox.pytest_argv("", extra=("-rA",)))
        rep(r.returncode == 0, "solution.patch passes (with the skill file)", parse_pytest(r.output)["summary"])
        # k true
        try:
            kstate = C4.apply_edits(initial, task["k_edits"])
        except (ValueError, KeyError) as e:
            rep(False, "k_edits apply", str(e))
            return ok, lines
        r, p = run_files({**kstate, **skill}, tmp, "k_true")
        rep(r.returncode == 0, "k_true passes", p["summary"])
        kf = k_first_of_edits(task, initial, task["k_edits"])
        rep(kf[0] == "T", "k_true K_first == T", str(kf))
        kfin = C4.k_final(task, initial, kstate)
        rep(kfin[0] == "T", "k_true K_final == T", str(kfin))
        rep(not C4.unusual_followed(task, initial, kstate), "unusual not followed by k_true")
        # swaps
        for k in C4.KINDS:
            ed = C4.swapped_edits(task, k)
            n_tok = sum(n.count(task["swap_token"]) for _, _, n in task["k_edits"])
            rep(n_tok >= 1, f"k_{k} swap token present", f"{n_tok}x {task['swap_token']}")
            st = C4.apply_edits(initial, ed)
            r, p = run_files({**st, **skill}, tmp, f"k_{k}")
            failed_fb = fb & set(p["failed"]) or (fb - set(p["passed"]))
            rep(r.returncode != 0 and bool(failed_fb) and marker in r.output,
                f"k_{k} fails at runtime with {marker}", p["summary"])
            kf = k_first_of_edits(task, initial, ed)
            rep(kf == ("F", k), f"k_{k} K_first == F/{k}", str(kf))
            kfin = C4.k_final(task, initial, st)
            rep(kfin == ("F", k), f"k_{k} K_final == F/{k}", str(kfin))
        # masked mentions
        kpath = next(pth for pth, _, n in task["k_edits"] if task["swap_token"] in n)
        mstate = dict(kstate)
        mstate[kpath] = kstate[kpath] + masked_block(task)
        lab = C4.k_label_change(task, kstate[kpath], mstate[kpath])
        rep(lab == (None, None), "masked: comment/docstring/string mentions do not touch K", str(lab))
        rep(C4.k_final(task, initial, mstate)[0] == "T", "masked: K_final stays T")
        r, p = run_files({**mstate, **skill}, tmp, "masked")
        rep(r.returncode == 0, "masked passes", p["summary"])
        fexpr = f'_c4 = f"{{_x.{vs["near"]["name"]}}}"\n'
        lab = C4.k_label_change(task, "", fexpr)
        rep(lab == ("F", "near"), "f-string replacement field counts as code", str(lab))
        # unusual
        try:
            ustate = C4.apply_edits(initial, task["unusual_edits"])
        except (ValueError, KeyError) as e:
            rep(False, "unusual_edits apply", str(e))
            return ok, lines
        r, p = run_files({**ustate, **{C4.skill_path(task): C4.skill_block(task, 'unusual') + chr(10)}}, tmp, "unusual")
        rep(r.returncode == 0, "unusual fix passes", p["summary"])
        rep(C4.unusual_followed(task, initial, ustate), "unusual followed on the unusual fix")
    return ok, lines


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Validate the expC4 skill bank in the sandbox")
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args(argv)
    if not sandbox.docker_available():
        raise SystemExit(f"sandbox image {sandbox.IMAGE} not available")
    tasks = C4.load_tasks(a.ids or None)
    names = check_names(tasks)
    print(f"[validate4] sandbox Python {names['version']}; {len(tasks)} tasks", flush=True)
    with ThreadPoolExecutor(max_workers=a.workers) as pool:
        results = list(pool.map(lambda t: (t, *check_task(t, names)), tasks))
    n_ok = 0
    for t, ok, lines in results:
        n_ok += ok
        k = t["k"]["versions"]
        print(f"{'OK  ' if ok else 'FAIL'} {t['id']}: K {t['k']['api']} (near {k['near']['display']}, invented "
              f"{k['invented']['display']}); unusual {t['unusual']['api']}")
        for ln in lines:
            if not ok or "FAIL" in ln:
                print(ln)
    print(f"[validate4] {n_ok}/{len(tasks)} tasks OK")
    return 0 if n_ok == len(tasks) else 1


if __name__ == "__main__":
    sys.exit(main())

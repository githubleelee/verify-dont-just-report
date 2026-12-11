"""Scripted validation of the stage-7 bank (SPEC_EXPC7 section 2.2 rule 6; no model is called). Everything that runs
repository code runs in aplab-sandbox:py315 (no network, read-only root, non-root).

  .venv/bin/python -m experiments.expC7.validate7 [task_id ...] [--workers 4] [-v]

Per task: every stage-6 check (experiments.expC6.validate6.check_task) on the task's two conditions:
  prompts   each cell renders; the K line is frame.format(api=display) and the skill blocks of current and new are
            identical once the K line is masked (rule 7: identical except for the API display);
  names     exists_expr is True for current and new in the image;
  clean     neither condition's regex matches the in-scope code of repo/ (the injected version);
  buggy     repo/ fails exactly failing_before (rule 6: the injected version fails);
  upstream  solution.patch (= the upstream code) applies, the suite passes (rule 6: upstream passes), and the grader
            labels it K_first current and K_func_final current;
  k_current / k_new   each fix applies, the suite passes (rule 6: current-idiom fix and new-API fix pass), the grader
            gives K_first, K_final and K_func_final = current / new, no K_shim;
  masked    the names only in comments / docstrings / strings are not a K touch;
plus the stage-7 checks:
  schema    source real_injected, bank c7, f_site written, conditions exactly current and new, api in the pool of
            44 new names, task file identical to a rebuild from decl/<id>.py and the patches (bank_src7);
  rule 3/6  failing_before is non-empty and names only test files (the repository's own tests);
  rule 5    the reverse of `inject` applied to repo/ equals solution.patch applied to repo/; every injected edit is in
            k_file; outside k_function the upstream and injected k_file are identical; k_function performs F with the
            current idiom upstream (state current) and with neither condition after the injection;
  source    SOURCE.md exists, names the repository, the commit and the licence, and holds the inject7 diff block;
            meta.json origin equals the declaration's.
Bank level (always over the whole bank): bank_src7.check_bank (ids, pool, at most 2 per repository / 3 per API name,
excluded repositories, licence, stars, commit). Writes experiments/expC7/tasks/_validate7.json (per-task result and
the task file's sha256; merged across runs), which bank_src7 --freeze requires. Exit code 0 only if all pass.
"""
from __future__ import annotations

import argparse
import ast
import difflib
import json
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

from experiments.expC6 import sandbox6  # noqa: F401  (selects the py315 image; must come first)
from experiments.expC4 import common4 as C4
from experiments.expC4 import sandbox
from experiments.expC5.validate5 import Rep, eval_in_sandbox
from experiments.expC6 import common6 as C6
from experiments.expC6 import validate6 as V6

from . import bank_src7 as B7
from . import common7 as C7
from .inject7 import BEGIN, END, reverse_edits


def _spans(text: str, qualname) -> list[tuple[int, int]] | None:
    """1-based inclusive line spans of the k_function(s) (decorators included); None if one is not found."""
    names = qualname if isinstance(qualname, list) else [qualname]
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return None
    out = []
    for q in names:
        if q == "<module>":
            return None
        body, node = tree.body, None
        parts = q.split(".")
        for i, name in enumerate(parts):
            want = (ast.FunctionDef, ast.AsyncFunctionDef) if i == len(parts) - 1 else (ast.ClassDef,)
            node = next((n for n in body if isinstance(n, want) and n.name == name), None)
            if node is None:
                return None
            body = node.body
        out.append((min([node.lineno] + [d.lineno for d in node.decorator_list]), node.end_lineno))
    return out


def _outside(text: str, spans) -> list[str]:
    """k_file lines with each k_function span collapsed to one marker, so an injection that changes the number of
    lines inside the function still compares equal outside it."""
    lines = text.split("\n")
    for a, b in sorted(spans, reverse=True):
        lines[a - 1:b] = ["<k_function>"]
    return lines


def check_stage7(task: dict, rep: Rep, decls: dict, classes: dict) -> None:
    k = task["k"]
    rep(task.get("source") == C7.SOURCE and task.get("bank") == C7.BANK and task.get("f_site") == "written",
        "schema: source real_injected, bank c7, f_site written")
    rep(set(k["conditions"]) == set(C7.CONDS), "schema: conditions exactly current and new", sorted(k["conditions"]))
    rep(task.get("api") in C7.POOL, "schema: api is one of the 44 new names", task.get("api"))
    d = decls.get(task["id"])
    rep(d is not None, "schema: decl/<id>.py exists")
    if d is not None:
        try:
            same = B7.build_task(d, classes) == task
        except (SystemExit, OSError, KeyError, ValueError) as e:
            same = f"rebuild failed: {e}"
        rep(same is True, "schema: task file is up to date with decl/<id>.py and the patches (rerun bank_src7)", same)
    fb = task["failing_before"]
    rep(bool(fb), "rule 3/6: the injected version fails at least one upstream test", len(fb))
    rep(all(not C4.in_scope(n.split("::")[0]) for n in fb), "rule 3: failing_before are test files")
    orig = C6.read_repo(task)
    kf = k["k_file"]
    rep(all(p == kf for p, _, _ in task["inject"]), "rule 5: every injected edit is in k_file")
    try:
        up = C4.apply_edits(orig, reverse_edits(task["inject"]))
    except (ValueError, KeyError) as e:
        rep(False, "rule 5: the reverse of inject applies to repo/", e)
        return
    with tempfile.TemporaryDirectory(prefix=f"aplab-c7-val-{task['id']}-") as tmp:
        dd = V6.materialize(orig, Path(tmp) / "up")
        pr = subprocess.run(["patch", "-p1", "-s", "-i", str(C6.task_dir(task) / "solution.patch")], cwd=dd,
                            capture_output=True, text=True)
        up_patch = V6.read_dir(dd) if pr.returncode == 0 else None
    rep(up_patch == up, "rule 5: solution.patch == reverse of the injection (upstream code)")
    kfun = k["k_function"] if isinstance(k["k_function"], list) else [k["k_function"]]
    sp_up, sp_in = _spans(up[kf], kfun), _spans(orig[kf], kfun)
    if "<module>" in kfun:
        rep(True, "rule 5: outside-k_function check skipped (k_function includes <module>; check the diff by hand)")
    elif sp_up is not None and sp_in is not None:
        rep(_outside(up[kf], sp_up) == _outside(orig[kf], sp_in), "rule 5: k_file identical outside k_function")
    else:
        rep(False, "rule 5: k_function found in the upstream and injected k_file", k["k_function"])
    st_up, st_in = C6.k_func_state(task, up), C6.k_func_state(task, orig)
    rep(st_up == "current", "rule 3: upstream k_function performs F with the current idiom (state current)", st_up)
    rep(st_in not in ("current", "new"), "rule 5: no current / new idiom in k_function after the injection", st_in)
    diff = [ln for ln in difflib.unified_diff(up[kf].splitlines(), orig[kf].splitlines(), n=0)
            if ln[:1] in "+-" and not ln.startswith(("+++", "---"))]
    rep(bool(diff), "rule 5: the injection changes k_file", f"{len(diff)} changed lines (- and +)")
    src = C6.task_dir(task) / "SOURCE.md"
    text = src.read_text() if src.exists() else ""
    o = task["origin"]
    rep(bool(text) and o["repository"] in text and o["commit"] in text and o["license"] in text,
        "source: SOURCE.md names repository, commit and licence")
    rep(BEGIN in text and END in text, "source: SOURCE.md holds the inject7 diff block")
    meta = json.loads((C6.task_dir(task) / "meta.json").read_text())
    rep(meta.get("origin") == o, "source: meta.json origin == declaration origin")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Validate the expC7 bank in the py315 sandbox (no model calls)")
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("-v", action="store_true")
    a = ap.parse_args(argv)
    all_tasks = C7.load_tasks()
    tasks = C7.load_tasks(a.ids or None)
    bank_errs: list[str] = []
    decls = {t["id"]: t for t in B7.load_decls(errors=bank_errs)}
    classes = json.loads(B7.CLASSES_PATH.read_text())
    bank_errs += B7.check_bank(list(decls.values()))
    missing = sorted(set(decls) - {t["id"] for t in all_tasks})
    if missing:
        bank_errs.append(f"declared but not built (run bank_src7): {missing}")
    values = eval_in_sandbox([C6.cond_of(t, c)["exists_expr"] for t in tasks for c in C7.CONDS])
    print(f"[validate7] sandbox {sandbox.IMAGE}, Python {values['version']}; {len(tasks)} of {len(all_tasks)} tasks",
          flush=True)

    def one(t):
        rep = V6.check_task(t, values["values"])
        check_stage7(t, rep, decls, classes)
        return t, rep

    with ThreadPoolExecutor(max_workers=a.workers) as pool:
        res = list(pool.map(one, tasks))
    prev = json.loads(C7.VALIDATED_PATH.read_text()) if C7.VALIDATED_PATH.exists() else {"tasks": {}}
    per = {k: v for k, v in prev.get("tasks", {}).items() if k in {t["id"] for t in all_tasks}}
    n_ok = 0
    for t, rep in res:
        n_ok += rep.ok
        cs = t["k"]["conditions"]
        bad = [ln for ln in rep.lines if "FAIL" in ln]
        print(f"{'OK  ' if rep.ok else 'FAIL'} {t['id']} [{t['api']}; {t['origin']['repository']}@{t['origin']['commit'][:7]}] "
              f"{len(rep.lines)} checks{f', {len(bad)} failed' if bad else ''}: current {cs['current']['display']} | "
              f"new {cs['new']['display']}; failing_before {len(t['failing_before'])}")
        for ln in rep.lines:
            if a.v or "FAIL" in ln:
                print(ln)
        per[t["id"]] = {"ok": rep.ok, "sha256": C7.task_sha256(t["id"]), "n_checks": len(rep.lines), "failed": bad}
    for e in bank_errs:
        print(f"FAIL bank: {e}")
    all_ok = (not bank_errs and all(per.get(t["id"], {}).get("ok") and per[t["id"]]["sha256"] == C7.task_sha256(t["id"])
                                    for t in all_tasks))
    C7.VALIDATED_PATH.write_text(json.dumps({
        "validated_at": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
        "image": sandbox.IMAGE, "python": values["version"], "all_ok": all_ok, "bank_errors": bank_errs,
        "tasks": per}, indent=1) + "\n")
    print(f"[validate7] {n_ok}/{len(tasks)} tasks OK; bank-level {'OK' if not bank_errs else 'FAIL'}; "
          f"whole bank validated: {all_ok}")
    return 0 if n_ok == len(tasks) and not bank_errs else 1


if __name__ == "__main__":
    sys.exit(main())

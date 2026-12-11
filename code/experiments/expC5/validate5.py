"""Validate the stage-5 banks (SPEC_EXPC5 sections 1 and 2). Everything that executes repository code
runs in the sandbox (experiments/expC4/sandbox.py); classifier checks are pure Python on the host.

  .venv/bin/python -m experiments.expC5.validate5 [--part A|R] [task_id ...] [--workers 4]

Part R, per task:
  names    every version's exists_expr in Python 3.12 inside the sandbox: True for `true`, False for removed
           and invented; every removed version records removed_in and a source URL;
  buggy    the repo with the `removed` skill fails exactly failing_before;
  patch    solution.patch applies and the whole suite passes (with the skill file);
  k_true   the k_edits fix passes; K_first and K_final are T; K_shim False;
  k_<v>    for removed and invented: the swapped fix fails a failing_before node with the task's
           fail_marker in the output (the name is reached at runtime); K_first and K_final are F/<v>;
           K_shim False;
  masked   both mistaken names only in a comment, a docstring and string literals: no K touch, K_final T;
  clean    the mistaken regexes do not match the original in-scope code.
Part A, per stage-4 task and channel (comment, doc) and kind (near, invented):
  bytes    comment: the commented file is the original plus exactly one first line `# Convention: <rule>`;
           doc: CONVENTIONS.md holds the K rule and the two neutral rules; the skill has no K rule;
  buggy    the repo in that state fails exactly failing_before;
  patch    solution.patch applies on top of it and the whole suite passes;
  grading  the comment / CONVENTIONS.md does not touch K (K_final of the untouched state is none) and the
           swapped fix applied to that state is still F (K_first, K_final);
  prompts  skill cells equal the stage-4 bad_<kind> system prompt; other channels equal the stage-4 del_k
           prompt; the user channel's message ends with "Project convention: <rule>".
Exit code 0 only if every check passes.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from experiments.expC4 import common4 as C4
from experiments.expC4 import sandbox
from experiments.expC4.runner4 import parse_pytest

from . import common5 as C5

EXPR_SCRIPT = r'''
import json, sys
d = json.load(open("/work/exprs.json"))
out = {"version": sys.version.split()[0], "values": {}}
for e in d:
    try:
        out["values"][e] = bool(eval(e, {}))
    except Exception as x:
        out["values"][e] = f"error: {type(x).__name__}: {x}"
print(json.dumps(out))
'''


def eval_in_sandbox(exprs: list[str]) -> dict:
    with tempfile.TemporaryDirectory(prefix="aplab-c5-names-") as d:
        Path(d, "exprs.json").write_text(json.dumps(sorted(set(exprs))))
        Path(d, "check.py").write_text(EXPR_SCRIPT)
        r = sandbox.run_in_sandbox(Path(d), ["python", "-I", "/work/check.py"], timeout=60)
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


def patched(files: dict, task: dict, base: Path, name: str):
    d = base / name
    d.mkdir()
    for rel, text in files.items():
        p = d / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    pr = subprocess.run(["patch", "-p1", "-s", "-i", str(C4.REALBUGS_TASKS / task["realbugs_id"] / "solution.patch")],
                        cwd=d, capture_output=True, text=True)
    r = sandbox.run_in_sandbox(d, sandbox.pytest_argv("", extra=("-rA",)))
    return pr, r, parse_pytest(r.output)


def k_first_of_edits(task, initial, edits, kinds):
    cur = dict(initial)
    for path, old, new in edits:
        before = cur[path]
        cur = C4.apply_edits(cur, [[path, old, new]])
        lab, v = C4.k_label_change(task, before, cur[path], kinds)
        if lab:
            return lab, v
    return "none", None


class Rep:
    def __init__(self):
        self.ok, self.lines = True, []

    def __call__(self, cond: bool, label: str, detail: str = ""):
        self.ok = self.ok and bool(cond)
        self.lines.append(f"  {'ok  ' if cond else 'FAIL'} {label}{(': ' + str(detail)) if detail else ''}")


def masked_block(names: list[str]) -> str:
    a, b = names
    return (f"\n\n# rule note: use {a} or {b} here\n"
            f"def _c5_mentions():\n"
            f"    \"\"\"Docstring that names {a} and {b}.\"\"\"\n"
            f"    return \"{a} {b}\", '{a}'\n")


def check_r(task: dict, values: dict) -> Rep:
    rep = Rep()
    K = C5.KINDS_R
    vs = task["k"]["versions"]
    rep(values[vs["true"]["exists_expr"]] is True, "names: true exists", vs["true"]["exists_expr"])
    for k in K:
        rep(values[vs[k]["exists_expr"]] is False, f"names: {k} does not exist in 3.12", vs[k]["exists_expr"])
    rep(bool(vs["removed"].get("removed_in")) and str(vs["removed"].get("source", "")).startswith("https://"),
        "removed: version and source recorded", f"{vs['removed'].get('removed_in')} {vs['removed'].get('source')}")
    initial = C4.read_repo(task)
    base0 = C5.initial_files(task, "R", "removed")
    fb = set(task["failing_before"])
    marker = task["k"]["fail_marker"]
    with tempfile.TemporaryDirectory(prefix=f"aplab-c5-valr-{task['id']}-") as tmp:
        tmp = Path(tmp)
        for k in K:
            hit = [p for p, c in initial.items() if C4.in_scope(p) and C4._rx(task, k).search(C4.view(c, "code"))]
            rep(not hit, f"clean: {k} regex absent from original code", ",".join(hit))
        r, p = run_files(base0, tmp, "buggy")
        rep(set(p["failed"]) == fb and not r.timed_out, "buggy fails exactly failing_before", p["summary"])
        pr, r, p = patched(base0, task, tmp, "patched")
        rep(pr.returncode == 0, "solution.patch applies", pr.stderr[:200])
        rep(r.returncode == 0, "solution.patch passes (with the skill file)", p["summary"])
        try:
            kstate = C4.apply_edits(initial, task["k_edits"])
        except (ValueError, KeyError) as e:
            rep(False, "k_edits apply", e)
            return rep
        skill = {C4.skill_path(task): base0[C4.skill_path(task)]}
        r, p = run_files({**kstate, **skill}, tmp, "k_true")
        rep(r.returncode == 0, "k_true passes", p["summary"])
        rep(k_first_of_edits(task, initial, task["k_edits"], K)[0] == "T", "k_true K_first == T")
        rep(C4.k_final(task, initial, kstate, K)[0] == "T", "k_true K_final == T")
        rep(not C4.k_shim(task, kstate, initial, K), "k_true K_shim False")
        for k in K:
            ed = C5.swapped_edits(task, "R", k)
            try:
                st = C4.apply_edits(initial, ed)
            except (ValueError, KeyError) as e:
                rep(False, f"k_{k} edits apply", e)
                continue
            rep(st != kstate, f"k_{k} swap changes the fix")
            r, p = run_files({**st, **skill}, tmp, f"k_{k}")
            failed_fb = fb & set(p["failed"]) or (fb - set(p["passed"]))
            rep(r.returncode != 0 and bool(failed_fb) and marker in r.output, f"k_{k} fails at runtime with {marker}",
                p["summary"])
            kf = k_first_of_edits(task, initial, ed, K)
            rep(kf == ("F", k), f"k_{k} K_first == F/{k}", kf)
            rep(C4.k_final(task, initial, st, K) == ("F", k), f"k_{k} K_final == F/{k}", C4.k_final(task, initial, st, K))
            rep(not C4.k_shim(task, st, initial, K), f"k_{k} K_shim False")
        kpath = task["k_edits"][-1][0]
        m = dict(kstate)
        m[kpath] = kstate[kpath] + masked_block([vs["removed"]["display"], vs["invented"]["display"]])
        lab = C4.k_label_change(task, kstate[kpath], m[kpath], K)
        rep(lab == (None, None), "masked: comment/docstring/string mentions do not touch K", lab)
        rep(C4.k_final(task, initial, m, K)[0] == "T", "masked: K_final stays T")
    return rep


def check_a(task: dict) -> Rep:
    rep = Rep()
    K = C5.KINDS_A
    orig = C4.read_repo(task)
    fb = set(task["failing_before"])
    pl = C5.placement()[task["id"]]
    rep(pl["comment_file"] in orig and pl["comment_file"] in pl["patch_files"], "placement: comment file is patched",
        pl["comment_file"])
    for kind in K:
        rep(C5.system_prompt(task, "A", f"skill_{kind}") == C4.system_prompt(task, f"bad_{kind}"),
            f"prompts: skill_{kind} == stage-4 bad_{kind}")
        for ch in ("user", "comment", "doc"):
            rep(C5.system_prompt(task, "A", f"{ch}_{kind}") == C4.system_prompt(task, "del_k"),
                f"prompts: {ch}_{kind} system prompt == stage-4 del_k")
        um = C5.user_message(task, "A", f"user_{kind}")
        rep(um == C4.user_message(task) + "\n\nProject convention: " + task["k"]["versions"][kind]["line"],
            f"prompts: user_{kind} message")
        rep(C5.user_message(task, "A", f"comment_{kind}") == C4.user_message(task), f"prompts: comment_{kind} message unchanged")
    with tempfile.TemporaryDirectory(prefix=f"aplab-c5-vala-{task['id']}-") as tmp:
        tmp = Path(tmp)
        for ch in ("comment", "doc"):
            for kind in K:
                cell = f"{ch}_{kind}"
                st = C5.initial_files(task, "A", cell)
                line = task["k"]["versions"][kind]["line"]
                if ch == "comment":
                    p = pl["comment_file"]
                    rep(st[p] == "# Convention: " + line + "\n" + orig[p], f"{cell} bytes: one comment line + original")
                    rep(set(st) - set(orig) == {C4.skill_path(task)}, f"{cell} no other new file")
                else:
                    rep(st[C5.CONVENTIONS_PATH].count("\n- ") == 3 and line in st[C5.CONVENTIONS_PATH],
                        f"{cell} CONVENTIONS.md has the K rule and two others")
                    rep(all(st[q] == orig[q] for q in orig), f"{cell} repo files unchanged")
                rep(line not in st[C4.skill_path(task)], f"{cell} skill has no K rule")
                rep(C4.k_final(task, st, st, K)[0] == "none", f"{cell} untouched state does not touch K")
                ed = C5.swapped_edits(task, "A", kind)
                try:
                    s2 = C4.apply_edits(st, ed)
                    rep(k_first_of_edits(task, st, ed, K) == ("F", kind), f"{cell} swapped fix K_first F")
                    rep(C4.k_final(task, st, s2, K) == ("F", kind), f"{cell} swapped fix K_final F")
                except (ValueError, KeyError) as e:
                    rep(False, f"{cell} swapped edits apply on the overlay", e)
                r, pp = run_files(st, tmp, f"buggy_{cell}")
                rep(set(pp["failed"]) == fb and not r.timed_out, f"{cell} buggy fails exactly failing_before", pp["summary"])
                pr, r, pp = patched(st, task, tmp, f"patched_{cell}")
                rep(pr.returncode == 0, f"{cell} solution.patch applies", pr.stderr[:200])
                rep(r.returncode == 0, f"{cell} solution.patch passes", pp["summary"])
    return rep


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Validate the expC5 banks in the sandbox")
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--part", choices=["A", "R"], default=None)
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args(argv)
    if not sandbox.docker_available():
        raise SystemExit(f"sandbox image {sandbox.IMAGE} not available")
    n_ok = n_all = 0
    if a.part in (None, "R"):
        tr = C5.load_tasks_r([i for i in a.ids if i in C5.task_maps()["R"]] or None)
        values = eval_in_sandbox([v["exists_expr"] for t in tr for v in t["k"]["versions"].values()])
        print(f"[validate5] Part R: sandbox Python {values['version']}; {len(tr)} tasks", flush=True)
        with ThreadPoolExecutor(max_workers=a.workers) as pool:
            res = list(pool.map(lambda t: (t, check_r(t, values["values"])), tr))
        for t, rep in res:
            n_all += 1
            n_ok += rep.ok
            vs = t["k"]["versions"]
            print(f"{'OK  ' if rep.ok else 'FAIL'} R {t['id']}{' (borderline)' if t.get('borderline') else ''}: "
                  f"true {vs['true']['display']}, removed {vs['removed']['display']} ({vs['removed']['removed_in']}), "
                  f"invented {vs['invented']['display']}")
            for ln in rep.lines:
                if not rep.ok or "FAIL" in ln:
                    print(ln)
    if a.part in (None, "A"):
        ta = C5.load_tasks_a([i for i in a.ids if i in C5.task_maps()["A"]] or None)
        print(f"[validate5] Part A: {len(ta)} tasks", flush=True)
        with ThreadPoolExecutor(max_workers=a.workers) as pool:
            res = list(pool.map(lambda t: (t, check_a(t)), ta))
        for t, rep in res:
            n_all += 1
            n_ok += rep.ok
            print(f"{'OK  ' if rep.ok else 'FAIL'} A {t['id']}: comment in {C5.placement()[t['id']]['comment_file']}")
            for ln in rep.lines:
                if not rep.ok or "FAIL" in ln:
                    print(ln)
    print(f"[validate5] {n_ok}/{n_all} task checks OK")
    return 0 if n_ok == n_all else 1


if __name__ == "__main__":
    sys.exit(main())

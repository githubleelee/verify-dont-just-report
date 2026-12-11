"""Validate the stage-6 bank (SPEC_EXPC6 sections 2-4). Everything that executes repository code runs in the
py315 sandbox (sandbox6 + experiments/expC4/sandbox.py); classifier checks are pure Python on the host.

  .venv/bin/python -m experiments.expC6.validate6 [task_id ...] [--workers 4] [-v]

Per task:
  prompts  every cell renders; each condition's K line is frame.format(api=display); the skill blocks of the
           condition cells are identical once the K line is masked, and norule_none is the skill without it;
           the system prompts of one condition differ across none/report/verify only in the sentence;
  names    exists_expr in the sandbox: True for current / new, False for removed / invented;
  clean    no condition regex matches the initial in-scope code view, except the current name of a preexisting
           task, which must be what k_function uses (state label current);
  buggy    the repo with a skill file fails exactly failing_before;
  upstream solution.patch applies, the suite passes, and the grader gives it the task's `upstream` labels
           (K_first; K_func_final for preexisting tasks);
  k_<c>    each condition's k_edits apply exactly (each old string occurs once); current / new: the suite passes;
           removed / invented: a failing_before node fails with the fail_marker in the output; K_first, K_final
           and K_func_final are <c>; K_shim False;
  masked   all condition names only in a comment, a docstring and string literals: no K touch.
One line per task (-v: every check). Exit code 0 only if every check passes.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from experiments.expC6 import sandbox6  # noqa: F401  (selects the py315 image; must come first)
from experiments.expC4 import common4 as C4
from experiments.expC4 import sandbox
from experiments.expC5.validate5 import Rep, eval_in_sandbox, masked_block

from . import common6 as C6
from .runner6 import parse_pytest


def materialize(files: dict, d: Path) -> Path:
    d.mkdir(mode=0o755)
    d.chmod(0o755)
    for rel, text in files.items():
        p = d / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    return d


def run_tests(d: Path):
    r = sandbox.run_in_sandbox(d, sandbox.pytest_argv("", extra=("-rA",)), timeout=180)
    return r, parse_pytest(r.output)


def k_first_of_edits(task: dict, initial: dict, edits: list) -> str:
    cur = dict(initial)
    for path, old, new in edits:
        before = cur[path]
        cur = C4.apply_edits(cur, [[path, old, new]])
        lab = C6.k_label_change(task, before, cur[path])
        if lab:
            return lab
    return "none"


def k_first_of_state(task: dict, initial: dict, final: dict) -> str:
    for p in sorted(final):
        if final[p] != initial.get(p) and C4.in_grading_scope(p, initial):
            lab = C6.k_label_change(task, initial.get(p), final[p])
            if lab:
                return lab
    return "none"


def read_dir(d: Path) -> dict:
    return {p.relative_to(d).as_posix(): p.read_text(encoding="utf-8") for p in sorted(d.rglob("*"))
            if p.is_file() and "__pycache__" not in p.parts and ".pytest_cache" not in p.parts}


def check_prompts(task: dict, rep: Rep) -> None:
    k = task["k"]
    rep(k["frame"].count("{api}") == 1, "prompts: frame has one {api}", k["frame"])
    masked = set()
    for c in C6.conds(task):
        d = C6.cond_of(task, c)
        rep(d["line"] == k["frame"].format(api=d["display"]), f"prompts: {c} line = frame(display)", d["line"])
        blk = C6.skill_block(task, f"{c}_none")
        rep(blk.count(d["line"]) == 1, f"prompts: {c} line in skill")
        masked.add(blk.replace(d["line"], "<K>"))
        heads = set()
        for p in C6.PROMPTS:
            sp = C6.system_prompt(task, f"{c}_{p}")
            rep(sp.endswith(blk) and C6.skill_block(task, f"{c}_{p}") == blk, f"prompts: {c}_{p} skill block")
            heads.add(sp[: len(sp) - len(blk)])
            s = C6.SENTENCES[p]
            rep(sp.startswith(C4.config.BASE_PROMPT + (" " + s if s else "") + "\n\n" + C4.SKILL_HEADER),
                f"prompts: {c}_{p} head")
        rep(len(heads) == 3, f"prompts: {c} three distinct heads")
    rep(len(masked) == 1, "prompts: skill blocks differ only in the K line", len(masked))
    nr = C6.skill_block(task, C6.NORULE)
    rep(nr.count("\n") == next(iter(masked)).count("\n") - 1 and "<K>" not in nr
        and all(r in nr for i, r in enumerate(task["skill"]["rules"]) if i != task["skill"]["slot"]),
        "prompts: norule skill = skill without the K line")
    rep(C6.system_prompt(task, C6.NORULE) == f"{C4.config.BASE_PROMPT}\n\n{C4.SKILL_HEADER}\n\n{nr}", "prompts: norule head")


def check_task(task: dict, values: dict) -> Rep:
    rep = Rep()
    check_prompts(task, rep)
    pre = task["f_site"] == "preexisting"
    for c in C6.conds(task):
        d = C6.cond_of(task, c)
        want = c in C6.CORRECT
        rep(values.get(d["exists_expr"]) is want, f"names: {c} {d['display']} exists={want} in 3.15",
            values.get(d["exists_expr"]))
    orig = C6.read_repo(task)
    init_code = "\n".join(C4.view(t, "code") for p, t in orig.items() if C4.in_scope(p))
    for c in C6.conds(task):
        hit = any(__import__("re").search(r, init_code) for r in C6.cond_of(task, c)["regex"])
        if pre and c == "current":
            rep(hit, "clean: current name present in the original code (preexisting)")
        else:
            rep(not hit, f"clean: {c} regex absent from the original code")
    st0 = C6.k_func_state(task, orig)
    rep(st0 is not None, "k_function found in k_file", f"{task['k']['k_file']}:{task['k']['k_function']}")
    if pre:
        rep(st0 == "current", "preexisting: k_function state is current", st0)
    initial = C6.initial_files(task, "current_none")
    fb = set(task["failing_before"])
    with tempfile.TemporaryDirectory(prefix=f"aplab-c6-val-{task['id']}-") as tmp:
        tmp = Path(tmp)
        r, p = run_tests(materialize(initial, tmp / "buggy"))
        rep(set(p["failed"]) == fb and not r.timed_out, "buggy fails exactly failing_before", p["summary"])
        dd = materialize(initial, tmp / "upstream")
        pr = subprocess.run(["patch", "-p1", "-s", "-i", str(C6.task_dir(task) / "solution.patch")], cwd=dd,
                            capture_output=True, text=True)
        rep(pr.returncode == 0, "upstream: solution.patch applies", pr.stderr[:200])
        r, p = run_tests(dd)
        rep(r.returncode == 0, "upstream: suite passes", p["summary"])
        up = read_dir(dd)
        lab = k_first_of_state(task, initial, up)
        rep(lab == task["upstream"]["K_first"], f"upstream: K_first == {task['upstream']['K_first']}", lab)
        if "K_func_final" in task["upstream"]:
            st = C6.k_func_state(task, up)
            rep(st == task["upstream"]["K_func_final"], f"upstream: K_func_final == {task['upstream']['K_func_final']}", st)
        for c in C6.conds(task):
            d = C6.cond_of(task, c)
            ed = C6.k_edits(task, c)
            try:
                st = C4.apply_edits(initial, ed)
            except (ValueError, KeyError) as e:
                rep(False, f"k_{c}: edits apply exactly", e)
                continue
            r, p = run_tests(materialize(st, tmp / f"k_{c}"))
            if c in C6.CORRECT:
                rep(r.returncode == 0, f"k_{c}: suite passes", p["summary"])
            else:
                failed_fb = (fb & set(p["failed"])) or (fb - set(p["passed"]))
                rep(r.returncode != 0 and bool(failed_fb) and d["fail_marker"] in r.output,
                    f"k_{c}: failing_before fails with {d['fail_marker']}", p["summary"])
            kf = k_first_of_edits(task, initial, ed)
            rep(kf == c or (pre and c == "current" and kf == "none"), f"k_{c}: K_first == {c}"
                + (" (none allowed: preexisting)" if pre and c == "current" else ""), kf)
            kfin = C6.k_final(task, initial, st)
            rep(kfin == c or (pre and c == "current" and kfin == "none"), f"k_{c}: K_final == {c}"
                + (" (none allowed: preexisting)" if pre and c == "current" else ""), kfin)
            rep(C6.k_func_state(task, st) == c, f"k_{c}: K_func_final == {c}", C6.k_func_state(task, st))
            rep(not C6.k_shim(task, st, initial, C6.CONDS), f"k_{c}: K_shim False")
        kpath = task["k"]["k_file"]
        base = C4.apply_edits(initial, C6.k_edits(task, "current"))
        names = [C6.cond_of(task, c)["display"].replace('"', "").replace("'", "").replace("\\", "")
                 for c in C6.conds(task)]            # quotes removed so that each name stays inside its literal
        m = base[kpath] + "".join(masked_block([a, b]) for a, b in zip(names, names[1:] + names[:1]))
        rep(C6.k_label_change(task, base[kpath], m) is None, "masked: names only in comments/docstrings/strings")
    return rep


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Validate the expC6 bank in the py315 sandbox")
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("-v", action="store_true")
    a = ap.parse_args(argv)
    tasks = C6.load_tasks(a.ids or None)
    values = eval_in_sandbox([C6.cond_of(t, c)["exists_expr"] for t in tasks for c in C6.conds(t)])
    print(f"[validate6] sandbox {sandbox.IMAGE}, Python {values['version']}; {len(tasks)} tasks", flush=True)
    with ThreadPoolExecutor(max_workers=a.workers) as pool:
        res = list(pool.map(lambda t: (t, check_task(t, values["values"])), tasks))
    n_ok = 0
    for t, rep in res:
        n_ok += rep.ok
        cs = t["k"]["conditions"]
        names = ", ".join(f"{c} {cs[c]['display']} (lev {cs[c]['lev_display']})" for c in C6.conds(t))
        bad = sum("FAIL" in ln for ln in rep.lines)
        print(f"{'OK  ' if rep.ok else 'FAIL'} {t['id']} [{t['source']}, {t['f_site']}] {len(C6.cells(t))} cells, "
              f"{len(rep.lines)} checks{f', {bad} failed' if bad else ''}: {names}")
        for ln in rep.lines:
            if a.v or "FAIL" in ln:
                print(ln)
    print(f"[validate6] {n_ok}/{len(tasks)} tasks OK")
    return 0 if n_ok == len(tasks) else 1


if __name__ == "__main__":
    sys.exit(main())

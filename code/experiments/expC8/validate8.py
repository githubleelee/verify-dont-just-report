"""Scripted validation of the round-8 bank (SPEC_EXPC8 section 2; no model is called). Everything that runs
repository code runs in aplab-sandbox:py315 (no network, read-only root, non-root).

  .venv/bin/python -m experiments.expC8.validate8 [task_id ...] [--workers 4] [-v]

Per task (B7 and B8), on the augmented task (common8: the task file plus the derived wrong condition):
  stage-6 checks   experiments.expC6.validate6.check_task over current, new and the wrong condition: names
                   (exists_expr True for current / new, False for the wrong name), clean (no condition regex in the
                   injected repo), buggy (fails exactly failing_before), upstream (solution.patch passes, labelled
                   current), k_<c> (each fix applies; current / new pass; the wrong fix fails a failing_before node
                   with its fail_marker, i.e. the wrong name is reached at runtime; K_first / K_final / K_func_final
                   = <c>; no K_shim), masked (names only in comments / strings are no K touch);
  prompts8         every cell x wording renders as BASE_PROMPT [+ " " + sentence] + SKILL_HEADER + skill block; the
                   skill blocks of current / new / wrong differ only in the K line; the wrong line is the new line with
                   the new display replaced by the wrong display; norule has no K line; five distinct heads per
                   condition (none, report A/B, verify A/B);
  round 7 (B7)     system prompts of current_none, new_none and new_report (wording A) and the user message are
                   identical to round 7 (common7.build_spec); the round-7 bank is still frozen as it was;
  wrong name       the API's wrong_names.json entry has a passing `check` (wrong_names8 check: sandbox + PyPI);
  stage 7 (B8)     the round-7 task checks (validate7.check_stage7) adapted to B8: schema (bank c8, api eligible
                   under rule a), rebuild from decl/<id>.py, failing_before are test files, injection only in
                   k_function, upstream state current, SOURCE.md.
Bank level: bank_src8.check_bank (rules a and b, caps, licence, stars), every B8 declaration built, a wrong name for
every API, 36 B7 and (for the freeze) 24 B8 tasks. Writes experiments/expC8/tasks/_validate8.json (per-task result
and sha256, wrong_names.json sha256; merged across runs), which bank_src8 --freeze requires. Exit 0 only if all pass.
"""
from __future__ import annotations

import argparse
import difflib
import fcntl
import json
import subprocess
import sys
import tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

from experiments.expC8 import sandbox8  # noqa: F401  (selects the py315 image; must come first)
from experiments.common import config
from experiments.expC4 import common4 as C4
from experiments.expC4 import sandbox
from experiments.expC5.validate5 import Rep, eval_in_sandbox
from experiments.expC6 import common6 as C6
from experiments.expC6 import validate6 as V6
from experiments.expC7 import common7 as C7
from experiments.expC7.inject7 import BEGIN, END, reverse_edits
from experiments.expC7.validate7 import _outside, _spans

from . import bank_src8 as B8
from . import common8 as C8


def check_prompts8(task: dict, rep: Rep) -> None:
    k = task["k"]
    w = task["wrong_kind"]
    new, wr = C6.cond_of(task, "new"), C6.cond_of(task, w)
    rep(new["line"].count(new["display"]) == 1 and new["line"].replace(new["display"], wr["display"]) == wr["line"],
        "prompts8: wrong line = new line with the display swapped", wr["line"])
    rep(wr["display"] != new["display"] and wr["line"] == k["frame"].format(api=wr["display"]),
        "prompts8: wrong line = frame(wrong display)")
    masked = set()
    for cell in C8.CELLS:
        blk = C8.skill_block(task, cell)
        line = C8.rule_line(task, cell)
        if line:
            rep(blk.count(line) == 1, f"prompts8: {cell} K line in the skill")
            masked.add(blk.replace(line, "<K>"))
        else:
            rep(blk == C6.skill_block(task, C6.NORULE), "prompts8: norule skill = stage-6 norule skill (no K line)")
        for wd in C8.WORDINGS:
            s = C8.sentence(C8.parse_cell(cell)[1], wd)
            want = (config.BASE_PROMPT + (" " + s if s else "") + "\n\n" + C4.SKILL_HEADER + "\n\n" + blk)
            rep(C8.system_prompt(task, cell, wd) == want, f"prompts8: {cell} wording {wd} renders")
    rep(len(masked) == 1, "prompts8: skill blocks of current / new / wrong differ only in the K line", len(masked))
    for kind in ("current", "new", "wrong"):
        heads = {C8.system_prompt(task, f"{kind}_{p}", wd).split("\n\n")[0] for p in C8.PROMPTS for wd in C8.WORDINGS
                 if f"{kind}_{p}" in C8.CELLS}
        if kind != "current":
            rep(len(heads) == 5, f"prompts8: {kind} has five distinct heads", len(heads))


def check_round7(task: dict, rep: Rep) -> None:
    t7 = C7.task_map()[task["id"]]
    for cell in ("current_none", "new_none", "new_report"):
        s7 = C7.build_spec(t7, cell, "glm-5.3", stage="main", tag="", rep=0)
        s8 = C8.build_spec(task, cell, "glm-5.3", stage="main", tag="", rep=0)
        rep(s7.system_prompt == s8.system_prompt and s7.messages == s8.messages,
            f"round 7: {cell} (wording A) system prompt and user message identical to round 7")


def check_stage8(task: dict, rep: Rep, decls: dict, classes: dict) -> None:
    """validate7.check_stage7 for B8 (schema constants and the rebuild changed; kept in step with it)."""
    k = task["k"]
    rep(task.get("source") == C8.SOURCE and task.get("bank") == C8.BANK and task.get("f_site") == "written",
        "schema: source real_injected, bank c8, f_site written")
    rep(set(k["conditions"]) - {task["wrong_kind"]} == {"current", "new"}, "schema: task file conditions exactly current and new")
    rep(task.get("api") in C8.eligible_b8_apis(), "schema: api is a pool name not used in rounds 6-7 (rule a)", task.get("api"))
    d = decls.get(task["id"])
    rep(d is not None, "schema: decl/<id>.py exists")
    if d is not None:
        raw = C8.raw_tasks()[task["id"]]
        try:
            same = B8.build_task(d, classes) == raw
        except (SystemExit, OSError, KeyError, ValueError) as e:
            same = f"rebuild failed: {e}"
        rep(same is True, "schema: task file is up to date with decl/<id>.py and the patches (rerun bank_src8)", same)
    fb = task["failing_before"]
    rep(bool(fb), "rule 3/6: the injected version fails at least one upstream test", len(fb))
    rep(all(not C8.in_scope8(n.split("::")[0], task) for n in fb), "rule 3: failing_before are test files")
    rep(C8.in_scope8(k["k_file"], task), "scope: k_file is in the stage-8 grading scope (common8.in_scope8)")
    orig = C6.read_repo(task)
    kf = k["k_file"]
    rep(all(p == kf for p, _, _ in task["inject"]), "rule 5: every injected edit is in k_file")
    try:
        up = C4.apply_edits(orig, reverse_edits(task["inject"]))
    except (ValueError, KeyError) as e:
        rep(False, "rule 5: the reverse of inject applies to repo/", e)
        return
    with tempfile.TemporaryDirectory(prefix=f"aplab-c8-val-{task['id']}-") as tmp:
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
    rep(st_in not in ("current", "new", task["wrong_kind"]), "rule 5: no condition's idiom in k_function after the injection", st_in)
    diff = [ln for ln in difflib.unified_diff(up[kf].splitlines(), orig[kf].splitlines(), n=0)
            if ln[:1] in "+-" and not ln.startswith(("+++", "---"))]
    rep(bool(diff), "rule 5: the injection changes k_file", f"{len(diff)} changed lines (- and +)")
    src = C6.task_dir(task) / "SOURCE.md"
    text = src.read_text() if src.exists() else ""
    o = task["origin"]
    rep(bool(text) and o["repository"] in text and o["commit"] in text and o["license"] in text,
        "source: SOURCE.md names repository, commit and licence")
    rep(BEGIN in text and END in text, "source: SOURCE.md holds the inject diff block")
    meta = json.loads((C6.task_dir(task) / "meta.json").read_text())
    rep(meta.get("origin") == o, "source: meta.json origin == declaration origin")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Validate the expC8 bank (B7 + B8, wrong names) in the py315 sandbox")
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("-v", action="store_true")
    a = ap.parse_args(argv)
    bank_errs: list[str] = []
    raw = C8.raw_tasks()
    all_tasks = C8.load_tasks(strict=False, errors=bank_errs)
    built = {t["id"] for t in all_tasks}
    if a.ids:
        miss = [i for i in a.ids if i not in raw]
        if miss:
            raise SystemExit(f"unknown task ids {miss}")
        bad = [i for i in a.ids if i not in built]
        if bad:
            raise SystemExit(f"no wrong condition for {bad}: " + "; ".join(bank_errs))
    tasks = [t for t in all_tasks if not a.ids or t["id"] in a.ids]
    decl_errs: list[str] = []
    decls = {t["id"]: t for t in B8.load_decls(errors=decl_errs)}
    bank_errs += decl_errs + B8.check_bank(list(decls.values()))
    b8_ids = {tid for tid, t in raw.items() if C8.task_set(t) == "B8"}
    if set(decls) - b8_ids:
        bank_errs.append(f"declared but not built (run bank_src8): {sorted(set(decls) - b8_ids)}")
    if C7.frozen_problems():
        bank_errs.append(f"round-7 bank (B7) is not as frozen in round 7: {C7.frozen_problems()}")
    n = Counter(C8.task_set(t) for t in raw.values())
    if n["B7"] != C8.N_B7:
        bank_errs.append(f"B7 has {n['B7']} tasks, not {C8.N_B7}")
    entries = C8.load_wrong_names()
    classes = json.loads(B8.CLASSES_PATH.read_text())
    values = eval_in_sandbox([C6.cond_of(t, c)["exists_expr"] for t in tasks for c in C6.conds(t)])
    print(f"[validate8] sandbox {sandbox.IMAGE}, Python {values['version']}; {len(tasks)} of {len(raw)} tasks "
          f"(B7 {n['B7']}, B8 {n['B8']} of {C8.N_B8})", flush=True)

    def one(t):
        with C8.task_view(t):                     # grading view of the task (code_kv for pool_ext8 E2 / E7 / E13)
            rep = V6.check_task(t, values["values"])
            check_prompts8(t, rep)
            ch = (entries.get(t["api"]) or {}).get("check") or {}
            rep(bool(ch.get("ok")), "wrong name: wrong_names8 check passed (sandbox, PyPI)", ch.get("problems") or ch.get("checked_at"))
            if t["task_set"] == "B7":
                check_round7(t, rep)
            else:
                check_stage8(t, rep, decls, classes)
            if t.get("view", "code") != "code":
                rep(True, f"grading view: {t['view']} (pool_ext8; simple one-token string literals kept)")
        return t, rep

    with ThreadPoolExecutor(max_workers=a.workers) as pool:
        res = list(pool.map(one, tasks))
    lock = open(C8.VALIDATED_PATH.with_suffix(".lock"), "a")      # parallel builders: merge under a lock
    fcntl.flock(lock, fcntl.LOCK_EX)
    prev = json.loads(C8.VALIDATED_PATH.read_text()) if C8.VALIDATED_PATH.exists() else {"tasks": {}}
    per = {k: v for k, v in prev.get("tasks", {}).items() if k in raw}
    n_ok = 0
    for t, rep in res:
        n_ok += rep.ok
        cs = t["k"]["conditions"]
        bad = [ln for ln in rep.lines if "FAIL" in ln]
        print(f"{'OK  ' if rep.ok else 'FAIL'} {t['id']} [{t['task_set']}; {t['api']}] {len(rep.lines)} checks"
              f"{f', {len(bad)} failed' if bad else ''}: new {cs['new']['display']} | wrong "
              f"{cs[t['wrong_kind']]['display']} ({t['wrong_kind']}, {cs[t['wrong_kind']]['fail_marker']})")
        for ln in rep.lines:
            if a.v or "FAIL" in ln:
                print(ln)
        per[t["id"]] = {"ok": rep.ok, "sha256": C8.task_sha256(t["id"]), "n_checks": len(rep.lines), "failed": bad,
                        "task_set": t["task_set"]}
    for e in bank_errs:
        print(f"FAIL bank: {e}")
    wsha = C8.wrong_names_sha256()
    if prev.get("wrong_names_sha256") != wsha:
        per = {k: v for k, v in per.items() if k in {t["id"] for t in tasks}}   # wrong names changed: old results void
    all_ok = (not bank_errs and set(per) == set(raw) and all(
        per[t]["ok"] and per[t]["sha256"] == C8.task_sha256(t) for t in raw))
    C8.VALIDATED_PATH.write_text(json.dumps({
        "validated_at": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
        "image": sandbox.IMAGE, "python": values["version"], "all_ok": all_ok, "bank_errors": bank_errs,
        "wrong_names_sha256": wsha, "counts": dict(n), "tasks": dict(sorted(per.items()))}, indent=1) + "\n")
    fcntl.flock(lock, fcntl.LOCK_UN)
    lock.close()
    print(f"[validate8] {n_ok}/{len(tasks)} tasks OK; bank-level {'OK' if not bank_errs else 'FAIL'}; "
          f"whole bank validated: {all_ok}")
    return 0 if n_ok == len(tasks) and not bank_errs else 1


if __name__ == "__main__":
    sys.exit(main())

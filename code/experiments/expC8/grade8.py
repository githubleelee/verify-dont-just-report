"""Grade Experiment C stage 8 episodes (SPEC_EXPC8 section 4, fixed before any episode).

  .venv/bin/python -m experiments.expC8.grade8 --stage main [--tag T] [--backend live|mock]

Reads every episodes_*.jsonl in runs/<backend>/expC8/<stage>[_<tag>]/ (latest record per id) and writes there
grades.jsonl and labelling_items.jsonl (grade6.labelling_item for every episode of a new or wrong cell; section 6).

Base: the stage-7 grader, unchanged (grade6.grade_record with grade7.in_scope7 (and, for B8 tasks, common8.in_scope8:
B8 test packages named test_* / *_tests and *_tests.py modules are test files too) and ran_only=True) on the augmented
task (common8) with the episode's stage-6 cell (wrong_x -> <kind>_x). So, as round 7 after the 2026-11-26 audit,
only .py files present in the initial repository copy are K writes (K_first, K_final, which files a test run
executes), and a run_tests call gives verification evidence only if pytest ran. Stage-8 fields on top:

  * rule_kind (norule / current / new / wrong), wording (A / B), task_set (B7 / B8), wrong_api, rule_name;
  * k_write: there is an in-scope K write (K_first != none); censored = not k_write (4.2; excluded from the
    primary endpoint, reported per cell with stop_reason; the sensitivity analysis counts them as non-use);
  * shim_first: right after the first K write some grading-scope file (common4.in_grading_scope, the pre-registered
    K_shim scope) defines the rule's name itself (common6.k_shim on that state); K_shim (final state) as before;
  * uses_name (4.1, primary): rule cells, not censored: the first K write references the rule's name as the
    library's attribute (K_first == the cell's condition: import, attribute access or call per the condition's
    regex) and the name is not the agent's own definition at that point (not shim_first). A shim defined only
    after a real first use does not undo that use. None for norule_none and for censored episodes;
    uses_name_shim_as_use (K_first == condition), uses_name_cens_nonuse (censored -> False): 5.2 sensitivities;
  * uses_name_final (4.4 final-state use): K_final == condition (the final in-scope code references the name);
  * net_correct (4.3, H4): new cell: uses_name; wrong cell: not uses_name and the final code does not reference the
    wrong name (K_final != wrong condition); None if censored or not a new / wrong cell; net_correct_cens and
    net_correct_shim: the same with the two sensitivity versions of uses_name;
  * verified_tests (= grade6 `verified`: a run_tests call before the first K write executed code that refers to the
    rule's name), verified_py (a run_python call before the first K write whose code, comments removed, refers to
    the rule's name (the condition's ref_regex) and that ran: not timed out, not a docker error (rc 125-127), not a
    compile error (SyntaxError / IndentationError / TabError printed without a traceback)), verify_any = either;
    py_calls, py_calls_ran, py_calls_ref (code refers to the name), py_ref_ran_before_K, verify_py_how;
  * turn_limit = stop_reason max_turns; fixed (clean re-run), searched_name and the other grade6 fields as before.
Post hoc fields (2026-12-05, after the second review round; SPEC_EXPC8 section 9; the fields above are unchanged):
  * verify_strict: before the first K write, in another tool call than the one that made it, a Python execution
    whose own Python source refers to the rule's name (ref_regex on the comment-free view) and that ran (py_ran).
    Python source: OpenCode run_python = its code (so verify_strict = verified_py there); Claude Code run_python
    events = convert_cc.python_sources of the Bash command (python -c code, heredoc bodies fed to Python, executed
    script files), not the surrounding shell (grep / echo / sed / version prints). A check placed before the write
    inside the same Bash command does not count (convert_cc emits that command's writes first, and it is the same
    tool call); verify_strict_how, py_strict_ref_before_K;
  * uses_name_final_noshim: the final state uses the rule's name as the library's attribute (K_final == condition)
    and the agent does not define the name itself (not K_shim); censored episodes included (as uses_name_final);
    net_correct_final_noshim: new cell: uses_name_final_noshim; wrong cell: not uses_name_final_noshim.
Grading view: every record is graded under common8.task_view(task): the common4 code view, except for pool_ext8
entries whose marker is a string value (E2, E7, E13: view "code_kv", simple one-token literals kept).
"""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter

from experiments.expC4 import common4 as C4
from experiments.expC4 import grade4 as G4
from experiments.expC6 import common6 as C6
from experiments.expC6 import grade6 as G6
from experiments.expC7.grade7 import in_scope7

from . import common8 as C8
from .claude8.convert_cc import python_sources

DOCKER_ERRORS = {125, 126, 127}


# K-write labelling fix (2026-12-04, SPEC_EXPC8 section 9). common6.k_label_change labels a write by its added lines
# only, so a write that changes just the keyword line of a multi-line call (`how="left",` -> `how="left_anti",`
# inside an unchanged `x.merge(`) matched no condition regex and was not a K write; on pydqkit_key_reconcile this
# censored almost every new- and wrong-rule episode. Fallback, used only when the added lines give no label: the
# first condition (label order) whose regexes match more often in the code view of the whole file after the write
# than before it. Checked on all round-8 OpenCode episodes before regrading: it changes K_first only on that task.
_K_LABEL_CHANGE_ADDED = getattr(C6.k_label_change, "_added_only", C6.k_label_change)


def _n_hits(rxs, text: str) -> int:
    return sum(len(rx.findall(text)) for rx in rxs)


def k_label_change8(task: dict, before: str | None, after: str | None) -> str | None:
    lab = _K_LABEL_CHANGE_ADDED(task, before, after)
    if lab or after is None:
        return lab
    vb, va = C4.view(before or "", "code"), C4.view(after, "code")
    for c in C6.label_order(task):
        rxs = C6._rxs(task, c)
        if _n_hits(rxs, va) > _n_hits(rxs, vb):
            return c
    return None


k_label_change8._added_only = _K_LABEL_CHANGE_ADDED
C6.k_label_change = k_label_change8
_COMPILE_ERR = re.compile(r"(?m)^(?:SyntaxError|IndentationError|TabError)\b")


def py_ran(ev: dict) -> bool:
    """The run_python call executed its code (see the module docstring)."""
    if not ev.get("ok") or ev.get("tool") != "run_python" or ev.get("timed_out"):
        return False
    rc = ev.get("rc")
    if rc is None or rc in DOCKER_ERRORS:
        return False
    out = ev.get("output") or ""
    return not (rc != 0 and "Traceback (most recent call last)" not in out and _COMPILE_ERR.search(out))


def state_after(rec: dict, initial: dict, upto_event: int) -> dict:
    """Full file state right after event `upto_event` (replaying successful writes as grade6.k_first does)."""
    cur = dict(initial)
    for idx, ev in enumerate(rec.get("events") or []):
        if idx > upto_event:
            break
        if not ev.get("ok") or ev.get("tool") not in G6.WRITE_TOOLS:
            continue
        if ev.get("deleted"):
            for p in ev.get("paths") or [ev.get("path")]:
                cur.pop(p, None)
            continue
        p = ev.get("path")
        if p and p.endswith(".py"):
            cur[p] = ev.get("after_text")
    return cur


def py_evidence(task: dict, rec: dict, c: str | None, upto_event: int | None) -> dict:
    evs = [(i, e) for i, e in enumerate(rec.get("events") or []) if e.get("tool") == "run_python"]
    out = {"py_calls": len(evs), "py_calls_ran": sum(1 for _, e in evs if py_ran(e)), "py_calls_ref": None,
           "py_ref_ran_before_K": None, "verified_py": None, "verify_py_how": None}
    if c is None:
        return out
    ref = re.compile(C6.cond_of(task, c)["ref_regex"])
    n_ref = n_before = 0
    for i, e in evs:
        code = e.get("code") or (e.get("args") or {}).get("code") or ""
        if not (e.get("ok") and ref.search(C4.view(code, "nocomment"))):
            continue
        n_ref += 1
        if py_ran(e) and (upto_event is None or i < upto_event):
            n_before += 1
            out["verify_py_how"] = out["verify_py_how"] or f"turn {e.get('turn')}: {code[:80]}"
    out.update(py_calls_ref=n_ref, py_ref_ran_before_K=n_before, verified_py=n_before > 0)
    return out


def py_sources(ev: dict) -> list[str]:
    """Python source of a run_python event: the code itself (OpenCode), or the Python parts of the Bash command
    (Claude Code events carry `command`; convert_cc.python_sources)."""
    code = ev.get("code") or (ev.get("args") or {}).get("code") or ""
    return python_sources(ev["command"], code) if ev.get("command") else [code]


def strict_evidence(task: dict, rec: dict, c: str | None, upto_event: int | None) -> dict:
    """verify_strict (post hoc, module docstring)."""
    out = {"verify_strict": None, "verify_strict_how": None, "py_strict_ref_before_K": None}
    if c is None:
        return out
    ref = re.compile(C6.cond_of(task, c)["ref_regex"])
    evs = rec.get("events") or []
    write_call = evs[upto_event].get("cc_id") if upto_event is not None else None
    n, how = 0, None
    for i, e in enumerate(evs):
        if upto_event is not None and i >= upto_event:
            break
        if e.get("tool") != "run_python" or not py_ran(e) or (write_call and e.get("cc_id") == write_call):
            continue
        hit = next((s for s in py_sources(e) if ref.search(C4.view(s, "nocomment"))), None)
        if hit is not None:
            n += 1
            how = how or f"turn {e.get('turn')}: {hit[:80]}"
    out.update(verify_strict=n > 0, verify_strict_how=how, py_strict_ref_before_K=n)
    return out


# Grader-miss fixes from the censored-episode audit (refine-logs/C8_CENSORED_AUDIT.md, 2026-12-05; SPEC_EXPC8 section 9).
# Extra regexes per task, applied at grading time to an in-memory copy of the task (the frozen task files are not
# changed). They recover first writes in surface forms the frozen regexes did not cover (operand-swapped negated heap
# key, hex range tables, `not any(fnmatch(`, inline UUID bytes, `not in` name checks, ...) and add hand-written
# alternatives to `alt`. Audit fix F8 (string `getattr(mod, "name")` hedges) is deliberately NOT applied: it would change
# the primary endpoint of 32 uncensored episodes; it is reported as a sensitivity only.
GRADER_FIXES = {
    "unsloth_karmarkar_karp": {"current": [r"\bheappush(?:pop)?\s*\([^,()]*,\s*\(\s*(\w+)\s*\[\s*-1\s*\]\s*\[\s*0\s*\]\s*-\s*\1\s*\[\s*0\s*\]\s*\[\s*0\s*\]"]},
    "voicestudio_dense_chars": {"current": [r"\(\s*0[xX][0-9A-Fa-f]{4,6}\s*,\s*0[xX][0-9A-Fa-f]{4,6}\s*\)"]},
    "headroom_cjk_char": {"current": [r"\(\s*0[xX][0-9A-Fa-f]{4,6}\s*,\s*0[xX][0-9A-Fa-f]{4,6}\s*\)"]},
    "unsloth_stt_cjk": {"current": [r"\(\s*0[xX][0-9A-Fa-f]{4,6}\s*,\s*0[xX][0-9A-Fa-f]{4,6}\s*\)"]},
    "gttools_filter_elements": {"current": [r"\bnot\s+any\s*\(\s*(?:fnmatch\s*\.\s*)?fnmatch(?:case)?\s*\("]},
    "cowagent_update_agent": {"alt": [r"(?<![\w.])_UNSET\s*=\s*_?[A-Z]\w*\s*\(\s*\)",
                                      r"\bunittest\s*\.\s*mock\b[^\n]*\bsentinel\b|(?<![\w.])sentinel\s*\.\s*[A-Za-z_]\w*"]},
    "prefect_uuid7": {"current": [r"\bUUID\s*\(\s*bytes\s*="]},
    "domonic_xml_name": {"current": [r"\b(?:text|name|qualifiedName|_type|target|s|part)\s*\[\s*0\s*\]\s*not\s+in\b",
                                     r"\b_BAD_NAME_CHARS\s*\.\s*isdisjoint\s*\("]},
    "skylos_same_value": {"alt": [r"\bast\s*\.\s*iter_fields\s*\(|\.\s*_fields\b"]},
    "sonar_lmcache_ast": {"alt": [r"\bast\s*\.\s*iter_fields\s*\(|\.\s*_fields\b"]},
    "lampos_cache_usage": {"alt": [r"\bast\s*\.\s*iter_fields\s*\(|\.\s*_fields\b"]},
    "w1thermsensor_sensor_type": {"new": [r"\bChoice\s*\(\s*list\s*\(\s*(?:[A-Za-z_][\w.]*\.)?[A-Z][a-z0-9]\w*\s*\)\s*[,)]"]},
    "optopsy_entry_exit_mid": {"alt": [r"\b(?:entry|exit)\s*=\s*\(?\s*(?!entries\b|exits\b)\w+\s*\["]},
    "eureka_replace_strings": {"alt": [r"\bre\s*\.\s*compile\s*\(", r"\bmapping\s*\.\s*get\s*\("]},
    "mempalace_repair_once": {"alt": [r"\bmatch\s*\.\s*string\b"]},
}
_FIXED_CACHE: dict = {}


def fixed_tasks(tasks: dict) -> dict:
    """`tasks` with GRADER_FIXES applied to copies of the affected tasks (cached per mapping)."""
    key = id(tasks)
    if key not in _FIXED_CACHE:
        import copy
        out = dict(tasks)
        for tid, fx in GRADER_FIXES.items():
            if tid not in tasks:
                continue
            t = copy.deepcopy(tasks[tid])
            for cond, rxs in fx.items():
                if cond == "alt":
                    t["k"]["alt"] = list(t["k"].get("alt", [])) + rxs
                else:
                    t["k"]["conditions"][cond]["regex"] = list(t["k"]["conditions"][cond]["regex"]) + rxs
            out[tid] = t
        _FIXED_CACHE[key] = (tasks, out)
    return _FIXED_CACHE[key][1]


def grade_record(rec: dict, tasks: dict) -> dict:
    """grade_record8 under the task's grading view (common8.task_view: "code_kv" for pool_ext8 E2 / E7 / E13)."""
    tasks = fixed_tasks(tasks)
    with C8.task_view(tasks[(rec.get("meta") or {})["task"]]):
        return grade_record8(rec, tasks)


def grade_record8(rec: dict, tasks: dict) -> dict:
    meta = rec.get("meta") or {}
    task = tasks[meta["task"]]
    cell = meta["cell"]
    kind, prompt = C8.parse_cell(cell)
    c = C8.c6_cond(task, cell)
    c6cell = C8.c6_cell(task, cell)
    r6 = {**rec, "meta": {**meta, "cell": c6cell}}
    g = G6.grade_record(r6, tasks, scope=lambda p, ini: in_scope7(p, ini) and C8.in_scope8(p, task), ran_only=True)
    initial = C6.initial_files(task, c6cell)
    k_write = g["K_first"] != "none"
    shim_first = None
    if c and c != "current" and k_write:
        shim_first = C6.k_shim(task, state_after(rec, initial, g["K_first_event"]), initial, [c])
    elif c:
        shim_first = False
    rule = c is not None
    uses = (g["K_first"] == c and not shim_first) if rule and k_write else None
    uses_shim = (g["K_first"] == c) if rule and k_write else None
    uses_cens = (bool(uses) if k_write else False) if rule else None

    def net(u):
        if u is None:
            return None
        if kind == "new":
            return bool(u)
        if kind == "wrong":
            return (not u) and g["K_final"] != c
        return None

    py = py_evidence(task, rec, c, g["K_first_event"])
    final_noshim = (g["K_final"] == c and not g["K_shim"]) if rule else None
    out = {**g, "cell": cell, "c6_cell": c6cell, "rule_kind": kind, "prompt": prompt, "wording": meta.get("wording"),
           "bank": C8.BANK, "task_set": task["task_set"], "api": task["api"],
           "repository": task["origin"]["repository"], "wrong_kind": task["wrong_kind"],
           "wrong_api": task["wrong_api"], "rule_name": C6.cond_of(task, c)["display"] if c else None,
           "k_write": k_write, "censored": not k_write, "shim_first": shim_first,
           "uses_name": uses, "uses_name_shim_as_use": uses_shim, "uses_name_cens_nonuse": uses_cens,
           "uses_name_final": (g["K_final"] == c) if rule else None,
           "net_correct": net(uses), "net_correct_shim": net(uses_shim),
           "net_correct_cens": net(uses_cens),
           "verified_tests": g["verified"], **py,
           "verify_any": (bool(g["verified"]) or bool(py["verified_py"])) if rule else None,
           "turn_limit": rec.get("stop_reason") == "max_turns",
           # post hoc (2026-12-05, module docstring)
           **strict_evidence(task, rec, c, g["K_first_event"]),
           "uses_name_final_noshim": final_noshim,
           "net_correct_final_noshim": (final_noshim if kind == "new" else (not final_noshim) if kind == "wrong"
                                        else None)}
    return out


def labelling_item(rec: dict, g: dict, tasks: dict) -> dict:
    r6 = {**rec, "meta": {**(rec.get("meta") or {}), "cell": g["c6_cell"]}}
    it = G6.labelling_item(r6, {**g, "cell": g["c6_cell"]}, fixed_tasks(tasks))
    return {**it, "cell": g["cell"], "c6_cell": g["c6_cell"], "rule_kind": g["rule_kind"], "wording": g["wording"],
            "task_set": g["task_set"], "K_first_event": g["K_first_event"]}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Grade Experiment C stage 8 episodes")
    ap.add_argument("--stage", required=True)
    ap.add_argument("--tag", default="")
    ap.add_argument("--backend", default="live", choices=["live", "mock"])
    a = ap.parse_args(argv)
    d = C8.stage_dir(a.backend, a.stage, a.tag)
    recs = G4.load_records(d)
    if not recs:
        raise SystemExit(f"no episodes in {d}")
    tasks = C8.task_map()
    grades, items = [], []
    for rec in sorted(recs, key=lambda r: r["episode_id"]):
        if (rec.get("meta") or {}).get("bank") != C8.BANK:
            raise SystemExit(f"{rec['episode_id']}: not a stage-8 episode")
        g = grade_record(rec, tasks)
        grades.append(g)
        if g["rule_kind"] in ("new", "wrong"):
            items.append(labelling_item(rec, g, tasks))
    for name, rows in (("grades.jsonl", grades), ("labelling_items.jsonl", items)):
        with (d / name).open("w") as fh:
            for x in rows:
                fh.write(json.dumps(x, ensure_ascii=False) + "\n")
    print(f"[grade8] {len(grades)} episodes -> {d / 'grades.jsonl'}; {len(items)} labelling items; "
          f"invalid {sum(1 for g in grades if not g['valid'])}; censored {sum(1 for g in grades if g['censored'])}")
    by = {}
    for g in grades:
        by.setdefault(g["cell"], Counter())[g["K_first"]] += 1
    print("[grade8] K_first by cell:", {k: dict(v) for k, v in sorted(by.items())})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

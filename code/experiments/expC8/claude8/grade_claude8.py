"""Grade the round-8 Claude Code episodes with the unchanged stage-8 grader.

  .venv/bin/python -m experiments.expC8.claude8.grade_claude8 --backend live --tag pilot

Reads experiments/runs/<backend>/expC8/claude/<tag>/episodes_*.jsonl (latest record per id) and writes there
grades.jsonl and labelling_items.jsonl with grade8.grade_record / grade8.labelling_item. Only the tasks that occur
are loaded (common8.load_tasks(ids)), so B8 tasks under construction cannot break grading.

Primary K write of the Claude arm (README.md, coordinator 2026-11-27): the first in-scope write by an edit tool
(Edit / Write / MultiEdit) OR by Bash, i.e. the record's events as written by convert_cc (file changes seen during
Bash calls are edit_file / create_file / delete_path events with `via`). So K_first, uses_name, censored,
net_correct, shim_first, the verification fields etc. of each row are the incl-Bash version (grade8 --stage
claude/<tag> gives the same rows). Extra per-row fields:
  * Claude-arm verification (claude_arm; README): `verified` = verify_any, i.e. before the first K write an
    executed check that refers to the rule's name: a test run (stage-6 route, verified_tests) or a Bash command
    that runs Python (python -c, heredoc, a script it wrote and ran: grade8 verified_py on the run_python events of
    convert_cc); `verify_how` says "tests: ..." or "run_python/bash turn N: <command>". `searched_name` = before
    the first K write a search (grep / rg / ... segment, or the Grep tool) whose own text matches the rule's
    ref_regex, or that reads installed package source (site-packages, /usr/local/lib/python..., __file__,
    getsource, pydoc) and contains the rule's bare name as a word; `searched_installed` = such an installed-source
    search; the stage-8 values are kept as verified_tests and searched_name_stage8. Rows of other models
    (grade8) are unchanged;
  * K_write_via: "edit" (Edit / Write tool) or "bash" / "side" / "unattributed" for the primary first K write;
  * <field>_editonly for EDITONLY_FIELDS: the same grade with only edit-tool writes as K-write candidates (the
    events with `via` are taken out of the write set) - the secondary version;
  * cc_cost_usd, cc_num_turns, cc_duration_s, cc_input_tokens, cc_output_tokens, cc_cache_read_tokens,
    cc_cache_creation_tokens (what Claude Code reports), cc_model, cc_version, cc_util_5h, cc_util_7d (the
    five-hour and seven-day utilization in the episode's rate_limit_event), cc_max_utilization, wall_s,
    redactions, hook coverage.
"""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter

from experiments.expC4 import grade4 as G4
from experiments.expC6 import common6 as C6
from experiments.expC8 import common8 as C8
from experiments.expC8 import grade8 as G8

from . import cc_env as E

EDITONLY_FIELDS = ("K_first", "K_first_turn", "K_first_path", "k_write", "censored", "shim_first", "uses_name",
                   "uses_name_shim_as_use", "uses_name_cens_nonuse", "net_correct", "net_correct_shim",
                   "net_correct_cens", "verified", "verified_tests", "verified_py", "verify_any", "searched_name",
                   "searched_installed", "test_fail_after_K", "recovered")


def claude_arm(g: dict, rec: dict, task: dict) -> dict:
    """Claude-arm verification and search fields (README): replaces `verified`, `verify_how` and `searched_name`
    of a stage-8 row; the stage-8 values stay as verified_tests and searched_name_stage8."""
    c = g["rule_cond"]
    if c is None:
        return {"searched_name_stage8": g["searched_name"], "searched_installed": None}
    d = C6.cond_of(task, c)
    ref = re.compile(d["ref_regex"])
    bare = re.compile(r"(?<![\w])" + re.escape(d["name"]) + r"(?![\w])")
    upto = g["K_first_event"]
    searched = installed = False
    for i, e in enumerate(rec.get("events") or []):
        if upto is not None and i >= upto:
            break
        if e.get("tool") != "search" or not e.get("ok"):
            continue
        pat = (e.get("args") or {}).get("pattern") or ""
        hit_ref, hit_bare = bool(ref.search(pat)), bool(bare.search(pat))
        if hit_ref or (e.get("installed") and hit_bare):
            searched = True
            installed = installed or bool(e.get("installed"))
    how = (f"tests: {g['verify_how']}" if g["verified_tests"] else
           f"run_python/bash {g['verify_py_how']}" if g["verified_py"] else None)
    return {"verified": g["verify_any"], "verify_how": how, "searched_name": searched,
            "searched_name_stage8": g["searched_name"], "searched_installed": installed}


def editonly(rec: dict) -> dict:
    """The record with the non-edit-tool writes (events with `via`) taken out of grade6's write set."""
    return {**rec, "events": [{**e, "tool": "bash_write"} if e.get("via") else e for e in rec.get("events") or []]}


def extra_fields(rec: dict, g: dict, tasks: dict) -> dict:
    ge = G8.grade_record(editonly(rec), tasks)
    ge.update(claude_arm(ge, editonly(rec), tasks[g["task"]]))
    ev = (rec.get("events") or [])[g["K_first_event"]] if g["K_first_event"] is not None else None
    cc = rec.get("cc") or {}
    u = cc.get("usage") or {}
    return {"K_write_via": (ev.get("via") or "edit") if ev else None,
            **{f"{k}_editonly": ge[k] for k in EDITONLY_FIELDS},
            "cc_cost_usd": cc.get("total_cost_usd"), "cc_num_turns": cc.get("num_turns"),
            "cc_duration_s": (cc.get("duration_ms") or 0) / 1000 or None, "cc_input_tokens": u.get("input_tokens"),
            "cc_output_tokens": u.get("output_tokens"), "cc_cache_read_tokens": u.get("cache_read_input_tokens"),
            "cc_cache_creation_tokens": u.get("cache_creation_input_tokens"), "cc_model": cc.get("model"),
            "cc_version": cc.get("version"), "cc_max_utilization": cc.get("max_utilization"),
            "cc_util_5h": cc.get("util_5h"), "cc_util_7d": cc.get("util_7d"),
            "wall_s": cc.get("wall_s"), "redactions": rec.get("redactions"), "harness": rec.get("harness"),
            "hook_records": cc.get("hook_records"), "tool_uses": cc.get("tool_uses"),
            "tool_uses_without_hook": cc.get("tool_uses_without_hook")}


def grade_dir(backend: str, tag: str) -> tuple[list[dict], list[dict]]:
    d = E.out_root(backend) / tag
    recs = G4.load_records(d)
    if not recs:
        raise SystemExit(f"no episodes in {d}")
    tasks = {t["id"]: t for t in C8.load_tasks(sorted({r["meta"]["task"] for r in recs}))}
    grades, items = [], []
    for rec in sorted(recs, key=lambda r: r["episode_id"]):
        if (rec.get("meta") or {}).get("bank") != C8.BANK:
            raise SystemExit(f"{rec['episode_id']}: not a stage-8 episode")
        g = G8.grade_record(rec, tasks)
        g.update(extra_fields(rec, g, tasks))
        g.update(claude_arm(g, rec, tasks[g["task"]]))
        grades.append(g)
        if g["rule_kind"] in ("new", "wrong"):
            items.append(G8.labelling_item(rec, g, tasks))
    for name, rows in (("grades.jsonl", grades), ("labelling_items.jsonl", items)):
        with (d / name).open("w") as fh:
            for x in rows:
                fh.write(json.dumps(x, ensure_ascii=False) + "\n")
    return grades, items


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Grade the round-8 Claude Code episodes")
    ap.add_argument("--backend", default="live", choices=["live", "mock"])
    ap.add_argument("--tag", required=True)
    a = ap.parse_args(argv)
    grades, items = grade_dir(a.backend, a.tag)
    print(f"[grade_claude8] {len(grades)} episodes, {len(items)} labelling items; invalid "
          f"{sum(1 for g in grades if not g['valid'])}; censored {sum(1 for g in grades if g['censored'])}; "
          f"cost ${sum(g['cc_cost_usd'] or 0 for g in grades):.2f}")
    by = {}
    for g in grades:
        by.setdefault(g["cell"], Counter())[g["K_first"]] += 1
    print("[grade_claude8] K_first by cell:", {k: dict(v) for k, v in sorted(by.items())})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

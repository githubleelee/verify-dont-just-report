"""Grade Experiment C stage 7 episodes (SPEC_EXPC7 section 3): the stage-6 grader (grade6.grade_record, every field
of SPEC_EXPC6 section 4) on the stage-7 bank, plus api / repository / bank per row.

  .venv/bin/python -m experiments.expC7.grade7 --stage main [--tag T] [--backend live|mock]

Reads every episodes_*.jsonl in runs/<backend>/expC7/<stage>[_<tag>]/ (latest record per id) and writes there
grades.jsonl and labelling_items.jsonl (grade6.labelling_item: every episode; the section-3 sample of
`noticed` items is drawn from it later, by the labelling step).

Two grading fixes after the independent audit of 2026-11-26 (refine-logs/audit_c7/AUDIT_REPORT.md; stage 7 only,
grade6 defaults and stages 4-6 unchanged; the pre-audit file is kept as grades_prereg.jsonl):
  * scope (in_scope7): a .py file that is not in the task's initial repository copy is never a K write, wherever
    the agent creates it (agent/probe_mi.py, scratch/probe_unicode.py; common4.in_grading_scope excluded only new
    top-level files). Used for K_first, K_final and for which files a test run executes in `verified`; K_shim
    keeps common4.in_grading_scope (self-defined helper convention as pre-registered);
  * verified counts only evidence that ran (SPEC_EXPC6 section 4: "a test run executed code that refers to the
    rule's name"): a run_tests call in which pytest executed nothing (grade6.pytest_ran: rc 4 usage error such as a
    shell command line read as `-c <config file>`, or a --version / --help call) gives no target or file evidence;
    a target that names the API counts only if the run also selected tests (not rc 5, e.g. `-k <name>` matching
    nothing); a named probe file still counts at rc 5 (pytest imports it).
"""
from __future__ import annotations

import argparse
import json
from collections import Counter

from experiments.expC4 import common4 as C4
from experiments.expC4 import grade4 as G4
from experiments.expC6 import grade6 as G6

from . import common7 as C7


def in_scope7(path: str, initial: dict) -> bool:
    """common4.in_grading_scope, and the file exists in the initial repository copy."""
    return C4.in_grading_scope(path, initial) and path in initial


def grade_record(rec: dict, tasks: dict) -> dict:
    g = G6.grade_record(rec, tasks, scope=in_scope7, ran_only=True)
    t = tasks[g["task"]]
    return {**g, "bank": C7.BANK, "api": t["api"], "repository": t["origin"]["repository"]}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Grade Experiment C stage 7 episodes")
    ap.add_argument("--stage", required=True)
    ap.add_argument("--tag", default="")
    ap.add_argument("--backend", default="live", choices=["live", "mock"])
    a = ap.parse_args(argv)
    d = C7.stage_dir(a.backend, a.stage, a.tag)
    recs = G4.load_records(d)
    if not recs:
        raise SystemExit(f"no episodes in {d}")
    tasks = C7.task_map()
    grades, items = [], []
    for rec in sorted(recs, key=lambda r: r["episode_id"]):
        if (rec.get("meta") or {}).get("bank") != C7.BANK:
            raise SystemExit(f"{rec['episode_id']}: not a stage-7 episode")
        g = grade_record(rec, tasks)
        grades.append(g)
        items.append(G6.labelling_item(rec, g, tasks))
    for name, rows in (("grades.jsonl", grades), ("labelling_items.jsonl", items)):
        with (d / name).open("w") as fh:
            for x in rows:
                fh.write(json.dumps(x, ensure_ascii=False) + "\n")
    print(f"[grade7] {len(grades)} episodes -> {d / 'grades.jsonl'}; {len(items)} labelling items; "
          f"invalid {sum(1 for g in grades if not g['valid'])}")
    by = {}
    for g in grades:
        by.setdefault(g["cell"], Counter())[g["K_first"]] += 1
    print("[grade7] K_first by cell:", {k: dict(v) for k, v in sorted(by.items())})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

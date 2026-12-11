"""SPEC_EXPC8 section 5.5: the Claude Code arm through analyze8's estimators, as its own Holm family of 4.

  .venv/bin/python -m experiments.expC8.claude8.analyze_claude8 [--tag main]

Reads runs/live/expC8/claude/<tag>/grades.jsonl (grade_claude8) and labels_claude.jsonl there when it exists; writes
runs/live/expC8_tables_claude_<tag>.md and expC8_summary_claude_<tag>.json. Same tests, bootstrap, robustness and
cell tables as analyze8; the model lists are swapped so that Holm runs over H1-H4 of this arm only. Refuses unless all
1,856 design episodes are graded and none ended on a stop.
"""
from __future__ import annotations

import argparse
import json

from experiments.common import config
from experiments.expC8 import analyze8 as A
from experiments.expC8 import common8 as C8

MODEL = "claude-code-opus"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--tag", default="main")
    a = ap.parse_args(argv)
    C8.MODELS = (MODEL,)
    C8.CONFIRMATORY_MODELS = (MODEL,)
    C8.SECONDARY_MODELS = ()
    C8.DESIGN = {MODEL: {"cells": C8.CELLS, "reps": (0, 1, 2, 3)}}
    d = C8.stage_dir("live", "claude", "") / a.tag
    grades = A.read_jsonl(d / "grades.jsonl")
    tasks = C8.task_map()
    probs = C8.frozen_problems()
    if probs:
        raise SystemExit("live analysis needs the frozen bank:\n  " + "\n  ".join(probs))
    comp = A.completeness(grades, tasks, "claude", a.tag)
    if not comp[MODEL]["complete"]:
        raise SystemExit(f"no interim look: {comp}")
    # SPEC_EXPC8 5.3 probe split for this arm (added 2026-12-04): Claude's own probe answers (probe_claude8,
    # collected before its episodes), classified like probe8.
    cp = C8.stage_dir("live", "claude", "") / "probe" / "classes_claude.json"
    classes = json.loads(cp.read_text()) if cp.exists() else None
    summary, L = A.analyze(grades, tasks, "live", "claude", a.tag, classes, A.load_labels(d))
    root = config.RUNS_DIR / "live"
    (root / f"expC8_tables_claude_{a.tag}.md").write_text("\n".join(L) + "\n")
    (root / f"expC8_summary_claude_{a.tag}.json").write_text(json.dumps(summary, indent=1, default=str))
    print(f"[analyze_claude8] wrote {root / f'expC8_tables_claude_{a.tag}.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

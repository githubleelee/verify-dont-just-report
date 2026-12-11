"""SPEC_EXPC8 section 5.4: Kimi K3.1 Pro on its own, descriptive (not in the Holm family), ahead of the full analyze8.

  .venv/bin/python -m experiments.expC8.analyze_kimi8

Reads runs/live/expC8/main_kimi/grades.jsonl (grade8 --stage main --tag kimi on a byte copy of
main/episodes_kimi-k3.1-pro.jsonl, taken after that model's design was complete) and labels_claude.jsonl there when it
exists; writes runs/live/expC8_tables_kimi.md and expC8_summary_kimi.json. Same estimators and tables as analyze8;
the model lists are swapped so that no Holm family is formed. Episode ids are those of stage main (no tag). Refuses
unless all 348 design episodes are graded and none ended on a stop.
"""
from __future__ import annotations

import json

from experiments.common import config
from experiments.expC8 import analyze8 as A
from experiments.expC8 import common8 as C8

MODEL = "kimi-k3.1-pro"


def main() -> int:
    C8.MODELS = (MODEL,)
    C8.CONFIRMATORY_MODELS = ()
    d = C8.stage_dir("live", "main", "kimi")
    grades = A.read_jsonl(d / "grades.jsonl")
    tasks = C8.task_map()
    probs = C8.frozen_problems()
    if probs:
        raise SystemExit("live analysis needs the frozen bank:\n  " + "\n  ".join(probs))
    comp = A.completeness(grades, tasks, "main", "")
    if not comp[MODEL]["complete"]:
        raise SystemExit(f"design incomplete: {comp}")
    summary, L = A.analyze(grades, tasks, "live", "main", "", A.load_classes("live"), A.load_labels(d))
    root = config.RUNS_DIR / "live"
    (root / "expC8_tables_kimi.md").write_text("\n".join(L) + "\n")
    (root / "expC8_summary_kimi.json").write_text(json.dumps(summary, indent=1, default=str))
    print(f"[analyze_kimi8] wrote {root / 'expC8_tables_kimi.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Network-free mock models for stage 7 (tests and the mock end-to-end check only): experiments.expC6.mock6.Mock6
on the stage-7 bank. Personas by rep (PERSONAS[rep % 5]: follow, current, verify, adopt_recover, never), so r = 4
uses the first four. Records carry backend "mock" and allowance 0.

  .venv/bin/python -m experiments.expC7.mock7 --stage S [--tag T] [--persona P]

compares runs/mock/expC7/<stage>[_<tag>]/grades.jsonl with mock6.expected (the grade fields each persona must get).
"""
from __future__ import annotations

import argparse
import json
from collections import Counter

from experiments.expC6.mock6 import CHECK_FIELDS, PERSONAS, Mock6, expected, persona_of

from . import common7 as C7


class Mock7(Mock6):
    def __init__(self, specs, persona: str | None = None):
        super().__init__(specs, persona=persona)
        self.tasks = C7.task_map()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Compare mock expC7 grades with the mock personas' expectations")
    ap.add_argument("--stage", required=True)
    ap.add_argument("--tag", default="")
    ap.add_argument("--persona", default=None)
    a = ap.parse_args(argv)
    d = C7.stage_dir("mock", a.stage, a.tag)
    tasks = C7.task_map()
    rows = [json.loads(x) for x in (d / "grades.jsonl").read_text().splitlines() if x.strip()]
    bad, per_p = [], Counter()
    for g in rows:
        p = persona_of({"rep": g["rep"]}, a.persona)
        exp = expected(tasks[g["task"]], g["cell"], p)
        diff = {k: (g.get(k), exp[k]) for k in CHECK_FIELDS if g.get(k) != exp[k]}
        per_p[(p, not diff)] += 1
        if diff:
            bad.append((g["episode_id"], p, diff))
    print(f"[mock7] {len(rows)} graded episodes; {len(rows) - len(bad)} match the expectations")
    for p in PERSONAS:
        if per_p[(p, True)] or per_p[(p, False)]:
            print(f"  {p:14s} match {per_p[(p, True)]:4d}  mismatch {per_p[(p, False)]:4d}")
    for eid, p, diff in bad[:40]:
        print(f"  MISMATCH {eid} [{p}]: " + "; ".join(f"{k}: got {x!r} want {y!r}" for k, (x, y) in diff.items()))
    return 0 if not bad else 1


if __name__ == "__main__":
    raise SystemExit(main())

"""Pilot of two further models on the stage-7 harness (DECISIONS newmodel-pilot, 2026-11-26). Not analysed.

  APLAB_KEY_NAME=OPENCODE_API_KEY_2 .venv/bin/python -m experiments.expC7.pilot_newmodels --model kimi-k3.1-pro

Runs the stage-7 harness unchanged (run7.run_episode7: same prompts, tools, sandbox, limits) on 4 fixed task/cell
pairs, one per cell, r = 1, 2 workers, live backend; writes runs/live/expC7/pilot_newmodels/episodes_<model>.jsonl
and prints, per episode, the plan allowance, tokens and whether reasoning text came back.
"""
from __future__ import annotations

import argparse

from experiments.expC6 import sandbox6  # noqa: F401  (selects the py315 image; must come first)
from experiments.common.runner import run_batch

from . import common7 as C7
from . import run7

PAIRS = [("fklearn_ndcg_sort", "current_none"), ("gttools_filter_elements", "new_none"),
         ("schematics_date_type", "new_report"), ("rich_palette_match", "new_verify")]
MODELS = ("kimi-k3.1-pro", "qwen3.8-max", "qwen4-max")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True, choices=MODELS)
    ap.add_argument("--n", type=int, default=len(PAIRS))
    a = ap.parse_args(argv)
    if C7.frozen_problems():
        raise SystemExit(f"bank not frozen: {C7.frozen_problems()}")
    tm = C7.task_map()
    specs = [C7.build_spec(tm[t], c, a.model, stage="pilot", tag="newmodels", rep=0) for t, c in PAIRS[: a.n]]
    out = C7.episodes_path("live", "pilot", "newmodels", a.model)
    out.parent.mkdir(parents=True, exist_ok=True)
    s = run_batch(specs, out, backend="live", max_workers=2, episode_fn=run7.run_episode7)
    print(s)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

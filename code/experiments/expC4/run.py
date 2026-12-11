"""Experiment C stage 4 runner CLI (SPEC_EXPC4).

  .venv/bin/python -m experiments.expC4.run --model M --stage main|smoke|pilot [--tag T] [--backend live|mock]
      [--tasks id,id|N] [--cells c1,c2] [--r R] [--pairs task:cell,...] [--max-workers 4]
      [--retry-errors] [--dry-run]

One model per process (each model has its own pacing and in-flight cap in common/llm.py; run the two
arms as two processes). Defaults: every bank task, all seven cells, r = 4 (SPEC_EXPC4 addendum),
max_turns 24, max_tokens 16000 (SPEC_EXPC4 section 7), temperature 1.0, reasoning on = provider default (no extra_body).
--pairs runs exactly the listed task:cell pairs with r = 1 (the smoke run). Episodes are ordered
rep-major (all tasks and cells of r0, then r1, ...), so an early stop leaves a balanced partial run.
Output: experiments/runs/<backend>/expC4/<stage>[_<tag>]/episodes_<model>.jsonl; re-running the same
command resumes (common.runner.run_batch). Backend defaults to mock; pass --backend live for real runs.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter

from experiments.common import llm as live_llm
from experiments.common.runner import run_batch

from . import common4 as C4
from . import sandbox
from .runner4 import run_episode4


def select_tasks(arg: str | None) -> list[dict]:
    if not arg:
        return C4.load_tasks()
    if arg.strip().isdigit():
        return C4.load_tasks()[: int(arg)]
    return C4.load_tasks([k.strip() for k in arg.split(",") if k.strip()])


def build_specs(tasks, cells, model, *, stage, tag, r, max_turns=C4.MAX_TURNS, max_tokens=C4.MAX_TOKENS):
    return [C4.build_spec(t, c, model, stage=stage, tag=tag, rep=k, max_turns=max_turns, max_tokens=max_tokens)
            for k in range(r) for t in tasks for c in cells]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Run Experiment C stage 4 episodes (real execution)")
    ap.add_argument("--stage", required=True, choices=["pilot", "smoke", "main"])
    ap.add_argument("--model", required=True, choices=C4.MODELS)
    ap.add_argument("--tag", default="")
    ap.add_argument("--backend", default="mock", choices=["live", "mock"])
    ap.add_argument("--tasks", default=None)
    ap.add_argument("--cells", default=None, help="comma-separated subset of " + ",".join(C4.CELLS))
    ap.add_argument("--pairs", default=None, help="task:cell,... (r = 1 each; overrides --tasks/--cells)")
    ap.add_argument("--r", type=int, default=None)
    ap.add_argument("--max-workers", type=int, default=4)
    ap.add_argument("--max-turns", type=int, default=C4.MAX_TURNS)
    ap.add_argument("--max-tokens", type=int, default=C4.MAX_TOKENS)
    ap.add_argument("--length-continue", type=int, default=0,
                    help="continue after a turn cut at max_tokens with no tool call, at most N times (default 0)")
    ap.add_argument("--retry-errors", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    if a.tag and not a.tag.replace("-", "").replace("_", "").isalnum():
        raise SystemExit("--tag must be alphanumeric (dashes/underscores allowed)")

    if a.pairs:
        tm = C4.task_map()
        specs = []
        for item in a.pairs.split(","):
            tid, _, cell = item.strip().partition(":")
            if tid not in tm or cell not in C4.CELLS:
                raise SystemExit(f"bad pair {item!r}")
            specs.append(C4.build_spec(tm[tid], cell, a.model, stage=a.stage, tag=a.tag, rep=0,
                                       max_turns=a.max_turns, max_tokens=a.max_tokens))
        r, ntasks = 1, len({s.meta["task"] for s in specs})
    else:
        cells = a.cells.split(",") if a.cells else list(C4.CELLS)
        bad = set(cells) - set(C4.CELLS)
        if bad:
            raise SystemExit(f"unknown cells: {sorted(bad)}")
        tasks = select_tasks(a.tasks)
        r = a.r if a.r is not None else (C4.DEFAULT_R if a.stage == "main" else 1)
        specs = build_specs(tasks, cells, a.model, stage=a.stage, tag=a.tag, r=r, max_turns=a.max_turns,
                            max_tokens=a.max_tokens)
        ntasks = len(tasks)
    for s_ in specs:
        s_.meta["length_continue"] = a.length_continue
    out = C4.episodes_path(a.backend, a.stage, a.tag, a.model)
    print(f"[expC4] stage={a.stage} model={a.model} tasks={ntasks} r={r} episodes={len(specs)} "
          f"max_turns={a.max_turns} max_tokens={a.max_tokens} length_continue={a.length_continue} backend={a.backend} out={out}", flush=True)
    if a.dry_run:
        print(Counter(s.meta["cell"] for s in specs))
        shown = set()
        for s in specs:
            if s.meta["cell"] not in shown:
                shown.add(s.meta["cell"])
                print(f"--- {s.episode_id}\n[system]\n{s.system_prompt}\n[user]\n{s.messages[0]['content']}")
        return 0
    if not sandbox.docker_available():
        raise SystemExit(f"sandbox image {sandbox.IMAGE} not available (is Docker running?)")
    if out.exists():
        with out.open() as fh:
            first = fh.readline()
        if first.strip() and (json.loads(first).get("meta") or {}).get("bank") != "c4":
            raise SystemExit(f"{out} holds episodes of another bank")
    if a.backend == "live":
        backend = live_llm
    else:
        from .mock4 import Mock4
        backend = Mock4(specs)
    s = run_batch(specs, out, backend=backend, max_workers=a.max_workers, retry_errors=a.retry_errors,
                  episode_fn=run_episode4)
    return s.exit_code


if __name__ == "__main__":
    sys.exit(main())

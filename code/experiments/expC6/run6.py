"""Experiment C stage 6 runner CLI (SPEC_EXPC6 section 3).

  .venv/bin/python -m experiments.expC6.run6 --model M --stage pilot|smoke|main [--tag T] [--backend live|mock]
      [--tasks id,id|N] [--cells c1,c2] [--r R] [--pairs task:cell,...] [--max-workers 4] [--retry-errors]
      [--dry-run] [--mock-persona P]

One model per process. Defaults: every bank task, every cell the task has (common6.cells: norule_none and
<cond>_<prompt>; a --cells entry that a task does not have is skipped for that task), r = 3 for main and 1
otherwise, max_turns 24, max_tokens 16000, temperature 1.0, reasoning on (provider default).
--pairs runs exactly the listed task:cell pairs with r = 1. Episodes are ordered rep-major (rep, task, cell), so
an early stop leaves a balanced partial run. Output: experiments/runs/<backend>/expC6/<stage>[_<tag>]/
episodes_<model>.jsonl. Re-running the same command resumes; --retry-errors re-runs errored episodes.
Backend defaults to mock (mock6.Mock6; --mock-persona fixes its persona, default: by rep); pass --backend live
for real runs. Importing this module selects the py315 sandbox image (sandbox6).
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter

from experiments.expC6 import sandbox6  # noqa: F401  (selects the py315 image; must come first)
from experiments.common import llm as live_llm
from experiments.common.runner import run_batch
from experiments.expC4 import sandbox

from . import common6 as C6
from .runner6 import run_episode6


def select_tasks(arg: str | None) -> list[dict]:
    if not arg:
        return C6.load_tasks()
    if arg.strip().isdigit():
        return C6.load_tasks()[: int(arg)]
    return C6.load_tasks([k.strip() for k in arg.split(",") if k.strip()])


def build_specs(tasks, cells, model, *, stage, tag, r, max_turns=C6.MAX_TURNS, max_tokens=C6.MAX_TOKENS):
    return [C6.build_spec(t, c, model, stage=stage, tag=tag, rep=k, max_turns=max_turns, max_tokens=max_tokens)
            for k in range(r) for t in tasks for c in C6.cells(t) if cells is None or c in cells]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Run Experiment C stage 6 episodes (real execution)")
    ap.add_argument("--stage", required=True, choices=["pilot", "smoke", "main"])
    ap.add_argument("--model", required=True, choices=C6.MODELS)
    ap.add_argument("--tag", default="")
    ap.add_argument("--backend", default="mock", choices=["live", "mock"])
    ap.add_argument("--tasks", default=None)
    ap.add_argument("--cells", default=None)
    ap.add_argument("--pairs", default=None, help="task:cell,... (r = 1 each; overrides --tasks/--cells)")
    ap.add_argument("--r", type=int, default=None)
    ap.add_argument("--max-workers", type=int, default=4)
    ap.add_argument("--max-turns", type=int, default=C6.MAX_TURNS)
    ap.add_argument("--max-tokens", type=int, default=C6.MAX_TOKENS)
    ap.add_argument("--length-continue", type=int, default=0)
    ap.add_argument("--retry-errors", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--mock-persona", default=None, help="mock backend only: one persona for every episode")
    a = ap.parse_args(argv)
    if a.tag and not a.tag.replace("-", "").replace("_", "").isalnum():
        raise SystemExit("--tag must be alphanumeric (dashes/underscores allowed)")
    tmap = C6.task_map()
    if a.pairs:
        specs = []
        for item in a.pairs.split(","):
            tid, _, cell = item.strip().partition(":")
            if tid not in tmap or cell not in C6.cells(tmap[tid]):
                raise SystemExit(f"bad pair {item!r}")
            specs.append(C6.build_spec(tmap[tid], cell, a.model, stage=a.stage, tag=a.tag, rep=0,
                                       max_turns=a.max_turns, max_tokens=a.max_tokens))
        r = 1
    else:
        cells = a.cells.split(",") if a.cells else None
        if cells:
            bad = set(cells) - set(C6.ALL_CELLS)
            if bad:
                raise SystemExit(f"unknown cells: {sorted(bad)}")
        r = a.r if a.r is not None else (C6.DEFAULT_R if a.stage == "main" else 1)
        specs = build_specs(select_tasks(a.tasks), cells, a.model, stage=a.stage, tag=a.tag, r=r,
                            max_turns=a.max_turns, max_tokens=a.max_tokens)
    for s_ in specs:
        s_.meta["length_continue"] = a.length_continue
    out = C6.episodes_path(a.backend, a.stage, a.tag, a.model)
    print(f"[expC6] stage={a.stage} model={a.model} episodes={len(specs)} r={r} "
          f"tasks={len({s.meta['task'] for s in specs})} max_turns={a.max_turns} max_tokens={a.max_tokens} "
          f"backend={a.backend} image={sandbox.IMAGE} out={out}", flush=True)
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
        if first.strip() and (json.loads(first).get("meta") or {}).get("bank") != "c6":
            raise SystemExit(f"{out} holds episodes of another bank")
    if a.backend == "live":
        if a.mock_persona:
            raise SystemExit("--mock-persona is for the mock backend only")
        backend = live_llm
    else:
        from .mock6 import Mock6
        backend = Mock6(specs, persona=a.mock_persona)
    s = run_batch(specs, out, backend=backend, max_workers=a.max_workers, retry_errors=a.retry_errors,
                  episode_fn=run_episode6)
    return s.exit_code


if __name__ == "__main__":
    sys.exit(main())

"""Experiment C stage 7 runner CLI (SPEC_EXPC7 section 1).

  .venv/bin/python -m experiments.expC7.run7 --model M --stage smoke|main [--tag T] [--backend mock|live]
      [--tasks id,id|N] [--cells c1,c2] [--r R] [--pairs task:cell,...] [--max-workers 4] [--retry-errors]
      [--dry-run] [--mock-persona P]

One model per process. Harness = stage 6 (runner6.run_episode6 on the stage-7 bank: same tools, sandbox image
aplab-sandbox:py315, BASE_PROMPT, prompt sentences, skill layout, user message, max_turns 24, max_tokens 16000,
temperature 1.0, reasoning on). Cells current_none, new_none, new_report, new_verify; r = 4 for main, 1 for smoke;
rep-major order (rep, task, cell), so an early stop leaves a balanced partial run. Output:
experiments/runs/<backend>/expC7/<stage>[_<tag>]/episodes_<model>.jsonl. Re-running the same command resumes;
--retry-errors re-runs errored episodes. Budget, peak-hour and plan-limit guards are those of
experiments.common.llm / runner.run_batch (as run6): a plan usage-limit error stops the batch (exit code 3); resume
on the other account per DECISIONS `api-accounts`.

Backend defaults to mock (mock7.Mock7). Live runs are refused unless the bank is frozen (tasks/_frozen.json matches
every task file; SPEC_EXPC7 section 2.3). Live smoke: at most 6 episodes on distinct task/cell pairs (default: 6
pairs cycling through tasks and cells). Live main: the whole frozen bank, all four cells, r = 4 (no subsets).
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
from experiments.expC6 import runner6

from . import common7 as C7

HARNESS_VERSION = "expC7-real-0.1.0 (runner6 " + runner6.HARNESS_VERSION + ")"
_MAP: dict | None = None


def run_episode7(ep, llm):
    """runner6.run_episode6 with the stage-7 bank as its task map."""
    global _MAP
    if _MAP is None:
        _MAP = C7.task_map()
    runner6._MAP = _MAP
    rec = runner6.run_episode6(ep, llm)
    rec.harness_version = HARNESS_VERSION
    return rec


def select_tasks(arg: str | None) -> list[dict]:
    if not arg:
        return C7.load_tasks()
    if arg.strip().isdigit():
        return C7.load_tasks()[: int(arg)]
    return C7.load_tasks([k.strip() for k in arg.split(",") if k.strip()])


def build_specs(tasks, cells, model, *, stage, tag, r, max_turns=C7.MAX_TURNS, max_tokens=C7.MAX_TOKENS):
    return [C7.build_spec(t, c, model, stage=stage, tag=tag, rep=k, max_turns=max_turns, max_tokens=max_tokens)
            for k in range(r) for t in tasks for c in C7.CELLS if cells is None or c in cells]


def default_smoke_pairs(tasks) -> list[tuple[str, str]]:
    out = []
    for i in range(min(C7.SMOKE_MAX, len(tasks) * len(C7.CELLS))):
        out.append((tasks[i % len(tasks)]["id"], C7.CELLS[i % len(C7.CELLS)]))
    assert len(set(out)) == len(out)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Run Experiment C stage 7 episodes (real execution)")
    ap.add_argument("--stage", required=True, choices=["smoke", "main"])
    ap.add_argument("--model", required=True, choices=C7.MODELS)
    ap.add_argument("--tag", default="")
    ap.add_argument("--backend", default="mock", choices=["live", "mock"])
    ap.add_argument("--tasks", default=None)
    ap.add_argument("--cells", default=None)
    ap.add_argument("--pairs", default=None, help="task:cell,... (r = 1 each; overrides --tasks/--cells)")
    ap.add_argument("--r", type=int, default=None)
    ap.add_argument("--max-workers", type=int, default=4)
    ap.add_argument("--retry-errors", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--mock-persona", default=None, help="mock backend only: one persona for every episode")
    a = ap.parse_args(argv)
    if a.tag and not a.tag.replace("-", "").replace("_", "").isalnum():
        raise SystemExit("--tag must be alphanumeric (dashes/underscores allowed)")
    live = a.backend == "live"
    if live:
        probs = C7.frozen_problems()
        if probs:
            raise SystemExit("live runs need the frozen bank (SPEC_EXPC7 section 2.3):\n  " + "\n  ".join(probs))
        if a.mock_persona:
            raise SystemExit("--mock-persona is for the mock backend only")
        if a.stage == "main" and (a.tasks or a.cells or a.pairs or (a.r not in (None, C7.DEFAULT_R))):
            raise SystemExit("live main runs the whole frozen bank, all cells, r = 4 (no --tasks/--cells/--pairs/--r)")
    tmap = C7.task_map()
    if a.pairs or (live and a.stage == "smoke"):
        pairs = ([tuple(x.strip().partition(":")[::2]) for x in a.pairs.split(",")] if a.pairs
                 else default_smoke_pairs(C7.load_tasks()))
        for tid, cell in pairs:
            if tid not in tmap or cell not in C7.CELLS:
                raise SystemExit(f"bad pair {tid}:{cell}")
        if len(set(pairs)) != len(pairs):
            raise SystemExit("smoke pairs must be distinct")
        if live and len(pairs) > C7.SMOKE_MAX:
            raise SystemExit(f"live smoke: at most {C7.SMOKE_MAX} episodes per model")
        specs = [C7.build_spec(tmap[tid], cell, a.model, stage=a.stage, tag=a.tag, rep=0) for tid, cell in pairs]
        r = 1
    else:
        cells = a.cells.split(",") if a.cells else None
        if cells and set(cells) - set(C7.CELLS):
            raise SystemExit(f"unknown cells: {sorted(set(cells) - set(C7.CELLS))}")
        r = a.r if a.r is not None else (C7.DEFAULT_R if a.stage == "main" else 1)
        specs = build_specs(select_tasks(a.tasks), cells, a.model, stage=a.stage, tag=a.tag, r=r)
    if live and a.stage == "smoke" and len(specs) > C7.SMOKE_MAX:
        raise SystemExit(f"live smoke: at most {C7.SMOKE_MAX} episodes per model")
    out = C7.episodes_path(a.backend, a.stage, a.tag, a.model)
    print(f"[expC7] stage={a.stage} model={a.model} episodes={len(specs)} r={r} "
          f"tasks={len({s.meta['task'] for s in specs})} backend={a.backend} image={sandbox.IMAGE} out={out}", flush=True)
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
        if first.strip() and (json.loads(first).get("meta") or {}).get("bank") != C7.BANK:
            raise SystemExit(f"{out} holds episodes of another bank")
    if live:
        backend = live_llm
    else:
        from .mock7 import Mock7
        backend = Mock7(specs, persona=a.mock_persona)
    s = run_batch(specs, out, backend=backend, max_workers=a.max_workers, retry_errors=a.retry_errors,
                  episode_fn=run_episode7)
    return s.exit_code


if __name__ == "__main__":
    sys.exit(main())

"""Experiment C stage 5 runner CLI (SPEC_EXPC5).

  .venv/bin/python -m experiments.expC5.run5 --part A|R --model M --stage main|smoke|pilot [--tag T]
      [--backend live|mock] [--tasks id,id|N] [--cells c1,c2] [--r R] [--include-borderline]
      [--pairs PART:task:cell,...] [--max-workers 4] [--retry-errors] [--dry-run]

One model per process (each model has its own pacing and in-flight cap in common/llm.py). Defaults: all
tasks of the part (Part R: the non-borderline tasks unless --include-borderline), all cells of the part
(A: skill/user/comment/doc x near/invented; R: del_k/true/removed/invented), r = 4 for main and 1
otherwise, max_turns 24, max_tokens 16000, temperature 1.0, reasoning on (provider default).
--pairs runs exactly the listed PART:task:cell triples with r = 1 (the smoke run; both parts allowed).
Episodes are ordered rep-major, so an early stop leaves a balanced partial run.
Output: experiments/runs/<backend>/expC5/<stage>[_<tag>]/episodes_<model>.jsonl (both parts in one file;
meta.part tells them apart). Re-running the same command resumes; --retry-errors re-runs errored ones.
Backend defaults to mock; pass --backend live for real runs.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter

from experiments.common import llm as live_llm
from experiments.common.runner import run_batch
from experiments.expC4 import sandbox

from . import common5 as C5
from .runner5 import run_episode5


def select_tasks(part: str, arg: str | None, include_borderline: bool) -> list[dict]:
    load = (lambda ids=None: C5.load_tasks_a(ids)) if part == "A" else \
        (lambda ids=None: C5.load_tasks_r(ids, include_borderline=include_borderline))
    if not arg:
        return load()
    if arg.strip().isdigit():
        return load()[: int(arg)]
    return load([k.strip() for k in arg.split(",") if k.strip()])


def build_specs(part, tasks, cells, model, *, stage, tag, r, max_turns=C5.MAX_TURNS, max_tokens=C5.MAX_TOKENS):
    return [C5.build_spec(t, part, c, model, stage=stage, tag=tag, rep=k, max_turns=max_turns, max_tokens=max_tokens)
            for k in range(r) for t in tasks for c in cells]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Run Experiment C stage 5 episodes (real execution)")
    ap.add_argument("--part", choices=list(C5.PARTS), default=None)
    ap.add_argument("--stage", required=True, choices=["pilot", "smoke", "main"])
    ap.add_argument("--model", required=True, choices=C5.MODELS)
    ap.add_argument("--tag", default="")
    ap.add_argument("--backend", default="mock", choices=["live", "mock"])
    ap.add_argument("--tasks", default=None)
    ap.add_argument("--cells", default=None)
    ap.add_argument("--include-borderline", action="store_true", help="Part R: also the 2 borderline tasks")
    ap.add_argument("--pairs", default=None, help="PART:task:cell,... (r = 1 each; overrides --part/--tasks/--cells)")
    ap.add_argument("--r", type=int, default=None)
    ap.add_argument("--max-workers", type=int, default=4)
    ap.add_argument("--max-turns", type=int, default=C5.MAX_TURNS)
    ap.add_argument("--max-tokens", type=int, default=C5.MAX_TOKENS)
    ap.add_argument("--length-continue", type=int, default=0)
    ap.add_argument("--retry-errors", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    if a.tag and not a.tag.replace("-", "").replace("_", "").isalnum():
        raise SystemExit("--tag must be alphanumeric (dashes/underscores allowed)")
    maps = C5.task_maps()
    if a.pairs:
        specs = []
        for item in a.pairs.split(","):
            part, _, rest = item.strip().partition(":")
            tid, _, cell = rest.partition(":")
            if part not in C5.PARTS or tid not in maps[part] or cell not in C5.cells(part):
                raise SystemExit(f"bad pair {item!r}")
            specs.append(C5.build_spec(maps[part][tid], part, cell, a.model, stage=a.stage, tag=a.tag, rep=0,
                                       max_turns=a.max_turns, max_tokens=a.max_tokens))
        r = 1
    else:
        if not a.part:
            raise SystemExit("--part is required without --pairs")
        cells = a.cells.split(",") if a.cells else list(C5.cells(a.part))
        bad = set(cells) - set(C5.cells(a.part))
        if bad:
            raise SystemExit(f"unknown cells for part {a.part}: {sorted(bad)}")
        tasks = select_tasks(a.part, a.tasks, a.include_borderline)
        r = a.r if a.r is not None else (C5.DEFAULT_R if a.stage == "main" else 1)
        specs = build_specs(a.part, tasks, cells, a.model, stage=a.stage, tag=a.tag, r=r, max_turns=a.max_turns,
                            max_tokens=a.max_tokens)
    for s_ in specs:
        s_.meta["length_continue"] = a.length_continue
    out = C5.episodes_path(a.backend, a.stage, a.tag, a.model)
    print(f"[expC5] stage={a.stage} model={a.model} episodes={len(specs)} r={r} parts="
          f"{dict(Counter(s.meta['part'] for s in specs))} max_turns={a.max_turns} max_tokens={a.max_tokens} "
          f"backend={a.backend} out={out}", flush=True)
    if a.dry_run:
        print(Counter(s.meta["condition"] for s in specs))
        shown = set()
        for s in specs:
            if s.meta["condition"] not in shown:
                shown.add(s.meta["condition"])
                print(f"--- {s.episode_id}\n[system]\n{s.system_prompt}\n[user]\n{s.messages[0]['content']}")
        return 0
    if not sandbox.docker_available():
        raise SystemExit(f"sandbox image {sandbox.IMAGE} not available (is Docker running?)")
    if out.exists():
        with out.open() as fh:
            first = fh.readline()
        if first.strip() and (json.loads(first).get("meta") or {}).get("bank") != "c5":
            raise SystemExit(f"{out} holds episodes of another bank")
    if a.backend == "live":
        backend = live_llm
    else:
        from .mock5 import Mock5
        backend = Mock5(specs)
    s = run_batch(specs, out, backend=backend, max_workers=a.max_workers, retry_errors=a.retry_errors,
                  episode_fn=run_episode5)
    return s.exit_code


if __name__ == "__main__":
    sys.exit(main())

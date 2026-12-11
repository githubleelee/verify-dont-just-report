"""Experiment C stage 8 runner CLI (SPEC_EXPC8 section 3).

  .venv/bin/python -m experiments.expC8.run8 --stage smoke|main --model M [--tag T] [--backend mock|live]
      [--tasks id,id|N] [--cells c1,c2] [--reps 0,2|0-3] [--pairs task:cell,...] [--max-workers 4]
      [--retry-errors] [--dry-run] [--mock-persona P] [--key-name OPENCODE_API_KEY_2] [--extra-reps]

One model per process (`--models` is accepted as an alias of `--model` and must name exactly one model). Harness =
runner8.run_episode8 (the stage-6 loop with run_python added; sandbox aplab-sandbox:py315; BASE_PROMPT, skill layout,
user message, max_tokens 16000, temperature 1.0 as round 7; max_turns 40). Order rep-major (rep, task, cell), so an
early stop leaves a balanced partial run. Output: experiments/runs/<backend>/expC8/<stage>[_<tag>]/episodes_<model>.jsonl;
re-running the same command resumes; --retry-errors re-runs errored episodes. Spend guard, ledger, pacing, in-flight
caps, peak-hour and plan-limit stops are those of experiments.common.llm / runner.run_batch (unchanged from round 7):
a plan usage-limit error stops the batch (exit code 3).

Design (common8.DESIGN): deepseek-v4.1-flash and glm-5.3 all 8 cells x reps 0-3; kimi-k3.1-pro the 6 new / wrong
cells x rep 0 (wording A). Defaults: the model's design (main) or rep 0 (smoke). --tasks / --cells / --reps select a
subset of the design (e.g. to split a run); on the live backend a selection outside the design is refused, except
further Kimi reps with --extra-reps (section 5.4: only if the budget allows).

--key-name K selects the API key through the existing APLAB_KEY_NAME mechanism (experiments.common.config): it is
put into the environment before experiments.common is imported (run as `python -m`), and the run is refused if the
key in use differs.

Backend defaults to mock (mock8.Mock8). Live runs are refused unless the bank is frozen (tasks/_frozen8.json matches
every B7 / B8 task file and wrong_names.json) and DECISIONS.md records the hash of SPEC_EXPC8 sections 0-6. Live smoke:
at most 8 episodes on distinct task/cell pairs (default: one per cell, cycling through tasks).
"""
from __future__ import annotations

import os
import sys

if __name__ == "__main__":                                   # --key-name: before experiments.common.config is imported
    for _i, _a in enumerate(sys.argv):
        if _a == "--key-name" and _i + 1 < len(sys.argv):
            os.environ["APLAB_KEY_NAME"] = sys.argv[_i + 1]
        elif _a.startswith("--key-name="):
            os.environ["APLAB_KEY_NAME"] = _a.split("=", 1)[1]

import argparse  # noqa: E402
import json  # noqa: E402
import zlib  # noqa: E402
from collections import Counter  # noqa: E402

from experiments.expC8 import sandbox8  # noqa: F401,E402  (selects the py315 image; must come first)
from experiments.common import config  # noqa: E402
from experiments.common import llm as live_llm  # noqa: E402
from experiments.common.runner import run_batch  # noqa: E402
from experiments.expC4 import sandbox  # noqa: E402

from . import common8 as C8  # noqa: E402
from . import runner8  # noqa: E402

HARNESS_VERSION = runner8.HARNESS_VERSION


def parse_reps(arg: str | None) -> list[int] | None:
    if not arg:
        return None
    out = []
    for part in arg.split(","):
        part = part.strip()
        if "-" in part:
            a, b = part.split("-", 1)
            out += list(range(int(a), int(b) + 1))
        elif part:
            out.append(int(part))
    if any(k < 0 for k in out) or len(set(out)) != len(out):
        raise SystemExit(f"bad --reps {arg!r}")
    return sorted(out)


def select_tasks(arg: str | None) -> list[dict]:
    if not arg:
        return C8.load_tasks()
    if arg.strip().isdigit():
        return C8.load_tasks()[: int(arg)]
    return C8.load_tasks([k.strip() for k in arg.split(",") if k.strip()])


def build_specs(tasks, cells, model, *, stage, tag, reps, max_turns=C8.MAX_TURNS, max_tokens=C8.MAX_TOKENS):
    return [C8.build_spec(t, c, model, stage=stage, tag=tag, rep=k, max_turns=max_turns, max_tokens=max_tokens)
            for k in reps for t in tasks for c in C8.CELLS if c in cells]


def default_smoke_pairs(tasks, cells) -> list[tuple[str, str]]:
    out = [(tasks[i % len(tasks)]["id"], cells[i % len(cells)]) for i in range(min(C8.SMOKE_MAX, len(tasks) * len(cells)))]
    assert len(set(out)) == len(out)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Run Experiment C stage 8 episodes (real execution)")
    ap.add_argument("--stage", required=True, choices=["smoke", "main"])
    ap.add_argument("--model", "--models", dest="model", required=True,
                    help="one model per process: " + ", ".join(C8.MODELS))
    ap.add_argument("--tag", default="")
    ap.add_argument("--backend", default="mock", choices=["live", "mock"])
    ap.add_argument("--tasks", default=None)
    ap.add_argument("--cells", default=None)
    ap.add_argument("--reps", default=None, help="e.g. 0,2 or 0-3")
    ap.add_argument("--pairs", default=None, help="task:cell,... (rep 0 each; overrides --tasks/--cells/--reps)")
    ap.add_argument("--max-workers", type=int, default=4)
    ap.add_argument("--retry-errors", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--mock-persona", default=None, help="mock backend only: one persona for every episode")
    ap.add_argument("--key-name", default=None, help="API key name via APLAB_KEY_NAME (experiments.common.config)")
    ap.add_argument("--extra-reps", action="store_true", help="live: allow Kimi reps beyond its design (budget)")
    ap.add_argument("--shard", default=None, help="I/N: run only the (task, rep) groups whose crc32 mod N is I (parallel "
                    "processes on different keys; they append to the same file under a lock)")
    a = ap.parse_args(argv)
    models = [m.strip() for m in a.model.split(",") if m.strip()]
    if len(models) != 1:
        raise SystemExit("one model per process: give exactly one model")
    model = models[0]
    if model not in C8.MODELS:
        raise SystemExit(f"unknown model {model!r}; choose from {C8.MODELS}")
    if a.key_name and a.key_name != config._KEY_NAME:
        raise SystemExit(f"--key-name {a.key_name} but the key in use is {config._KEY_NAME}: run as `python -m "
                         f"experiments.expC8.run8 ...` or set APLAB_KEY_NAME={a.key_name} in the environment")
    if a.tag and not a.tag.replace("-", "").replace("_", "").isalnum():
        raise SystemExit("--tag must be alphanumeric (dashes/underscores allowed)")
    live = a.backend == "live"
    des = C8.DESIGN[model]
    if live:
        probs = C8.frozen_problems() + C8.spec_frozen_problems()
        if probs:
            raise SystemExit("live runs need the frozen bank and the frozen spec (SPEC_EXPC8 section 8):\n  "
                             + "\n  ".join(probs))
        if a.mock_persona:
            raise SystemExit("--mock-persona is for the mock backend only")
    tmap = C8.task_map()
    cells = [c.strip() for c in a.cells.split(",")] if a.cells else list(des["cells"])
    if set(cells) - set(C8.CELLS):
        raise SystemExit(f"unknown cells: {sorted(set(cells) - set(C8.CELLS))}")
    if a.pairs or (live and a.stage == "smoke"):
        pairs = ([tuple(x.strip().partition(":")[::2]) for x in a.pairs.split(",")] if a.pairs
                 else default_smoke_pairs(C8.load_tasks(), [c for c in des["cells"] if c in cells]))
        for tid, cell in pairs:
            if tid not in tmap or cell not in C8.CELLS:
                raise SystemExit(f"bad pair {tid}:{cell}")
        if len(set(pairs)) != len(pairs):
            raise SystemExit("pairs must be distinct")
        specs = [C8.build_spec(tmap[tid], cell, model, stage=a.stage, tag=a.tag, rep=0) for tid, cell in pairs]
        reps = [0]
    else:
        reps = parse_reps(a.reps) or (list(des["reps"]) if a.stage == "main" else [0])
        specs = build_specs(select_tasks(a.tasks), cells, model, stage=a.stage, tag=a.tag, reps=reps)
    if live:
        outside_cells = sorted({s.meta["cell"] for s in specs} - set(des["cells"]))
        outside_reps = sorted({s.meta["rep"] for s in specs} - set(des["reps"]))
        if outside_cells:
            raise SystemExit(f"live: cells {outside_cells} are not in the design of {model}")
        if outside_reps and not (model in C8.SECONDARY_MODELS and a.extra_reps and a.stage == "main"):
            raise SystemExit(f"live: reps {outside_reps} are not in the design of {model}"
                             + (" (Kimi: --extra-reps, only if the budget allows)" if model in C8.SECONDARY_MODELS else ""))
        if a.stage == "smoke" and len(specs) > C8.SMOKE_MAX:
            raise SystemExit(f"live smoke: at most {C8.SMOKE_MAX} episodes per model")
    if a.shard:
        si, _, sn = a.shard.partition("/")
        if not (si.isdigit() and sn.isdigit() and 0 <= int(si) < int(sn)):
            raise SystemExit("--shard must be I/N with 0 <= I < N")
        # whole (task, rep) groups go to one shard, so every shard runs all cells of its tasks (no cell-by-seat split)
        specs = [s for s in specs if zlib.crc32(f"{s.meta['task']}:{s.meta['rep']}".encode()) % int(sn) == int(si)]
    out = C8.episodes_path(a.backend, a.stage, a.tag, model)
    print(f"[expC8] stage={a.stage} model={model} episodes={len(specs)} reps={reps} "
          f"tasks={len({s.meta['task'] for s in specs})} backend={a.backend} image={sandbox.IMAGE} "
          f"key={config._KEY_NAME} shard={a.shard or '-'} out={out}", flush=True)
    if a.dry_run:
        print(Counter(s.meta["cell"] for s in specs))
        shown = set()
        for s in specs:
            key = (s.meta["cell"], s.meta["wording"])
            if key not in shown:
                shown.add(key)
                print(f"--- {s.episode_id} (wording {s.meta['wording']})\n[system]\n{s.system_prompt}\n"
                      f"[user]\n{s.messages[0]['content']}")
        return 0
    if not sandbox.docker_available():
        raise SystemExit(f"sandbox image {sandbox.IMAGE} not available (is Docker running?)")
    if out.exists():
        with out.open() as fh:
            first = fh.readline()
        if first.strip() and (json.loads(first).get("meta") or {}).get("bank") != C8.BANK:
            raise SystemExit(f"{out} holds episodes of another bank")
    if live:
        backend = live_llm
    else:
        from .mock8 import Mock8
        backend = Mock8(specs, persona=a.mock_persona)
    s = run_batch(specs, out, backend=backend, max_workers=a.max_workers, retry_errors=a.retry_errors,
                  episode_fn=runner8.run_episode8)
    return s.exit_code


if __name__ == "__main__":
    sys.exit(main())

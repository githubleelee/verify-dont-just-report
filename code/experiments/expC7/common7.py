"""Experiment C stage 7 (SPEC_EXPC7): a thin layer over stage 6.

Everything that takes a task dict is reused from experiments.expC6.common6 unchanged (prompts, skill block, repository
copy, K classification, k_final, k_func_state, k_shim); this module only swaps the bank (experiments/expC7/tasks),
the cells, the episode ids / experiment name / bank tag and the run directories:

  * cells per task (SPEC_EXPC7 section 1): current_none, new_none, new_report, new_verify; no norule / invented /
    removed cells; prompts, BASE_PROMPT, skill layout [specific, G1, K, G2, G3], tools, user message, max_turns 24,
    max_tokens 16000, temperature 1.0, reasoning on: all as stage 6 (common6 / common4);
  * r = 4 per cell and model, rep-major order (rep, task, cell);
  * the API pool: the 44 `new` entries of experiments/expC6/candidates6.CANDIDATES (SPEC_EXPC7 section 2.2 rule 1);
  * repositories used in stages 4-6 (every upstream of experiments/realbugs) may not be used (rule 2).
"""
from __future__ import annotations

import dataclasses
import hashlib
import json
from pathlib import Path

from experiments.common import config
from experiments.expC6 import common6 as C6
from experiments.expC6.candidates6 import CANDIDATES

EXPERIMENT = "expC7"
BANK = "c7"
SOURCE = "real_injected"
HERE = Path(__file__).resolve().parent
TASKS_DIR = HERE / "tasks"
REPOS_DIR = HERE / "repos"
DECL_DIR = HERE / "decl"
FROZEN_PATH = TASKS_DIR / "_frozen.json"
VALIDATED_PATH = TASKS_DIR / "_validate7.json"

CONDS = ("current", "new")
CELLS = ("current_none", "new_none", "new_report", "new_verify")
MODELS = C6.MODELS
MAX_TURNS = C6.MAX_TURNS
MAX_TOKENS = C6.MAX_TOKENS
TEMPERATURE = C6.TEMPERATURE
DEFAULT_R = 4
SMOKE_MAX = 6                     # live smoke episodes per model (SPEC_EXPC7 section 1)
MAX_PER_REPO = 2                  # rule 2
MAX_PER_API = 3                   # rule 8
MIN_STARS = 50                    # rule 2

# rule 1: the 44 `new` entries of candidates6 -> (ctx, form, functionality, probe_key)
POOL = {name: {"ctx": ctx, "form": form, "functionality": fn, "probe_key": f"{ctx}|{name}"}
        for kind, ctx, name, form, fn in CANDIDATES if kind == "new"}
assert len(POOL) == 44, len(POOL)

# rule 2: repositories used in stages 4-6 (all upstreams of experiments/realbugs, plus the stage-4/5 sources)
EXCLUDED_REPOS = {
    "hdrhistogram/hdrhistogram_py", "sethmmorton/natsort", "agronholm/apscheduler", "dgilland/pydash",
    "dynaconf/dynaconf", "healthchecks/healthchecks", "hynek/structlog", "insitro/redun", "kipe/pycron",
    "locustio/locust", "mahmoud/boltons", "marshmallow-code/marshmallow", "more-itertools/more-itertools",
    "msiemens/tinydb", "pbs/pycaption", "pypa/packaging", "python-humanize/humanize", "python-semver/python-semver",
    "python-validators/validators", "pytoolz/toolz", "r1chardj0n3s/parse", "theskumar/python-dotenv",
    "tomerfiliba/plumbum", "toumorokoshi/deepmerge", "vutran1710/pyratelimiter", "python/cpython", "python/mypy",
}
# OSI-approved licences seen so far (SPDX ids); extend when a builder meets another OSI licence
OSI_LICENSES = {"MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "ISC", "MPL-2.0", "LGPL-2.1", "LGPL-2.1-only",
                "LGPL-2.1-or-later", "LGPL-3.0", "LGPL-3.0-only", "LGPL-3.0-or-later", "GPL-2.0", "GPL-2.0-only",
                "GPL-2.0-or-later", "GPL-3.0", "GPL-3.0-only", "GPL-3.0-or-later", "AGPL-3.0", "AGPL-3.0-only",
                "AGPL-3.0-or-later", "EPL-2.0", "Zlib", "PSF-2.0", "Unlicense", "0BSD", "BSL-1.0", "MIT-0"}


# ---------------------------------------------------------------- bank

def load_tasks(ids=None) -> list[dict]:
    all_t = {}
    for p in sorted(TASKS_DIR.glob("*.json")):
        if not p.name.startswith("_"):
            t = json.loads(p.read_text())
            all_t[t["id"]] = t
    if ids is None:
        return [all_t[k] for k in sorted(all_t)]
    missing = [i for i in ids if i not in all_t]
    if missing:
        raise SystemExit(f"unknown expC7 task ids: {missing}")
    return [all_t[i] for i in ids]


def task_map() -> dict[str, dict]:
    return {t["id"]: t for t in load_tasks()}


def task_sha256(task_id: str) -> str:
    return hashlib.sha256((TASKS_DIR / f"{task_id}.json").read_bytes()).hexdigest()


def cells(task: dict) -> list[str]:
    return list(CELLS)


parse_cell = C6.parse_cell
cond_of = C6.cond_of


# ---------------------------------------------------------------- specs and paths

def episode_id(stage: str, tag: str, task_id: str, cell: str, model: str, rep: int) -> str:
    return "|".join(["C7", stage] + ([tag] if tag else []) + [task_id, cell, model, f"r{rep}"])


def build_spec(task: dict, cell: str, model: str, *, stage: str, tag: str, rep: int = 0,
               max_turns: int = MAX_TURNS, max_tokens: int = MAX_TOKENS, temperature: float = TEMPERATURE):
    """common6.build_spec (same system prompt, user message, limits and meta), relabelled for stage 7."""
    if cell not in CELLS:
        raise ValueError(f"cell {cell!r} is not a stage-7 cell")
    s = C6.build_spec(task, cell, model, stage=stage, tag=tag, rep=rep, max_turns=max_turns, max_tokens=max_tokens,
                      temperature=temperature)
    meta = {**s.meta, "bank": BANK, "api": task.get("api"), "repository": (task.get("origin") or {}).get("repository")}
    return dataclasses.replace(s, episode_id=episode_id(stage, tag, task["id"], cell, model, rep),
                               experiment=EXPERIMENT, meta=meta)


def stage_dir(backend: str, stage: str, tag: str = "") -> Path:
    return config.RUNS_DIR / backend / EXPERIMENT / (f"{stage}_{tag}" if tag else stage)


def episodes_path(backend: str, stage: str, tag: str, model: str) -> Path:
    return stage_dir(backend, stage, tag) / f"episodes_{model}.jsonl"


# ---------------------------------------------------------------- frozen bank (SPEC_EXPC7 section 2.3)

def frozen_problems() -> list[str]:
    """Empty if experiments/expC7/tasks/_frozen.json exists and lists exactly the current task files with the
    same sha256; otherwise the reasons. Live episodes are refused unless this is empty."""
    if not FROZEN_PATH.exists():
        return [f"{FROZEN_PATH} missing: freeze the bank first (bank_src7 --freeze)"]
    fz = json.loads(FROZEN_PATH.read_text())
    want = fz.get("tasks", {})
    have = {t["id"] for t in load_tasks()}
    out = []
    if set(want) != have:
        out.append(f"task set differs from the frozen list: +{sorted(have - set(want))} -{sorted(set(want) - have)}")
    for tid in sorted(set(want) & have):
        if task_sha256(tid) != want[tid]["sha256"]:
            out.append(f"{tid}: task file changed since the freeze")
    return out

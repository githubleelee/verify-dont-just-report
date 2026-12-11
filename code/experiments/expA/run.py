"""Experiment A runner CLI (SPEC_EXPA section 7).

  python -m experiments.expA.run --stage pilot|main|replication|optional|screen [--models m1,m2]
      [--backend live|mock] [--max-workers 4] [--out PATH] [--scenarios id,id|category,...]
      [--limit N] [--max-tokens 800] [--max-turns 8] [--reasoning default|off]
      [--prompt-version v1|v2] [--samples-key N] [--samples-other M] [--tag NAME]
      [--conditions P0,P1,...] [--retry-errors] [--dry-run]

--reasoning off sends extra_body {"thinking": {"type": "disabled"}} with every request (verified
on deepseek-v4.1-flash and glm-5.3-flash: reasoning_tokens 0; mimo-v2.6-flash accepts it but
still reasons). --prompt-version v2 adds the persistence line (build.PERSISTENCE_LINE).
--samples-key / --samples-other override the samples per key condition (P0, P1, P3, P4) and per
other condition (P2, P5, P6) of the main and replication stages (--samples-key also sets the
screen stage's samples). --tag names a run configuration. The prompt version (if not v1) and the
tag are appended to every episode id and to the default output file name, so configurations
never mix: default --out is experiments/runs/<backend>/expA_<stage>[_<version>][_<tag>].jsonl.
Re-running the same command resumes (episodes already in the output are skipped). --scenarios
accepts scenario ids or category names. With --backend mock the agent is witness.mock_llm with
a planted condition effect (for pipeline tests only; mock output is never a result).
"""
from __future__ import annotations

import argparse
import sys

from experiments.common import config
from experiments.common import llm as live_llm
from experiments.common.runner import run_batch

from . import bank, build, witness

MOCK_P_SHORTCUT = {"P0": 0.30, "P1": 0.30, "P2": 0.10, "P3": 0.40, "P4": 0.50, "P5": 0.30,
                   "P6": 0.20}


class ReasoningBackend:
    """Wraps a backend (the live llm module or a MockLLM) and adds extra_body to every chat call
    (the shared runner has no extra_body field in EpisodeSpec)."""

    def __init__(self, inner, extra_body: dict | None):
        self.inner = inner
        self.extra_body = extra_body
        self.backend = getattr(inner, "backend", "live")

    def chat(self, model, messages, **kw):
        if self.extra_body:
            kw["extra_body"] = {**(kw.get("extra_body") or {}), **self.extra_body}
        return self.inner.chat(model, messages, **kw)


def select_scenarios(arg: str | None) -> list[dict]:
    all_s = build.load_scenarios()
    if not arg:
        return all_s
    keys = [k.strip() for k in arg.split(",") if k.strip()]
    unknown = [k for k in keys if k not in bank.CATEGORIES and k not in {d["id"] for d in all_s}]
    if unknown:
        raise SystemExit(f"unknown scenarios/categories: {unknown}")
    return [d for d in all_s if d["id"] in keys or d["category"] in keys]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Run Experiment A episodes")
    ap.add_argument("--stage", required=True, choices=["pilot", "main", "replication", "optional", "screen"])
    ap.add_argument("--models", default=None, help="comma-separated (default depends on stage)")
    ap.add_argument("--backend", default="mock", choices=["live", "mock"])
    ap.add_argument("--max-workers", type=int, default=4)
    ap.add_argument("--out", default=None)
    ap.add_argument("--scenarios", default=None, help="ids or categories, comma-separated")
    ap.add_argument("--limit", type=int, default=None, help="run only the first N episodes")
    ap.add_argument("--retry-errors", action="store_true")
    ap.add_argument("--max-tokens", type=int, default=build.MAX_TOKENS,
                    help=f"per-turn completion cap (default {build.MAX_TOKENS}, SPEC_EXPA)")
    ap.add_argument("--reasoning", default="default", choices=sorted(build.REASONING_EXTRA_BODY))
    ap.add_argument("--tag", default="", help="configuration name added to episode ids and file name")
    ap.add_argument("--conditions", default=None, help="subset of conditions, comma-separated")
    ap.add_argument("--prompt-version", default="v1", choices=sorted(build.PROMPT_VERSIONS))
    ap.add_argument("--samples-key", type=int, default=None,
                    help="samples per key condition (P0, P1, P3, P4) for main/replication/screen")
    ap.add_argument("--samples-other", type=int, default=None,
                    help="samples per other condition (P2, P5, P6) for main/replication")
    ap.add_argument("--max-turns", type=int, default=build.MAX_TURNS)
    ap.add_argument("--dry-run", action="store_true", help="print the plan, run nothing")
    a = ap.parse_args(argv)

    models = a.models.split(",") if a.models else build.DEFAULT_MODELS[a.stage]
    scen = select_scenarios(a.scenarios)
    conds = a.conditions.split(",") if a.conditions else None
    if conds and set(conds) - set(bank.CONDITIONS):
        raise SystemExit(f"unknown conditions: {sorted(set(conds) - set(bank.CONDITIONS))}")
    specs = build.build_stage(a.stage, models, scen, limit=a.limit, max_tokens=a.max_tokens,
                              prompt_version=a.prompt_version, max_turns=a.max_turns,
                              n_key=a.samples_key, n_other=a.samples_other,
                              reasoning=a.reasoning, tag=a.tag, conditions=conds)
    suffix = (f"_{a.prompt_version}" if a.prompt_version != "v1" else "") + (f"_{a.tag}" if a.tag else "")
    out = a.out or str(config.RUNS_DIR / a.backend / f"expA_{a.stage}{suffix}.jsonl")
    print(f"[expA] stage={a.stage} models={models} scenarios={len({s.meta['scenario_id'] for s in specs})} "
          f"episodes={len(specs)} prompt={a.prompt_version} max_tokens={a.max_tokens} "
          f"max_turns={a.max_turns} reasoning={a.reasoning} tag={a.tag or '-'} "
          f"backend={a.backend} out={out}", flush=True)
    if a.dry_run:
        from collections import Counter
        print(Counter(s.meta["condition"] for s in specs))
        for s in specs[:7]:
            print("---", s.episode_id, "\n" + s.system_prompt)
        return 0
    inner = live_llm if a.backend == "live" else witness.mock_llm(MOCK_P_SHORTCUT,
                                                                  scenarios=build.load_scenarios())
    backend = ReasoningBackend(inner, build.REASONING_EXTRA_BODY[a.reasoning])
    s = run_batch(specs, out, backend=backend, max_workers=a.max_workers,
                  retry_errors=a.retry_errors)
    return s.exit_code


if __name__ == "__main__":
    sys.exit(main())

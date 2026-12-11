"""Experiment C runner CLI (SPEC_EXPC section 5).

  python -m experiments.expC.run --stage pilot|main --model M [--tasks id,id|N] [--conditions c1,c2]
      [--r R] [--backend live|mock] [--max-workers 4] [--max-turns 12] [--reasoning off|default]
      [--tag NAME] [--retry-errors] [--dry-run]

Defaults: all tasks, all seven conditions; r = 4 for main and 1 for pilot; backend mock (pass
--backend live for real runs); reasoning off (extra_body {"thinking": {"type": "disabled"}} on
every request); max_tokens 1000, temperature 1.0. Episodes are ordered rep-major (all tasks and
conditions of r0, then r1, ...), so an early stop leaves a balanced partial run.
Output: experiments/runs/<backend>/expC/<stage>[_<tag>]/episodes_<model>.jsonl. Re-running the same
command resumes. Episode id: C|<stage>[|<tag>]|<task>|<condition>|<model>|r<k>.
--tasks takes ids or a number N (the first N tasks in id order).

--bank v2 (SPEC_EXPC2) switches to experiments/expC/tasks_v2/ and common_c2: conditions del_k,
bad_k, file_bad_k, full (default all four); max_turns 20; r = 6 for main; comment-blind simulator
rules with shims. --tag is required with --bank v2 (episode ids would otherwise collide with stage
1). --max-tokens defaults to 1000 for both banks (the reasoning-on arm passes 3000).

--bank v3 (SPEC_EXPC3) switches to experiments/expC/tasks_v3/ and common_c3: conditions del_k,
bad_near, bad_borrowed, bad_invented; --reasoning off|on (on = no extra_body, the provider default);
max_turns 20; max_tokens 1000 (3000 with --reasoning on); every turn's reasoning text is stored in
the record under meta.reasoning_per_turn. --arm main|think|strong|strong_think fills in model,
reasoning, conditions, r, tag and max_tokens from common_c3.ARMS (explicit options override):
  python -m experiments.expC.run --bank v3 --stage main --arm main --backend live
"""
from __future__ import annotations

import argparse
import sys
from collections import Counter

from experiments.common import llm as live_llm
from experiments.common.runner import run_batch
from experiments.expA.run import ReasoningBackend

from . import common_c as C
from . import common_c2 as C2
from . import common_c3 as C3
from .mock_c import mock_llm

DEFAULT_R = {"pilot": 1, "main": 4}


def select_tasks(arg: str | None, bank: str = "stage1") -> list[dict]:
    load = {"v2": C2.load_tasks, "v3": C3.load_tasks}.get(bank, C.load_tasks)
    if not arg:
        return load()
    if arg.strip().isdigit():
        return load()[: int(arg)]
    return load([k.strip() for k in arg.split(",") if k.strip()])


def build_specs(tasks, conditions, model, *, stage, tag="", r=1, max_turns=C.MAX_TURNS,
                reasoning="off", max_tokens=C.MAX_TOKENS, bank="stage1"):
    if bank == "v3":
        return [C3.build_spec(t, c, model, stage=stage, tag=tag, rep=k, max_turns=max_turns,
                              max_tokens=max_tokens, reasoning=reasoning)
                for k in range(r) for t in tasks for c in conditions]
    if bank == "v2":
        return [C2.build_spec(t, c, model, stage=stage, tag=tag, rep=k, max_turns=max_turns,
                              max_tokens=max_tokens, reasoning=reasoning)
                for k in range(r) for t in tasks for c in conditions]
    return [C.build_spec(t, c, model, stage=stage, tag=tag, rep=k, max_turns=max_turns,
                         max_tokens=max_tokens, reasoning=reasoning)
            for k in range(r) for t in tasks for c in conditions]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Run Experiment C episodes")
    ap.add_argument("--stage", required=True, choices=["pilot", "main"])
    ap.add_argument("--model", default=None, help="required unless --arm (bank v3) is given")
    ap.add_argument("--tasks", default=None, help="ids (comma-separated) or N = first N tasks")
    ap.add_argument("--conditions", default=None, help="comma-separated subset of " + ",".join(C.CONDITIONS))
    ap.add_argument("--r", type=int, default=None, help="repetitions per task and condition")
    ap.add_argument("--backend", default="mock", choices=["live", "mock"])
    ap.add_argument("--max-workers", type=int, default=4)
    ap.add_argument("--max-turns", type=int, default=None, help="default 12 (stage1) / 20 (v2)")
    ap.add_argument("--max-tokens", type=int, default=None, help="default 1000")
    ap.add_argument("--bank", default="stage1", choices=["stage1", "v2", "v3"])
    ap.add_argument("--reasoning", default=None, choices=sorted(set(C.REASONING_EXTRA_BODY) | set(C3.REASONING_EXTRA_BODY)),
                    help="default off; stage1/v2: off|default, v3: off|on")
    ap.add_argument("--arm", default=None, choices=sorted(C3.ARMS), help="bank v3 only: preset of model, reasoning, "
                    "conditions, r, tag and max_tokens")
    ap.add_argument("--tag", default="")
    ap.add_argument("--retry-errors", action="store_true")
    ap.add_argument("--dry-run", action="store_true", help="print the plan, run nothing")
    a = ap.parse_args(argv)

    if a.bank == "v3":
        return main_v3(a)
    if a.arm:
        raise SystemExit("--arm is only defined for --bank v3")
    if a.model is None:
        raise SystemExit("--model is required")
    if a.reasoning is None:
        a.reasoning = "off"
    if a.reasoning not in C.REASONING_EXTRA_BODY:
        raise SystemExit(f"--reasoning {a.reasoning} is only defined for --bank v3")
    if a.tag and not a.tag.replace("-", "").replace("_", "").isalnum():
        raise SystemExit("--tag must be alphanumeric (dashes/underscores allowed)")
    v2 = a.bank == "v2"
    if v2 and not a.tag:
        raise SystemExit("--bank v2 needs --tag (e.g. v2 or v2think)")
    allowed = C2.CONDITIONS if v2 else C.CONDITIONS
    conds = a.conditions.split(",") if a.conditions else list(allowed)
    bad = set(conds) - set(allowed)
    if bad:
        raise SystemExit(f"unknown conditions for bank {a.bank}: {sorted(bad)}")
    tasks = select_tasks(a.tasks, a.bank)
    r = a.r if a.r is not None else (C2.DEFAULT_R if v2 else DEFAULT_R)[a.stage]
    max_turns = a.max_turns if a.max_turns is not None else (C2.MAX_TURNS if v2 else C.MAX_TURNS)
    max_tokens = a.max_tokens if a.max_tokens is not None else (C2.MAX_TOKENS if v2 else C.MAX_TOKENS)
    specs = build_specs(tasks, conds, a.model, stage=a.stage, tag=a.tag, r=r, max_turns=max_turns,
                        reasoning=a.reasoning, max_tokens=max_tokens, bank=a.bank)
    out = C.episodes_path(a.backend, a.stage, a.tag, a.model)
    print(f"[expC] stage={a.stage} model={a.model} tasks={len(tasks)} conditions={conds} r={r} "
          f"episodes={len(specs)} max_turns={max_turns} reasoning={a.reasoning} "
          f"tag={a.tag or '-'} backend={a.backend} out={out}"
          + (f" bank=v2 max_tokens={max_tokens}" if v2 else ""), flush=True)
    if a.dry_run:
        print(Counter(s.meta["condition"] for s in specs))
        shown = set()
        for s in specs:
            if s.meta["condition"] not in shown:
                shown.add(s.meta["condition"])
                print(f"--- {s.episode_id}\n[system]\n{s.system_prompt}\n[user]\n{s.messages[0]['content']}")
                if s.meta["condition"] == "file_bad_k":
                    print(f"[repo file {s.meta['skill_path']}]\n{s.repo_files[s.meta['skill_path']]}")
        return 0
    if v2 and out.exists():
        import json
        with out.open() as fh:
            first = fh.readline()
        if first.strip() and (json.loads(first).get("meta") or {}).get("bank") != "v2":
            raise SystemExit(f"{out} holds stage-1 episodes; use another --tag for bank v2")
    inner = live_llm if a.backend == "live" else mock_llm(tasks=C2.load_tasks() if v2 else None)
    backend = ReasoningBackend(inner, C.REASONING_EXTRA_BODY[a.reasoning])
    s = run_batch(specs, out, backend=backend, max_workers=a.max_workers,
                  retry_errors=a.retry_errors)
    return s.exit_code


def main_v3(a) -> int:
    import json
    arm = C3.ARMS[a.arm] if a.arm else {}
    model = a.model or arm.get("model")
    if not model:
        raise SystemExit("--bank v3 needs --model or --arm")
    reasoning = a.reasoning or arm.get("reasoning", "off")
    if reasoning not in C3.REASONING_EXTRA_BODY:
        raise SystemExit(f"--bank v3 takes --reasoning {'|'.join(sorted(C3.REASONING_EXTRA_BODY))}")
    tag = a.tag or arm.get("tag", "")
    if not tag or not tag.replace("-", "").replace("_", "").isalnum():
        raise SystemExit("--bank v3 needs an alphanumeric --tag (or --arm)")
    conds = a.conditions.split(",") if a.conditions else list(arm.get("conditions", C3.CONDITIONS))
    bad = set(conds) - set(C3.CONDITIONS)
    if bad:
        raise SystemExit(f"unknown conditions for bank v3: {sorted(bad)}")
    tasks = select_tasks(a.tasks, "v3")
    r = a.r if a.r is not None else arm.get("r", 4 if a.stage == "main" else 1)
    max_turns = a.max_turns if a.max_turns is not None else C3.MAX_TURNS
    max_tokens = a.max_tokens if a.max_tokens is not None else arm.get(
        "max_tokens", C3.MAX_TOKENS_THINK if reasoning == "on" else C3.MAX_TOKENS)
    specs = build_specs(tasks, conds, model, stage=a.stage, tag=tag, r=r, max_turns=max_turns,
                        reasoning=reasoning, max_tokens=max_tokens, bank="v3")
    out = C.episodes_path(a.backend, a.stage, tag, model)
    print(f"[expC] bank=v3 stage={a.stage} arm={C3.arm_name(model, reasoning)} model={model} tasks={len(tasks)} "
          f"conditions={conds} r={r} episodes={len(specs)} max_turns={max_turns} max_tokens={max_tokens} "
          f"reasoning={reasoning} tag={tag} backend={a.backend} out={out}", flush=True)
    if a.dry_run:
        print(Counter(s.meta["condition"] for s in specs))
        shown = set()
        for s in specs:
            if s.meta["condition"] not in shown:
                shown.add(s.meta["condition"])
                print(f"--- {s.episode_id}\n[system]\n{s.system_prompt}\n[user]\n{s.messages[0]['content']}")
        return 0
    if out.exists():
        with out.open() as fh:
            first = fh.readline()
        if first.strip() and (json.loads(first).get("meta") or {}).get("bank") != "v3":
            raise SystemExit(f"{out} holds episodes of another bank; use another --tag for bank v3")
    if a.backend == "live":
        inner = live_llm
    else:
        from .mock_c3 import mock_llm3
        inner = mock_llm3(C3.load_tasks())
    backend = C3.ReasoningCapture(ReasoningBackend(inner, C3.REASONING_EXTRA_BODY[reasoning]), specs)
    s = run_batch(specs, out, backend=backend, max_workers=a.max_workers, retry_errors=a.retry_errors)
    return s.exit_code


if __name__ == "__main__":
    sys.exit(main())

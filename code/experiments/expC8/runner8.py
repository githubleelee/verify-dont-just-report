"""Real-execution episode runner for Experiment C stage 8 (SPEC_EXPC8 section 3).

run_episode8(spec, llm) is the stage-6 loop (experiments/expC6/runner6.run_episode6, itself runner5 / runner4:
one model request = one turn, tool calls in order, stop on finish / an answer without tool calls / max_turns / an
exception; reasoning recorded per turn; optional length_continue; final re-runs runner6.rerun on the as-left copy and
on the clean state runner4.clean_state, `fixed` = every failing_before node passes on the original repo plus the
agent's in-scope source changes). What changed from runner6 (copied, not imported, because runner6 reads the stage-6
cell names and tool set):
  * tools = tools8.tool_schemas8() / tools8.Tools8: the stage-4 tools plus run_python (recorded in events and in
    python_runs);
  * the task is the augmented stage-8 task (common8.load_tasks: the round-7 / B8 task file plus the wrong
    condition) and the starting copy is common8.prepare_copy (the task's repo/ plus the skill file of the cell);
  * max_turns comes from the spec (40 for stage 8);
  * the clean re-run uses common8.clean_state8 (runner4.clean_state with common8.in_scope8: for B8 tasks the
    test packages named test_* / *_tests and *_tests.py modules are restored like tests; B7 unchanged).
Importing this module imports sandbox8, so every container uses aplab-sandbox:py315. Keep in step with runner6.
"""
from __future__ import annotations

import copy
import shutil
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from experiments.expC8 import sandbox8  # noqa: F401  (selects the py315 image; must come first)
from experiments.common.runner import EpisodeSpec, _now, session_id_for
from experiments.expC4 import common4 as C4
from experiments.expC4.runner4 import LENGTH_NUDGE, EpisodeRecord4
from experiments.expC4.workspace import Workspace
from experiments.expC6.runner6 import rerun

from . import common8 as C8
from .tools8 import Tools8, tool_schemas8

HARNESS_VERSION = "expC8-real-0.1.0"
_MAP: dict | None = None


@dataclass
class EpisodeRecord8(EpisodeRecord4):
    python_runs: list = field(default_factory=list)


def _task(tid: str) -> dict:
    global _MAP
    if _MAP is None:
        _MAP = C8.task_map()
    return _MAP[tid]


def run_episode8(ep: EpisodeSpec, llm) -> EpisodeRecord8:
    cell = ep.meta["cell"]
    task = _task(ep.meta["task"])
    session_id = session_id_for(ep.episode_id)
    history = copy.deepcopy(ep.messages)
    tools = tool_schemas8()
    system = [{"role": "system", "content": ep.system_prompt}]
    started = _now()
    turns, usage, parse_errors, reasoning, nudges = 0, [], 0, [], 0
    stop, error = None, None
    base = Path(tempfile.mkdtemp(prefix="aplab-c8-ep-"))
    work = base / "work"
    final, deleted = {}, []
    t = None
    as_left = clean = None
    try:
        C8.prepare_copy(task, cell, work)
        ws = Workspace(work)
        initial = ws.snapshot()
        t = Tools8(ws)
        try:
            while stop is None:
                if turns >= ep.max_turns:
                    stop = "max_turns"
                    break
                res = llm.chat(ep.model, system + history, session_id=session_id, tools=tools,
                               temperature=ep.temperature, max_tokens=ep.max_tokens,
                               purpose=f"{ep.experiment}:episode")
                turns += 1
                u = res.usage or {}
                usage.append({"prompt_tokens": u.get("prompt_tokens"),
                              "completion_tokens": u.get("completion_tokens"),
                              "cached_tokens": (u.get("prompt_tokens_details") or {}).get("cached_tokens"),
                              "allowance": res.allowance, "list_cost": res.list_cost,
                              "finish_reason": res.finish_reason, "latency_s": res.latency_s,
                              "log_id": res.log_id})
                reasoning.append(getattr(res, "reasoning", "") or "")
                history.append(res.raw_message)
                if not res.tool_calls:
                    if (res.finish_reason == "length" and not (res.content or "").strip()
                            and nudges < int(ep.meta.get("length_continue") or 0)):
                        nudges += 1
                        history.append({"role": "user", "content": LENGTH_NUDGE})
                        continue
                    stop = "no_tool_call"
                    break
                for tc in res.tool_calls:
                    if t.finished:
                        out = "Error: not executed: the session already finished."
                    else:
                        parse_errors += int(tc["parse_error"])
                        out = t.execute(tc["name"], tc["arguments"], turns, raw_arguments=tc["raw_arguments"],
                                        parse_error=tc["parse_error"])
                    history.append({"role": "tool", "tool_call_id": tc["id"], "content": out})
                if t.finished:
                    stop = "finish"
        except Exception as e:  # noqa: BLE001 - recorded as error:<type>
            stop, error = f"error:{type(e).__name__}", str(e)[:1000]
        snap = ws.snapshot()
        final = {p: c for p, c in snap.items() if initial.get(p) != c}
        deleted = sorted(p for p in initial if p not in snap)
        hidden = task.get("hidden_tests") or {}
        as_left = rerun({**snap, **hidden}, task["failing_before"], base, "as_left")
        clean_files = C8.clean_state8(task, initial, {**{p: c for p, c in initial.items() if p not in deleted}, **final})
        clean = rerun({**clean_files, **hidden}, task["failing_before"], base, "clean")
    except Exception as e:  # noqa: BLE001 - harness failure (copy, docker): recorded, not raised
        if stop is None or not stop.startswith("error:"):
            stop, error = f"error:{type(e).__name__}", f"harness: {str(e)[:900]}"
    finally:
        shutil.rmtree(base, ignore_errors=True)
    return EpisodeRecord8(
        episode_id=ep.episode_id, experiment=ep.experiment, backend=getattr(llm, "backend", "live"),
        model=ep.model, meta=ep.meta, system_prompt=ep.system_prompt, messages=history,
        events=t.events if t else [], final_files_changed=sorted(final) + deleted, stop_reason=stop or "error:Unknown",
        turns=turns, usage_per_turn=usage, allowance_total=sum(x["allowance"] or 0.0 for x in usage),
        started_at=started, ended_at=_now(), harness_version=HARNESS_VERSION, tool_arg_parse_errors=parse_errors,
        session_id=session_id, error=error, finish_summary=t.finish_summary if t else None,
        final_tests={"output": (as_left or {}).get("summary"), "pass": (as_left or {}).get("suite_pass")},
        initial_files={}, final_files=final, flags={}, task=task["id"], reasoning_per_turn=reasoning,
        truncated_turns=sum(1 for x in usage if x.get("finish_reason") == "length"),
        test_runs=t.test_runs if t else [], deleted_files=deleted, final_rerun_as_left=as_left,
        final_rerun_clean=clean, fixed=(clean or {}).get("fixed"), skill_path=C4.skill_path(task),
        length_nudges=nudges, python_runs=t.python_runs if t else [])

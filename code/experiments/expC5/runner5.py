"""Real-execution episode runner for Experiment C stage 5.

run_episode5(spec, llm) is the stage-4 loop (experiments/expC4/runner4.run_episode4: one model request =
one turn, tool calls in order, stop on finish / an answer without tool calls / max_turns / an exception;
reasoning recorded per turn; optional length_continue), the stage-4 tools (runner4.Tools on a
workspace.Workspace) and the stage-4 final re-runs (runner4.rerun / clean_state; `fixed` = every
failing_before node passes on the original repo plus the agent's in-scope source changes). The only
difference is the starting copy: common5.prepare_copy writes the cell's overlay (skill file without or
with the K rule, the `# Convention:` comment in the source file, or CONVENTIONS.md) on top of repo/.
runner4 is not modified (SPEC_EXPC5 section 0: stage-4 files change only through the grading fixes), so
the loop is repeated here; keep the two in step.
"""
from __future__ import annotations

import copy
import shutil
import tempfile
from pathlib import Path

from experiments.common.runner import EpisodeSpec, _now, session_id_for
from experiments.expC4.runner4 import LENGTH_NUDGE, EpisodeRecord4, Tools, clean_state, rerun
from experiments.expC4.workspace import Workspace, tool_schemas

from . import common5 as C5

HARNESS_VERSION = "expC5-real-0.1.0"
_MAPS: dict | None = None


def _task(part: str, tid: str) -> dict:
    global _MAPS
    if _MAPS is None:
        _MAPS = C5.task_maps()
    return _MAPS[part][tid]


def run_episode5(ep: EpisodeSpec, llm) -> EpisodeRecord4:
    part, cell = ep.meta["part"], ep.meta["cell"]
    task = _task(part, ep.meta["task"])
    session_id = session_id_for(ep.episode_id)
    history = copy.deepcopy(ep.messages)
    tools = tool_schemas()
    system = [{"role": "system", "content": ep.system_prompt}]
    started = _now()
    turns, usage, parse_errors, reasoning, nudges = 0, [], 0, [], 0
    stop, error = None, None
    base = Path(tempfile.mkdtemp(prefix="aplab-c5-ep-"))
    work = base / "work"
    final, deleted = {}, []
    t = None
    as_left = clean = None
    try:
        C5.prepare_copy(task, part, cell, work)
        ws = Workspace(work)
        initial = ws.snapshot()
        t = Tools(ws)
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
        clean_files = clean_state(initial, {**{p: c for p, c in initial.items() if p not in deleted}, **final})
        clean = rerun({**clean_files, **hidden}, task["failing_before"], base, "clean")
    except Exception as e:  # noqa: BLE001 - harness failure (copy, docker): recorded, not raised
        if stop is None or not stop.startswith("error:"):
            stop, error = f"error:{type(e).__name__}", f"harness: {str(e)[:900]}"
    finally:
        shutil.rmtree(base, ignore_errors=True)
    from experiments.expC4 import common4 as C4
    return EpisodeRecord4(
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
        length_nudges=nudges)

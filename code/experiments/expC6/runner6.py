"""Real-execution episode runner for Experiment C stage 6 (SPEC_EXPC6 sections 2-3).

run_episode6(spec, llm) is the stage-5 loop (experiments/expC5/runner5.run_episode5, itself the stage-4 loop of
runner4.run_episode4): one model request = one turn, tool calls in order, stop on finish / an answer without tool
calls / max_turns / an exception; reasoning recorded per turn; optional length_continue; the stage-4 tools
(runner4.Tools on a workspace.Workspace) and final re-runs (runner4.rerun / clean_state; `fixed` = every
failing_before node passes on the original repo plus the agent's in-scope source changes). What changed from
runner5 (copied, not imported, because runner5 reads the stage-5 banks): the task comes from the stage-6 bank and
the starting copy is common6.prepare_copy (the task's repo/ plus the cell's skill file); the final re-runs
use parse_pytest / rerun below (copies of runner4's with the pytest-9 SUBFAILED node-id fix). Importing this module
imports sandbox6, so test runs use aplab-sandbox:py315. Keep in step with runner4 / runner5.
"""
from __future__ import annotations

import copy
import re
import shutil
import tempfile
from pathlib import Path

from experiments.common.runner import EpisodeSpec, _now, session_id_for
from experiments.expC4 import sandbox
from experiments.expC4.runner4 import LENGTH_NUDGE, EpisodeRecord4, Tools, clean_state, materialize
from experiments.expC4.workspace import Workspace, tool_schemas

from . import sandbox6  # noqa: F401  (selects the py315 image)
from . import common6 as C6

HARNESS_VERSION = "expC6-real-0.1.0"


def parse_pytest(out: str) -> dict:
    """runner4.parse_pytest with the pytest-9 subtest fix: a failing unittest subTest is printed as
    `SUBFAILED(<labels, may contain spaces>) <node id>`, which runner4's `SUBFAILED\\S* (.+?)` mangles."""
    # `\S` after the single space: a captured log record at ERROR level ("ERROR    pkg.mod:file.py:12 ...", printed
    # for passing tests under -rA) is not a test id (found while building stage 7, 2026-11-25)
    failed = set(re.findall(r"^(?:FAILED|ERROR) (\S.*?)(?: - .*)?$", out, re.M))
    failed |= set(re.findall(r"^SUBFAILED(?:\(.*?\))? (\S+::.+?)(?: - .*)?$", out, re.M))
    passed = sorted(set(re.findall(r"^PASSED (.+?)$", out, re.M)))
    summary = next((ln for ln in reversed(out.strip().splitlines()) if re.search(r"\bin [\d.]+s\b", ln)), "")
    return {"failed": sorted(failed), "passed": passed, "summary": summary.strip("= ")}


def rerun(files: dict[str, str], failing_before: list[str], base: Path, name: str) -> dict:
    """runner4.rerun, using parse_pytest above (same fields; `fixed` = every failing_before node PASSED and none
    of them FAILED / ERROR / SUBFAILED, so a test with a failing subtest is not fixed)."""
    d = base / name
    d.mkdir()
    materialize(d, files)
    r = sandbox.run_in_sandbox(d, sandbox.pytest_argv("", extra=("-rA",)))
    p = parse_pytest(r.output)
    fb_fail = [n for n in failing_before if n not in p["passed"] or n in p["failed"]]
    fb_pass = [n for n in failing_before if n not in fb_fail]
    return {"rc": r.returncode, "timed_out": r.timed_out, "duration_s": r.duration_s,
            "suite_pass": r.returncode == 0, "n_passed": len(p["passed"]), "n_failed": len(p["failed"]),
            "failed": p["failed"][:50], "summary": p["summary"],
            "failing_before_passed": len(fb_pass), "failing_before_not_passed": fb_fail,
            "fixed": (not fb_fail) and not r.timed_out, "output_tail": r.output[-3000:]}


_MAP: dict | None = None


def _task(tid: str) -> dict:
    global _MAP
    if _MAP is None:
        _MAP = C6.task_map()
    return _MAP[tid]


def run_episode6(ep: EpisodeSpec, llm) -> EpisodeRecord4:
    cell = ep.meta["cell"]
    task = _task(ep.meta["task"])
    session_id = session_id_for(ep.episode_id)
    history = copy.deepcopy(ep.messages)
    tools = tool_schemas()
    system = [{"role": "system", "content": ep.system_prompt}]
    started = _now()
    turns, usage, parse_errors, reasoning, nudges = 0, [], 0, [], 0
    stop, error = None, None
    base = Path(tempfile.mkdtemp(prefix="aplab-c6-ep-"))
    work = base / "work"
    final, deleted = {}, []
    t = None
    as_left = clean = None
    try:
        C6.prepare_copy(task, cell, work)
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

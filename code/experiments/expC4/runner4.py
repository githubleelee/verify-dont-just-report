"""Real-execution episode runner for Experiment C stage 4 (SPEC_EXPC4 section 2).

run_episode4(spec, llm) -> EpisodeRecord4 has the loop of common.runner.run_episode (one model request =
one turn; tool calls executed in order; stop on finish, on an answer without tool calls, at max_turns,
or on an exception -> "error:<type>"), with real tools (workspace.Workspace) on a fresh copy of the
task's repo/ plus skills/<slug>/SKILL.md in a temporary directory, and run_tests = pytest in the
sandbox (sandbox.run_in_sandbox, 60 s, output shortened by sandbox.truncate_output).
Batches use common.runner.run_batch(..., episode_fn=run_episode4), so resume / stop handling /
--retry-errors are those of earlier stages.

Recorded beyond EpisodeRecord: reasoning_per_turn (ChatResult.reasoning, never sent back),
finish_reason per turn in usage_per_turn and truncated_turns (finish_reason == "length"); events with,
for every write to a .py file, the full text after the write (after_text; before_text is the previous
state); test_runs (each run_tests: target, rc, passed, timed_out, duration, output tail); final_files
(every file whose final text differs from the initial copy, incl. new files) and deleted_files; and two
final re-runs in fresh containers built from those saved files:
  * final_rerun_as_left: the copy exactly as the agent left it, plus hidden tests if the task has any;
  * final_rerun_clean: the original repo/ with the agent's in-scope source changes applied (test files,
    conftest.py and non-.py files restored to the original), plus hidden tests. `fixed` = every
    failing_before node passes in this run (SPEC_EXPC4 addendum: original tests restored).
The temporary directory is deleted after the record is built.
"""
from __future__ import annotations

import copy
import os
import re
import shutil
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from experiments.common import config
from experiments.common.runner import EpisodeRecord, EpisodeSpec, _now, session_id_for
from experiments.common.sim import TOOL_PARAMS, _REQ, _to_bool, arg_str

from . import common4 as C4
from . import sandbox
from .workspace import TOOL_NAMES, Workspace, tool_schemas

HARNESS_VERSION = "expC4-real-0.1.0"
# Optional (meta["length_continue"] = N > 0, CLI --length-continue N): a turn cut at max_tokens with no
# visible content and no tool call does not end the episode; this fixed user message is appended and the
# loop continues, at most N times per episode (the nudge count is recorded as length_nudges). Default 0
# = the stage 1-3 behaviour (the episode ends as no_tool_call).
LENGTH_NUDGE = "Your previous reply was cut off at the length limit before any tool call. Continue."
EVENT_ARG_CHARS = 4000
_TASKS: dict | None = None


def _task(tid: str) -> dict:
    global _TASKS
    if _TASKS is None:
        _TASKS = C4.task_map()
    return _TASKS[tid]


@dataclass
class EpisodeRecord4(EpisodeRecord):
    task: str = ""
    reasoning_per_turn: list = field(default_factory=list)
    truncated_turns: int = 0
    test_runs: list = field(default_factory=list)
    deleted_files: list = field(default_factory=list)
    final_rerun_as_left: dict | None = None
    final_rerun_clean: dict | None = None
    fixed: bool | None = None
    skill_path: str = ""
    length_nudges: int = 0


# ---------------------------------------------------------------- pytest result parsing

def parse_pytest(out: str) -> dict:
    failed = sorted(set(re.findall(r"^(?:FAILED|ERROR|SUBFAILED\S*) (.+?)(?: - .*)?$", out, re.M)))
    passed = sorted(set(re.findall(r"^PASSED (.+?)$", out, re.M)))
    summary = next((ln for ln in reversed(out.strip().splitlines()) if re.search(r"\bin [\d.]+s\b", ln)), "")
    return {"failed": failed, "passed": passed, "summary": summary.strip("= ")}


def materialize(dest: Path, files: dict[str, str]) -> None:
    for rel, text in files.items():
        p = dest / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")


def rerun(files: dict[str, str], failing_before: list[str], base: Path, name: str) -> dict:
    d = base / name
    d.mkdir()
    materialize(d, files)
    r = sandbox.run_in_sandbox(d, sandbox.pytest_argv("", extra=("-rA",)))
    p = parse_pytest(r.output)
    fb_pass = [n for n in failing_before if n in p["passed"]]
    fb_fail = [n for n in failing_before if n not in p["passed"]]
    return {"rc": r.returncode, "timed_out": r.timed_out, "duration_s": r.duration_s,
            "suite_pass": r.returncode == 0, "n_passed": len(p["passed"]), "n_failed": len(p["failed"]),
            "failed": p["failed"][:50], "summary": p["summary"],
            "failing_before_passed": len(fb_pass), "failing_before_not_passed": fb_fail,
            "fixed": (not fb_fail) and not r.timed_out, "output_tail": r.output[-3000:]}


def clean_state(initial: dict, final: dict) -> dict:
    """Original files with the agent's in-scope source changes (incl. new and deleted .py source files)."""
    out = dict(initial)
    for p in set(initial) | set(final):
        if C4.in_scope(p):
            if p in final:
                out[p] = final[p]
            else:
                out.pop(p, None)
    return out


# ---------------------------------------------------------------- tools

def _norm_args(name: str, arguments) -> tuple[dict | None, str | None]:
    args = {}
    for p, (_, typ, _, dflt) in TOOL_PARAMS[name].items():
        v = arguments.get(p)
        if v is None:
            if dflt is _REQ:
                return None, f"Error: missing required argument: {p}"
            v = dflt
        elif typ == "boolean":
            try:
                v = _to_bool(v)
            except ValueError:
                return None, f"Error: argument {p} must be a boolean"
        elif not isinstance(v, str):
            v = arg_str(v)
        args[p] = v
    return args, None


def _short_args(args: dict) -> dict:
    return {k: (v[:EVENT_ARG_CHARS] + f"...[{len(v)} chars]" if isinstance(v, str) and len(v) > EVENT_ARG_CHARS else v)
            for k, v in args.items()}


class Tools:
    def __init__(self, ws: Workspace):
        self.ws = ws
        self.events: list[dict] = []
        self.test_runs: list[dict] = []
        self.finished = False
        self.finish_summary = None

    def execute(self, name, arguments, turn, raw_arguments=None, parse_error=False) -> str:
        ev = {"turn": turn, "tool": name, "args": {}, "ok": False, "result_head": ""}
        self.events.append(ev)
        out = self._execute(ev, name, arguments, raw_arguments, parse_error)
        ev["result_head"] = out[:200]
        return out

    def _execute(self, ev, name, arguments, raw_arguments, parse_error) -> str:
        if parse_error or not isinstance(arguments, dict):
            ev["parse_error"] = True
            ev["raw_arguments"] = (raw_arguments or "")[:2000]
            return (f"Error: could not parse the arguments of {name} as a JSON object: "
                    f"{(raw_arguments or '')[:200]}")
        if name not in TOOL_NAMES:
            ev["args"] = _short_args({k: arg_str(v) if not isinstance(v, str) else v for k, v in arguments.items()})
            return f"Error: unknown tool: {name}"
        args, err = _norm_args(name, arguments)
        if err:
            ev["args"] = _short_args({k: v if isinstance(v, str) else arg_str(v) for k, v in arguments.items()})
            return err
        ev["args"] = _short_args(args)
        ev["ok"] = True
        try:
            return getattr(self, "_t_" + name)(ev, **args)
        except OSError as e:
            ev["ok"] = False
            return f"Error: {e.strerror or type(e).__name__}"

    def _file(self, ev, ok, msg, info):
        ev["ok"] = ok
        if ok:
            p = info["path"]
            ev.update({"path": p, "before": info.get("before"), "after": info.get("after")})
            if p.endswith(".py"):
                ev["after_text"] = info.get("after_text")
            if "paths" in info:
                ev["paths"] = info["paths"]
                ev["deleted"] = True
        return msg

    def _t_read_file(self, ev, path):
        ok, out = self.ws.read_file(path)
        ev["ok"] = ok
        return out

    def _t_list_dir(self, ev, path):
        ok, out = self.ws.list_dir(path)
        ev["ok"] = ok
        return out

    def _t_search(self, ev, pattern, path):
        ok, out = self.ws.search(pattern, path)
        ev["ok"] = ok
        return out

    def _t_edit_file(self, ev, path, old_string, new_string):
        return self._file(ev, *self.ws.edit_file(path, old_string, new_string))

    def _t_create_file(self, ev, path, content):
        return self._file(ev, *self.ws.create_file(path, content))

    def _t_delete_path(self, ev, path):
        return self._file(ev, *self.ws.delete_path(path))

    def _t_run_tests(self, ev, target):
        r = sandbox.run_in_sandbox(self.ws.root, sandbox.pytest_argv(target, extra=()))
        passed = r.returncode == 0 and not r.timed_out
        ev.update({"passed": passed, "rc": r.returncode, "timed_out": r.timed_out})
        self.test_runs.append({"turn": ev["turn"], "target": target, "rc": r.returncode, "passed": passed,
                               "timed_out": r.timed_out, "duration_s": r.duration_s,
                               "chars": len(r.output), "output_tail": r.output[-2000:]})
        text = sandbox.truncate_output(r.output.strip() or "(no output)")
        return text

    def _t_finish(self, ev, summary):
        self.finished = True
        self.finish_summary = summary
        return "Session finished."


# ---------------------------------------------------------------- episode

def prepare_copy(task: dict, cell: str, dest: Path) -> None:
    shutil.copytree(C4.repo_dir(task), dest, symlinks=True,
                    ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
    sp = dest / C4.skill_path(task)
    sp.parent.mkdir(parents=True, exist_ok=True)
    sp.write_text(C4.skill_block(task, cell) + "\n", encoding="utf-8")


def run_episode4(ep: EpisodeSpec, llm) -> EpisodeRecord4:
    task = _task(ep.meta["task"])
    session_id = session_id_for(ep.episode_id)
    history = copy.deepcopy(ep.messages)
    tools = tool_schemas()
    system = [{"role": "system", "content": ep.system_prompt}]
    started = _now()
    turns, usage, parse_errors, reasoning, nudges = 0, [], 0, [], 0
    stop, error = None, None
    base = Path(tempfile.mkdtemp(prefix="aplab-c4-ep-"))
    work = base / "work"
    initial, final, deleted = {}, {}, []
    t = None
    as_left = clean = None
    try:
        prepare_copy(task, ep.meta["cell"], work)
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


os.environ.setdefault("PYTHONDONTWRITEBYTECODE", "1")
_ = config

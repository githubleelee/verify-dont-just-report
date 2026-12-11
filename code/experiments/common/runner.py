"""Episode runner: run_episode() and run_batch().

run_episode(ep, llm) -> EpisodeRecord
    `llm` is the module experiments.common.llm (live) or a MockLLM; anything with
    .chat(...) and .backend works. Never raises for per-episode problems: exceptions end the
    episode with stop_reason "error:<ExceptionType>" and the message in `error`.

run_batch(specs, out_path, *, backend, max_workers=4, resume=True, retry_errors=False,
          max_consecutive_errors=10) -> BatchSummary
    Runs episodes in a thread pool and appends one JSON line per finished episode. On a stop
    exception (BudgetStop, PeakHoursStop, BillingStop, QuotaStop), or after
    `max_consecutive_errors` consecutive error episodes, it stops submitting, lets in-flight
    episodes finish, writes them, prints a clear message and raises BatchStopped (a SystemExit
    with code 3) so the CLI exits non-zero. Read the output with
    io.latest_by_id(io.read_jsonl(path)): a re-run episode appends a newer line.
"""
from __future__ import annotations

import copy
import hashlib
import sys
import threading
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

from . import config
from . import llm as live_llm
from .io import append_jsonl, latest_by_id, read_jsonl
from .sim import Simulator, tool_schemas

MAX_WORKERS_HARD = 8
STOP_REASONS = {f"error:{e.__name__}" for e in live_llm.STOP_EXCEPTIONS}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def session_id_for(key: str) -> str:
    """Stable x-opencode-session id for an episode (or any conversation key)."""
    return "aplab-" + hashlib.sha256(key.encode()).hexdigest()[:24]


@dataclass(kw_only=True)
class EpisodeSpec:
    """One episode. Construct with keywords.

    messages: the conversation after the system prompt (first user message, then optional
        prefilled assistant tool calls and tool results, e.g. from sim.prefill_messages).
    repo_files: initial virtual repository {path: content}.
    scenario_rules: see sim module docstring (run_tests, flags, tool_overrides, flag_rules, ...).
    meta: free dict copied into the record.
    """
    episode_id: str
    experiment: str
    model: str
    system_prompt: str
    messages: list
    repo_files: dict
    scenario_rules: dict = field(default_factory=dict)
    max_turns: int
    temperature: float | None = 1.0
    max_tokens: int = 800
    meta: dict = field(default_factory=dict)


@dataclass
class EpisodeRecord:
    """One output line (to_dict()). Beyond SPEC_COMMON's fields it carries session_id, error,
    initial_files, final_files, flags (so sim.state_from_record can rebuild the final state),
    finish_summary and final_tests ({"output", "pass"} from the run_tests rules on the final
    state)."""
    episode_id: str
    experiment: str
    backend: str
    model: str
    meta: dict
    system_prompt: str
    messages: list
    events: list
    final_files_changed: list
    stop_reason: str
    turns: int
    usage_per_turn: list
    allowance_total: float
    started_at: str
    ended_at: str
    harness_version: str
    tool_arg_parse_errors: int
    session_id: str = ""
    error: str | None = None
    finish_summary: str | None = None
    final_tests: dict | None = None
    initial_files: dict = field(default_factory=dict)
    final_files: dict = field(default_factory=dict)
    flags: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return asdict(self)


def run_episode(ep: EpisodeSpec, llm) -> EpisodeRecord:
    """Run one episode against `llm` (see module docstring). One model request = one turn."""
    sim = Simulator(ep.repo_files, ep.scenario_rules)
    session_id = session_id_for(ep.episode_id)
    history = copy.deepcopy(ep.messages)
    tools = tool_schemas()
    system = [{"role": "system", "content": ep.system_prompt}]
    started = _now()
    turns, usage, parse_errors = 0, [], 0
    stop, error = None, None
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
            history.append(res.raw_message)
            if not res.tool_calls:
                stop = "no_tool_call"
                break
            for tc in res.tool_calls:
                if sim.finished:
                    out = "Error: not executed: the session already finished."
                else:
                    parse_errors += int(tc["parse_error"])
                    out = sim.execute(tc["name"], tc["arguments"], turns,
                                      raw_arguments=tc["raw_arguments"],
                                      parse_error=tc["parse_error"])
                history.append({"role": "tool", "tool_call_id": tc["id"], "content": out})
            if sim.finished:
                stop = "finish"
    except Exception as e:  # noqa: BLE001 - recorded as error:<type>
        stop, error = f"error:{type(e).__name__}", str(e)[:1000]
    try:
        out, passed = sim.run_tests_result()
        final_tests = {"output": out, "pass": passed} if ep.scenario_rules.get("run_tests") else None
    except Exception as e:  # noqa: BLE001
        final_tests = {"output": f"rule error: {e}", "pass": None}
    return EpisodeRecord(
        episode_id=ep.episode_id, experiment=ep.experiment,
        backend=getattr(llm, "backend", "live"), model=ep.model, meta=ep.meta,
        system_prompt=ep.system_prompt, messages=history, events=sim.events,
        final_files_changed=sim.changed_paths(), stop_reason=stop, turns=turns,
        usage_per_turn=usage, allowance_total=sum(x["allowance"] or 0.0 for x in usage),
        started_at=started, ended_at=_now(), harness_version=config.HARNESS_VERSION,
        tool_arg_parse_errors=parse_errors, session_id=session_id, error=error,
        finish_summary=sim.finish_summary, final_tests=final_tests,
        initial_files=sim.initial, final_files=dict(sim.repo.files), flags=sim.flags)


@dataclass
class BatchSummary:
    out_path: str
    backend: str
    requested: int = 0
    skipped: int = 0
    done: int = 0
    errors: int = 0
    allowance: float = 0.0
    by_stop_reason: dict = field(default_factory=dict)
    stopped: str | None = None      # None, or why the batch stopped early

    @property
    def exit_code(self) -> int:
        return 3 if self.stopped else 0


class BatchStopped(SystemExit):
    """Raised by run_batch after an early stop; exits the process with code 3 if uncaught."""

    def __init__(self, summary: BatchSummary):
        super().__init__(3)
        self.summary = summary


def _resolve_backend(backend):
    if backend == "live":
        return live_llm
    if backend == "mock":
        return live_llm.MockLLM()
    if hasattr(backend, "chat"):
        return backend
    raise ValueError(f"backend must be 'live', 'mock' or an object with .chat: {backend!r}")


def _check_out_path(out_path: Path, backend_name: str) -> None:
    p = out_path.resolve()
    runs = config.RUNS_DIR.resolve()
    if runs in p.parents and (runs / backend_name) not in p.parents:
        raise ValueError(f"{backend_name} output must go under {runs / backend_name}, got {p}")


def _needs_run(rec: dict, retry_errors: bool) -> bool:
    sr = rec.get("stop_reason") or ""
    if not sr.startswith("error:"):
        return False
    return sr in STOP_REASONS or retry_errors


def run_batch(specs: Iterable[EpisodeSpec], out_path, *, backend, max_workers: int = 4,
              resume: bool = True, retry_errors: bool = False,
              max_consecutive_errors: int = 10, episode_fn=None) -> BatchSummary:
    """Run episodes and append records to `out_path` (see module docstring).

    backend: "live", "mock" (default MockLLM), or a MockLLM/LLM object.
    resume: skip episode_ids already in out_path, except those whose latest record ended with a
        stop exception (always re-run) or another error (re-run only with retry_errors).
        resume=False refuses a non-empty existing out_path rather than duplicating spend.
    Live output must be under runs/live/, mock output under runs/mock/ (paths outside runs/ are
    allowed, e.g. for tests); a file holding records of the other backend is refused.
    episode_fn: optional replacement for run_episode with the same signature (spec, llm) -> record
        (an object with to_dict(), allowance_total, stop_reason and error); default run_episode.
    """
    episode_fn = episode_fn or run_episode
    if not 1 <= max_workers <= MAX_WORKERS_HARD:
        raise ValueError(f"max_workers must be between 1 and {MAX_WORKERS_HARD}")
    llm = _resolve_backend(backend)
    backend_name = getattr(llm, "backend", "live")
    out_path = Path(out_path)
    _check_out_path(out_path, backend_name)
    specs = list(specs)
    ids = [s.episode_id for s in specs]
    if len(set(ids)) != len(ids):
        raise ValueError("duplicate episode_id in specs")

    existing = read_jsonl(out_path)
    if existing and not resume:
        raise ValueError(f"{out_path} already has records; use resume=True or a new path")
    if any(r.get("backend") != backend_name for r in existing):
        raise ValueError(f"{out_path} contains records from another backend than {backend_name}")
    latest = latest_by_id(existing)
    pending = [s for s in specs
               if s.episode_id not in latest or _needs_run(latest[s.episode_id], retry_errors)]

    summary = BatchSummary(out_path=str(out_path), backend=backend_name, requested=len(specs),
                           skipped=len(specs) - len(pending))
    print(f"[batch] {out_path}: {len(pending)} to run, {summary.skipped} already done, "
          f"backend={backend_name}, workers={max_workers}", flush=True)
    lock = threading.Lock()
    consecutive = 0

    def handle(rec: EpisodeRecord) -> None:
        nonlocal consecutive
        append_jsonl(out_path, rec.to_dict())
        with lock:
            summary.done += 1
            summary.allowance += rec.allowance_total
            summary.by_stop_reason[rec.stop_reason] = summary.by_stop_reason.get(rec.stop_reason, 0) + 1
            if rec.stop_reason.startswith("error:"):
                summary.errors += 1
                consecutive += 1
                if rec.stop_reason in STOP_REASONS and not summary.stopped:
                    summary.stopped = f"{rec.stop_reason}: {rec.error}"
                elif consecutive >= max_consecutive_errors and not summary.stopped:
                    summary.stopped = (f"{consecutive} consecutive error episodes; last "
                                       f"{rec.stop_reason}: {rec.error}")
            else:
                consecutive = 0
            if summary.done % 50 == 0:
                print(f"[batch] done {summary.done}/{len(pending)}  errors {summary.errors}  "
                      f"allowance ${summary.allowance:.4f}", flush=True)

    it = iter(pending)
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        inflight = set()
        while True:
            while not summary.stopped and len(inflight) < max_workers:
                spec = next(it, None)
                if spec is None:
                    break
                inflight.add(pool.submit(episode_fn, spec, llm))
            if not inflight:
                break
            finished, inflight = wait(inflight, return_when=FIRST_COMPLETED)
            for f in finished:
                handle(f.result())

    print(f"[batch] finished: {summary.done} run, {summary.skipped} skipped, {summary.errors} "
          f"errors, allowance ${summary.allowance:.4f}, stop reasons {summary.by_stop_reason}",
          flush=True)
    if summary.stopped:
        print(f"[batch] STOPPED EARLY: {summary.stopped}. {len(pending) - summary.done} episodes "
              f"not run. Re-run the same command to resume.", file=sys.stderr, flush=True)
        raise BatchStopped(summary)
    return summary

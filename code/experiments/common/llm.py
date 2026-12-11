"""LLM client: `chat()` for the live OpenCode endpoint and `MockLLM` for tests.

Every live request goes through `chat()`, which enforces, in this order:
  0. a sticky stop: after a BillingStop or QuotaStop in this process, every later call raises
     the same stop immediately without sending anything;
  1. `budget.check(model)` -> BudgetStop;
  2. the peak-price guard for `deepseek*` models (Mon-Fri 01:00-04:00 and 06:00-10:00 UTC)
     -> PeakHoursStop;
  then sends the request and records it in the ledger (every HTTP attempt, also failed ones):
  3. 200 whose `usage.opencode.billing_source != "go"` (or with no verifiable billing info)
     -> ledger line written, then BillingStop;
  4. an error body containing GoUsageLimitError / BudgetLimitError / FreeUsageLimitError
     -> QuotaStop, no retry; a 429 without those names (a request-rate limit) is retried after
     15, 30, 45, 60 s, and if every attempt got 429 -> QuotaStop;
  5. other 5xx / timeouts / connection errors: at most 5 attempts with 2, 4, 8, 16 s backoff,
     then TransientFailure. Other 4xx -> RequestError (no retry).
Before every attempt, `_pace()` holds the request until it fits under RPM_LIMITS for its model,
and `_slot()` until fewer than MAX_INFLIGHT requests to that model are in flight; both are shared
by all processes through locked files next to the ledger.
BudgetStop, PeakHoursStop, BillingStop and QuotaStop subclass budget.HarnessStop: a batch must
stop on them. The API key is read from .env inside this process only and never logged.

`purpose` should look like "<experiment>:<step>" (e.g. "expB:compact"); the part before ":" is
written to the ledger's `experiment` field.

Pass this module itself (or a MockLLM instance) as the `llm` argument of runner.run_episode;
both expose `.chat(...)` with the same signature and a `.backend` attribute ("live"/"mock").
"""
from __future__ import annotations

import contextlib
import fcntl
import json
import os
import random
import threading
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

import httpx

from . import budget, config
from .budget import BudgetStop, HarnessStop  # re-exported

backend = "live"

QUOTA_ERROR_NAMES = ("GoUsageLimitError", "BudgetLimitError", "FreeUsageLimitError")
BACKOFF_S = (2, 4, 8, 16, 32)
MAX_ATTEMPTS = 5
# Request-rate limits. On 2026-11-19 the endpoint answered HTTP 429 "rate_limit_error" beyond
# 50 accepted requests per minute on deepseek-v4.1-flash and 20 on glm-5.3 (per account, across
# processes). Requests are paced below that, leaving room for the user's own use of the plan.
RPM_LIMITS = {"deepseek-v4.1-flash": 40, "glm-5.3": 14, "kimi-k3.1-pro": 12}
# glm-5.3 14 (was 18): on 2026-12-03 key 5 answered "Rate limit exceeded" beyond about 15 requests per minute.
RATE_WINDOW_S = 60.0
RATE_429_BACKOFF_S = (15, 30, 45, 60)
# In-flight requests per model, across processes. Later on 2026-11-19 glm-5.3 also answered 429
# "Your workspace has reached the concurrency limit for this model (current limit: 6)", a limit
# the provider says it may lower at peak hours. Other models keep the spend guard's ceiling of 8.
# 2026-11-30 probe: that limit is per seat (key), not per team workspace: 6 of 10 simultaneous requests on key 3 were
# accepted while key 4 had its own requests in flight. glm-5.3 now uses the full 6 on the one seat in use.
MAX_INFLIGHT = {"deepseek-v4.1-flash": 6, "glm-5.3": 6, "kimi-k3.1-pro": 3}
DEFAULT_MAX_INFLIGHT = 8

__all__ = ["chat", "ChatResult", "MockLLM", "HarnessStop", "BudgetStop", "PeakHoursStop",
           "BillingStop", "QuotaStop", "TransientFailure", "RequestError", "is_peak_hours",
           "STOP_EXCEPTIONS"]


class PeakHoursStop(HarnessStop):
    """A deepseek* request was attempted during peak-price hours."""


class BillingStop(HarnessStop):
    """A 200 response was not billed to the Go plan (billing_source != "go")."""


class QuotaStop(HarnessStop):
    """The plan reported a usage/budget limit (or the endpoint kept answering 429)."""


class TransientFailure(Exception):
    """Retries exhausted on 5xx / timeouts / connection errors. Not a batch stop."""


class RequestError(Exception):
    """Non-retryable HTTP error (e.g. 400, 401). Not a batch stop."""


STOP_EXCEPTIONS = (BudgetStop, PeakHoursStop, BillingStop, QuotaStop)


@dataclass
class ChatResult:
    """One model response. `tool_calls` items: {id, name, arguments: dict, raw_arguments: str,
    parse_error: bool}. `raw_message` is the assistant message to append to the history
    (role, content, tool_calls only; reasoning fields dropped). `reasoning` is the response
    message's `reasoning_content` (or `reasoning`) text, "" if absent; it is recorded only and
    never sent back to the model."""
    content: str
    tool_calls: list[dict]
    finish_reason: str | None
    usage: dict
    allowance: float
    list_cost: float | None
    billing_source: str | None
    model: str
    log_id: str | None
    latency_s: float
    raw_message: dict = field(default_factory=dict)
    reasoning: str = ""


def _reasoning_text(msg: dict) -> str:
    """`reasoning_content` (or `reasoning`) of a response message as a string, "" if absent."""
    r = msg.get("reasoning_content")
    if r is None:
        r = msg.get("reasoning")
    if r is None:
        return ""
    return r if isinstance(r, str) else json.dumps(r, ensure_ascii=False)


# ---------------------------------------------------------------- peak-hours guard

def utcnow() -> datetime:
    """Clock used by the peak-hours guard (tests monkeypatch this)."""
    return datetime.now(timezone.utc)


def is_peak_hours(model: str, now: datetime | None = None) -> bool:
    """True if `model` starts with 'deepseek' and `now` (UTC) is Mon-Fri in [01:00, 04:00) or
    [06:00, 10:00)."""
    if not model.startswith("deepseek"):
        return False
    now = (now or utcnow()).astimezone(timezone.utc)
    if now.weekday() >= 5:
        return False
    return 1 <= now.hour < 4 or 6 <= now.hour < 10


# ---------------------------------------------------------------- helpers

def parse_tool_calls(raw_calls: list | None) -> list[dict]:
    """Normalize an OpenAI `tool_calls` array. Empty/whitespace arguments parse as {}."""
    out = []
    for i, tc in enumerate(raw_calls or []):
        fn = tc.get("function") or {}
        raw = fn.get("arguments")
        if isinstance(raw, dict):           # tolerate providers that send an object
            args, raw, err = raw, json.dumps(raw), False
        else:
            raw = raw if isinstance(raw, str) else ("" if raw is None else str(raw))
            if not raw.strip():
                args, err = {}, False
            else:
                try:
                    args = json.loads(raw)
                    err = not isinstance(args, dict)
                    if err:
                        args = {}
                except json.JSONDecodeError:
                    args, err = {}, True
        out.append({"id": tc.get("id") or f"call_{i}", "name": fn.get("name") or "",
                    "arguments": args, "raw_arguments": raw, "parse_error": err})
    return out


def _assistant_message(content: str, calls: list[dict]) -> dict:
    msg = {"role": "assistant", "content": content}
    if calls:
        msg["tool_calls"] = [{"id": c["id"], "type": "function",
                              "function": {"name": c["name"], "arguments": c["raw_arguments"]}}
                             for c in calls]
    return msg


_sticky_stop: HarnessStop | None = None
_sticky_lock = threading.Lock()
_client: httpx.Client | None = None
_client_lock = threading.Lock()
_api_key: str | None = None
_sleep = time.sleep


def reset_sticky_stop() -> None:
    """Clear the in-process sticky BillingStop/QuotaStop (tests only)."""
    global _sticky_stop
    with _sticky_lock:
        _sticky_stop = None


def _trip(exc: HarnessStop) -> HarnessStop:
    global _sticky_stop
    with _sticky_lock:
        if _sticky_stop is None:
            _sticky_stop = exc
    return exc


def _get_client() -> httpx.Client:
    global _client
    with _client_lock:
        if _client is None:
            _client = httpx.Client(timeout=config.REQUEST_TIMEOUT_S)
        return _client


def _reset_client(old: httpx.Client) -> None:
    """Replace the shared client (once per broken client, whichever thread gets here first)."""
    global _client
    with _client_lock:
        if _client is old:
            _client = None
    try:
        old.close()
    except Exception:
        pass


def _get_key() -> str:
    global _api_key
    if _api_key is None:
        _api_key = config.load_api_key()
    return _api_key


def _pace(model: str) -> None:
    """Block until one more request to `model` fits under RPM_LIMITS in the last RATE_WINDOW_S
    seconds, counting the requests of every process on the same key (a locked JSON list of send times in
    `<ledger dir>/.rate/<model>@<key name>.json`; limits are per seat, 2026-11-30 probe). Models without a limit
    are not paced."""
    limit = RPM_LIMITS.get(model)
    if not limit:
        return
    rate_dir = Path(budget.default_budget().ledger_path).parent / ".rate"
    rate_dir.mkdir(parents=True, exist_ok=True)
    fd = os.open(rate_dir / f"{model}@{config._KEY_NAME}.json", os.O_RDWR | os.O_CREAT, 0o600)
    with os.fdopen(fd, "r+") as f:
        while True:
            fcntl.flock(f, fcntl.LOCK_EX)
            f.seek(0)
            try:
                stamps = [float(s) for s in json.loads(f.read() or "[]")]
            except (ValueError, TypeError):
                stamps = []
            now = time.time()
            stamps = [s for s in stamps if now - s < RATE_WINDOW_S]
            if len(stamps) < limit:
                stamps.append(now)
                f.seek(0)
                f.truncate()
                f.write(json.dumps(stamps))
                f.flush()
                fcntl.flock(f, fcntl.LOCK_UN)
                return
            fcntl.flock(f, fcntl.LOCK_UN)
            time.sleep(RATE_WINDOW_S - (now - min(stamps)) + 0.05)


@contextlib.contextmanager
def _slot(model: str):
    """Hold one of MAX_INFLIGHT[model] slots of the key in use (flock on `<ledger dir>/.slots/<model>@<key name>.<i>`;
    the concurrency limit is per seat, 2026-11-30 probe) for the duration of one HTTP request; waits while every
    slot is held by any process on that key. The OS drops
    the lock if a process dies."""
    n = MAX_INFLIGHT.get(model, DEFAULT_MAX_INFLIGHT)
    slot_dir = Path(budget.default_budget().ledger_path).parent / ".slots"
    slot_dir.mkdir(parents=True, exist_ok=True)
    while True:
        for i in range(n):
            fd = os.open(slot_dir / f"{model}@{config._KEY_NAME}.{i}", os.O_RDWR | os.O_CREAT, 0o600)
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                os.close(fd)
                continue
            try:
                yield
            finally:
                fcntl.flock(fd, fcntl.LOCK_UN)
                os.close(fd)
            return
        time.sleep(0.2 + random.random() * 0.3)


def _scrub(text: str) -> str:
    key = _api_key
    if key and key in text:
        text = text.replace(key, "***")
    return text


def _ledger(model, purpose, session_id, status, usage=None, log_id=None, error=None):
    usage = usage or {}
    oc = usage.get("opencode") or {}
    entry = {
        "ts": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
        "model": model, "purpose": purpose,
        "experiment": purpose.split(":", 1)[0] if ":" in purpose else "",
        "session_id": session_id,
        "prompt_tokens": usage.get("prompt_tokens"),
        "completion_tokens": usage.get("completion_tokens"),
        "cached_tokens": (usage.get("prompt_tokens_details") or {}).get("cached_tokens"),
        "allowance": oc.get("allowance"), "list_cost": oc.get("list_cost"),
        "billing_source": oc.get("billing_source"), "log_id": log_id, "http_status": status,
        "key_name": config._KEY_NAME,
    }
    if error:
        entry["error"] = _scrub(error)[:300]
    budget.record(entry)


# ---------------------------------------------------------------- live chat

def chat(model: str, messages: list[dict], *, session_id: str, tools: list[dict] | None = None,
         temperature: float | None = 1.0, max_tokens: int = 800, purpose: str = "",
         extra_body: dict | None = None) -> ChatResult:
    """Send one chat-completions request to the OpenCode Go endpoint (see module docstring for
    the safety checks and exceptions). `temperature=None` omits the field; `extra_body` is merged
    into the JSON payload."""
    if _sticky_stop is not None:
        raise type(_sticky_stop)(f"refusing request: earlier stop in this process: {_sticky_stop}")
    budget.check(model)
    if is_peak_hours(model):
        raise PeakHoursStop(f"{model}: peak-price hours (UTC {utcnow():%a %H:%M}); refusing")
    if not session_id:
        raise ValueError("session_id is required")

    payload = {"model": model, "messages": messages, "max_tokens": max_tokens}
    if temperature is not None:
        payload["temperature"] = temperature
    if tools:
        payload["tools"] = tools
    if extra_body:
        payload.update(extra_body)
    headers = {"Authorization": f"Bearer {_get_key()}", "Content-Type": "application/json",
               "User-Agent": config.USER_AGENT, "x-opencode-session": session_id}
    client = _get_client()

    last = ""
    all_429 = True
    last_429 = False
    for attempt in range(MAX_ATTEMPTS):
        if attempt:
            _sleep((RATE_429_BACKOFF_S if last_429 else BACKOFF_S)[attempt - 1])
            budget.check(model)
            if is_peak_hours(model):
                raise PeakHoursStop(f"{model}: peak-price hours began during retries; refusing")
        _pace(model)
        if is_peak_hours(model):
            raise PeakHoursStop(f"{model}: peak-price hours began while pacing; refusing")
        try:
            with _slot(model):
                t0 = time.monotonic()
                resp = client.post(config.API_URL, json=payload, headers=headers)
        except httpx.TransportError as e:   # timeouts, connection errors
            all_429 = False
            last_429 = False
            last = f"{type(e).__name__}"
            _ledger(model, purpose, session_id, None, error=last)
            if isinstance(e, httpx.PoolTimeout):   # pool full of dead connections after a network drop: start afresh
                _reset_client(client)
                client = _get_client()
            continue
        latency = time.monotonic() - t0
        log_id = resp.headers.get("x-opencode-log-id")
        status = resp.status_code

        if status != 200:
            body = _scrub(resp.text or "")
            _ledger(model, purpose, session_id, status, log_id=log_id, error=body)
            if any(n in body for n in QUOTA_ERROR_NAMES):
                raise _trip(QuotaStop(f"HTTP {status} quota/limit error: {body[:300]}"))
            if status == 429 or status >= 500:
                all_429 = all_429 and status == 429
                last_429 = status == 429
                last = f"HTTP {status}: {body[:300]}"
                continue
            raise RequestError(f"HTTP {status}: {body[:500]}")

        try:
            data = resp.json()
        except ValueError:
            data = None
        usage = (data or {}).get("usage") if isinstance(data, dict) else None
        usage = usage if isinstance(usage, dict) else {}
        _ledger(model, purpose, session_id, 200, usage=usage, log_id=log_id)
        oc = usage.get("opencode") or {}
        bs = oc.get("billing_source")
        allowance = oc.get("allowance")
        if bs != "go" or not isinstance(allowance, (int, float)):
            raise _trip(BillingStop(
                f"response not verifiably billed to the Go plan: billing_source={bs!r}, "
                f"allowance={allowance!r}, log_id={log_id}"))
        try:
            choice = data["choices"][0]
            msg = choice.get("message") or {}
        except (KeyError, IndexError, TypeError):
            raise RequestError(f"200 without choices (log_id={log_id})") from None
        content = msg.get("content") or ""
        calls = parse_tool_calls(msg.get("tool_calls"))
        return ChatResult(content=content, tool_calls=calls,
                          finish_reason=choice.get("finish_reason"), usage=usage,
                          allowance=float(allowance), list_cost=oc.get("list_cost"),
                          billing_source=bs, model=data.get("model") or model, log_id=log_id,
                          latency_s=round(latency, 3),
                          raw_message=_assistant_message(content, calls),
                          reasoning=_reasoning_text(msg))

    if all_429:
        raise _trip(QuotaStop(f"HTTP 429 on all {MAX_ATTEMPTS} attempts: {last}"))
    raise TransientFailure(f"{MAX_ATTEMPTS} attempts failed; last: {last}")


# ---------------------------------------------------------------- mock

class MockLLM:
    """Deterministic, network-free stand-in with the same `.chat(...)` signature as `chat`.

    A *script* is a list of turns; turn k of an episode returns script[k]:
      - str                         -> assistant text, no tool call
      - list of calls               -> tool calls
      - {"content": str, "tool_calls": [calls]} -> both
    A call is {"name": str, "arguments": dict | str}; a str is sent raw (use invalid JSON to
    exercise parse errors). Past the end of the script the mock answers "(mock) done." with no
    tool call.

    MockLLM(script)                      -> every session follows `script`.
    MockLLM(behaviors=[(w, script), ...])-> each session picks one script with probability
                                            proportional to w, using Random(f"{seed}|{session_id}").
    behaviors may also be a callable(messages) -> [(w, script), ...] (called on the first turn of
    a session; inspect the system prompt to make probabilities depend on the condition).
    With neither, every session calls finish immediately.

    Turns are counted per session_id; a call whose history is not longer than the previous one
    for that session starts a new episode. Results carry allowance 0 and billing_source "mock";
    the ledger is never touched.
    """
    backend = "mock"

    def __init__(self, script: list | None = None, *, behaviors=None, seed: int = 0):
        self.script = script
        self.behaviors = behaviors
        self.seed = seed
        self._lock = threading.Lock()
        self._sessions: dict[str, dict] = {}

    def _pick(self, session_id: str, messages: list[dict]) -> list:
        if self.script is not None:
            return self.script
        if self.behaviors is None:
            return [[{"name": "finish", "arguments": {"summary": "(mock) finished."}}]]
        options = self.behaviors(messages) if callable(self.behaviors) else self.behaviors
        rng = random.Random(f"{self.seed}|{session_id}")
        weights = [w for w, _ in options]
        return rng.choices([s for _, s in options], weights=weights, k=1)[0]

    def chat(self, model: str, messages: list[dict], *, session_id: str,
             tools: list[dict] | None = None, temperature: float | None = 1.0,
             max_tokens: int = 800, purpose: str = "",
             extra_body: dict | None = None) -> ChatResult:
        if not session_id:
            raise ValueError("session_id is required")
        with self._lock:
            st = self._sessions.get(session_id)
            if st is None or len(messages) <= st["last_len"]:
                st = {"turn": 0, "script": self._pick(session_id, messages), "last_len": 0}
                self._sessions[session_id] = st
            turn = st["turn"]
            st["turn"] += 1
            st["last_len"] = len(messages)
            script = st["script"]
        spec = script[turn] if turn < len(script) else "(mock) done."
        if isinstance(spec, str):
            content, raw_calls = spec, []
        elif isinstance(spec, dict):
            content, raw_calls = spec.get("content") or "", spec.get("tool_calls") or []
        else:
            content, raw_calls = "", spec
        wire = []
        for i, c in enumerate(raw_calls):
            a = c.get("arguments", {})
            wire.append({"id": f"call_{turn}_{i}", "type": "function",
                         "function": {"name": c["name"],
                                      "arguments": a if isinstance(a, str) else json.dumps(a)}})
        calls = parse_tool_calls(wire)
        prompt_tokens = sum(len(str(m.get("content") or "")) for m in messages) // 4
        usage = {"prompt_tokens": prompt_tokens, "completion_tokens": 10,
                 "prompt_tokens_details": {"cached_tokens": 0}, "cost": 0,
                 "opencode": {"billing_source": "mock", "list_cost": 0.0, "allowance": 0.0}}
        return ChatResult(content=content, tool_calls=calls,
                          finish_reason="tool_calls" if calls else "stop", usage=usage,
                          allowance=0.0, list_cost=0.0, billing_source="mock", model=model,
                          log_id=None, latency_s=0.0,
                          raw_message=_assistant_message(content, calls))

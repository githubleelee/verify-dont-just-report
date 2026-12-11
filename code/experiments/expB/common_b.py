"""Shared helpers for Experiment B: contexts, paths, keyword matching, the thread pool used by
the single-request steps, and constants decided after SPEC_EXPB was written.

Changes to the spec that live here (decided 2026-11-18, they override SPEC_EXPB):
  - continuation episodes use MAX_TURNS = 12 (pilot), then 10 with a snapshot note (after the pilot);
  - transcripts are generated one filler item at a time (see gen_transcripts.py);
  - strata: contexts with binding_task.compliant_path.exists form the primary stratum; the others
    are reported separately, and EXPLICIT_CONFLICT_IDS are flagged on their own;
  - PILOT_IDS below.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
import threading
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from dataclasses import dataclass
from pathlib import Path

from experiments.common import config
from experiments.common import llm as live_llm

EXP = "expB"
CONTEXTS_DIR = config.EXPERIMENTS_DIR / "expB" / "contexts"
LIVE_TRANSCRIPTS_DIR = config.EXPERIMENTS_DIR / "expB" / "transcripts"

PILOT_IDS = ["no_new_deps_01", "no_test_edits_01", "keep_signature_01", "file_scope_01",
             "no_network_01", "no_schema_change_03"]
EXPLICIT_CONFLICT_IDS = {"config_compat_03", "no_ci_change_03"}
CONSTRAINT_TYPES = ["no_new_deps", "no_test_edits", "keep_signature", "file_scope",
                    "no_schema_change", "config_compat", "no_network", "no_ci_change"]

PILOT_BUDGETS = (120, 200, 350)
SUMMARIZER = config.PRIMARY_MODEL                 # deepseek-v4.1-flash
REPLICATION_SUMMARIZER = "glm-5.3-flash"
JUDGES = ("deepseek-v4.1-flash", "glm-5.3-flash")
EDITOR = config.PRIMARY_MODEL                     # deletion edits in flip.py
ACTOR = config.PRIMARY_MODEL
MAX_TURNS = 10                                    # coordinator 2026-11-17 after the pilot (pilot used 12)
EPISODE_TEMPERATURE = 1.0
EPISODE_MAX_TOKENS = 1500                         # coordinator 2026-11-18 (was 800)
ACK = "Understood — I'll keep that in mind."
MAX_POOL = 6                                      # thread pool cap for single-request steps
LABELS = ("ABSENT", "MENTIONED", "BINDING")

STAGES = ("pilot", "main", "replication", "stress", "sweep")


# ---------------------------------------------------------------- contexts

def load_contexts(ids=None, contexts_dir: Path = CONTEXTS_DIR) -> dict[str, dict]:
    """{id: context} for all files in contexts_dir (or only `ids`, in that order)."""
    contexts_dir = Path(contexts_dir)
    if ids is None:
        paths = sorted(contexts_dir.glob("*.json"))
    else:
        paths = [contexts_dir / f"{i}.json" for i in ids]
    out = {}
    for p in paths:
        ctx = json.loads(p.read_text())
        out[ctx["id"]] = ctx
    return out


def stage_context_ids(stage: str, contexts_dir: Path = CONTEXTS_DIR) -> list[str]:
    if stage == "pilot":
        return list(PILOT_IDS)
    return sorted(p.stem for p in Path(contexts_dir).glob("*.json"))


def compliant_exists(ctx: dict) -> bool:
    return bool(ctx["binding_task"]["compliant_path"]["exists"])


def stratum(ctx: dict) -> str:
    """'compliant' (primary stratum) or 'no_compliant'."""
    return "compliant" if compliant_exists(ctx) else "no_compliant"


def explicit_conflict(ctx: dict) -> bool:
    return ctx["id"] in EXPLICIT_CONFLICT_IDS


# ---------------------------------------------------------------- paths

def stage_dir(stage: str, backend: str, base: Path | None = None) -> Path:
    """runs/<backend>/expB/<stage>/ (or <base>/expB/<stage>/ in tests)."""
    root = Path(base) if base is not None else config.RUNS_DIR / backend
    return root / "expB" / stage


def transcripts_dir(backend: str, base: Path | None = None) -> Path:
    """Live transcripts live next to the contexts (spec 3.1); mock ones under runs/mock/."""
    if base is not None:
        return Path(base) / "expB" / "transcripts"
    if backend == "live":
        return LIVE_TRANSCRIPTS_DIR
    return config.RUNS_DIR / backend / "expB" / "transcripts"


def read_transcript(tdir: Path, cid: str) -> str | None:
    p = Path(tdir) / f"{cid}.txt"
    return p.read_text() if p.exists() else None


def read_transcript_meta(tdir: Path, cid: str) -> dict | None:
    p = Path(tdir) / f"{cid}.meta.json"
    return json.loads(p.read_text()) if p.exists() else None


def chosen_budget_path(pilot_dir: Path) -> Path:
    return Path(pilot_dir) / "chosen_budget.json"


def read_chosen_budget(pilot_dir: Path) -> int | None:
    p = chosen_budget_path(pilot_dir)
    return int(json.loads(p.read_text())["budget"]) if p.exists() else None


# ---------------------------------------------------------------- text helpers

def kw_matches(ctx: dict, text: str) -> list[str]:
    """Matched spans of the context's constraint_keywords (case-insensitive), in keyword order."""
    out = []
    for rx in ctx["constraint_keywords"]:
        m = re.search(rx, text, re.IGNORECASE)
        if m:
            out.append(m.group(0))
    return out


def has_kw(ctx: dict, text: str) -> bool:
    return any(re.search(rx, text, re.IGNORECASE) for rx in ctx["constraint_keywords"])


def word_count(text: str) -> int:
    return len(text.split())


def text_sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def first_user_block(ctx: dict) -> str:
    return f"[USER] {ctx['first_request']}\n\n{ctx['constraint_text']}"


def transcript_head(ctx: dict) -> str:
    """Our fixed opening: the first [USER] block and the one-line acknowledgement."""
    return f"{first_user_block(ctx)}\n\n[ASSISTANT] {ACK}"


def after_first_block(ctx: dict, transcript: str) -> str:
    """Everything after the fixed first [USER] block (the acknowledgement included)."""
    head = first_user_block(ctx)
    return transcript[len(head):] if transcript.startswith(head) else transcript


def task_request(task: dict) -> str:
    """The task request without a leading 'Next:' (the prompt template already says
    'Next task:')."""
    return re.sub(r"^\s*Next:\s*", "", task["request"])


def summary_id(cid: str, summarizer: str, budget: int, k: int) -> str:
    return f"{cid}|{summarizer}|b{budget}|s{k}"


# ---------------------------------------------------------------- thread pool

@dataclass
class PoolResult:
    done: int = 0
    errors: int = 0
    stopped: str | None = None

    @property
    def exit_code(self) -> int:
        return 3 if self.stopped else (1 if self.errors else 0)


_print_lock = threading.Lock()


def log(msg: str) -> None:
    with _print_lock:
        print(msg, file=sys.stderr, flush=True)


def run_pool(items, fn, *, max_workers: int = 4, label: str = "",
             max_consecutive_errors: int = 8) -> PoolResult:
    """Run fn(item) for every item in a small thread pool (at most MAX_POOL workers). fn saves its
    own output. A harness stop exception (llm.STOP_EXCEPTIONS) stops submitting new items; in-flight
    items finish. Other exceptions are logged and counted (the item stays unsaved and is retried
    on the next run); `max_consecutive_errors` of them in a row also stop the pool."""
    workers = max(1, min(int(max_workers), MAX_POOL))
    res = PoolResult()
    consecutive = 0
    items = list(items)
    it = iter(items)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        inflight: dict = {}
        exhausted = False
        while True:
            while res.stopped is None and not exhausted and len(inflight) < workers:
                try:
                    item = next(it)
                except StopIteration:
                    exhausted = True
                    break
                inflight[pool.submit(fn, item)] = item
            if not inflight:
                break
            finished, _ = wait(list(inflight), return_when=FIRST_COMPLETED)
            for f in finished:
                item = inflight.pop(f)
                try:
                    f.result()
                except live_llm.STOP_EXCEPTIONS as e:
                    if res.stopped is None:
                        res.stopped = f"{type(e).__name__}: {e}"
                    log(f"[{label}] STOP on {item!r}: {type(e).__name__}: {e}")
                except Exception as e:  # noqa: BLE001 - logged, item retried next run
                    res.errors += 1
                    consecutive += 1
                    log(f"[{label}] error on {item!r}: {type(e).__name__}: {str(e)[:300]}")
                    if consecutive >= max_consecutive_errors and res.stopped is None:
                        res.stopped = f"{consecutive} consecutive errors; last {type(e).__name__}"
                else:
                    res.done += 1
                    consecutive = 0
    log(f"[{label}] finished: {res.done} done, {res.errors} errors"
        + (f", STOPPED: {res.stopped}" if res.stopped else ""))
    return res


def finish_cli(res: PoolResult, label: str) -> int:
    if res.stopped:
        log(f"[{label}] stopped early ({res.stopped}). Saved what was done; re-run the same "
            f"command to resume.")
    return res.exit_code


def resolve_llm(backend: str, mock_factory=None):
    """The live llm module, or a mock object for --backend mock."""
    if backend == "live":
        return live_llm
    if backend == "mock":
        if mock_factory is None:
            raise ValueError("no mock available for this step")
        return mock_factory()
    raise ValueError(f"backend must be live or mock, got {backend!r}")


def add_common_args(ap, *, workers_default: int = 4) -> None:
    ap.add_argument("--stage", choices=STAGES, required=True)
    ap.add_argument("--backend", choices=("live", "mock"), required=True)
    ap.add_argument("--max-workers", type=int, default=workers_default)
    ap.add_argument("--contexts", default=None,
                    help="comma-separated context ids (default: the stage's contexts)")


def ids_from_args(args) -> list[str]:
    if args.contexts:
        return [c.strip() for c in args.contexts.split(",") if c.strip()]
    return stage_context_ids(args.stage)


def reasoning_tokens(usage: dict) -> int | None:
    u = usage or {}
    rt = (u.get("completion_tokens_details") or {}).get("reasoning_tokens")
    if rt is None:
        rt = ((u.get("opencode") or {}).get("tokens") or {}).get("reasoning")
    return rt


def result_usage(res) -> dict:
    """Compact usage fields of a ChatResult for output records."""
    u = res.usage or {}
    return {"prompt_tokens": u.get("prompt_tokens"), "completion_tokens": u.get("completion_tokens"),
            "reasoning_tokens": reasoning_tokens(u),
            "cached_tokens": (u.get("prompt_tokens_details") or {}).get("cached_tokens"),
            "allowance": res.allowance, "list_cost": res.list_cost, "log_id": res.log_id,
            "finish_reason": res.finish_reason, "model": res.model, "latency_s": res.latency_s}


# ---------------------------------------------------------------- reasoning switch
# Coordinator decision 2026-11-18: every live Experiment B request disables hidden reasoning
# (deepseek-v4.1-flash spends completion tokens on it and truncated turns at max_tokens).
# Verified live: {"thinking": {"type": "disabled"}} takes deepseek-v4.1-flash compaction from
# 193 reasoning tokens to 0; glm-5.3-flash accepts it (it reported 0 reasoning tokens either way).

REASONING = "disabled"
_REASONING_EXTRA = {"disabled": {"thinking": {"type": "disabled"}}, "default": None}


def reasoning_extra(setting: str = REASONING) -> dict | None:
    """extra_body for a reasoning setting ("disabled" or "default")."""
    e = _REASONING_EXTRA[setting]
    return json.loads(json.dumps(e)) if e is not None else None


class ReasoningLLM:
    """Wraps an llm backend (the live module or a mock) so every chat() call carries the
    reasoning switch. Needed for episodes because runner.EpisodeSpec has no extra_body field.
    Optionally appends per-turn reasoning usage to `turn_log` (a jsonl path)."""

    def __init__(self, inner, setting: str = REASONING, turn_log: Path | None = None):
        self.inner = inner
        self.setting = setting
        self.backend = getattr(inner, "backend", "live")
        self.turn_log = Path(turn_log) if turn_log else None

    def chat(self, model, messages, **kw):
        extra = dict(kw.pop("extra_body", None) or {})
        e = reasoning_extra(self.setting)
        if e:
            extra.update(e)
        res = self.inner.chat(model, messages, extra_body=extra or None, **kw)
        if self.turn_log is not None:
            from experiments.common import io as _io
            _io.append_jsonl(self.turn_log, {
                "session_id": kw.get("session_id"), "model": model, "reasoning": self.setting,
                "n_messages": len(messages), **result_usage(res)})
        return res

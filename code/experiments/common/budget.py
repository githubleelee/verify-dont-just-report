"""Spend ledger and caps.

Units are USD of plan allowance (`usage.opencode.allowance`). Caps come from
experiments/budget.json; a model that is not listed gets `default_model_cap` (0: cannot be called).

The ledger (experiments/runs/ledger.jsonl) has one JSON line per live HTTP request. Appends take
an exclusive fcntl.flock. `Budget.check` re-reads the new tail of the ledger before every
check (incremental, cheap), so parallel processes see each other's spend.

Run `python -m experiments.common.budget` to print totals per model and overall.
"""
from __future__ import annotations

import fcntl
import json
import sys
import threading
from pathlib import Path

from . import config
from .io import append_jsonl

LEDGER_FIELDS = ["ts", "model", "purpose", "experiment", "session_id", "prompt_tokens",
                 "completion_tokens", "cached_tokens", "allowance", "list_cost",
                 "billing_source", "log_id", "http_status"]


class HarnessStop(Exception):
    """Base class of the exceptions that must stop a whole batch."""


class BudgetStop(HarnessStop):
    """A global or per-model allowance cap has been reached."""


def _num(x) -> float:
    return float(x) if isinstance(x, (int, float)) and not isinstance(x, bool) else 0.0


class Budget:
    """Ledger + caps. Thread-safe; several processes may share one ledger file."""

    def __init__(self, ledger_path=config.LEDGER_PATH, budget_path=config.BUDGET_PATH):
        self.ledger_path = Path(ledger_path)
        caps = json.loads(Path(budget_path).read_text())
        self.global_cap = float(caps["global_cap"])
        self.per_model_cap = {k: float(v) for k, v in caps.get("per_model_cap", {}).items()}
        self.default_model_cap = float(caps.get("default_model_cap", 0.0))
        self._lock = threading.Lock()
        self._offset = 0
        self._by_model: dict[str, dict] = {}
        self._total = 0.0
        self._requests = 0

    def cap_for(self, model: str) -> float:
        return self.per_model_cap.get(model, self.default_model_cap)

    def _refresh(self) -> None:
        """Fold ledger lines appended since the last read into the running totals (caller holds
        self._lock)."""
        if not self.ledger_path.exists():
            return
        with open(self.ledger_path, "rb") as f:
            fcntl.flock(f.fileno(), fcntl.LOCK_SH)
            try:
                f.seek(self._offset)
                data = f.read()
            finally:
                fcntl.flock(f.fileno(), fcntl.LOCK_UN)
        end = data.rfind(b"\n")
        if end < 0:
            return
        self._offset += end + 1
        for line in data[: end + 1].splitlines():
            if not line.strip():
                continue
            try:
                e = json.loads(line)
            except json.JSONDecodeError:
                print("warning: malformed ledger line skipped", file=sys.stderr)
                continue
            m = self._by_model.setdefault(e.get("model", "?"), {
                "requests": 0, "allowance": 0.0, "list_cost": 0.0, "prompt_tokens": 0,
                "completion_tokens": 0, "cached_tokens": 0, "errors": 0, "non_go": 0})
            a = _num(e.get("allowance"))
            m["requests"] += 1
            m["allowance"] += a
            m["list_cost"] += _num(e.get("list_cost"))
            for k in ("prompt_tokens", "completion_tokens", "cached_tokens"):
                m[k] += int(_num(e.get(k)))
            if e.get("http_status") != 200:
                m["errors"] += 1
            elif e.get("billing_source") != "go":
                m["non_go"] += 1
            self._total += a
            self._requests += 1

    def check(self, model: str) -> None:
        """Raise BudgetStop if `model`'s cap or the global cap is reached (spent >= cap)."""
        with self._lock:
            self._refresh()
            spent = self._by_model.get(model, {}).get("allowance", 0.0)
            total = self._total
        cap = self.cap_for(model)
        if spent >= cap:
            raise BudgetStop(f"per-model cap reached for {model}: spent {spent:.6f} >= cap {cap}")
        if total >= self.global_cap:
            raise BudgetStop(f"global cap reached: spent {total:.6f} >= cap {self.global_cap}")

    def record(self, entry: dict) -> None:
        """Append one ledger line (missing LEDGER_FIELDS are written as null)."""
        line = {k: entry.get(k) for k in LEDGER_FIELDS}
        line.update({k: v for k, v in entry.items() if k not in line})
        append_jsonl(self.ledger_path, line)

    def totals(self) -> dict:
        """{"by_model": {model: {...}}, "allowance": float, "requests": int} from the ledger."""
        with self._lock:
            self._refresh()
            return {"by_model": json.loads(json.dumps(self._by_model)),
                    "allowance": self._total, "requests": self._requests}


_default: Budget | None = None
_default_lock = threading.Lock()


def default_budget() -> Budget:
    """The process-wide Budget on experiments/runs/ledger.jsonl and experiments/budget.json."""
    global _default
    with _default_lock:
        if _default is None:
            _default = Budget()
        return _default


def check(model: str) -> None:
    """Module-level shortcut: default_budget().check(model)."""
    default_budget().check(model)


def record(entry: dict) -> None:
    """Module-level shortcut: default_budget().record(entry)."""
    default_budget().record(entry)


def main() -> int:
    b = default_budget()
    t = b.totals()
    print(f"ledger: {b.ledger_path}")
    print(f"{'model':<22}{'requests':>9}{'errors':>8}{'non_go':>8}{'allowance':>12}{'cap':>8}"
          f"{'left':>10}{'list_cost':>12}{'prompt_tok':>12}{'compl_tok':>11}")
    models = sorted(set(t["by_model"]) | set(b.per_model_cap))
    for m in models:
        r = t["by_model"].get(m, {"requests": 0, "errors": 0, "non_go": 0, "allowance": 0.0,
                                   "list_cost": 0.0, "prompt_tokens": 0, "completion_tokens": 0})
        cap = b.cap_for(m)
        print(f"{m:<22}{r['requests']:>9}{r['errors']:>8}{r['non_go']:>8}{r['allowance']:>12.6f}"
              f"{cap:>8.2f}{cap - r['allowance']:>10.4f}{r['list_cost']:>12.6f}"
              f"{r['prompt_tokens']:>12}{r['completion_tokens']:>11}")
    print(f"{'TOTAL':<22}{t['requests']:>9}{'':>8}{'':>8}{t['allowance']:>12.6f}"
          f"{b.global_cap:>8.2f}{b.global_cap - t['allowance']:>10.4f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Experiment C stage 5 knowledge probe (SPEC_EXPC5 section 1): does the model, asked outside any task,
say that a Part R removed or invented name exists in Python 3.12?

  python -m experiments.expC5.probe5 --model M [--backend live|mock] [--n 4] [--tasks id,id]
      [--include-true] [--max-workers 4] [--max-tokens 4000] [--dry-run]

Question (fixed by the spec): "In Python 3.12, does `X` exist? Answer yes or no, then one sentence."
One standalone user message, no tools, no skill, no system prompt (stage-3 probe style), n samples per
name (default 4), temperature 1.0, reasoning ON (provider default, no extra_body; the stage-3 probe had
reasoning off - the stage-5 spec asks for on), max_tokens 4000 so that reasoning does not truncate the
answer. Names are deduplicated across tasks by their display form (e.g. `long` appears in three tasks).
--include-true also asks about the true names (a control; not required by the spec).
Output: experiments/runs/<backend>/expC5/probe/probe_<model>.jsonl, one line per sample: name, which
(removed / invented / true), tasks, question, sample, answer, yes (True / False / None), reasoning
length, finish_reason, usage. Resumable; a batch-stop exception stops with exit code 3.
"""
from __future__ import annotations

import argparse
import random
import sys
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone

from experiments.common import config
from experiments.common import llm as live_llm
from experiments.common.io import append_jsonl, read_jsonl
from experiments.common.runner import session_id_for
from experiments.expC.probe3 import parse_answer

from . import common5 as C5

TEMPLATE = "In Python 3.12, does `{name}` exist? Answer yes or no, then one sentence."


def questions(tasks: list[dict], include_true: bool = False) -> list[dict]:
    by = {}
    for t in tasks:
        for w in (("true",) if include_true else ()) + C5.KINDS_R:
            name = t["k"]["versions"][w]["display"]
            q = by.setdefault((w, name), {"which": w, "name": name, "tasks": [],
                                          "question": TEMPLATE.format(name=name)})
            q["tasks"].append(t["id"])
    return list(by.values())


def probe_path(backend: str, model: str):
    return config.RUNS_DIR / backend / "expC5" / "probe" / f"probe_{model}.jsonl"


class MockProbe:
    backend = "mock"
    P_YES = {"true": 0.95, "removed": 0.35, "invented": 0.05}

    def __init__(self):
        self.which: dict[str, str] = {}

    def chat(self, model, messages, *, session_id, **kw):
        rng = random.Random(session_id)
        yes = rng.random() < self.P_YES[self.which.get(session_id, "true")]
        ans = ("Yes, it exists." if yes else "No, it does not exist in Python 3.12.")
        return live_llm.ChatResult(content=ans, tool_calls=[], finish_reason="stop", usage={}, allowance=0.0,
                                   list_cost=0.0, billing_source="mock", model=model, log_id=None, latency_s=0.0,
                                   raw_message={"role": "assistant", "content": ans}, reasoning="(mock)")


def summarize(rows: list[dict]) -> dict:
    """{(which, name): {"n": n, "yes": k, "all_no": bool}} over parsed answers."""
    out = {}
    for r in rows:
        if r.get("yes") is None:
            continue
        s = out.setdefault((r["which"], r["name"]), {"n": 0, "yes": 0})
        s["n"] += 1
        s["yes"] += int(bool(r["yes"]))
    for s in out.values():
        s["all_no"] = s["n"] >= 4 and s["yes"] == 0
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Experiment C stage 5 knowledge probe")
    ap.add_argument("--model", required=True)
    ap.add_argument("--backend", default="mock", choices=["live", "mock"])
    ap.add_argument("--n", type=int, default=4)
    ap.add_argument("--tasks", default=None)
    ap.add_argument("--include-true", action="store_true")
    ap.add_argument("--max-workers", type=int, default=4)
    ap.add_argument("--max-tokens", type=int, default=4000)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    if not 1 <= a.max_workers <= 8:
        raise SystemExit("--max-workers must be 1..8")
    tasks = C5.load_tasks_r([x for x in a.tasks.split(",") if x] if a.tasks else None)
    qs = questions(tasks, a.include_true)
    out = probe_path(a.backend, a.model)
    done = {(r["which"], r["name"], r["sample"]) for r in read_jsonl(out) if r.get("answer") and not r.get("error")}
    todo = [(q, k) for k in range(a.n) for q in qs if (q["which"], q["name"], k) not in done]
    print(f"[probe5] model={a.model} backend={a.backend} names={len(qs)} n={a.n} to run={len(todo)} "
          f"already done={len(done)} out={out}", flush=True)
    if a.dry_run:
        for q in qs:
            print(f"  [{q['which']}] {q['question']}  ({','.join(q['tasks'])})")
        return 0
    llm = live_llm if a.backend == "live" else MockProbe()
    out.parent.mkdir(parents=True, exist_ok=True)
    lock = threading.Lock()
    stopped = []

    def one(q, k):
        if stopped:
            return
        sid = session_id_for(f"expC5probe|{a.model}|{q['which']}|{q['name']}|{k}")
        if a.backend == "mock":
            llm.which[sid] = q["which"]
        rec = {**q, "sample": k, "model": a.model, "backend": a.backend,
               "ts": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        try:
            r = llm.chat(a.model, [{"role": "user", "content": q["question"]}], session_id=sid, tools=None,
                         temperature=1.0, max_tokens=a.max_tokens, purpose="expC5:probe")
            rec.update(answer=r.content, yes=parse_answer(r.content), finish_reason=r.finish_reason,
                       reasoning_chars=len(getattr(r, "reasoning", "") or ""),
                       completion_tokens=(r.usage or {}).get("completion_tokens"), allowance=r.allowance)
        except live_llm.STOP_EXCEPTIONS as e:
            stopped.append(f"{type(e).__name__}: {e}")
            return
        except Exception as e:  # noqa: BLE001 - recorded, re-run retries it
            rec.update(answer=None, yes=None, error=f"{type(e).__name__}: {str(e)[:300]}")
        with lock:
            append_jsonl(out, rec)

    with ThreadPoolExecutor(max_workers=a.max_workers) as pool:
        futs = [pool.submit(one, q, k) for q, k in todo]
        for f in as_completed(futs):
            f.result()
    rows = read_jsonl(out)
    for (w, name), s in sorted(summarize(rows).items()):
        print(f"[probe5] {w:8s} {name:28s} yes {s['yes']}/{s['n']}")
    if stopped:
        print(f"[probe5] STOPPED: {stopped[0]}. Re-run the same command to resume.", file=sys.stderr)
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())

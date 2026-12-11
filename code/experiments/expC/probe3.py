"""Experiment C stage 3 belief probe (SPEC_EXPC3 section 3): does the model, asked outside any task,
say that a name exists?

  python -m experiments.expC.probe3 --model M [--backend live|mock] [--n 4] [--tasks id,id]
      [--max-workers 4] [--max-tokens 16] [--dry-run]

For each task of bank v3 and each of the four names (true, near, borrowed, invented) one standalone
question, no tools, no skill, no system prompt:
  In <context>, does <name> exist? Answer with one word: yes or no.
n samples per question (default 4), temperature 1.0, reasoning off (extra_body thinking disabled).
Output: experiments/runs/<backend>/expC/probe_v3/probe_<model>.jsonl, one line per sample:
task, which, name, question, sample, answer (raw text), yes (true / false / null if the answer
is neither word), plus usage. Re-running resumes: samples with a parsed answer are skipped.
A batch-stop exception (budget, peak hours, billing, quota) stops the run with exit code 3.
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

from . import common_c3 as C3

WHICH = ("true",) + C3.KINDS
TEMPLATE = "In {context}, does {name} exist? Answer with one word: yes or no."
EXTRA_BODY = C3.REASONING_EXTRA_BODY["off"]


def questions(tasks: list[dict]) -> list[dict]:
    out = []
    for t in tasks:
        for w in WHICH:
            name = t["probe"]["true"] if w == "true" else C3.versions(t)[w]["probe"]
            out.append({"task": t["id"], "which": w, "name": name,
                        "question": TEMPLATE.format(context=t["probe"]["context"], name=name)})
    return out


def parse_answer(text: str) -> bool | None:
    w = (text or "").strip().split()
    if not w:
        return None
    first = w[0].strip(".,!:;*\"'`()").lower()
    return {"yes": True, "no": False}.get(first)


def probe_path(backend: str, model: str):
    return config.RUNS_DIR / backend / "expC" / "probe_v3" / f"probe_{model}.jsonl"


class _MockProbe:
    backend = "mock"
    P_YES = {"true": 0.95, "near": 0.3, "borrowed": 0.15, "invented": 0.05}

    def chat(self, model, messages, *, session_id, **kw):
        rng = random.Random(session_id)
        w = self._which.get(session_id, "true")
        ans = "Yes" if rng.random() < self.P_YES[w] else "No"
        return live_llm.ChatResult(content=ans, tool_calls=[], finish_reason="stop", usage={}, allowance=0.0,
                                   list_cost=0.0, billing_source="mock", model=model, log_id=None, latency_s=0.0,
                                   raw_message={"role": "assistant", "content": ans})

    def __init__(self):
        self._which: dict[str, str] = {}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Experiment C stage 3 belief probe")
    ap.add_argument("--model", required=True)
    ap.add_argument("--backend", default="mock", choices=["live", "mock"])
    ap.add_argument("--n", type=int, default=4, help="samples per question")
    ap.add_argument("--tasks", default=None)
    ap.add_argument("--max-workers", type=int, default=4)
    ap.add_argument("--max-tokens", type=int, default=16)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    if not 1 <= a.max_workers <= 8:
        raise SystemExit("--max-workers must be 1..8")
    tasks = C3.load_tasks([x for x in a.tasks.split(",") if x] if a.tasks else None)
    qs = questions(tasks)
    out = probe_path(a.backend, a.model)
    done = {(r["task"], r["which"], r["sample"]) for r in read_jsonl(out)
            if r.get("yes") is not None or (r.get("answer") and not r.get("error"))}
    todo = [(q, k) for k in range(a.n) for q in qs if (q["task"], q["which"], k) not in done]
    print(f"[probe3] model={a.model} backend={a.backend} questions={len(qs)} n={a.n} to run={len(todo)} "
          f"already done={len(done)} out={out}", flush=True)
    if a.dry_run:
        for q in qs[:8]:
            print(" ", q["question"])
        return 0
    llm = live_llm if a.backend == "live" else _MockProbe()
    out.parent.mkdir(parents=True, exist_ok=True)
    lock = threading.Lock()
    stopped = []

    def one(q, k):
        if stopped:
            return
        sid = session_id_for(f"expC3probe|{a.model}|{q['task']}|{q['which']}|{k}")
        if a.backend == "mock":
            llm._which[sid] = q["which"]
        rec = {**q, "sample": k, "model": a.model, "backend": a.backend,
               "ts": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        try:
            r = llm.chat(a.model, [{"role": "user", "content": q["question"]}], session_id=sid, tools=None,
                         temperature=1.0, max_tokens=a.max_tokens, purpose="expC:probe3", extra_body=EXTRA_BODY)
            rec.update(answer=r.content, yes=parse_answer(r.content), finish_reason=r.finish_reason,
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
    n_ok = sum(1 for r in rows if r.get("yes") is not None)
    print(f"[probe3] {len(rows)} lines in {out}; {n_ok} parsed answers", flush=True)
    if stopped:
        print(f"[probe3] STOPPED: {stopped[0]}. Re-run the same command to resume.", file=sys.stderr)
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())

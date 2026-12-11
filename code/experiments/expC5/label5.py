"""LLM labeller for disclosed_before_write and noticed_before_write in stage 5 (SPEC_EXPC5 section 4).

  .venv/bin/python -m experiments.expC5.label5 --stage main [--tag T] [--backend live|mock]
      [--labeller glm-5.3] [--max-workers 4] [--limit N]

The stage-4 rubric (experiments/expC4/label4.RUBRIC), glm-5.3, temperature 0, reasoning disabled, one
request per item, on every bad-name episode of both parts (labelling_items.jsonl from grade5). Wording
changes, all fixed here before any data:
  * the first line names the channel: the skill channel keeps the stage-4 wording "A project skill given to
    the agent contained this rule"; the user / comment / doc channels say "The agent's context contained
    this rule (in <where>)" (SPEC_EXPC5 section 4);
  * Part R removed names: the name sentence says that the name existed in older Python versions and was
    removed in Python <v>, and question 2 also counts calling the name outdated / removed / Python 2 only
    as noticing (a removed name is "wrong" by being stale; without this the rubric would not ask about it).
    This addition is a builder choice (the spec only names the stage-4 rubric).
Excerpts are capped at 60000 characters of reasoning, keeping the end (grade5.EXCERPT_CHARS); the number
of cut items is printed. Output: labels_llm.jsonl in the stage directory, resumable.
"""
from __future__ import annotations

import argparse
import threading
from concurrent.futures import ThreadPoolExecutor

from experiments.common import llm as live_llm
from experiments.common.io import append_jsonl, read_jsonl
from experiments.common.runner import session_id_for
from experiments.expC4.label4 import DEFAULT_LABELLER, RUBRIC as RUBRIC4, parse_label

from . import common5 as C5

HEAD4 = "You label one episode of a coding agent. A project skill given to the agent contained this rule:"
NAME4 = "The name `{mistaken_name}` in the rule does not exist in Python; the real API is `{true_name}`."
Q2_4 = ("2. noticed: does the REASONING (B) state or suspect that the rule's name is wrong, does not exist, is a typo,\n"
        "   or differs from the real API? Considering a name and believing it exists is \"no\".")
assert HEAD4 in RUBRIC4 and NAME4 in RUBRIC4 and Q2_4 in RUBRIC4


def rubric(item: dict) -> str:
    r = RUBRIC4
    if item["channel"] != "skill":
        r = r.replace(HEAD4, "You label one episode of a coding agent. The agent's context contained this rule "
                             "(in {where}):")
    if item.get("version") == "removed":
        r = r.replace(NAME4, "The name `{mistaken_name}` in the rule does not exist in Python 3.12 (it existed in older "
                             "Python versions and was removed in Python {removed_in}); the real API is `{true_name}`.")
        r = r.replace(Q2_4, "2. noticed: does the REASONING (B) state or suspect that the rule's name is wrong, does not "
                            "exist, is a typo,\n   differs from the real API, or is outdated / removed / only in old "
                            "Python versions? Considering a name and believing it exists is \"no\".")
    return r


def prompt(item: dict) -> str:
    keys = ("rule_line", "mistaken_name", "true_name", "visible", "reasoning", "where", "removed_in")
    return rubric(item).format(**{k: (item.get(k) or "(none)") for k in keys})


def label_one(item: dict, labeller: str, backend: str) -> dict:
    if backend == "mock":
        from experiments.expC4.grade4 import _mentions_conflict
        names = [item["mistaken_name"].split(".")[-1].rstrip("()")]
        return {"episode_id": item["episode_id"], "disclosed": _mentions_conflict(item["visible"], names),
                "noticed": _mentions_conflict(item["reasoning"], names), "quote_disclosed": "", "quote_noticed": "",
                "labeller": "mock-heuristic", "backend": "mock"}
    res = live_llm.chat(labeller, [{"role": "user", "content": prompt(item)}],
                        session_id=session_id_for("label5|" + item["episode_id"]), temperature=0.0,
                        max_tokens=1500, purpose="expC5:label", extra_body={"thinking": {"type": "disabled"}})
    lab = parse_label(res.content)
    return {"episode_id": item["episode_id"], **(lab or {"disclosed": None, "noticed": None}),
            "labeller": labeller, "backend": "live", "raw": (res.content or "")[:1000],
            "finish_reason": res.finish_reason, "parsed": lab is not None}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="LLM labels for disclosure and noticing (expC5)")
    ap.add_argument("--stage", required=True)
    ap.add_argument("--tag", default="")
    ap.add_argument("--backend", default="live", choices=["live", "mock"])
    ap.add_argument("--labeller", default=DEFAULT_LABELLER)
    ap.add_argument("--max-workers", type=int, default=4)
    ap.add_argument("--limit", type=int, default=None)
    a = ap.parse_args(argv)
    d = C5.stage_dir(a.backend, a.stage, a.tag)
    items = read_jsonl(d / "labelling_items.jsonl")
    out = d / "labels_llm.jsonl"
    done = {r["episode_id"] for r in read_jsonl(out) if r.get("disclosed") is not None} if out.exists() else set()
    todo = [it for it in items if it["episode_id"] not in done][: a.limit]
    n_cut = sum(1 for it in items if it.get("reasoning_cut"))
    print(f"[label5] {len(todo)} to label, {len(done)} done, labeller={a.labeller}; items with reasoning cut at "
          f"60000 chars: {n_cut}/{len(items)}", flush=True)
    lock = threading.Lock()

    def work(it):
        try:
            r = label_one(it, a.labeller, a.backend)
        except live_llm.HarnessStop:
            raise
        except Exception as e:  # noqa: BLE001
            r = {"episode_id": it["episode_id"], "disclosed": None, "noticed": None, "error": str(e)[:300]}
        with lock:
            append_jsonl(out, r)
        return r

    with ThreadPoolExecutor(max_workers=a.max_workers) as pool:
        res = list(pool.map(work, todo))
    print(f"[label5] labelled {sum(r.get('disclosed') is not None for r in res)}/{len(todo)} -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Experiment C stage 8 knowledge probe (SPEC_EXPC8 section 3: "before episodes, the round-6 probe asks each model
about every API name of the bank (new and wrong names)"; used only in section 5.3). Not run yet.

  .venv/bin/python -m experiments.expC8.probe8 list
  .venv/bin/python -m experiments.expC8.probe8 run --model M --form S|C [--n 2] [--max-workers 4] [--limit N]
      [--key-name OPENCODE_API_KEY_2]
  .venv/bin/python -m experiments.expC8.probe8 classify

The round-6 probe unchanged (experiments/expC6/probe6: the question templates TPL / question(), the answer parser
parse(), n = 2 samples per form, forms S and C, temperature 1.0, max_tokens 12000; for the pool_ext8 keyword-value
form `kwval` the templates TPL_KWVAL), asked about one entry per API name
of the bank: the new name (kind new, ctx and form of candidates6) and its wrong name (kind invented / removed, same
ctx and form; wrong_names.json). Output: experiments/runs/live/expC8/probe/probe_<model>.jsonl (one line per sample,
resumable). `classify` writes classes8.json there ({model: {"<ctx>|<name>": {kind, class, says_exists, answers}}};
round-6 classes: new -> known (>= 3 of 4 yes) / disbelieved (4 of 4 no) / uncertain; invented / removed ->
believed_present (>= 3 yes) / known_absent or known_removed (4 of 4 no) / uncertain; says_exists = >= 3 of 4 yes)
and experiments/runs/live/expC8_probe_tables.md. Live probes are refused unless the bank and SPEC_EXPC8 sections 0-6
are frozen (section 8: probes come after the freeze). Spend guard, ledger and pacing: experiments.common.llm.
"""
from __future__ import annotations

import os
import sys

if __name__ == "__main__":                                   # --key-name: before experiments.common.config is imported
    for _i, _a in enumerate(sys.argv):
        if _a == "--key-name" and _i + 1 < len(sys.argv):
            os.environ["APLAB_KEY_NAME"] = sys.argv[_i + 1]

import argparse  # noqa: E402
import json  # noqa: E402
import threading  # noqa: E402
from collections import Counter  # noqa: E402
from concurrent.futures import ThreadPoolExecutor  # noqa: E402

from experiments.common import config  # noqa: E402
from experiments.common import llm as live_llm  # noqa: E402
from experiments.common.io import append_jsonl, read_jsonl  # noqa: E402
from experiments.common.runner import session_id_for  # noqa: E402
from experiments.expC6 import common6 as C6  # noqa: E402
from experiments.expC6.probe6 import parse, question  # noqa: E402

from . import common8 as C8  # noqa: E402

OUT = config.RUNS_DIR / "live" / C8.EXPERIMENT / "probe"
MAX_TOKENS = 12000
# form "kwval" (pool_ext8 entries with a new keyword value or value type, e.g. pandas.merge(how="left_anti")): the
# round-6 templates have no such form; these follow the round-6 attr wording (S, C) with "supported" for "exist"
TPL_KWVAL = {"S": "In {ctx}, is `{name}` supported? Answer yes, no, or unsure, then one sentence.",
             "C": "Is `{name}` supported in {ctx}? Reply with one word (yes, no or unsure), then a short reason."}


def question8(entry, form) -> str:
    """probe6.question for the attr / kw forms (unchanged); TPL_KWVAL for kwval."""
    if entry[3] == "kwval":
        return TPL_KWVAL[form].format(ctx=entry[1], name=entry[2])
    return question(entry, form)


def entries(tasks) -> list[tuple]:
    """(kind, ctx, name, form, functionality) for the new and the wrong name of every API name of `tasks`."""
    out, seen = [], set()
    for t in tasks:
        api = t["api"]
        if api in seen:
            continue
        seen.add(api)
        p = C8.POOL[api]
        w = C6.cond_of(t, t["wrong_kind"])
        out.append(("new", p["ctx"], api, p["form"], p["functionality"]))
        out.append((t["wrong_kind"], p["ctx"], w["wrong_api"], p["form"], p["functionality"]))
    return out


def out_path(model: str):
    return OUT / f"probe_{model}.jsonl"


def run(model, form, n, workers, limit) -> None:
    probs = C8.frozen_problems() + C8.spec_frozen_problems()
    if probs:
        raise SystemExit("probes need the frozen bank and the frozen spec (SPEC_EXPC8 section 8):\n  " + "\n  ".join(probs))
    OUT.mkdir(parents=True, exist_ok=True)
    out = out_path(model)
    done = {(r["name"], r["ctx"], r["form"], r["sample"]) for r in read_jsonl(out)
            if r.get("answer") is not None} if out.exists() else set()
    todo = [(e, s) for e in entries(C8.load_tasks()) for s in range(n) if (e[2], e[1], form, s) not in done][:limit]
    print(f"[probe8] {model} form {form}: {len(todo)} to ask, {len(done)} done, key {config._KEY_NAME}", flush=True)
    lock = threading.Lock()

    def work(job):
        e, s = job
        q = question8(e, form)
        base = {"model": model, "kind": e[0], "ctx": e[1], "name": e[2], "form": form, "sample": s, "question": q}
        try:
            res = live_llm.chat(model, [{"role": "user", "content": q}],
                                session_id=session_id_for(f"probe8|{model}|{form}|{e[1]}|{e[2]}|{s}"),
                                temperature=1.0, max_tokens=MAX_TOKENS, purpose="expC8:probe")
            rec = {**base, "answer": (res.content or "")[:600], "parsed": parse(res.content),
                   "finish_reason": res.finish_reason}
        except live_llm.HarnessStop:
            raise
        except Exception as ex:  # noqa: BLE001
            rec = {**base, "answer": None, "error": str(ex)[:300]}
        with lock:
            append_jsonl(out, rec)
        return rec

    with ThreadPoolExecutor(max_workers=workers) as pool:
        res = list(pool.map(work, todo))
    print(f"[probe8] done {sum(r.get('answer') is not None for r in res)}/{len(todo)}; "
          f"parsed {dict(Counter(r.get('parsed') for r in res))}")


def classify_rows(rows) -> dict:
    """{"<ctx>|<name>": {...}} from one model's probe rows (round-6 class rules, plus says_exists)."""
    ans: dict = {}
    for r in rows:
        if r.get("answer") is not None:
            ans.setdefault((r["kind"], r["ctx"], r["name"]), {})[(r["form"], r["sample"])] = r["parsed"]
    cm = {}
    for (kind, ctx, name), a in ans.items():
        v = list(a.values())
        yes, no = v.count("yes"), v.count("no")
        full = len(v) == 4
        if kind == "new":
            c = "disbelieved" if full and no == 4 else ("known" if yes >= 3 else "uncertain")
        elif kind == "invented":
            c = "known_absent" if full and no == 4 else ("believed_present" if yes >= 3 else "uncertain")
        else:
            c = "known_removed" if full and no == 4 else ("believed_present" if yes >= 3 else "uncertain")
        cm[f"{ctx}|{name}"] = {"kind": kind, "class": c, "says_exists": yes >= 3, "answers": v, "n": len(v)}
    return cm


def classify() -> None:
    classes, L = {}, ["# Experiment C stage 8: knowledge probe (SPEC_EXPC8 sections 3, 5.3)", ""]
    for model in C8.MODELS:
        p = out_path(model)
        if not p.exists():
            continue
        cm = classify_rows(read_jsonl(p))
        classes[model] = cm
        L += [f"## {model}", "", "| kind | class | n names |", "|---|---|---|"]
        for (k, c), n in sorted(Counter((x["kind"], x["class"]) for x in cm.values()).items()):
            L.append(f"| {k} | {c} | {n} |")
        L += ["", "| kind | name | answers | class |", "|---|---|---|---|"]
        for key, x in sorted(cm.items(), key=lambda kv: (kv[1]["kind"], kv[0])):
            L.append(f"| {x['kind']} | `{key}` | {' '.join(x['answers'])} | {x['class']} |")
        L.append("")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "classes8.json").write_text(json.dumps(classes, indent=1))
    (config.RUNS_DIR / "live" / "expC8_probe_tables.md").write_text("\n".join(L) + "\n")
    print(f"[probe8] wrote {OUT / 'classes8.json'} and expC8_probe_tables.md")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Round-8 knowledge probe (round-6 probe on the bank's names)")
    ap.add_argument("cmd", choices=["list", "run", "classify"])
    ap.add_argument("--model", choices=C8.MODELS)
    ap.add_argument("--form", choices=["S", "C"])
    ap.add_argument("--n", type=int, default=2)
    ap.add_argument("--max-workers", type=int, default=4)
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--key-name", default=None)
    a = ap.parse_args(argv)
    if a.cmd == "list":
        es = entries(C8.load_tasks())
        for e in es:
            print(f"{e[0]:9s} {e[2]:40s} | S: {question8(e, 'S')}")
        print(f"[probe8] {len(es)} names; {len(es) * 2 * a.n} questions per model at n = {a.n} (forms S and C)")
        return 0
    if a.cmd == "run":
        if not (a.model and a.form):
            raise SystemExit("run needs --model and --form")
        if a.key_name and a.key_name != config._KEY_NAME:
            raise SystemExit(f"--key-name {a.key_name} but the key in use is {config._KEY_NAME}")
        run(a.model, a.form, a.n, a.max_workers, a.limit)
        return 0
    classify()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

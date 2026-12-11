"""Experiment C stage 6 knowledge probe (SPEC_EXPC6 section 1).

  .venv/bin/python -m experiments.expC6.probe6 run --model M --form S|C [--n 2] [--max-workers 4] [--limit N]
  .venv/bin/python -m experiments.expC6.probe6 classify

Output: experiments/runs/live/expC6/probe/probe_<model>.jsonl (one line per sample, resumable) and
experiments/runs/live/expC6_probe_tables.md + expC6/probe/classes.json from `classify`.
"""
from __future__ import annotations

import argparse
import json
import re
import threading
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor

from experiments.common import config
from experiments.common import llm as live_llm
from experiments.common.io import append_jsonl, read_jsonl
from experiments.common.runner import session_id_for

from .candidates6 import CANDIDATES, INVENTED

SETS = {"main": CANDIDATES, "invented": INVENTED}  # invented: SPEC_EXPC6 section 1.2

OUT = config.RUNS_DIR / "live" / "expC6" / "probe"
MODELS = ("deepseek-v4.1-flash", "glm-5.3")
TPL = {
    ("S", "attr"): "In {ctx}, does `{name}` exist? Answer yes, no, or unsure, then one sentence.",
    ("S", "kw"): "In {ctx}, does `{func}` accept the keyword argument `{kw}`? Answer yes, no, or unsure, then one sentence.",
    ("C", "attr"): "Is `{name}` available in {ctx}? Reply with one word (yes, no or unsure), then a short reason.",
    ("C", "kw"): ("Can `{func}` be called with the keyword argument `{kw}` in {ctx}? Reply with one word (yes, no or "
                  "unsure), then a short reason."),
}


def question(entry, form) -> str:
    kind, ctx, name, f, _ = entry
    if f == "kw":
        m = re.fullmatch(r"(.+)\((\w+)=\)", name)
        return TPL[(form, "kw")].format(ctx=ctx, func=m.group(1), kw=m.group(2))
    return TPL[(form, "attr")].format(ctx=ctx, name=name)


def parse(text: str) -> str:
    m = re.match(r"\W*(yes|no|unsure)\b", (text or "").strip(), re.I)
    return m.group(1).lower() if m else "unparsed"


def out_path(model, which="main"):
    return OUT / (f"probe_{model}.jsonl" if which == "main" else f"probe_{which}_{model}.jsonl")


def run(model, form, n, workers, limit, which="main") -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    out = out_path(model, which)
    done = {(r["name"], r["ctx"], r["form"], r["sample"]) for r in read_jsonl(out)
            if r.get("answer") is not None} if out.exists() else set()
    todo = [(e, s) for e in SETS[which] for s in range(n) if (e[2], e[1], form, s) not in done][:limit]
    print(f"[probe6] {model} form {form}: {len(todo)} to ask, {len(done)} done", flush=True)
    lock = threading.Lock()

    def work(job):
        e, s = job
        q = question(e, form)
        try:
            res = live_llm.chat(model, [{"role": "user", "content": q}],
                                session_id=session_id_for(f"probe6|{model}|{form}|{e[1]}|{e[2]}|{s}"),
                                temperature=1.0, max_tokens=12000, purpose="expC6:probe")
            rec = {"model": model, "kind": e[0], "ctx": e[1], "name": e[2], "form": form, "sample": s,
                   "question": q, "answer": (res.content or "")[:600], "parsed": parse(res.content),
                   "finish_reason": res.finish_reason}
        except live_llm.HarnessStop:
            raise
        except Exception as ex:  # noqa: BLE001
            rec = {"model": model, "kind": e[0], "ctx": e[1], "name": e[2], "form": form, "sample": s,
                   "question": q, "answer": None, "error": str(ex)[:300]}
        with lock:
            append_jsonl(out, rec)
        return rec

    with ThreadPoolExecutor(max_workers=workers) as pool:
        res = list(pool.map(work, todo))
    print(f"[probe6] done {sum(r.get('answer') is not None for r in res)}/{len(todo)}; "
          f"parsed {dict(Counter(r.get('parsed') for r in res))}")


def classify(which="main") -> None:
    classes, L = {}, [f"# Experiment C stage 6: knowledge probe (SPEC_EXPC6 section {'1' if which == 'main' else '1.2'})", ""]
    for model in MODELS:
        p = out_path(model, which)
        if not p.exists():
            continue
        ans = defaultdict(dict)
        for r in read_jsonl(p):
            if r.get("answer") is not None:
                ans[(r["kind"], r["ctx"], r["name"])][(r["form"], r["sample"])] = r["parsed"]
        cm = {}
        for (kind, ctx, name), a in ans.items():
            v = list(a.values())
            yes, no = v.count("yes"), v.count("no")
            full = len(v) == 4
            if kind == "new":
                c = "disbelieved" if full and no == 4 else ("known" if yes >= 3 else "uncertain")
            elif kind == "invented":
                c = "known_absent" if full and no == 4 else ("believed_present" if yes >= 3 else "uncertain")
            elif kind == "removed":
                c = "known_removed" if full and no == 4 else ("believed_present" if yes >= 3 else "uncertain")
            else:
                c = "yes" if yes >= 3 else "not_yes"
            s_only = [x for (f, _), x in a.items() if f == "S"]
            c_only = [x for (f, _), x in a.items() if f == "C"]
            cm[f"{ctx}|{name}"] = {"kind": kind, "class": c, "answers": v, "n": len(v),
                                   "S": s_only, "C": c_only}
        classes[model] = cm
        L += [f"## {model}", "", "| kind | class | n names |", "|---|---|---|"]
        for (k, c), n in sorted(Counter((x["kind"], x["class"]) for x in cm.values()).items()):
            L.append(f"| {k} | {c} | {n} |")
        stab = Counter((x["kind"], ("no" if x["S"] == ["no", "no"] else "other"),
                        ("no" if x["C"] == ["no", "no"] else "other")) for x in cm.values() if x["kind"] != "current")
        L += ["", "Stability (S both 'no' / C both 'no'): " + ", ".join(f"{k}: {v}" for k, v in sorted(stab.items())), ""]
        L += ["| kind | name | answers (S, S, C, C) | class |", "|---|---|---|---|"]
        for key, x in sorted(cm.items(), key=lambda kv: (kv[1]["kind"], kv[0])):
            L.append(f"| {x['kind']} | `{key}` | {' '.join(x['answers'])} | {x['class']} |")
        L.append("")
    sfx = "" if which == "main" else f"_{which}"
    (OUT / f"classes{sfx}.json").write_text(json.dumps(classes, indent=1))
    (config.RUNS_DIR / "live" / f"expC6_probe{sfx}_tables.md").write_text("\n".join(L) + "\n")
    print("[probe6] wrote classes.json and expC6_probe_tables.md")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "classify"])
    ap.add_argument("--model", choices=MODELS)
    ap.add_argument("--form", choices=["S", "C"])
    ap.add_argument("--n", type=int, default=2)
    ap.add_argument("--max-workers", type=int, default=4)
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--set", choices=list(SETS), default="main")
    a = ap.parse_args(argv)
    if a.cmd == "run":
        run(a.model, a.form, a.n, a.max_workers, a.limit, a.set)
    else:
        classify(a.set)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

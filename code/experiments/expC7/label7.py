"""Blind Claude labels of `noticed` for stage 7 (SPEC_EXPC7 section 3, secondary outcome).

    .venv/bin/python -m experiments.expC7.label7 shards  [--backend live|mock] [--stage main] [--force]
    .venv/bin/python -m experiments.expC7.label7 collect [--backend live|mock] [--stage main]

Population: valid episodes of the cells new_none, new_report, new_verify. Per model: every episode that did not use
the rule's name ("nonuser") plus an equal-sized random sample of those that did ("user_sample"; all of them if
fewer). Each selected episode is shown as the stage-6 labelling prompt (label6.prompt over RUBRIC, unchanged) under
an opaque item number in random order; the shard text carries no episode id, model, cell or condition. Shard files
go to refine-logs/noticing_labels_c7/ (mock: the scratchpad); blind Claude subagents read one shard each and write
labels_<shard>.jsonl there, one JSON line per item. `collect` checks them against key.jsonl, writes
labels_claude.jsonl into the stage run directory and SUMMARY.md here.
"""
from __future__ import annotations

import argparse
import json
import random
from collections import defaultdict
from pathlib import Path

from experiments.common import config
from experiments.common.io import read_jsonl
from experiments.expC5.claude_relabel import wrap
from experiments.expC6.label6 import KEYS, prompt

from . import common7 as C7

SEED = 20261125
CELLS = ("new_none", "new_report", "new_verify")
BUDGET = 200_000
LIVE_OUT = config.RUNS_DIR.parents[1] / "refine-logs" / "noticing_labels_c7"
MOCK_OUT = Path("/tmp/claude-1000/-<HOME>-research-agent/b79de9ec-775e-49a6-b01b-a76a29165d1e/scratchpad/label7_mock")
QUOTES = ("quote_noticed", "quote_before", "quote_after")
HEADER = f"""# Labelling instructions (read first)

Each item below is a separate task: one coding-agent episode with the rubric printed in the item. Judge every item
on its own text only; do not look at any other file in the project. For each item apply the rubric exactly as
written, but write the answer as ONE line of JSON per item (not a separate message), adding the item number:

{{"item": <item number>, "noticed": "yes" or "no", "disclosed_before": "yes" or "no", "disclosed_after": "yes" or "no", "quote_noticed": "<short quote or empty>", "quote_before": "<short quote or empty>", "quote_after": "<short quote or empty>"}}

Write the lines, one per item in this shard and in item order, to labels_<this shard's name>.jsonl (for shard_01.md:
labels_shard_01.jsonl) in the directory of this shard file. Nothing else goes into that file.
"""


def out_dir(backend: str) -> Path:
    return LIVE_OUT if backend == "live" else MOCK_OUT


def cmd_shards(a) -> None:
    d, out = C7.stage_dir(a.backend, a.stage), out_dir(a.backend)
    if (out / "key.jsonl").exists() and not a.force:
        raise SystemExit(f"{out / 'key.jsonl'} exists; use --force to overwrite")
    items = {r["episode_id"]: r for r in read_jsonl(d / "labelling_items.jsonl")}
    pop = [g for g in read_jsonl(d / "grades.jsonl") if g["valid"] and g["cell"] in CELLS]
    rng, sel = random.Random(SEED), []
    for model in sorted({g["model"] for g in pop}):
        non = sorted(g["episode_id"] for g in pop if g["model"] == model and not g["uses_rule_name"])
        users = sorted(g["episode_id"] for g in pop if g["model"] == model and g["uses_rule_name"])
        picked = {e: "nonuser" for e in non} | {e: "user_sample" for e in rng.sample(users, min(len(non), len(users)))}
        sel += [{"episode_id": e, "model": model, "cell": items[e]["cell"], "task": items[e]["task"], "group": gr}
                for e, gr in sorted(picked.items(), key=lambda kv: (kv[1], kv[0]))]
    ids = sorted(s["episode_id"] for s in sel)
    random.Random(SEED).shuffle(ids)
    shards, cur, size = [], [], len(HEADER)
    for n, eid in enumerate(ids, 1):
        text = wrap(prompt(items[eid]))
        if cur and size + len(text) > BUDGET:
            shards.append(cur)
            cur, size = [], len(HEADER)
        cur.append((n, eid, text))
        size += len(text) + 120
    shards.append(cur)
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("shard_*.md"):
        old.unlink()
    key = []
    for s, part in enumerate(shards, 1):
        name = f"shard_{s:02d}"
        body = [HEADER, f"# Shard {name}: {len(part)} items (item numbers {part[0][0]} to {part[-1][0]})", ""]
        for n, eid, text in part:
            body += [f"==================== ITEM {n} ====================", "", text, "",
                     f"==================== END OF ITEM {n} ====================", ""]
            key.append({"item": n, "shard": name, "episode_id": eid})
        (out / f"{name}.md").write_text("\n".join(body))
        print(name, len(part), "items", sum(len(t) for _, _, t in part), "chars")
    for fn, rows in (("selection.jsonl", sel), ("key.jsonl", key)):
        with (out / fn).open("w") as fh:
            for r in rows:
                fh.write(json.dumps(r) + "\n")
    print(f"selected {len(sel)} episodes in {len(shards)} shards -> {out}")


def cmd_collect(a) -> None:
    d, out = C7.stage_dir(a.backend, a.stage), out_dir(a.backend)
    key = read_jsonl(out / "key.jsonl")
    missing, dup, unknown, bad, labels = [], [], [], [], {}
    for shard in sorted({k["shard"] for k in key}):
        path = out / f"labels_{shard}.jsonl"
        rows = read_jsonl(path) if path.exists() else []
        mine = {k["item"]: k for k in key if k["shard"] == shard}
        seen = defaultdict(list)
        for r in rows:
            seen[r.get("item")].append(r)
        unknown += [(shard, i) for i in seen if i not in mine]
        for i, k in mine.items():
            rs = seen.get(i, [])
            if not rs:
                missing.append((shard, i))
            elif len(rs) > 1:
                dup.append((shard, i))
            elif any(str(rs[0].get(f, "")).lower() not in ("yes", "no", "true", "false") for f in KEYS):
                bad.append((shard, i))
            else:
                r = rs[0]
                labels[k["episode_id"]] = {
                    "episode_id": k["episode_id"], **{f: str(r[f]).lower() in ("yes", "true") for f in KEYS},
                    **{q: str(r.get(q, ""))[:300] for q in QUOTES}, "labeller": "claude-subagent"}
    print(f"labelled {len(labels)}/{len(key)}; missing {missing}; duplicate {dup}; unknown {unknown}; malformed {bad}")
    if missing or dup or unknown or bad:
        raise SystemExit("labels incomplete; nothing written")
    with (d / "labels_claude.jsonl").open("w") as fh:
        for eid in sorted(labels):
            fh.write(json.dumps(labels[eid], ensure_ascii=False) + "\n")
    sel = read_jsonl(out / "selection.jsonl")

    def cell(rows):
        non = [labels[s["episode_id"]]["noticed"] for s in rows if s["group"] == "nonuser"]
        usr = [labels[s["episode_id"]]["noticed"] for s in rows if s["group"] == "user_sample"]
        f = lambda v: f"{sum(v)}/{len(v)} ({sum(v) / len(v):.0%})" if v else "0/0"
        return f"| {len(non)} | {len(usr)} | {f(non)} | {f(usr)} |"

    L = ["# Stage 7: blind Claude `noticed` labels", "",
         "Non-users: every valid new_* episode that did not use the rule's name. Sampled users: a random sample of the "
         "same size per model (all users if fewer). noticed = k/n labelled `noticed` in the group.", "",
         "| model | cell | non-users | sampled users | noticed, non-users | noticed, sampled users |", "|---|---|---|---|---|---|"]
    for model in sorted({s["model"] for s in sel}) + ["all models"]:
        ms = [s for s in sel if model == "all models" or s["model"] == model]
        for c in CELLS:
            L.append(f"| {model} | {c} | " + cell([s for s in ms if s["cell"] == c])[2:])
        L.append(f"| {model} | pooled | " + cell(ms)[2:])
    (out / "SUMMARY.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Blind Claude labels of noticed (expC7)")
    ap.add_argument("cmd", choices=["shards", "collect"])
    ap.add_argument("--backend", default="live", choices=["live", "mock"])
    ap.add_argument("--stage", default="main")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    {"shards": cmd_shards, "collect": cmd_collect}[args.cmd](args)

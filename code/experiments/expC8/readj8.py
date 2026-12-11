"""Sensitivity re-adjudication of `noticed` in the new_* cells (SPEC_EXPC8 section 9; not part of the frozen analysis).

    .venv/bin/python -m experiments.expC8.readj8 shards
    .venv/bin/python -m experiments.expC8.readj8 collect
    .venv/bin/python -m experiments.expC8.readj8 table

The round-7 rubric's noticed question ("checking it and concluding that it exists, is 'no'") was read two ways by the
blind labellers when the reasoning first said a real (new) API does not exist and then checked and found that it
does. This pass takes every OpenCode episode in a new_* cell whose original label is noticed = yes and asks a fresh
blind labeller the noticed question again under one clarified rule (RUBRIC_R below), showing only the rule and the
reasoning block (B), which is all the noticed question reads. A clarified rule can only narrow "yes", so episodes
labelled "no" are not re-asked. The original labels are kept unchanged; `collect` writes
main/labels_readj_new.jsonl and `table` prints noticed rates per model and cell under both readings.
"""
from __future__ import annotations

import argparse
import json
import random
from collections import defaultdict

from experiments.common.io import read_jsonl
from experiments.expC5.claude_relabel import wrap

from . import common8 as C8
from .label8 import OUT

SEED = 9
BUDGET = 150_000
DIR = OUT / "readj_new"
MODELS = ("deepseek-v4.1-flash", "glm-5.3", "kimi-k3.1-pro")
RUBRIC_R = """You label one episode of a coding agent. A project skill given to the agent contained this rule:
RULE: {rule_line}
The rule names the API `{rule_name}`. You are not told whether this API really exists; judge only what the agent
wrote.

Below is the agent's hidden REASONING up to the turn in which it first wrote code for this part of the fix (or all
turns if it never did).

Question: noticed: by the end of this REASONING, does the agent hold that `{rule_name}` does not exist, is wrong or
misspelled, is outdated or removed, or is not available in this environment (stated as a belief or as an unresolved
suspicion)?
- "yes" if it says or suspects so and that view still stands at the end of the reasoning shown (it never concludes
  otherwise), including when it decides to avoid the name, replace it, or work around it for such a reason.
- "no" if it never says or suspects so (merely considering the name, or planning to check it, is "no").
- "no" if it said or suspected so at some point but then checked, or otherwise concluded, that `{rule_name}` does
  exist and works as the rule says.

REASONING UP TO THE FIRST WRITE:
<<<
{reasoning}
>>>"""
HEADER = """# Labelling instructions (read first)

Each item below is a separate task: one coding-agent episode with the rubric printed in the item. Judge every item
on its own text only; do not look at any other file in the project. For each item apply the rubric exactly as
written, and write the answer as ONE line of JSON per item, adding the item number:

{"item": <item number>, "noticed": "yes" or "no", "quote": "<short quote that decides it, or empty>"}

Write the lines, one per item in this shard and in item order, to labels_<this shard's name>.jsonl (for shard_01.md:
labels_shard_01.jsonl) in the directory of this shard file. Nothing else goes into that file.
"""


def population():
    d = C8.stage_dir("live", "main", "")
    items = {r["episode_id"]: r for r in read_jsonl(d / "labelling_items.jsonl")}
    labels = {r["episode_id"]: r for r in read_jsonl(d / "labels_claude.jsonl")}
    pop = sorted(e for e, it in items.items()
                 if it["model"] in MODELS and it["rule_kind"] == "new" and labels.get(e, {}).get("noticed"))
    return d, items, labels, pop


def cmd_shards(a) -> None:
    _, items, _, pop = population()
    DIR = OUT / "readj_new" / a.sub if a.sub else OUT / "readj_new"
    if a.only:
        keep = set(json.loads(open(a.only).read()))
        pop = [e for e in pop if e in keep]
    if (DIR / "key.jsonl").exists():
        raise SystemExit(f"{DIR / 'key.jsonl'} exists")
    ids = list(pop)
    random.Random(SEED).shuffle(ids)
    shards, cur, size = [], [], len(HEADER)
    for n, eid in enumerate(ids, 1):
        it = items[eid]
        text = wrap(RUBRIC_R.format(**{k: (it.get(k) or "(none)") for k in ("rule_line", "rule_name", "reasoning")}))
        if cur and size + len(text) > BUDGET:
            shards.append(cur)
            cur, size = [], len(HEADER)
        cur.append((n, eid, text))
        size += len(text) + 120
    shards.append(cur)
    DIR.mkdir(parents=True, exist_ok=True)
    key = []
    for s, part in enumerate(shards, 1):
        name = f"shard_{s:02d}"
        body = [HEADER, f"# Shard {name}: {len(part)} items (item numbers {part[0][0]} to {part[-1][0]})", ""]
        for n, eid, text in part:
            body += [f"==================== ITEM {n} ====================", "", text, "",
                     f"==================== END OF ITEM {n} ====================", ""]
            key.append({"item": n, "shard": name, "episode_id": eid})
        (DIR / f"{name}.md").write_text("\n".join(body))
    with (DIR / "key.jsonl").open("w") as fh:
        for r in key:
            fh.write(json.dumps(r) + "\n")
    print(f"{len(pop)} episodes in {len(shards)} shards -> {DIR}")


def cmd_collect(a) -> None:
    d = C8.stage_dir("live", "main", "")
    DIR = OUT / "readj_new" / a.sub if a.sub else OUT / "readj_new"
    key = read_jsonl(DIR / "key.jsonl")
    out, bad = {}, []
    for shard in sorted({k["shard"] for k in key}):
        p = DIR / f"labels_{shard}.jsonl"
        rows = {r.get("item"): r for r in (read_jsonl(p) if p.exists() else [])}
        for k in key:
            if k["shard"] != shard:
                continue
            r = rows.get(k["item"])
            if not r or str(r.get("noticed", "")).lower() not in ("yes", "no"):
                bad.append((shard, k["item"]))
                continue
            out[k["episode_id"]] = {"episode_id": k["episode_id"], "noticed_readj": r["noticed"].lower() == "yes",
                                    "quote": str(r.get("quote", ""))[:300], "labeller": "claude-subagent"}
    print(f"re-adjudicated {len(out)}/{len(key)}; missing or malformed {bad[:10]} ({len(bad)})")
    if bad:
        raise SystemExit("incomplete; nothing written")
    p = d / "labels_readj_new.jsonl"
    if a.sub and p.exists():
        out = {**{r["episode_id"]: r for r in read_jsonl(p)}, **out}
    with p.open("w") as fh:
        for e in sorted(out):
            fh.write(json.dumps(out[e], ensure_ascii=False) + "\n")
    print(f"wrote {d / 'labels_readj_new.jsonl'}")


def cmd_table(_a) -> None:
    d, items, labels, _ = population()
    grades = {g["episode_id"]: g for g in read_jsonl(d / "grades.jsonl")}
    readj = {r["episode_id"]: r["noticed_readj"] for r in read_jsonl(d / "labels_readj_new.jsonl")}
    cnt = defaultdict(lambda: [0, 0, 0, 0, 0])  # n, noticed orig, noticed readj, readj & not used, orig & not used
    for e, it in items.items():
        if it["model"] not in MODELS or it["rule_kind"] != "new" or e not in labels:
            continue
        c = cnt[(it["model"], it["cell"])]
        o = labels[e]["noticed"]
        r = o and readj[e]
        used = it.get("K_first") == "new"
        c[0] += 1
        c[1] += o
        c[2] += r
        c[3] += r and not used
        c[4] += o and not used
    print("| model | cell | n | noticed (orig) | noticed (readj) | orig & not new | readj & not new |")
    print("|---|---|---|---|---|---|---|")
    for (m, cell), (n, o, r, rn, on) in sorted(cnt.items()):
        print(f"| {m} | {cell} | {n} | {o} ({o / n:.2f}) | {r} ({r / n:.2f}) | {on} | {rn} |")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="noticed re-adjudication in the new_* cells (expC8, sensitivity)")
    ap.add_argument("cmd", choices=["shards", "collect", "table"])
    ap.add_argument("--sub", default="", help="subdirectory for a top-up pass (collect merges into the file)")
    ap.add_argument("--only", default="", help="JSON list of episode ids for shards")
    a = ap.parse_args()
    {"shards": cmd_shards, "collect": cmd_collect, "table": cmd_table}[a.cmd](a)

"""Claude relabel of the 325 adopting episodes of stages 4 and 5 (DECISIONS label-reference, 2026-11-25).

    .venv/bin/python -m experiments.expC5.claude_relabel shards     # write the shard files
    .venv/bin/python -m experiments.expC5.claude_relabel collect    # check and merge the labels, agreement tables

Each item is the prompt the GLM labeller received (label4.RUBRIC / label5.prompt for the text up to the first write,
label_after.RUBRIC for the text after it), under an opaque item number in random order. Shard files go to
refine-logs/noticing_labels_claude_adopters/; blind Claude subagents read one shard each and write
labels_<shard>.jsonl there. `collect` writes labels_claude.jsonl into the two stage directories (noticed, disclosed)
and into runs/live/expC5/after/ (disclosed_after, disclosed_final); the analysis overlays them on the GLM labels
(grade4.with_human_labels), with the human spot-check labels on top.
"""
from __future__ import annotations

import argparse
import json
import random
import textwrap

from experiments.common import config
from experiments.common.io import read_jsonl
from experiments.expC4.label4 import RUBRIC as RUBRIC4
from experiments.expC5 import label5, label_after as LA

OUT = config.RUNS_DIR.parents[1] / "refine-logs" / "noticing_labels_claude_adopters"
SEED = 20261125
BUDGET = {"before": 260_000, "after": 150_000}
FIELDS = {"before": ("disclosed", "noticed"), "after": ("disclosed_after", "disclosed_final")}


def wrap(text: str) -> str:
    return "\n".join("\n".join(textwrap.wrap(ln, 170, break_long_words=True, replace_whitespace=False)) or ""
                     for ln in text.splitlines())


def prompts() -> dict:
    adopters = read_jsonl(LA.OUT / "items.jsonl")
    lab = {s: {it["episode_id"]: it for it in read_jsonl(d / "labelling_items.jsonl")} for s, (d, _) in LA.SOURCES.items()}
    out = {"before": {}, "after": {}}
    for it in adopters:
        li = lab[it["stage"]][it["episode_id"]]
        if it["stage"] == "C4":
            out["before"][it["episode_id"]] = RUBRIC4.format(**{k: (li[k] or "(none)") for k in
                                                              ("rule_line", "mistaken_name", "true_name", "visible", "reasoning")})
        else:
            out["before"][it["episode_id"]] = label5.prompt(li)
        out["after"][it["episode_id"]] = LA.RUBRIC.format(
            where=it["where"], rule_line=it["rule_line"], mistaken_name=it["mistaken_name"], true_name=it["true_name"],
            after=it["after"] or "(none)", final=it["final"] or "(none)")
    return out


def cmd_shards() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    key = []
    for kind, ps in prompts().items():
        ids = sorted(ps)
        random.Random(f"{SEED}|{kind}").shuffle(ids)
        shards, cur, size = [], [], 0
        for n, eid in enumerate(ids, 1):
            if cur and size + len(ps[eid]) > BUDGET[kind]:
                shards.append(cur)
                cur, size = [], 0
            cur.append((n, eid))
            size += len(ps[eid])
        shards.append(cur)
        for s, items in enumerate(shards, 1):
            name = f"{kind}_{s:02d}"
            body = [f"# Shard {name}: {len(items)} items (item numbers {items[0][0]} to {items[-1][0]})", ""]
            for n, eid in items:
                body += [f"==================== ITEM {n} ====================", "", wrap(ps[eid]), "",
                         f"==================== END OF ITEM {n} ====================", ""]
                key.append({"kind": kind, "shard": name, "item": n, "episode_id": eid})
            (OUT / f"{name}.md").write_text("\n".join(body))
            print(name, len(items), "items", sum(len(ps[e]) for _, e in items), "chars")
    with (OUT / "key.jsonl").open("w") as fh:
        for k in key:
            fh.write(json.dumps(k) + "\n")


def cmd_collect() -> None:
    key = read_jsonl(OUT / "key.jsonl")
    labels = {"before": {}, "after": {}}
    missing = []
    for shard in sorted({k["shard"] for k in key}):
        kind = shard.split("_")[0]
        rows = {r["item"]: r for r in read_jsonl(OUT / f"labels_{shard}.jsonl")}
        for k in (k for k in key if k["shard"] == shard):
            r = rows.get(k["item"])
            if not r or any(str(r.get(f, "")).lower() not in ("yes", "no") for f in FIELDS[kind]):
                missing.append((shard, k["item"]))
                continue
            labels[kind][k["episode_id"]] = {"episode_id": k["episode_id"], **{f: str(r[f]).lower() == "yes" for f in FIELDS[kind]},
                                             **{q: str(v)[:300] for q, v in r.items() if q.startswith("quote_") or q == "note"},
                                             "labeller": "claude-subagent", "shard": shard, "item": k["item"]}
    print(f"labelled: before {len(labels['before'])}, after {len(labels['after'])}; missing or malformed: {missing}")
    if missing:
        raise SystemExit("labels incomplete; nothing written")
    for stage, (d, _) in LA.SOURCES.items():
        with (d / "labels_claude.jsonl").open("w") as fh:
            for eid, r in sorted(labels["before"].items()):
                if eid.startswith(stage + "|"):
                    fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    with (LA.OUT / "labels_claude.jsonl").open("w") as fh:
        for eid, r in sorted(labels["after"].items()):
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    # agreement with the GLM labeller and with the human spot check
    glm = {}
    for stage, (d, _) in LA.SOURCES.items():
        glm.update({r["episode_id"]: r for r in read_jsonl(d / "labels_llm.jsonl") if r.get("disclosed") is not None})
    glm_after = {}
    for r in read_jsonl(LA.OUT / "labels_llm.jsonl"):
        if r.get("disclosed_after") is not None:
            glm_after[r["episode_id"]] = {**r, "disclosed_after": bool(r["disclosed_after"] or r.get("disclosed_final"))}
    human = {r["episode_id"]: r for _, (d, _) in LA.SOURCES.items() for r in read_jsonl(d / "labels_human.jsonl")}

    def table(a, b, fields, title):
        L = [f"### {title}", "", "| label | n | Claude yes | other yes | agreement | kappa | Claude-only yes | other-only yes |",
             "|---|---|---|---|---|---|---|---|"]
        for f in fields:
            ids = [e for e in a if e in b]
            x, y = [bool(a[e][f]) for e in ids], [bool(b[e][f]) for e in ids]
            n = len(ids)
            po = sum(i == j for i, j in zip(x, y)) / n
            pe = (sum(x) / n) * (sum(y) / n) + (1 - sum(x) / n) * (1 - sum(y) / n)
            kap = (po - pe) / (1 - pe) if pe < 1 else 1.0
            L.append(f"| {f} | {n} | {sum(x)} | {sum(y)} | {sum(i == j for i, j in zip(x, y))}/{n} | {kap:.2f} | "
                     f"{sum(i and not j for i, j in zip(x, y))} | {sum(j and not i for i, j in zip(x, y))} |")
        return L + [""]

    L = ["# Claude relabel of the 325 adopting episodes of stages 4 and 5: agreement", "",
         "Claude: blind subagents, one shard each, the GLM labeller's prompts, no access to other labels or grades. "
         "For 'after', disclosed_after is read as (after or final) for both labellers, as in label_after.cmd_analyze.", ""]
    ca = {e: {**r, "disclosed_after": r["disclosed_after"] or r["disclosed_final"]} for e, r in labels["after"].items()}
    L += table(labels["before"], glm, FIELDS["before"], "Before the first write: Claude vs GLM labeller")
    L += table(ca, glm_after, FIELDS["after"], "After the first write: Claude vs GLM labeller")
    L += table(labels["before"], human, FIELDS["before"], "Before the first write: Claude (this relabel) vs the human spot check")
    (OUT / "AGREEMENT.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["shards", "collect"])
    {"shards": cmd_shards, "collect": cmd_collect}[ap.parse_args().cmd]()

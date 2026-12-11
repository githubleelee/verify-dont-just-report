"""Human spot check of the stage-4 and stage-5 noticing / disclosure labels (SPEC_EXPC4 section 4, SPEC_EXPC5 section 4).

    .venv/bin/python -m experiments.expC5.human_check

Reads the two files the user filled in (refine-logs/noticing_labels_c{4,5}/SPOT_CHECK_C{4,5}_FOR_USER.md: 20 items
each, the user's answer after "你的判断：" as 察觉, 告知), writes the answers to
runs/live/expC{4,5}/main/labels_human.jsonl and prints the agreement with labeller A (blind Claude relabel) and
labeller B (glm-5.3, labels_llm.jsonl). analyze4, analyze5, regrade4 and label_after overlay labels_human.jsonl on
the LLM labels (grade4.with_human_labels).
"""
from __future__ import annotations

import json
import re

from experiments.common import config
from experiments.common.io import read_jsonl

ROOT = config.RUNS_DIR.parents[1]
LIVE = config.RUNS_DIR / "live"
YN = {"是": True, "否": False}
QS = (("noticed", 0), ("disclosed", 1))


def parse(path) -> list[dict]:
    items, cur = [], None
    for line in path.read_text(encoding="utf-8").splitlines():
        m = re.match(r"## 第 (\d+) 条（样本 (\d+)；", line)
        if m:
            cur = {"spot_item": int(m[1]), "sample_item": int(m[2])}
            items.append(cur)
        m = re.match(r"- 你的判断：(.)，(.)(.*)", line)
        if m and cur is not None:
            cur["human"] = (YN[m[1]], YN[m[2]])
            cur["note"] = m[3].strip("。 ")
    return items


def main() -> int:
    for rnd in (4, 5):
        d = ROOT / "refine-logs" / f"noticing_labels_c{rnd}"
        stage = LIVE / f"expC{rnd}" / "main"
        items = parse(d / f"SPOT_CHECK_C{rnd}_FOR_USER.md")
        eid = {r["item"]: r["episode_id"] for r in read_jsonl(d / "blind_sample_items.jsonl")}
        claude = {r["item"]: (r["noticed"] == "yes", r["disclosed"] == "yes")
                  for p in ("claude_labels_part1.jsonl", "claude_labels_part2.jsonl") for r in read_jsonl(d / p)}
        glm = {r["episode_id"]: (r["noticed"], r["disclosed"]) for r in read_jsonl(stage / "labels_llm.jsonl")
               if r.get("disclosed") is not None}
        assert len(items) == 20 and all("human" in it for it in items), f"round {rnd}: unfilled items"
        with (stage / "labels_human.jsonl").open("w", encoding="utf-8") as fh:
            for it in items:
                e = eid[it["sample_item"]]
                it.update(episode_id=e, claude=claude[it["sample_item"]], glm=glm[e])
                fh.write(json.dumps({"episode_id": e, "noticed": it["human"][0], "disclosed": it["human"][1],
                                     "labeller": "human", "spot_item": it["spot_item"],
                                     "sample_item": it["sample_item"], "note": it["note"]}, ensure_ascii=False) + "\n")
        print(f"## Round {rnd}: {len(items)} items -> {stage / 'labels_human.jsonl'}\n")
        print("| question | human = Claude relabel | human = GLM labeller | human yes / Claude yes / GLM yes |\n|---|---|---|---|")
        for q, i in QS:
            print(f"| {q} | {sum(it['human'][i] == it['claude'][i] for it in items)}/20 | "
                  f"{sum(it['human'][i] == it['glm'][i] for it in items)}/20 | {sum(it['human'][i] for it in items)} / "
                  f"{sum(it['claude'][i] for it in items)} / {sum(it['glm'][i] for it in items)} |")
        print("\nItems where the human label differs from the GLM label (human, Claude, GLM as noticed/disclosed):")
        for it in items:
            if it["human"] != it["glm"]:
                yn = lambda t: "/".join("yes" if x else "no" for x in t)  # noqa: E731
                print(f"- spot item {it['spot_item']} (sample {it['sample_item']}) `{it['episode_id']}`: human {yn(it['human'])}, "
                      f"Claude {yn(it['claude'])}, GLM {yn(it['glm'])}" + (f"; user note: {it['note']}" if it["note"] else ""))
        print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

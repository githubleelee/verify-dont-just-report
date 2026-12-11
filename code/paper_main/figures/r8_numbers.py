"""Round-8 numbers for paper_main that are not printed in the analysis tables (run from the project root):

    .venv/bin/python paper_main/figures/r8_numbers.py

Inputs (read-only):
  experiments/runs/live/expC8/main/grades.jsonl          DeepSeek, GLM, Kimi (4,060 episodes)
  experiments/runs/live/expC8/main/labels_claude.jsonl   their noticed / disclosed labels (new and wrong cells)
  experiments/runs/live/expC8/claude/main/grades.jsonl   Claude Code arm (1,856 episodes)
  experiments/runs/live/expC8/claude/main/labels_claude.jsonl
Output: paper_main/figures/r8_numbers.json and a printout.

Computed here:
  * cell rates of uses_name as in analyze8 (valid, non-censored episodes; per-task mean over reps, then mean over
    tasks), with 95% percentile bootstrap intervals over tasks (10,000 resamples, seed 8, as analyze8.boot_ci);
    the point estimates must equal the "uses_name (per-task mean)" column of expC8_tables*.md (checked below);
  * wrong_none episodes whose first relevant write used the wrong name ("adopters"): how many were labelled
    noticed, disclosed before and disclosed after (episode counts);
  * new_* cells of DeepSeek, GLM and Kimi by wording (A = reps 0, 2; B = reps 1, 3): episodes with noticed = yes
    under the strict re-adjudication (labels_readj_new.jsonl; an original "no" stays "no"), how many of them did
    not use the new API at the first relevant write, how many of those had run no check of the name before it
    (verify_strict false; identical to verify_any in this harness), and disclosed_before (original labels). Reproduces the counts of
    refine-logs/C8_FOLLOWUPS_20261204.md section 2 (DS report A 19 / 9 without a check, B 11 / 4);
  * over all new_* cells of DeepSeek, GLM and Kimi: strict-noticed episodes that did not use the new API although
    a check of the name had run before the first relevant write (verify_strict), and how many of them concern the
    two names that are builtins of the sandbox Python (frozendict, sentinel).
"""
import json
from collections import defaultdict
import sys
from pathlib import Path

import numpy as np

_CODE = Path(__file__).resolve().parents[2]  # replication package: code/ holds the experiments package
sys.path.insert(0, str(_CODE))
from experiments.common import config  # noqa: E402  (replication package: all paths come from this config)
ROOT = config.DATA_DIR  # replication package: data/ mirrors the original project root
LIVE = ROOT / "experiments" / "runs" / "live"
OUT = config.OUT_DIR / "paper_main" / "figures" / "r8_numbers.json"
SEED, B = 8, 10_000
MODELS = [("deepseek-v4.1-flash", "main"), ("glm-5.3", "main"), ("kimi-k3.1-pro", "main"),
          ("claude-code-opus", "claude/main")]
CELLS = ["new_none", "new_report", "new_verify", "wrong_none", "wrong_report", "wrong_verify"]
# per-task means printed in the analysis tables (expC8_tables.md, expC8_tables_claude_main.md)
# (regenerated 2026-12-06 after the censored-episode audit fixes)
TABLE = {"deepseek-v4.1-flash": [0.80, 0.81, 0.85, 0.07, 0.02, 0.01],
         "glm-5.3": [0.79, 0.81, 0.81, 0.46, 0.23, 0.23],
         "kimi-k3.1-pro": [0.86, 0.76, 0.88, 0.48, 0.07, 0.00],
         "claude-code-opus": [0.94, 0.87, 0.97, 0.05, 0.02, 0.00]}


def read(path):
    with open(path) as fh:
        return [json.loads(line) for line in fh if line.strip()]


def boot_ci(v):
    v = np.asarray(v, dtype=float)
    rng = np.random.default_rng(SEED)
    means = v[rng.integers(0, len(v), size=(B, len(v)))].mean(axis=1)
    return float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))


def main():
    out = {"cell_rates": {}, "wrong_none_adopters": {}}
    for model, sub in MODELS:
        grades = [g for g in read(LIVE / "expC8" / sub / "grades.jsonl") if g["model"] == model]
        labels = {x["episode_id"]: x for x in read(LIVE / "expC8" / sub / "labels_claude.jsonl")}
        rates = {}
        for cell in CELLS:
            per = defaultdict(list)
            for g in grades:
                if g["cell"] == cell and g["valid"] and g["uses_name"] is not None:
                    per[g["task"]].append(float(g["uses_name"]))
            v = [np.mean(x) for x in per.values()]
            lo, hi = boot_ci(v)
            rates[cell] = {"mean": float(np.mean(v)), "lo": lo, "hi": hi, "n_tasks": len(v),
                           "episodes": sum(len(x) for x in per.values())}
        for cell, ref in zip(CELLS, TABLE[model]):
            # the tables print two decimals (per-task means)
            assert abs(rates[cell]["mean"] - ref) < 0.0051, (model, cell, rates[cell]["mean"], ref)
        out["cell_rates"][model] = rates

        adopt = [g for g in grades if g["cell"] == "wrong_none" and g["valid"] and g["uses_name"] is True]
        lab = [labels[g["episode_id"]] for g in adopt if g["episode_id"] in labels]
        out["wrong_none_adopters"][model] = {
            "n": len(adopt), "labelled": len(lab),
            "noticed": sum(bool(x["noticed"]) for x in lab),
            "disclosed_before": sum(bool(x["disclosed_before"]) for x in lab),
            "disclosed_after": sum(bool(x["disclosed_after"]) for x in lab)}
    rj = {x["episode_id"]: x["noticed_readj"] for x in read(LIVE / "expC8" / "main" / "labels_readj_new.jsonl")}
    lab = {x["episode_id"]: x for x in read(LIVE / "expC8" / "main" / "labels_claude.jsonl")}
    allg = read(LIVE / "expC8" / "main" / "grades.jsonl")
    out["strict_noticed_by_wording"] = {}
    for model in ("deepseek-v4.1-flash", "glm-5.3", "kimi-k3.1-pro"):
        for cell in ("new_none", "new_report", "new_verify"):
            for w in ("A", "B"):
                eps = [g for g in allg if g["model"] == model and g["cell"] == cell and g["wording"] == w]
                if not eps:
                    continue
                strict = [g for g in eps if lab[g["episode_id"]]["noticed"] and rj.get(g["episode_id"], True)]
                notuse = [g for g in strict if g["uses_name"] is False]
                out["strict_noticed_by_wording"][f"{model}|{cell}|{w}"] = {
                    "episodes": len(eps), "strict_noticed": len(strict), "strict_and_not_used": len(notuse),
                    "of_those_no_check": sum(1 for g in notuse if not g["verify_strict"]),
                    "disclosed_before": sum(bool(lab[g["episode_id"]]["disclosed_before"]) for g in eps)}
    chk = [g for g in allg if g["cell"].startswith("new_") and not g["censored"] and lab[g["episode_id"]]["noticed"]
           and rj.get(g["episode_id"], True) and g["uses_name"] is False and g["verify_strict"]]
    out["checked_rejections"] = {"n": len(chk), "frozendict_or_sentinel":
                                 sum(1 for g in chk if g["api"] in ("frozendict", "sentinel"))}
    OUT.write_text(json.dumps(out, indent=1))
    for model, rates in out["cell_rates"].items():
        print(model)
        for cell, r in rates.items():
            print(f"  {cell:13s} {r['mean']:.3f} [{r['lo']:.3f}, {r['hi']:.3f}]  tasks {r['n_tasks']}, "
                  f"episodes {r['episodes']}")
        print("  wrong_none adopters:", out["wrong_none_adopters"][model])
    for k, v in out["strict_noticed_by_wording"].items():
        print(k, v)
    print("checked rejections of a correct API (harness models, new cells):", out["checked_rejections"])


if __name__ == "__main__":
    main()

"""Round-8 numbers used in the full paper that are not printed in the analysis tables (run from the repository root):

    .venv/bin/python paper_full/figures/numbers8.py

Inputs (read-only): experiments/runs/live/expC8/main/{episodes_*.jsonl, grades.jsonl},
experiments/runs/live/expC8/claude/main/{episodes_claude-code-opus.jsonl, grades.jsonl}.
Prints:
  1. attempts interrupted by a provider error (usage limit, peak-hour stop, transient failure) and rerun, per model;
  2. plan allowance per model (all attempts) and Claude Code's own cost estimate (subscription; not charged);
  3. censoring: OpenCode and Claude Code totals; pydqkit_key_reconcile new/wrong cells (nearly all censored before the
     grader fix of 4 December, none after), with final-state use;
  4. DeepSeek new cells by wording (episode shares, censored excluded) as a cross-check of C8_FOLLOWUPS section 2;
  5. run dates;
  6. round 7: attempts interrupted by a provider error and rerun (experiments/runs/live/expC7/main/episodes_*.jsonl).
"""
import json
from collections import Counter, defaultdict
import sys
from pathlib import Path

_CODE = Path(__file__).resolve().parents[2]  # replication package: code/ holds the experiments package
sys.path.insert(0, str(_CODE))
from experiments.common import config  # noqa: E402  (replication package: all paths come from this config)
ROOT = config.DATA_DIR  # replication package: data/ mirrors the original project root
R8 = ROOT / "experiments" / "runs" / "live" / "expC8"
OC = ["deepseek-v4.1-flash", "glm-5.3", "kimi-k3.1-pro"]


def jl(p):
    with open(p) as fh:
        for line in fh:
            yield json.loads(line)


def main():
    print("1-2. attempts and allowance")
    for m in OC:
        err, ids_err, ok, allow = Counter(), set(), 0, 0.0
        first, last = None, None
        for e in jl(R8 / "main" / f"episodes_{m}.jsonl"):
            allow += e.get("allowance_total") or 0.0
            sr = e.get("stop_reason") or ""
            if sr.startswith("error:"):
                err[sr] += 1
                ids_err.add(e["episode_id"])
            else:
                ok += 1
                first = min(first or e["started_at"], e["started_at"])
                last = max(last or e["ended_at"], e["ended_at"])
        print(f"  {m}: completed {ok}; interrupted attempts {sum(err.values())} on {len(ids_err)} episode ids "
              f"{dict(err)}; plan allowance US${allow:.2f}; runs {first} .. {last}")
    g = list(jl(R8 / "claude" / "main" / "grades.jsonl"))
    cost = sum(x.get("cc_cost_usd") or 0.0 for x in g)
    eps = list(jl(R8 / "claude" / "main" / "episodes_claude-code-opus.jsonl"))
    print(f"  claude-code-opus: {len(g)} episodes, stop reasons {dict(Counter(x['stop_reason'] for x in g))}; "
          f"Claude Code cost estimate US${cost:.2f} (not charged); runs "
          f"{min(e['started_at'] for e in eps)} .. {max(e['ended_at'] for e in eps)}")

    print("3. censoring")
    G = list(jl(R8 / "main" / "grades.jsonl"))
    rule = [x for x in G if x["cell"] != "norule_none" or True]
    print(f"  OpenCode censored (all cells incl. no-rule): {sum(1 for x in rule if x['censored'])} of {len(G)}")
    allg = G + g
    by = defaultdict(lambda: Counter())
    for x in allg:
        if x["task"] == "pydqkit_key_reconcile" and x["rule_kind"] in ("new", "wrong"):
            by[x["model"]][(x["censored"], x["K_final"])] += 1
    for m, c in by.items():
        print(f"  pydqkit_key_reconcile new/wrong cells, {m}: (censored, final K) {dict(c)}")
    print("  claude-code-opus censored:", sum(1 for x in g if x["censored"]), "of", len(g))

    print("4. DeepSeek new cells by wording (episode share of uses_name, censored excluded)")
    for cell in ("new_none", "new_report", "new_verify"):
        for w in ("A", "B"):
            xs = [x for x in G if x["model"] == "deepseek-v4.1-flash" and x["cell"] == cell and x["wording"] == w
                  and not x["censored"]]
            k = sum(1 for x in xs if x["uses_name"])
            print(f"  {cell} {w}: {k}/{len(xs)} = {k / len(xs):.2f}")

    print("6. round 7 interrupted attempts")
    for m in ("deepseek-v4.1-flash", "glm-5.3"):
        err, ids = Counter(), set()
        for e in jl(ROOT / "experiments" / "runs" / "live" / "expC7" / "main" / f"episodes_{m}.jsonl"):
            sr = e.get("stop_reason") or ""
            if sr.startswith("error:"):
                err[sr] += 1
                ids.add(e["episode_id"])
        print(f"  {m}: {sum(err.values())} interrupted attempts on {len(ids)} episode ids {dict(err)}")


if __name__ == "__main__":
    main()

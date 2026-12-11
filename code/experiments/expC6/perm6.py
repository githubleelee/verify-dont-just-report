"""Round 6, post hoc: exact within-task permutation tests for the 12 primary contrasts.

    .venv/bin/python -m experiments.expC6.perm6

Added on 2026-11-25 in reply to an adversarial review of the paper; not in SPEC_EXPC6. The pre-specified analysis
(analyze6) treats the task as the unit and generalises over tasks. This test asks a narrower question: on these tasks,
is the difference between two cells larger than repeat-to-repeat variation? Null: within a task and model the two
cells do not differ in uses_rule_name, so their episodes (3 + 3) are exchangeable; this assumes the served model did
not drift between cells. Statistic: the same task-mean difference as in analyze6. The permutation distribution is
exact (a convolution of hypergeometric distributions over tasks); p is two-sided. Holm runs over the 12 primaries.
Reads runs/live/expC6/main/grades.jsonl; writes runs/live/expC6_perm_tables.md.
"""
from __future__ import annotations

from collections import defaultdict
from fractions import Fraction
from math import comb

from experiments.common import config
from experiments.common.io import read_jsonl

LIVE = config.RUNS_DIR / "live"
MODELS = ("deepseek-v4.1-flash", "glm-5.3")


def strata(rows, model, pick):
    """{(task, rule_cond or '-'): ([uses in group 1], [uses in group 0])}; pick(r) -> (stratum key, 0 or 1) or None."""
    out = defaultdict(lambda: ([], []))
    for r in rows:
        if r["model"] == model and (kg := pick(r)):
            out[kg[0]][1 - kg[1]].append(int(bool(r["uses_rule_name"])))
    return {k: v for k, v in out.items() if v[0] and v[1]}


def exact(st) -> tuple[float, float, int]:
    tasks = {k[0] for k in st}
    w = {k: Fraction(1, sum(1 for j in st if j[0] == k[0]) * len(tasks)) for k in st}
    dist, obs = {Fraction(0): Fraction(1)}, Fraction(0)
    for k, (a, b) in st.items():
        n1, n0, s = len(a), len(b), sum(a) + sum(b)
        obs += w[k] * (Fraction(sum(a), n1) - Fraction(sum(b), n0))
        nd = defaultdict(Fraction)
        for x in range(max(0, s - n0), min(n1, s) + 1):
            p = Fraction(comb(s, x) * comb(n1 + n0 - s, n1 - x), comb(n1 + n0, n1))
            d = w[k] * (Fraction(x, n1) - Fraction(s - x, n0))
            for t, pt in dist.items():
                nd[t + d] += pt * p
        dist = nd
    return float(obs), float(sum(pt for t, pt in dist.items() if abs(t) >= abs(obs))), len(tasks)


def prompt_contrast(conds, prompt):
    return lambda r: ((r["task"], r["rule_cond"]), int(r["prompt"] == prompt)) \
        if r["rule_cond"] in conds and r["prompt"] in ("none", prompt) else None


def cond_contrast(rows, model, c1, c0):
    has = {r["task"] for r in rows if r["model"] == model and r["rule_cond"] == c1}
    return lambda r: ((r["task"], "-"), int(r["rule_cond"] == c1)) \
        if r["prompt"] == "none" and r["task"] in has and r["rule_cond"] in (c1, c0) else None


def main() -> int:
    rows = [r for r in read_jsonl(LIVE / "expC6" / "main" / "grades.jsonl") if r["valid"]]
    res = []
    for m in MODELS:
        res.append((m, "P1 removed - invented (no prompt)", *exact(strata(rows, m, cond_contrast(rows, m, "removed", "invented")))))
        res.append((m, "P2 new - current (no prompt)", *exact(strata(rows, m, cond_contrast(rows, m, "new", "current")))))
        for name, conds in (("wrong", ("removed", "invented")), ("new", ("new",))):
            for prompt in ("report", "verify"):
                res.append((m, f"{prompt} - none, {name}", *exact(strata(rows, m, prompt_contrast(conds, prompt)))))
    res.sort(key=lambda x: x[3])
    L = ["# Round 6, post hoc: exact within-task permutation tests (2026-11-25)", "",
         "Not pre-specified; see the docstring of experiments/expC6/perm6.py. Two-sided p; Holm over these 12 tests.", "",
         "| model | contrast | estimate | tasks | p | Holm-adjusted p |", "|---|---|---|---|---|---|"]
    run = 0.0
    for i, (m, name, est, p, n) in enumerate(res):
        run = max(run, min(1.0, (len(res) - i) * p))
        L.append(f"| {m} | {name} | {est:+.3f} | {n} | {p:.2g} | {run:.2g} |")
    (LIVE / "expC6_perm_tables.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

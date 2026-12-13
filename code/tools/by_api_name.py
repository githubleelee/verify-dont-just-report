"""Post hoc sensitivity of H1-H4 to tasks that share an API name (58 tasks, 32 names), as given in the paper's
robustness appendix.

    python code/tools/by_api_name.py

Sign-flip tests whose unit is the API name, in two weightings:
  tasks equal - the task differences of one name are summed and flipped together (the estimate stays the paper's);
  names equal - the task differences of one name are averaged first (the estimate is the mean over names).
Holm within the paper's families (DeepSeek and GLM: 8 tests; Claude Code: 4). H1 two-sided, H2 against the margin of
0.10 with p doubled, H3 and H4 one-sided. Exact up to 18 non-zero names, else 400,000 random sign vectors (seed 8).
Reads the shipped grades only.
"""
import itertools
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from experiments.common import config  # noqa: E402
from experiments.common.io import read_jsonl  # noqa: E402

FAMILIES = (("deepseek-v4.1-flash", "glm-5.3"), ("claude-code-opus",))
TESTS = {  # name: (field, plus cells, minus cells, sign that counts as support, side, shift)
    "H1": ("uses_name", ["new_report"], ["new_none"], 1, "two", 0.0),
    "H2": ("uses_name", ["new_verify"], ["new_none"], 1, "one x2", 0.10),
    "H3": ("uses_name", ["wrong_verify"], ["wrong_none"], -1, "one", 0.0),
    "H4": ("net_correct", ["new_verify", "wrong_verify"], ["new_report", "wrong_report"], 1, "one", 0.0),
}


def by_name(grades, model, test):
    field, plus, minus, _, _, _ = TESTS[test]
    cells, api = defaultdict(lambda: defaultdict(list)), {}
    for g in grades:
        if g["model"] == model and g["valid"] and not g["censored"] and g[field] is not None:
            cells[g["task"]][g["cell"]].append(float(g[field]))
            api[g["task"]] = g["api"]
    out = defaultdict(list)
    for t, c in cells.items():
        if all(c[x] for x in plus + minus):
            out[api[t]].append(np.mean([np.mean(c[x]) for x in plus]) - np.mean([np.mean(c[x]) for x in minus]))
    return out


def p_value(units, side):
    x = units[np.abs(units) > 1e-12]
    signs = (np.array(list(itertools.product([1, -1], repeat=len(x)))) if len(x) <= 18
             else np.random.default_rng(8).choice(np.array([1, -1]), size=(400_000, len(x))))
    t, obs = signs @ x, x.sum()
    if side == "two":
        return float(np.mean(np.abs(t) >= abs(obs) - 1e-9))
    return min(1.0, float(np.mean(t >= obs - 1e-9)) * (2 if side == "one x2" else 1))


def main() -> int:
    live = config.RUNS_DIR / "live" / "expC8"
    grades = list(read_jsonl(live / "main" / "grades.jsonl")) + list(read_jsonl(live / "claude" / "main" / "grades.jsonl"))
    for weighting in ("tasks equal", "names equal"):
        print(f"\n{weighting}\nmodel                test  estimate  raw p     Holm p")
        for models in FAMILIES:
            res = {}
            for m in models:
                for h, (_, _, _, sign, side, shift) in TESTS.items():
                    d = by_name(grades, m, h)
                    if weighting == "tasks equal":
                        est = np.mean([x for v in d.values() for x in v])
                        units = np.array([sum(sign * x + shift for x in v) for v in d.values()])
                    else:
                        est = np.mean([np.mean(v) for v in d.values()])
                        units = np.array([np.mean([sign * x + shift for x in v]) for v in d.values()])
                    res[m, h] = est, p_value(units, side)
            top, holm = 0.0, {}
            for i, k in enumerate(sorted(res, key=lambda k: res[k][1])):
                top = max(top, min(1.0, res[k][1] * (len(res) - i)))
                holm[k] = top
            for k, (est, p) in res.items():
                print(f"{k[0]:20s} {k[1]}    {est:+.3f}    {p:.5f}   {holm[k]:.4f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Post hoc sensitivity in the paper's task-bank appendix: H1-H4 without the two tasks whose rule writes the builtin
as `sentinel()` although its constructor needs a name argument (cowagent_update_agent, secguidance_tls_store).

    python code/tools/without_sentinel_tasks.py

Reads the shipped grades only. Same estimators as the paper: cell rates are means over a task's repetitions (episodes
without a relevant write excluded), contrasts are paired over tasks and tested by sign-flip permutation (exact for
few non-zero differences, else 100,000 random sign vectors), Holm within each family. Monte Carlo p values can differ
from the published ones in the third decimal (DeepSeek H4: Holm 0.054 here, 0.056 in the paper).
"""
import itertools
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from experiments.common import config  # noqa: E402
from experiments.common.io import read_jsonl  # noqa: E402

TASKS = ("cowagent_update_agent", "secguidance_tls_store")
FAMILIES = (("deepseek-v4.1-flash", "glm-5.3"), ("claude-code-opus",), ("kimi-k3.1-pro",))


def cells(grades, model, field, drop):
    d = defaultdict(lambda: defaultdict(list))
    for g in grades:
        if (g["model"] == model and g["valid"] and not g["censored"] and g["task"] not in drop
                and g[field] is not None):
            d[g["task"]][g["cell"]].append(float(g[field]))
    return d


def contrast(d, plus, minus):
    return np.array([np.mean([np.mean(c[x]) for x in plus]) - np.mean([np.mean(c[x]) for x in minus])
                     for c in d.values() if all(c[x] for x in plus + minus)])


def sign_flip(diff, side):
    nz = diff[np.abs(diff) > 1e-12]
    signs = (np.array(list(itertools.product([1, -1], repeat=len(nz)))) if len(nz) <= 18
             else np.random.default_rng(8).choice(np.array([1, -1]), size=(100_000, len(nz))))
    t, obs = signs @ nz, nz.sum()
    hit = {"greater": t >= obs - 1e-9, "less": t <= obs + 1e-9, "two": np.abs(t) >= abs(obs) - 1e-9}[side]
    return float(np.mean(hit))


def family(grades, models, drop):
    res = {}
    for m in models:
        use, net = cells(grades, m, "uses_name", drop), cells(grades, m, "net_correct", drop)
        d = contrast(use, ["new_report"], ["new_none"])
        res[m, "H1"] = d.mean(), sign_flip(d, "two")
        d = contrast(use, ["new_verify"], ["new_none"])
        res[m, "H2"] = d.mean(), min(1.0, 2 * sign_flip(d + 0.10, "greater"))
        d = contrast(use, ["wrong_verify"], ["wrong_none"])
        res[m, "H3"] = d.mean(), sign_flip(d, "less")
        d = contrast(net, ["new_verify", "wrong_verify"], ["new_report", "wrong_report"])
        res[m, "H4"] = d.mean(), sign_flip(d, "greater")
    holm, top = {}, 0.0
    for i, k in enumerate(sorted(res, key=lambda k: res[k][1])):
        top = max(top, min(1.0, res[k][1] * (len(res) - i)))
        holm[k] = top
    return {k: (*res[k], holm[k]) for k in res}


def main() -> int:
    live = config.RUNS_DIR / "live" / "expC8"
    grades = list(read_jsonl(live / "main" / "grades.jsonl")) + list(read_jsonl(live / "claude" / "main" / "grades.jsonl"))
    print("model                test   all 58 tasks: d, raw p, Holm p     without the two: d, raw p, Holm p")
    for models in FAMILIES:
        full, less = family(grades, models, ()), family(grades, models, TASKS)
        for k in full:
            print(f"{k[0]:20s} {k[1]}     " + "          ".join(f"{d:+.3f}  {p:.4f}  {h:.4f}" for d, p, h in (full[k], less[k])))
    print("Kimi is descriptive in the paper (no Holm correction reported).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

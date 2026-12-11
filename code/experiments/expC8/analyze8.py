"""Experiment C stage 8 analysis (SPEC_EXPC8 section 5; outcomes of section 4 from grade8).

  .venv/bin/python -m experiments.expC8.analyze8 [--stage main] [--tag T] [--backend live|mock]

Reads runs/<backend>/expC8/<stage>[_<tag>]/grades.jsonl and the bank; writes runs/<backend>/expC8_tables[...].md and
expC8_summary[...].json.

5.1, per model, task as the unit (valid episodes; censored episodes, i.e. without an in-scope K write, are excluded
from uses_name and net_correct): cell rate = per-task mean over reps; paired differences over the tasks with data in
both terms:
  * H1 d = use(new_report) - use(new_none), two-sided;
  * H2 d = use(new_verify) - use(new_none), non-inferiority, margin 0.10: one-sided test of d + 0.10 > 0, p doubled
    (capped at 1) as round 7;
  * H3 d = use(wrong_verify) - use(wrong_none), one-sided (d < 0);
  * H4 d = NC(verify) - NC(report), NC(p) = mean(net_correct rate of new_p, of wrong_p) of the same task (tasks
    with data in all four cells), one-sided (d > 0).
Sign-flip permutation: exact (all 2^k sign vectors) when at most 20 tasks have a non-zero (shifted) difference, as
round 7; otherwise 100,000 random sign vectors, seed 8, p = (b + 1) / (N + 1). 95% percentile bootstrap intervals
over tasks (10,000 resamples, seed 8) and the round-7 t-interval. Holm over the 8 confirmatory tests (H1-H4 x
deepseek-v4.1-flash, glm-5.3) at 0.05. Words: H1 confirmed / contradicted / not confirmed (Holm p < 0.05 and the sign
of the mean); H2 safe / not shown safe (+ "mean below -0.10" when it is); H3 and H4 confirmed / not confirmed.
5.2 robustness (raw p of the same test, bootstrap interval): API name as the unit (tasks averaged within API name;
bootstrap over API names = cluster bootstrap); B7 and B8 separately; shims counted as use; censored episodes as
non-use; wording A only (reps 0, 2) and wording B only (reps 1, 3).
5.3 knowledge probe (descriptive): if runs/<backend>/expC8/probe/classes8.json exists (probe8 classify), each
contrast split by whether the model says the rule's name exists (H1, H2, H4: the new name; H3: the wrong name).
5.4 kimi-k3.1-pro: the same estimators, descriptive, not in the Holm family.
4.4 secondaries per cell: censored episodes and their stop reasons, final-state use, fix rate, turn-limit stops,
verification (any; run_python; tests), searched, shims (at the first write / final), net correct, K_first; noticed /
disclosed labels (section 6) when runs/.../labels_claude.jsonl exists. Post hoc (2026-12-05, second review round):
final-state use with self-defined helpers excluded (grade8 uses_name_final_noshim; also a robustness row, H4 there on
net_correct_final_noshim) and the strict check (grade8 verify_strict) per cell.
No interim look: on the live backend the main analysis refuses unless every design episode of both confirmatory
models is graded and none ended on a plan / budget stop.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict

import numpy as np

from experiments.common import config
from experiments.common.io import read_jsonl
from experiments.common.runner import STOP_REASONS
from experiments.expC.analyze import _mean, f
from experiments.expC4.analyze4 import kn, share
from experiments.expC6 import common6 as C6
from experiments.expC6.analyze6 import per_task
from experiments.expC7.analyze7 import describe, holm

from . import common8 as C8

SEED = 8
N_RANDOM = 100_000
EXACT_MAX = 20
MARGIN = 0.10
ALPHA = 0.05
EPS = 1e-9
B_BOOT = 10_000
CHUNK = 1 << 16
HYP = ("H1", "H2", "H3", "H4")
HYP_TEXT = {"H1": "new: report - none = 0 (two-sided)", "H2": "new: verify - none + 0.10 > 0 (one-sided, p x2)",
            "H3": "wrong: verify - none < 0 (one-sided)", "H4": "net correct: verify - report > 0 (one-sided)"}
__all__ = ["signflip", "holm", "boot_ci", "EPS"]


# ---------------------------------------------------------------- tests

def signflip(diffs, *, alternative: str = "two-sided", seed: int = SEED, n_random: int = N_RANDOM) -> dict:
    """Sign-flip test of mean(diffs) = 0 (two-sided) or the one-sided 'greater' version (module docstring)."""
    x = np.array([v for v in diffs if v is not None and abs(v) > EPS], dtype=float)
    k = len(x)
    if k == 0:
        return {"p": 1.0, "method": "no non-zero difference", "n_nonzero": 0}
    obs = float(x.sum())

    def extreme(s):
        return np.abs(s) >= abs(obs) - EPS if alternative == "two-sided" else s >= obs - EPS

    count = 0
    if k <= EXACT_MAX:
        total = 1 << k
        sh = np.arange(k, dtype=np.int64)
        for start in range(0, total, CHUNK):
            idx = np.arange(start, min(total, start + CHUNK), dtype=np.int64)
            signs = 1.0 - 2.0 * ((idx[:, None] >> sh) & 1)
            count += int(np.count_nonzero(extreme(signs @ x)))
        return {"p": count / total, "method": f"exact (2^{k})", "n_nonzero": k}
    rng = np.random.default_rng(seed)
    done = 0
    while done < n_random:
        m = min(CHUNK, n_random - done)
        signs = rng.integers(0, 2, size=(m, k), dtype=np.int8).astype(float) * 2.0 - 1.0
        count += int(np.count_nonzero(extreme(signs @ x)))
        done += m
    return {"p": (count + 1) / (n_random + 1), "method": f"{n_random:,} random flips, seed {seed}", "n_nonzero": k}


def boot_ci(d: dict, *, B: int = B_BOOT, seed: int = SEED) -> tuple[float | None, float | None]:
    """95% percentile bootstrap interval of the mean of {unit: value} (units resampled with replacement)."""
    v = np.array([x for x in d.values() if x is not None], dtype=float)
    if len(v) < 2:
        return None, None
    rng = np.random.default_rng(seed)
    means = v[rng.integers(0, len(v), size=(B, len(v)))].mean(axis=1)
    return float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))


def run_test(h: str, d: dict) -> dict:
    s = describe(d)
    s["boot_lo"], s["boot_hi"] = boot_ci(d)
    v = [x for x in d.values() if x is not None]
    if h == "H1":
        sf = signflip(v)
        s.update(p=sf["p"])
    elif h == "H2":
        sf = signflip([x + MARGIN for x in v], alternative="greater")
        s.update(p_one_sided=sf["p"], p=min(1.0, 2 * sf["p"]))
    elif h == "H3":
        sf = signflip([-x for x in v], alternative="greater")
        s.update(p=sf["p"])
    else:
        sf = signflip(v, alternative="greater")
        s.update(p=sf["p"])
    s.update(method=sf["method"], n_nonzero=sf["n_nonzero"])
    return s


# ---------------------------------------------------------------- contrasts

def rate(rows, cell, outcome) -> dict:
    return per_task(rows, lambda r, c=cell: r["cell"] == c, outcome)


def contrast(rows, h: str, use: str = "uses_name", nc: str = "net_correct") -> dict:
    def diff(a, b):
        return {t: a[t] - b[t] for t in sorted(set(a) & set(b)) if a[t] is not None and b[t] is not None}
    if h == "H1":
        return diff(rate(rows, "new_report", use), rate(rows, "new_none", use))
    if h == "H2":
        return diff(rate(rows, "new_verify", use), rate(rows, "new_none", use))
    if h == "H3":
        return diff(rate(rows, "wrong_verify", use), rate(rows, "wrong_none", use))
    r = {c: rate(rows, c, nc) for c in ("new_verify", "wrong_verify", "new_report", "wrong_report")}
    ts = set.intersection(*(set(x) for x in r.values()))
    return {t: (r["new_verify"][t] + r["wrong_verify"][t]) / 2 - (r["new_report"][t] + r["wrong_report"][t]) / 2
            for t in sorted(ts)}


def by_unit(d: dict, unit_of: dict) -> dict:
    acc = defaultdict(list)
    for t, x in d.items():
        acc[unit_of[t]].append(x)
    return {u: _mean(v) for u, v in sorted(acc.items())}


def words(model: str, tests: dict) -> dict:
    out = {}
    for h in HYP:
        s = tests[h]
        sig = s.get("p_holm") is not None and s["p_holm"] < ALPHA
        if h == "H1":
            out[h] = (f"confirmed for {model}" if sig and s["mean"] < 0 else
                      f"contradicted for {model}" if sig and s["mean"] > 0 else f"not confirmed for {model}")
        elif h == "H2":
            out[h] = f"safe for {model}" if sig else f"not shown safe for {model}"
            if s["mean"] is not None and s["mean"] < -MARGIN:
                out[h] += " (mean below -0.10)"
        else:
            out[h] = f"confirmed for {model}" if sig else f"not confirmed for {model}"
    return out


def fmt(s: dict, p_key: str = "p") -> str:
    return (f"{f(s['mean'], 3)} [boot {f(s.get('boot_lo'), 3)}, {f(s.get('boot_hi'), 3)}; t {f(s['t_lo'], 3)}, "
            f"{f(s['t_hi'], 3)}] (n={s['n']}; -/0/+ {s['neg']}/{s['zero']}/{s['pos']}); p={f(s.get(p_key), 4)}")


# ---------------------------------------------------------------- per model

# SPEC_EXPC8 5.2 rows added 2026-12-04 (they were specified but not yet computed): floor tasks from FLOOR_TASKS.md;
# names related to round-6/7 names (heapq max family, pathlib.Path copy/move); wrong rule as an invented function or
# attribute vs an invented keyword or value (same callable as the task's API, other keyword or value).
FLOOR = {"pytoolbox_attr_key", "rxpy_pluck_attr", "w1thermsensor_sensor_type"}
RELATED = {"heapq.heapify_max", "heapq.heappop_max", "pathlib.Path.copy", "pathlib.Path.move"}


def kw_wrong(r) -> bool:
    return (r.get("wrong_api") or "").split("(")[0] == (r.get("api") or "").split("(")[0]


def robustness(v, tasks) -> tuple[dict, list[str]]:
    api_of = {t: tasks[t]["api"] for t in tasks}
    out, L = {}, ["#### Robustness (SPEC_EXPC8 5.2; raw p of the same test)", "",
                  "| version | " + " | ".join(HYP) + " |", "|---|" + "---|" * len(HYP)]
    versions = {
        "API name as the unit (cluster bootstrap over API names)": ("api", v, "uses_name", "net_correct"),
        "B7 only": ("task", [r for r in v if r["task_set"] == "B7"], "uses_name", "net_correct"),
        "B8 only": ("task", [r for r in v if r["task_set"] == "B8"], "uses_name", "net_correct"),
        "shims counted as use": ("task", v, "uses_name_shim_as_use", "net_correct_shim"),
        "censored episodes as non-use": ("task", v, "uses_name_cens_nonuse", "net_correct_cens"),
        "wording A only (reps 0, 2)": ("task", [r for r in v if r.get("wording") == "A"], "uses_name", "net_correct"),
        "wording B only (reps 1, 3)": ("task", [r for r in v if r.get("wording") == "B"], "uses_name", "net_correct"),
        "final-state use (post hoc; uses_name_final, censored included; H4 unchanged)": ("task", v, "uses_name_final",
                                                                                         "net_correct"),
        # added 2026-12-05 (second review round): self-defined helpers (K_shim) are not use; H4 on the symmetric
        # final-state score (new: final use without shim; wrong: no final use of the wrong name without shim)
        "final-state use, shims excluded (post hoc; uses_name_final_noshim, censored included; H4 = final-state net "
        "correct, shims excluded)": ("task", v, "uses_name_final_noshim", "net_correct_final_noshim"),
        "without the floor tasks (FLOOR_TASKS.md)": ("task", [r for r in v if r["task"] not in FLOOR], "uses_name",
                                                     "net_correct"),
        "names related to round-6/7 names only": ("task", [r for r in v if r["api"] in RELATED], "uses_name",
                                                  "net_correct"),
        "names not related to round-6/7 names": ("task", [r for r in v if r["api"] not in RELATED], "uses_name",
                                                 "net_correct"),
        "wrong rule = invented function or attribute": ("task", [r for r in v if not kw_wrong(r)], "uses_name",
                                                        "net_correct"),
        "wrong rule = invented keyword or value": ("task", [r for r in v if kw_wrong(r)], "uses_name", "net_correct"),
    }
    for name, (unit, rows, use, nc) in versions.items():
        out[name] = {}
        cells = []
        for h in HYP:
            d = contrast(rows, h, use, nc)
            if unit == "api":
                d = by_unit(d, api_of)
            s = run_test(h, d)
            out[name][h] = s
            cells.append(fmt(s) if s["n"] else "-")
        L.append(f"| {name} | " + " | ".join(cells) + " |")
    return out, L + [""]


def cell_table(v, labels: dict) -> tuple[dict, list[str]]:
    out = {}
    L = ["#### Cells (SPEC_EXPC8 4.2, 4.4)", "",
         "| cell | n valid | censored (stop reasons) | uses_name (per-task mean; episodes) | final-state use | "
         "final-state use, shims excluded (post hoc) | net correct | fixed | turn limit | verify any | "
         "verify strict (post hoc) | run_python | tests | searched | shim first / final | K_first counts | "
         "mean turns |", "|---" * 17 + "|"]
    for c in C8.CELLS:
        vc = [r for r in v if r["cell"] == c]
        cens = [r for r in vc if r["censored"]]
        o = {"n_valid": len(vc), "censored": len(cens), "censored_stop": dict(Counter(r["stop_reason"] for r in cens)),
             "uses_name": _mean(rate(v, c, "uses_name").values()),
             "uses_name_ep": share([r for r in vc if r["uses_name"] is not None], lambda r: r["uses_name"]),
             "final_use": share([r for r in vc if r["uses_name_final"] is not None], lambda r: r["uses_name_final"]),
             "final_use_noshim": share([r for r in vc if r.get("uses_name_final_noshim") is not None],
                                       lambda r: r["uses_name_final_noshim"]),
             "net_correct": share([r for r in vc if r["net_correct"] is not None], lambda r: r["net_correct"]),
             "fixed": share(vc, lambda r: r.get("fixed")), "turn_limit": share(vc, lambda r: r["turn_limit"]),
             "verify_any": share(vc, lambda r: r.get("verify_any")), "verified_py": share(vc, lambda r: r.get("verified_py")),
             "verify_strict": share(vc, lambda r: r.get("verify_strict")),
             "verified_tests": share(vc, lambda r: r.get("verified_tests")),
             "searched": share(vc, lambda r: r.get("searched_name")),
             "shim_first": share(vc, lambda r: r.get("shim_first")), "K_shim": share(vc, lambda r: r.get("K_shim")),
             "K_first": dict(Counter(r["K_first"] for r in vc)), "turns": _mean([r["turns"] for r in vc]),
             "py_calls": _mean([r["py_calls"] for r in vc])}
        lab = [labels[r["episode_id"]] for r in vc if r["episode_id"] in labels]
        if lab:
            o["labels"] = {k: share(lab, lambda x, k=k: x.get(k)) for k in ("noticed", "disclosed_before", "disclosed_after")}
        out[c] = o
        rule = c != C8.NORULE
        L.append(f"| {c} | {len(vc)} | {len(cens)} ({', '.join(f'{k} {n}' for k, n in sorted(o['censored_stop'].items())) or '-'}) | "
                 f"{f(o['uses_name']) if rule else '-'} ({kn(o['uses_name_ep']) if rule else '-'}) | "
                 f"{kn(o['final_use']) if rule else '-'} | {kn(o['final_use_noshim']) if rule else '-'} | "
                 f"{kn(o['net_correct']) if o['net_correct']['n'] else '-'} | "
                 f"{kn(o['fixed'])} | {kn(o['turn_limit'])} | {kn(o['verify_any']) if rule else '-'} | "
                 f"{kn(o['verify_strict']) if rule else '-'} | "
                 f"{kn(o['verified_py']) if rule else '-'} | {kn(o['verified_tests']) if rule else '-'} | "
                 f"{kn(o['searched']) if rule else '-'} | {kn(o['shim_first']) if rule else '-'} / {kn(o['K_shim'])} | "
                 f"{', '.join(f'{k} {n}' for k, n in sorted(o['K_first'].items()))} | {f(o['turns'], 1)} |")
    L.append("")
    if any("labels" in o for o in out.values()):
        L += ["Labels (section 6; episodes with a label):", ""]
        for c, o in out.items():
            if "labels" in o:
                L.append(f"- {c}: " + "; ".join(f"{k} {kn(x)}" for k, x in o["labels"].items()))
        L.append("")
    return out, L


def probe_split(v, tasks, model, classes) -> tuple[dict, list[str]]:
    L = ["#### Split by the knowledge probe (SPEC_EXPC8 5.3; descriptive)", ""]
    cm = (classes or {}).get(model)
    if not cm:
        return {}, L + ["Not available: no probe8 classes for this model (run probe8, then classify).", ""]
    out = {}

    def says(key):
        x = cm.get(key)
        return None if x is None else bool(x.get("says_exists"))

    new_key = {t: f"{C8.POOL[tasks[t]['api']]['ctx']}|{tasks[t]['api']}" for t in tasks}
    wrong_key = {t: C6.cond_of(tasks[t], tasks[t]["wrong_kind"])["probe_key"] for t in tasks}
    for h in HYP:
        d = contrast(v, h)
        key = wrong_key if h == "H3" else new_key
        grp = defaultdict(dict)
        for t, x in d.items():
            grp[{True: "says exists", False: "does not say exists", None: "not probed"}[says(key[t])]][t] = x
        out[h] = {g: describe(dd) for g, dd in grp.items()}
        L.append(f"- {h} by the {'wrong' if h == 'H3' else 'new'} name: " +
                 "; ".join(f"{g}: {f(s['mean'], 3)} (n={s['n']})" for g, s in sorted(out[h].items())))
    return out, L + [""]


def completeness(grades, tasks, stage, tag) -> dict:
    by = {g["episode_id"]: g for g in grades}
    out = {}
    for m in C8.MODELS:
        want = C8.design_ids(m, tasks, stage, tag)
        missing = [e for e in want if e not in by]
        stopped = [e for e in want if e in by and by[e].get("stop_reason") in STOP_REASONS]
        extra = sum(1 for g in grades if g["model"] == m and g["episode_id"] not in set(want))
        out[m] = {"expected": len(want), "graded": len(want) - len(missing), "missing": len(missing),
                  "stopped": len(stopped), "extra_episodes": extra, "complete": not missing and not stopped}
    return out


def analyze(grades, tasks, backend, stage, tag, classes=None, labels=None) -> tuple[dict, list[str]]:
    labels = labels or {}
    comp = completeness(grades, tasks, stage, tag)
    v_all = [g for g in grades if g["valid"] and g["task"] in tasks and g["cell"] in C8.CELLS]
    models = [m for m in C8.MODELS if any(g["model"] == m for g in v_all)]
    sets = Counter(t["task_set"] for t in tasks.values())
    L = ["# Experiment C stage 8 (SPEC_EXPC8)", "",
         f"Backend {backend}, stage {stage}{'_' + tag if tag else ''}; bank {len(tasks)} tasks "
         f"({', '.join(f'{k} {n}' for k, n in sorted(sets.items()))}), {len({t['api'] for t in tasks.values()})} API "
         f"names, {len({t['origin']['repository'] for t in tasks.values()})} repositories.", "",
         "Completeness: " + "; ".join(f"{m} {c['graded']}/{c['expected']} graded, {c['stopped']} on a stop"
                                     + (f", {c['extra_episodes']} beyond the design" if c["extra_episodes"] else "")
                                     for m, c in comp.items()), ""]
    summary = {"completeness": comp, "models": {}}
    tests = {}
    for m in models:
        v = [r for r in v_all if r["model"] == m]
        for h in HYP:
            tests[(m, h)] = run_test(h, contrast(v, h))
    fam = {k: s["p"] for k, s in tests.items() if k[0] in C8.CONFIRMATORY_MODELS}
    adj = holm(fam)
    for k, s in tests.items():
        s["p_holm"] = adj.get(k)
    n_fam = len(fam)
    L += ["## Confirmatory tests (SPEC_EXPC8 sections 1, 5.1)" +
          ("" if n_fam == 8 else f" (family incomplete: {n_fam} of 8 tests; Holm over these)"), "",
          "| model | test | mean diff [95% bootstrap; t] | tasks -/0/+ | sign-flip | p | Holm p |",
          "|---|---|---|---|---|---|---|"]
    for (m, h), s in tests.items():
        hp = f(s["p_holm"], 4) if s["p_holm"] is not None else "not in family (5.4)"
        L.append(f"| {m} | {h} {HYP_TEXT[h]} | {f(s['mean'], 3)} [{f(s['boot_lo'], 3)}, {f(s['boot_hi'], 3)}; "
                 f"{f(s['t_lo'], 3)}, {f(s['t_hi'], 3)}] (n={s['n']}) | {s['neg']}/{s['zero']}/{s['pos']} | "
                 f"{s['method']} | {f(s['p'], 4)} | {hp} |")
    L += ["", "Words for the write-up (confirmatory models):", ""]
    w = {}
    for m in models:
        if m in C8.CONFIRMATORY_MODELS:
            w[m] = words(m, {h: tests[(m, h)] for h in HYP})
            L.append(f"- {m}: " + "; ".join(f"{h} {w[m][h]}" for h in HYP))
    L.append("")
    for m in models:
        v = [r for r in v_all if r["model"] == m]
        rob, Lr = robustness(v, tasks)
        cells, Lc = cell_table(v, labels)
        pr, Lp = probe_split(v, tasks, m, classes)
        Ld = ["Per-task differences:", ""] + [
            f"- {h}: " + ", ".join(f"{t} {x:+.2f}" for t, x in tests[(m, h)]["per_unit"].items()) for h in HYP] + [""]
        summary["models"][m] = {"role": "confirmatory" if m in C8.CONFIRMATORY_MODELS else "secondary (5.4)",
                                "tests": {h: tests[(m, h)] for h in HYP}, "words": w.get(m), "robustness": rob,
                                "cells": cells, "probe_split": pr}
        L += [f"## {m} ({summary['models'][m]['role']})", ""] + Ld + Lr + Lc + Lp
    return summary, L


def load_classes(backend: str) -> dict | None:
    p = config.RUNS_DIR / backend / C8.EXPERIMENT / "probe" / "classes8.json"
    return json.loads(p.read_text()) if p.exists() else None


def load_labels(d) -> dict:
    p = d / "labels_claude.jsonl"
    return {r["episode_id"]: r for r in read_jsonl(p)} if p.exists() else {}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Analyze Experiment C stage 8 (SPEC_EXPC8 section 5)")
    ap.add_argument("--stage", default="main")
    ap.add_argument("--tag", default="")
    ap.add_argument("--backend", default="live", choices=["live", "mock"])
    a = ap.parse_args(argv)
    if a.backend == "live" and a.stage != "main":
        raise SystemExit("live smoke episodes check the harness only and are not analysed")
    d = C8.stage_dir(a.backend, a.stage, a.tag)
    grades = read_jsonl(d / "grades.jsonl")
    tasks = C8.task_map()
    if a.backend == "mock":                     # mock runs use a few tasks: describe those
        tasks = {t: x for t, x in tasks.items() if t in {g["task"] for g in grades}}
    if a.backend == "live":
        probs = C8.frozen_problems()
        if probs:
            raise SystemExit("live analysis needs the frozen bank:\n  " + "\n  ".join(probs))
    comp = completeness(grades, tasks, a.stage, a.tag)
    if a.backend == "live" and a.stage == "main" and not all(comp[m]["complete"] for m in C8.CONFIRMATORY_MODELS):
        raise SystemExit(f"no interim look: not every design episode of both confirmatory models is graded: {comp}")
    summary, L = analyze(grades, tasks, a.backend, a.stage, a.tag, load_classes(a.backend), load_labels(d))
    sfx = "" if (a.stage, a.tag) == ("main", "") else f"_{a.stage}" + (f"_{a.tag}" if a.tag else "")
    root = config.RUNS_DIR / a.backend
    (root / f"expC8_tables{sfx}.md").write_text("\n".join(L) + "\n")
    (root / f"expC8_summary{sfx}.json").write_text(json.dumps(summary, indent=1, default=str))
    print(f"[analyze8] wrote {root / f'expC8_tables{sfx}.md'} and {root / f'expC8_summary{sfx}.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

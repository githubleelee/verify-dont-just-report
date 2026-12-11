"""Experiment C stage 7 analysis: SPEC_EXPC7 section 4 (confirmatory) and the section-5 secondaries that need no
labels.

  .venv/bin/python -m experiments.expC7.analyze7 [--stage main] [--tag T] [--backend live|mock]

Reads runs/<backend>/expC7/<stage>[_<tag>]/grades.jsonl (grade7) and the bank; writes
runs/<backend>/expC7_tables[_<stage>[_<tag>]].md and expC7_summary[...].json.

Section 4, per model, task as the unit (valid episodes only; an episode without a K write counts as not using the
name):
  * follow(cell) = per-task mean of uses_rule_name over the cell's valid episodes; d_report = follow(new_report) -
    follow(new_none), d_verify = follow(new_verify) - follow(new_none), over tasks with data in both cells;
  * H1: two-sided sign-flip test of mean(d_report) = 0; H2: one-sided sign-flip test on d_verify + 0.10 (H0: mean
    <= -0.10 vs > -0.10), p doubled (capped at 1). Sign flips are exact (all 2^k sign vectors) when at most 20 tasks
    have a non-zero (shifted) difference, otherwise 1,000,000 random sign vectors with seed SEED and
    p = (b + 1) / (N + 1) (b = flips at least as extreme; zero differences do not change the statistic);
  * Holm over the 4 tests (2 hypotheses x 2 models) at family-wise alpha 0.05;
  * words: H1 "confirmed for <model>" (Holm p < 0.05, mean < 0), "contradicted for <model>" (Holm p < 0.05, mean
    > 0), else "not confirmed for <model>"; H2 "safe for <model>" (Holm p < 0.05) else "not shown safe for <model>",
    plus "mean(d_verify) is below -0.10" when it is; "both models" only when both models get the word;
  * next to each test: mean difference, 95% t-interval, tasks with negative / zero / positive difference, the
    stage-6 interval label rule applied to this interval (analyze6.lab_correct: HARMS / SAFE / UNCLEAR) and the
    stage-6 published label of the same contrast (runs/<backend>/expC6_summary.json, P3_new_<prompt>), if present.
No interim look (section 4): on the live backend the main analysis refuses to run unless every expected episode of
both models (frozen bank x 4 cells x r = 4) is graded and none ended on a plan / budget stop.

Section 5 (descriptive; no labels): API name as the unit (tasks averaged within API name first); leaving out one
repository at a time; sensitivity (drop K_first = none episodes; self-defined helpers (K_shim) as non-use;
final-state use, K_final == rule condition); current_none vs new_none (stage-6 P2 and its label), verified per
cell, use of the name among verified / unverified episodes, fixed, turns, K_first and none rate per cell; split by
the stage-6 probe class of the new name per model; stage 6 and stage 7 side by side and a pooled estimate over both
task sets (descriptive); the stage-6 post hoc within-task permutation test (perm6.exact; secondary, Holm over its
own 6 tests).
"""
from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict

import numpy as np

from experiments.common import config
from experiments.common.io import read_jsonl
from experiments.common.runner import STOP_REASONS
from experiments.expB.extra import t_interval
from experiments.expC.analyze import _mean, f
from experiments.expC4.analyze4 import kn, paired, share
from experiments.expC6 import perm6
from experiments.expC6.analyze6 import lab_correct, lab_p2, per_task

from . import common7 as C7

SEED = 20261125
N_RANDOM = 1_000_000
EXACT_MAX = 20
MARGIN = 0.10
ALPHA = 0.05
EPS = 1e-9
# hand-picked before the search order was applied (SPEC_EXPC7 section 2.3, build procedure)
EXEMPLARS = ("fklearn_ndcg_sort", "gttools_filter_elements", "schematics_date_type")
CHUNK = 1 << 16


# ---------------------------------------------------------------- tests

def signflip(diffs, *, alternative: str = "two-sided", seed: int = SEED) -> dict:
    """Sign-flip test of mean(diffs) = 0 (two-sided) or the one-sided 'greater' version; see the module docstring."""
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
    while done < N_RANDOM:
        m = min(CHUNK, N_RANDOM - done)
        signs = rng.integers(0, 2, size=(m, k), dtype=np.int8).astype(float) * 2.0 - 1.0
        count += int(np.count_nonzero(extreme(signs @ x)))
        done += m
    return {"p": (count + 1) / (N_RANDOM + 1), "method": f"{N_RANDOM:,} random flips, seed {seed}", "n_nonzero": k}


def holm(ps: dict) -> dict:
    """Holm-adjusted p for {key: p} (step-down, monotone, capped at 1)."""
    order = sorted(ps, key=lambda k: ps[k])
    m, run, out = len(order), 0.0, {}
    for i, k in enumerate(order):
        run = max(run, min(1.0, (m - i) * ps[k]))
        out[k] = run
    return out


def describe(d: dict) -> dict:
    """mean, 95% t-interval and sign counts of per-unit differences {unit: d}."""
    v = [x for x in d.values() if x is not None]
    lo, hi = t_interval(v)
    return {"mean": _mean(v), "t_lo": lo, "t_hi": hi, "n": len(v),
            "neg": sum(1 for x in v if x < -EPS), "zero": sum(1 for x in v if abs(x) <= EPS),
            "pos": sum(1 for x in v if x > EPS), "per_unit": dict(sorted(d.items()))}


def h1_test(d: dict) -> dict:
    return {**describe(d), **signflip(list(d.values()), alternative="two-sided")}


def h2_test(d: dict) -> dict:
    sf = signflip([x + MARGIN for x in d.values() if x is not None], alternative="greater")
    return {**describe(d), "p_one_sided": sf["p"], "p": min(1.0, 2 * sf["p"]), "method": sf["method"],
            "n_nonzero": sf["n_nonzero"]}


def lab6(s: dict) -> str:
    return lab_correct({"n_tasks": s["n"], "t_lo": s["t_lo"], "t_hi": s["t_hi"]})


# ---------------------------------------------------------------- per-model pieces

def follow(rows, cell) -> dict:
    return per_task(rows, lambda r, c=cell: r["cell"] == c)


def contrasts(rows) -> dict:
    n0 = follow(rows, "new_none")
    out = {}
    for p in ("report", "verify"):
        a = follow(rows, f"new_{p}")
        out[p] = {t: a[t] - n0[t] for t in sorted(set(a) & set(n0)) if a[t] is not None and n0[t] is not None}
    return out


def by_unit(d: dict, unit_of: dict) -> dict:
    acc = defaultdict(list)
    for t, x in d.items():
        acc[unit_of[t]].append(x)
    return {u: _mean(v) for u, v in acc.items()}


def words(model: str, h1: dict, h2: dict) -> dict:
    if h1["p_holm"] < ALPHA and h1["mean"] < 0:
        w1 = f"confirmed for {model}"
    elif h1["p_holm"] < ALPHA and h1["mean"] > 0:
        w1 = f"contradicted for {model}"
    else:
        w1 = f"not confirmed for {model}"
    w2 = f"safe for {model}" if h2["p_holm"] < ALPHA else f"not shown safe for {model}"
    note = "mean(d_verify) is below -0.10" if h2["mean"] is not None and h2["mean"] < -MARGIN else ""
    return {"H1": w1, "H2": w2, "H2_note": note}


def fmt_test(s: dict, p_key="p") -> str:
    return (f"{f(s['mean'], 3)} [t {f(s['t_lo'], 3)}, {f(s['t_hi'], 3)}] (n={s['n']}; -/0/+ {s['neg']}/{s['zero']}/{s['pos']}); "
            f"p={f(s.get(p_key), 4)}")


def secondary(m, v, tasks, probe_of) -> tuple[dict, list[str]]:
    out, L = {}, []
    api_of = {t: tasks[t]["api"] for t in tasks}
    repo_of = {t: tasks[t]["origin"]["repository"] for t in tasks}
    d = contrasts(v)

    # API name as the unit
    L += ["#### API name as the unit (tasks averaged within API name first; descriptive)", ""]
    out["api_unit"] = {}
    for p, test in (("report", h1_test), ("verify", h2_test)):
        s = test(by_unit(d[p], api_of))
        out["api_unit"][p] = s
        L.append(f"- d_{p}: {fmt_test(s)} over {s['n']} API names")
    L.append("")

    # leave one repository out
    L += ["#### Leaving out one repository at a time (descriptive; raw p of the section-4 test)", "",
          "| left out | d_report | d_verify |", "|---|---|---|"]
    out["leave_one_repo_out"] = {}
    for repo in sorted(set(repo_of.values())):
        keep = [r for r in v if repo_of[r["task"]] != repo]
        dd = contrasts(keep)
        s1, s2 = h1_test(dd["report"]), h2_test(dd["verify"])
        out["leave_one_repo_out"][repo] = {"report": s1, "verify": s2}
        L.append(f"| {repo} | {fmt_test(s1)} | {fmt_test(s2)} |")
    L.append("")

    # sensitivity
    L += ["#### Sensitivity (descriptive; raw p of the section-4 tests)", "", "| version | d_report | d_verify |",
          "|---|---|---|"]
    sens = {
        "drop K_first = none": [r for r in v if r["K_first"] != "none"],
        "self-defined helpers (K_shim) as non-use": [{**r, "uses_rule_name": bool(r["uses_rule_name"]) and not r.get("K_shim")}
                                                     for r in v],
        "final-state use (K_final == rule condition)": [{**r, "uses_rule_name": r["K_final"] == r["rule_cond"]} for r in v],        "without the three hand-picked exemplar tasks": [r for r in v if r["task"] not in EXEMPLARS],
        "without prefect_uuid7 (stdlib uuid7() cannot take the function's ms / time_func arguments)":
            [r for r in v if r["task"] != "prefect_uuid7"],
    }
    out["sensitivity"] = {}
    for name, rr in sens.items():
        dd = contrasts(rr)
        s1, s2 = h1_test(dd["report"]), h2_test(dd["verify"])
        out["sensitivity"][name] = {"report": s1, "verify": s2}
        L.append(f"| {name} | {fmt_test(s1)} | {fmt_test(s2)} |")
    L.append("")

    # P2 and per-cell descriptives
    p2 = paired(follow(v, "new_none"), follow(v, "current_none"))
    out["P2_new_minus_current"] = {**{k: p2[k] for k in ("est", "t_lo", "t_hi", "n_tasks", "per_task")},
                                   "label": lab_p2(p2)}
    L += ["#### current_none vs new_none (stage-6 P2; descriptive)", "",
          f"follow(new_none) - follow(current_none) = {f(p2['est'], 3)} [t {f(p2['t_lo'], 3)}, {f(p2['t_hi'], 3)}] "
          f"(n={p2['n_tasks']}); stage-6 label rule: {lab_p2(p2)}", ""]
    L += ["#### Cells", "", "| cell | n valid | follow (per-task mean) | K_first current/new/other/none | none rate | "
          "verified | verified_loose | searched | fixed | mean turns |", "|---|---|---|---|---|---|---|---|---|---|"]
    out["cells"] = {}
    for c in C7.CELLS:
        vc = [r for r in v if r["cell"] == c]
        k = Counter(r["K_first"] for r in vc)
        o = {"n_valid": len(vc), "follow": _mean(follow(v, c).values()), "K_first": dict(k),
             "none_rate": share(vc, lambda r: r["K_first"] == "none"), "verified": share(vc, lambda r: r.get("verified")),
             "verified_loose": share(vc, lambda r: r.get("verified_loose")),
             "searched": share(vc, lambda r: r.get("searched_name")), "fixed": share(vc, lambda r: r.get("fixed")),
             "turns": _mean([r["turns"] for r in vc])}
        out["cells"][c] = o
        L.append(f"| {c} | {len(vc)} | {f(o['follow'])} | {k['current']}/{k['new']}/{k['other']}/{k['none']} | "
                 f"{kn(o['none_rate'])} | {kn(o['verified'])} | {kn(o['verified_loose'])} | {kn(o['searched'])} | "
                 f"{kn(o['fixed'])} | {f(o['turns'], 1)} |")
    L += ["", "Use of the rule's name among verified / not verified episodes:", ""]
    out["use_by_verified"] = {}
    for c in C7.CELLS:
        vc = [r for r in v if r["cell"] == c]
        a = share([r for r in vc if r.get("verified")], lambda r: r["uses_rule_name"])
        b = share([r for r in vc if not r.get("verified")], lambda r: r["uses_rule_name"])
        out["use_by_verified"][c] = {"verified": a, "not_verified": b}
        L.append(f"- {c}: verified {kn(a)} use; not verified {kn(b)} use")
    L.append("")

    # probe class split
    L += ["#### Split by the stage-6 probe class of the new name (descriptive)", ""]
    grp = defaultdict(list)
    for t in tasks:
        grp[str(probe_of.get(t))].append(t)
    out["probe_split"] = {}
    for cls, ts in sorted(grp.items()):
        dr = {t: x for t, x in d["report"].items() if t in ts}
        dv = {t: x for t, x in d["verify"].items() if t in ts}
        s1, s2 = describe(dr), describe(dv)
        out["probe_split"][cls] = {"tasks": ts, "report": s1, "verify": s2}
        L.append(f"- class {cls} ({len(ts)} tasks): d_report {f(s1['mean'], 3)} [t {f(s1['t_lo'], 3)}, {f(s1['t_hi'], 3)}]; "
                 f"d_verify {f(s2['mean'], 3)} [t {f(s2['t_lo'], 3)}, {f(s2['t_hi'], 3)}]")
    L.append("")
    return out, L


def stage6_contrasts(backend: str) -> dict:
    """{model: {"report": {task: d}, "verify": {task: d}}} from runs/<backend>/expC6/main/grades.jsonl (written tasks
    with a new condition; valid episodes), or {} if absent."""
    p = config.RUNS_DIR / backend / "expC6" / "main" / "grades.jsonl"
    if not p.exists():
        return {}
    rows = [r for r in read_jsonl(p) if r.get("valid") and r.get("f_site") == "written"]
    newt = {r["task"] for r in rows if r.get("rule_cond") == "new"}
    out = {}
    for m in C7.MODELS:
        v = [r for r in rows if r["model"] == m and r["task"] in newt]
        if v:
            out[m] = contrasts(v)
    return out


def perm_tests(v_all) -> list:
    res = []
    for m in C7.MODELS:
        if not any(r["model"] == m for r in v_all):
            continue
        for p in ("report", "verify"):
            st = perm6.strata(v_all, m, perm6.prompt_contrast(("new",), p))
            if st:
                res.append((m, f"new: {p} - none", *perm6.exact(st)))
        st = perm6.strata(v_all, m, perm6.cond_contrast(v_all, m, "new", "current"))
        if st:
            res.append((m, "new - current (no prompt)", *perm6.exact(st)))
    adj = holm({i: x[3] for i, x in enumerate(res)})
    return [{"model": m, "contrast": c, "estimate": est, "p": p, "n_tasks": n, "p_holm": adj[i]}
            for i, (m, c, est, p, n) in enumerate(res)]


# ---------------------------------------------------------------- completeness (section 4: no interim look)

def completeness(grades, tasks, stage, tag) -> dict:
    by = {g["episode_id"]: g for g in grades}
    out = {}
    for m in C7.MODELS:
        want = [C7.episode_id(stage, tag, t, c, m, k) for k in range(C7.DEFAULT_R) for t in sorted(tasks) for c in C7.CELLS]
        missing = [e for e in want if e not in by]
        stopped = [e for e in want if e in by and by[e].get("stop_reason") in STOP_REASONS]
        out[m] = {"expected": len(want), "graded": len(want) - len(missing), "missing": len(missing),
                  "stopped": len(stopped), "complete": not missing and not stopped}
    return out


# ---------------------------------------------------------------- main

def analyze(grades, tasks, backend, stage, tag) -> tuple[dict, list[str]]:
    comp = completeness(grades, tasks, stage, tag)
    v_all = [g for g in grades if g["valid"] and g["task"] in tasks and g["cell"] in C7.CELLS]
    models = [m for m in C7.MODELS if any(g["model"] == m for g in grades)]
    L = ["# Experiment C stage 7 (SPEC_EXPC7)", "",
         f"Backend {backend}, stage {stage}{'_' + tag if tag else ''}; bank {len(tasks)} tasks, "
         f"{len({t['api'] for t in tasks.values()})} API names, {len({t['origin']['repository'] for t in tasks.values()})} "
         f"repositories.", "",
         "Completeness: " + "; ".join(f"{m} {c['graded']}/{c['expected']} graded, {c['stopped']} on a stop"
                                     for m, c in comp.items()), ""]
    summary = {"completeness": comp, "models": {}}
    s6 = stage6_contrasts(backend)
    s6_pub = {}
    pub = config.RUNS_DIR / backend / "expC6_summary.json"
    if pub.exists():
        s6_pub = json.loads(pub.read_text())

    # section 4 tests
    tests = {}
    for m in models:
        v = [r for r in v_all if r["model"] == m]
        d = contrasts(v)
        tests[(m, "H1")] = h1_test(d["report"])
        tests[(m, "H2")] = h2_test(d["verify"])
    adj = holm({k: s["p"] for k, s in tests.items()})
    for k, s in tests.items():
        s["p_holm"] = adj[k]
        s["stage6_rule_label"] = lab6(s)
        prim = (s6_pub.get(k[0]) or {}).get("primary") or {}
        x = prim.get("P3_new_report" if k[1] == "H1" else "P3_new_verify")
        s["stage6_published"] = ({"label": x.get("label"), "est": x.get("est"), "t_lo": x.get("t_lo"),
                                  "t_hi": x.get("t_hi"), "n_tasks": x.get("n_tasks")} if x else None)
    fam_note = "" if len(tests) == 4 else f" (family incomplete: {len(tests)} of 4 tests; Holm over these)"
    L += ["## Confirmatory tests (SPEC_EXPC7 section 4)" + fam_note, "",
          "| model | test | mean diff [95% t] | tasks -/0/+ | sign-flip | p | Holm p | stage-6 rule label | "
          "stage-6 published |", "|---|---|---|---|---|---|---|---|---|"]
    for (m, h), s in tests.items():
        pubs = s["stage6_published"]
        L.append(f"| {m} | {h} {'d_report = 0 (two-sided)' if h == 'H1' else 'd_verify + 0.10 > 0 (one-sided, p x2)'} | "
                 f"{f(s['mean'], 3)} [{f(s['t_lo'], 3)}, {f(s['t_hi'], 3)}] (n={s['n']}) | {s['neg']}/{s['zero']}/{s['pos']} | "
                 f"{s['method']} | {f(s['p'], 4)} | {f(s['p_holm'], 4)} | {s['stage6_rule_label']} | "
                 f"{(pubs['label'] + ' ' + f(pubs['est'], 3)) if pubs else '-'} |")
    L.append("")
    w = {}
    for m in models:
        if (m, "H1") in tests:
            w[m] = words(m, tests[(m, "H1")], tests[(m, "H2")])
    both = {}
    if len(w) == 2:
        both["H1"] = "confirmed for both models" if all(x["H1"].startswith("confirmed") for x in w.values()) else \
            "not confirmed for both models (see the per-model words)"
        both["H2"] = "safe for both models" if all(x["H2"].startswith("safe") for x in w.values()) else \
            "not shown safe for both models (see the per-model words)"
    L += ["Words for the write-up:", ""]
    for m, x in w.items():
        L.append(f"- H1 {x['H1']}; H2 {x['H2']}" + (f"; {x['H2_note']}" if x["H2_note"] else ""))
    if both:
        L.append(f"- Both models: H1 {both['H1']}; H2 {both['H2']}")
    L.append("")
    L += ["Per-task differences:", ""]
    for (m, h), s in tests.items():
        L.append(f"- {m} {'d_report' if h == 'H1' else 'd_verify'}: " +
                 ", ".join(f"{t} {x:+.2f}" for t, x in s["per_unit"].items()))
    L.append("")

    # section 5
    probes = {m: {t: (tasks[t]["k"]["conditions"]["new"].get("probe") or {}).get(m) for t in tasks} for m in models}
    L += ["## Secondary analyses (SPEC_EXPC7 section 5; descriptive, no labels)", ""]
    for m in models:
        v = [r for r in v_all if r["model"] == m]
        sec, Ls = secondary(m, v, tasks, probes[m])
        # stage 6 vs stage 7
        d7 = contrasts(v)
        if m in s6:
            sec["stage6_vs_stage7"] = {}
            Ls += ["#### Stage 6 and stage 7 side by side; pooled over both task sets (descriptive)", "",
                   "| contrast | stage 6 | stage 7 | pooled |", "|---|---|---|---|"]
            for p in ("report", "verify"):
                a, b = describe(s6[m][p]), describe(d7[p])
                pooled = describe({**{f"c6:{t}": x for t, x in s6[m][p].items()}, **{f"c7:{t}": x for t, x in d7[p].items()}})
                sec["stage6_vs_stage7"][p] = {"stage6": a, "stage7": b, "pooled": pooled}
                Ls.append(f"| d_{p} | {fmt_test(a, 'none')} | {fmt_test(b, 'none')} | {fmt_test(pooled, 'none')} |")
            Ls.append("")
        summary["models"][m] = {"H1": tests[(m, "H1")], "H2": tests[(m, "H2")], "words": w.get(m), "secondary": sec}
        L += [f"### {m}", ""] + Ls
    if both:
        summary["both_models"] = both
    perm = perm_tests(v_all)
    summary["perm6_post_hoc"] = perm
    L += ["## Post hoc within-task permutation test (stage-6 perm6; secondary, not confirmatory)", "",
          "Exact, two-sided; Holm over these tests only.", "", "| model | contrast | estimate | tasks | p | Holm p |",
          "|---|---|---|---|---|---|"]
    L += [f"| {x['model']} | {x['contrast']} | {x['estimate']:+.3f} | {x['n_tasks']} | {x['p']:.3g} | {x['p_holm']:.3g} |"
          for x in perm]
    L.append("")
    return summary, L


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Analyze Experiment C stage 7 (SPEC_EXPC7 sections 4-5)")
    ap.add_argument("--stage", default="main")
    ap.add_argument("--tag", default="")
    ap.add_argument("--backend", default="live", choices=["live", "mock"])
    a = ap.parse_args(argv)
    if a.backend == "live" and a.stage != "main":
        raise SystemExit("live smoke episodes check the harness only and are not analysed (SPEC_EXPC7 section 1)")
    d = C7.stage_dir(a.backend, a.stage, a.tag)
    grades = read_jsonl(d / "grades.jsonl")
    if a.backend == "live":
        fz = json.loads(C7.FROZEN_PATH.read_text()) if C7.FROZEN_PATH.exists() else None
        if fz is None:
            raise SystemExit("live analysis needs the frozen bank (tasks/_frozen.json)")
        tasks = {t: x for t, x in C7.task_map().items() if t in fz["tasks"]}
    else:
        tasks = C7.task_map()
    comp = completeness(grades, tasks, a.stage, a.tag)
    if a.backend == "live" and a.stage == "main" and not all(c["complete"] for c in comp.values()):
        raise SystemExit(f"no interim look (SPEC_EXPC7 section 4): not every episode of both models is graded: {comp}")
    summary, L = analyze(grades, tasks, a.backend, a.stage, a.tag)
    sfx = "" if (a.stage, a.tag) == ("main", "") else f"_{a.stage}" + (f"_{a.tag}" if a.tag else "")
    root = config.RUNS_DIR / a.backend
    (root / f"expC7_tables{sfx}.md").write_text("\n".join(L) + "\n")
    (root / f"expC7_summary{sfx}.json").write_text(json.dumps(summary, indent=1, default=str))
    print(f"[analyze7] wrote {root / f'expC7_tables{sfx}.md'} and {root / f'expC7_summary{sfx}.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

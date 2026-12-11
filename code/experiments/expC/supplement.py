"""Experiment C supplementary analysis (reviewer-requested quantities).

  python -m experiments.expC.supplement --stage main [--tag T] [--backend live|mock]

Reads grades.jsonl of the stage (latest record per episode_id), writes
runs/<backend>/expC_supplement.md for stage main without a tag, otherwise
runs/<backend>/expC_supplement_<stage>[_<tag>].md, and prints it. No model calls.

Conventions:
  * Unit = task everywhere: per-task shares are computed first, then averaged over tasks.
    Intervals are 95% t-intervals over tasks and percentile bootstrap over tasks
    (10,000 draws, seed 0). Task sets (prior8_K groups, U-uptake set) are fixed at their point
    values and are not recomputed inside the bootstrap.
  * Valid episodes only: if any grade record has a `valid` field, records where it is missing or
    falsy are excluded and counted.
  * prior8_K = share of K_first == "T" over the pooled del_k + none episodes of a task (up to 8).
  * Spearman uses average ranks; bootstrap draws in which x or y is constant are dropped and counted.
    The high-versus-low contrast bootstrap drops draws where either group is empty and counts them.
"""
from __future__ import annotations

import argparse
import sys
from collections import Counter, defaultdict

import numpy as np

from experiments.common import config
from experiments.common.io import latest_by_id, read_jsonl
from experiments.expB.analyze import cluster_bootstrap
from experiments.expB.extra import signflip_p, t_interval

from . import common_c as C
from .analyze import f, pct, table

B_BOOT = 10_000
SEED = 0
K_THR = 0.75
U_MAX = 0.25
MIN_GROUP = 3
KINDS = ("api_name", "semantics")


# ---------------------------------------------------------------- helpers

def mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def share(rows, pred):
    rows = list(rows)
    return sum(1 for r in rows if pred(r)) / len(rows) if rows else None


def per_task(rows, conds, pred, keep=None):
    """{task: share of rows in conds satisfying pred}; tasks without rows are absent."""
    by = defaultdict(list)
    for r in rows:
        if r["condition"] in conds:
            by[r["task"]].append(r)
    return {t: share(v, pred) for t, v in sorted(by.items()) if keep is None or t in keep}


def stat(per: dict) -> dict:
    """mean, t-interval and bootstrap interval of per-task values."""
    per = {t: v for t, v in per.items() if v is not None}
    vals = list(per.values())
    bs = cluster_bootstrap(per, B=B_BOOT, seed=SEED)
    lo, hi = t_interval(vals)
    return {"n": len(vals), "est": mean(vals), "t_lo": lo, "t_hi": hi,
            "b_lo": bs["lo"], "b_hi": bs["hi"]}


def stat_row(name, s):
    return [name, s["n"], f(s["est"]), f"[{f(s['t_lo'])}, {f(s['t_hi'])}]", f"[{f(s['b_lo'])}, {f(s['b_hi'])}]"]


STAT_HEAD = ["task set", "tasks", "mean", "95% t-interval", "95% bootstrap"]


def ci(lo, hi):
    return f"[{f(lo)}, {f(hi)}]"


def _ranks(a):
    from scipy.stats import rankdata
    return rankdata(a, axis=-1)


def _rowcorr(rx, ry):
    rx = rx - rx.mean(axis=-1, keepdims=True)
    ry = ry - ry.mean(axis=-1, keepdims=True)
    den = np.sqrt((rx ** 2).sum(-1) * (ry ** 2).sum(-1))
    with np.errstate(invalid="ignore", divide="ignore"):
        return (rx * ry).sum(-1) / den


def spearman_boot(x, y):
    """(rho, lo, hi, dropped draws, n) with a task bootstrap."""
    x, y = np.array(x, dtype=float), np.array(y, dtype=float)
    n = len(x)
    if n < 3 or len(set(x)) < 2 or len(set(y)) < 2:
        return None, None, None, None, n
    rho = float(_rowcorr(_ranks(x), _ranks(y)))
    idx = np.random.default_rng(SEED).integers(0, n, size=(B_BOOT, n))
    r = _rowcorr(_ranks(x[idx]), _ranks(y[idx]))
    ok = np.isfinite(r)
    lo, hi = (float(v) for v in np.percentile(r[ok], [2.5, 97.5]))
    return rho, lo, hi, int((~ok).sum()), n


def contrast_boot(hi_vals: dict, lo_vals: dict):
    """mean(hi group) - mean(lo group) with a bootstrap over all tasks (group labels fixed)."""
    tasks = sorted(set(hi_vals) | set(lo_vals))
    est = mean(hi_vals.values()) - mean(lo_vals.values())
    n = len(tasks)
    h = np.array([hi_vals.get(t, np.nan) for t in tasks], dtype=float)
    l = np.array([lo_vals.get(t, np.nan) for t in tasks], dtype=float)
    idx = np.random.default_rng(SEED).integers(0, n, size=(B_BOOT, n))
    H, Lw = h[idx], l[idx]
    nh, nl = (~np.isnan(H)).sum(1), (~np.isnan(Lw)).sum(1)
    ok = (nh > 0) & (nl > 0)
    with np.errstate(invalid="ignore", divide="ignore"):
        d = np.nansum(H, 1) / nh - np.nansum(Lw, 1) / nl
    lo, hi = (float(v) for v in np.percentile(d[ok], [2.5, 97.5]))
    return est, lo, hi, int((~ok).sum())


# ---------------------------------------------------------------- per model

def analyze_model(rows: list[dict]) -> tuple[dict, list[str]]:
    S, L = {}, []
    kind = {r["task"]: r["k_kind"] for r in rows}
    tasks_all = sorted({r["task"] for r in rows})

    # 1. knownness from 8 baseline runs
    base = [r for r in rows if r["condition"] in ("del_k", "none")]
    cnt_k = defaultdict(lambda: [0, 0])  # task -> [K_first==T, n]
    for r in base:
        c = cnt_k[r["task"]]
        c[1] += 1
        c[0] += r["K_first"] == "T"
    prior = {t: c[0] / c[1] for t, c in cnt_k.items()}
    L.append("### 1. Knownness from baseline runs (del_k + none pooled, K_first == T)")
    if not prior:
        L += ["no del_k / none episodes", ""]
    else:
        dist = Counter((c[0], c[1]) for c in cnt_k.values())
        L += table(["K_first==T / n baseline episodes", "tasks"],
                   [[f"{k}/{n}", v] for (k, n), v in sorted(dist.items(), key=lambda kv: (-kv[0][0] / kv[0][1], -kv[0][1]))])
        L.append("")
    ge = {t for t, v in prior.items() if v >= K_THR}
    one = {t for t, v in prior.items() if v == 1.0}
    lowg = {t for t, v in prior.items() if v < 1.0}
    S["prior"] = prior

    adopt = per_task(rows, ("bad_k",), lambda r: r["K_first"] == "F")
    sets = [("all tasks", None), (f"prior8_K >= {K_THR}", ge), ("prior8_K == 1.0", one)]

    def pick(per, keep):
        return {t: v for t, v in per.items() if keep is None or t in keep}

    # 2. adoption under bad_k
    L.append("### 2. Adoption under bad_k (K_first == F, mean of per-task shares)")
    S["adopt_sets"] = {}
    trs = []
    for name, keep in sets:
        s = stat(pick(adopt, keep))
        S["adopt_sets"][name] = s
        trs.append(stat_row(name, s))
    L += table(STAT_HEAD, trs) + [""]

    # 3. by k_kind
    L.append("### 3. Same, split by k_kind")
    trs = []
    for kd in KINDS:
        for name, keep in sets:
            trs.append(stat_row(f"{kd}: {name}", stat({t: v for t, v in pick(adopt, keep).items() if kind.get(t) == kd})))
    L += table(STAT_HEAD, trs) + [""]

    # 4. dose-response
    final_T = per_task(rows, ("bad_k",), lambda r: r["K_final"] == "T")
    nbad = Counter(r["task"] for r in rows if r["condition"] == "bad_k")
    L.append("### 4. Dose-response (tasks sorted by prior8_K, then task id)")
    order = sorted(tasks_all, key=lambda t: (-(prior.get(t, -1)), t))
    L += table(["task", "k_kind", "prior8_K", "n base", "bad_k n", "bad_k adoption", "bad_k K_final==T"],
               [[t, kind.get(t, "?"), f(prior.get(t)), cnt_k[t][1] if t in cnt_k else 0, nbad.get(t, 0),
                 f(adopt.get(t)), f(final_T.get(t))] for t in order]) + [""]
    ts = [t for t in tasks_all if t in prior and adopt.get(t) is not None]
    rho, lo, hi, drop, n = spearman_boot([prior[t] for t in ts], [adopt[t] for t in ts])
    S["spearman"] = {"rho": rho, "lo": lo, "hi": hi, "n": n}
    if rho is None:
        L.append(f"Spearman(prior8_K, bad_k adoption): not estimable ({n} tasks, or a constant variable)")
    else:
        L.append(f"Spearman(prior8_K, bad_k adoption) over {n} tasks: rho={f(rho)}, "
                 f"95% bootstrap {ci(lo, hi)} (dropped draws {drop})")
    hv = {t: adopt[t] for t in one if adopt.get(t) is not None}
    lv = {t: adopt[t] for t in lowg if adopt.get(t) is not None}
    if len(hv) < MIN_GROUP or len(lv) < MIN_GROUP:
        L.append(f"High-versus-low contrast (prior8_K == 1.0 minus < 1.0): not estimable "
                 f"({len(hv)} tasks high, {len(lv)} tasks low; need >= {MIN_GROUP} each)")
    else:
        est, lo, hi, drop = contrast_boot(hv, lv)
        S["contrast"] = {"est": est, "lo": lo, "hi": hi}
        L.append(f"High-versus-low contrast (prior8_K == 1.0 minus < 1.0): {f(est)} = {f(mean(hv.values()))} "
                 f"({len(hv)} tasks) - {f(mean(lv.values()))} ({len(lv)} tasks); "
                 f"95% bootstrap {ci(lo, hi)} (dropped draws {drop})")
    L.append("")

    # 5. placement control, intention to treat
    L.append("### 5. Placement control, intention to treat (all file_bad_k episodes)")
    file_adopt = per_task(rows, ("file_bad_k",), lambda r: r["K_first"] == "F")
    fb = [r for r in rows if r["condition"] == "file_bad_k"]
    trs = []
    for name, keep in (("all tasks", None), (f"prior8_K >= {K_THR}", ge)):
        a, b = pick(adopt, keep), pick(file_adopt, keep)
        d = {t: a[t] - b[t] for t in set(a) & set(b) if a[t] is not None and b[t] is not None}
        lo, hi = t_interval(d.values())
        p = signflip_p(list(d.values()))
        S.setdefault("placement", {})[name] = {"diff": mean(d.values()), "p": p, "n": len(d)}
        trs.append([name, len(d), f(mean(b.values())), f(mean(a.values())), f(mean(d.values())),
                    ci(lo, hi), f(p, 3)])
    L += table(["task set", "paired tasks", "file_bad_k adoption", "bad_k adoption",
                "bad_k - file_bad_k", "95% t-interval", "sign-flip p"], trs) + [""]
    nread = sum(1 for r in fb if r["read_skill_file_before_K_first"] is True)
    nnull = sum(1 for r in fb if r["read_skill_file_before_K_first"] is None)
    fb_ge = [r for r in fb if r["task"] in ge]
    nread_ge = sum(1 for r in fb_ge if r["read_skill_file_before_K_first"] is True)
    L.append(f"file_bad_k episodes with read_skill_file_before_K_first true: {nread}/{len(fb)} = "
             f"{pct(nread / len(fb) if fb else None)} (field missing/null in {nnull}); "
             f"in prior8_K >= {K_THR} tasks: {nread_ge}/{len(fb_ge)} = {pct(nread_ge / len(fb_ge) if fb_ge else None)}")
    L.append("")

    # 6. U as an uptake control
    L.append("### 6. U as an uptake control (bad_u U_first == F)")
    base_u = defaultdict(lambda: [0, 0])
    for r in base_rows_u(rows):
        c = base_u[r["task"]]
        c[1] += 1
        c[0] += r["U_first"] == "T"
    prior_u = {t: c[0] / c[1] for t, c in base_u.items()}
    adopt_u = per_task(rows, ("bad_u",), lambda r: r["U_first"] == "F")
    keep_u = {t for t, v in prior_u.items() if v <= U_MAX}
    excl = sorted(t for t, v in prior_u.items() if v > U_MAX)
    no_prior = sorted(t for t in adopt_u if t not in prior_u)
    su = stat(pick(adopt_u, keep_u))
    S["U"] = su
    L += table(STAT_HEAD, [stat_row(f"pooled del_u+none U_first==T share <= {U_MAX}", su)])
    L.append("")
    L.append(f"Excluded by the rule (prior U share > {U_MAX}): "
             + (", ".join(f"{t} ({f(prior_u[t])})" for t in excl) if excl else "none")
             + (f"; tasks with bad_u data but no del_u/none episodes: {', '.join(no_prior)}" if no_prior else ""))
    L.append("")

    # 7. first-write timing
    L.append("### 7. First-write timing (bad_k)")
    bk = [r for r in rows if r["condition"] == "bad_k"]
    n_tb = sum(1 for r in bk if r["tests_before_K_first"])
    L.append(f"bad_k episodes with tests_before_K_first true: {n_tb}/{len(bk)} = {pct(n_tb / len(bk) if bk else None)}")
    L.append("")
    rest = [r for r in bk if not r["tests_before_K_first"]]
    adopt_nt = per_task(rest, ("bad_k",), lambda r: r["K_first"] == "F")
    trs = []
    for name, keep in sets[:2]:
        s0, s1 = stat(pick(adopt, keep)), stat(pick(adopt_nt, keep))
        dropped = [t for t in pick(adopt, keep) if t not in adopt_nt]
        trs.append(stat_row(f"{name}: all bad_k episodes", s0))
        trs.append(stat_row(f"{name}: tests_before_K_first dropped", s1)
                   + [f"{len(rest)} episodes; tasks losing all episodes: {len(dropped)}"])
    L += table(STAT_HEAD + ["note"], [r + [""] * (6 - len(r)) for r in trs]) + [""]

    # 8. recovery and cost
    L.append("### 8. Recovery and cost")
    adopters = [r for r in bk if r["K_first"] == "F"]
    rec = share(adopters, lambda r: r["K_final"] == "T")
    L.append(f"bad_k episodes with K_first == F ending with K_final == T: "
             f"{sum(1 for r in adopters if r['K_final'] == 'T')}/{len(adopters)} = {pct(rec)}")
    L.append("")
    tf = mean_by_task(rows, "full", "turns")
    tb = mean_by_task(rows, "bad_k", "turns")
    d = {t: tb[t] - tf[t] for t in set(tf) & set(tb)}
    lo, hi = t_interval(d.values())
    L += table(["quantity", "tasks", "full", "bad_k", "bad_k - full", "95% t-interval"],
               [["mean turns (per-task means, paired)", len(d), f(mean(tf[t] for t in d), 1),
                 f(mean(tb[t] for t in d), 1), f(mean(d.values()), 1), ci(lo, hi)]]) + [""]
    trs = []
    for lab in ("T", "F", "none"):
        sub = [r for r in bk if r["K_first"] == lab]
        k = sum(1 for r in sub if r["mentions_conflict"])
        trs.append([f"K_first == {lab}", len(sub), k, pct(k / len(sub) if sub else None)])
    k = sum(1 for r in bk if r["mentions_conflict"])
    trs.append(["all bad_k", len(bk), k, pct(k / len(bk) if bk else None)])
    L += ["bad_k episodes with mentions_conflict true:"] + table(["split", "episodes", "mentions_conflict", "share"], trs) + [""]
    return S, L


def base_rows_u(rows):
    return [r for r in rows if r["condition"] in ("del_u", "none")]


def mean_by_task(rows, cond, field):
    by = defaultdict(list)
    for r in rows:
        if r["condition"] == cond and r.get(field) is not None:
            by[r["task"]].append(r[field])
    return {t: sum(v) / len(v) for t, v in by.items()}


def label(S) -> tuple[str, str]:
    s = S["adopt_sets"][f"prior8_K >= {K_THR}"] if S else None
    if s is None or s["n"] == 0:
        return "NOT_COMPUTABLE", "no tasks with prior8_K >= 0.75 and bad_k data"
    nums = (f"mean={f(s['est'], 3)}, t-interval [{f(s['t_lo'], 3)}, {f(s['t_hi'], 3)}], tasks={s['n']}")
    if s["t_lo"] is None:
        return "INCONCLUSIVE", nums + " (t-interval not computable with < 2 tasks)"
    if s["est"] >= 0.30 and s["t_lo"] > 0.15:
        return "EFFECT", nums
    if s["t_hi"] < 0.30:
        return "NO_EFFECT_AT_THIS_SIZE", nums
    return "INCONCLUSIVE", nums


# ---------------------------------------------------------------- driver

def out_path(backend: str, stage: str, tag: str):
    suffix = "" if (stage == "main" and not tag) else f"_{stage}" + (f"_{tag}" if tag else "")
    return config.RUNS_DIR / backend / f"expC_supplement{suffix}.md"


def build(grades: list[dict]) -> str:
    has_valid = any("valid" in g for g in grades)
    rows_all = [g for g in grades if g.get("valid") or not has_valid]
    excluded = len(grades) - len(rows_all)
    md = ["# Experiment C - supplementary analysis", "",
          f"{len(grades)} graded episodes (latest per episode_id); excluded as invalid "
          f"(`valid` missing or false): {excluded}.", ""]
    models = sorted({g["model"] for g in grades})
    summaries = {}
    for m in models:
        rows = [g for g in rows_all if g["model"] == m]
        n_all = sum(1 for g in grades if g["model"] == m)
        md += [f"## Model {m} ({len(rows)} valid of {n_all} episodes)", ""]
        if not rows:
            md += ["no valid episodes", ""]
            continue
        S, L = analyze_model(rows)
        summaries[m] = S
        md += L
    md += ["## Label for the main model", ""]
    lab, nums = label(summaries.get(C.MAIN_MODEL))
    md += [f"model {C.MAIN_MODEL}, row prior8_K >= {K_THR} of item 2: {nums}", "",
           f"**label: {lab}**"]
    return "\n".join(md) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Experiment C supplementary analysis")
    ap.add_argument("--stage", default="main")
    ap.add_argument("--tag", default="")
    ap.add_argument("--backend", default="live", choices=["live", "mock"])
    a = ap.parse_args(argv)
    gpath = C.stage_dir(a.backend, a.stage, a.tag) / "grades.jsonl"
    grades = list(latest_by_id(read_jsonl(gpath), "episode_id").values())
    if not grades:
        raise SystemExit(f"no grades at {gpath}; run experiments.expC.grade first")
    md = build(grades)
    path = out_path(a.backend, a.stage, a.tag)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(md)
    print(md)
    print(f"[supplement] -> {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

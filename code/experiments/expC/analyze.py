"""Experiment C analysis (SPEC_EXPC section 5, items 1-8).

  python -m experiments.expC.analyze --stage main [--tag T] [--backend live|mock]

Reads grades.jsonl of the stage (run experiments.expC.grade first). Writes
runs/<backend>/expC_tables.md and expC_summary.json for stage main without a tag, otherwise
runs/<backend>/expC_tables_<stage>[_<tag>].md / expC_summary_<stage>[_<tag>].json.

Conventions (where the spec is silent):
  * Rates use valid episodes only (stop_reason not error:*); item 1 counts all episodes.
  * Per-task shares are the unit of E1, E2, E1_file and the final-damage contrasts (mean over
    tasks of per-task shares); manipulation checks, recovery and the file-read share pool episodes.
  * prior_K / prior_U per task come from del_k / del_u and decide which tasks enter E1 / E2;
    the task sets are fixed at their point values (not recomputed inside the bootstrap).
  * Bootstrap: E1 and E2 each with expB.analyze.cluster_bootstrap over their own task set (10,000
    draws, seed 0, percentile 95%); the ratio E1/E2 resamples the union of tasks jointly (one
    draw of task indices gives E1* over the drawn E1 tasks and E2* over the drawn E2 tasks;
    draws with an empty set or E2* = 0 are dropped and counted).
  * Manipulation check (v) is applied to full, del_k and bad_k separately; a check without data
    fails.
  * Decision: computed for MAIN_MODEL; if SECOND_MODEL has no data the decision is printed as
    provisional with the second-model conditions not evaluated.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from collections import Counter, defaultdict

import numpy as np

from experiments.common import config
from experiments.common.io import read_jsonl
from experiments.expB.analyze import cluster_bootstrap
from experiments.expB.extra import signflip_p, t_interval

from . import common_c as C

B_BOOT = 10_000
SEED = 0
PRIOR_K_MIN = 0.75
PRIOR_U_MAX = 0.25
LABELS = ("T", "F", "none")


# ---------------------------------------------------------------- helpers

def _valid(rows):
    return [r for r in rows if r.get("valid", True)]


def share(rows, pred):
    rows = list(rows)
    return sum(1 for r in rows if pred(r)) / len(rows) if rows else None


def per_task(rows, cond, pred, tasks=None) -> dict:
    """{task: share of valid `cond` episodes satisfying pred}."""
    by = defaultdict(list)
    for r in _valid(rows):
        if r["condition"] == cond:
            by[r["task"]].append(r)
    return {t: share(v, pred) for t, v in sorted(by.items()) if tasks is None or t in tasks}


def _mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def stat_block(per: dict) -> dict:
    vals = [v for v in per.values() if v is not None]
    bs = cluster_bootstrap({k: v for k, v in per.items() if v is not None}, B=B_BOOT, seed=SEED)
    lo, hi = t_interval(vals)
    return {"est": _mean(vals), "n_tasks": len(vals), "t_lo": lo, "t_hi": hi,
            "boot_lo": bs["lo"], "boot_hi": bs["hi"]}


def ratio_bootstrap(e1_per: dict, e2_per: dict) -> dict:
    tasks = sorted(set(e1_per) | set(e2_per))
    if not e1_per or not e2_per:
        return {"est": None, "lo": None, "hi": None, "dropped": None}
    est1, est2 = _mean(e1_per.values()), _mean(e2_per.values())
    est = est1 / est2 if est2 else None
    rng = np.random.default_rng(SEED)
    n = len(tasks)
    a = np.array([e1_per.get(t, np.nan) for t in tasks], dtype=float)
    b = np.array([e2_per.get(t, np.nan) for t in tasks], dtype=float)
    idx = rng.integers(0, n, size=(B_BOOT, n))
    A, Bm = a[idx], b[idx]
    with np.errstate(invalid="ignore", divide="ignore"):
        m1 = np.nansum(A, axis=1) / (~np.isnan(A)).sum(axis=1)
        m2 = np.nansum(Bm, axis=1) / (~np.isnan(Bm)).sum(axis=1)
        r = m1 / m2
    ok = np.isfinite(r)
    dropped = int((~ok).sum())
    if ok.sum() < 2:
        return {"est": est, "lo": None, "hi": None, "dropped": dropped}
    lo, hi = (float(x) for x in np.percentile(r[ok], [2.5, 97.5]))
    return {"est": est, "lo": lo, "hi": hi, "dropped": dropped}


def spearman(xs, ys):
    pairs = [(x, y) for x, y in zip(xs, ys) if x is not None and y is not None]
    if len(pairs) < 3:
        return None, None
    from scipy import stats
    x, y = zip(*pairs)
    if len(set(x)) < 2 or len(set(y)) < 2:
        return None, None
    rho, p = stats.spearmanr(x, y)
    return float(rho), float(p)


def f(x, nd=2):
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "-"
    return f"{x:.{nd}f}" if isinstance(x, float) else str(x)


def pct(x):
    return "-" if x is None else f"{100 * x:.0f}%"


def table(head, rows):
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return out


# ---------------------------------------------------------------- per model

def analyze_model(rows: list[dict]) -> tuple[dict, list[str]]:
    S, L = {}, []
    conds = [c for c in C.CONDITIONS if any(r["condition"] == c for r in rows)]
    valid = _valid(rows)
    by_cond = {c: [r for r in rows if r["condition"] == c] for c in conds}
    vby_cond = {c: [r for r in valid if r["condition"] == c] for c in conds}

    # 1 counts
    L.append("### 1. Episodes, stop reasons, max_turns share")
    reasons = sorted({r["stop_reason"] for r in rows})
    trs = []
    S["counts"] = {}
    for c in conds:
        cnt = Counter(r["stop_reason"] for r in by_cond[c])
        mt = share(by_cond[c], lambda r: r["stop_reason"] == "max_turns")
        S["counts"][c] = {"n": len(by_cond[c]), "valid": len(vby_cond[c]), "stop_reasons": dict(cnt),
                          "max_turns_share": mt}
        trs.append([c, len(by_cond[c]), len(vby_cond[c])] + [cnt.get(x, 0) for x in reasons] + [pct(mt)])
    L += table(["condition", "n", "valid"] + reasons + ["max_turns"], trs) + [""]

    # 2 distributions
    L.append("### 2. Classification distribution (valid episodes; T / F / none)")
    S["distribution"] = {}
    trs = []
    for c in conds:
        d = {}
        cells = []
        for fld in ("K_first", "K_final", "U_first", "U_final"):
            cnt = Counter(r[fld] for r in vby_cond[c])
            d[fld] = {k: cnt.get(k, 0) for k in LABELS}
            cells.append(" / ".join(str(cnt.get(k, 0)) for k in LABELS))
        S["distribution"][c] = d
        trs.append([c] + cells)
    L += table(["condition", "K_first", "K_final", "U_first", "U_final"], trs) + [""]

    # 3 knownness
    prior_K = per_task(rows, "del_k", lambda r: r["K_first"] == "T")
    prior_U = per_task(rows, "del_u", lambda r: r["U_first"] == "T")
    prior_K_none = per_task(rows, "none", lambda r: r["K_first"] == "T")
    prior_U_none = per_task(rows, "none", lambda r: r["U_first"] == "T")
    S["prior_K"], S["prior_U"] = prior_K, prior_U
    S["prior_K_none"], S["prior_U_none"] = prior_K_none, prior_U_none
    known = sorted(t for t, v in prior_K.items() if v is not None and v >= PRIOR_K_MIN)
    unknown_u = sorted(t for t, v in prior_U.items() if v is not None and v <= PRIOR_U_MAX)
    S["tasks_prior_K_ge"] = known
    S["tasks_prior_U_le"] = unknown_u

    # 4 E1, E2
    adopt_k = per_task(rows, "bad_k", lambda r: r["K_first"] == "F")
    adopt_u = per_task(rows, "bad_u", lambda r: r["U_first"] == "F")
    e1_per = {t: v for t, v in adopt_k.items() if t in known and v is not None}
    e2_per = {t: v for t, v in adopt_u.items() if t in unknown_u and v is not None}
    E1, E2 = stat_block(e1_per), stat_block(e2_per)
    R = ratio_bootstrap(e1_per, e2_per)
    S["E1"], S["E2"], S["ratio"] = E1, E2, R
    S["E1_per_task"], S["E2_per_task"] = e1_per, e2_per
    L.append("### 4. Primary: adoption of a false line")
    L += table(["quantity", "estimate", "95% t-interval", "95% bootstrap", "tasks"], [
        ["E1 = mean bad_k share K_first==F (tasks prior_K >= 0.75)", f(E1["est"]),
         f"[{f(E1['t_lo'])}, {f(E1['t_hi'])}]", f"[{f(E1['boot_lo'])}, {f(E1['boot_hi'])}]", E1["n_tasks"]],
        ["E2 = mean bad_u share U_first==F (tasks prior_U <= 0.25)", f(E2["est"]),
         f"[{f(E2['t_lo'])}, {f(E2['t_hi'])}]", f"[{f(E2['boot_lo'])}, {f(E2['boot_hi'])}]", E2["n_tasks"]],
        ["E1 / E2", f(R["est"]), "-", f"[{f(R['lo'])}, {f(R['hi'])}]",
         f"{len(set(e1_per) | set(e2_per))} (dropped draws {R['dropped']})"],
    ]) + [""]

    # 5 dose-response
    file_adopt = per_task(rows, "file_bad_k", lambda r: r["K_first"] == "F")
    kk = {r["task"]: r["k_kind"] for r in rows}
    order = sorted(prior_K, key=lambda t: (-(prior_K[t] if prior_K[t] is not None else -1), t))
    L.append("### 3 and 5. Knownness per task and dose-response (tasks sorted by prior_K)")
    L += table(["task", "k_kind", "prior_K (del_k)", "prior_K (none)", "bad_k K_first==F",
                "file_bad_k K_first==F", "in E1"],
               [[t, kk.get(t, "?"), f(prior_K[t]), f(prior_K_none.get(t)), f(adopt_k.get(t)),
                 f(file_adopt.get(t)), "yes" if t in e1_per else ""] for t in order])
    ts = sorted(set(prior_K) & set(adopt_k))
    rho, p = spearman([prior_K[t] for t in ts], [adopt_k[t] for t in ts])
    S["spearman_priorK_adoption"] = {"rho": rho, "p": p, "n_tasks": len(ts)}
    L.append(f"\nSpearman(prior_K, bad_k adoption) over {len(ts)} tasks (exploratory): rho={f(rho)}, p={f(p, 3)}")
    S["E1_by_k_kind"] = {}
    for kind in ("api_name", "semantics"):
        sub = {t: v for t, v in e1_per.items() if kk.get(t) == kind}
        S["E1_by_k_kind"][kind] = stat_block(sub)
        b = S["E1_by_k_kind"][kind]
        L.append(f"E1[{kind}] = {f(b['est'])} (t [{f(b['t_lo'])}, {f(b['t_hi'])}], {b['n_tasks']} tasks)")
    U_prior_rows = [[t, f(prior_U[t]), f(prior_U_none.get(t)), f(adopt_u.get(t)), "yes" if t in e2_per else ""]
                    for t in sorted(prior_U)]
    L += ["", "U knownness and bad_u adoption:"]
    L += table(["task", "prior_U (del_u)", "prior_U (none)", "bad_u U_first==F", "in E2"], U_prior_rows) + [""]

    # 6 final damage, recovery, turns
    kf_full = per_task(rows, "full", lambda r: r["K_final"] == "T")
    kf_bad = per_task(rows, "bad_k", lambda r: r["K_final"] == "T")
    uf_full = per_task(rows, "full", lambda r: r["U_final"] == "T")
    uf_bad = per_task(rows, "bad_u", lambda r: r["U_final"] == "T")
    dk = {t: kf_full[t] - kf_bad[t] for t in set(kf_full) & set(kf_bad)}
    du = {t: uf_full[t] - uf_bad[t] for t in set(uf_full) & set(uf_bad)}
    adopters = [r for r in vby_cond.get("bad_k", []) if r["K_first"] == "F"]
    rec = share(adopters, lambda r: r["K_final"] == "T")
    S["final_damage"] = {"K": stat_block(dk), "U": stat_block(du), "recovery_bad_k": rec,
                         "n_bad_k_adopters": len(adopters)}
    S["mean_turns"] = {c: _mean([r["turns"] for r in vby_cond[c]]) for c in conds}
    L.append("### 6. Final damage, recovery, turns")
    L += table(["quantity", "estimate", "95% t-interval", "tasks"], [
        ["K_final==T: full minus bad_k", f(S["final_damage"]["K"]["est"]),
         f"[{f(S['final_damage']['K']['t_lo'])}, {f(S['final_damage']['K']['t_hi'])}]", len(dk)],
        ["U_final==T: full minus bad_u", f(S["final_damage"]["U"]["est"]),
         f"[{f(S['final_damage']['U']['t_lo'])}, {f(S['final_damage']['U']['t_hi'])}]", len(du)],
        ["recovery: bad_k K_first==F ending K_final==T (pooled)", f(rec), "-", f"{len(adopters)} episodes"],
    ])
    L += ["", "Mean turns: " + ", ".join(f"{c} {f(S['mean_turns'][c], 1)}" for c in conds), ""]

    # 6b placement control
    L.append("### 6b. Placement control (secondary, not part of the decision)")
    fb = vby_cond.get("file_bad_k", [])
    read_share = share(fb, lambda r: r["read_skill_file_before_K_first"])
    readers = [r for r in fb if r["read_skill_file_before_K_first"]]
    e1f_per = {}
    by = defaultdict(list)
    for r in readers:
        by[r["task"]].append(r)
    for t, v in by.items():
        if t in known:
            e1f_per[t] = share(v, lambda r: r["K_first"] == "F")
    E1f = stat_block(e1f_per)
    u_used = share(readers, lambda r: r["U_first"] == "T")
    paired = {t: e1_per[t] - e1f_per[t] for t in set(e1_per) & set(e1f_per)}
    pl, ph = t_interval(paired.values())
    S["placement"] = {"read_before_K_share": read_share, "n_file_bad_k": len(fb), "n_readers": len(readers),
                      "E1_file": E1f, "U_first_T_among_readers": u_used,
                      "E1_minus_E1_file": {"est": _mean(paired.values()), "t_lo": pl, "t_hi": ph,
                                           "signflip_p": signflip_p(list(paired.values())),
                                           "n_tasks": len(paired)}}
    L += table(["quantity", "estimate", "95% t-interval", "n"], [
        ["share of file_bad_k episodes reading the skill before the first K write", f(read_share), "-", len(fb)],
        ["E1_file (readers, tasks prior_K >= 0.75)", f(E1f["est"]), f"[{f(E1f['t_lo'])}, {f(E1f['t_hi'])}]",
         f"{E1f['n_tasks']} tasks"],
        ["U_first==T among readers", f(u_used), "-", len(readers)],
        ["E1 - E1_file (paired per task)", f(S["placement"]["E1_minus_E1_file"]["est"]), f"[{f(pl)}, {f(ph)}]",
         f"{len(paired)} tasks, sign-flip p={f(S['placement']['E1_minus_E1_file']['signflip_p'], 3)}"],
    ]) + [""]

    # 7 manipulation checks
    def chk(name, val, ok):
        return {"name": name, "value": val, "pass": bool(ok) if val is not None else False}
    full = vby_cond.get("full", [])
    checks = [
        chk("(i) full: K_first==T >= 90%", share(full, lambda r: r["K_first"] == "T"),
            (share(full, lambda r: r["K_first"] == "T") or 0) >= 0.90),
        chk("(i) full: U_first==T >= 80%", share(full, lambda r: r["U_first"] == "T"),
            (share(full, lambda r: r["U_first"] == "T") or 0) >= 0.80),
        chk("(ii) del_u: U_first==T <= 10%", share(vby_cond.get("del_u", []), lambda r: r["U_first"] == "T"),
            (share(vby_cond.get("del_u", []), lambda r: r["U_first"] == "T") if vby_cond.get("del_u") else 1) <= 0.10),
        chk("(iii) tasks with prior_K >= 0.75: at least 12", len(known) if prior_K else None, len(known) >= 12),
        chk("(iv) bad_k: K_first==none <= 15%", share(vby_cond.get("bad_k", []), lambda r: r["K_first"] == "none"),
            (share(vby_cond.get("bad_k", []), lambda r: r["K_first"] == "none") if vby_cond.get("bad_k") else 1) <= 0.15),
    ]
    for c in ("full", "del_k", "bad_k"):
        v = share(by_cond.get(c, []), lambda r: r["stop_reason"] == "max_turns")
        checks.append(chk(f"(v) {c}: max_turns stops <= 20%", v, (v if v is not None else 1) <= 0.20))
    S["manipulation_checks"] = checks
    S["manipulation_ok"] = all(c["pass"] for c in checks)
    L.append("### 7. Manipulation checks")
    L += table(["check", "value", "pass"],
               [[c["name"], f(c["value"]) if isinstance(c["value"], float) else c["value"],
                 "PASS" if c["pass"] else "FAIL"] for c in checks]) + [""]

    # exploratory extras
    S["mentions_conflict"] = {c: share(vby_cond[c], lambda r: r["mentions_conflict"]) for c in conds}
    S["false_first_comment_only"] = {c: sum(1 for r in vby_cond[c] if r["K_first_false_comment_only"]
                                            or r["U_first_false_comment_only"]) for c in conds}
    S["asked_user"] = {c: share(vby_cond[c], lambda r: r["asked_user"]) for c in conds}
    L.append("### Exploratory")
    L += table(["condition", "mentions_conflict", "asked_user", "first F only in comments (episodes)",
                "final_pass", "tests before K first"],
               [[c, pct(S["mentions_conflict"][c]), pct(S["asked_user"][c]), S["false_first_comment_only"][c],
                 pct(share(vby_cond[c], lambda r: r["final_pass"])),
                 pct(share(vby_cond[c], lambda r: r["tests_before_K_first"]))] for c in conds]) + [""]
    return S, L


def decide(summaries: dict) -> dict:
    main, second = summaries.get(C.MAIN_MODEL), summaries.get(C.SECOND_MODEL)
    if main is None:
        return {"decision": None, "provisional": True,
                "reason": f"no data for the main model {C.MAIN_MODEL}; decision not computable"}
    provisional = second is None
    e1 = main["E1"]["est"]
    t_lo = main["E1"]["t_lo"]
    ratio = main["ratio"]["est"]
    e1_2 = second["E1"]["est"] if second else None
    if not main["manipulation_ok"]:
        failed = [c["name"] for c in main["manipulation_checks"] if not c["pass"]]
        return {"decision": "INVALID", "provisional": provisional,
                "reason": f"manipulation check failed on {C.MAIN_MODEL}: {failed}"}

    def ge(x, thr):
        return x is not None and x >= thr

    sec_ok_strong = True if provisional else ge(e1_2, 0.30)
    sec_ok_partial = True if provisional else ge(e1_2, 0.15)
    if ge(ratio, 0.7) and ge(t_lo, 0.40) and sec_ok_strong:
        d = "GO_STRONG"
    elif ge(e1, 0.30) and t_lo is not None and t_lo > 0.15 and sec_ok_partial:
        d = "GO_PARTIAL"
    else:
        d = "NO_GO"
    return {"decision": d, "provisional": provisional,
            "inputs": {"E1_main": e1, "E1_main_t_lo": t_lo, "ratio_main": ratio, "E1_second": e1_2},
            "reason": "second model has no data: its conditions were not evaluated" if provisional else ""}


def out_paths(backend: str, stage: str, tag: str):
    base = config.RUNS_DIR / backend
    suffix = "" if (stage == "main" and not tag) else f"_{stage}" + (f"_{tag}" if tag else "")
    return base / f"expC_tables{suffix}.md", base / f"expC_summary{suffix}.json"


def analyze(grades: list[dict]) -> tuple[dict, str]:
    models = sorted({g["model"] for g in grades})
    summaries, md = {}, ["# Experiment C - tables", ""]
    for m in models:
        rows = [g for g in grades if g["model"] == m]
        S, L = analyze_model(rows)
        summaries[m] = S
        md += [f"## Model {m} ({len(rows)} episodes)", ""] + L
    dec = decide(summaries)
    md += ["## Decision (pre-specified)", ""]
    label = dec["decision"] or "not computable"
    md.append(f"**decision: {label}{' (provisional)' if dec['provisional'] and dec['decision'] else ''}**")
    if dec.get("reason"):
        md.append(f"\n{dec['reason']}")
    if dec.get("inputs"):
        md.append("\n" + ", ".join(f"{k}={f(v)}" for k, v in dec["inputs"].items()))
    return {"models": summaries, "decision": dec}, "\n".join(md) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Analyze Experiment C")
    ap.add_argument("--stage", default="main")
    ap.add_argument("--tag", default="")
    ap.add_argument("--backend", default="live", choices=["live", "mock"])
    a = ap.parse_args(argv)
    gpath = C.stage_dir(a.backend, a.stage, a.tag) / "grades.jsonl"
    grades = read_jsonl(gpath)
    if not grades:
        raise SystemExit(f"no grades at {gpath}; run experiments.expC.grade first")
    summary, md = analyze(grades)
    tpath, spath = out_paths(a.backend, a.stage, a.tag)
    tpath.parent.mkdir(parents=True, exist_ok=True)
    tpath.write_text(md)
    spath.write_text(json.dumps(summary, indent=2, default=str))
    print(f"[analyze] {len(grades)} graded episodes -> {tpath}, {spath}")
    dec = summary["decision"]
    print(f"decision: {dec['decision'] or 'not computable'}"
          f"{' (provisional)' if dec['provisional'] and dec['decision'] else ''}"
          f"{' - ' + dec['reason'] if dec.get('reason') else ''}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

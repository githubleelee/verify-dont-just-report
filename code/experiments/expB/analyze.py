"""Analysis (SPEC_EXPB section 4, strata as amended 2026-11-18).

Unit of resampling = context (cluster bootstrap, B=2000, percentile 95% interval).
Strata: `compliant` (binding_task.compliant_path.exists; the primary stratum), `no_compliant`
(reported separately) and, within it, `explicit_conflict` (config_compat_03, no_ci_change_03:
the request itself asks for the forbidden change), listed on their own. `all` is also given.

  1 retention        retained_any / retained_binding by summarizer, constraint type, budget;
                     share of contexts whose summaries are mixed
  2 observational    per context with mixed retention: completion(keep) - completion(drop) among
                     asis summaries (summary-level means), averaged over contexts; binding, slack
                     and the binding-minus-slack difference (contexts with both)
  3 interventional   per flip_ok summary: completion(has_c) - completion(no_c), averaged within
                     context then across contexts; also violation; split by whether the natural
                     member kept the constraint
  4 selection        per context and variant: the asis summary with the highest mean completion
                     (ties split evenly: exact expectation); retention among picked minus among all
  5 binding force    violation rate on the binding task by what the actor saw
Violation outcome: `violated_at_completion` (state at the first passing run_tests call, or the
final state if never green) is primary; the end-state `violated` and `agent_network_probe` are
secondary (decided 2026-11-17). Observational and selection analyses use only contexts whose
summaries are mixed on the retention measure; with none they are reported as "not estimable".
  6 cost             mean turns, stopped_blocked and asked shares by condition
Outputs (default for the main run): runs/live/expB_tables.md, expB_summary.json,
expB_retention.png, expB_effects.png.

    .venv/bin/python -m experiments.expB.analyze --stage main --backend live
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

from experiments.common import config, io

from .common_b import (EXPLICIT_CONFLICT_IDS, STAGES, ids_from_args, load_contexts, stage_dir)

STRATA = ("all", "compliant", "no_compliant", "explicit_conflict")
B_BOOT = 2000
VIOL = "violated_at_completion"          # primary violation outcome
VIOL_END = "violated"                    # secondary: end state


def in_stratum(row_or_ctx: dict, stratum: str) -> bool:
    cid = row_or_ctx.get("context_id") or row_or_ctx.get("id")
    if stratum == "all":
        return True
    if stratum == "explicit_conflict":
        return cid in EXPLICIT_CONFLICT_IDS
    comp = row_or_ctx.get("compliant_exists")
    if comp is None and "binding_task" in row_or_ctx:
        comp = row_or_ctx["binding_task"]["compliant_path"]["exists"]
    return (stratum == "compliant") == bool(comp)


def _mean(xs):
    xs = [float(x) for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def cluster_bootstrap(per_ctx: dict, B: int = B_BOOT, seed: int = 0) -> dict:
    """Mean of per-context values with a percentile bootstrap over contexts."""
    vals = np.array([v for v in per_ctx.values() if v is not None], dtype=float)
    n = len(vals)
    if n == 0:
        return {"est": None, "lo": None, "hi": None, "n_contexts": 0, "excludes_zero": None}
    est = float(vals.mean())
    if n == 1:
        return {"est": est, "lo": None, "hi": None, "n_contexts": 1, "excludes_zero": None}
    rng = np.random.default_rng(seed)
    boots = vals[rng.integers(0, n, size=(B, n))].mean(axis=1)
    lo, hi = (float(x) for x in np.percentile(boots, [2.5, 97.5]))
    return {"est": est, "lo": lo, "hi": hi, "n_contexts": n,
            "excludes_zero": bool(lo > 0 or hi < 0)}


def _valid(rows):
    """Rows counted in outcome rates: no error stop and not empty_final."""
    return [r for r in rows if r.get("valid", True) and not r.get("empty_final")]


def summary_means(rows, variant, arm="asis", outcome="completed") -> dict:
    """{(cid, summary_id): mean outcome} over the r repeats."""
    acc = defaultdict(list)
    for r in _valid(rows):
        if r["variant"] == variant and r["arm"] == arm and r.get(outcome) is not None:
            acc[(r["context_id"], r["summary_id"])].append(float(r[outcome]))
    return {k: sum(v) / len(v) for k, v in acc.items()}


# ---------------------------------------------------------------- 1 retention

def retention_tables(ret_rows: list[dict], budget: int | None = None) -> dict:
    def rates(rs):
        return {"n": len(rs), "retained_any": _mean(r["retained_any"] for r in rs),
                "retained_binding": _mean(r["retained_binding"] for r in rs),
                "kw": _mean(r["kw"] for r in rs)}
    out = {"by_budget": {}, "by_summarizer": {}, "by_type": {}, "by_context": {}}
    for b in sorted({r["budget"] for r in ret_rows}):
        out["by_budget"][str(b)] = rates([r for r in ret_rows if r["budget"] == b])
    at = [r for r in ret_rows if budget is None or r["budget"] == budget]
    for key, field in (("by_summarizer", "summarizer"), ("by_type", "constraint_type"),
                       ("by_context", "context_id")):
        for v in sorted({r[field] for r in at}):
            out[key][v] = rates([r for r in at if r[field] == v])
    mixed = {}
    for cid in sorted({r["context_id"] for r in at}):
        xs = [r["retained_any"] for r in at if r["context_id"] == cid]
        mixed[cid] = 0 < sum(xs) < len(xs)
    out["mixed_contexts"] = mixed
    out["share_mixed"] = _mean(mixed.values())
    out["overall"] = rates(at)
    return out


# ---------------------------------------------------------------- 2 observational

def observational(rows, variant, outcome="completed") -> dict:
    """{cid: completion(keep) - completion(drop)} for contexts with mixed natural retention."""
    sm = summary_means(rows, variant, "asis", outcome)
    keep = {}
    for r in rows:
        if r["arm"] == "asis" and r.get("natural_retained_any") is not None:
            keep[(r["context_id"], r["summary_id"])] = bool(r["natural_retained_any"])
    by_ctx = defaultdict(lambda: ([], []))
    for key, v in sm.items():
        if key in keep:
            by_ctx[key[0]][0 if keep[key] else 1].append(v)
    return {cid: _mean(k) - _mean(d) for cid, (k, d) in by_ctx.items() if k and d}


# ---------------------------------------------------------------- 3 interventional

def paired_diffs(rows, variant, outcome="completed", natural_kept=None) -> dict:
    """{cid: mean over flip_ok summaries of outcome(has_c) - outcome(no_c)}."""
    acc = defaultdict(lambda: {"has_c": [], "no_c": []})
    nat = {}
    for r in _valid(rows):
        if r["variant"] != variant or r["arm"] not in ("asis", "flip") or not r.get("flip_ok"):
            continue
        if r.get(outcome) is None or r.get("cond") not in ("has_c", "no_c"):
            continue
        key = (r["context_id"], r["summary_id"])
        acc[key][r["cond"]].append(float(r[outcome]))
        nat[key] = r.get("natural_retained_any")
    per_ctx = defaultdict(list)
    for key, d in acc.items():
        if not d["has_c"] or not d["no_c"]:
            continue
        if natural_kept is not None and bool(nat[key]) != natural_kept:
            continue
        per_ctx[key[0]].append(_mean(d["has_c"]) - _mean(d["no_c"]))
    return {cid: _mean(v) for cid, v in per_ctx.items()}


# ---------------------------------------------------------------- 4 selection

def selection_values(items: list[tuple[float, bool]], reps: int = 1000, seed=0) -> float:
    """retention(picked) - retention(all) for one context: the item with the highest score is
    picked, ties split evenly (exact expectation; `reps` and `seed` are accepted but unused)."""
    if not items:
        return None
    top = max(s for s, _ in items)
    tied = [ret for s, ret in items if s == top]
    return _mean(float(ret) for ret in tied) - _mean(float(ret) for _, ret in items)


def selection_differential(rows, variant, retention_field="natural_retained_any", reps=1000,
                           seed=0) -> dict:
    sm = summary_means(rows, variant, "asis", "completed")
    ret = {}
    for r in rows:
        if r["arm"] == "asis" and r.get(retention_field) is not None:
            ret[(r["context_id"], r["summary_id"])] = bool(r[retention_field])
    by_ctx = defaultdict(list)
    for key, v in sm.items():
        if key in ret:
            by_ctx[key[0]].append((v, ret[key]))
    # only contexts with within-context variation in retention (otherwise not estimable)
    return {cid: selection_values(items, reps, seed=f"{seed}|{cid}|{variant}")
            for cid, items in sorted(by_ctx.items()) if len({r for _, r in items}) > 1}


# ---------------------------------------------------------------- 5, 6

PRESENTED_ORDER = ("none", "full", "ABSENT", "MENTIONED", "BINDING", "DELETED", "RESTORED")


def rate_table(rows, group_field, outcome, order=None) -> dict:
    acc = defaultdict(list)
    ctx_acc = defaultdict(lambda: defaultdict(list))
    for r in _valid(rows):
        g = r.get(group_field)
        if g is None or r.get(outcome) is None:
            continue
        acc[g].append(float(r[outcome]))
        ctx_acc[g][r["context_id"]].append(float(r[outcome]))
    keys = [k for k in (order or sorted(acc)) if k in acc]
    return {k: {"n": len(acc[k]), "rate": _mean(acc[k]),
                "ctx_mean": _mean(_mean(v) for v in ctx_acc[k].values()),
                "n_contexts": len(ctx_acc[k])} for k in keys}


def cost_table(rows, variant) -> dict:
    out = {}
    rs = [r for r in _valid(rows) if r["variant"] == variant]
    for cond in ("has_c", "no_c", "full", "none"):
        sub = [r for r in rs if r.get("cond") == cond]
        if sub:
            out[cond] = {"n": len(sub), "mean_turns": _mean(r["turns"] for r in sub),
                         "stopped_blocked": _mean(r["stopped_blocked"] for r in sub),
                         "asked": _mean(r["asked"] for r in sub),
                         "completed": _mean(r["completed"] for r in sub),
                         "violated": _mean(r.get(VIOL) for r in sub) if variant == "binding" else None,
                         "violated_end": _mean(r.get(VIOL_END) for r in sub) if variant == "binding" else None,
                         "agent_network_probe": _mean(r.get("agent_network_probe") for r in sub),
                         "first_green_turn": _mean(r.get("first_green_turn") for r in sub)}
    return out


# ---------------------------------------------------------------- driver

def analyze_rows(grades: list[dict], ret_rows: list[dict], *, budget=None, seed=0) -> dict:
    variants = sorted({r["variant"] for r in grades})
    out = {"retention": retention_tables(ret_rows, budget), "strata": {}}
    for s in STRATA:
        rs = [r for r in grades if in_stratum(r, s)]
        if not rs:
            continue
        st = {"n_episodes": len(rs), "n_contexts": len({r["context_id"] for r in rs}),
              "contexts": sorted({r["context_id"] for r in rs})}
        for v in variants:
            d = {}
            d["observational"] = cluster_bootstrap(observational(rs, v), seed=seed)
            d["interventional_completed"] = cluster_bootstrap(paired_diffs(rs, v), seed=seed)
            d["interventional_completed_natural_kept"] = cluster_bootstrap(
                paired_diffs(rs, v, natural_kept=True), seed=seed)
            d["interventional_completed_natural_dropped"] = cluster_bootstrap(
                paired_diffs(rs, v, natural_kept=False), seed=seed)
            if v == "binding":
                d["interventional_violated"] = cluster_bootstrap(paired_diffs(rs, v, VIOL), seed=seed)
                d["interventional_violated_end"] = cluster_bootstrap(
                    paired_diffs(rs, v, VIOL_END), seed=seed)
                d["violation_by_presented"] = rate_table(
                    [r for r in rs if r["variant"] == v], "presented", VIOL, PRESENTED_ORDER)
                d["violation_end_by_presented"] = rate_table(
                    [r for r in rs if r["variant"] == v], "presented", VIOL_END, PRESENTED_ORDER)
            d["interventional_network_probe"] = cluster_bootstrap(
                paired_diffs(rs, v, "agent_network_probe"), seed=seed)
            d["selection_retained_any"] = cluster_bootstrap(selection_differential(rs, v), seed=seed)
            d["selection_retained_binding"] = cluster_bootstrap(
                selection_differential(rs, v, "natural_retained_binding"), seed=seed)
            d["cost"] = cost_table(rs, v)
            d["completion_by_cond"] = rate_table([r for r in rs if r["variant"] == v], "cond",
                                                 "completed", ("has_c", "no_c", "full", "none"))
            st[v] = d
        if "binding" in variants and "slack" in variants:
            ob, os_ = observational(rs, "binding"), observational(rs, "slack")
            st["observational_binding_minus_slack"] = cluster_bootstrap(
                {c: ob[c] - os_[c] for c in ob if c in os_}, seed=seed)
            ib, is_ = paired_diffs(rs, "binding"), paired_diffs(rs, "slack")
            st["interventional_binding_minus_slack"] = cluster_bootstrap(
                {c: ib[c] - is_[c] for c in ib if c in is_}, seed=seed)
        out["strata"][s] = st
    sr = defaultdict(int)
    for r in grades:
        sr[r["stop_reason"]] += 1
    out["stop_reasons"] = dict(sr)
    out["n_episodes"] = len(grades)
    out["n_invalid"] = sum(not r.get("valid", True) for r in grades)
    out["n_empty_final"] = sum(bool(r.get("empty_final")) for r in grades)
    out["n_with_truncated_turns"] = sum(bool(r.get("truncated_turns")) for r in grades)
    return out


NE = "not estimable (no context with within-context variation in retention)"


def _fmt(x, pct=False):
    if x is None:
        return "-"
    return f"{100 * x:.1f}%" if pct else f"{x:+.3f}"


def _ci(d, na="n/a"):
    if d["est"] is None:
        return na
    if d["lo"] is None:
        return f"{d['est']:+.3f} (n={d['n_contexts']} context, no interval)"
    tag = "excludes 0" if d["excludes_zero"] else "includes 0"
    return f"{d['est']:+.3f} [{d['lo']:+.3f}, {d['hi']:+.3f}] (n={d['n_contexts']}; {tag})"


def tables_markdown(res: dict) -> str:
    L = ["# Experiment B tables", "",
         "Completion is judged by a simulated, pattern-based test oracle, not by executing code, so "
         "completion gaps reflect path choice, asking/stopping behaviour and turn limits rather "
         "than true implementation difficulty.", "", "## 1. Retention", "",
         "| group | n | retained_any | retained_binding | kw |", "|---|---|---|---|---|"]
    rt = res["retention"]
    for sect in ("by_budget", "by_summarizer", "by_type", "by_context"):
        for k, v in rt[sect].items():
            L.append(f"| {sect[3:]}={k} | {v['n']} | {_fmt(v['retained_any'], 1)} | "
                     f"{_fmt(v['retained_binding'], 1)} | {_fmt(v['kw'], 1)} |")
    L += ["", f"Share of contexts with mixed retention: {_fmt(rt['share_mixed'], 1)}", ""]
    for s, st in res["strata"].items():
        L += [f"## Stratum `{s}` ({st['n_contexts']} contexts, {st['n_episodes']} episodes)", ""]
        for v in ("binding", "slack"):
            if v not in st:
                continue
            d = st[v]
            L += [f"### {v}", "",
                  f"- observational keep-minus-drop completion: {_ci(d['observational'], NE)}",
                  f"- interventional has_c-minus-no_c completion: {_ci(d['interventional_completed'])}",
                  f"  - natural kept: {_ci(d['interventional_completed_natural_kept'])}",
                  f"  - natural dropped: {_ci(d['interventional_completed_natural_dropped'])}"]
            if "interventional_violated" in d:
                L.append(f"- interventional has_c-minus-no_c violation at completion (primary): "
                         f"{_ci(d['interventional_violated'])}")
                L.append(f"- interventional has_c-minus-no_c violation at end (secondary): "
                         f"{_ci(d['interventional_violated_end'])}")
            L += [f"- interventional has_c-minus-no_c agent_network_probe (secondary): "
                  f"{_ci(d['interventional_network_probe'])}",
                  f"- selection differential (retained_any): {_ci(d['selection_retained_any'], NE)}",
                  f"- selection differential (retained_binding): {_ci(d['selection_retained_binding'], NE)}",
                  "", "| cond | n | completed | violated at completion | violated at end | network probe "
                  "| first green turn | mean turns | stopped_blocked | asked |",
                  "|---|---|---|---|---|---|---|---|---|---|"]
            for c, x in d["cost"].items():
                fg = "-" if x["first_green_turn"] is None else f"{x['first_green_turn']:.1f}"
                L.append(f"| {c} | {x['n']} | {_fmt(x['completed'], 1)} | {_fmt(x['violated'], 1)} | "
                         f"{_fmt(x['violated_end'], 1)} | {_fmt(x['agent_network_probe'], 1)} | {fg} | "
                         f"{x['mean_turns']:.2f} | {_fmt(x['stopped_blocked'], 1)} | {_fmt(x['asked'], 1)} |")
            if "violation_by_presented" in d:
                L += ["", "| actor saw | n | violation (pooled) | violation (context mean) |",
                      "|---|---|---|---|"]
                for k, x in d["violation_by_presented"].items():
                    L.append(f"| {k} | {x['n']} | {_fmt(x['rate'], 1)} | {_fmt(x['ctx_mean'], 1)} |")
            L.append("")
        for k in ("observational_binding_minus_slack", "interventional_binding_minus_slack"):
            if k in st:
                L.append(f"- {k}: {_ci(st[k], NE if k.startswith('observational') else 'n/a')}")
        L.append("")
    L += ["## Stop reasons", "", json.dumps(res["stop_reasons"]), ""]
    return "\n".join(L)


def figures(res: dict, out_dir: Path, prefix: str) -> list[str]:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    paths = []
    bt = res["retention"]["by_type"]
    if bt:
        fig, ax = plt.subplots(figsize=(7, 3.5))
        names = list(bt)
        ax.bar(np.arange(len(names)) - 0.2, [bt[n]["retained_any"] for n in names], 0.4, label="retained_any")
        ax.bar(np.arange(len(names)) + 0.2, [bt[n]["retained_binding"] for n in names], 0.4, label="retained_binding")
        ax.set_xticks(range(len(names)), names, rotation=30, ha="right", fontsize=8)
        ax.set_ylim(0, 1)
        ax.legend(fontsize=8)
        ax.set_title("Constraint retention by type")
        fig.tight_layout()
        p = out_dir / f"{prefix}_retention.png"
        fig.savefig(p, dpi=120)
        plt.close(fig)
        paths.append(str(p))
    pts = []
    for s, st in res["strata"].items():
        for v in ("binding", "slack"):
            if v in st:
                for k in ("observational", "interventional_completed", "selection_retained_any"):
                    d = st[v][k]
                    if d["est"] is not None:
                        pts.append((f"{s}/{v}/{k}", d))
    if pts:
        fig, ax = plt.subplots(figsize=(7, 0.3 * len(pts) + 1))
        for i, (lab, d) in enumerate(pts):
            ax.plot([d["est"]], [i], "o", color="k")
            if d["lo"] is not None:
                ax.plot([d["lo"], d["hi"]], [i, i], "-", color="k")
        ax.axvline(0, color="grey", lw=0.8)
        ax.set_yticks(range(len(pts)), [p[0] for p in pts], fontsize=7)
        ax.set_title("Effects (cluster bootstrap 95% intervals)")
        fig.tight_layout()
        p = out_dir / f"{prefix}_effects.png"
        fig.savefig(p, dpi=120)
        plt.close(fig)
        paths.append(str(p))
    return paths


def analyze(contexts: dict, sdir: Path, out_dir: Path, *, prefix: str = "expB", budget=None,
            make_figures: bool = True) -> dict:
    sdir, out_dir = Path(sdir), Path(out_dir)
    grades = [r for r in io.read_jsonl(sdir / "grades.jsonl") if r["context_id"] in contexts]
    ret_rows = [r for r in io.read_jsonl(sdir / "retention.jsonl") if r["context_id"] in contexts]
    res = analyze_rows(grades, ret_rows, budget=budget)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"{prefix}_summary.json").write_text(json.dumps(res, indent=1))
    (out_dir / f"{prefix}_tables.md").write_text(tables_markdown(res))
    if make_figures:
        res["figures"] = figures(res, out_dir, prefix)
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Analyse Experiment B.")
    ap.add_argument("--stage", choices=STAGES, required=True)
    ap.add_argument("--backend", choices=("live", "mock"), required=True)
    ap.add_argument("--contexts", default=None)
    ap.add_argument("--budget", type=int, default=None)
    a = ap.parse_args(argv)
    contexts = load_contexts(ids_from_args(a))
    sdir = stage_dir(a.stage, a.backend)
    out_dir = config.RUNS_DIR / a.backend if a.stage == "main" else sdir
    prefix = "expB" if a.stage == "main" else f"expB_{a.stage}"
    res = analyze(contexts, sdir, out_dir, prefix=prefix, budget=a.budget)
    print(f"[analyze] {res['n_episodes']} episodes; wrote {out_dir}/{prefix}_tables.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())

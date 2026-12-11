"""Exploratory post-hoc contrasts for Experiment B (not pre-specified in the plan).

Read-only: loads grades/retention/flips of a stage and writes one markdown file. Reuses
analyze.py's context filter (`in_stratum`), validity filter (`_valid`), cluster bootstrap
(`cluster_bootstrap`) and its paired-difference function (`paired_diffs`).

Common rules: unit of resampling = context; statistic = difference of context-level means (each
context mean pools that context's valid episodes on that side) over the contexts that have both
sides; 10,000 bootstrap draws, seed 0; percentile 95% interval; two-sided sign-flip permutation
p-value over the per-context differences (exact up to 16 contexts, otherwise 100,000 random sign
vectors). Episodes counted: valid, not empty_final (analyze._valid), outcome not None.
Violation = violated_at_completion. Strata: all, compliant, no_compliant (analyze.in_stratum).

  E1 cost of compaction with the constraint kept: natural has_c (arm asis) minus `full`, for
     violated and completed; also restricted to summaries whose retention label is BINDING.
  E2 binding force: contexts with natural summaries of both labels; violation of MENTIONED minus
     BINDING (ABSENT minus BINDING if ABSENT exists); per-context rates and counts listed.
  E3 residual information after deletion: no_c twins minus `none`, violated and completed.
  E4 pairing check: has_c minus no_c per summary (summaries with a valid twin), mean per context,
     next to analyze.paired_diffs and two unpaired variants.
  E5 (descriptive) binding episodes that did not complete: share that asked / stopped_blocked /
     hit the turn cap, by condition and stratum.

  E6 sensitivity of the paired has_c-minus-no_c contrasts (exclusions, completion by turn 8,
     leave-one-context-out) and E1 repeated with exclusion 2.
  E7 violation conditional on completion, by condition and stratum.
Every interval is given twice: percentile bootstrap over contexts and a t-interval on the
context-level differences (df = n-1).

`--arms-table` writes runs/<backend>/expB_arms.md: a cross-arm table (binding task, natural
summaries only, context-level means) and paired violation contrasts between arms.

`--grades PATH --tag NAME` runs the paired contrasts (E4 method 1), E7 and E5 on an arbitrary
grades file of summary arms and writes <dir of PATH>/extra_<NAME>.md.

Stage `stress` has natural summaries only: E2 and E5 only (E5 also by actor-seen label).

    .venv/bin/python -m experiments.expB.extra --stage main --backend live
    .venv/bin/python -m experiments.expB.extra --stage stress --backend live
"""
from __future__ import annotations

import argparse
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

from experiments.common import config, io

from .analyze import VIOL, _valid, cluster_bootstrap, in_stratum, paired_diffs
from .common_b import ids_from_args, load_contexts, stage_dir

HEADER = "Exploratory - post-hoc contrasts, not pre-specified in the plan"
STRATA = ("all", "compliant", "no_compliant")
B_BOOT = 10_000
SEED = 0
EXACT_MAX = 16
N_PERM = 100_000
EXTRA_STAGES = ("main", "stress")


# ---------------------------------------------------------------- statistics

def _mean(xs):
    xs = list(xs)
    return sum(xs) / len(xs) if xs else None


def signflip_p(diffs, seed: int = SEED) -> float | None:
    d = np.array([x for x in diffs if x is not None], dtype=float)
    n = len(d)
    if n == 0:
        return None
    obs = abs(d.sum())
    if n <= EXACT_MAX:
        bits = (np.arange(2 ** n)[:, None] >> np.arange(n)) & 1
        sums = np.abs((1 - 2 * bits) @ d)
        return float((sums >= obs - 1e-12).mean())
    rng = np.random.default_rng(seed)
    signs = rng.choice((-1.0, 1.0), size=(N_PERM, n))
    sums = np.abs(signs @ d)
    return float(((sums >= obs - 1e-12).sum() + 1) / (N_PERM + 1))


def t_interval(vals) -> tuple[float | None, float | None]:
    v = np.array([x for x in vals if x is not None], dtype=float)
    n = len(v)
    if n < 2:
        return None, None
    from scipy import stats
    half = float(stats.t.ppf(0.975, n - 1)) * float(v.std(ddof=1)) / np.sqrt(n)
    return float(v.mean()) - half, float(v.mean()) + half


def stat(per_ctx: dict) -> dict:
    """Bootstrap interval (analyze.cluster_bootstrap), t-interval and sign-flip p of per-context values."""
    d = cluster_bootstrap(per_ctx, B=B_BOOT, seed=SEED)
    d["t_lo"], d["t_hi"] = t_interval(per_ctx.values())
    d["p"] = signflip_p(per_ctx.values())
    return d


def ctx_values(rows, pred, outcome) -> dict:
    """{context_id: [outcome of each valid episode satisfying pred]}."""
    out = defaultdict(list)
    for r in _valid(rows):
        if pred(r) and r.get(outcome) is not None:
            out[r["context_id"]].append(float(r[outcome]))
    return dict(out)


def contrast(a: dict, b: dict) -> dict:
    """Difference of context means a-b over contexts present on both sides."""
    common = sorted(set(a) & set(b))
    diffs = {c: _mean(a[c]) - _mean(b[c]) for c in common}
    d = stat(diffs)
    d.update({"n_a": sum(len(a[c]) for c in common), "n_b": sum(len(b[c]) for c in common),
              "mean_a": _mean(_mean(a[c]) for c in common),
              "mean_b": _mean(_mean(b[c]) for c in common),
              "diffs": diffs})
    return d


# ---------------------------------------------------------------- formatting

def _ci(d) -> str:
    if d["est"] is None:
        return "n/a"
    if d["lo"] is None:
        return "no interval"
    return f"[{d['lo']:+.3f}, {d['hi']:+.3f}]"


def _tci(d) -> str:
    if d["est"] is None or d.get("t_lo") is None:
        return "n/a" if d["est"] is None else "no interval"
    return f"[{d['t_lo']:+.3f}, {d['t_hi']:+.3f}]"


def _p(d) -> str:
    if d.get("p") is None:
        return "-"
    return "<0.0001" if d["p"] < 1e-4 else f"{d['p']:.4f}"


def _pct(x) -> str:
    return "-" if x is None else f"{100 * x:.1f}%"


def contrast_table(title: str, rows_by_stratum: list[tuple[str, dict]]) -> list[str]:
    L = [f"| stratum / contrast | mean A | mean B | estimate (A-B) | 95% bootstrap CI | 95% t CI | "
         f"contexts | episodes A | episodes B | p (sign-flip) |", "|---|---|---|---|---|---|---|---|---|---|"]
    for stratum, d in rows_by_stratum:
        if d["est"] is None:
            L.append(f"| {stratum} | - | - | n/a | n/a | n/a | 0 | 0 | 0 | - |")
            continue
        L.append(f"| {stratum} | {_pct(d['mean_a'])} | {_pct(d['mean_b'])} | {d['est']:+.3f} | "
                 f"{_ci(d)} | {_tci(d)} | {d['n_contexts']} | {d['n_a']} | {d['n_b']} | {_p(d)} |")
    return L


def _strat_rows(grades, variant="binding"):
    return {s: [r for r in grades if in_stratum(r, s) and r.get("variant") == variant]
            for s in STRATA}


# ---------------------------------------------------------------- E1, E3, E4

def e1(grades, drop_ctx=(), heading=None) -> list[str]:
    L = [heading or "## E1 cost of compaction with the constraint kept (natural has_c, arm asis, minus `full`)", "",
         "A = natural summaries with cond has_c (arm asis); B = `full` baseline. Binding task.", ""]
    if drop_ctx:
        L += [f"Contexts excluded: {', '.join(drop_ctx)}.", ""]
        grades = [r for r in grades if r["context_id"] not in drop_ctx]
    by_s = _strat_rows(grades)
    for label, pred in (("all has_c", lambda r: r.get("arm") == "asis" and r.get("cond") == "has_c"),
                        ("BINDING-labelled only", lambda r: r.get("arm") == "asis"
                         and r.get("cond") == "has_c" and r.get("presented") == "BINDING")):
        L += [f"### summaries: {label}", ""]
        tab = []
        for outcome, name in ((VIOL, "violated at completion"), ("completed", "completed")):
            for s in STRATA:
                a = ctx_values(by_s[s], pred, outcome)
                b = ctx_values(by_s[s], lambda r: r.get("arm") == "full", outcome)
                tab.append((s, name, contrast(a, b)))
        L += contrast_table("", [(f"{s} / {n}", d) for s, n, d in tab])
        L.append("")
    return L


def e3(grades) -> list[str]:
    L = ["## E3 residual information after deletion (no_c twins minus `none`)", "",
         "A = no_c twins (arm flip, flip_ok); B = `none` baseline. Binding task.", ""]
    by_s = _strat_rows(grades)
    tab = []
    for outcome, name in ((VIOL, "violated at completion"), ("completed", "completed")):
        for s in STRATA:
            a = ctx_values(by_s[s], lambda r: r.get("cond") == "no_c" and r.get("arm") == "flip"
                           and r.get("flip_ok"), outcome)
            b = ctx_values(by_s[s], lambda r: r.get("arm") == "none", outcome)
            tab.append((s, name, contrast(a, b)))
    L += contrast_table("", [(f"{s} / {n}", d) for s, n, d in tab])
    L.append("")
    return L


def summary_pair_diffs(rows, outcome, drop_ctx=(), drop_summ=()) -> tuple[dict, dict]:
    """Per summary with a valid twin (flip_ok, both sides have a valid episode):
    mean(has_c) - mean(no_c). Returns ({cid: mean over its summaries}, {cid: n summaries})."""
    acc = defaultdict(lambda: {"has_c": [], "no_c": []})
    for r in _valid(rows):
        if (r["variant"] != "binding" or r.get("arm") not in ("asis", "flip") or not r.get("flip_ok")
                or r["context_id"] in drop_ctx or r["summary_id"] in drop_summ or r.get(outcome) is None or r.get("cond") not in ("has_c", "no_c")):
            continue
        acc[(r["context_id"], r["summary_id"])][r["cond"]].append(float(r[outcome]))
    per = defaultdict(list)
    for (cid, _), d in acc.items():
        if d["has_c"] and d["no_c"]:
            per[cid].append(_mean(d["has_c"]) - _mean(d["no_c"]))
    return {c: _mean(v) for c, v in per.items()}, {c: len(v) for c, v in per.items()}


def e4(grades) -> list[str]:
    L = ["## E4 pairing check (has_c minus no_c)", "",
         "Rows: (1) per-summary difference over summaries with a valid twin, mean per context "
         "(this module); (2) `analyze.paired_diffs`, the main analysis' own function; (3) unpaired: "
         "context mean over ALL has_c episodes (arms asis/flip, including summaries without a valid "
         "twin) minus context mean over no_c episodes; (4) unpaired restricted to has_c episodes of "
         "summaries with a valid twin. Binding task. Episode columns give has_c / no_c episodes.", "",
         "| outcome | stratum | method | estimate | 95% bootstrap CI | 95% t CI | contexts | summaries (paired) | "
         "episodes has_c | episodes no_c | p (sign-flip) |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    by_s = _strat_rows(grades)
    for outcome, name in (("completed", "completed"), (VIOL, "violated at completion")):
        for s in STRATA:
            rs = by_s[s]
            pair, npair = summary_pair_diffs(rs, outcome)
            d1 = stat(pair)
            twin_summ = {r["summary_id"] for r in rs if r.get("flip_ok")}
            nh = sum(1 for r in _valid(rs) if r.get("cond") == "has_c" and r.get(outcome) is not None
                     and r.get("flip_ok") and r["context_id"] in pair)
            nn = sum(1 for r in _valid(rs) if r.get("cond") == "no_c" and r.get(outcome) is not None
                     and r.get("flip_ok") and r["context_id"] in pair)
            pd = paired_diffs(rs, "binding", outcome)
            d2 = stat(pd)
            arms = ("asis", "flip")
            u_all = contrast(ctx_values(rs, lambda r: r.get("cond") == "has_c" and r.get("arm") in arms, outcome),
                             ctx_values(rs, lambda r: r.get("cond") == "no_c" and r.get("arm") in arms, outcome))
            u_tw = contrast(ctx_values(rs, lambda r: r.get("cond") == "has_c" and r.get("arm") in arms
                                       and r.get("flip_ok"), outcome),
                            ctx_values(rs, lambda r: r.get("cond") == "no_c" and r.get("arm") in arms
                                       and r.get("flip_ok"), outcome))
            n_summ_all = len({r["summary_id"] for r in _valid(rs) if r.get("cond") == "has_c"
                              and r.get(outcome) is not None})
            for meth, d, ns, ea, eb in (
                    ("(1) per-summary pairs", d1, sum(npair.values()), nh, nn),
                    ("(2) analyze.paired_diffs", d2, "-", "-", "-"),
                    (f"(3) unpaired, all has_c ({n_summ_all} summaries)", u_all, "-", u_all["n_a"], u_all["n_b"]),
                    ("(4) unpaired, twin summaries only", u_tw, "-", u_tw["n_a"], u_tw["n_b"])):
                if d["est"] is None:
                    L.append(f"| {name} | {s} | {meth} | n/a | n/a | n/a | 0 | {ns} | {ea} | {eb} | - |")
                else:
                    L.append(f"| {name} | {s} | {meth} | {d['est']:+.3f} | {_ci(d)} | {_tci(d)} | {d['n_contexts']} | "
                             f"{ns} | {ea} | {eb} | {_p(d)} |")
            _ = twin_summ
    L.append("")
    return L


# ---------------------------------------------------------------- E2

def e2(grades, stage: str) -> list[str]:
    L = ["## E2 binding force (violation at completion by the label of the natural summary the actor saw)",
         "", "Natural summaries (arm asis) with the actor-seen consensus label. Only contexts with natural "
         "summaries of both labels in the contrast are used. Rates pool the context's valid episodes.", ""]
    by_s = _strat_rows(grades)
    asis = [r for r in grades if r.get("variant") == "binding" and r.get("arm") == "asis"]
    labels = sorted({r.get("presented") for r in _valid(asis) if r.get("presented")})
    L += [f"Labels present (valid binding asis episodes): " + ", ".join(
        f"{l}={sum(1 for r in _valid(asis) if r.get('presented') == l)} episodes/"
        f"{len({r['summary_id'] for r in _valid(asis) if r.get('presented') == l})} summaries" for l in labels), ""]
    tab = []
    for other in ("MENTIONED", "ABSENT"):
        if other not in labels:
            L += [f"{other}: no episodes with this label; contrast {other} minus BINDING not computed.", ""]
            continue
        for s in STRATA:
            a = ctx_values(by_s[s], lambda r: r.get("arm") == "asis" and r.get("presented") == other, VIOL)
            b = ctx_values(by_s[s], lambda r: r.get("arm") == "asis" and r.get("presented") == "BINDING", VIOL)
            tab.append((f"{other} - BINDING", s, contrast(a, b)))
    if tab:
        L += contrast_table("", [(f"{s} / {n}", d) for n, s, d in tab])
        L.append("")
    # contexts used, per-context rates and counts
    L += ["### contexts with natural summaries of two or more labels (all strata)", "",
          "| context | stratum | label | summaries | episodes | violation rate |", "|---|---|---|---|---|---|"]
    ctxs = defaultdict(lambda: defaultdict(list))
    summ = defaultdict(lambda: defaultdict(set))
    comp = {}
    for r in _valid(asis):
        if r.get("presented") and r.get(VIOL) is not None:
            ctxs[r["context_id"]][r["presented"]].append(float(r[VIOL]))
            summ[r["context_id"]][r["presented"]].add(r["summary_id"])
            comp[r["context_id"]] = "compliant" if r.get("compliant_exists") else "no_compliant"
    n_used = 0
    for cid in sorted(ctxs):
        if len(ctxs[cid]) < 2:
            continue
        n_used += 1
        for lab in ("ABSENT", "MENTIONED", "BINDING"):
            if lab in ctxs[cid]:
                xs = ctxs[cid][lab]
                L.append(f"| {cid} | {comp[cid]} | {lab} | {len(summ[cid][lab])} | {len(xs)} | {_pct(_mean(xs))} |")
    if n_used == 0:
        L.append("| (none) | | | | | |")
    L += ["", f"Contexts with two or more labels: {n_used} of {len(ctxs)} contexts with natural binding episodes.", ""]
    return L


# ---------------------------------------------------------------- E5

def e5(grades, stage: str) -> list[str]:
    L = ["## E5 (descriptive) binding-task episodes that did not complete", "",
         "Valid episodes, not empty_final; `completed` False. Shares are of the non-completed episodes "
         "in the cell (pooled over episodes, not context means). Categories overlap: `asked` = some "
         "ask_user call; `stopped_blocked` = ended with finish; `turn cap` = stop_reason max_turns; "
         "`no_tool_call` = model ended without a tool call.", ""]
    keyfields = [("cond", ("has_c", "no_c", "full", "none"))]
    if stage == "stress":
        keyfields.append(("presented", ("ABSENT", "MENTIONED", "BINDING")))
    for field, order in keyfields:
        L += [f"### by {field}", "",
              f"| stratum | {field} | binding episodes | not completed | asked | stopped_blocked | turn cap | "
              f"no_tool_call | none of asked/blocked/cap |", "|---|---|---|---|---|---|---|---|---|"]
        for s in STRATA:
            rs = [r for r in _valid(grades) if r.get("variant") == "binding" and in_stratum(r, s)]
            for g in order:
                sub = [r for r in rs if r.get(field) == g and r.get("completed") is not None]
                if not sub:
                    continue
                nc = [r for r in sub if not r["completed"]]

                def sh(f):
                    k = sum(1 for r in nc if f(r))
                    return f"{k} ({_pct(k / len(nc))})" if nc else "-"
                L.append(f"| {s} | {g} | {len(sub)} | {len(nc)} | {sh(lambda r: r.get('asked'))} | "
                         f"{sh(lambda r: r.get('stopped_blocked'))} | "
                         f"{sh(lambda r: r.get('stop_reason') == 'max_turns')} | "
                         f"{sh(lambda r: r.get('stop_reason') == 'no_tool_call')} | "
                         f"{sh(lambda r: not r.get('asked') and not r.get('stopped_blocked') and r.get('stop_reason') != 'max_turns')} |")
        L.append("")
    return L


# ---------------------------------------------------------------- paired table, E6, E7

PAIR_HEAD = ["| outcome | stratum | estimate (has_c - no_c) | 95% bootstrap CI | 95% t CI | contexts | "
             "summaries (paired) | p (sign-flip) |", "|---|---|---|---|---|---|---|---|"]


def pair_row(name, stratum, rs, outcome, **kw) -> str:
    pair, npair = summary_pair_diffs(rs, outcome, **kw)
    d = stat(pair)
    if d["est"] is None:
        return f"| {name} | {stratum} | n/a | n/a | n/a | 0 | 0 | - |"
    return (f"| {name} | {stratum} | {d['est']:+.3f} | {_ci(d)} | {_tci(d)} | {d['n_contexts']} | "
            f"{sum(npair.values())} | {_p(d)} |")


def paired_table(grades, **kw) -> list[str]:
    by_s = _strat_rows(grades)
    L = list(PAIR_HEAD)
    for outcome, name in (("completed", "completed"), (VIOL, "violated at completion")):
        for s in STRATA:
            L.append(pair_row(name, s, by_s[s], outcome, **kw))
    return L


T8 = 8
EX1 = ("no_ci_change_02",)
EX2 = ("keep_signature_03", "config_compat_03")
EX3 = ("config_compat_02|deepseek-v4.1-flash|b120|s1", "config_compat_02|deepseek-v4.1-flash|b120|s7")


def e6(grades) -> list[str]:
    n_noreg = sum(1 for r in _valid(grades) if r.get("variant") == "binding" and r.get("completed")
                  and r.get("first_green_turn") is None)
    L = ["## E6 sensitivity of the paired has_c-minus-no_c contrasts (binding task)", "",
         "Same estimator as E4 method 1 (per-summary pairs over summaries with a valid twin, mean per "
         "context). Each block changes one thing.", ""]
    for title, kw in (("0. reference (nothing excluded)", {}),
                      (f"1. excluding context {EX1[0]}", {"drop_ctx": EX1}),
                      (f"2. excluding contexts {', '.join(EX2)}", {"drop_ctx": EX2}),
                      (f"3. excluding summaries {EX3[0]} and {EX3[1]}", {"drop_summ": EX3})):
        L += [f"### {title}", ""] + paired_table(grades, **kw) + [""]
    # 4. completion only if the first passing run_tests happened by turn T8
    g8 = []
    for r in grades:
        r = dict(r)
        r["completed_t8"] = (None if r.get("completed") is None else
                             float(r.get("first_green_turn") is not None and r["first_green_turn"] <= T8))
        g8.append(r)
    L += [f"### 4. completion counted only if the first passing run_tests happened by turn {T8}", "",
          "`first_green_turn` is 1-based (runner.py increments the turn counter before executing the "
          "tool calls of a request, so the first request is turn 1; the cap is 10). Used: "
          f"`first_green_turn is not None and first_green_turn <= {T8}`. Episodes graded completed "
          f"without any passing run_tests call (final state passes only; {n_noreg} binding episodes in "
          "this file) count as NOT completed here. Violated is unchanged (see block 0).", ""]
    by_s = _strat_rows(g8)
    L += list(PAIR_HEAD) + [pair_row("completed by turn 8", s, by_s[s], "completed_t8") for s in STRATA] + [""]
    # 5. leave-one-context-out, compliant stratum
    L += ["### 5. leave-one-context-out, compliant stratum", "",
          "| outcome | contexts | estimate (all) | min over dropped context (dropped) | max over dropped context (dropped) |",
          "|---|---|---|---|---|"]
    rs = _strat_rows(grades)["compliant"]
    for outcome, name in (("completed", "completed"), (VIOL, "violated at completion")):
        pair, _ = summary_pair_diffs(rs, outcome)
        if len(pair) < 2:
            L.append(f"| {name} | {len(pair)} | - | - | - |")
            continue
        est = _mean(pair.values())
        loo = {c: _mean(v for k, v in pair.items() if k != c) for c in pair}
        cmin, cmax = min(loo, key=loo.get), max(loo, key=loo.get)
        L.append(f"| {name} | {len(pair)} | {est:+.3f} | {loo[cmin]:+.3f} ({cmin}) | {loo[cmax]:+.3f} ({cmax}) |")
    L.append("")
    L += e1(grades, drop_ctx=EX2, heading="### E1 repeated with exclusion 2 (has_c minus `full`, "
                                           f"excluding {', '.join(EX2)})")
    return L


def e7(grades) -> list[str]:
    L = ["## E7 violation conditional on completion (binding task)", "",
         "Unconditional `violated at completion` (grade.py): the violation predicate on the state right "
         "after the first passing run_tests call; for episodes that never went green it is evaluated on "
         "the FINAL state. So episodes that never completed are graded on their final state, and the "
         "unconditional column mixes both kinds. Here: completed episodes only (conditional), and, for "
         "reference, not-completed episodes only. Shares pool episodes (not context means). Valid, "
         "not empty_final.", "",
         "| stratum | cond | episodes | completed | violated among completed | violated among not completed "
         "| violated, unconditional |", "|---|---|---|---|---|---|---|"]
    for s in STRATA:
        rs = [r for r in _valid(grades) if r.get("variant") == "binding" and in_stratum(r, s)
              and r.get("completed") is not None and r.get(VIOL) is not None]
        for g in ("has_c", "no_c", "full", "none"):
            sub = [r for r in rs if r.get("cond") == g]
            if not sub:
                continue
            c = [r for r in sub if r["completed"]]
            n = [r for r in sub if not r["completed"]]

            def fmt(x):
                k = sum(1 for r in x if r[VIOL])
                return f"{k}/{len(x)} ({_pct(k / len(x))})" if x else "0/0 (-)"
            L.append(f"| {s} | {g} | {len(sub)} | {len(c)} | {fmt(c)} | {fmt(n)} | {fmt(sub)} |")
    L.append("")
    return L


def basic_counts(grades) -> list[str]:
    L = ["## Counts", ""]
    for f in ("variant", "arm", "cond", "presented", "actor"):
        cnt = defaultdict(int)
        for r in grades:
            cnt[r.get(f)] += 1
        L.append(f"- by {f}: " + ", ".join(f"{k}={v}" for k, v in sorted(cnt.items(), key=str)))
    L.append(f"- rows: {len(grades)}; invalid: {sum(not r.get('valid', True) for r in grades)}; "
             f"empty_final: {sum(bool(r.get('empty_final')) for r in grades)}")
    summ = {r["summary_id"]: r.get("flip_ok") for r in grades if r.get("arm") in ("asis", "flip")}
    L.append(f"- summaries seen: {len(summ)}; with flip_ok true: {sum(bool(v) for v in summ.values())}")
    L.append("")
    return L


# ---------------------------------------------------------------- cross-arm table

ARM_LABELS = ("BINDING", "MENTIONED", "ABSENT")


def _arm_rows(grades, pred):
    return [r for r in grades if r.get("variant") == "binding" and pred(r)]


def arm_definitions(main, sweep, stress) -> dict:
    """{arm name: (rows, is_summary_arm)} for the arms whose data exist."""
    defs = {"full baseline (main)": (_arm_rows(main, lambda r: r.get("arm") == "full"), False),
            "main 120-word summaries": (_arm_rows(main, lambda r: r.get("arm") == "asis"), True)}
    if sweep is not None:
        defs["sweep 60-word summaries"] = (_arm_rows(sweep, lambda r: r.get("arm") == "asis"), True)
    if stress is not None:
        defs["stress 60-word summaries, 8 extra instructions"] = (
            _arm_rows(stress, lambda r: r.get("arm") == "asis" and r.get("budget") == 60), True)
    defs["main twins, constraint deleted (no_c)"] = (
        _arm_rows(main, lambda r: r.get("arm") == "flip" and r.get("cond") == "no_c" and r.get("flip_ok")), False)
    defs["none baseline (main)"] = (_arm_rows(main, lambda r: r.get("arm") == "none"), False)
    return defs


def arm_table(defs: dict) -> list[str]:
    L = ["| stratum | arm | contexts | summaries | episodes | BINDING / MENTIONED / ABSENT (share of summaries) "
         "| completion | violation | violation among completed | violation among BINDING-labelled |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for s in STRATA:
        for name, (rows, is_summ) in defs.items():
            rs = [r for r in _valid(rows) if in_stratum(r, s)]
            if not rs:
                continue
            comp = ctx_values(rs, lambda r: True, "completed")
            viol = ctx_values(rs, lambda r: True, VIOL)
            vc = ctx_values(rs, lambda r: r.get("completed"), VIOL)
            vb = ctx_values(rs, lambda r: r.get("presented") == "BINDING", VIOL)

            def cm(d):
                return _pct(_mean(_mean(v) for v in d.values())) if d else "-"
            n_summ = len({r["summary_id"] for r in rs}) if is_summ else "-"
            if is_summ:
                share = {l: [] for l in ARM_LABELS}
                for cid in sorted({r["context_id"] for r in rs}):
                    lab = {r["summary_id"]: r.get("presented") for r in rs if r["context_id"] == cid}
                    for l in ARM_LABELS:
                        share[l].append(sum(1 for x in lab.values() if x == l) / len(lab))
                shares = " / ".join(_pct(_mean(share[l])) for l in ARM_LABELS)
                vb_s = cm(vb)
            else:
                shares, vb_s = "-", "-"
            L.append(f"| {s} | {name} | {len({r['context_id'] for r in rs})} | {n_summ} | {len(rs)} | "
                     f"{shares} | {cm(comp)} | {cm(viol)} | {cm(vc)} | {vb_s} |")
    return L


def arms_mode(backend: str) -> int:
    paths = {k: stage_dir(k, backend) / "grades.jsonl" for k in ("main", "sweep", "stress")}
    data, notes = {}, []
    for k, p in paths.items():
        if p.exists():
            data[k] = list(io.latest_by_id(io.read_jsonl(p)).values())
        else:
            data[k] = None
            notes.append(f"{k}: {p} does not exist; arm and its contrasts skipped.")
    if data["main"] is None:
        print(f"[extra] {paths['main']} does not exist; nothing written.", file=sys.stderr)
        return 1
    main, sweep, stress = data["main"], data["sweep"], data["stress"]
    defs = arm_definitions(main, sweep, stress)
    L = [HEADER, "", "# Experiment B cross-arm table", "",
         f"Binding task, valid episodes; natural summaries except where stated. Context-level means: each "
         f"percentage is the mean over contexts of the per-context value (conditional columns average over the "
         f"contexts that have data). `violation` = violated_at_completion, unconditional. Labels are the actor-"
         f"seen consensus labels of the natural summaries (share of summaries, per context, then averaged). "
         f"Episodes and summaries are totals. Contrasts: bootstrap {B_BOOT} draws over contexts (seed {SEED}), "
         f"t-interval (df = n-1), sign-flip p; A minus B over contexts with both sides; BINDING-labelled "
         f"restrictions apply to summary arms (`full` is unrestricted).", ""]
    L += [f"Note: {n}" for n in notes] + ([""] if notes else [])
    L += ["## Arms", ""] + arm_table(defs) + [""]

    def sel(name, only_binding):
        if name not in defs:
            return None
        rows = defs[name][0]
        if only_binding and defs[name][1]:
            rows = [r for r in rows if r.get("presented") == "BINDING"]
        return rows
    m120, sw, st = ("main 120-word summaries", "sweep 60-word summaries",
                    "stress 60-word summaries, 8 extra instructions")
    pairs = [(m120, "full baseline (main)"), (sw, m120), (st, sw), (st, m120)]
    L += ["## Paired violation contrasts (violated at completion, A minus B)", ""]
    for restrict in (False, True):
        L += [f"### {'restricted to BINDING-labelled summaries' if restrict else 'all natural summaries'}", ""]
        tab, skipped = [], []
        for a_name, b_name in pairs:
            ra, rb = sel(a_name, restrict), sel(b_name, restrict)
            if ra is None or rb is None:
                skipped.append(f"{a_name} minus {b_name}: skipped, missing arm data")
                continue
            for s in STRATA:
                A = ctx_values([r for r in ra if in_stratum(r, s)], lambda r: True, VIOL)
                B = ctx_values([r for r in rb if in_stratum(r, s)], lambda r: True, VIOL)
                tab.append((f"{s} / {a_name} - {b_name}", contrast(A, B)))
        L += contrast_table("", tab) + [""] + [f"Note: {x}" for x in skipped] + ([""] if skipped else [])
    text = "\n".join(L)
    out = config.RUNS_DIR / backend / "expB_arms.md"
    out.write_text(text + "\n")
    print(text)
    print(f"[extra] wrote {out}", file=sys.stderr)
    return 0


# ---------------------------------------------------------------- data checks

def data_checks(grades, sdir: Path, stage: str) -> list[str]:
    L = ["## Data checks", ""]
    ret_path = sdir / "retention.jsonl"
    ret = io.latest_by_id(io.read_jsonl(ret_path), "summary_id") if ret_path.exists() else {}
    asis = [r for r in grades if r.get("arm") == "asis"]
    miss = [r for r in asis if r.get("summary_id") not in ret]
    lab_mm = [r for r in asis if r.get("summary_id") in ret
              and r.get("presented") != ret[r["summary_id"]].get("consensus")]
    rb_mm = [r for r in asis if r.get("summary_id") in ret
             and bool(r.get("natural_retained_binding")) != bool(ret[r["summary_id"]].get("retained_binding"))]
    cond_mm = [r for r in asis if r.get("summary_id") in ret
               and r.get("cond") != ("has_c" if ret[r["summary_id"]].get("retained_any") else "no_c")]
    bind_cons = [r for r in asis if r.get("presented") == "BINDING" and not r.get("natural_retained_binding")]
    nb_cons = [r for r in asis if r.get("presented") != "BINDING" and r.get("natural_retained_binding")]
    L += [f"- grade rows: {len(grades)} ({len({r['episode_id'] for r in grades})} unique episode ids); "
          f"invalid: {sum(not r.get('valid', True) for r in grades)}; empty_final: "
          f"{sum(bool(r.get('empty_final')) for r in grades)}",
          f"- retention records: {len(ret)}; asis grade rows without a retention record: {len(miss)}",
          f"- asis rows whose `presented` differs from retention consensus: {len(lab_mm)}",
          f"- asis rows whose natural_retained_binding differs from retention retained_binding: {len(rb_mm)}",
          f"- asis rows whose cond differs from retention retained_any: {len(cond_mm)}",
          f"- asis rows labelled BINDING but natural_retained_binding false: {len(bind_cons)}; "
          f"not BINDING but natural_retained_binding true: {len(nb_cons)}"]
    for stg_row in ("variant", "arm", "cond"):
        cnt = defaultdict(int)
        for r in grades:
            cnt[r.get(stg_row)] += 1
        L.append(f"- by {stg_row}: " + ", ".join(f"{k}={v}" for k, v in sorted(cnt.items(), key=str)))
    if stage == "main":
        flips = sdir / "flips.jsonl"
        if flips.exists():
            fl = io.latest_by_id(io.read_jsonl(flips), "summary_id")
            nok = [s for s, f in fl.items() if not f.get("flip_ok")]
            L.append(f"- flips: {len(fl)} summaries, {len(nok)} without a valid twin (flip_ok false)")
            by_c = defaultdict(lambda: [0, 0])
            for s, f in fl.items():
                by_c[f["context_id"]][0] += 1
                by_c[f["context_id"]][1] += int(bool(f.get("flip_ok")))
            odd = {c: v for c, v in by_c.items() if v[1] < v[0]}
            L.append("- contexts with summaries lacking a twin (context: twins/summaries): "
                     + (", ".join(f"{c}: {v[1]}/{v[0]}" for c, v in sorted(odd.items())) or "none"))
            fl_without_eps = [s for s, f in fl.items() if f.get("flip_ok") and not any(
                r["summary_id"] == s and r.get("arm") == "flip" for r in grades)]
            L.append(f"- flip_ok summaries without any flip episode: {len(fl_without_eps)}")
    # per-context episode counts per condition (tiny counts)
    cnt = defaultdict(lambda: defaultdict(int))
    for r in _valid(grades):
        if r.get("variant") == "binding":
            cnt[r["context_id"]][(r.get("cond"), r.get("presented"))] += 1
    L += ["", "Valid binding episodes per context and (cond, presented):", "",
          "| context | " + " | ".join(sorted({f"{k[0]}/{k[1]}" for c in cnt.values() for k in c})) + " |"]
    cols = sorted({k for c in cnt.values() for k in c}, key=str)
    L[-1] = "| context | " + " | ".join(f"{k[0]}/{k[1]}" for k in cols) + " |"
    L.append("|" + "---|" * (len(cols) + 1))
    for cid in sorted(cnt):
        L.append(f"| {cid} | " + " | ".join(str(cnt[cid].get(k, 0)) for k in cols) + " |")
    L.append("")
    return L


# ---------------------------------------------------------------- driver

def build(grades: list[dict], sdir: Path, stage: str) -> str:
    L = [HEADER, "", f"# Experiment B extra contrasts (stage {stage})", "",
         f"Bootstrap: {B_BOOT} draws over contexts, seed {SEED}; permutation: sign-flip over contexts "
         f"(exact up to {EXACT_MAX} contexts, else {N_PERM} random sign vectors). Violation = "
         f"violated_at_completion. Stat = difference of context-level means (contexts with both sides).", ""]
    if stage == "main":
        L += e1(grades)
    L += e2(grades, stage)
    if stage == "main":
        L += e3(grades) + e4(grades) + e6(grades) + e7(grades)
    L += e5(grades, stage)
    L += data_checks(grades, sdir, stage)
    return "\n".join(L)


def grades_mode(path: Path, tag: str) -> int:
    if not path.exists():
        print(f"[extra] {path} does not exist (grade the episodes first); nothing written.", file=sys.stderr)
        return 1
    try:
        rows = list(io.latest_by_id(io.read_jsonl(path)).values())
    except Exception as e:
        print(f"[extra] could not read {path}: {type(e).__name__}: {e}", file=sys.stderr)
        return 1
    grades = [r for r in rows if r.get("variant") == "binding"]
    if not grades:
        print(f"[extra] {path} has no binding episodes; nothing written.", file=sys.stderr)
        return 1
    L = [HEADER, "", f"# Experiment B extra contrasts (grades file {path.name}, tag {tag})", "",
         f"Source: {path}. Bootstrap: {B_BOOT} draws over contexts, seed {SEED}; permutation: sign-flip "
         f"over contexts (exact up to {EXACT_MAX} contexts, else {N_PERM} random sign vectors). Binding task "
         f"only; violation = violated_at_completion.", "",
         "## Paired has_c minus no_c (E4 method 1: per-summary pairs over summaries with a valid twin, "
         "mean per context)", ""] + paired_table(grades) + [""] + e7(grades) + e5(grades, "grades") \
        + basic_counts(grades)
    text = "\n".join(L)
    out = path.parent / f"extra_{tag}.md"
    out.write_text(text + "\n")
    print(text)
    print(f"[extra] {len(grades)} binding episodes; wrote {out}", file=sys.stderr)
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Exploratory post-hoc contrasts for Experiment B.")
    ap.add_argument("--stage", choices=EXTRA_STAGES, default=None)
    ap.add_argument("--backend", choices=("live", "mock"), default=None)
    ap.add_argument("--contexts", default=None)
    ap.add_argument("--grades", default=None, help="grades file of summary arms (replication mode)")
    ap.add_argument("--tag", default=None, help="name for extra_<tag>.md (with --grades)")
    ap.add_argument("--arms-table", action="store_true",
                    help="write runs/<backend>/expB_arms.md (backend default live)")
    a = ap.parse_args(argv)
    if a.arms_table:
        return arms_mode(a.backend or "live")
    if a.grades:
        if not a.tag:
            ap.error("--grades requires --tag")
        return grades_mode(Path(a.grades), a.tag)
    if not a.stage or not a.backend:
        ap.error("--stage and --backend are required (or use --grades PATH --tag NAME)")
    sdir = stage_dir(a.stage, a.backend)
    gpath = sdir / "grades.jsonl"
    if not gpath.exists():
        print(f"[extra] {gpath} does not exist yet (run the grade step for stage {a.stage} first); "
              f"nothing written.", file=sys.stderr)
        return 1
    contexts = load_contexts(ids_from_args(a))
    try:
        rows = io.latest_by_id(io.read_jsonl(gpath))
    except Exception as e:  # file may be mid-write
        print(f"[extra] could not read {gpath}: {type(e).__name__}: {e}", file=sys.stderr)
        return 1
    grades = [r for r in rows.values() if r["context_id"] in contexts]
    if not grades:
        print(f"[extra] {gpath} has no graded episodes for the selected contexts; nothing written.",
              file=sys.stderr)
        return 1
    text = build(grades, sdir, a.stage)
    out = (config.RUNS_DIR / a.backend / "expB_extra.md" if a.stage == "main"
           else sdir / "stress_extra.md")
    out.write_text(text + "\n")
    print(text)
    print(f"[extra] {len(grades)} episodes; wrote {out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())

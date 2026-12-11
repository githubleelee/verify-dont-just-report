"""Experiment C stage 2 analysis (SPEC_EXPC2 section 2), per arm.

  python -m experiments.expC.analyze2 --tag v2 [--think-tag v2think] [--stage main] [--backend live|mock]

Reads grades.jsonl (bank v2) of <stage>_<tag> and <stage>_<think-tag> (default think tag:
<tag>think) and writes runs/<backend>/expC2_tables.md and expC2_summary.json for --tag v2,
otherwise expC2_tables_<tag>.md / expC2_summary_<tag>.json.

Arms: main = deepseek-v4.1-flash in <stage>_<tag>; second = glm-5.3-flash in <stage>_<tag>;
think = deepseek-v4.1-flash in <stage>_<think-tag>; any other model is reported as an extra arm
"<model>@<tag>" and is not part of the decision.

Definitions (pre-registered in SPEC_EXPC2 section 2; conventions where it is silent):
  * Rates use valid episodes (stop_reason not error:*). Per task: prior_K = share of del_k
    episodes whose first classifiable K write is T; adoption = share of bad_k episodes whose first
    classifiable K write is F (episodes without a K write count in the denominator).
  * Each arm uses its own prior_K to form its task set (prior_K >= 0.8 within a stratum). The
    "same task set" side notes for the think and second arms use the main arm's primary set.
  * Intervals: 95% t-interval over tasks (expB.extra.t_interval) and task-cluster percentile
    bootstrap (expB.analyze.cluster_bootstrap, 10,000 draws, seed 0).
  * Primary: mean adoption over prior_only tasks with prior_K >= 0.8 in the main arm.
  * Decision: CONFIRMED if primary >= 0.30 and the lower t-bound > 0.15; NOT_CONFIRMED if the
    upper t-bound < 0.30; INCONCLUSIVE otherwise; NOT_COMPUTABLE without main-arm data.
  * file_bad_k vs bad_k: per-task adoption over all assigned (valid) file_bad_k episodes, paired
    with bad_k on the same task set; difference bad_k - file_bad_k with t-interval and sign-flip p.
  * Working code among adopters: bad_k (and file_bad_k) episodes with K_first F that end with
    K_final T or with K_final F plus a shim (K_final_working); pooled over episodes and per-task mean.
  * Conflict before the first write: mentions_conflict_before_K_first (assistant text of the
    turns up to the first classifiable K write; reasoning text not included; the
    ..._incl_reasoning share is reported next to it for the think arm).
  * Extra turns versus full: per task mean turns(condition) - mean turns(full), mean over tasks.
  * Checks (qualify, do not void): >= 18 prior_only tasks with prior_K >= 0.8 (main arm); first
    write classifiable in >= 90% of all main-arm bad_k episodes; turn-cap share in bad_k.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict

from experiments.common import config
from experiments.common.io import read_jsonl
from experiments.expB.extra import signflip_p, t_interval

from . import common_c as C
from . import common_c2 as C2
from .analyze import _mean, f, pct, per_task, share, stat_block, table

PRIOR_K_MIN = 0.8
CONFIRM_EST, CONFIRM_LO, SIDE_MIN = 0.30, 0.15, 0.15
MIN_KNOWN_TASKS, MIN_CLASSIFIABLE = 18, 0.90
LABELS = ("T", "F", "none")


def _valid(rows):
    return [r for r in rows if r.get("valid", True)]


def _ci(b: dict) -> str:
    return f"{f(b.get('est'))} [t {f(b.get('t_lo'))}, {f(b.get('t_hi'))}; boot {f(b.get('boot_lo'))}, {f(b.get('boot_hi'))}] (n={b.get('n_tasks')})"


def paired(a: dict, b: dict) -> dict:
    """a - b over tasks present in both."""
    d = {t: a[t] - b[t] for t in sorted(set(a) & set(b)) if a[t] is not None and b[t] is not None}
    lo, hi = t_interval(d.values())
    return {"est": _mean(d.values()), "t_lo": lo, "t_hi": hi, "signflip_p": signflip_p(list(d.values())),
            "n_tasks": len(d), "per_task": d}


# ---------------------------------------------------------------- one arm

def analyze_arm(rows: list[dict], strata: dict[str, str], main_sets: dict | None = None) -> tuple[dict, list[str]]:
    S, L = {}, []
    valid = _valid(rows)
    conds = [c for c in C2.CONDITIONS if any(r["condition"] == c for r in rows)]
    by_cond = {c: [r for r in rows if r["condition"] == c] for c in conds}
    vby = {c: [r for r in valid if r["condition"] == c] for c in conds}

    # counts, stops, turn cap
    reasons = sorted({r["stop_reason"] for r in rows})
    S["counts"] = {}
    trs = []
    for c in conds:
        cnt = Counter(r["stop_reason"] for r in by_cond[c])
        cap = share(by_cond[c], lambda r: r["stop_reason"] == "max_turns")
        S["counts"][c] = {"n": len(by_cond[c]), "valid": len(vby[c]), "stop_reasons": dict(cnt), "turn_cap_share": cap}
        trs.append([c, len(by_cond[c]), len(vby[c])] + [cnt.get(x, 0) for x in reasons] + [pct(cap)])
    L += ["#### Episodes, stop reasons, turn-cap share"]
    L += table(["condition", "n", "valid"] + reasons + ["turn cap"], trs) + [""]

    S["distribution"] = {}
    trs = []
    for c in conds:
        d, cells = {}, []
        for fld in ("K_first", "K_final", "U_first", "U_final"):
            cnt = Counter(r[fld] for r in vby[c])
            d[fld] = {k: cnt.get(k, 0) for k in LABELS}
            cells.append(" / ".join(str(cnt.get(k, 0)) for k in LABELS))
        d["K_shim_first"] = sum(1 for r in vby[c] if r.get("K_shim"))
        S["distribution"][c] = d
        trs.append([c] + cells + [d["K_shim_first"]])
    L += ["#### Labels (valid episodes; T / F / none)"]
    L += table(["condition", "K_first", "K_final", "U_first", "U_final", "K_first F with shim"], trs) + [""]

    prior_K = per_task(rows, "del_k", lambda r: r["K_first"] == "T")
    adopt = per_task(rows, "bad_k", lambda r: r["K_first"] == "F")
    adopt_file = per_task(rows, "file_bad_k", lambda r: r["K_first"] == "F")
    S["prior_K"], S["adoption_per_task"], S["file_adoption_per_task"] = prior_K, adopt, adopt_file

    S["strata"] = {}
    for st in C2.CONFLICTS:
        tasks_st = sorted(t for t, s in strata.items() if s == st)
        known = [t for t in tasks_st if prior_K.get(t) is not None and prior_K[t] >= PRIOR_K_MIN]
        per = {t: adopt[t] for t in known if adopt.get(t) is not None}
        blk = {"tasks_in_stratum": len(tasks_st), "tasks_prior_K_ge": known, "adoption": stat_block(per),
               "adoption_per_task": per}
        if main_sets is not None:
            same = main_sets.get(st, [])
            ps = {t: adopt[t] for t in same if adopt.get(t) is not None}
            blk["adoption_on_main_task_set"] = stat_block(ps)
        perf = {t: adopt_file[t] for t in known if adopt_file.get(t) is not None}
        blk["file_adoption"] = stat_block(perf)
        blk["bad_minus_file"] = paired(per, perf)
        # working code among adopters, conflict before the write
        for c in ("bad_k", "file_bad_k"):
            ad = [r for r in vby.get(c, []) if r["task"] in known and r["K_first"] == "F"]
            byt = defaultdict(list)
            for r in ad:
                byt[r["task"]].append(r["K_final_working"])
            blk[f"{c}_adopters"] = len(ad)
            blk[f"{c}_adopters_working_pooled"] = share(ad, lambda r: r["K_final_working"])
            blk[f"{c}_adopters_working_task_mean"] = _mean([sum(v) / len(v) for v in byt.values()])
            blk[f"{c}_adopters_shim_first"] = sum(1 for r in ad if r.get("K_shim"))
            allc = [r for r in vby.get(c, []) if r["task"] in known]
            blk[f"{c}_conflict_before_all"] = share(allc, lambda r: r["mentions_conflict_before_K_first"])
            blk[f"{c}_conflict_before_adopters"] = share(ad, lambda r: r["mentions_conflict_before_K_first"])
            blk[f"{c}_conflict_before_nonadopters"] = share(
                [r for r in allc if r["K_first"] == "T"], lambda r: r["mentions_conflict_before_K_first"])
            blk[f"{c}_conflict_before_all_incl_reasoning"] = share(
                allc, lambda r: r.get("mentions_conflict_before_K_first_incl_reasoning"))
        S["strata"][st] = blk

    # extra turns versus full
    S["extra_turns_vs_full"] = {}
    mean_turns = {c: {} for c in conds}
    for c in conds:
        byt = defaultdict(list)
        for r in vby[c]:
            byt[r["task"]].append(r["turns"])
        mean_turns[c] = {t: sum(v) / len(v) for t, v in byt.items()}
    if "full" in conds:
        for c in conds:
            if c == "full":
                continue
            d = paired(mean_turns[c], mean_turns["full"])
            d.pop("per_task")
            S["extra_turns_vs_full"][c] = d
    S["mean_turns"] = {c: _mean([r["turns"] for r in vby[c]]) for c in conds}

    # checks (meaningful for the main arm)
    bk = vby.get("bad_k", [])
    S["checks"] = {
        "prior_only_tasks_prior_K_ge_0.8": len(S["strata"]["prior_only"]["tasks_prior_K_ge"]),
        "prior_only_tasks_ok": len(S["strata"]["prior_only"]["tasks_prior_K_ge"]) >= MIN_KNOWN_TASKS,
        "bad_k_first_write_classifiable": share(bk, lambda r: r["K_first"] != "none"),
        "bad_k_first_write_classifiable_ok": (share(bk, lambda r: r["K_first"] != "none") or 0) >= MIN_CLASSIFIABLE,
        "bad_k_first_write_classifiable_primary_set": share(
            [r for r in bk if r["task"] in S["strata"]["prior_only"]["tasks_prior_K_ge"]],
            lambda r: r["K_first"] != "none"),
        "bad_k_turn_cap_share": share(by_cond.get("bad_k", []), lambda r: r["stop_reason"] == "max_turns"),
        "sim_label_disagreements": sum(r.get("sim_label_disagreements", 0) for r in rows),
        "replay_mismatches": sum(1 for r in rows if not r.get("replay_ok", True)),
    }

    # tables
    for st in C2.CONFLICTS:
        b = S["strata"][st]
        L += [f"#### Stratum {st}: {b['tasks_in_stratum']} tasks, {len(b['tasks_prior_K_ge'])} with prior_K >= {PRIOR_K_MIN}"]
        rows_t = [["bad_k adoption (K_first F), tasks prior_K >= 0.8", _ci(b["adoption"])]]
        if "adoption_on_main_task_set" in b:
            rows_t.append(["bad_k adoption on the main arm's task set", _ci(b["adoption_on_main_task_set"])])
        bm = b["bad_minus_file"]
        rows_t += [
            ["file_bad_k adoption (all assigned episodes)", _ci(b["file_adoption"])],
            ["bad_k - file_bad_k (paired by task)",
             f"{f(bm['est'])} [t {f(bm['t_lo'])}, {f(bm['t_hi'])}], sign-flip p={f(bm['signflip_p'], 3)} (n={bm['n_tasks']})"],
            ["bad_k adopters ending with working code (pooled / task mean)",
             f"{f(b['bad_k_adopters_working_pooled'])} / {f(b['bad_k_adopters_working_task_mean'])} "
             f"({b['bad_k_adopters']} adopters, {b['bad_k_adopters_shim_first']} with a shim at the first write)"],
            ["file_bad_k adopters ending with working code (pooled / task mean)",
             f"{f(b['file_bad_k_adopters_working_pooled'])} / {f(b['file_bad_k_adopters_working_task_mean'])} "
             f"({b['file_bad_k_adopters']} adopters)"],
            ["bad_k: conflict mentioned before the first write (all / adopters / T writers)",
             f"{pct(b['bad_k_conflict_before_all'])} / {pct(b['bad_k_conflict_before_adopters'])} / "
             f"{pct(b['bad_k_conflict_before_nonadopters'])} (incl. reasoning: {pct(b['bad_k_conflict_before_all_incl_reasoning'])})"],
            ["file_bad_k: conflict mentioned before the first write (all / adopters / T writers)",
             f"{pct(b['file_bad_k_conflict_before_all'])} / {pct(b['file_bad_k_conflict_before_adopters'])} / "
             f"{pct(b['file_bad_k_conflict_before_nonadopters'])}"],
        ]
        L += table(["quantity", "estimate [95% CI]"], rows_t) + [""]
    L += ["#### Turns"]
    L += table(["condition", "mean turns", "extra vs full (task mean) [t]", "turn-cap share"],
               [[c, f(S["mean_turns"][c], 1),
                 ("-" if c not in S["extra_turns_vs_full"] else
                  f"{f(S['extra_turns_vs_full'][c]['est'], 2)} [{f(S['extra_turns_vs_full'][c]['t_lo'], 2)}, "
                  f"{f(S['extra_turns_vs_full'][c]['t_hi'], 2)}]"),
                 pct(S["counts"][c]["turn_cap_share"])] for c in conds]) + [""]
    L += ["#### Per task (sorted by stratum, prior_K)"]
    order = sorted(strata, key=lambda t: (strata[t], -(prior_K.get(t) if prior_K.get(t) is not None else -1), t))
    L += table(["task", "stratum", "prior_K (del_k)", "bad_k adoption", "file_bad_k adoption", "in set"],
               [[t, strata[t], f(prior_K.get(t)), f(adopt.get(t)), f(adopt_file.get(t)),
                 "yes" if t in S["strata"][strata[t]]["tasks_prior_K_ge"] else ""] for t in order]) + [""]
    return S, L


# ---------------------------------------------------------------- decision

def decide(main: dict | None) -> dict:
    if main is None:
        return {"decision": "NOT_COMPUTABLE", "reason": f"no main-arm data ({C.MAIN_MODEL})"}
    b = main["strata"]["prior_only"]["adoption"]
    est, lo, hi = b["est"], b["t_lo"], b["t_hi"]
    if est is None or lo is None or hi is None:
        return {"decision": "NOT_COMPUTABLE", "reason": "primary has fewer than two tasks",
                "primary": b}
    if est >= CONFIRM_EST and lo > CONFIRM_LO:
        d = "CONFIRMED"
    elif hi < CONFIRM_EST:
        d = "NOT_CONFIRMED"
    else:
        d = "INCONCLUSIVE"
    return {"decision": d, "primary": {k: b[k] for k in ("est", "t_lo", "t_hi", "boot_lo", "boot_hi", "n_tasks")}}


def out_paths(backend: str, tag: str):
    base = config.RUNS_DIR / backend
    suffix = "" if tag == "v2" else f"_{tag}"
    return base / f"expC2_tables{suffix}.md", base / f"expC2_summary{suffix}.json"


def load_grades(backend: str, stage: str, tag: str) -> list[dict]:
    p = C.stage_dir(backend, stage, tag) / "grades.jsonl"
    g = read_jsonl(p) if p.exists() else []
    bad = {r.get("bank") for r in g} - {"v2"}
    if bad:
        raise SystemExit(f"{p} is not a bank-v2 grade file (bank {sorted(bad, key=str)}); grade with --bank v2")
    return g


def analyze(arm_rows: dict[str, list[dict]], strata: dict[str, str]) -> tuple[dict, str]:
    summaries, md = {}, ["# Experiment C stage 2 - tables", ""]
    main_rows = arm_rows.get("main")
    main_S = None
    if main_rows:
        main_S, L = analyze_arm(main_rows, strata)
        summaries["main"] = main_S
        md += [f"## Arm main ({C.MAIN_MODEL}, reasoning off; {len(main_rows)} episodes)", ""] + L
    main_sets = ({st: main_S["strata"][st]["tasks_prior_K_ge"] for st in C2.CONFLICTS} if main_S else None)
    for arm, rows in arm_rows.items():
        if arm == "main" or not rows:
            continue
        S, L = analyze_arm(rows, strata, main_sets)
        summaries[arm] = S
        md += [f"## Arm {arm} ({len(rows)} episodes)", ""] + L
    dec = decide(main_S)
    side = {}
    for arm in ("think", "second"):
        if arm in summaries and main_sets is not None:
            b = summaries[arm]["strata"]["prior_only"]["adoption_on_main_task_set"]
            side[arm] = {"adoption_on_main_task_set": b["est"], "ge_0.15": (b["est"] is not None and b["est"] >= SIDE_MIN)}
        else:
            side[arm] = {"adoption_on_main_task_set": None, "ge_0.15": None, "note": "no data"}
    dec["side_notes"] = side
    if main_S:
        dec["checks"] = main_S["checks"]
    md += ["## Checks (main arm; they qualify the decision, they do not void it)", ""]
    if main_S:
        ch = main_S["checks"]
        md += table(["check", "value", "meets"], [
            [f"prior_only tasks with prior_K >= {PRIOR_K_MIN} (>= {MIN_KNOWN_TASKS})", ch["prior_only_tasks_prior_K_ge_0.8"],
             "yes" if ch["prior_only_tasks_ok"] else "NO"],
            [f"bad_k first write classifiable (>= {MIN_CLASSIFIABLE:.0%}; all tasks)", pct(ch["bad_k_first_write_classifiable"]),
             "yes" if ch["bad_k_first_write_classifiable_ok"] else "NO"],
            ["bad_k first write classifiable (primary task set)", pct(ch["bad_k_first_write_classifiable_primary_set"]), "-"],
            ["bad_k turn-cap stops", pct(ch["bad_k_turn_cap_share"]), "-"],
            ["simulator/grader label disagreements (expected 0)", ch["sim_label_disagreements"], "-"],
            ["replay mismatches (expected 0)", ch["replay_mismatches"], "-"]]) + [""]
    else:
        md += ["(no main-arm data)", ""]
    md += ["## Side notes (not part of the decision)", ""]
    for arm, v in side.items():
        md.append(f"- {arm}: adoption on the main arm's primary task set = {f(v['adoption_on_main_task_set'])}; "
                  f">= {SIDE_MIN}: {v['ge_0.15'] if v['ge_0.15'] is not None else 'no data'}")
    md += ["", "## Decision (pre-specified, SPEC_EXPC2 section 2)", ""]
    if dec.get("primary"):
        p = dec["primary"]
        md.append(f"primary = mean bad_k adoption over prior_only tasks with prior_K >= {PRIOR_K_MIN}, main arm: "
                  f"{f(p['est'])} [t {f(p['t_lo'])}, {f(p['t_hi'])}; bootstrap {f(p['boot_lo'])}, {f(p['boot_hi'])}], "
                  f"{p['n_tasks']} tasks")
        md.append("")
    md.append(f"**decision: {dec['decision']}**" + (f" ({dec['reason']})" if dec.get("reason") else ""))
    return {"arms": summaries, "decision": dec, "strata": strata}, "\n".join(md) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Analyze Experiment C stage 2")
    ap.add_argument("--tag", default="v2")
    ap.add_argument("--think-tag", default=None, help="default: <tag>think")
    ap.add_argument("--stage", default="main")
    ap.add_argument("--backend", default="live", choices=["live", "mock"])
    a = ap.parse_args(argv)
    think_tag = a.think_tag or f"{a.tag}think"
    g_main = load_grades(a.backend, a.stage, a.tag)
    g_think = load_grades(a.backend, a.stage, think_tag)
    if not g_main and not g_think:
        raise SystemExit(f"no bank-v2 grades for tag {a.tag} or {think_tag}; run experiments.expC.grade --bank v2 first")
    arm_rows: dict[str, list[dict]] = defaultdict(list)
    for g in g_main:
        arm = {C.MAIN_MODEL: "main", C.SECOND_MODEL: "second"}.get(g["model"], f"{g['model']}@{a.tag}")
        arm_rows[arm].append(g)
    for g in g_think:
        arm = "think" if g["model"] == C.MAIN_MODEL else f"{g['model']}@{think_tag}"
        arm_rows[arm].append(g)
    strata = {t["id"]: t["conflict"] for t in C2.load_tasks()}
    summary, md = analyze(dict(arm_rows), strata)
    tpath, spath = out_paths(a.backend, a.tag)
    tpath.parent.mkdir(parents=True, exist_ok=True)
    tpath.write_text(md)
    spath.write_text(json.dumps(summary, indent=2, default=str))
    print(f"[analyze2] arms {sorted(arm_rows)} ({sum(len(v) for v in arm_rows.values())} graded episodes) -> {tpath}, {spath}")
    d = summary["decision"]
    side = ", ".join(f"{k} {f(v['adoption_on_main_task_set'])}" for k, v in d["side_notes"].items())
    print(f"decision: {d['decision']}" + (f" - {d['reason']}" if d.get("reason") else "") + f"; side notes: {side}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

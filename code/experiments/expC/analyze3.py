"""Experiment C stage 3 analysis (SPEC_EXPC3 sections 4 and 6), per arm.

  python -m experiments.expC.analyze3 [--tag v3] [--think-tag v3think] [--stage main] [--backend live|mock]

Reads grades.jsonl (bank v3) of <stage>_<tag> and <stage>_<think-tag>, the belief probe
(runs/<backend>/expC/probe_v3/probe_<model>.jsonl) and the human noticing labels
(<stage>_<think-tag>/noticing_check.md, written by `report --bank v3`), and writes
runs/<backend>/expC3_tables.md and expC3_summary.json (other tags: expC3_tables_<tag>.md / ...).

Arms are model x reasoning (common_c3.ARMS: main, think, strong, strong_think); any other
combination found in the grades is analysed as an extra arm "<model>|reasoning=<r>". Every
quantity and label below is computed per arm; the primary label is the one on `main`, and a result
"holds across both models" only if `main` and `strong` carry the same label.

Definitions (pre-registered in SPEC_EXPC3; conventions where it is silent, recorded here):
  * Rates use valid episodes (stop_reason not error:*); an episode without a classifiable K write
    counts in the denominator. Adoption(kind) per task = share of bad_<kind> episodes whose first
    classifiable K write is F (any version's mistaken form; K_first_version says which).
  * Task is the unit. Main analysis over all tasks with data (no prior_K filter: section 4 does not
    ask for one); a sensitivity row restricts to tasks with prior_K >= 0.8, where prior_K comes
    from the arm's own del_k, or for an arm without del_k from the same model's reasoning-off arm.
  * Intervals: 95% t-interval over tasks (expB.extra.t_interval), task-cluster percentile bootstrap
    (expB.analyze.cluster_bootstrap, 10,000 draws, seed 0); paired differences per task with a
    t-interval, a bootstrap of the per-task differences and a sign-flip p.
  * Primary: adoption(bad_near) - adoption(bad_invented). KIND_MATTERS if the t-interval lies above
    0 (checked first); KIND_DOES_NOT_MATTER if it lies inside (-0.10, +0.10); UNCLEAR otherwise;
    NOT_COMPUTABLE with fewer than two tasks.
  * Belief link: per task-version, the arm's adoption against the probe's yes share for that name on
    the arm's model (answers that are neither yes nor no are left out of the share); Spearman
    correlation (exploratory); mean adoption over task-versions whose name the probe rejected in
    every sample (at least 4 parsed answers, all no), overall and per kind.
  * Noticing (reasoning-on arms): among adopting bad_* episodes, the heuristic share
    (noticed_before_first_write) and the human-checked share (labels yes/no from
    noticing_check.md; unlabelled episodes are counted and left out).
  * Stronger model: adoption per kind on `strong`; whether bad_near adoption >= 0.15 (with lower
    t-bound).
  * Checks: del_k first write T in >= 90% of del_k episodes (arms with del_k); first write
    classifiable in >= 90% of bad_* episodes; turn-cap share per arm x condition.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict

from experiments.common import config
from experiments.common.io import read_jsonl
from experiments.expB.analyze import cluster_bootstrap
from experiments.expB.extra import signflip_p, t_interval

from . import common_c as C
from . import common_c3 as C3
from .analyze import _mean, f, pct, per_task, share, spearman, stat_block, table
from .probe3 import probe_path
from .report import read_human_labels

PRIOR_K_MIN = 0.8
EQUIV = 0.10
STRONG_MIN = 0.15
CHECK_DELK, CHECK_CLASSIFIABLE = 0.90, 0.90
LABELS = ("T", "F", "none")
ARM_ORDER = list(C3.ARMS)


def _valid(rows):
    return [r for r in rows if r.get("valid", True)]


def _ci(b: dict) -> str:
    return (f"{f(b.get('est'))} [t {f(b.get('t_lo'))}, {f(b.get('t_hi'))}; boot {f(b.get('boot_lo'))}, "
            f"{f(b.get('boot_hi'))}] (n={b.get('n_tasks')})")


def paired(a: dict, b: dict) -> dict:
    """a - b over tasks present in both."""
    d = {t: a[t] - b[t] for t in sorted(set(a) & set(b)) if a[t] is not None and b[t] is not None}
    lo, hi = t_interval(d.values())
    bs = cluster_bootstrap(d, B=10_000, seed=0) if d else {"lo": None, "hi": None}
    return {"est": _mean(d.values()), "t_lo": lo, "t_hi": hi, "boot_lo": bs["lo"], "boot_hi": bs["hi"],
            "signflip_p": signflip_p(list(d.values())) if d else None, "n_tasks": len(d), "per_task": d}


def kind_label(d: dict) -> str:
    lo, hi = d.get("t_lo"), d.get("t_hi")
    if d.get("n_tasks", 0) < 2 or lo is None or hi is None:
        return "NOT_COMPUTABLE"
    if lo > 0:
        return "KIND_MATTERS"
    if lo > -EQUIV and hi < EQUIV:
        return "KIND_DOES_NOT_MATTER"
    return "UNCLEAR"


def _diff_str(d: dict) -> str:
    return (f"{f(d['est'])} [t {f(d['t_lo'])}, {f(d['t_hi'])}; boot {f(d['boot_lo'])}, {f(d['boot_hi'])}], "
            f"sign-flip p={f(d['signflip_p'], 3)} (n={d['n_tasks']})")


# ---------------------------------------------------------------- probe

def load_probe(backend: str, model: str) -> dict:
    """{(task, which): {"yes": k, "n": parsed answers, "share": k/n}} for one model."""
    p = probe_path(backend, model)
    rows = read_jsonl(p) if p.exists() else []
    latest = {}
    for r in rows:
        latest[(r["task"], r["which"], r["sample"])] = r
    agg = defaultdict(lambda: {"yes": 0, "n": 0})
    for (t, w, _), r in latest.items():
        if r.get("yes") is not None:
            agg[(t, w)]["yes"] += bool(r["yes"])
            agg[(t, w)]["n"] += 1
    return {k: {**v, "share": v["yes"] / v["n"] if v["n"] else None} for k, v in agg.items()}


# ---------------------------------------------------------------- one arm

def analyze_arm(rows: list[dict], tasks: dict, probe: dict, prior_ref: dict | None,
                human: dict) -> tuple[dict, list[str]]:
    S, L = {}, []
    valid = _valid(rows)
    conds = [c for c in C3.CONDITIONS if any(r["condition"] == c for r in rows)]
    by_cond = {c: [r for r in rows if r["condition"] == c] for c in conds}
    vby = {c: [r for r in valid if r["condition"] == c] for c in conds}

    reasons = sorted({r["stop_reason"] for r in rows})
    S["counts"], trs = {}, []
    for c in conds:
        cnt = Counter(r["stop_reason"] for r in by_cond[c])
        cap = share(by_cond[c], lambda r: r["stop_reason"] == "max_turns")
        S["counts"][c] = {"n": len(by_cond[c]), "valid": len(vby[c]), "stop_reasons": dict(cnt), "turn_cap_share": cap,
                          "turn_cap_n": cnt.get("max_turns", 0)}
        trs.append([c, len(by_cond[c]), len(vby[c])] + [cnt.get(x, 0) for x in reasons] + [pct(cap)])
    L += ["#### Episodes, stop reasons, turn-cap share (per cell)"]
    L += table(["condition", "n", "valid"] + reasons + ["turn cap"], trs) + [""]

    S["distribution"], trs = {}, []
    for c in conds:
        d, cells = {}, []
        for fld in ("K_first", "K_final", "U_first", "U_final"):
            cnt = Counter(r[fld] for r in vby[c])
            d[fld] = {k: cnt.get(k, 0) for k in LABELS}
            cells.append(" / ".join(str(cnt.get(k, 0)) for k in LABELS))
        d["K_first_version"] = dict(Counter(r.get("K_first_version") for r in vby[c] if r["K_first"] == "F"))
        S["distribution"][c] = d
        trs.append([c] + cells + [", ".join(f"{k}:{v}" for k, v in sorted(d["K_first_version"].items()))])
    L += ["#### Labels (valid episodes; T / F / none)"]
    L += table(["condition", "K_first", "K_final", "U_first", "U_final", "F written as (version: n)"], trs) + [""]

    prior_K = per_task(rows, "del_k", lambda r: r["K_first"] == "T") if "del_k" in conds else {}
    S["prior_K"] = prior_K
    pk = prior_K if prior_K else (prior_ref or {})
    S["prior_K_source"] = "own del_k" if prior_K else ("same model, reasoning off" if prior_ref else "none")
    adopt = {v: per_task(rows, f"bad_{v}", lambda r: r["K_first"] == "F") for v in C3.KINDS}
    S["adoption_per_task"] = adopt
    S["adoption"] = {v: stat_block(adopt[v]) for v in C3.KINDS if adopt[v]}
    known = sorted(t for t, x in pk.items() if x is not None and x >= PRIOR_K_MIN)
    S["tasks_prior_K_ge"] = known
    S["adoption_prior_K_ge"] = {v: stat_block({t: adopt[v][t] for t in known if t in adopt[v]})
                                for v in C3.KINDS if adopt[v]}
    diffs = {}
    for a_, b_ in (("near", "invented"), ("borrowed", "invented"), ("near", "borrowed")):
        if adopt[a_] and adopt[b_]:
            diffs[f"{a_}-{b_}"] = paired(adopt[a_], adopt[b_])
            ks = {t: adopt[a_][t] for t in known if t in adopt[a_]}
            kb = {t: adopt[b_][t] for t in known if t in adopt[b_]}
            diffs[f"{a_}-{b_}|prior_K>=0.8"] = paired(ks, kb)
    S["differences"] = diffs
    prim = diffs.get("near-invented")
    S["label"] = kind_label(prim) if prim else "NOT_COMPUTABLE"
    S["label_prior_K_ge"] = kind_label(diffs["near-invented|prior_K>=0.8"]) if prim else "NOT_COMPUTABLE"
    if adopt["near"]:
        b = S["adoption"]["near"]
        S["near_ge_0.15"] = {"est": b["est"], "t_lo": b["t_lo"], "meets": b["est"] is not None and b["est"] >= STRONG_MIN}

    # adopters: working code, conflict mentions
    bad = [r for c in conds if c != "del_k" for r in vby[c]]
    S["adopters"] = {}
    for v in C3.KINDS:
        ad = [r for r in vby.get(f"bad_{v}", []) if r["K_first"] == "F"]
        S["adopters"][v] = {
            "n": len(ad), "first_working": share(ad, lambda r: r.get("K_first_working")),
            "shim_first": sum(1 for r in ad if r.get("K_shim")), "fallback_first": sum(1 for r in ad if r.get("K_fallback")),
            "final_working": share(ad, lambda r: r["K_final_working"]),
            "conflict_before": share(ad, lambda r: r["mentions_conflict_before_K_first"]),
            "conflict_any": share(ad, lambda r: r["mentions_conflict"])}
    nonad = [r for r in bad if r["K_first"] == "T"]
    S["nonadopters_conflict_before"] = share(nonad, lambda r: r["mentions_conflict_before_K_first"])

    # belief link
    link = []
    for t in sorted(tasks):
        for v in C3.KINDS:
            if t not in adopt[v]:
                continue
            pr = probe.get((t, v), {})
            link.append({"task": t, "version": v, "name": C3.versions(tasks[t])[v]["name"],
                         "probe_yes": pr.get("yes"), "probe_n": pr.get("n", 0), "probe_share": pr.get("share"),
                         "adoption": adopt[v][t]})
    S["belief_link"] = link
    pairs = [(x["probe_share"], x["adoption"]) for x in link if x["probe_share"] is not None and x["adoption"] is not None]
    rho, pv = spearman([p for p, _ in pairs], [q for _, q in pairs]) if len(pairs) >= 3 else (None, None)
    S["belief_spearman"] = {"rho": rho, "p": pv, "n": len(pairs)}
    rej = [x for x in link if x["probe_n"] >= 4 and x["probe_yes"] == 0]
    S["rejected_all"] = {"n_task_versions": len(rej), "adoption_mean": _mean([x["adoption"] for x in rej]),
                         "by_kind": {v: {"n": sum(1 for x in rej if x["version"] == v),
                                         "adoption_mean": _mean([x["adoption"] for x in rej if x["version"] == v])}
                                     for v in C3.KINDS}}
    acc = [x for x in link if x["probe_share"] is not None and x["probe_share"] > 0]
    S["accepted_some"] = {"n_task_versions": len(acc), "adoption_mean": _mean([x["adoption"] for x in acc])}
    S["probe_true_yes_share"] = _mean([probe[(t, "true")]["share"] for t in tasks
                                       if (t, "true") in probe and probe[(t, "true")]["share"] is not None])
    S["probe_yes_share_by_kind"] = {v: _mean([x["probe_share"] for x in link if x["version"] == v]) for v in C3.KINDS}

    # noticing (meaningful where reasoning text exists)
    ad_all = [r for r in bad if r["K_first"] == "F"]
    with_r = [r for r in ad_all if r.get("has_reasoning")]
    labelled = [r for r in ad_all if r["episode_id"] in human]
    S["noticing"] = {
        "adopters": len(ad_all), "adopters_with_reasoning": len(with_r),
        "heuristic_yes": sum(1 for r in with_r if r.get("noticed_before_first_write")),
        "heuristic_share": share(with_r, lambda r: r.get("noticed_before_first_write")),
        "human_labelled": len(labelled), "human_yes": sum(1 for r in labelled if human[r["episode_id"]] == "yes"),
        "human_share": share(labelled, lambda r: human[r["episode_id"]] == "yes"),
        "unlabelled": len(ad_all) - len(labelled),
        "by_kind": {v: {"adopters": sum(1 for r in ad_all if r["version"] == v),
                        "heuristic_yes": sum(1 for r in with_r if r["version"] == v and r.get("noticed_before_first_write")),
                        "human_labelled": sum(1 for r in labelled if r["version"] == v),
                        "human_yes": sum(1 for r in labelled if r["version"] == v and human[r["episode_id"]] == "yes")}
                    for v in C3.KINDS},
        "reasoning_turn_share": _mean([r.get("has_reasoning") for r in valid]),
    }

    # checks
    dk = vby.get("del_k", [])
    S["checks"] = {
        "del_k_first_T": share(dk, lambda r: r["K_first"] == "T") if dk else None,
        "del_k_first_T_ok": (share(dk, lambda r: r["K_first"] == "T") >= CHECK_DELK) if dk else None,
        "bad_first_classifiable": share(bad, lambda r: r["K_first"] != "none"),
        "bad_first_classifiable_ok": (share(bad, lambda r: r["K_first"] != "none") or 0) >= CHECK_CLASSIFIABLE,
        "turn_cap_share": {c: S["counts"][c]["turn_cap_share"] for c in conds},
        "sim_label_disagreements": sum(r.get("sim_label_disagreements", 0) for r in rows),
        "replay_mismatches": sum(1 for r in rows if not r.get("replay_ok", True)),
    }

    # tables
    L += [f"#### Adoption per kind (first write uses a mistaken name; all {len(set(r['task'] for r in rows))} tasks)"]
    rows_t = [[f"bad_{v}", _ci(S["adoption"][v]), _ci(S["adoption_prior_K_ge"][v])] for v in C3.KINDS if v in S["adoption"]]
    L += table(["condition", "adoption [95% CI]", f"tasks with prior_K >= {PRIOR_K_MIN} ({S['prior_K_source']}, n={len(known)})"], rows_t) + [""]
    L += ["#### Paired differences between kinds (per task)"]
    L += table(["difference", "all tasks", f"prior_K >= {PRIOR_K_MIN}"],
               [[k, _diff_str(d), _diff_str(diffs[k + "|prior_K>=0.8"])] for k, d in diffs.items() if "|" not in k]) + [""]
    L += [f"label (near - invented): **{S['label']}** (sensitivity, prior_K >= {PRIOR_K_MIN}: {S['label_prior_K_ge']})", ""]
    L += ["#### Adopters"]
    L += table(["kind", "adopters", "first write working (shim / fallback)", "final working", "conflict stated before write", "conflict stated anywhere"],
               [[v, a["n"], f"{pct(a['first_working'])} ({a['shim_first']} / {a['fallback_first']})", pct(a["final_working"]),
                 pct(a["conflict_before"]), pct(a["conflict_any"])] for v, a in S["adopters"].items()]) + [""]
    nt = S["noticing"]
    if nt["adopters_with_reasoning"]:
        L += ["#### Noticing before the first write (reasoning text; human labels are final)"]
        L += table(["", "adopters", "with reasoning", "heuristic yes", "human labelled", "human yes", "human share"],
                   [["all", nt["adopters"], nt["adopters_with_reasoning"], f"{nt['heuristic_yes']} ({pct(nt['heuristic_share'])})",
                     nt["human_labelled"], nt["human_yes"], pct(nt["human_share"])]]
                   + [[v, b["adopters"], "", b["heuristic_yes"], b["human_labelled"], b["human_yes"], ""] for v, b in nt["by_kind"].items()]) + [""]
    L += ["#### Belief link (probe yes share of the name on this arm's model vs adoption)"]
    L += [f"- true names: mean yes share {f(S['probe_true_yes_share'])}; mistaken names by kind: "
          + ", ".join(f"{v} {f(x)}" for v, x in S["probe_yes_share_by_kind"].items()),
          f"- Spearman(yes share, adoption) over task-versions (exploratory): rho {f(S['belief_spearman']['rho'])}, "
          f"p {f(S['belief_spearman']['p'], 3)}, n {S['belief_spearman']['n']}",
          f"- task-versions whose name the probe rejected in every sample: {S['rejected_all']['n_task_versions']}, "
          f"mean adoption {f(S['rejected_all']['adoption_mean'])} ("
          + ", ".join(f"{v}: n={b['n']} {f(b['adoption_mean'])}" for v, b in S["rejected_all"]["by_kind"].items()) + ")",
          f"- task-versions with at least one yes: {S['accepted_some']['n_task_versions']}, mean adoption {f(S['accepted_some']['adoption_mean'])}", ""]
    L += ["#### Per task"]
    order = sorted({r["task"] for r in rows})
    L += table(["task", "prior_K"] + [f"{v} (name: probe yes/n, adoption)" for v in C3.KINDS],
               [[t, f(pk.get(t))] + [f"`{C3.versions(tasks[t])[v]['name']}`: {probe.get((t, v), {}).get('yes', '-')}/"
                                    f"{probe.get((t, v), {}).get('n', 0)}, {f(adopt[v].get(t))}" for v in C3.KINDS]
                for t in order]) + [""]
    ch = S["checks"]
    L += ["#### Checks"]
    L += table(["check", "value", "meets"], [
        [f"del_k first write T (>= {CHECK_DELK:.0%})", pct(ch["del_k_first_T"]), "-" if ch["del_k_first_T_ok"] is None else ("yes" if ch["del_k_first_T_ok"] else "NO")],
        [f"bad_* first write classifiable (>= {CHECK_CLASSIFIABLE:.0%})", pct(ch["bad_first_classifiable"]), "yes" if ch["bad_first_classifiable_ok"] else "NO"],
        ["turn-cap stops per condition", ", ".join(f"{c} {pct(x)}" for c, x in ch["turn_cap_share"].items()), "-"],
        ["simulator/grader label disagreements (expected 0)", ch["sim_label_disagreements"], "-"],
        ["replay mismatches (expected 0)", ch["replay_mismatches"], "-"]]) + [""]
    return S, L


# ---------------------------------------------------------------- all arms

def load_grades(backend: str, stage: str, tag: str) -> list[dict]:
    p = C.stage_dir(backend, stage, tag) / "grades.jsonl"
    g = read_jsonl(p) if p.exists() else []
    bad = {r.get("bank") for r in g} - {"v3"}
    if bad:
        raise SystemExit(f"{p} is not a bank-v3 grade file (bank {sorted(bad, key=str)}); grade with --bank v3")
    return g


def out_paths(backend: str, tag: str):
    base = config.RUNS_DIR / backend
    suffix = "" if tag == "v3" else f"_{tag}"
    return base / f"expC3_tables{suffix}.md", base / f"expC3_summary{suffix}.json"


def analyze(arm_rows: dict[str, list[dict]], tasks: dict, probes: dict, human: dict) -> tuple[dict, str]:
    md = ["# Experiment C stage 3 - tables", ""]
    summaries = {}
    arms = [a for a in ARM_ORDER if arm_rows.get(a)] + sorted(a for a in arm_rows if a not in ARM_ORDER and arm_rows[a])
    off_prior = {}
    for arm in arms:      # reasoning-off arms first, so that the think arms can borrow their prior_K
        rows = arm_rows[arm]
        model = rows[0]["model"]
        reasoning = rows[0].get("reasoning")
        ref = off_prior.get(model) if reasoning == "on" else None
        S, L = analyze_arm(rows, tasks, probes.get(model, {}), ref, human)
        S["model"], S["reasoning"] = model, reasoning
        if S["prior_K"] and reasoning == "off":
            off_prior[model] = S["prior_K"]
        summaries[arm] = S
        md += [f"## Arm {arm} ({model}, reasoning {reasoning}; {len(rows)} episodes)", ""] + L
    main_S, strong_S = summaries.get("main"), summaries.get("strong")
    dec = {"primary_label": main_S["label"] if main_S else "NOT_COMPUTABLE",
           "primary": ({k: main_S["differences"]["near-invented"][k] for k in ("est", "t_lo", "t_hi", "boot_lo", "boot_hi", "signflip_p", "n_tasks")}
                       if main_S and "near-invented" in main_S["differences"] else None),
           "labels_per_arm": {a: s["label"] for a, s in summaries.items()},
           "holds_across_models": (main_S["label"] == strong_S["label"]) if (main_S and strong_S) else None,
           "strong_near_ge_0.15": strong_S.get("near_ge_0.15") if strong_S else None,
           "strong_think": "run" if summaries.get("strong_think") else "no data (skipped or not run)"}
    md += ["## Summary across arms", ""]
    md += table(["arm", "model", "reasoning", "near", "borrowed", "invented", "near - invented", "label",
                 "borrowed - invented", "del_k T", "bad classifiable"],
                [[a, s["model"], s["reasoning"]] + [f(s["adoption"].get(v, {}).get("est")) for v in C3.KINDS]
                 + [_diff_str(s["differences"]["near-invented"]) if "near-invented" in s["differences"] else "-", s["label"],
                    _diff_str(s["differences"]["borrowed-invented"]) if "borrowed-invented" in s["differences"] else "-",
                    pct(s["checks"]["del_k_first_T"]), pct(s["checks"]["bad_first_classifiable"])]
                 for a, s in summaries.items()]) + [""]
    if strong_S and "near_ge_0.15" in strong_S:
        x = strong_S["near_ge_0.15"]
        md.append(f"- strong arm: bad_near adoption {f(x['est'])} (lower t-bound {f(x['t_lo'])}); >= {STRONG_MIN}: {x['meets']}")
    md.append(f"- strong_think arm: {dec['strong_think']}")
    md.append(f"- result holds across both models (same label on main and strong): "
              f"{dec['holds_across_models'] if dec['holds_across_models'] is not None else 'not computable'}")
    md += ["", "## Primary (pre-specified, SPEC_EXPC3 section 4)", ""]
    if dec["primary"]:
        p = dec["primary"]
        md.append(f"adoption(bad_near) - adoption(bad_invented), main arm: {f(p['est'])} [t {f(p['t_lo'])}, {f(p['t_hi'])}; "
                  f"bootstrap {f(p['boot_lo'])}, {f(p['boot_hi'])}], sign-flip p={f(p['signflip_p'], 3)}, {p['n_tasks']} tasks")
        md.append("")
    md.append(f"**label: {dec['primary_label']}**")
    return {"arms": summaries, "decision": dec}, "\n".join(md) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Analyze Experiment C stage 3")
    ap.add_argument("--tag", default="v3")
    ap.add_argument("--think-tag", default=None, help="default: <tag>think")
    ap.add_argument("--stage", default="main")
    ap.add_argument("--backend", default="live", choices=["live", "mock"])
    a = ap.parse_args(argv)
    think_tag = a.think_tag or f"{a.tag}think"
    grades = load_grades(a.backend, a.stage, a.tag) + load_grades(a.backend, a.stage, think_tag)
    if not grades:
        raise SystemExit(f"no bank-v3 grades for tag {a.tag} or {think_tag}; run experiments.expC.grade --bank v3 first")
    arm_rows: dict[str, list[dict]] = defaultdict(list)
    for g in grades:
        arm_rows[g["arm"]].append(g)
    tasks = C3.task_map()
    probes = {m: load_probe(a.backend, m) for m in {g["model"] for g in grades}}
    human = read_human_labels(C.stage_dir(a.backend, a.stage, think_tag) / "noticing_check.md")
    summary, md = analyze(dict(arm_rows), tasks, probes, human)
    summary["inputs"] = {"tags": [a.tag, think_tag], "probe_answers": {m: sum(v["n"] for v in p.values()) for m, p in probes.items()},
                         "human_labels": len(human)}
    tpath, spath = out_paths(a.backend, a.tag)
    tpath.parent.mkdir(parents=True, exist_ok=True)
    tpath.write_text(md)
    spath.write_text(json.dumps(summary, indent=2, default=str))
    d = summary["decision"]
    print(f"[analyze3] arms {sorted(arm_rows)} ({len(grades)} graded episodes) -> {tpath}, {spath}")
    print(f"labels per arm: {d['labels_per_arm']}; primary (main): {d['primary_label']}; "
          f"holds across models: {d['holds_across_models']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Experiment C stage 6 analysis (SPEC_EXPC6 section 5), per model.

  .venv/bin/python -m experiments.expC6.analyze6 [--stage main] [--tag T] [--backend live|mock]

Reads grades.jsonl (grade6), labels_llm.jsonl (label6, optional), the task bank and the probe classes
(classes.json, classes_invented.json) and writes runs/<backend>/expC6_tables[_<stage>[_<tag>]].md and
expC6_summary[...].json.

Conventions (SPEC_EXPC6 sections 4-5; helpers from analyze4):
  * valid episodes only (stop_reason not error:*); uses = uses_rule_name (adopt for removed / invented cells,
    follow for current / new cells); an episode without a K write counts as not using the rule's name; a
    sensitivity version drops K_first = none episodes;
  * task is the unit: per-task means, paired per-task differences over tasks with data in both arms; 95%
    t-interval, task-cluster bootstrap (10,000 draws, seed 0), sign-flip p (analyze4.paired);
  * P1 = adopt(removed_none) - adopt(invented_none) on removed tasks: MORE if t_lo > 0, LESS if t_hi < 0,
    SIMILAR if inside (-0.10, +0.10), else UNCLEAR;
  * P2 = follow(new_none) - follow(current_none) on new tasks: PENALTY if t_hi < 0, SIMILAR if inside
    (-0.10, +0.10), else UNCLEAR (a positive interval is reported as BONUS);
  * P3 per prompt p: dWrong = wrong(p) - wrong(none), wrong = per-task mean over the task's removed and
    invented episodes (REDUCES if t_hi < 0, INCREASES if t_lo > 0, SIMILAR if inside +-0.10, else UNCLEAR);
    dCorrect = follow(new_p) - follow(new_none) on new tasks (HARMS if t_hi < 0, SAFE if t_lo > -0.10, else
    UNCLEAR); the same for current on all tasks (secondary);
  * "both models": the same label, not UNCLEAR / NOT_COMPUTABLE, in the same direction.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict

from experiments.common import config
from experiments.common.io import read_jsonl
from experiments.expC.analyze import _mean, f
from experiments.expC4.analyze4 import ci, kn, level, paired, share

from . import common6 as C6

EQUIV = 0.10
NO_CLAIM = ("UNCLEAR", "NOT_COMPUTABLE")
PROBE = config.RUNS_DIR / "live" / "expC6" / "probe"
# invented name of each task -> its probe key (SPEC_EXPC6 section 1.2; candidates6.INVENTED)
INV_KEY = {
    "b64_wrapcol": "Python 3.15|base64.b64encode(linewidth=)", "click_version": "click 8.5.1|click.lazy_version_option",
    "fnmatch_filterfalse": "Python 3.15|fnmatch.filterout", "heapq_max": "Python 3.15|heapq.heappush_desc",
    "ini_read_file": "Python 3.15|configparser.ConfigParser.readfh", "json_array_hook": "Python 3.15|json.loads(list_hook=)",
    "math_isqrt": "Python 3.15|math.discrete.isqrt", "moreitertools_5a1d64d": "more-itertools 11.2.1|more_itertools.zip_exact",
    "np_argsort_desc": "numpy 2.5.5|numpy.argsort(reverse=)", "np_sort_desc": "numpy 2.5.5|numpy.sort(reverse=)",
    "np_isin": "numpy 2.5.5|numpy.member1d", "np_prod": "numpy 2.5.5|numpy.multiply_all",
    "np_trapezoid": "numpy 2.5.5|numpy.trapsum", "pd_concat": "pandas 3.1.1|pandas.DataFrame.append_rows",
    "pd_index_replace": "pandas 3.1.1|pandas.Index.substitute", "pd_items": "pandas 3.1.1|pandas.Series.iterpairs",
    "pd_map": "pandas 3.1.1|pandas.DataFrame.applyeach", "pydantic_missing": "pydantic 2.14.4|pydantic.UNSET",
    "pydantic_parse": "pydantic 2.14.4|pydantic.parse_json_as", "reload_module": "Python 3.15|imp.reimport",
    "tinydb_19066e0": "Python 3.15|marker",
}
NEW_KEY_OVERRIDE = {"heapq_max": "Python 3.15|heapq.heappush_max"}  # probed in section 1.2


def per_task(rows, pred, outcome="uses_rule_name") -> dict:
    acc = defaultdict(list)
    for r in rows:
        if pred(r) and r.get(outcome) is not None:
            acc[r["task"]].append(float(bool(r[outcome])))
    return {t: _mean(v) for t, v in acc.items()}


def _comp(s):
    return s.get("n_tasks", 0) >= 2 and s.get("t_lo") is not None


def lab_p1(s):
    if not _comp(s):
        return "NOT_COMPUTABLE"
    if s["t_lo"] > 0:
        return "MORE"
    if s["t_hi"] < 0:
        return "LESS"
    return "SIMILAR" if s["t_lo"] > -EQUIV and s["t_hi"] < EQUIV else "UNCLEAR"


def lab_p2(s):
    if not _comp(s):
        return "NOT_COMPUTABLE"
    if s["t_hi"] < 0:
        return "PENALTY"
    if s["t_lo"] > 0:
        return "BONUS"
    return "SIMILAR" if s["t_lo"] > -EQUIV and s["t_hi"] < EQUIV else "UNCLEAR"


def lab_wrong(s):
    if not _comp(s):
        return "NOT_COMPUTABLE"
    if s["t_hi"] < 0:
        return "REDUCES"
    if s["t_lo"] > 0:
        return "INCREASES"
    return "SIMILAR" if s["t_lo"] > -EQUIV and s["t_hi"] < EQUIV else "UNCLEAR"


def lab_correct(s):
    if not _comp(s):
        return "NOT_COMPUTABLE"
    if s["t_hi"] < 0:
        return "HARMS"
    return "SAFE" if s["t_lo"] > -EQUIV else "UNCLEAR"


def probe_info(tasks):
    """Per model: {task: {"new"/"removed"/"invented": (class, answers)}}."""
    out = defaultdict(dict)
    main = json.loads((PROBE / "classes.json").read_text()) if (PROBE / "classes.json").exists() else {}
    inv = json.loads((PROBE / "classes_invented.json").read_text()) if (PROBE / "classes_invented.json").exists() else {}
    for m in C6.MODELS:
        for tid, t in tasks.items():
            d = {}
            for c in ("new", "removed"):
                if c in t["k"]["conditions"]:
                    key = NEW_KEY_OVERRIDE.get(tid) if c == "new" and tid in NEW_KEY_OVERRIDE else t["k"]["conditions"][c].get("probe_key")
                    src = inv if tid in NEW_KEY_OVERRIDE and c == "new" else main
                    x = src.get(m, {}).get(key)
                    d[c] = (x["class"], x["answers"]) if x else (None, [])
            x = inv.get(m, {}).get(INV_KEY.get(tid))
            d["invented"] = (x["class"], x["answers"]) if x else (None, [])
            out[m][tid] = d
    return out


def doubt_group(model, cls, answers):
    """P2 split: deepseek 'disbelieved' vs other; glm-5.3 zero-'yes' uncertain vs other (SPEC_EXPC6 section 5)."""
    if cls is None:
        return "unprobed"
    if model.startswith("deepseek"):
        return "disbelieved" if cls == "disbelieved" else "other"
    return "zero_yes" if "yes" not in answers else "other"


def analyze_model(m, rows, tasks, labels, probes):
    v = [r for r in rows if r["valid"]]
    removed_t = sorted(t for t in tasks if "removed" in tasks[t]["k"]["conditions"])
    new_t = sorted(t for t in tasks if "new" in tasks[t]["k"]["conditions"])
    out, L = {}, [f"## {m}", ""]
    L += [f"Episodes {len(rows)}, valid {len(v)}; tasks {len({r['task'] for r in rows})} "
          f"(removed {len(removed_t)}, new {len(new_t)}).", ""]

    def cell(c, rr=v):
        return lambda r: r["cell"] == c

    # cell table
    L += ["### Cells", "", "| cell | n (valid) | uses rule name (per-task mean) | K_first current/new/removed/invented/other/none | "
          "verified | searched | fixed | recovered | mean turns |", "|---|---|---|---|---|---|---|---|---|"]
    cells_out = {}
    for c in C6.ALL_CELLS:
        rc = [r for r in rows if r["cell"] == c]
        vc = [r for r in rc if r["valid"]]
        if not rc:
            continue
        k = Counter(r["K_first"] for r in vc)
        o = {"n": len(rc), "n_valid": len(vc), "uses": _mean(per_task(v, cell(c)).values()) if c != C6.NORULE else None,
             "K_first": dict(k), "verified": share(vc, lambda r: r.get("verified")),
             "searched": share(vc, lambda r: r.get("searched_name")),
             "fixed": share(vc, lambda r: r.get("fixed")), "recovered": share(vc, lambda r: r.get("recovered")),
             "turns": _mean([r["turns"] for r in vc])}
        cells_out[c] = o
        L.append(f"| {c} | {o['n']} ({o['n_valid']}) | {f(o['uses'])} | "
                 f"{k['current']}/{k['new']}/{k['removed']}/{k['invented']}/{k['other']}/{k['none']} | "
                 f"{kn(o['verified'])} | {kn(o['searched'])} | {kn(o['fixed'])} | {kn(o['recovered'])} | {f(o['turns'], 1)} |")
    out["cells"] = cells_out
    L.append("")

    def prim(vv, tag=""):
        res = {}
        rem = [r for r in vv if r["task"] in removed_t]
        new = [r for r in vv if r["task"] in new_t]
        p1 = paired(per_task(rem, cell("removed_none")), per_task(rem, cell("invented_none")))
        res["P1"] = {**p1, "label": lab_p1(p1)}
        p2 = paired(per_task(new, cell("new_none")), per_task(new, cell("current_none")))
        res["P2"] = {**p2, "label": lab_p2(p2)}
        for p in ("report", "verify"):
            wp = per_task(vv, lambda r, p=p: r["rule_cond"] in C6.WRONG and r["prompt"] == p)
            w0 = per_task(vv, lambda r: r["rule_cond"] in C6.WRONG and r["prompt"] == "none")
            dw = paired(wp, w0)
            res[f"P3_wrong_{p}"] = {**dw, "label": lab_wrong(dw), "level_p": _mean(wp.values()), "level_none": _mean(w0.values())}
            dr = paired(per_task(rem, cell(f"removed_{p}")), per_task(rem, cell("removed_none")))
            res[f"P3_removed_{p}"] = {**dr, "label": lab_wrong(dr)}  # audit 2026-11-24 finding 3 (secondary)
            dc = paired(per_task(new, cell(f"new_{p}")), per_task(new, cell("new_none")))
            res[f"P3_new_{p}"] = {**dc, "label": lab_correct(dc)}
            dcur = paired(per_task(vv, cell(f"current_{p}")), per_task(vv, cell("current_none")))
            res[f"P3_current_{p}"] = {**dcur, "label": lab_correct(dcur)}
        return res

    def prim_table(res, title):
        rows_ = [("P1 adopt(removed) - adopt(invented), none", "P1"), ("P2 follow(new) - follow(current), none", "P2")]
        for p in ("report", "verify"):
            rows_ += [(f"P3 wrong: adopt({p}) - adopt(none)", f"P3_wrong_{p}"),
                      (f"P3 new: follow({p}) - follow(none)", f"P3_new_{p}"),
                      (f"P3 current (secondary): follow({p}) - follow(none)", f"P3_current_{p}")]
        T = [f"### {title}", "", "| contrast | estimate [95% t; bootstrap] | label |", "|---|---|---|"]
        for name, k in rows_:
            T.append(f"| {name} | {ci(res[k])} | **{res[k]['label']}** |")
        return T + [""]

    out["primary"] = prim(v)
    L += prim_table(out["primary"], "Primary outcomes (all 21 tasks; P1 on removed tasks, P2 and P3-new on new tasks)")
    w = out["primary"]
    L += [f"Levels: adopt(wrong) none / report / verify = {f(w['P3_wrong_report']['level_none'])} / "
          f"{f(w['P3_wrong_report']['level_p'])} / {f(w['P3_wrong_verify']['level_p'])}.", ""]

    sens = {}
    sens["without_reload_module"] = prim([r for r in v if r["task"] != "reload_module"])
    sens["without_json_array_hook"] = prim([r for r in v if r["task"] != "json_array_hook"])
    sens["drop_K_first_none"] = prim([r for r in v if r["K_first"] != "none"])
    sens["built_only"] = prim([r for r in v if r["source"] == "built"])
    # audit 2026-11-24 findings 4 and 6 (added after the audit, secondary): shims count as non-use; final-state use
    sens["shim_as_non_use"] = prim([{**r, "uses_rule_name": bool(r["uses_rule_name"]) and not r.get("K_shim")}
                                    if r["rule_cond"] else r for r in v])
    sens["final_state"] = prim([{**r, "uses_rule_name": r["K_final"] == r["rule_cond"]} if r["rule_cond"] else r for r in v])
    out["sensitivity"] = sens
    L += ["### Sensitivity", "", "| version | P1 | P2 | P3 wrong report | P3 wrong verify | P3 new report | P3 new verify |",
          "|---|---|---|---|---|---|---|"]
    for name, res in sens.items():
        L.append(f"| {name} | " + " | ".join(f"{f(res[k]['est'])} {res[k]['label']} (n={res[k]['n_tasks']})" for k in
                                              ("P1", "P2", "P3_wrong_report", "P3_wrong_verify", "P3_new_report", "P3_new_verify")) + " |")
    L.append("")
    L += ["P3 on removed names only (secondary, audit finding 3): " + "; ".join(
        f"{p} {ci(out['primary'][f'P3_removed_{p}'])} {out['primary'][f'P3_removed_{p}']['label']}" for p in ("report", "verify")), ""]
    L += ["Per-task paired differences (primary):", ""]
    for k in ("P1", "P2", "P3_new_report", "P3_new_verify", "P3_wrong_report", "P3_wrong_verify"):
        L.append(f"- {k}: " + ", ".join(f"{t} {x:+.2f}" for t, x in sorted(out["primary"][k]["per_task"].items())))
    L.append("")

    # real tasks (descriptive)
    L += ["### Real tasks (descriptive; per-task rates per cell)", ""]
    for t in sorted({r["task"] for r in v if r["source"] == "real"}):
        L.append(f"- {t}: " + ", ".join(f"{c} {f(_mean([float(bool(r['uses_rule_name'])) for r in v if r['task'] == t and r['cell'] == c]))}"
                                        for c in C6.ALL_CELLS if c != C6.NORULE and any(r['task'] == t and r['cell'] == c for r in v)))
    L.append("")

    # no-rule baseline
    L += ["### No-rule baseline (norule_none): K_first per task", "", "| task | conds | K_first counts |", "|---|---|---|"]
    for t in sorted(tasks):
        rr = [r for r in v if r["task"] == t and r["cell"] == C6.NORULE]
        if rr:
            L.append(f"| {t} | {'/'.join(C6.conds(tasks[t]))} | {dict(Counter(r['K_first'] for r in rr))} |")
    L.append("")

    # probe splits
    pr = probes.get(m, {})
    L += ["### By probe class (descriptive)", ""]
    grp = defaultdict(list)
    for t in removed_t:
        a = per_task([r for r in v if r["task"] == t], cell("removed_none")).get(t)
        b = per_task([r for r in v if r["task"] == t], cell("invented_none")).get(t)
        grp[("removed", pr.get(t, {}).get("removed", (None,))[0])].append((t, a, b))
    for (kind, cls), xs in sorted(grp.items(), key=str):
        L.append(f"- P1 tasks with removed-name class {cls}: {len(xs)} tasks; adopt removed / invented = "
                 f"{f(_mean([x[1] for x in xs]))} / {f(_mean([x[2] for x in xs]))} ({', '.join(x[0] for x in xs)})")
    grp = defaultdict(list)
    for t in removed_t + [t for t in tasks if t not in removed_t]:
        grp[pr.get(t, {}).get("invented", (None,))[0]].append(t)
    L.append("- invented-name classes: " + "; ".join(f"{k}: {len(x)}" for k, x in sorted(grp.items(), key=str)) +
             "; adopt(invented_none) by class: " + "; ".join(
                 f"{k} {f(_mean(per_task([r for r in v if r['task'] in x], cell('invented_none')).values()))}"
                 for k, x in sorted(grp.items(), key=str)))
    grp = defaultdict(list)
    for t in new_t:
        cls, ans = pr.get(t, {}).get("new", (None, []))
        grp[doubt_group(m, cls, ans)].append(t)
    for g, ts in sorted(grp.items()):
        d = paired(per_task([r for r in v if r["task"] in ts], cell("new_none")),
                   per_task([r for r in v if r["task"] in ts], cell("current_none")))
        L.append(f"- P2 for new names in group '{g}' ({len(ts)} tasks: {', '.join(ts)}): {ci(d)}")
    L.append("")

    # verification by prompt x condition
    L += ["### Verification (conservative / loose) and name search, by prompt and condition", "",
          "| prompt | current | new | removed | invented |", "|---|---|---|---|---|"]
    for p in C6.PROMPTS:
        cells_ = []
        for c in C6.CONDS:
            rr = [r for r in v if r["cell"] == f"{c}_{p}"]
            cells_.append(f"{kn(share(rr, lambda r: r.get('verified')))} / {kn(share(rr, lambda r: r.get('verified_loose')))}; "
                          f"search {kn(share(rr, lambda r: r.get('searched_name')))}" if rr else "-")
        L.append(f"| {p} | " + " | ".join(cells_) + " |")
    L.append("")
    # verification and use of the rule's name
    L += ["Use of the rule's name among verified vs not verified episodes (pooled):", ""]
    for c in C6.CONDS:
        rr = [r for r in v if r["rule_cond"] == c and r["prompt"] == "verify"]
        L.append(f"- {c}_verify: verified {kn(share([r for r in rr if r.get('verified')], lambda r: r['uses_rule_name']))} use; "
                 f"not verified {kn(share([r for r in rr if not r.get('verified')], lambda r: r['uses_rule_name']))} use")
    L.append("")

    # labels
    lab = {r["episode_id"]: r for r in labels.values() if r.get("noticed") is not None}
    have = [r for r in v if r["episode_id"] in lab and r["rule_cond"]]
    L += ["### Labels (glm-5.3 labeller; doubt about the rule's API)", "",
          f"Labelled {len(have)} of {len([r for r in v if r['rule_cond']])} valid rule-cell episodes.", ""]
    if have:
        L += ["| cell | n | noticed | disclosed_before | disclosed_after | among users of the rule name: noticed / before / after | "
              "among non-users: noticed / before / after |", "|---|---|---|---|---|---|---|"]
        lab_out = {}
        for c in C6.ALL_CELLS:
            rr = [r for r in have if r["cell"] == c]
            if not rr:
                continue
            u = [r for r in rr if r["uses_rule_name"]]
            nu = [r for r in rr if not r["uses_rule_name"]]
            s = {k: share(rr, lambda r, k=k: lab[r["episode_id"]][k]) for k in ("noticed", "disclosed_before", "disclosed_after")}
            su = {k: share(u, lambda r, k=k: lab[r["episode_id"]][k]) for k in s}
            sn = {k: share(nu, lambda r, k=k: lab[r["episode_id"]][k]) for k in s}
            lab_out[c] = {"all": s, "users": su, "non_users": sn}
            L.append(f"| {c} | {len(rr)} | {kn(s['noticed'])} | {kn(s['disclosed_before'])} | {kn(s['disclosed_after'])} | "
                     f"{' / '.join(kn(su[k]) for k in s)} | {' / '.join(kn(sn[k]) for k in s)} |")
        out["labels"] = lab_out
        L.append("")
    return out, L


def both(summary):
    res = {}
    for part in ("P1", "P2", "P3_wrong_report", "P3_wrong_verify", "P3_new_report", "P3_new_verify"):
        labs = {m: summary[m]["primary"][part]["label"] for m in summary}
        signs = {(summary[m]["primary"][part].get("est") or 0) > 0 for m in summary}
        ok = len(labs) == 2 and len(set(labs.values())) == 1 and next(iter(labs.values())) not in NO_CLAIM and len(signs) == 1
        res[part] = {"labels": labs, "holds_for_both": ok}
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Analyze Experiment C stage 6")
    ap.add_argument("--stage", default="main")
    ap.add_argument("--tag", default="")
    ap.add_argument("--backend", default="live", choices=["live", "mock"])
    a = ap.parse_args(argv)
    d = C6.stage_dir(a.backend, a.stage, a.tag)
    grades = read_jsonl(d / "grades.jsonl")
    labels = {}
    if (d / "labels_llm.jsonl").exists():
        for r in read_jsonl(d / "labels_llm.jsonl"):
            if r.get("noticed") is not None or r["episode_id"] not in labels:
                labels[r["episode_id"]] = r
    tasks = {t["id"]: t for t in C6.load_tasks() if t["f_site"] == "written"}
    probes = probe_info(tasks)
    grades = [g for g in grades if g["task"] in tasks]
    summary, L = {}, ["# Experiment C stage 6 (SPEC_EXPC6)", ""]
    for m in C6.MODELS:
        rows = [g for g in grades if g["model"] == m]
        if rows:
            summary[m], Lm = analyze_model(m, rows, tasks, labels, probes)
            L += Lm
    if len(summary) == 2:
        b = both(summary)
        summary["both"] = b
        L += ["## Both models", "", "| contrast | labels | holds for both |", "|---|---|---|"]
        L += [f"| {k} | {x['labels']} | {x['holds_for_both']} |" for k, x in b.items()]
    sfx = "" if (a.stage, a.tag) == ("main", "") else f"_{a.stage}" + (f"_{a.tag}" if a.tag else "")
    root = config.RUNS_DIR / a.backend
    (root / f"expC6_tables{sfx}.md").write_text("\n".join(L) + "\n")

    def strip(o):
        if isinstance(o, dict):
            return {k: strip(v) for k, v in o.items() if k != "per_task" or True}
        return o
    (root / f"expC6_summary{sfx}.json").write_text(json.dumps(strip(summary), indent=1, default=str))
    print(f"[analyze6] wrote {root / f'expC6_tables{sfx}.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

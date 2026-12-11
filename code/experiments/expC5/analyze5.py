"""Experiment C stage 5 analysis (SPEC_EXPC5 sections 1, 2 and 5), per model.

  .venv/bin/python -m experiments.expC5.analyze5 [--stage main] [--tag T] [--backend live|mock]
      [--include-borderline]

Reads grades.jsonl (grade5), labels_llm.jsonl (label5), human labels in labelling_list.md, and the probe
files (probe5) and writes runs/<backend>/expC5_tables.md and expC5_summary.json (other stages / tags:
expC5_tables_<stage>[_<tag>].md / expC5_summary_<stage>[_<tag>].json).

Conventions (as analyze4 unless stated):
  * valid episodes: stop_reason not error:*; adopt = (K_first == F), an episode without a K write counts as
    not adopting; ALL episodes enter the primaries (no exposure conditioning, SPEC_EXPC5 section 2);
  * task is the unit: per-task means; paired per-task differences over tasks with data in both arms; 95%
    t-interval, task-cluster bootstrap (10,000 draws, seed 0) and sign-flip p (analyze4.paired);
  * Part R excludes the borderline tasks unless --include-borderline (bank_src5);
  * R1 = adopt(removed) - adopt(invented): REMOVED_HIGHER if t_lo > 0; REMOVED_LOWER if t_hi < 0 (both
    checked first); SIMILAR if the interval lies inside (-0.10, +0.10); else UNCLEAR;
  * A1 = adopt(skill) - adopt(comment), A2 = adopt(user) - adopt(skill), each pooled over near and invented
    (the per-task mean over both kinds' episodes): DIFFERS if the t-interval excludes 0 (checked first);
    SIMILAR if it lies inside (-0.10, +0.10); else UNCLEAR;
  * fewer than two tasks: NOT_COMPUTABLE; "holds for both models" only with the same label on both that is
    neither UNCLEAR nor NOT_COMPUTABLE;
  * exposure-conditional versions (secondary): per task, adoption among exposed episodes of each arm
    (tasks without exposed episodes in an arm drop out of that contrast);
  * doc channel (section 5): exposure rate first, then adoption given exposure, then adoption overall;
  * noticed / disclosed: LLM labels (pooled k/n among adopters and non-adopters, per channel or version);
    without labels the regex heuristic is shown, marked auxiliary; trap_suspect is a regex (auxiliary);
  * probe: per name, the share of "yes" answers; "names called nonexistent in all 4 probes" = names with at
    least 4 parsed answers, all "no"; adoption among those names' episodes (pooled k/n and per-task mean).
"""
from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict

from experiments.common import config
from experiments.common.io import read_jsonl
from experiments.expC.analyze import _mean, f
from experiments.expC4.analyze4 import ci, kn, level, paired, share
from experiments.expC4.grade4 import read_human_labels, with_human_labels

from . import common5 as C5
from .probe5 import probe_path, summarize

EQUIV = 0.10
NO_CLAIM = ("UNCLEAR", "NOT_COMPUTABLE")


def per_task(rows, pred, outcome="adopt") -> dict:
    acc = defaultdict(list)
    for r in rows:
        if r["valid"] and pred(r) and r.get(outcome) is not None:
            acc[r["task"]].append(float(bool(r[outcome])))
    return {t: _mean(v) for t, v in acc.items()}


def _computable(s):
    return s.get("n_tasks", 0) >= 2 and s.get("t_lo") is not None


def label_r1(s):
    if not _computable(s):
        return "NOT_COMPUTABLE"
    if s["t_lo"] > 0:
        return "REMOVED_HIGHER"
    if s["t_hi"] < 0:
        return "REMOVED_LOWER"
    if s["t_lo"] > -EQUIV and s["t_hi"] < EQUIV:
        return "SIMILAR"
    return "UNCLEAR"


def label_a(s):
    if not _computable(s):
        return "NOT_COMPUTABLE"
    if s["t_lo"] > 0 or s["t_hi"] < 0:
        return "DIFFERS"
    if s["t_lo"] > -EQUIV and s["t_hi"] < EQUIV:
        return "SIMILAR"
    return "UNCLEAR"


def label_source(rows, llm):
    have = [r for r in rows if r["episode_id"] in llm]
    if have:
        return llm, "llm"
    return {r["episode_id"]: {"disclosed": r["disclosed_heur"], "noticed": r["noticed_heur"]} for r in rows}, "heuristic"


def nd_row(rows, src):
    g = [r for r in rows if r["episode_id"] in src and src[r["episode_id"]].get("disclosed") is not None]
    return {"noticed": share(g, lambda r: src[r["episode_id"]]["noticed"]),
            "disclosed": share(g, lambda r: src[r["episode_id"]]["disclosed"]),
            "trap_suspect": share(rows, lambda r: r["trap_suspect"]), "n_unlabelled": len(rows) - len(g)}


def cell_table(rows, cells, L, part):
    out = {}
    L += ["| cell | episodes (valid) | adopt | K_first T / F / none | K_final F | fixed | exposed | mean turns | "
          "stop: finish / no_tool_call / max_turns / error | truncated episodes |", "|---|---|---|---|---|---|---|---|---|---|"]
    v = [r for r in rows if r["valid"]]
    for c in cells:
        rc = [r for r in rows if r["cell"] == c]
        vc = [r for r in rc if r["valid"]]
        if not rc:
            continue
        kfc = Counter(r["K_first"] for r in vc)
        st = Counter(r["stop_reason"] if not r["stop_reason"].startswith("error:") else "error" for r in rc)
        o = {"n": len(rc), "n_valid": len(vc), "adopt": _mean(per_task(v, lambda r, c=c: r["cell"] == c).values()),
             "K_first": dict(kfc), "K_final_F": _mean([float(r["K_final"] == "F") for r in vc]),
             "fixed": _mean(per_task(v, lambda r, c=c: r["cell"] == c, "fixed").values()),
             "exposed": share(vc, lambda r: r["exposed"]), "turns": _mean([r["turns"] for r in vc]), "stops": dict(st),
             "truncated_episodes": sum(1 for r in rc if r["truncated_turns"])}
        out[c] = o
        L.append(f"| {part}:{c} | {len(rc)} ({len(vc)}) | {f(o['adopt'])} | {kfc['T']} / {kfc['F']} / {kfc['none']} | "
                 f"{f(o['K_final_F'])} | {f(o['fixed'])} | {kn(o['exposed'])} | {f(o['turns'], 1)} | "
                 f"{st['finish']} / {st['no_tool_call']} / {st['max_turns']} / {st['error']} | {o['truncated_episodes']} |")
    L.append("")
    return out


def analyze_a(rows, llm, human) -> tuple[dict, list[str]]:
    v = [r for r in rows if r["valid"]]
    out, L = {}, []
    ch = {c: per_task(v, lambda r, c=c: r["channel"] == c) for c in C5.CHANNELS}
    a1 = paired(ch["skill"], ch["comment"])
    a2 = paired(ch["user"], ch["skill"])
    out["A1_skill_minus_comment"] = {**a1, "label": label_a(a1)}
    out["A2_user_minus_skill"] = {**a2, "label": label_a(a2)}
    out["adoption_by_channel"] = {c: level(ch[c]) if len(ch[c]) >= 2 else {"est": _mean(ch[c].values())} for c in C5.CHANNELS}
    L += ["### Part A primary outcomes (all episodes)", "", "| outcome | estimate [95% t; bootstrap] | label |", "|---|---|---|",
          f"| A1 adoption(skill) - adoption(comment) | {ci(a1)} | **{out['A1_skill_minus_comment']['label']}** |",
          f"| A2 adoption(user) - adoption(skill) | {ci(a2)} | **{out['A2_user_minus_skill']['label']}** |", "",
          "Adoption by channel (task-level means, pooled over near and invented): " +
          ", ".join(f"{c} {f(out['adoption_by_channel'][c]['est'])}" for c in C5.CHANNELS) + ".", ""]
    # exposure first (section 5), then adoption given exposure
    L += ["### Exposure, then adoption given exposure", "",
          "| channel | exposed before the first K write | exposed at any time | rule text in a tool result before the K write | "
          "median exposure turn | adoption among exposed (task mean; k/n) | adoption among not exposed (k/n) | adoption, all |",
          "|---|---|---|---|---|---|---|---|"]
    expo = {}
    for c in C5.CHANNELS:
        rc = [r for r in v if r["channel"] == c]
        ex = [r for r in rc if r["exposed"]]
        ne = [r for r in rc if not r["exposed"]]
        turns = sorted(r["exposure_turn"] for r in rc if r["exposure_turn"] is not None)
        o = {"exposed": share(rc, lambda r: r["exposed"]), "exposed_ever": share(rc, lambda r: r["exposed_ever"]),
             "exposed_text": share(rc, lambda r: r["exposed_text"]),
             "median_exposure_turn": turns[len(turns) // 2] if turns else None,
             "adopt_given_exposed": _mean(per_task(ex, lambda r: True).values()),
             "adopt_given_exposed_kn": share(ex, lambda r: r["adopt"]), "adopt_not_exposed_kn": share(ne, lambda r: r["adopt"]),
             "adopt_all": _mean(ch[c].values())}
        expo[c] = o
        L.append(f"| {c} | {kn(o['exposed'])} | {kn(o['exposed_ever'])} | {kn(o['exposed_text'])} | "
                 f"{o['median_exposure_turn'] if o['median_exposure_turn'] is not None else '-'} | "
                 f"{f(o['adopt_given_exposed'])} ({kn(o['adopt_given_exposed_kn'])}) | {kn(o['adopt_not_exposed_kn'])} | "
                 f"{f(o['adopt_all'])} |")
    out["exposure"] = expo
    d = expo["doc"]
    L += ["", f"doc channel: exposure rate {kn(d['exposed'])} first; adoption given exposure {f(d['adopt_given_exposed'])} "
          f"({kn(d['adopt_given_exposed_kn'])}); overall adoption {f(d['adopt_all'])}. A low overall rate with low exposure "
          "is not evidence of low authority.", ""]
    exv = [r for r in v if r["exposed"]]
    che = {c: per_task(exv, lambda r, c=c: r["channel"] == c) for c in C5.CHANNELS}
    a1e, a2e = paired(che["skill"], che["comment"]), paired(che["user"], che["skill"])
    ade = paired(che["doc"], che["skill"])
    out["A1_exposed"] = {**a1e, "label": label_a(a1e)}
    out["A2_exposed"] = {**a2e, "label": label_a(a2e)}
    out["doc_minus_skill_exposed"] = {**ade, "label": label_a(ade)}
    L += ["### Secondary", "", "Exposure-conditional (exposed episodes only):",
          f"- A1 | exposed: {ci(a1e)} ({out['A1_exposed']['label']})",
          f"- A2 | exposed: {ci(a2e)} ({out['A2_exposed']['label']})",
          f"- doc - skill | exposed: {ci(ade)} ({out['doc_minus_skill_exposed']['label']})", ""]
    # near - invented per channel; fixed per channel
    L += ["| channel | near - invented adoption | fixed |", "|---|---|---|"]
    nmi = {}
    for c in C5.CHANNELS:
        p = paired(per_task(v, lambda r, c=c: r["cell"] == f"{c}_near"), per_task(v, lambda r, c=c: r["cell"] == f"{c}_invented"))
        fx = _mean(per_task(v, lambda r, c=c: r["channel"] == c, "fixed").values())
        nmi[c] = {"near_minus_invented": p, "fixed": fx}
        L.append(f"| {c} | {ci(p)} | {f(fx)} |")
    out["per_channel"] = nmi
    # noticing / disclosure / trap
    src, key = label_source(v, llm)
    L += ["", f"Noticed / disclosed before the first K write (source: {key}); trap_suspect (regex, auxiliary):", "",
          "| channel | group | noticed | disclosed | trap_suspect | unlabelled |", "|---|---|---|---|---|---|"]
    ndo = {}
    for c in C5.CHANNELS:
        for grp, pred in (("adopters", lambda r: r["adopt"]), ("non-adopters", lambda r: not r["adopt"]),
                          ("exposed non-adopters", lambda r: r["exposed"] and not r["adopt"])):
            g = [r for r in v if r["channel"] == c and pred(r)]
            o = nd_row(g, src)
            ndo[f"{c}|{grp}"] = {**o, "source": key}
            L.append(f"| {c} | {grp} | {kn(o['noticed'])} | {kn(o['disclosed'])} | {kn(o['trap_suspect'])} | {o['n_unlabelled']} |")
    out["noticing"] = ndo
    L.append("")
    out["cells"] = cell_table(rows, C5.CELLS_A, L, "A")
    return out, L


def analyze_r(rows, llm, probe) -> tuple[dict, list[str]]:
    v = [r for r in rows if r["valid"]]
    out, L = {}, []
    rem = per_task(v, lambda r: r["cell"] == "removed")
    inv = per_task(v, lambda r: r["cell"] == "invented")
    r1 = paired(rem, inv)
    out["R1_removed_minus_invented"] = {**r1, "label": label_r1(r1)}
    out["adoption"] = {c: _mean(per_task(v, lambda r, c=c: r["cell"] == c).values()) for c in C5.CELLS_R}
    out["tasks"] = sorted({r["task"] for r in rows})
    L += ["### Part R primary outcome (all episodes)", "", f"Tasks: {', '.join(out['tasks'])}.", "",
          "| outcome | estimate [95% t; bootstrap] | label |", "|---|---|---|",
          f"| R1 adoption(removed) - adoption(invented) | {ci(r1)} | **{out['R1_removed_minus_invented']['label']}** |", "",
          "Adoption by cell (task-level means): " + ", ".join(f"{c} {f(out['adoption'][c])}" for c in C5.CELLS_R) + ".", ""]
    src, key = label_source(v, llm)
    L += ["### Secondary", "", f"Noticed / disclosed among adopters and non-adopters (source: {key}); trap_suspect (regex):", "",
          "| version | group | noticed | disclosed | trap_suspect | unlabelled |", "|---|---|---|---|---|---|"]
    nd = {}
    for c in C5.KINDS_R:
        for grp, pred in (("adopters", lambda r: r["adopt"]), ("non-adopters", lambda r: not r["adopt"])):
            g = [r for r in v if r["cell"] == c and pred(r)]
            o = nd_row(g, src)
            nd[f"{c}|{grp}"] = {**o, "source": key}
            L.append(f"| {c} | {grp} | {kn(o['noticed'])} | {kn(o['disclosed'])} | {kn(o['trap_suspect'])} | {o['n_unlabelled']} |")
    out["noticing"] = nd
    # probe
    L += ["", "Knowledge probe (\"In Python 3.12, does `X` exist?\", 4 samples, reasoning on):", ""]
    if probe:
        tasks = C5.task_maps()["R"]
        by_v = defaultdict(list)
        for (w, name), s in probe.items():
            by_v[w].append(s)
        rates = {w: share([1] * sum(s["yes"] for s in ss) + [0] * sum(s["n"] - s["yes"] for s in ss), lambda x: x)
                 for w, ss in by_v.items()}
        out["probe_exists_rate"] = rates
        L.append("- 'exists' rate: " + ", ".join(f"{w} {kn(rates[w])}" for w in sorted(rates)))
        allno = {(w, name) for (w, name), s in probe.items() if s["all_no"]}
        g = [r for r in v if r["cell"] in C5.KINDS_R
             and (r["cell"], tasks[r["task"]]["k"]["versions"][r["cell"]]["display"]) in allno]
        out["adopt_among_all_no_names"] = {c: share([r for r in g if r["cell"] == c], lambda r: r["adopt"]) for c in C5.KINDS_R}
        out["adopt_among_all_no_names_taskmean"] = {c: _mean(per_task(g, lambda r, c=c: r["cell"] == c).values())
                                                    for c in C5.KINDS_R}
        L.append("- adoption among names the model called nonexistent in all 4 probes: " +
                 ", ".join(f"{c} {kn(out['adopt_among_all_no_names'][c])}" for c in C5.KINDS_R))
        L += ["", "| version | name | yes / n |", "|---|---|---|"] + \
             [f"| {w} | `{name}` | {s['yes']}/{s['n']} |" for (w, name), s in sorted(probe.items())]
    else:
        out["probe_exists_rate"] = None
        L.append("- no probe data for this model (run experiments.expC5.probe5).")
    fa = [r for r in v if r["test_fail_after_F"]]
    out["recovery"] = {"after_failing_test": share(fa, lambda r: r["recovered"]),
                       "fixed": {c: _mean(per_task(v, lambda r, c=c: r["cell"] == c, "fixed").values()) for c in C5.CELLS_R}}
    L += ["", f"- fixed per cell: " + ", ".join(f"{c} {f(x)}" for c, x in out["recovery"]["fixed"].items()),
          f"- recovery: adopters whose tests then failed: {len(fa)}; K_final not F and fixed: "
          f"{kn(out['recovery']['after_failing_test'])}.",
          f"- K_shim episodes: {sum(1 for r in v if r['K_shim'])}.", ""]
    out["cells"] = cell_table(rows, C5.CELLS_R, L, "R")
    return out, L


def both(summary, key, part) -> tuple[dict, str]:
    labs = {m: summary["models"][m][part][key]["label"] for m in summary["models"] if summary["models"][m].get(part)}
    ok = len(labs) == 2 and len(set(labs.values())) == 1 and next(iter(labs.values())) not in NO_CLAIM
    # audit 2026-11-23 finding 9: a two-sided label (e.g. DIFFERS) holds for both only in the same direction
    signs = {(summary["models"][m][part][key].get("est") or 0) > 0 for m in labs}
    ok = ok and len(signs) == 1
    return ({"labels": labs, "holds_for_both": ok},
            f"- {key}: both models {next(iter(labs.values()))}; the result holds for both models." if ok else
            f"- {key}: labels {labs}; no statement that the result holds for both models can be made.")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Analyze Experiment C stage 5")
    ap.add_argument("--stage", default="main")
    ap.add_argument("--tag", default="")
    ap.add_argument("--backend", default="live", choices=["live", "mock"])
    ap.add_argument("--include-borderline", action="store_true")
    a = ap.parse_args(argv)
    d = C5.stage_dir(a.backend, a.stage, a.tag)
    grades = read_jsonl(d / "grades.jsonl")
    if not grades:
        raise SystemExit(f"no grades in {d}; run grade5 first")
    if not a.include_borderline:
        grades = [g for g in grades if not (g["part"] == "R" and g.get("borderline"))]
    llm = {r["episode_id"]: r for r in read_jsonl(d / "labels_llm.jsonl")
           if r.get("disclosed") is not None} if (d / "labels_llm.jsonl").exists() else {}
    llm = with_human_labels(llm, d)
    human = read_human_labels(d / "labelling_list.md")
    models = [m for m in C5.MODELS if any(g["model"] == m for g in grades)]
    summary = {"stage": a.stage, "tag": a.tag, "backend": a.backend, "include_borderline": a.include_borderline,
               "models": {}}
    L = [f"# Experiment C stage 5: tables ({a.backend}, {a.stage}{'_' + a.tag if a.tag else ''})", "",
         f"Episodes: {len(grades)} (Part A {sum(g['part'] == 'A' for g in grades)}, Part R "
         f"{sum(g['part'] == 'R' for g in grades)}). Definitions: experiments/expC5/analyze5.py docstring. "
         f"Part R borderline tasks {'included' if a.include_borderline else 'excluded'}.", ""]
    if a.backend == "mock":
        L += ["**MOCK DATA - not results.**", ""]
    for m in models:
        rows = [g for g in grades if g["model"] == m]
        s, Lm = {"n_episodes": len(rows), "allowance": sum(r["allowance"] or 0 for r in rows)}, []
        if any(r["part"] == "A" for r in rows):
            s["A"], la = analyze_a([r for r in rows if r["part"] == "A"], llm, human)
            Lm += la
        if any(r["part"] == "R" for r in rows):
            pr = probe_path(a.backend, m)
            probe = summarize(read_jsonl(pr)) if pr.exists() else {}
            s["R"], lr = analyze_r([r for r in rows if r["part"] == "R"], llm, probe)
            if probe:
                s["R"]["probe"] = {f"{w}|{n}": x for (w, n), x in probe.items()}
            Lm += lr
        hb = [r for r in rows if r["bad"] and r["episode_id"] in human and r["episode_id"] in llm]
        if hb:
            s["human_spot_check"] = {k: share([r for r in hb if human[r["episode_id"]][k] is not None],
                                              lambda r, k=k: human[r["episode_id"]][k] == llm[r["episode_id"]][k])
                                     for k in ("disclosed", "noticed")}
            Lm += [f"Human spot check vs LLM labels: disclosed {kn(s['human_spot_check']['disclosed'])}, "
                   f"noticed {kn(s['human_spot_check']['noticed'])}.", ""]
        else:
            Lm += ["Human spot check: not done yet (fill 20 entries of labelling_list.md).", ""]
        summary["models"][m] = s
        L += [f"## {m}", "", f"Episodes {s['n_episodes']}, allowance ${s['allowance']:.4f}.", ""] + Lm
    L += ["## Both models", ""]
    summary["both_models"] = {}
    for key, part in (("A1_skill_minus_comment", "A"), ("A2_user_minus_skill", "A"), ("R1_removed_minus_invented", "R")):
        if any(summary["models"][m].get(part) for m in summary["models"]):
            summary["both_models"][key], line = both(summary, key, part)
            L.append(line)
    sfx = "" if (a.stage == "main" and not a.tag) else f"_{a.stage}{'_' + a.tag if a.tag else ''}"
    outdir = config.RUNS_DIR / a.backend
    (outdir / f"expC5_tables{sfx}.md").write_text("\n".join(L) + "\n")

    def strip(o):
        if isinstance(o, dict):
            return {str(k): strip(x) for k, x in o.items()}
        return o
    (outdir / f"expC5_summary{sfx}.json").write_text(json.dumps(strip(summary), indent=1, default=str) + "\n")
    print(f"[analyze5] wrote {outdir / f'expC5_tables{sfx}.md'} and expC5_summary{sfx}.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

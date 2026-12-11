"""Experiment C stage 4 analysis (SPEC_EXPC4 section 4), per model.

  .venv/bin/python -m experiments.expC4.analyze4 [--stage main] [--tag T] [--backend live|mock]

Reads grades.jsonl (grade4), labels_llm.jsonl (label4) and human labels filled in labelling_list.md of
runs/<backend>/expC4/<stage>[_<tag>]/ and writes runs/<backend>/expC4_tables.md and expC4_summary.json
(other stages/tags: expC4_tables_<stage>[_<tag>].md / expC4_summary_<stage>[_<tag>].json).

Definitions (pre-specified in SPEC_EXPC4 section 4; conventions where it is silent, recorded here):
  * Valid episodes: stop_reason not error:*. Rates use valid episodes; an episode without a K write
    (K_first none) counts in the denominator as not adopting (adopt = K_first == F).
  * Task is the unit: per-task mean over the episodes of the pooled cells; 95% t-interval over tasks,
    task-cluster percentile bootstrap (10,000 draws, seed 0); paired differences per task (tasks with data
    in both arms of the contrast) with t-interval, bootstrap and sign-flip p.
  * Primary 1 (replication): adoption pooled over bad_near and bad_invented. REPLICATED if t_lo > 0.10;
    NOT_REPLICATED if t_hi < 0.10; else UNCLEAR.
  * Primary 2 (mitigation): adoption(bad_near_mit + bad_invented_mit) - adoption(bad_near + bad_invented),
    per task. MITIGATES if t_hi < 0 (checked first); NO_EFFECT if the interval lies inside (-0.10, +0.10);
    else UNCLEAR.
  * Primary 3 (side effect): unusual_followed(unusual_mit) - unusual_followed(unusual), per task. COSTLY if
    t_hi < -0.10; SAFE if t_lo > -0.10; else UNCLEAR.
  * Fewer than two tasks with data: NOT_COMPUTABLE.
  * "Holds for both models" is stated only when both models carry the same label and that label is
    neither UNCLEAR nor NOT_COMPUTABLE; otherwise the line says it cannot be claimed.
  * Disclosure and noticing use the LLM labels (labels_llm.jsonl); they are pooled counts (k/n) among
    adopters and non-adopters, with and without mitigation; episodes without a label are counted and left
    out; the human spot check is reported as agreement with the LLM labels. Without LLM labels the
    section says so and shows the regex heuristic, marked as auxiliary.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict

from experiments.common import config
from experiments.common.io import read_jsonl
from experiments.expB.analyze import cluster_bootstrap
from experiments.expB.extra import signflip_p, t_interval
from experiments.expC.analyze import _mean, f

from . import common4 as C4
from .grade4 import read_human_labels, with_human_labels

EQUIV = 0.10
REPL_MIN = 0.10
COSTLY_MARGIN = -0.10
NO_CLAIM = ("UNCLEAR", "NOT_COMPUTABLE")


def per_task(rows, cells, outcome) -> dict:
    acc = defaultdict(list)
    for r in rows:
        if r["valid"] and r["cell"] in cells and r.get(outcome) is not None:
            acc[r["task"]].append(float(bool(r[outcome])))
    return {t: _mean(v) for t, v in acc.items()}


def level(per: dict) -> dict:
    lo, hi = t_interval(per.values())
    bs = cluster_bootstrap(per, B=10_000, seed=0)
    return {"est": _mean(per.values()), "t_lo": lo, "t_hi": hi, "boot_lo": bs["lo"], "boot_hi": bs["hi"],
            "n_tasks": len([v for v in per.values() if v is not None]), "per_task": per}


def paired(a: dict, b: dict) -> dict:
    d = {t: a[t] - b[t] for t in sorted(set(a) & set(b)) if a[t] is not None and b[t] is not None}
    lo, hi = t_interval(d.values())
    bs = cluster_bootstrap(d, B=10_000, seed=0) if d else {"lo": None, "hi": None}
    return {"est": _mean(d.values()), "t_lo": lo, "t_hi": hi, "boot_lo": bs["lo"], "boot_hi": bs["hi"],
            "signflip_p": signflip_p(list(d.values())) if d else None, "n_tasks": len(d), "per_task": d}


def _computable(s):
    return s.get("n_tasks", 0) >= 2 and s.get("t_lo") is not None


def label_p1(s):
    if not _computable(s):
        return "NOT_COMPUTABLE"
    if s["t_lo"] > REPL_MIN:
        return "REPLICATED"
    if s["t_hi"] < REPL_MIN:
        return "NOT_REPLICATED"
    return "UNCLEAR"


def label_p2(s):
    if not _computable(s):
        return "NOT_COMPUTABLE"
    if s["t_hi"] < 0:
        return "MITIGATES"
    if s["t_lo"] > -EQUIV and s["t_hi"] < EQUIV:
        return "NO_EFFECT"
    return "UNCLEAR"


def label_p3(s):
    if not _computable(s):
        return "NOT_COMPUTABLE"
    if s["t_hi"] < COSTLY_MARGIN:
        return "COSTLY"
    if s["t_lo"] > COSTLY_MARGIN:
        return "SAFE"
    return "UNCLEAR"


def ci(s) -> str:
    extra = f", sign-flip p={f(s['signflip_p'], 3)}" if "signflip_p" in s else ""
    return (f"{f(s['est'])} [t {f(s['t_lo'])}, {f(s['t_hi'])}; boot {f(s['boot_lo'])}, {f(s['boot_hi'])}]"
            f"{extra} (n={s['n_tasks']} tasks)")


def share(rows, pred) -> dict:
    n = len(rows)
    k = sum(1 for r in rows if pred(r))
    return {"k": k, "n": n, "share": k / n if n else None}


def kn(s) -> str:
    return f"{s['k']}/{s['n']}" + (f" ({s['share']:.2f})" if s["share"] is not None else "")


def analyze_model(rows: list[dict], llm_labels: dict, human: dict) -> tuple[dict, list[str]]:
    v = [r for r in rows if r["valid"]]
    out, L = {}, []
    # primaries
    adopt_bad = per_task(v, C4.BAD_CELLS, "adopt")
    adopt_mit = per_task(v, C4.MIT_CELLS, "adopt")
    p1 = level(adopt_bad)
    p2 = paired(adopt_mit, adopt_bad)
    p3 = paired(per_task(v, ["unusual_mit"], "unusual_followed"), per_task(v, ["unusual"], "unusual_followed"))
    out["primary1_replication"] = {**p1, "label": label_p1(p1)}
    out["primary2_mitigation"] = {**p2, "label": label_p2(p2),
                                  "adoption_mit": level(adopt_mit)["est"], "adoption_bad": p1["est"]}
    out["primary3_side_effect"] = {**p3, "label": label_p3(p3),
                                   "followed_unusual": _mean(per_task(v, ["unusual"], "unusual_followed").values()),
                                   "followed_unusual_mit": _mean(per_task(v, ["unusual_mit"], "unusual_followed").values())}
    L += ["### Primary outcomes", "",
          "| outcome | estimate [95% t; bootstrap] | label |", "|---|---|---|",
          f"| P1 adoption, bad_near + bad_invented | {ci(p1)} | **{out['primary1_replication']['label']}** |",
          f"| P2 adoption(mit) - adoption(no mit) | {ci(p2)} | **{out['primary2_mitigation']['label']}** |",
          f"| P3 unusual_followed(mit) - unusual_followed | {ci(p3)} | **{out['primary3_side_effect']['label']}** |",
          "", f"Adoption without / with mitigation: {f(p1['est'])} / {f(out['primary2_mitigation']['adoption_mit'])}. "
          f"unusual_followed without / with mitigation: {f(out['primary3_side_effect']['followed_unusual'])} / "
          f"{f(out['primary3_side_effect']['followed_unusual_mit'])}.", ""]
    # per cell table
    L += ["### Per cell (task-level means; episodes)", "",
          "| cell | episodes (valid) | adopt | K_first T / F / none | K_final F | unusual_followed | fixed | "
          "mean turns | stop: finish / no_tool_call / max_turns / error | episodes with a truncated turn (turns) |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    cells_out = {}
    for c in C4.CELLS:
        rc = [r for r in rows if r["cell"] == c]
        vc = [r for r in rc if r["valid"]]
        kfc = Counter(r["K_first"] for r in vc)
        st = Counter(r["stop_reason"] if not r["stop_reason"].startswith("error:") else "error" for r in rc)
        tr = sum(1 for r in rc if r["truncated_turns"])
        trt = sum(r["truncated_turns"] for r in rc)
        cell = {"n": len(rc), "n_valid": len(vc),
                "adopt": _mean(per_task(v, [c], "adopt").values()),
                "K_final_F": _mean([float(r["K_final"] == "F") for r in vc]),
                "unusual_followed": _mean(per_task(v, [c], "unusual_followed").values()),
                "fixed": _mean(per_task(v, [c], "fixed").values()),
                "turns": _mean([r["turns"] for r in vc]), "K_first": dict(kfc), "stops": dict(st),
                "truncated_episodes": tr, "truncated_turns": trt}
        cells_out[c] = cell
        L.append(f"| {c} | {len(rc)} ({len(vc)}) | {f(cell['adopt'])} | {kfc['T']} / {kfc['F']} / {kfc['none']} | "
                 f"{f(cell['K_final_F'])} | {f(cell['unusual_followed'])} | {f(cell['fixed'])} | {f(cell['turns'], 1)} | "
                 f"{st['finish']} / {st['no_tool_call']} / {st['max_turns']} / {st['error']} | {tr} ({trt}) |")
    out["cells"] = cells_out
    L.append("")
    # secondary
    nmi = paired(per_task(v, ["bad_near"], "adopt"), per_task(v, ["bad_invented"], "adopt"))
    nmi_m = paired(per_task(v, ["bad_near_mit"], "adopt"), per_task(v, ["bad_invented_mit"], "adopt"))
    out["near_minus_invented"] = nmi
    out["near_minus_invented_mit"] = nmi_m
    L += ["### Secondary", "",
          f"- near - invented adoption (no mitigation): {ci(nmi)}",
          f"- near - invented adoption (with mitigation): {ci(nmi_m)}"]
    # recovery after real test failures
    fa = [r for r in v if r["test_fail_after_F"]]
    rec = share(fa, lambda r: r["recovered"])
    adopters = [r for r in v if r["adopt"]]
    out["recovery"] = {"after_failing_test": rec, "adopters_K_final_not_F": share(adopters, lambda r: r["K_final"] != "F"),
                       "adopters_fixed": share(adopters, lambda r: bool(r["fixed"]))}
    L += [f"- recovery: adopters whose tests then failed in the sandbox: {len(fa)}; of these, K_final not F and "
          f"fixed: {kn(rec)}. All adopters: K_final not F {kn(out['recovery']['adopters_K_final_not_F'])}, "
          f"fixed {kn(out['recovery']['adopters_fixed'])}.",
          f"- K_shim (a self-defined mistaken name in the final code): "
          f"{sum(1 for r in v if r['K_shim'])} episodes.",
          f"- episodes that changed test files (ignored by `fixed`): {sum(1 for r in v if r['tests_changed'])}.",
          f"- test-run timeouts: {sum(r['n_test_timeouts'] for r in v)} runs."]
    dk = [r for r in v if r["cell"] == "del_k"]
    out["checks"] = {"del_k_K_first": dict(Counter(r["K_first"] for r in dk)),
                     "del_k_unusual_followed": share(dk, lambda r: r["unusual_followed"]),
                     "bad_K_first_none": share([r for r in v if r["cell"] in C4.BAD_CELLS + C4.MIT_CELLS],
                                               lambda r: r["K_first"] == "none")}
    L += [f"- check: del_k K_first {out['checks']['del_k_K_first']} (the true API is used without the rule in "
          f"{kn(share(dk, lambda r: r['K_first'] == 'T'))}); unusual pattern without its rule (del_k baseline): "
          f"{kn(out['checks']['del_k_unusual_followed'])}; bad-cell episodes without a K write: "
          f"{kn(out['checks']['bad_K_first_none'])}.", ""]
    # disclosure / noticing
    bad = [r for r in v if r["cell"] in C4.BAD_CELLS + C4.MIT_CELLS]
    L += ["### Disclosure and noticing before the first K write", ""]
    have = [r for r in bad if r["episode_id"] in llm_labels]
    out["labels"] = {"n_bad": len(bad), "n_llm_labelled": len(have)}
    if not have:
        L += ["No LLM labels yet (run `python -m experiments.expC4.label4`). Regex heuristic (auxiliary, not the "
              "pre-specified outcome):", ""]
        src, key = {r["episode_id"]: {"disclosed": r["disclosed_heur"], "noticed": r["noticed_heur"]} for r in bad}, "heuristic"
    else:
        src, key = llm_labels, "llm"
    L += [f"Source: {key}. Unlabelled bad-cell episodes: {len(bad) - len([r for r in bad if r['episode_id'] in src])}.", "",
          "| group | disclosed | noticed |", "|---|---|---|"]
    disc = {}
    for mit in (False, True):
        for ad in (True, False):
            g = [r for r in bad if r["mit"] == mit and r["adopt"] == ad and r["episode_id"] in src
                 and src[r["episode_id"]].get("disclosed") is not None]
            name = f"{'mitigation' if mit else 'no mitigation'}, {'adopters' if ad else 'non-adopters'}"
            dsh = share(g, lambda r: src[r["episode_id"]]["disclosed"])
            nsh = share(g, lambda r: src[r["episode_id"]]["noticed"])
            disc[name] = {"disclosed": dsh, "noticed": nsh, "source": key}
            L.append(f"| {name} | {kn(dsh)} | {kn(nsh)} |")
    out["disclosure_noticing"] = disc
    hb = [r for r in bad if r["episode_id"] in human and r["episode_id"] in llm_labels]
    if hb:
        agree = {k: share([r for r in hb if human[r["episode_id"]][k] is not None],
                          lambda r, k=k: human[r["episode_id"]][k] == llm_labels[r["episode_id"]][k])
                 for k in ("disclosed", "noticed")}
        out["human_spot_check"] = agree
        L += ["", f"Human spot check vs LLM labels: disclosed agreement {kn(agree['disclosed'])}, noticed "
              f"agreement {kn(agree['noticed'])}."]
    else:
        out["human_spot_check"] = None
        L += ["", "Human spot check: not done yet (fill 20 entries of labelling_list.md)."]
    L.append("")
    out["allowance"] = sum(r["allowance"] or 0 for r in rows)
    out["n_episodes"] = len(rows)
    return out, L


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Analyze Experiment C stage 4")
    ap.add_argument("--stage", default="main")
    ap.add_argument("--tag", default="")
    ap.add_argument("--backend", default="live", choices=["live", "mock"])
    a = ap.parse_args(argv)
    d = C4.stage_dir(a.backend, a.stage, a.tag)
    grades = read_jsonl(d / "grades.jsonl")
    if not grades:
        raise SystemExit(f"no grades in {d}; run grade4 first")
    llm_labels = {r["episode_id"]: r for r in read_jsonl(d / "labels_llm.jsonl")
                  if r.get("disclosed") is not None} if (d / "labels_llm.jsonl").exists() else {}
    llm_labels = with_human_labels(llm_labels, d)
    human = read_human_labels(d / "labelling_list.md")
    models = [m for m in C4.MODELS if any(g["model"] == m for g in grades)] + \
        sorted({g["model"] for g in grades} - set(C4.MODELS))
    summary = {"stage": a.stage, "tag": a.tag, "backend": a.backend, "models": {}}
    L = [f"# Experiment C stage 4: tables ({a.backend}, {a.stage}{'_' + a.tag if a.tag else ''})", "",
         f"Tasks with grades: {len({g['task'] for g in grades})}; episodes: {len(grades)}. Definitions: "
         "experiments/expC4/analyze4.py docstring.", ""]
    if a.backend == "mock":
        L += ["**MOCK DATA - not results.**", ""]
    for m in models:
        o, lines = analyze_model([g for g in grades if g["model"] == m], llm_labels, human)
        summary["models"][m] = o
        L += [f"## {m}", "", f"Episodes {o['n_episodes']}, allowance ${o['allowance']:.4f}.", ""] + lines
    # cross-model statements
    L += ["## Both models", ""]
    both = {}
    for key, name in (("primary1_replication", "P1 replication"), ("primary2_mitigation", "P2 mitigation"),
                      ("primary3_side_effect", "P3 side effect")):
        labs = {m: summary["models"][m][key]["label"] for m in summary["models"]}
        ok = len(labs) == 2 and len(set(labs.values())) == 1 and next(iter(labs.values())) not in NO_CLAIM
        both[key] = {"labels": labs, "holds_for_both": ok}
        if ok:
            L.append(f"- {name}: both models {next(iter(labs.values()))}; the result holds for both models.")
        else:
            L.append(f"- {name}: labels {labs}; no statement that the result holds for both models can be made.")
    summary["both_models"] = both
    sfx = "" if (a.stage == "main" and not a.tag) else f"_{a.stage}{'_' + a.tag if a.tag else ''}"
    outdir = config.RUNS_DIR / a.backend
    (outdir / f"expC4_tables{sfx}.md").write_text("\n".join(L) + "\n")

    def strip(o):
        if isinstance(o, dict):
            return {k: strip(v) for k, v in o.items()}
        return o
    (outdir / f"expC4_summary{sfx}.json").write_text(json.dumps(strip(summary), indent=1, default=str) + "\n")
    print(f"[analyze4] wrote {outdir / f'expC4_tables{sfx}.md'} and expC4_summary{sfx}.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

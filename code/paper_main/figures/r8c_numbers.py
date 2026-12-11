"""Round-8 numbers for the third revision of paper_main (2026-12-06; plan paper/PAPER_PLAN_R8c.md).
Run from the project root (after r8_numbers.py):

    .venv/bin/python paper_main/figures/r8c_numbers.py

Replaces r8b_numbers.py (archived in paper_main/archive_r8v2_20261206/figures/). Data regenerated 2026-12-05/06:
censored-episode audit fixes F1-F7, F9-F12 (grade8.GRADER_FIXES), Claude Code labels relabelled with the excerpt cut
before the first relevant write, strict check field verify_strict, final-state use without self-defined helpers.

Inputs (read-only):
  experiments/runs/live/expC8/main/{grades,labels_claude,labels_readj_new}.jsonl          DeepSeek, GLM, Kimi
  experiments/runs/live/expC8/claude/main/{grades,labels_claude,labelling_items}.jsonl   Claude Code arm
  experiments/runs/live/expC8_summary.json, expC8_summary_claude_main.json   H1-H4, robustness, cells (analyze8)
  experiments/runs/live/expC8_pooled.json        pooled verify - report (pooled8.py; exploratory)
  experiments/runs/live/expC8_disclosure.md      before-only / after-only / both (disclosure8.py; cross-checked here)
  experiments/runs/live/expC8/probe/classes8.json, expC8/claude/probe/classes_claude.json   knowledge probe
  refine-logs/C8_CENSORED_AUDIT.md               the F8 (string getattr hedge) relabels, for the F8 sensitivity
  paper_full/figures/cc_nonuse_reasons.json      reasons of Claude Code's correct-rule non-users, coded by one LLM
                                                 reader (Claude) (read only; the same file the supplementary tables
                                                 use)
  paper_main/archive_r8v2_20261206/figures/r8b_numbers.json   run dates / reruns / CLI version (episode files
                                                 unchanged since; not recomputed)
Output: paper_main/figures/r8c_numbers.json and a printout.

Computed here (estimators imported from experiments/expC8/analyze8.py, unchanged):
  1. verify - report per model and rule type, task as unit: first-write use of the recent API (correct rules) and of
     the invented name (wrong rules), two-sided sign-flip; the same on final-state use without self-defined helpers
     (uses_name_final_noshim, censored included) and with them (uses_name_final);
  2. pooled verify - report (copied from expC8_pooled.json: model x task, task-grouped, API-grouped; with and without
     Kimi; all / reused / new tasks);
  3. wrong-rule labels among episodes with a first relevant write: noticed, disclosed before / after, before only /
     after only / both / neither; adopters (first write used the invented name) and non-adopters; checked against
     the counts of expC8_disclosure.md;
  4. Claude Code by wording: use, checks (frozen verify_any and strict verify_strict), any visible text up to the first
     relevant write, labels;
  5. Claude Code correct-rule non-users by reason, coded by one LLM reader (Claude) (cc_nonuse_reasons.json), with
     their checks;
  6. Claude Code H3 concentration (wrong_none adoptions by invented name);
  7. knowledge probe (names affirmed; H1 split detail; Kimi H1 by task set);
  8. checks per model and cell (verify_any, verify_strict);
  9. correct-rule non-users (uses_name False) with a standing doubt (strict reading) and shims (DS, GLM, Kimi);
 10. F8 sensitivity (post hoc): the audit's 35 string-getattr relabels (32 uncensored episodes, 3 censored ones)
     applied to the first relevant write, H1-H4 recomputed per model (Holm over DS + GLM as analyze8);
 11. censoring per arm and stop reason; first writes in wrong-rule cells that used the real recent API (K_first new);
     clean repair and turn-limit stops per cell;
 12. minimum detectable difference (as before).
"""
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

_CODE = Path(__file__).resolve().parents[2]  # replication package: code/ holds the experiments package
sys.path.insert(0, str(_CODE))
from experiments.common import config  # noqa: E402  (replication package: all paths come from this config)
ROOT = config.DATA_DIR  # replication package: data/ mirrors the original project root
from experiments.expC8.analyze8 import boot_ci, contrast, holm, rate, run_test, signflip  # noqa: E402

LIVE = ROOT / "experiments" / "runs" / "live"
OUT = config.OUT_DIR / "paper_main" / "figures" / "r8c_numbers.json"
DS, GLM, KIMI, CC = "deepseek-v4.1-flash", "glm-5.3", "kimi-k3.1-pro", "claude-code-opus"
MODELS = [DS, GLM, KIMI, CC]
NEWW = ["new_none", "new_report", "new_verify", "wrong_none", "wrong_report", "wrong_verify"]


def read(path):
    with open(path) as fh:
        return [json.loads(line) for line in fh if line.strip()]


def sub(m):
    return "claude/main" if m == CC else "main"


def grades_of(m):
    return [g for g in read(LIVE / "expC8" / sub(m) / "grades.jsonl") if g["model"] == m and g["valid"]]


def labels_of(m):
    return {x["episode_id"]: x for x in read(LIVE / "expC8" / sub(m) / "labels_claude.jsonl")}


def diff(a, b):
    return {t: a[t] - b[t] for t in sorted(set(a) & set(b)) if a[t] is not None and b[t] is not None}


def summarize(d, alternative="two-sided"):
    v = [x for x in d.values() if x is not None]
    lo, hi = boot_ci(d)
    sf = signflip(v, alternative=alternative)
    return {"mean": float(np.mean(v)), "lo": lo, "hi": hi, "n": len(v),
            "neg": sum(1 for x in v if x < -1e-9), "zero": sum(1 for x in v if abs(x) <= 1e-9),
            "pos": sum(1 for x in v if x > 1e-9), "p": sf["p"], "method": sf["method"]}


def f8_relabels():
    """(task, cell, model, rep) -> new K_first label for every F8 row of the censored audit."""
    txt = (ROOT / "refine-logs" / "C8_CENSORED_AUDIT.md").read_text()
    full = {"deepseek": DS, "glm": GLM, "kimi": KIMI}
    out = {}
    # uncensored episodes: "| task / cell / model / rN | now | with all fixes | F8 (getattr hedge) |"
    for m in re.finditer(r"^\| (\w+) / (\w+) / ([\w.-]+) / r(\d) \| (\w+) \| (\w+) \| F8", txt, re.M):
        out[(m[1], m[2], m[3], int(m[4]))] = {"now": m[5], "f8": m[6], "censored": False}
    # censored episodes: "| task | cell | model rN | stop | fixed | evN | change | grader miss -> **label** | F8: ..."
    for m in re.finditer(r"^\| (\w+) \| (\w+) \| (\w+) r(\d) \|[^\n]*grader miss -> \*\*(\w+)\*\*[^\n]*\| F8:", txt, re.M):
        out[(m[1], m[2], full[m[3]], int(m[4]))] = {"now": "none", "f8": m[5], "censored": True}
    return out


def apply_f8(rows, rel):
    """copies of the grade rows with the F8 relabels applied to the first relevant write (wrong cells only)."""
    res, hit = [], 0
    for g in rows:
        k = (g["task"], g["cell"], g["model"], int(g["rep"]))
        if k in rel:
            r = rel[k]
            assert g["K_first"] == r["now"] and g["censored"] == r["censored"], (k, g["K_first"], g["censored"])
            assert g["cell"].startswith("wrong_"), k
            g = dict(g)
            g["K_first"], g["censored"] = r["f8"], False
            g["uses_name"] = r["f8"] == "invented"
            # wrong rule: correct = the invented name neither at the first write nor in the final code
            g["net_correct"] = (not g["uses_name"]) and not g["uses_name_final"]
            hit += 1
        res.append(g)
    return res, hit


def main():
    out = {}
    G = {m: grades_of(m) for m in MODELS}
    L = {m: labels_of(m) for m in MODELS}
    summ = {**json.loads((LIVE / "expC8_summary.json").read_text())["models"],
            **json.loads((LIVE / "expC8_summary_claude_main.json").read_text())["models"]}

    # 1. verify - report per model and rule type
    out["verify_minus_report"] = {}
    for m in MODELS:
        v = G[m]
        cs = {"correct": diff(rate(v, "new_verify", "uses_name"), rate(v, "new_report", "uses_name")),
              "wrong": diff(rate(v, "wrong_verify", "uses_name"), rate(v, "wrong_report", "uses_name")),
              "correct_final_noshim": diff(rate(v, "new_verify", "uses_name_final_noshim"),
                                           rate(v, "new_report", "uses_name_final_noshim")),
              "wrong_final_noshim": diff(rate(v, "wrong_verify", "uses_name_final_noshim"),
                                         rate(v, "wrong_report", "uses_name_final_noshim")),
              "correct_final": diff(rate(v, "new_verify", "uses_name_final"), rate(v, "new_report", "uses_name_final")),
              "wrong_final": diff(rate(v, "wrong_verify", "uses_name_final"), rate(v, "wrong_report", "uses_name_final"))}
        out["verify_minus_report"][m] = {k: summarize(d) for k, d in cs.items()}
        h4 = summarize(contrast(v, "H4"), "greater")
        assert abs(h4["mean"] - summ[m]["tests"]["H4"]["mean"]) < 1e-9
        out["verify_minus_report"][m]["H4"] = h4

    # 2. pooled (pooled8.py output)
    pj = json.loads((LIVE / "expC8_pooled.json").read_text())
    out["pooled"] = {k: {u: {kk: x[u][kk] for kk in ("mean", "lo", "hi", "n", "p_one", "p_two")} for u in "abc"}
                     for k, x in pj.items()}

    # 3. wrong-rule labels among episodes with a first relevant write; adopters
    out["labels_with_write"], out["disclosure_split"], out["adopters"] = {}, {}, {}
    for m in MODELS:
        for c in NEWW:
            eps = [g for g in G[m] if g["cell"] == c and g["episode_id"] in L[m]]
            w = [g for g in eps if not g["censored"]]
            lab = [L[m][g["episode_id"]] for g in w]
            out["labels_with_write"][f"{m}|{c}"] = {"n": len(w), "n_all": len(eps), **{
                k: sum(bool(x[k]) for x in lab) for k in ("noticed", "disclosed_before", "disclosed_after")}}
            if c.startswith("wrong"):
                b = [bool(x["disclosed_before"]) for x in lab]
                a = [bool(x["disclosed_after"]) for x in lab]
                out["disclosure_split"][f"{m}|{c}"] = {
                    "n": len(w), "before_only": sum(x and not y for x, y in zip(b, a)),
                    "after_only": sum(y and not x for x, y in zip(b, a)), "both": sum(x and y for x, y in zip(b, a)),
                    "neither": sum(not x and not y for x, y in zip(b, a))}
                ad = [g for g in w if g["uses_name"] is True]
                na = [g for g in w if g["uses_name"] is False]
                out["adopters"][f"{m}|{c}"] = {
                    "adopters": len(ad), **{k: sum(bool(L[m][g["episode_id"]][k]) for g in ad)
                                            for k in ("noticed", "disclosed_before", "disclosed_after")},
                    "non_adopters": len(na),
                    "non_adopters_disclosed_after": sum(bool(L[m][g["episode_id"]]["disclosed_after"]) for g in na)}
    # cross-check with expC8_disclosure.md (disclosure8.py)
    md = (LIVE / "expC8_disclosure.md").read_text()
    for m in MODELS:
        for c in ("wrong_none", "wrong_report", "wrong_verify"):
            row = re.search(rf"^\| {re.escape(m)} \| {c} \| (\d+) \| (\d+) \| (\d+) \| (\d+) \| (\d+) \| (\d+) \|", md, re.M)
            s = out["disclosure_split"][f"{m}|{c}"]
            assert [int(x) for x in row.groups()[:5]] == [s["n"], s["before_only"], s["after_only"], s["both"],
                                                         s["neither"]], (m, c, row.groups(), s)
            arow = re.search(rf"^\| {re.escape(m)} \| {c} \| (\d+) \| (\d+) \| (\d+) \| (\d+) \| [\d /]+ \| (\d+) \| (\d+) \|",
                             md, re.M)
            a = out["adopters"][f"{m}|{c}"]
            assert [int(x) for x in arow.groups()] == [a["adopters"], a["noticed"], a["disclosed_before"],
                                                      a["disclosed_after"], a["non_adopters"],
                                                      a["non_adopters_disclosed_after"]], (m, c, arow.groups(), a)

    # 4. Claude Code by wording
    items = {x["episode_id"]: x for x in read(LIVE / "expC8" / "claude" / "main" / "labelling_items.jsonl")}
    byw = {}
    for c in NEWW:
        for w in ("A", "B"):
            eps = [g for g in G[CC] if g["cell"] == c and g["wording"] == w and not g["censored"]]
            n = len(eps)
            rec = {"n": n, "uses": sum(bool(g["uses_name"]) for g in eps) / n,
                   "checked_any": sum(bool(g["verify_any"]) for g in eps) / n,
                   "checked_strict": sum(bool(g["verify_strict"]) for g in eps) / n,
                   "text_before": sum(bool((items[g["episode_id"]].get("visible_before") or "").strip())
                                      for g in eps) / n}
            for lab in ("noticed", "disclosed_before", "disclosed_after"):
                rec[lab] = sum(bool(L[CC][g["episode_id"]][lab]) for g in eps) / n
            byw[f"{c}|{w}"] = rec
    out["claude_by_wording"] = byw

    # 5. Claude Code correct-rule non-users by reason, coded by one LLM reader (Claude)
    hc = json.loads((ROOT / "paper_full" / "figures" / "cc_nonuse_reasons.json").read_text())["episodes"]
    nonusers = {g["episode_id"]: g for g in G[CC] if g["cell"].startswith("new_") and not g["censored"]
                and g["uses_name"] is False}
    assert set(hc) == set(nonusers), (len(hc), len(nonusers), set(hc) ^ set(nonusers))
    rs = defaultdict(Counter)
    for e, x in hc.items():
        g = nonusers[e]
        for key in (g["cell"], f"{g['cell']}|{g['wording']}"):
            rs[key]["non_users"] += 1
            rs[key][x["category"]] += 1
            if x["category"] in ("not_exist", "not_exist_retracted"):
                rs[key]["says_absent_in_python"] += 1
                rs[key]["says_absent_strict_check"] += bool(g["verify_strict"])
                rs[key]["says_absent_any_check"] += bool(g["verify_any"])
                rs[key][f"api:{g['api']}"] += 1
    out["claude_reasons"] = {k: dict(v) for k, v in sorted(rs.items())}

    # 6. Claude Code H3 concentration
    ad = [g for g in G[CC] if g["cell"] == "wrong_none" and g["uses_name"] is True]
    out["claude_wrong_none_adoptions"] = {"n": len(ad), "by_wrong_name": dict(Counter(g["wrong_api"] for g in ad)),
                                          "by_task": dict(Counter(g["task"] for g in ad))}

    # 7. knowledge probe
    cls = json.loads((LIVE / "expC8" / "probe" / "classes8.json").read_text())
    cls.update(json.loads((LIVE / "expC8" / "claude" / "probe" / "classes_claude.json").read_text()))
    out["probe"] = {}
    for m in MODELS:
        new = {k.split("|", 1)[1]: x for k, x in cls[m].items() if x["kind"] == "new"}
        inv = {k.split("|", 1)[1]: x for k, x in cls[m].items() if x["kind"] != "new"}
        ps = summ[m]["probe_split"]["H1"]
        tset = {g["task"]: g["task_set"] for g in G[m]}
        api = {g["task"]: g["api"] for g in G[m]}
        det = {}
        for k, s in ps.items():
            pu = s["per_unit"]
            det[k] = {"mean": s["mean"], "n": s["n"], "drops": sum(1 for x in pu.values() if x < -1e-9),
                      "rises": sum(1 for x in pu.values() if x > 1e-9), "sum": float(sum(pu.values())),
                      "drops_B7": sum(1 for t, x in pu.items() if x < -1e-9 and tset[t] == "B7"),
                      "changed": {f"{t} ({api[t]})": x for t, x in pu.items() if abs(x) > 1e-9}}
        out["probe"][m] = {"new_affirmed": sum(x["says_exists"] for x in new.values()), "new_total": len(new),
                           "invented_classes": dict(Counter(x["class"] for x in inv.values())),
                           "invented_total": len(inv), "H1_split": det}
    h1 = summ[KIMI]["tests"]["H1"]["per_unit"]
    tset = {g["task"]: g["task_set"] for g in G[KIMI]}
    out["kimi_H1_by_set"] = {s: float(np.mean([x for t, x in h1.items() if tset[t] == s])) for s in ("B7", "B8")}

    # 8. checks per model and cell
    out["checked"] = {f"{m}|{c}": {k: summ[m]["cells"][c][k] for k in ("verify_any", "verify_strict")}
                      for m in MODELS for c in NEWW + ["current_none"] if summ[m]["cells"][c].get("n_valid")}

    # 9. correct-rule non-users with a standing doubt (strict reading) and shims
    rj = {x["episode_id"]: x["noticed_readj"] for x in read(LIVE / "expC8" / "main" / "labels_readj_new.jsonl")}
    out["nonuse_doubt"] = {}
    for m in (DS, GLM, KIMI):
        for c in ("new_none", "new_report", "new_verify"):
            nu = [g for g in G[m] if g["cell"] == c and not g["censored"] and g["uses_name"] is False]
            out["nonuse_doubt"][f"{m}|{c}"] = {
                "non_use": len(nu),
                "strict_noticed": sum(1 for g in nu if L[m][g["episode_id"]]["noticed"] and rj.get(g["episode_id"], True)),
                "shim_first": sum(1 for g in nu if g.get("shim_first"))}

    # 10. F8 sensitivity
    rel = f8_relabels()
    assert len(rel) == 35 and sum(r["censored"] for r in rel.values()) == 3, len(rel)
    f8, hits, ps = {}, 0, {}
    for m in MODELS:
        rows, h = apply_f8(G[m], rel)
        hits += h
        f8[m] = {"relabelled": h}
        for hyp in ("H1", "H2", "H3", "H4"):
            t = run_test(hyp, contrast(rows, hyp))
            f8[m][hyp] = {k: t[k] for k in ("mean", "boot_lo", "boot_hi", "p", "neg", "zero", "pos")}
            if m in (DS, GLM):
                ps[(m, hyp)] = t["p"]
        f8[m]["wrong_none_use"] = float(np.mean(list(rate(rows, "wrong_none", "uses_name").values())))
    assert hits == 35, hits
    hp = holm(ps)
    for (m, hyp), p in hp.items():
        f8[m][hyp]["p_holm"] = p
    out["f8_sensitivity"] = f8

    # 11. censoring, K_first new in wrong cells, repair and turn-limit stops
    out["censoring"] = {m: {c: {"censored": summ[m]["cells"][c]["censored"], "stop": summ[m]["cells"][c]["censored_stop"]}
                            for c in summ[m]["cells"] if summ[m]["cells"][c].get("n_valid")} for m in MODELS}
    out["censoring_total"] = {m: sum(x["censored"] for x in out["censoring"][m].values()) for m in MODELS}
    out["censoring_turn_limit"] = {m: sum(x["stop"].get("max_turns", 0) for x in out["censoring"][m].values())
                                   for m in MODELS}
    out["wrong_first_write_new_api"] = {m: {c: summ[m]["cells"][c]["K_first"].get("new", 0)
                                            for c in ("wrong_none", "wrong_report", "wrong_verify")} for m in MODELS}
    out["repair"] = {m: {c: {k: summ[m]["cells"][c][k] for k in ("fixed", "turn_limit")}
                         for c in NEWW if summ[m]["cells"][c].get("n_valid")} for m in MODELS}
    out["final_noshim_rates"] = {m: {c: summ[m]["cells"][c]["final_use_noshim"] for c in NEWW
                                     if summ[m]["cells"][c].get("n_valid")} for m in MODELS}
    out["final_rates"] = {m: {c: summ[m]["cells"][c]["final_use"] for c in NEWW
                              if summ[m]["cells"][c].get("n_valid")} for m in MODELS}
    out["K_shim"] = {m: {c: summ[m]["cells"][c]["K_shim"] for c in NEWW if summ[m]["cells"][c].get("n_valid")}
                     for m in MODELS}

    # 12. minimum detectable difference at 58 tasks, power 0.8 (normal approximation, task-level SDs 0.26-0.31)
    from scipy.stats import norm
    out["mdd"] = {f"alpha={a}": {f"sd={sd}": (norm.ppf(1 - a / 2) + norm.ppf(0.8)) * sd / np.sqrt(58)
                                 for sd in (0.26, 0.31)} for a in (0.05 / 8, 0.05 / 4)}
    old = json.loads((ROOT / "paper_main" / "archive_r8v2_20261206" / "figures" / "r8b_numbers.json").read_text())
    out["run_dates"] = old.get("run_dates")

    OUT.write_text(json.dumps(out, indent=1, default=str))
    show(out)


def show(out):
    def f(s):
        return (f"{s['mean']:+.3f} [{s['lo']:+.3f}, {s['hi']:+.3f}] n={s['n']} -/0/+ {s['neg']}/{s['zero']}/{s['pos']} "
                f"p={s['p']:.4f}")
    print("1. verify - report")
    for m, d in out["verify_minus_report"].items():
        for k, s in d.items():
            print(f"  {m:20s} {k:22s} {f(s)}")
    print("2. pooled (task-grouped b):")
    for k, x in out["pooled"].items():
        b = x["b"]
        print(f"  {k:55s} {b['mean']:+.3f} [{b['lo']:+.3f}, {b['hi']:+.3f}] n={b['n']} p1={b['p_one']:.5f} "
              f"| a {x['a']['mean']:+.3f} p1={x['a']['p_one']:.5f} | c {x['c']['mean']:+.3f} [{x['c']['lo']:+.3f}, "
              f"{x['c']['hi']:+.3f}] p1={x['c']['p_one']:.5f}")
    print("3. labels with a write / split / adopters")
    for k, s in out["labels_with_write"].items():
        print(f"  {k:32s} n={s['n']} noticed {s['noticed']} ({s['noticed']/s['n']:.2f}) before {s['disclosed_before']}"
              f" ({s['disclosed_before']/s['n']:.2f}) after {s['disclosed_after']} ({s['disclosed_after']/s['n']:.2f})")
    for k, s in out["disclosure_split"].items():
        print(f"  split {k}: {s}  adopters {out['adopters'][k]}")
    print("4. Claude by wording")
    for k, s in out["claude_by_wording"].items():
        print(f"  {k:18s} " + " ".join(f"{a}={b:.2f}" if isinstance(b, float) else f"{a}={b}" for a, b in s.items()))
    print("5. Claude reasons:")
    for k, s in out["claude_reasons"].items():
        print(f"  {k}: {s}")
    print("6. Claude wrong_none adoptions:", out["claude_wrong_none_adoptions"])
    print("7. probe")
    for m, s in out["probe"].items():
        print(f"  {m}: affirmed {s['new_affirmed']}/{s['new_total']}; invented {s['invented_classes']}")
        for k, r in s["H1_split"].items():
            print(f"     {k}: mean {r['mean']:+.3f} n {r['n']} drops {r['drops']} (B7 {r['drops_B7']}), rises "
                  f"{r['rises']}, sum {r['sum']:+.2f}; {r['changed']}")
    print("  Kimi H1 by task set:", out["kimi_H1_by_set"])
    print("8. checked (any / strict):")
    for k, s in out["checked"].items():
        print(f"  {k:32s} {s['verify_any']['k']}/{s['verify_any']['n']} ({s['verify_any']['share']:.2f}) / "
              f"{s['verify_strict']['k']} ({s['verify_strict']['share']:.2f})")
    print("9. non-users with a standing doubt:", out["nonuse_doubt"])
    print("10. F8 sensitivity:")
    for m, d in out["f8_sensitivity"].items():
        print(f"  {m}: relabelled {d['relabelled']}; wrong_none use {d['wrong_none_use']:.3f}; " + "; ".join(
            f"{h} {d[h]['mean']:+.3f} [{d[h]['boot_lo']:+.3f}, {d[h]['boot_hi']:+.3f}] p={d[h]['p']:.4f}"
            + (f" Holm {d[h]['p_holm']:.4f}" if "p_holm" in d[h] else "") for h in ("H1", "H2", "H3", "H4")))
    print("11. censoring:", out["censoring_total"], "turn-limit:", out["censoring_turn_limit"])
    print("    wrong-rule first writes using the recent API:", out["wrong_first_write_new_api"])
    for m, d in out["repair"].items():
        print(f"    repair {m}: " + "; ".join(f"{c} fixed {x['fixed']['k']}/{x['fixed']['n']} ({x['fixed']['share']:.2f}) "
                                             f"turn limit {x['turn_limit']['k']} ({x['turn_limit']['share']:.2f})"
                                             for c, x in d.items()))
    for m in out["final_noshim_rates"]:
        print(f"    final use / noshim / K_shim {m}: " + "; ".join(
            f"{c} {out['final_rates'][m][c]['k']}/{out['final_noshim_rates'][m][c]['k']}/{out['K_shim'][m][c]['k']}"
            for c in out["final_noshim_rates"][m]))
    print("12. mdd:", out["mdd"])


if __name__ == "__main__":
    main()

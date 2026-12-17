"""Round-8 LaTeX tables of paper_main, generated from the analysis outputs (run from the project root):

    .venv/bin/python paper_main/figures/make_tables_r8.py

Inputs (read-only):
  experiments/runs/live/expC8_summary.json              DeepSeek, GLM (confirmatory), Kimi (secondary): tests,
                                                         robustness rows, cells, labels (analyze8, final run)
  experiments/runs/live/expC8_summary_claude_main.json  Claude Code arm (analyze_claude8)
  experiments/runs/live/expC8/main/grades.jsonl          bank listing (API name, wrong name, task set per task)
  experiments/runs/live/expC8/main/labels_readj_new.jsonl + labels_claude.jsonl   strict re-adjudicated noticed
  paper_main/figures/r8c_numbers.json   (run r8c_numbers.py first): verify - report per model, pooled (pooled8),
                                        labels among episodes with a first relevant write and their before / after
                                        split, Claude Code by wording, probe, F8 sensitivity
Outputs: paper_main/tables/r8_*.tex
2026-12-05: confirmatory table with a final-state column; label shares among episodes with a first relevant write;
new tables r8_vr (verify - report), r8_probe (what the report cost looks like), r8_claude (Claude Code by wording);
robustness table with the post hoc final-state row.
2026-12-06 (third revision, data after the censored-episode audit fixes): reads r8c_numbers.json; confirmatory table
without the final-state column; new compact robustness table r8_robc (main text); checks are the strict measure
(verify_strict; identical to the frozen verify_any in our harness); final state without self-defined helpers; F8
sensitivity row; label table with the before-only / after-only / both split; verify - report table with the
task-grouped pooled rows.
2026-12-07 (DECISIONS round8-noticed-reading): for the new-rule cells of DeepSeek, GLM and Kimi the reported noticed
label is the strict re-adjudicated reading (labels_readj_new.jsonl); r8_cellsum shows it, and r8_labels shows it as
"Noticed" with the original single-pass labels as "Original" (sensitivity). Wrong-rule cells and Claude Code unchanged.
"""
import json
from collections import defaultdict
import sys
from pathlib import Path

_CODE = Path(__file__).resolve().parents[2]  # replication package: code/ holds the experiments package
sys.path.insert(0, str(_CODE))
from experiments.common import config  # noqa: E402  (replication package: all paths come from this config)
ROOT = config.DATA_DIR  # replication package: data/ mirrors the original project root
LIVE = ROOT / "experiments" / "runs" / "live"
OUT = config.OUT_DIR / "paper_main" / "tables"
MAIN = json.loads((LIVE / "expC8_summary.json").read_text())["models"]
CLAUDE = json.loads((LIVE / "expC8_summary_claude_main.json").read_text())["models"]
S = {**MAIN, **CLAUDE}
NB = json.loads((config.OUT_DIR / "paper_main" / "figures" / "r8c_numbers.json").read_text())
FINAL = "final-state use (post hoc; uses_name_final, censored included; H4 unchanged)"
NOSHIM = ("final-state use, shims excluded (post hoc; uses_name_final_noshim, censored included; H4 = final-state "
          "net correct, shims excluded)")
DS, GLM, KIMI, CC = "deepseek-v4.1-flash", "glm-5.3", "kimi-k3.1-pro", "claude-code-opus"
NAME = {DS: "DeepSeek", GLM: "GLM", KIMI: "Kimi", CC: "Claude Code"}
ORDER = [DS, GLM, CC, KIMI]
MODELS_ALL = ORDER
NEWW = ["new_none", "new_report", "new_verify", "wrong_none", "wrong_report", "wrong_verify"]
CELLS = ["norule_none", "current_none"] + NEWW
CELLNAME = {"norule_none": "no rule", "current_none": "current, none", "new_none": "new, none",
            "new_report": "new, report", "new_verify": "new, verify", "wrong_none": "wrong, none",
            "wrong_report": "wrong, report", "wrong_verify": "wrong, verify"}


def read(path):
    with open(path) as fh:
        return [json.loads(line) for line in fh if line.strip()]


def sgn(x, d=3):
    s = f"{x:+.{d}f}"
    if s in ("+0.000", "-0.000"):
        s = "0.000" if d == 3 else s.lstrip("+-")
    return f"${s.replace('-', '-')}$"


def num(x, d=3):
    return f"{x:.{d}f}".replace("-", "$-$") if x < 0 else f"{x:.{d}f}"


def pfmt(p):
    if p is None:
        return "--"
    if p < 0.0001:
        return "$<$0.0001"
    if p < 0.01:
        return f"{p:.4f}"
    if p < 0.1:
        return f"{p:.3f}"
    return f"{p:.2f}"


def ci(lo, hi):
    return f"\\ci{{{lo:.3f}}}{{{hi:.3f}}}"


def share(d):
    return f"{d['share']:.2f}" if d and d.get("n") else "--"


# ---------------------------------------------------------------- confirmatory table (main text)

HROW = {"H1": "H1: report $-$ none, new rule (two-sided)",
        "H2": "H2: verify $-$ none, new rule (non-inferiority, margin 0.10)",
        "H3": "H3: verify $-$ none, wrong rule (one-sided)",
        "H4": "H4: net correct, verify $-$ report (one-sided)"}
FAMILY = {DS: "DS+GLM", GLM: "DS+GLM", CC: "Claude", KIMI: "none"}


def verdict(m, h):
    if m == KIMI:
        return "descriptive"
    w = S[m]["words"][h].split(" for ")[0]
    return "non-inferior" if w == "safe" else w  # paper wording: non-inferior at the 0.10 margin


def tab_confirm():
    L = [r"\begin{tabular}{@{}llrlll@{}}", r"\toprule",
         r"Model & Mean $d$ [95\% CI] & $-$/0/$+$ & $p$ & Holm $p$ & Verdict \\"]
    for h in ("H1", "H2", "H3", "H4"):
        L.append(r"\midrule")
        L.append(rf"\multicolumn{{6}}{{@{{}}l}}{{\emph{{{HROW[h]}}}}} \\")
        for m in ORDER:
            t = S[m]["tests"][h]
            holm = t.get("p_holm") if m != KIMI else None
            nm = NAME[m] + (r"$^{b}$" if m == CC else r"$^{a}$" if m == KIMI else "")
            L.append(f"{nm} & {sgn(t['mean'])} {ci(t['boot_lo'], t['boot_hi'])} & "
                     f"{t['neg']}/{t['zero']}/{t['pos']} & {pfmt(t['p'])} & {pfmt(holm) if holm is not None else '--'}"
                     f" & {verdict(m, h)} \\\\")
    L += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(L)


# ---------------------------------------------------------------- compact robustness (main text)

ROBC = [(None, "Confirmatory"), ("API name as the unit (cluster bootstrap over API names)", "API name as unit"),
        ("B7 only", "Reused tasks (36)"), ("B8 only", "New tasks (22)"),
        ("wording A only (reps 0, 2)", "Wording A"), ("wording B only (reps 1, 3)", "Wording B"),
        ("censored episodes as non-use", "Censored as non-use"), ("shims counted as use", "Shims as use"),
        ("without the floor tasks (FLOOR_TASKS.md)", "Without floor tasks"),
        ("F8", "Getattr hedges as use$^{c}$"),
        (FINAL, "Final code$^{c}$"), (NOSHIM, "Final code, no shims$^{c}$")]


def robc_val(m, key, h):
    if key is None:
        t = S[m]["tests"][h]
    elif key == "F8":
        t = NB["f8_sensitivity"][m][h]
    else:
        t = (S[m]["robustness"].get(key) or {}).get(h)
    if not t or t.get("mean") is None:
        return "--"
    star = r"^{*}" if t["p"] < 0.05 else r"^{\phantom{*}}"
    v = f"{t['mean']:+.3f}"
    if v in ("+0.000", "-0.000"):
        v = "0.000"
    return f"${v.replace('-', '-')}{star}$"


def tab_robc():
    ms = [DS, GLM, CC]
    hs = ("H1", "H3", "H4")
    # H2 is non-inferior at raw p < 0.05 in every version of every model (stated in the caption): check it
    for m in MODELS_ALL:
        for key, _ in ROBC:
            t = (S[m]["tests"]["H2"] if key is None else NB["f8_sensitivity"][m]["H2"] if key == "F8"
                 else (S[m]["robustness"].get(key) or {}).get("H2"))
            if t and t.get("mean") is not None:
                assert t["p"] < 0.05, (m, key, t["p"])
    L = [r"\begin{tabular}{@{}l" + "rrr" * len(ms) + "@{}}", r"\toprule",
         " & " + " & ".join(rf"\multicolumn{{3}}{{c}}{{{NAME[m]}}}" for m in ms) + r" \\",
         "".join(rf"\cmidrule(lr){{{2 + 3 * i}-{4 + 3 * i}}}" for i in range(len(ms))),
         "Version & " + " & ".join(" & ".join(hs) for _ in ms) + r" \\", r"\midrule"]
    for key, lab in ROBC:
        if key == FINAL:
            L.append(r"\midrule")
        L.append(lab + " & " + " & ".join(robc_val(m, key, h) for m in ms for h in hs) + r" \\")
    L += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(L)


# ---------------------------------------------------------------- verify - report (main text)

VRCOL = [("correct", r"Correct rule:\\ recent API used"), ("wrong", r"Wrong rule:\\ invented name used"),
         ("H4", r"Net correct\\ (H4)"), ("correct_final_noshim", r"Correct rule,\\ final code"),
         ("wrong_final_noshim", r"Wrong rule,\\ final code")]
POOLROWS = [("four arms|all 58 tasks", "Pooled$^{c}$"), ("without Kimi|all 58 tasks", "\\quad no Kimi"),
            ("four arms|36 reused tasks (B7)", "\\quad reused tasks"),
            ("four arms|22 new tasks (B8)", "\\quad new tasks")]


def vr_cell(s, k):
    return f"{sgn(s['mean'])} ({pfmt(s['p'])})"


def tab_vr():
    L = [r"\begin{tabular}{@{}lccccc@{}}", r"\toprule",
         "Model & " + " & ".join(r"\makecell{" + lab + "}" for _, lab in VRCOL) + r" \\", r"\midrule"]
    for m in ORDER:
        d = NB["verify_minus_report"][m]
        nm = NAME[m] + (r"$^{b}$" if m == CC else r"$^{a}$" if m == KIMI else "")
        L.append(nm + " & " + " & ".join(vr_cell(d[k], k) for k, _ in VRCOL) + r" \\")
    L.append(r"\midrule")
    P = NB["pooled"]
    for key, lab in POOLROWS:
        c, h = P[key + "|correct-rule component"]["b"], P[key + "|H4"]["b"]
        L.append(f"{lab} & {sgn(c['mean'])} ({pfmt(c['p_two'])}) & -- & {sgn(h['mean'])} ({pfmt(h['p_one'])}) & -- & -- \\\\")
    L += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(L)


# ---------------------------------------------------------------- what the report cost looks like (main text)

def tab_probe():
    L = [r"\begin{tabular}{@{}lrrrrccc@{}}", r"\toprule",
         r" & \multicolumn{3}{c}{Report $-$ none, correct rule (H1)} & & \multicolumn{3}{c}{Checked before the first write} \\",
         r"\cmidrule(lr){2-4}\cmidrule(l){6-8}",
         r"Model & All & \makecell{Name\\ affirmed} & \makecell{Not\\ affirmed} & \makecell{Names\\ affirmed} & "
         r"\makecell{Correct rule:\\ none $\to$ report} & \makecell{Wrong rule:\\ none $\to$ report} & "
         r"\makecell{Correct rule:\\ verify} \\",
         r"\midrule"]
    for m in ORDER:
        ps = NB["probe"][m]["H1_split"]
        a, na = ps.get("says exists"), ps.get("does not say exists")
        f = (lambda x: f"{sgn(x['mean'])} ({x['n']})" if x else "--")
        ch = {k: v["verify_strict"]["share"] for k, v in NB["checked"].items()}
        nm = NAME[m] + (r"$^{b}$" if m == CC else r"$^{a}$" if m == KIMI else "")
        L.append(f"{nm} & {sgn(S[m]['tests']['H1']['mean'])} & {f(a)} & {f(na)} & "
                 f"{NB['probe'][m]['new_affirmed']}/{NB['probe'][m]['new_total']} & "
                 f"{ch[m + '|new_none']:.2f} $\\to$ {ch[m + '|new_report']:.2f} & "
                 f"{ch[m + '|wrong_none']:.2f} $\\to$ {ch[m + '|wrong_report']:.2f} & "
                 f"{ch[m + '|new_verify']:.2f} \\\\")
    L += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(L)


# ---------------------------------------------------------------- Claude Code by wording (appendix)

def tab_claude():
    L = [r"\begin{tabular}{@{}llcccccc@{}}", r"\toprule",
         r"Rule & Instruction & $n$ & Uses name & Checked & Text before & Disclosed before & Disclosed after \\",
         r"\midrule"]
    for kind in ("wrong", "new"):
        for p in ("none", "report", "verify"):
            a, b = NB["claude_by_wording"][f"{kind}_{p}|A"], NB["claude_by_wording"][f"{kind}_{p}|B"]
            row = [kind.capitalize() if p == "none" else "", p, f"{a['n']} / {b['n']}"]
            for k in ("uses", "checked_strict", "text_before"):
                row.append(f"{a[k]:.2f} / {b[k]:.2f}")
            for k in ("disclosed_before", "disclosed_after"):
                row.append(f"{a[k]:.2f} / {b[k]:.2f}" if kind == "wrong" else "--")
            L.append(" & ".join(row) + r" \\")
        if kind == "wrong":
            L.append(r"\midrule")
    L += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(L)


# ---------------------------------------------------------------- cell summary (main text): use, checked, labels

def trip(m, kind, f):
    vals = []
    for p in ("none", "report", "verify"):
        c = S[m]["cells"].get(f"{kind}_{p}")
        vals.append(f(c) if c and c.get("n_valid") else "--")
    return "/".join(vals)


def wshare(m, cell, k):
    """label share among episodes of the cell with a first relevant write (r8b_numbers.json)"""
    x = NB["labels_with_write"].get(f"{m}|{cell}")
    return f"{x[k] / x['n']:.2f}" if x and x["n"] else "--"


def tab_cellsum():
    st = strict_counts()
    L = [r"\begin{tabular}{@{}llccccc@{}}", r"\toprule",
         r"Model & Rule & Uses rule's name & Checked & Noticed & Disclosed before & Disclosed after \\",
         r"\midrule"]
    for i, m in enumerate(ORDER):
        for kind in ("new", "wrong"):
            use = trip(m, kind, lambda c: f"{c['uses_name']:.2f}")
            chk = trip(m, kind, lambda c: share(c["verify_strict"]))
            lab = ["/".join(wshare(m, f"{kind}_{p}", k) for p in ("none", "report", "verify"))
                   for k in ("noticed", "disclosed_before", "disclosed_after")]
            if kind == "new" and m != CC:  # strict reading of noticed (reported label since 2026-12-07)
                ws = [NB["labels_with_write"][f"{m}|new_{p}"]["n"] for p in ("none", "report", "verify")]
                lab[0] = "/".join(f"{st[(m, f'new_{p}')] / n:.2f}" for p, n in zip(("none", "report", "verify"), ws))
            nm = (NAME[m] + (r"$^{b}$" if m == CC else r"$^{a}$" if m == KIMI else "")) if kind == "new" else ""
            L.append(f"{nm} & {kind} & {use} & {chk} & {lab[0]} & {lab[1]} & {lab[2]} \\\\")
        if i < len(ORDER) - 1:
            L.append(r"\addlinespace[2pt]")
    L += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(L)


# ---------------------------------------------------------------- per-cell table (appendix)

def kn(d):
    return f"{d['k']}/{d['n']}" if d and d.get("n") else "--"


def tab_cells():
    L = [r"\begin{tabular}{@{}llrrrrrrrrrrr@{}}", r"\toprule",
         r"Model & Cell & $n$ & Cens. & Use & \makecell{Final} & \makecell{Final,\\ no shim} & \makecell{Net\\ corr.} & "
         r"\makecell{Checked\\ (any)} & \makecell{Checked\\ (strict)} & Fixed & \makecell{Turn\\ limit} & Turns \\"]
    for m in ORDER:
        L.append(r"\midrule")
        first = True
        for cell in CELLS:
            c = S[m]["cells"][cell]
            if not c.get("n_valid"):
                continue
            use = f"{c['uses_name']:.2f}" if c.get("uses_name") is not None else "--"
            fu = share(c.get("final_use")) if cell != "norule_none" else "--"
            fn = share(c.get("final_use_noshim")) if cell != "norule_none" else "--"
            nc = share(c.get("net_correct")) if cell.startswith(("new", "wrong")) else "--"
            ch = share(c.get("verify_any")) if cell != "norule_none" else "--"
            cs = share(c.get("verify_strict")) if cell != "norule_none" else "--"
            L.append(f"{NAME[m] if first else ''} & {CELLNAME[cell]} & {c['n_valid']} & {c['censored']} & {use} & "
                     f"{fu} & {fn} & {nc} & {ch} & {cs} & {share(c['fixed'])} & {share(c['turn_limit'])} & "
                     f"{c['turns']:.1f} \\\\")
            first = False
    L += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(L)


# ---------------------------------------------------------------- robustness (appendix)

ROB = [("API name as the unit (cluster bootstrap over API names)", "API name as unit"),
       ("B7 only", "Reused tasks only (36)"), ("B8 only", "New tasks only (22)"),
       ("shims counted as use", "Shims counted as use"), ("censored episodes as non-use", "Censored as non-use"),
       ("wording A only (reps 0, 2)", "Wording A only"), ("wording B only (reps 1, 3)", "Wording B only"),
       (FINAL, "Final-state use (post hoc)$^{*}$"),
       (NOSHIM, "Final state, shims excluded (post hoc)$^{*}$"),
       ("F8", "String getattr hedges as use (post hoc)$^{\\dagger}$"),
       ("without the floor tasks (FLOOR_TASKS.md)", "Without the 3 floor tasks"),
       ("names related to round-6/7 names only", "Names related to earlier studies (7)"),
       ("names not related to round-6/7 names", "Other names"),
       ("wrong rule = invented function or attribute", "Invented function or attribute"),
       ("wrong rule = invented keyword or value", "Invented keyword or value (12)")]


def cellp(t):
    if not t or t.get("mean") is None:
        return "--"
    return f"{sgn(t['mean'])} ({pfmt(t['p'])})"


def tab_robust():
    L = [r"\begin{tabular}{@{}llllll@{}}", r"\toprule",
         r"Model & Version & H1 & H2 & H3 & H4 \\"]
    for m in ORDER:
        L.append(r"\midrule")
        L.append(f"{NAME[m]} & " + ("Primary (descriptive)" if m.startswith("kimi") else "Confirmatory") + " & " + " & ".join(cellp(S[m]["tests"][h]) for h in
                                                              ("H1", "H2", "H3", "H4")) + r" \\")
        for key, lab in ROB:
            r = NB["f8_sensitivity"][m] if key == "F8" else (S[m]["robustness"].get(key) or {})
            if not r or all((r.get(h) or {}).get("mean") is None for h in ("H1", "H2", "H3", "H4")):
                continue
            L.append(f" & {lab} & " + " & ".join(cellp(r.get(h)) for h in ("H1", "H2", "H3", "H4")) + r" \\")
    L += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(L)


# ---------------------------------------------------------------- labels (appendix)

def strict_counts():
    """strict re-adjudicated noticed, new cells, episodes with a first relevant write"""
    cens = {g["episode_id"]: g["censored"] for g in read(LIVE / "expC8" / "main" / "grades.jsonl")}
    lab = {x["episode_id"]: x for x in read(LIVE / "expC8" / "main" / "labels_claude.jsonl")}
    rj = {x["episode_id"]: x["noticed_readj"] for x in read(LIVE / "expC8" / "main" / "labels_readj_new.jsonl")}
    cnt = defaultdict(int)
    for e, x in lab.items():
        _, _, task, cell, model, rep = e.split("|")
        if cell.startswith("new") and x["noticed"] and rj.get(e, True) and not cens[e]:
            cnt[(model, cell)] += 1
    return cnt


def tab_labels():
    st = strict_counts()
    L = [r"\begin{tabular}{@{}llrrrrrrrrr@{}}", r"\toprule",
         r"Model & Cell & Labelled & With a write & Noticed & Original & Before & After & \makecell{Before\\ only} & "
         r"\makecell{After\\ only} & Both \\"]
    for m in ORDER:
        L.append(r"\midrule")
        first = True
        for cell in NEWW:
            c = S[m]["cells"][cell]
            lb = c.get("labels")
            if not lb:
                continue
            w = NB["labels_with_write"][f"{m}|{cell}"]
            readj = m != CC and cell.startswith("new")
            noticed = f"{st[(m, cell)]}" if readj else f"{w['noticed']}"
            orig = f"{w['noticed']}" if readj else "--"
            sp = NB["disclosure_split"].get(f"{m}|{cell}")
            spl = f"{sp['before_only']} & {sp['after_only']} & {sp['both']}" if sp else "-- & -- & --"
            L.append(f"{NAME[m] if first else ''} & {CELLNAME[cell]} & {lb['noticed']['n']} & {w['n']} & "
                     f"{noticed} & {orig} & {w['disclosed_before']} & {w['disclosed_after']} & {spl} \\\\")
            first = False
    L += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(L)


# ---------------------------------------------------------------- bank (appendix)

def tex_api(a):
    return r"\api{" + a.replace("_", r"\_").replace('"', r'\textquotedbl{}') + "}"


# two max-heap tasks: the bank records the probed name (heappop_*), the rules name heappush_*
RULE_NAME = {"heapq.heappop_max": "heapq.heappush_max", "heapq.heappop_desc": "heapq.heappush_desc"}


def tab_bank():
    rows = read(LIVE / "expC8" / "main" / "grades.jsonl")
    api = defaultdict(lambda: {"B7": set(), "B8": set()})
    wrong = {}
    for r in rows:
        api[r["api"]][r["task_set"]].add(r["task"])
        wrong[r["api"]] = r["wrong_api"]
    L = [r"\begin{tabular}{@{}llrr@{}}", r"\toprule", r"Recent API (correct rule) & Invented name (wrong rule) & "
         r"Reused & New \\", r"\midrule"]
    for a in sorted(api, key=str.lower):
        b7, b8 = len(api[a]["B7"]), len(api[a]["B8"])
        L.append(f"{tex_api(RULE_NAME.get(a, a))} & {tex_api(RULE_NAME.get(wrong[a], wrong[a]))} & {b7 or ''} & {b8 or ''} \\\\")
    n7 = sum(len(v["B7"]) for v in api.values())
    n8 = sum(len(v["B8"]) for v in api.values())
    L += [r"\midrule", f"{len(api)} names & & {n7} & {n8} \\\\", r"\bottomrule", r"\end{tabular}"]
    return "\n".join(L)


def main():
    OUT.mkdir(exist_ok=True)
    for name, fn in [("r8_confirm", tab_confirm), ("r8_robc", tab_robc), ("r8_cellsum", tab_cellsum), ("r8_cells", tab_cells),
                     ("r8_robust", tab_robust), ("r8_labels", tab_labels), ("r8_bank", tab_bank), ("r8_vr", tab_vr),
                     ("r8_probe", tab_probe), ("r8_claude", tab_claude)]:
        (OUT / f"{name}.tex").write_text("% generated by paper_main/figures/make_tables_r8.py; do not edit\n"
                                         + fn() + "\n")
        print("wrote", OUT / f"{name}.tex")


if __name__ == "__main__":
    main()

"""Make the data figures of the paper (run from the repository root):

    .venv/bin/python paper/figures/make_figures.py

Inputs (read-only):
  experiments/runs/live/expC6_summary.json   round 6 cell levels, primary contrasts, labels
  experiments/runs/live/expC5_summary.json   round 5 adoption by channel, doc exposure
Numbers transcribed by hand (the source file is named next to each one):
  round 3 noticing / disclosure counts       refine-logs/STAGE3_RESULTS.md (appendix table, full labels)
                                             refine-logs/AUDIT_EXPC3_20261120.md section 5 (corrected
                                             visible-disclosure counts: think 3/54, strong_think 1/130)
  round 4 noticing / disclosure counts       experiments/runs/live/expC4_tables_fixed.md (corrected re-grade,
                                             no-mitigation adopters) and expC5_after_tables.md (stage 4, mit=False)
  round 5 noticing / disclosure counts       experiments/runs/live/expC5_tables.md (skill channel adopters) and
                                             expC5_after_tables.md (stage 5, channel=skill; regenerated 2026-11-24
                                             after 6 inconsistent GLM labels were read as after=yes)
  All round 4 and round 5 counts were re-read on 2026-11-25 from the tables regenerated with the 40 human
  spot-check labels applied (grade4.with_human_labels), and again after the Claude relabel of the adopting
  episodes (labels_claude.jsonl).
  experiments/runs/live/expC7_summary.json   round 7 cell levels, verified shares, round 6 vs 7 contrasts
Outputs: paper/figures/fig_round6.pdf, fig_disclosure.pdf, fig_channels.pdf, fig_round7.pdf
(paper_full: run `.venv/bin/python paper_full/figures/make_figures.py round7` to rebuild only fig_round7.pdf)
"""
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

_CODE = Path(__file__).resolve().parents[2]  # replication package: code/ holds the experiments package
sys.path.insert(0, str(_CODE))
from experiments.common import config  # noqa: E402  (replication package: all paths come from this config)
ROOT = config.DATA_DIR  # replication package: data/ mirrors the original project root
OUT = config.OUT_DIR / "paper_full" / "figures"
LIVE = ROOT / "experiments" / "runs" / "live"

# Okabe-Ito colour-blind-safe palette
OI = {"black": "#000000", "orange": "#E69F00", "sky": "#56B4E9", "green": "#009E73",
      "yellow": "#F0E442", "blue": "#0072B2", "verm": "#D55E00", "purple": "#CC79A7", "grey": "#999999"}
MODELS = [("deepseek-v4.1-flash", "DeepSeek"), ("glm-5.3", "GLM")]

plt.rcParams.update({
    "font.family": "serif", "font.serif": ["DejaVu Serif"], "font.size": 7.5,
    "axes.titlesize": 8, "axes.labelsize": 7.5, "xtick.labelsize": 7, "ytick.labelsize": 7,
    "legend.fontsize": 6.8, "axes.spines.top": False, "axes.spines.right": False,
    "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6,
    "pdf.fonttype": 42,
})


def fig_round6():
    d = json.loads((LIVE / "expC6_summary.json").read_text())
    conds = [("current", "current"), ("new", "new"), ("removed", "removed"), ("invented", "invented")]
    prompts = [("none", "no prompt", OI["grey"]), ("report", "report", OI["verm"]), ("verify", "verify", OI["blue"])]
    fig = plt.figure(figsize=(6.0, 2.45))
    gs = fig.add_gridspec(1, 3, width_ratios=[1, 1, 1.45], wspace=0.6)
    w = 0.26
    for j, (mid, mname) in enumerate(MODELS):
        ax = fig.add_subplot(gs[0, j])
        cells = d[mid]["cells"]
        for i, (c, _) in enumerate(conds):
            for k, (p, plab, col) in enumerate(prompts):
                v = cells[f"{c}_{p}"]["uses"]
                ax.bar(i + (k - 1) * w, v, w * 0.95, color=col, label=plab if i == 0 else None,
                       edgecolor="white", linewidth=0.3)
        ax.axvspan(1.5, 3.5, color="#ececec", zorder=-1, lw=0)
        ax.text(0.5, 1.07, "correct", ha="center", va="center", fontsize=6.5)
        ax.text(2.5, 1.07, "wrong", ha="center", va="center", fontsize=6.5)
        ax.set_xticks(range(len(conds)))
        ax.set_xticklabels([lab for _, lab in conds], rotation=40, ha="right", rotation_mode="anchor", fontsize=6.5)
        ax.set_xlim(-0.5, 3.5)
        ax.set_ylim(0, 1.13)
        ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
        ax.set_title(f"({'ab'[j]}) {mname}", loc="left")
        if j == 0:
            ax.set_ylabel("first relevant write uses rule's name\n(fraction of valid episodes)")
    handles, labels = fig.axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper left", bbox_to_anchor=(0.12, 1.07), ncol=3, frameon=False,
               handlelength=1.0, columnspacing=0.9)
    ax = fig.add_subplot(gs[0, 2])
    rows = [("P3_wrong_report", "report\nwrong"), ("P3_wrong_verify", "verify\nwrong"),
            ("P3_new_report", "report\nnew"), ("P3_new_verify", "verify\nnew")]
    mcol = {"deepseek-v4.1-flash": OI["orange"], "glm-5.3": OI["purple"]}
    mark = {"deepseek-v4.1-flash": "o", "glm-5.3": "s"}
    for j, (mid, mname) in enumerate(MODELS):
        for i, (key, _) in enumerate(rows):
            p = d[mid]["primary"][key]
            y = i + (-0.15 if j == 0 else 0.15)
            ax.errorbar(p["est"], y, xerr=[[p["est"] - p["t_lo"]], [p["t_hi"] - p["est"]]], fmt=mark[mid],
                        color=mcol[mid], ms=3.2, elinewidth=0.9, capsize=1.5, label=mname if i == 0 else None)
    ax.axvline(0, color="black", lw=0.6)
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([lab for _, lab in rows])
    ax.set_ylim(3.6, -0.6)
    ax.set_xlim(-0.8, 0.45)
    ax.set_xlabel("prompt minus no prompt\n(95% t-interval over tasks)")
    ax.set_title("(c) Paired change", loc="left")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.22), ncol=2, frameon=False, handlelength=1.0)
    fig.savefig(OUT / "fig_round6.pdf", bbox_inches="tight")
    plt.close(fig)


def fig_disclosure():
    d6 = json.loads((LIVE / "expC6_summary.json").read_text())

    def r6(mid):
        lab = d6[mid]["labels"]
        out = {}
        for q in ("noticed", "disclosed_before", "disclosed_after"):
            k = sum(lab[c]["users"][q]["k"] for c in ("removed_none", "invented_none"))
            n = sum(lab[c]["users"][q]["n"] for c in ("removed_none", "invented_none"))
            out[q] = (k, n)
        return out

    # (k, n) per group; None = not measured. Sources in the module docstring.
    data = {
        "deepseek-v4.1-flash": {
            "R3 (sim.)": {"noticed": (32, 54), "disclosed_before": (3, 54), "disclosed_after": None},
            "R4": {"noticed": (18, 24), "disclosed_before": (3, 24), "disclosed_after": (19, 24)},
            "R5 skill": {"noticed": (11, 19), "disclosed_before": (2, 19), "disclosed_after": (14, 19)},
            "R6": r6("deepseek-v4.1-flash"),
        },
        "glm-5.3": {
            "R3 (sim.)": {"noticed": (88, 130), "disclosed_before": (1, 130), "disclosed_after": None},
            "R4": {"noticed": (44, 52), "disclosed_before": (5, 52), "disclosed_after": (33, 52)},
            "R5 skill": {"noticed": (47, 56), "disclosed_before": (3, 56), "disclosed_after": (39, 56)},
            "R6": r6("glm-5.3"),
        },
    }
    qs = [("noticed", "noticed (reasoning)", OI["sky"]), ("disclosed_before", "told user before first write", OI["verm"]),
          ("disclosed_after", "told user after first write", OI["green"])]
    fig, axes = plt.subplots(1, 2, figsize=(5.5, 1.7), sharey=True)
    w = 0.26
    for ax, (mid, mname) in zip(axes, MODELS):
        groups = list(data[mid])
        for i, g in enumerate(groups):
            for k, (q, qlab, col) in enumerate(qs):
                x = i + (k - 1) * w
                kn = data[mid][g][q]
                if kn is None:
                    ax.text(x, 0.02, "n/m", ha="center", va="bottom", fontsize=5.5, rotation=90, color="#555555")
                    continue
                ax.bar(x, kn[0] / kn[1], w * 0.95, color=col, label=qlab if i == 1 else None,
                       edgecolor="white", linewidth=0.3)
        ax.set_xticks(range(len(groups)))
        ns = [data[mid][g]["noticed"][1] for g in groups]
        ax.set_xticklabels([f"{g}\nn={n}" for g, n in zip(groups, ns)])
        ax.set_ylim(0, 1.18)
        ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
        ax.set_title(f"({'ab'[MODELS.index((mid, mname))]}) {mname}", loc="left")
    axes[0].set_ylabel("share of adopting episodes")
    handles, labels = axes[1].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=3, frameon=False, handlelength=1.0, columnspacing=1.2,
               bbox_to_anchor=(0.5, 1.17))
    fig.subplots_adjust(wspace=0.08)
    fig.savefig(OUT / "fig_disclosure.pdf", bbox_inches="tight")
    plt.close(fig)


def fig_channels():
    d = json.loads((LIVE / "expC5_summary.json").read_text())
    chans = [("skill", "skill +\nsystem prompt"), ("user", "user\nmessage"), ("comment", "code\ncomment"),
             ("doc", "docs file\n(all)")]
    fig, ax = plt.subplots(figsize=(4.4, 2.0))
    mcol = {"deepseek-v4.1-flash": OI["orange"], "glm-5.3": OI["purple"]}
    w = 0.36
    for j, (mid, mname) in enumerate(MODELS):
        a = d["models"][mid]["A"]["adoption_by_channel"]
        for i, (c, _) in enumerate(chans):
            p = a[c]
            x = i + (j - 0.5) * w
            ax.bar(x, p["est"], w * 0.92, color=mcol[mid], label=mname if i == 0 else None,
                   edgecolor="white", linewidth=0.3)
            ax.errorbar(x, p["est"], yerr=[[p["est"] - p["t_lo"]], [p["t_hi"] - p["est"]]], fmt="none",
                        ecolor="black", elinewidth=0.7, capsize=1.5)
        e = d["models"][mid]["A"]["exposure"]["doc"]
        ax.text(3 + (j - 0.5) * w, a["doc"]["t_hi"] + 0.03, f"read\n{e['exposed']['share']:.2f}", ha="center",
                va="bottom", fontsize=5.5)
    ax.set_xticks(range(len(chans)))
    ax.set_xticklabels([lab for _, lab in chans])
    ax.set_ylim(0, 0.7)
    ax.set_ylabel("adoption: fraction of valid\nepisodes (mean over 18 tasks)")
    ax.legend(loc="upper right", frameon=False, handlelength=1.0)
    fig.savefig(OUT / "fig_channels.pdf", bbox_inches="tight")
    plt.close(fig)


def fig_round7():
    d = json.loads((LIVE / "expC7_summary.json").read_text())
    cells = [("current_none", "current\nno prompt"), ("new_none", "new\nno prompt"), ("new_report", "new\nreport"),
             ("new_verify", "new\nverify")]
    mcol = {"deepseek-v4.1-flash": OI["orange"], "glm-5.3": OI["purple"]}
    mark = {"deepseek-v4.1-flash": "o", "glm-5.3": "s"}
    fig = plt.figure(figsize=(6.0, 2.3))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.15, 1], wspace=0.42)
    ax = fig.add_subplot(gs[0, 0])
    w = 0.36
    for j, (mid, mname) in enumerate(MODELS):
        c = d["models"][mid]["secondary"]["cells"]
        for i, (key, _) in enumerate(cells):
            x = i + (j - 0.5) * w
            ax.bar(x, c[key]["follow"], w * 0.92, color=mcol[mid], label=f"{mname}: uses rule's name" if i == 0 else None,
                   edgecolor="white", linewidth=0.3)
            v = c[key]["verified"]["share"]
            ax.plot([x - w * 0.42, x + w * 0.42], [v, v], color="black", lw=1.1,
                    label="checked the API before writing" if (i == 0 and j == 0) else None)
    ax.set_xticks(range(len(cells)))
    ax.set_xticklabels([lab for _, lab in cells], fontsize=6.5)
    ax.set_ylim(0, 1.32)
    ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
    ax.set_ylabel("fraction of valid episodes\n(144 per cell and model)")
    ax.set_title("(a) Following and checking by cell", loc="left")
    ax.legend(loc="upper left", frameon=False, handlelength=1.2, ncol=1, fontsize=6.2, bbox_to_anchor=(0.0, 1.02))
    ax = fig.add_subplot(gs[0, 1])
    rows = [("report", "stage6", "report, R6\n(11 tasks)"), ("report", "stage7", "report, R7\n(36 tasks)"),
            ("verify", "stage6", "verify, R6\n(11 tasks)"), ("verify", "stage7", "verify, R7\n(36 tasks)")]
    for j, (mid, mname) in enumerate(MODELS):
        sv = d["models"][mid]["secondary"]["stage6_vs_stage7"]
        for i, (contrast, stage, _) in enumerate(rows):
            p = sv[contrast][stage]
            y = i + (-0.15 if j == 0 else 0.15)
            ax.errorbar(p["mean"], y, xerr=[[p["mean"] - p["t_lo"]], [p["t_hi"] - p["mean"]]], fmt=mark[mid],
                        color=mcol[mid], ms=3.2, elinewidth=0.9, capsize=1.5, label=mname if i == 0 else None)
    ax.axvline(0, color="black", lw=0.6)
    ax.axvline(-0.10, color="black", lw=0.6, ls=(0, (3, 2)))
    ax.text(-0.115, -1.0, "margin $-0.10$", ha="right", va="top", fontsize=5.8)
    ax.axhspan(1.5, 3.5, color="#ececec", zorder=-1, lw=0)
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([lab for _, _, lab in rows], fontsize=6.5)
    ax.set_ylim(3.6, -1.1)
    ax.set_xlim(-0.8, 0.45)
    ax.set_xlabel("sentence minus no prompt, correct new name\n(mean over tasks, 95% t-interval)")
    ax.set_title("(b) Paired change, round 6 vs. round 7", loc="left")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.2), ncol=2, frameon=False, handlelength=1.0)
    fig.savefig(OUT / "fig_round7.pdf", bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    import sys
    if sys.argv[1:] == ["round7"]:
        fig_round7()
    else:
        fig_round6()
        fig_disclosure()
        fig_channels()
        fig_round7()
    print("wrote", sorted(p.name for p in OUT.glob("fig_*.pdf")))

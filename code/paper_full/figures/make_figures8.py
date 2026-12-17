"""Make the round-8 figures of the full paper (run from the repository root):

    .venv/bin/python paper_full/figures/make_figures8.py

Inputs (read-only):
  experiments/runs/live/expC8_summary.json              round 8: DeepSeek, GLM, Kimi (cells, tests, robustness)
  experiments/runs/live/expC8_summary_claude_main.json  round 8: Claude Code arm
  experiments/runs/live/expC7_summary.json              rounds 6 and 7: report - none on correct new names
                                                        (secondary.stage6_vs_stage7, t-intervals)
Outputs: paper_full/figures/fig_round8.pdf (cell rates and strict checks, verify_strict), fig_report_rounds.pdf (report cost by round)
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

OI = {"black": "#000000", "orange": "#E69F00", "sky": "#56B4E9", "green": "#009E73",
      "yellow": "#F0E442", "blue": "#0072B2", "verm": "#D55E00", "purple": "#CC79A7", "grey": "#999999"}
MODELS = [("deepseek-v4.1-flash", "DeepSeek"), ("glm-5.3", "GLM"), ("claude-code-opus", "Claude Code"),
          ("kimi-k3.1-pro", "Kimi$^\\dagger$")]
PROMPTS = [("none", "no instruction", OI["grey"]), ("report", "report", OI["verm"]), ("verify", "verify", OI["blue"])]
MCOL = {"deepseek-v4.1-flash": OI["orange"], "glm-5.3": OI["purple"], "claude-code-opus": OI["green"],
        "kimi-k3.1-pro": OI["sky"]}
MARK = {"deepseek-v4.1-flash": "o", "glm-5.3": "s", "claude-code-opus": "D", "kimi-k3.1-pro": "^"}

plt.rcParams.update({
    "font.family": "serif", "font.serif": ["DejaVu Serif"], "font.size": 7.5,
    "axes.titlesize": 8, "axes.labelsize": 7.5, "xtick.labelsize": 7, "ytick.labelsize": 7,
    "legend.fontsize": 6.8, "axes.spines.top": False, "axes.spines.right": False,
    "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6,
    "pdf.fonttype": 42,
})


def load8():
    s = json.loads((LIVE / "expC8_summary.json").read_text())["models"]
    s.update(json.loads((LIVE / "expC8_summary_claude_main.json").read_text())["models"])
    return s


def fig_round8():
    S = load8()
    fig, axes = plt.subplots(1, 2, figsize=(6.0, 2.35), gridspec_kw={"wspace": 0.28})
    w = 0.26
    for a, (kind, title) in enumerate((("new", "(a) Correct new-API rule (higher is right)"),
                                       ("wrong", "(b) Wrong (invented) name (lower is right)"))):
        ax = axes[a]
        for i, (mid, _) in enumerate(MODELS):
            for j, (p, plab, col) in enumerate(PROMPTS):
                c = S[mid]["cells"][f"{kind}_{p}"]
                x = i + (j - 1) * w
                ax.bar(x, c["uses_name"], w * 0.92, color=col, edgecolor="white", linewidth=0.3,
                       label=plab if (i == 0 and a == 0) else None)
                v = c["verify_strict"]["share"]  # strict check measure (post hoc; = verify_any for OpenCode)
                ax.plot([x - w * 0.42, x + w * 0.42], [v, v], color="black", lw=1.0,
                        label="checked the name before the first relevant write (strict)" if (i == 0 and j == 0 and a == 0) else None)
        ax.set_xticks(range(len(MODELS)))
        ax.set_xticklabels([lab for _, lab in MODELS], fontsize=6.6)
        ax.set_ylim(0, 1.08)
        ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
        ax.set_title(title, loc="left", fontsize=7.2)
        if a == 0:
            ax.set_ylabel("uses the rule's name at the\nfirst relevant write (bars)")
    fig.legend(loc="upper center", bbox_to_anchor=(0.5, 1.07), ncol=4, frameon=False, handlelength=1.2)
    fig.savefig(OUT / "fig_round8.pdf", bbox_inches="tight")
    plt.close(fig)


def fig_report_rounds():
    S = load8()
    s7 = json.loads((LIVE / "expC7_summary.json").read_text())["models"]
    n8 = S["deepseek-v4.1-flash"]["tests"]["H1"]["n"]
    rows = [("R6", "round 6, exploratory\n(11 tasks, wording A)"), ("R7", "round 7, confirmation\n(36 tasks, wording A)"),
            ("R8", f"round 8, both wordings\n({n8} tasks)"), ("R8A", "round 8, wording A"), ("R8B", "round 8, wording B")]
    fig, ax = plt.subplots(figsize=(4.6, 2.5))
    offs = {"deepseek-v4.1-flash": -0.24, "glm-5.3": -0.08, "claude-code-opus": 0.08, "kimi-k3.1-pro": 0.24}
    for mid, mname in MODELS:
        pts = {}
        if mid in s7:
            sv = s7[mid]["secondary"]["stage6_vs_stage7"]["report"]
            pts["R6"] = (sv["stage6"]["mean"], sv["stage6"]["t_lo"], sv["stage6"]["t_hi"])
            pts["R7"] = (sv["stage7"]["mean"], sv["stage7"]["t_lo"], sv["stage7"]["t_hi"])
        m = S[mid]
        t = m["tests"]["H1"]
        if mid != "kimi-k3.1-pro":
            pts["R8"] = (t["mean"], t["t_lo"], t["t_hi"])
        ra = m["robustness"]["wording A only (reps 0, 2)"]["H1"]
        pts["R8A"] = (ra["mean"], ra["t_lo"], ra["t_hi"])
        rb = m["robustness"]["wording B only (reps 1, 3)"].get("H1")
        if rb and rb.get("mean") is not None:
            pts["R8B"] = (rb["mean"], rb["t_lo"], rb["t_hi"])
        first = True
        for i, (key, _) in enumerate(rows):
            if key not in pts:
                continue
            mu, lo, hi = pts[key]
            ax.errorbar(mu, i + offs[mid], xerr=[[mu - lo], [hi - mu]], fmt=MARK[mid], color=MCOL[mid], ms=3.0,
                        elinewidth=0.9, capsize=1.4, label=mname if first else None)
            first = False
    ax.axvline(0, color="black", lw=0.6)
    ax.axhspan(1.5, 4.5, color="#f0f0f0", zorder=-1, lw=0)
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([lab for _, lab in rows], fontsize=6.4)
    ax.set_ylim(4.6, -0.6)
    ax.set_xlim(-0.8, 0.2)
    ax.set_xlabel("Report minus no instruction, correct new-API rule\n(mean over tasks, 95% t-interval)")
    ax.legend(loc="lower left", ncol=1, frameon=False, handlelength=1.0, fontsize=6.4)
    fig.savefig(OUT / "fig_report_rounds.pdf", bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    fig_round8()
    fig_report_rounds()
    print("wrote", OUT / "fig_round8.pdf", OUT / "fig_report_rounds.pdf")

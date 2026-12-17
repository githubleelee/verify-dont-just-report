"""Figure 2 of paper_main (round 8), run from the project root:

    .venv/bin/python paper_main/figures/make_fig_r8.py

Cell rates of uses_name (first relevant write uses the rule's name) for the new-rule and wrong-rule cells of the four
models, per-task means with 95% percentile bootstrap intervals over tasks (10,000 resamples, seed 8). The numbers are
computed from the grades files by r8_numbers.py (same directory), which also checks the point estimates against the
analysis tables. Output: paper_main/figures/fig_r8_cells.pdf
"""
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import r8_numbers  # noqa: E402
from experiments.common import config  # noqa: E402  (replication package)

OI = {"grey": "#999999", "verm": "#D55E00", "blue": "#0072B2"}
MODELS = [("deepseek-v4.1-flash", "DeepSeek"), ("glm-5.3", "GLM"), ("kimi-k3.1-pro", "Kimi$^{a}$"),
          ("claude-code-opus", "Claude\nCode$^{b}$")]
PROMPTS = [("none", "no instruction", OI["grey"], "o"), ("report", "report", OI["verm"], "s"),
           ("verify", "verify", OI["blue"], "D")]

plt.rcParams.update({
    "font.family": "serif", "font.serif": ["DejaVu Serif"], "font.size": 7.5,
    "axes.titlesize": 8, "axes.labelsize": 7.5, "xtick.labelsize": 7, "ytick.labelsize": 7,
    "legend.fontsize": 7, "axes.spines.top": False, "axes.spines.right": False,
    "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6, "pdf.fonttype": 42,
})


def main():
    r8_numbers.main()
    rates = json.loads((config.OUT_DIR / "paper_main" / "figures" / "r8_numbers.json").read_text())["cell_rates"]
    fig, axes = plt.subplots(1, 2, figsize=(5.5, 1.6), gridspec_kw={"wspace": 0.28})
    panels = [("new", "(a) correct rule: recent API used", (0.5, 1.0)),
              ("wrong", "(b) wrong rule: invented name used", (-0.015, 0.65))]
    for ax, (kind, title, ylim) in zip(axes, panels):
        for i, (mid, _) in enumerate(MODELS):
            for k, (p, lab, col, mk) in enumerate(PROMPTS):
                r = rates[mid][f"{kind}_{p}"]
                x = i + (k - 1) * 0.22
                ax.errorbar(x, r["mean"], yerr=[[r["mean"] - r["lo"]], [r["hi"] - r["mean"]]], fmt=mk, color=col,
                            ms=3.6, mew=0.6, elinewidth=0.8, capsize=1.6, capthick=0.6,
                            label=lab if (i == 0 and kind == "new") else None)
        ax.set_xticks(range(len(MODELS)))
        ax.set_xticklabels([m for _, m in MODELS])
        ax.set_xlim(-0.5, len(MODELS) - 0.5)
        ax.set_ylim(*ylim)
        ax.set_title(title, loc="left")
        ax.grid(axis="y", lw=0.3, color="#dddddd")
        ax.set_axisbelow(True)
    axes[0].set_ylabel("share of first relevant writes\n(mean over tasks, 95% CI)")
    h, lab = axes[0].get_legend_handles_labels()
    fig.legend(h, lab, loc="upper center", bbox_to_anchor=(0.5, 1.12), ncol=3, frameon=False, handletextpad=0.3,
               columnspacing=1.2)
    out = config.OUT_DIR / "paper_main" / "figures" / "fig_r8_cells.pdf"
    fig.savefig(out, bbox_inches="tight", pad_inches=0.02)
    print("wrote", out)


if __name__ == "__main__":
    main()

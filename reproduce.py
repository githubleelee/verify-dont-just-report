#!/usr/bin/env python3
"""Level-1 reproduction: recompute the round-8 analysis outputs, the number files, the tables and the figures of the
paper and the supplementary tables (paper_full, not part of the paper) from the shipped grades and labels, then
compare them with the reference versions. No model, network or
Docker call. Run from anywhere with Python 3.14 (tested with 3.14.6) and the packages in requirements.txt:

    python reproduce.py            # round-8 analysis + paper_main + paper_full tables / figures
    python reproduce.py --full     # also paper_full/figures/numbers8.py (needs both Zenodo archives in data/; strict)
    python reproduce.py --prelim   # also recompute the analyses of rounds 1-7 from their grades and labels

data/ is never modified: the analysis scripts write into a working copy (out/work/data, via REPL_DATA) and the
generated tables, number files and figures go to out/ (via REPL_OUT). Exit status 0 if every step ran and every
paper_main table and number file matches the published one byte for byte, 1 otherwise. With --full the run is strict:
it stops with exit status 2 before any step if a raw-episode input of numbers8.py is missing, and exits 1 if any step
fails (numbers8.py included) or if any regenerated analysis output or table differs from the shipped copy, apart
from the known differences listed in KNOWN. Logs: out/logs/.
"""
from __future__ import annotations

import argparse
import filecmp
import os
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent
CODE = REPO / "code"
DATA = REPO / "data"
OUT = REPO / "out"
WORK = OUT / "work" / "data"
REF = DATA / "reference"
LIVE_REL = Path("experiments") / "runs" / "live"
COPY_MAX = 64 * 1024 * 1024          # larger files (raw episodes from Zenodo) are symlinked, never written to

# (label, command relative to code/); module runs use -m from code/
ROUND8 = [
    ("analyze8 (DeepSeek, GLM, Kimi)", ["-m", "experiments.expC8.analyze8"]),
    ("analyze_claude8 (Claude Code)", ["-m", "experiments.expC8.claude8.analyze_claude8", "--tag", "main"]),
    ("pooled8", ["-m", "experiments.expC8.pooled8"]),
    ("disclosure8", ["-m", "experiments.expC8.disclosure8"]),
]
PAPER_MAIN = [
    ("paper_main r8_numbers", ["paper_main/figures/r8_numbers.py"]),
    ("paper_main r8c_numbers", ["paper_main/figures/r8c_numbers.py"]),
    ("paper_main make_tables_r8", ["paper_main/figures/make_tables_r8.py"]),
    ("paper_main make_fig_r8", ["paper_main/figures/make_fig_r8.py"]),
]
PAPER_FULL = [
    ("paper_full make_tables8", ["paper_full/figures/make_tables8.py"]),
    ("paper_full make_tables8b", ["paper_full/figures/make_tables8b.py"]),
    ("paper_full make_tables7", ["paper_full/figures/make_tables7.py"]),
    ("paper_full make_tables (round 6)", ["paper_full/figures/make_tables.py"]),
    ("paper_full make_figures (rounds 5-7)", ["paper_full/figures/make_figures.py"]),
    ("paper_full make_figures8", ["paper_full/figures/make_figures8.py"]),
]
PRELIM = [(f"analysis {m}", ["-m", f"experiments.{m}"]) for m in (
    "expC.analyze", "expC.analyze2", "expC.analyze3", "expC4.analyze4", "expC5.analyze5", "expC6.analyze6",
    "expC7.analyze7")]
PRELIM_OUT = [f"{r}_{k}" for r in ("expC", "expC2", "expC3", "expC4", "expC5", "expC6", "expC7")
              for k in ("summary.json", "tables.md")]
NUMBERS8 = ("paper_full numbers8 (raw episodes of rounds 7 and 8)", ["paper_full/figures/numbers8.py"])
NUMBERS8_INPUTS = [LIVE_REL / "expC8" / "main" / f"episodes_{m}.jsonl"           # from round8_records.tar.zst
                   for m in ("deepseek-v4.1-flash", "glm-5.3", "kimi-k3.1-pro")]
NUMBERS8_INPUTS += [LIVE_REL / "expC8" / "claude" / "main" / "episodes_claude-code-opus.jsonl"]
NUMBERS8_INPUTS += [LIVE_REL / "expC7" / "main" / f"episodes_{m}.jsonl"           # from rounds1-7_records.tar.zst
                    for m in ("deepseek-v4.1-flash", "glm-5.3")]
# analysis outputs recomputed above, compared with the shipped copies in data/
ANALYSIS_OUT = ["expC8_summary.json", "expC8_tables.md", "expC8_summary_claude_main.json",
                "expC8_tables_claude_main.md", "expC8_pooled.json", "expC8_pooled.md", "expC8_disclosure.md"]
KNOWN = {  # published files that a regenerated copy is known not to match, and why
    "paper_full/sections/app_round8_cells.tex": "caption edited by hand after generation (2026-12-07)",
    "data/experiments/runs/live/expC_summary.json": "round 1: the Monte Carlo sign-flip p of one exploratory comparison "
    "(E1 - E1_file, not reported in the paper) depends on the iteration order of a set (PYTHONHASHSEED)",
    "data/experiments/runs/live/expC_tables.md": "round 1: the same p value (0.249 vs 0.253)",
    "data/experiments/runs/live/expC3_summary.json": "round 3: key order of one count dictionary; values identical",
}


def make_work_copy() -> None:
    if WORK.exists():
        shutil.rmtree(WORK)
    for src in sorted(DATA.rglob("*")):
        rel = src.relative_to(DATA)
        if rel.parts[0] == "reference" or not src.is_file():
            continue
        dst = WORK / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src.stat().st_size > COPY_MAX:
            dst.symlink_to(src.resolve())
        else:
            shutil.copy2(src, dst)


def run(label: str, args: list[str], env: dict, log: Path) -> bool:
    cmd = [sys.executable, *args]
    with open(log, "a") as fh:
        fh.write(f"\n===== {label}: {' '.join(args)}\n")
        fh.flush()
        r = subprocess.run(cmd, cwd=CODE, env=env, stdout=fh, stderr=subprocess.STDOUT)
    print(f"  [{'ok' if r.returncode == 0 else 'FAILED'}] {label}")
    return r.returncode == 0


def compare(pairs: list[tuple[Path, Path, str]]) -> tuple[int, int, list[str]]:
    same, diff, lines = 0, 0, []
    for gen, ref, name in pairs:
        if not gen.exists():
            diff += 1
            lines.append(f"  MISSING   {name} (not generated)")
        elif filecmp.cmp(gen, ref, shallow=False):
            same += 1
            lines.append(f"  identical {name}")
        else:
            diff += 1
            why = f"  (known: {KNOWN[name]})" if name in KNOWN else ""
            lines.append(f"  DIFFERENT {name}{why}")
    return same, diff, lines


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--full", action="store_true", help="also run numbers8.py (needs the Zenodo episode archives)")
    ap.add_argument("--prelim", action="store_true", help="also recompute the round 1-7 analyses from their grades")
    a = ap.parse_args()
    if a.full:
        missing = [p for p in NUMBERS8_INPUTS if not (DATA / p).is_file()]
        if missing:
            print("ERROR: --full needs the raw episode records from both Zenodo archives in data/; missing:",
                  *(f"  data/{p.as_posix()}" for p in missing),
                  "Unpack them first: tar --zstd -xf <archive> -C data/ (see README.md, 'Zenodo data').",
                  sep="\n", file=sys.stderr)
            return 2
    for d in ("paper_main/figures", "paper_main/tables", "paper_full/figures", "paper_full/sections", "logs"):
        (OUT / d).mkdir(parents=True, exist_ok=True)
    log = OUT / "logs" / "reproduce.log"
    log.write_text("")
    print("copying data/ to out/work/data ...")
    make_work_copy()
    env = {**os.environ, "REPL_DATA": str(WORK), "REPL_OUT": str(OUT), "PYTHONPATH": str(CODE),
           "PYTHONDONTWRITEBYTECODE": "1", "MPLBACKEND": "Agg"}
    ok = True
    print("round-8 analysis (from grades and labels):")
    for label, args in ROUND8:
        ok &= run(label, args, env, log)
    print("paper_main:")
    for label, args in PAPER_MAIN:
        ok &= run(label, args, env, log)
    print("paper_full:")
    for label, args in PAPER_FULL:
        ok &= run(label, args, env, log)
    if a.prelim:
        print("rounds 1-7 analyses (from grades and labels):")
        for label, args in PRELIM:
            ok &= run(label, args, env, log)
    if a.full:
        print("raw-episode numbers:")
        ok &= run(NUMBERS8[0], NUMBERS8[1], env, OUT / "logs" / "numbers8.log")
        print(f"    printout: {OUT / 'logs' / 'numbers8.log'}")

    main_pairs = [(OUT / "paper_main/tables" / p.name, p, f"paper_main/tables/{p.name}")
                  for p in sorted((REF / "paper_main/tables").glob("*.tex"))]
    main_pairs += [(OUT / "paper_main/figures" / n, REF / "paper_main/figures" / n, f"paper_main/figures/{n}")
                   for n in ("r8_numbers.json", "r8c_numbers.json")]
    ana_pairs = [(WORK / LIVE_REL / n, DATA / LIVE_REL / n, f"data/{LIVE_REL.as_posix()}/{n}") for n in ANALYSIS_OUT]
    full_pairs = [(OUT / "paper_full/sections" / p.name, p, f"paper_full/sections/{p.name}")
                  for p in sorted((REF / "paper_full/sections").glob("*.tex"))]
    full_pairs.append((OUT / "paper_full/figures/r8b_numbers.json", REF / "paper_full/figures/r8b_numbers.json",
                       "paper_full/figures/r8b_numbers.json"))
    if a.prelim:
        full_pairs += [(WORK / LIVE_REL / n, DATA / LIVE_REL / n, f"data/{LIVE_REL.as_posix()}/{n}") for n in PRELIM_OUT]
    s1, d1, l1 = compare(main_pairs)
    s2, d2, l2 = compare(ana_pairs)
    s3, d3, l3 = compare(full_pairs)
    print("\npaper_main tables and number files vs the published versions (data/reference/):", *l1, sep="\n")
    print("\nround-8 analysis outputs vs the shipped copies (data/):", *l2, sep="\n")
    print("\npaper_full tables and number file vs the published versions (data/reference/)"
          + ("; rounds 1-7 analysis outputs vs the shipped copies (data/)" if a.prelim else "") + ":", *l3, sep="\n")
    unexpected_full = [x for x in l3 if x.startswith("  DIFFERENT") and "(known:" not in x or x.startswith("  MISSING")]
    print(f"\nSUMMARY: paper_main {s1}/{s1 + d1} identical; analysis outputs {s2}/{s2 + d2} identical; paper_full "
          f"{s3}/{s3 + d3} identical ({len(unexpected_full)} unexpected differences); all steps ran: {ok}")
    print("Figures (PDF) are regenerated in out/paper_*/figures/ for visual comparison; they are not compared byte "
          "for byte (PDF metadata).")
    if a.full:
        unexpected = [x for x in l1 + l2 + l3 if not x.startswith("  identical") and "(known:" not in x]
        if not ok or unexpected:
            print("\nFAILED (--full):" + ("" if ok else " a step failed (see out/logs/);")
                  + (f" {len(unexpected)} regenerated outputs differ from the shipped copies:" if unexpected else ""),
                  *unexpected, sep="\n", file=sys.stderr)
            return 1
    return 0 if (ok and d1 == 0) else 1


if __name__ == "__main__":
    raise SystemExit(main())

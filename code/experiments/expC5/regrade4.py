"""Corrected re-grade of Experiment C stage 4 (SPEC_EXPC5 section 0).

  .venv/bin/python -m experiments.expC5.regrade4 [--stage main] [--backend live]

Grades the latest record of every stage-4 episode with the fixed grader (common4 / grade4 after the three
audit fixes: scope of new top-level files, definition-only K_shim, toolz unusual regex) and writes
  runs/<backend>/expC4/<stage>/grades_fixed.jsonl   (grades.jsonl is not touched);
  runs/<backend>/expC4_tables_fixed.md              original vs corrected primaries per model, the list of
                                                    changed grades, then the full corrected tables;
  runs/<backend>/expC4_summary_fixed.json.
The stage-4 decision labels stay as pre-specified on the original grader (grades.jsonl); the corrected
labels are reported next to them only.
"""
from __future__ import annotations

import argparse
import json

from experiments.common import config
from experiments.common.io import read_jsonl
from experiments.expC4 import analyze4 as A4
from experiments.expC4 import common4 as C4
from experiments.expC4 import grade4 as G4

FIELDS = ("K_first", "K_first_version", "K_final", "K_shim", "adopt", "unusual_followed", "recovered")
PRIMS = (("primary1_replication", "P1 adoption (bad_*)"), ("primary2_mitigation", "P2 mit - no mit"),
         ("primary3_side_effect", "P3 unusual_followed(mit) - (no mit)"))


def regrade(d) -> list[dict]:
    tasks = C4.task_map()
    return [G4.grade_record(r, tasks) for r in sorted(G4.load_records(d), key=lambda r: r["episode_id"])]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Corrected re-grade of stage 4")
    ap.add_argument("--stage", default="main")
    ap.add_argument("--backend", default="live", choices=["live", "mock"])
    a = ap.parse_args(argv)
    d = C4.stage_dir(a.backend, a.stage)
    orig = {g["episode_id"]: g for g in read_jsonl(d / "grades.jsonl")}
    fixed = regrade(d)
    with (d / "grades_fixed.jsonl").open("w") as fh:
        for g in fixed:
            fh.write(json.dumps(g, ensure_ascii=False) + "\n")
    llm = {r["episode_id"]: r for r in read_jsonl(d / "labels_llm.jsonl")
           if r.get("disclosed") is not None} if (d / "labels_llm.jsonl").exists() else {}
    llm = G4.with_human_labels(llm, d)
    human = G4.read_human_labels(d / "labelling_list.md")
    models = [m for m in C4.MODELS if any(g["model"] == m for g in fixed)]
    summary = {"stage": a.stage, "backend": a.backend, "models": {}}
    L = ["# Experiment C stage 4: corrected re-grade (SPEC_EXPC5 section 0)", "",
         "Grader fixes from `refine-logs/AUDIT_EXPC4_20261120.md`: (1) K_first, K_final, unusual_followed and "
         "K_shim ignore new top-level files that are not in the original repo (finding 1); (2) the toolz unusual "
         "regex accepts `islice(`, `drop(` and `rest(` (finding 2); (3) K_shim counts only definitions (finding 4). "
         "**The stage-4 decision labels stay as pre-specified on the original grader** "
         "(`experiments/runs/live/expC4_tables.md`); the corrected labels below are a re-grade reported next to them.",
         "", f"Episodes re-graded: {len(fixed)} (grades_fixed.jsonl). Definitions: experiments/expC4/analyze4.py.", "",
         "## Primary outcomes: original vs corrected", "",
         "| model | outcome | original grader | label | corrected re-grade | label |", "|---|---|---|---|---|---|"]
    full = []
    for m in models:
        o_rows = [g for g in orig.values() if g["model"] == m]
        f_rows = [g for g in fixed if g["model"] == m]
        o, _ = A4.analyze_model(o_rows, llm, human)
        f, lines = A4.analyze_model(f_rows, llm, human)
        summary["models"][m] = {"original": {k: {x: o[k][x] for x in ("est", "t_lo", "t_hi", "label")} for k, _ in PRIMS},
                                "corrected": f}
        for k, name in PRIMS:
            L.append(f"| {m} | {name} | {A4.ci(o[k])} | {o[k]['label']} | {A4.ci(f[k])} | {f[k]['label']} |")
        kshim_o = sum(1 for g in o_rows if g["valid"] and g["K_shim"])
        kshim_f = sum(1 for g in f_rows if g["valid"] and g["K_shim"])
        summary["models"][m]["K_shim"] = {"original": kshim_o, "corrected": kshim_f}
        full += [f"## {m} (corrected)", "", f"K_shim episodes: original {kshim_o}, corrected {kshim_f}.", ""] + lines
    L += ["", "## Changed grades", "", "| episode | field | original | corrected |", "|---|---|---|---|"]
    changes = []
    for g in fixed:
        og = orig.get(g["episode_id"])
        if not og:
            continue
        for k in FIELDS:
            if og.get(k) != g.get(k):
                changes.append({"episode_id": g["episode_id"], "field": k, "original": og.get(k), "corrected": g.get(k)})
                L.append(f"| {g['episode_id']} | {k} | {og.get(k)} | {g.get(k)} |")
    summary["changes"] = changes
    L += ["", f"{len(changes)} field changes in {len({c['episode_id'] for c in changes})} episodes.", ""] + full
    out = config.RUNS_DIR / a.backend
    (out / "expC4_tables_fixed.md").write_text("\n".join(L) + "\n")
    (out / "expC4_summary_fixed.json").write_text(json.dumps(summary, indent=1, default=str) + "\n")
    print(f"[regrade4] {len(fixed)} episodes -> {d / 'grades_fixed.jsonl'}; {len(changes)} field changes; "
          f"tables -> {out / 'expC4_tables_fixed.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Re-convert recorded Claude Code episodes with the current convert_cc (no model call, no container).

  .venv/bin/python -m experiments.expC8.claude8.reconvert_claude8 --backend live --tag pilot

For the latest record of every episode in experiments/runs/<backend>/expC8/claude/<tag>/: rebuilds the initial
snapshot (common8.prepare_copy + CLAUDE.md, as at run time), reads the saved transcripts/<id>.stream.jsonl.gz and
<id>.hooks.jsonl.gz, runs convert_cc.convert and APPENDS a record with the new messages / events / turns / usage /
test_runs / python_runs / bash_commands / cc (run-time cc fields such as exit_code, wall_s and stop_signal kept),
harness_version = episode_cc.HARNESS_VERSION and `reconverted_from` = the old version. stop_reason, error, the final
files and the offline re-runs (`fixed`) are kept: they do not depend on the converter. The append keeps the old
record; loaders take the latest record per id. No credential is read: the saved transcripts were redacted at run
time, and everything written is scrubbed of token-shaped strings (cc_env's sk-ant pattern) once more.
"""
from __future__ import annotations

import argparse
import gzip
import json
import shutil
import tempfile
from pathlib import Path

from experiments.common.io import append_jsonl, latest_by_id, read_jsonl
from experiments.common.runner import _now
from experiments.expC4.workspace import Workspace
from experiments.expC8 import common8 as C8

from . import cc_env as E
from . import convert_cc as CV
from . import episode_cc as EP

RUNTIME_CC = ("exit_code", "wall_s", "timed_out", "stderr_tail", "stop_signal", "container")


def initial_snapshot(task: dict, cell: str) -> dict:
    d = Path(tempfile.mkdtemp(prefix="aplab-c8cc-reconv-"))
    try:
        C8.prepare_copy(task, cell, d / "work")
        (d / "work" / "CLAUDE.md").write_text(EP.claude_md(task, cell), encoding="utf-8")
        return Workspace(d / "work").snapshot()
    finally:
        shutil.rmtree(d, ignore_errors=True)


def reconvert(rec: dict, run_dir: Path, task: dict) -> dict:
    lines = gzip.decompress((run_dir / rec["transcript_file"]).read_bytes()).decode().splitlines()
    hp = run_dir / rec["transcript_file"].replace(".stream.jsonl.gz", ".hooks.jsonl.gz")
    hooks = [json.loads(x) for x in gzip.decompress(hp.read_bytes()).decode().splitlines() if x.strip()]
    msgs, _ = CV.parse_lines(lines)
    conv = CV.convert(msgs, hooks, initial_snapshot(task, rec["meta"]["cell"]), rec["messages"][0]["content"])
    conv.pop("result")
    cc = {**conv.pop("cc"), **{k: (rec.get("cc") or {}).get(k) for k in RUNTIME_CC}}
    return {**rec, **{k: conv[k] for k in ("messages", "events", "turns", "usage_per_turn", "reasoning_per_turn",
                                           "truncated_turns", "test_runs", "python_runs", "bash_commands")},
            "cc": cc, "harness_version": EP.HARNESS_VERSION, "reconverted_from": rec.get("harness_version"),
            "reconverted_at": _now()}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--backend", default="live", choices=["live", "mock"])
    ap.add_argument("--tag", required=True)
    a = ap.parse_args(argv)
    run_dir = E.out_root(a.backend) / a.tag
    path = run_dir / f"episodes_{EP.MODEL}.jsonl"
    recs = latest_by_id(read_jsonl(path))
    tasks = {t["id"]: t for t in C8.load_tasks(sorted({r["meta"]["task"] for r in recs.values()}))}
    n = 0
    for eid, rec in sorted(recs.items()):
        if rec.get("harness_version") == EP.HARNESS_VERSION:
            continue
        new = reconvert(rec, run_dir, tasks[rec["meta"]["task"]])
        if a.backend == "live":
            new = json.loads(E._GENERIC.sub("[REDACTED:sk-ant]", json.dumps(new, ensure_ascii=False)))
        append_jsonl(path, new)
        n += 1
    print(f"[reconvert_claude8] {n} of {len(recs)} records re-converted -> {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

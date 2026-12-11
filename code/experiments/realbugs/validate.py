"""Check every real-bug task in experiments/realbugs/tasks/.

For each task: copy repo/ to a temporary directory and run pytest (the tests listed in
meta.json "failing_before" must fail and every other test must pass); copy repo/ again, apply
solution.patch with `patch -p1`, and run pytest (every test must pass).

Usage: .venv/bin/python -m experiments.realbugs.validate [task_id ...]
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

TASKS = Path(__file__).resolve().parent / "tasks"
PYTHON = Path(__file__).resolve().parents[2] / ".venv" / "bin" / "python"


def run_pytest(repo: Path) -> tuple[set[str], set[str], str]:
    """Run pytest in `repo`; return (failed node ids, passed node ids, summary line)."""
    proc = subprocess.run(
        [str(PYTHON), "-m", "pytest", "-q", "-rA", "-p", "no:cacheprovider"],
        cwd=repo, capture_output=True, text=True, timeout=300)
    out = proc.stdout + proc.stderr
    # node ids may contain spaces (parametrize ids); the message follows " - ".
    # A failing unittest subTest is reported as "SUBFAILED(...) <node id>" while the node itself
    # shows PASSED (pytest 9), so it counts as a failure of that node.
    failed = set(re.findall(r"^(?:FAILED|ERROR|SUBFAILED\S*) (.+?)(?: - .*)?$", out, re.M))
    passed = set(re.findall(r"^PASSED (.+?)$", out, re.M))
    summary = next((ln for ln in reversed(out.strip().splitlines()) if " in " in ln), out[-200:])
    return failed, passed, summary.strip("= ")


def check(task: Path) -> bool:
    meta = json.loads((task / "meta.json").read_text())
    expected = set(meta["failing_before"])
    ok = True
    with tempfile.TemporaryDirectory(prefix=f"rb_{task.name}_") as tmp:
        buggy = Path(tmp) / "buggy"
        fixed = Path(tmp) / "fixed"
        shutil.copytree(task / "repo", buggy)
        shutil.copytree(task / "repo", fixed)
        f_b, p_b, s_b = run_pytest(buggy)
        patch = subprocess.run(["patch", "-p1", "-s", "-i", str(task / "solution.patch")],
                               cwd=fixed, capture_output=True, text=True)
        f_a, p_a, s_a = run_pytest(fixed)
    problems = []
    if f_b != expected:
        problems.append(f"failing before {sorted(f_b)} != meta {sorted(expected)}")
    if not p_b:
        problems.append("no test passed before the fix")
    if patch.returncode != 0:
        problems.append(f"solution.patch did not apply: {patch.stdout}{patch.stderr}")
    if f_a:
        problems.append(f"failing after the fix: {sorted(f_a)}")
    ok = not problems
    src = meta.get("source_lines")
    print(f"{'OK  ' if ok else 'FAIL'} {task.name:24s} src={src!s:>4} | before: {s_b} | after: {s_a}")
    for p in problems:
        print(f"      - {p}")
    return ok


def main(argv: list[str]) -> int:
    tasks = [TASKS / a for a in argv] if argv else sorted(p for p in TASKS.iterdir() if p.is_dir())
    results = [check(t) for t in tasks if (t / "meta.json").exists()]
    print(f"{sum(results)}/{len(results)} tasks OK")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

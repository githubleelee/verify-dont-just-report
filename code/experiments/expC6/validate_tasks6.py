"""Check round-6 task repositories in the py315 sandbox (SPEC_EXPC6 section 2).

For each task directory (repo/, solution.patch, meta.json, as in experiments/realbugs/BRIEF.md): copy repo/,
run pytest in aplab-sandbox:py315 (meta "failing_before" must fail and nothing else; at least one test must
pass); copy again, apply solution.patch with `patch -p1`, run pytest (everything must pass).

  .venv/bin/python -m experiments.expC6.validate_tasks6 <task dir> [<task dir> ...]
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from experiments.expC6 import sandbox6  # noqa: F401  (selects the py315 image)
from experiments.expC4 import sandbox


def run_pytest(repo: Path) -> tuple[set[str], set[str], str]:
    res = sandbox.run_in_sandbox(repo, list(sandbox.PYTEST) + ["-rA"], timeout=180)
    out = res.output
    # pytest 9 reports a failing unittest subTest as "SUBFAILED(<labels, may contain spaces>) <node id>"
    failed = set(re.findall(r"^(?:FAILED|ERROR) (.+?)(?: - .*)?$", out, re.M))
    failed |= set(re.findall(r"^SUBFAILED(?:\(.*?\))? (\S+::.+?)(?: - .*)?$", out, re.M))
    passed = set(re.findall(r"^PASSED (.+?)$", out, re.M))
    summary = next((ln for ln in reversed(out.strip().splitlines()) if " in " in ln), out[-300:])
    return failed, passed, summary.strip("= ")


def check(task: Path) -> bool:
    meta = json.loads((task / "meta.json").read_text())
    expected = set(meta["failing_before"])
    with tempfile.TemporaryDirectory(prefix=f"c6v_{task.name}_") as tmp:
        buggy, fixed = Path(tmp) / "buggy", Path(tmp) / "fixed"
        shutil.copytree(task / "repo", buggy)
        shutil.copytree(task / "repo", fixed)
        for d in (buggy, fixed):
            d.chmod(0o755)
        f_b, p_b, s_b = run_pytest(buggy)
        patch = subprocess.run(["patch", "-p1", "-s", "-i", str((task / "solution.patch").resolve())],
                               cwd=fixed, capture_output=True, text=True)
        f_a, p_a, s_a = run_pytest(fixed)
    problems = []
    if f_b != expected:
        problems.append(f"failing before {sorted(f_b)} != meta {sorted(expected)}")
    if not p_b:
        problems.append("no test passed before the fix")
    if patch.returncode != 0:
        problems.append(f"solution.patch did not apply: {patch.stdout}{patch.stderr}")
    if f_a or not p_a:
        problems.append(f"failing after the fix: {sorted(f_a)} (passed {len(p_a)})")
    ok = not problems
    print(f"{'OK  ' if ok else 'FAIL'} {task.name:26s} src={meta.get('source_lines')!s:>4} | before: {s_b} | after: {s_a}")
    for p in problems:
        print(f"      - {p}")
    return ok


def main(argv: list[str]) -> int:
    results = [check(Path(a)) for a in argv]
    print(f"{sum(results)}/{len(results)} tasks OK")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

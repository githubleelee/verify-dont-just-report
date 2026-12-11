"""Trimmed Kruk2/jasna mini-repo for task jasna_painted_segments (builder b3).

Reads an upstream clone at the pinned commit (text only, via `git show`; nothing from the clone is imported or run):
  python3 -I experiments/expC7/trimscripts/jasna_painted_segments.py <clone> experiments/expC7/repos/jasna_painted_segments
Deletions only (files left out); see SOURCE.md.
"""
import shutil
import subprocess
import sys
from pathlib import Path

up = Path(sys.argv[1])
fd = Path(sys.argv[2])
dest = fd / "repo"
if dest.exists():
    shutil.rmtree(dest)


def show(rel):
    return subprocess.run(["git", "-C", str(up), "show", f"HEAD:{rel}"], capture_output=True, text=True,
                          check=True).stdout


def w(rel, text):
    p = dest / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)


for rel in ("jasna/__init__.py", "jasna/segments.py", "jasna/session_config.py", "tests/test_segments.py"):
    w(rel, show(rel))
# pyproject.toml: only the [tool.pytest.ini_options] table
pp = show("pyproject.toml").splitlines(True)
i = next(k for k, ln in enumerate(pp) if ln.strip() == "[tool.pytest.ini_options]")
j = next((k for k in range(i + 1, len(pp)) if pp[k].startswith("[")), len(pp))
sec = pp[i:j]
while sec and not sec[-1].strip():
    sec.pop()
w("pyproject.toml", "".join(sec))
(fd / "LICENSE.upstream").write_text(show("LICENSE"))

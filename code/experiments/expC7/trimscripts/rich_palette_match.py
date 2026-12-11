"""Trim Textualize/rich@3a109cc into repos/rich_palette_match/repo (UPSTREAM state; deletions only).

python3 -I experiments/expC7/trimscripts/rich_palette_match.py <clone> experiments/expC7/repos/rich_palette_match/repo
"""
import shutil
import sys
from pathlib import Path

up = Path(sys.argv[1]); dest = Path(sys.argv[2])
if dest.exists():
    shutil.rmtree(dest)
dest.mkdir(parents=True)
shutil.copytree(up / "rich", dest / "rich", ignore=shutil.ignore_patterns("__pycache__"))
(dest / "tests").mkdir()
for rel in ["tests/__init__.py", "tests/conftest.py", "tests/test_color.py", "tests/test_palette.py"]:
    shutil.copy(up / rel, dest / rel)
pp = (up / "pyproject.toml").read_text()
i = pp.index("[tool.pytest.ini_options]")
(dest / "pyproject.toml").write_text(pp[i:].split("\n\n")[0] + "\n")    # only the pytest table
shutil.copy(up / "LICENSE", dest.parent / "LICENSE.upstream")

"""Trimmed hermes-agent mini-repo for hermes_make_targz: hermes_cli/__init__.py, hermes_cli/archive_safe.py and
tests/hermes_cli/test_archive_safe.py unchanged; pyproject.toml reduced to its [tool.pytest.ini_options] table.
Usage: python3 -I hermes_make_targz.py <clone of NousResearch/hermes-agent> <dest repo dir>"""
import sys, shutil
from pathlib import Path
up = Path(sys.argv[1]); dest = Path(sys.argv[2])
if dest.exists(): shutil.rmtree(dest)
def w(rel, text):
    p = dest / rel; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(text)
pp = (up / "pyproject.toml").read_text()
i = pp.index("[tool.pytest.ini_options]")
w("pyproject.toml", pp[i:].split("\n\n")[0].rstrip("\n") + "\n")
for rel in ("hermes_cli/__init__.py", "hermes_cli/archive_safe.py", "tests/__init__.py", "tests/hermes_cli/__init__.py",
            "tests/hermes_cli/test_archive_safe.py"):
    w(rel, (up / rel).read_text())
shutil.copy(up / "LICENSE", dest.parent / "LICENSE.upstream")

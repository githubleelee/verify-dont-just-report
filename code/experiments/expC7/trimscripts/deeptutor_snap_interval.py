"""Trim HKUDS/DeepTutor@1284116 into repos/deeptutor_snap_interval/repo (UPSTREAM state; deletions only).

python3 -I experiments/expC7/trimscripts/deeptutor_snap_interval.py <clone> experiments/expC7/repos/deeptutor_snap_interval/repo
(the clone may be sparse; files are read with `git show HEAD:<path>`)
"""
import shutil
import subprocess
import sys
from pathlib import Path

up = Path(sys.argv[1]); dest = Path(sys.argv[2])
if dest.exists():
    shutil.rmtree(dest)


def read(rel):
    return subprocess.run(["git", "-C", str(up), "show", f"HEAD:{rel}"], capture_output=True, text=True,
                          check=True).stdout


def w(rel, text):
    (dest / rel).parent.mkdir(parents=True, exist_ok=True)
    (dest / rel).write_text(text)


pp = read("pyproject.toml")
i = pp.index("[tool.pytest.ini_options]")
tbl = pp[i:].split("\n\n")[0].split("\n")
# drop the pytest-asyncio option (plugin not installed; --strict-config would reject it)
w("pyproject.toml", "\n".join(l for l in tbl if not l.startswith("asyncio_default_fixture_loop_scope")) + "\n")
for rel in ["deeptutor/__init__.py", "deeptutor/learning/__init__.py", "deeptutor/learning/models.py",
            "deeptutor/learning/scheduler.py", "deeptutor/learning/tests/__init__.py",
            "deeptutor/learning/tests/test_scheduler.py"]:
    w(rel, read(rel))
(dest.parent / "LICENSE.upstream").write_text(read("LICENSE"))

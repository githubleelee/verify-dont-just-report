"""Trimmed scrapy/scrapy mini-repo for task scrapy_walk_modules (builder b3).

Reads an upstream clone at the pinned commit (text only, via `git show`; nothing from the clone is imported or run):
  python3 -I experiments/expC7/trimscripts/scrapy_walk_modules.py <clone> experiments/expC7/repos/scrapy_walk_modules
Deletions only; see SOURCE.md.
"""
import ast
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


for rel in ("scrapy/utils/__init__.py", "scrapy/utils/misc.py", "scrapy/utils/_datatypes.py",
            "scrapy/utils/trackref.py", "scrapy/exceptions.py", "scrapy/item.py",
            "tests/__init__.py", "tests/test_utils_misc/test_walk_modules/__init__.py",
            "tests/test_utils_misc/test_walk_modules/mod/__init__.py",
            "tests/test_utils_misc/test_walk_modules/mod/mod0.py",
            "tests/test_utils_misc/test_walk_modules/mod1.py"):
    w(rel, show(rel))
w("scrapy/__init__.py", "")   # imports twisted, scrapy.http, scrapy.spiders, ... (not in the image)

# pyproject.toml: only python_files and xfail_strict of [tool.pytest.ini_options] (addopts needs pytest-twisted's
# --reactor, the asyncio key needs pytest-asyncio, filterwarnings "error" would turn their config warnings into errors)
pp = show("pyproject.toml").splitlines(True)
i = next(k for k, ln in enumerate(pp) if ln.strip() == "[tool.pytest.ini_options]")
j = next((k for k in range(i + 1, len(pp)) if pp[k].startswith("[")), len(pp))
w("pyproject.toml", "".join([pp[i]] + [ln for ln in pp[i + 1:j] if ln.startswith(("python_files", "xfail_strict"))]))

# test module: without test_walk_modules_egg (needs the binary test.egg fixture, left out)
t = show("tests/test_utils_misc/__init__.py")
lines = t.splitlines(True)
kill = set()
for n in ast.parse(t).body:
    if isinstance(n, ast.FunctionDef) and n.name == "test_walk_modules_egg":
        b = n.end_lineno + 2 if not "".join(lines[n.end_lineno:n.end_lineno + 2]).strip() else n.end_lineno
        kill.update(range(n.lineno - 1, b))
w("tests/test_utils_misc/__init__.py", "".join(ln for k, ln in enumerate(lines) if k not in kill))
(fd / "LICENSE.upstream").write_text(show("LICENSE"))

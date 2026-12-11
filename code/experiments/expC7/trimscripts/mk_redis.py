"""Trimmed redis-py mini-repo (task redispy_double_string; see repos/redispy_double_string/SOURCE.md).

Deletions only. Kept unchanged: the redis/ package (every module), tests/__init__.py. pyproject.toml: only
[tool.pytest.ini_options], without the asyncio_* and timeout options (plugins not in the image) and without the
filterwarnings entry that names coverage.exceptions (coverage is not installed). tests/test_parsers/test_helpers.py:
without the tests named in argv[3] (comma-separated; see SOURCE.md).
Usage: python3 -I mk_redis.py <clone at the pinned commit> <dest repo dir> [<test names to drop>]
"""
import ast
import shutil
import subprocess
import sys
from pathlib import Path

up = Path(sys.argv[1])
dest = Path(sys.argv[2])
drop = set(sys.argv[3].split(",")) if len(sys.argv) > 3 and sys.argv[3] else set()
if dest.exists():
    shutil.rmtree(dest)
TEST = "tests/test_parsers/test_helpers.py"


def git(*args):  # read from the commit; nothing from the clone is run
    return subprocess.run(["git", "-C", str(up), *args], capture_output=True, text=True, check=True).stdout


def w(rel, text):
    p = dest / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)


for rel in git("ls-tree", "-r", "--name-only", "HEAD", "redis/").split():
    if rel.endswith(".py") or rel.endswith(".typed"):
        w(rel, git("show", f"HEAD:{rel}"))
w("tests/__init__.py", git("show", "HEAD:tests/__init__.py"))

lines = git("show", "HEAD:pyproject.toml").split("\n")
a = lines.index("[tool.pytest.ini_options]")
b = next((i for i in range(a + 1, len(lines)) if lines[i].startswith("[")), len(lines))
while not lines[b - 1].strip():
    b -= 1
tab = [ln for ln in lines[a:b] if not ln.startswith(("asyncio_", "timeout"))
       and "coverage.exceptions" not in ln and "Ignore a coverage warning" not in ln]
w("pyproject.toml", "\n".join(tab) + "\n")

src = git("show", f"HEAD:{TEST}")
tl = src.split("\n")
kill, found = set(), set()
for n in ast.parse(src).body:
    if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n.name in drop:
        kill.update(range(min([n.lineno] + [d.lineno for d in n.decorator_list]) - 1, n.end_lineno))
        found.add(n.name)
assert not drop - found, drop - found
res = []
for i, ln in enumerate(tl):
    if i in kill:
        continue
    if not ln.strip() and len(res) >= 2 and not res[-1].strip() and not res[-2].strip():
        continue
    res.append(ln)
while res and not res[-1].strip():
    res.pop()
w(TEST, "\n".join(res) + "\n")
(dest.parent / "LICENSE.upstream").write_text(git("show", "HEAD:LICENSE"))

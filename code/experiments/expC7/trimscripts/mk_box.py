"""Trimmed python-box mini-repo (task box_list_index; see repos/box_list_index/SOURCE.md).

Deletions only. Kept unchanged: the box/ package (every module, stub and py.typed), test/__init__.py,
test/common.py, the text files of test/data/. pyproject.toml: only [tool.pytest.ini_options] (if present).
test/test_box_list.py: without `from ruamel.yaml import YAML` (ruamel.yaml is not in the image), without the tests that
use YAML, and without the tests named in argv[3] (comma-separated "Class.method" or "function"; see SOURCE.md).
Usage: python3 -I mk_box.py <clone at the pinned commit> <dest repo dir> [<test names to drop>]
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
TEST = "test/test_box_list.py"


def git(*args, text=True):  # read from the commit; nothing from the clone is run
    return subprocess.run(["git", "-C", str(up), *args], capture_output=True, text=text, check=True).stdout


def w(rel, data):
    p = dest / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(data)


for rel in git("ls-tree", "-r", "--name-only", "HEAD", "box/").split():
    w(rel, git("show", f"HEAD:{rel}"))
for rel in ("test/__init__.py", "test/common.py"):
    w(rel, git("show", f"HEAD:{rel}"))
for rel in git("ls-tree", "-r", "--name-only", "HEAD", "test/data/").split():
    raw = git("show", f"HEAD:{rel}", text=False)
    try:
        w(rel, raw.decode("utf-8"))
    except UnicodeDecodeError:
        pass  # binary fixtures (msgpack) are left out: msgpack is not in the image

lines = git("show", "HEAD:pyproject.toml").split("\n")
if "[tool.pytest.ini_options]" in lines:
    a = lines.index("[tool.pytest.ini_options]")
    b = next((i for i in range(a + 1, len(lines)) if lines[i].startswith("[")), len(lines))
    while not lines[b - 1].strip():
        b -= 1
    w("pyproject.toml", "\n".join(lines[a:b]) + "\n")

src = git("show", f"HEAD:{TEST}")
tl = src.split("\n")
tree = ast.parse(src)
kill, found = set(), set()


def span(n):
    return range(min([n.lineno] + [d.lineno for d in n.decorator_list]) - 1, n.end_lineno)


def uses_yaml(n):
    return any(isinstance(x, ast.Name) and x.id == "YAML" for x in ast.walk(n))


for n in tree.body:
    if isinstance(n, ast.ImportFrom) and n.module == "ruamel.yaml":
        kill.update(range(n.lineno - 1, n.end_lineno))
    if isinstance(n, ast.FunctionDef) and (n.name in drop or uses_yaml(n)):
        kill.update(span(n)); found.add(n.name)
    if isinstance(n, ast.ClassDef):
        for m in n.body:
            if isinstance(m, ast.FunctionDef) and (f"{n.name}.{m.name}" in drop or uses_yaml(m)):
                kill.update(span(m)); found.add(f"{n.name}.{m.name}")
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

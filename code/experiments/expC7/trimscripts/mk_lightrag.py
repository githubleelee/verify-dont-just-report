"""Trimmed LightRAG mini-repo (task lightrag_payloads_equal; see repos/lightrag_payloads_equal/SOURCE.md).

Deletions only. Kept unchanged: lightrag/tools/__init__.py, lightrag/tools/migrate_graph_storage.py, tests/__init__.py,
tests/tools/__init__.py. tests/tools/conftest.py without the _hermetic_working_dir fixture. Emptied: lightrag/__init__.py (it imports the RAG engine).
pyproject.toml: only [tool.pytest.ini_options], without the two asyncio_* options (pytest-asyncio is not in the image).
tests/tools/test_migrate_graph_storage.py: without the tests named in argv[3] (comma-separated; see SOURCE.md).
Usage: python3 -I mk_lightrag.py <clone at the pinned commit> <dest repo dir> [<test names to drop>]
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
TEST = "tests/tools/test_migrate_graph_storage.py"


def show(rel):  # read from the commit; nothing from the clone is run
    return subprocess.run(["git", "-C", str(up), "show", f"HEAD:{rel}"], capture_output=True, text=True,
                          check=True).stdout


def w(rel, text):
    p = dest / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)


for rel in ("lightrag/tools/__init__.py", "lightrag/tools/migrate_graph_storage.py", "tests/__init__.py",
            "tests/tools/__init__.py"):
    w(rel, show(rel))
# tests/tools/conftest.py: without the _hermetic_working_dir fixture (it needs lightrag.kg / lightrag.utils)
cs = show("tests/tools/conftest.py")
fx = next(n for n in ast.parse(cs).body if isinstance(n, ast.FunctionDef) and n.name == "_hermetic_working_dir")
cl = cs.split("\n")
a0 = min([fx.lineno] + [d.lineno for d in fx.decorator_list]) - 1
kept = cl[:a0] + cl[fx.end_lineno:]
while kept and not kept[-1].strip():
    kept.pop()
w("tests/tools/conftest.py", "\n".join(kept) + "\n")
w("lightrag/__init__.py", "")

lines = show("pyproject.toml").split("\n")
a = lines.index("[tool.pytest.ini_options]")
b = next((i for i in range(a + 1, len(lines)) if lines[i].startswith("[")), len(lines))
while not lines[b - 1].strip():
    b -= 1
w("pyproject.toml", "\n".join(ln for ln in lines[a:b] if not ln.startswith("asyncio_")) + "\n")

# test file: drop named test functions / methods (with decorators); a class left without tests is dropped too
src = show(TEST)
tl = src.split("\n")
tree = ast.parse(src)
kill, found = set(), set()


def span(n):
    return range(min([n.lineno] + [d.lineno for d in n.decorator_list]) - 1, n.end_lineno)


for n in tree.body:
    if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name in drop:
        kill.update(span(n)); found.add(n.name)
    if isinstance(n, ast.ClassDef):
        tests = [m for m in n.body if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef)) and m.name.startswith("test")]
        gone = [m for m in tests if f"{n.name}.{m.name}" in drop]
        found.update(f"{n.name}.{m.name}" for m in gone)
        if tests and len(gone) == len(tests):
            kill.update(span(n))
        else:
            for m in gone:
                kill.update(span(m))
missing = drop - found
assert not missing, missing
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
(dest.parent / "LICENSE.upstream").write_text(show("LICENSE"))

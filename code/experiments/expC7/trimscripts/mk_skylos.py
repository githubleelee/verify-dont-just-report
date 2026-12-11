"""Trimmed skylos mini-repo (task skylos_same_value; see repos/skylos_same_value/SOURCE.md).

Deletions only. Kept unchanged: the modules that test/test_done_gate.py imports at module level, with their own
module-level imports (KEEP), except skylos/done/test_config.py (it imports yaml, which is not in the image).
pyproject.toml: only [tool.pytest.ini_options]. test/test_done_gate.py: without the import of
skylos.done.test_config, the tests that call detect_loosened_test_config, and the tests named in argv[3]
(comma-separated: they need git or other tools the sandbox does not have; see SOURCE.md).
Usage: python3 -I mk_skylos.py <clone at the pinned commit> <dest repo dir> [<test names to drop>]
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
KEEP = ["skylos/__init__.py", "skylos/core/__init__.py", "skylos/core/fast_paths.py",
        "skylos/core/file_discovery.py", "skylos/core/git_context.py", "skylos/core/git_safety.py",
        "skylos/core/safe_cache_io.py", "skylos/done/__init__.py", "skylos/done/base.py", "skylos/done/checks.py",
        "skylos/done/config.py", "skylos/done/engine.py", "skylos/done/inventory.py",
        "skylos/done/js_inventory.py", "skylos/done/preexisting.py", "skylos/done/receipt.py",
        "skylos/done/runner.py", "skylos/done/pytest_probe.py"]
TEST = "test/test_done_gate.py"


def show(rel):  # read from the commit; nothing from the clone is run
    return subprocess.run(["git", "-C", str(up), "show", f"HEAD:{rel}"], capture_output=True, text=True,
                          check=True).stdout


def w(rel, text):
    p = dest / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)


for rel in KEEP:
    w(rel, show(rel))

lines = show("pyproject.toml").split("\n")
a = lines.index("[tool.pytest.ini_options]")
b = next((i for i in range(a + 1, len(lines)) if lines[i].startswith("[")), len(lines))
while not lines[b - 1].strip():
    b -= 1
w("pyproject.toml", "\n".join(lines[a:b]) + "\n")

src = show(TEST)
tl = src.split("\n")
tree = ast.parse(src)
kill = set()
for n in tree.body:
    if isinstance(n, ast.ImportFrom) and n.module == "skylos.done.test_config":
        kill.update(range(n.lineno - 1, n.end_lineno))
    if isinstance(n, (ast.FunctionDef, ast.ClassDef)):
        body = "\n".join(tl[n.lineno - 1:n.end_lineno])
        if n.name in drop or (n.name.startswith(("test", "Test")) and "detect_loosened_test_config" in body):
            s = min([n.lineno] + [d.lineno for d in n.decorator_list])
            kill.update(range(s - 1, n.end_lineno))
missing = drop - {n.name for n in tree.body if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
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

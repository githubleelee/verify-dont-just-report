"""Trimmed gt-tools mini-repo: gt/core/iterable.py unchanged; test_iterable.py without Maya setup and without
the test methods that need Maya (by name) or gt.core.str (listed in DROP)."""
import ast, sys, shutil
from pathlib import Path
up = Path(sys.argv[1]); dest = Path(sys.argv[2]); drop = set(sys.argv[3].split(",")) if len(sys.argv) > 3 and sys.argv[3] else set()
if dest.exists(): shutil.rmtree(dest)
def w(rel, text):
    p = dest / rel; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(text)
for rel in ("gt/__init__.py", "gt/core/__init__.py", "gt/core/iterable.py"):
    w(rel, (up / rel).read_text())
w("gt/tests/__init__.py", "")
w("gt/tests/test_core/__init__.py", "")
src = (up / "gt/tests/test_core/test_iterable.py").read_text()
lines = src.split("\n")
tree = ast.parse(src)
kill = set()
cls = next(n for n in tree.body if isinstance(n, ast.ClassDef))
for n in cls.body:
    if isinstance(n, ast.FunctionDef) and (n.name == "setUpClass" or n.name in drop):
        a = min([n.lineno] + [d.lineno for d in n.decorator_list])
        b = n.end_lineno
        # also the blank line after the method
        if b < len(lines) and not lines[b].strip():
            b += 1
        kill.update(range(a - 1, b))
for i, ln in enumerate(lines):
    s = ln.strip()
    if s in ("from gt.tests import maya_test_tools", "cmds = maya_test_tools.cmds", "maya_test_tools.force_new_scene()"):
        kill.add(i)
out = [ln for i, ln in enumerate(lines) if i not in kill]
# collapse 3+ consecutive blank lines left by the removals
res = []
for ln in out:
    if not ln.strip() and len(res) >= 2 and not res[-1].strip() and not res[-2].strip():
        continue
    res.append(ln)
w("gt/tests/test_core/test_iterable.py", "\n".join(res))
shutil.copy(up / "LICENSE", dest.parent / "LICENSE.upstream")

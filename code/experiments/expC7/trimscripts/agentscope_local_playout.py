"""Trimmed agentscope mini-repo for agentscope_local_playout: the realtime transport modules and
tests/realtime_local_transport_test.py unchanged; src/agentscope/__init__.py emptied; src/agentscope/realtime/__init__.py
keeps only the imports (and __all__ entries) of _playout and _transport; plus the one allowed addition, a pytest.ini
with pythonpath = src (upstream has no pytest configuration and relies on the installed package).
Usage: python3 -I agentscope_local_playout.py <clone of agentscope-ai/agentscope> <dest repo dir>"""
import ast, sys, shutil
from pathlib import Path
up = Path(sys.argv[1]); dest = Path(sys.argv[2])
if dest.exists(): shutil.rmtree(dest)
def w(rel, text):
    p = dest / rel; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(text)
w("pytest.ini", "[pytest]\npythonpath = src\n")  # the one allowed addition (src layout, no upstream pytest config)
w("src/agentscope/__init__.py", "")
for rel in ("src/agentscope/_logging.py", "src/agentscope/realtime/_playout.py",
            "src/agentscope/realtime/_transport/__init__.py", "src/agentscope/realtime/_transport/_base.py",
            "src/agentscope/realtime/_transport/_local.py", "tests/realtime_local_transport_test.py"):
    w(rel, (up / rel).read_text())
# realtime/__init__.py: delete the import statements of the other submodules and their names in __all__
KEEP_MODS = {"_playout", "_transport"}
text = (up / "src/agentscope/realtime/__init__.py").read_text()
lines = text.split("\n")
tree = ast.parse(text)
kill, dropped = set(), set()
for n in tree.body:
    if isinstance(n, ast.ImportFrom) and n.level == 1 and n.module not in KEEP_MODS:
        kill.update(range(n.lineno - 1, n.end_lineno))
        dropped.update(a.asname or a.name for a in n.names)
    if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "__all__":
        for elt in n.value.elts:
            if elt.value in dropped:
                kill.add(elt.lineno - 1)
out = [ln for i, ln in enumerate(lines) if i not in kill]
# comment lines inside __all__ that only headed deleted names are left in place (harmless)
w("src/agentscope/realtime/__init__.py", "\n".join(out))
shutil.copy(up / "LICENSE", dest.parent / "LICENSE.upstream")

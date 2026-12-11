"""Trimmed spec-kit mini-repo for speckit_atomic_write: src/specify_cli/integrations/_file_changes.py and
tests/integrations/test_file_changes.py unchanged; the two package __init__.py emptied; pyproject.toml reduced to
its [tool.pytest.ini_options] table without addopts, plus the one allowed addition pythonpath = ["src"].
Usage: python3 -I speckit_atomic_write.py <clone of github/spec-kit> <dest repo dir>"""
import sys, shutil
from pathlib import Path
up = Path(sys.argv[1]); dest = Path(sys.argv[2])
if dest.exists(): shutil.rmtree(dest)
def w(rel, text):
    p = dest / rel; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(text)
pp = (up / "pyproject.toml").read_text()
i = pp.index("[tool.pytest.ini_options]")
tbl = pp[i:].split("\n\n")[0].split("\n")
j = next(k for k, l in enumerate(tbl) if l.startswith("addopts"))
k = next(k for k in range(j, len(tbl)) if tbl[k].strip() == "]")
tbl = tbl[:j] + tbl[k + 1:]
tbl.insert(tbl.index('testpaths = ["tests"]') + 1, 'pythonpath = ["src"]')  # the one allowed addition (src layout)
w("pyproject.toml", "\n".join(tbl).rstrip("\n") + "\n")
w("src/specify_cli/__init__.py", "")
w("src/specify_cli/integrations/__init__.py", "")
for rel in ("src/specify_cli/integrations/_file_changes.py", "tests/__init__.py", "tests/integrations/__init__.py",
            "tests/integrations/test_file_changes.py"):
    w(rel, (up / rel).read_text())
shutil.copy(up / "LICENSE", dest.parent / "LICENSE.upstream")

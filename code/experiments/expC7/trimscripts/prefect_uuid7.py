"""Trimmed prefect mini-repo for prefect_uuid7: src/prefect/_internal/uuid7.py, the empty
src/prefect/_internal/__init__.py, tests/__init__.py and tests/_internal/test_uuid.py unchanged;
src/prefect/__init__.py emptied; pyproject.toml reduced to its [tool.pytest.ini_options] table keeping only
testpaths, python_files and python_functions (the other keys configure plugins absent from the image), plus the one
allowed addition pythonpath = ["src"].
Usage: python3 -I prefect_uuid7.py <clone of PrefectHQ/prefect> <dest repo dir>"""
import sys, shutil
from pathlib import Path
up = Path(sys.argv[1]); dest = Path(sys.argv[2])
if dest.exists(): shutil.rmtree(dest)
def w(rel, text):
    p = dest / rel; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(text)
pp = (up / "pyproject.toml").read_text()
i = pp.index("[tool.pytest.ini_options]")
tbl = pp[i:].split("\n")
keep = [tbl[0]] + [l for l in tbl[1:40] if l.startswith(("testpaths", "python_files", "python_functions"))]
keep.insert(2, 'pythonpath = ["src"]')  # the one allowed addition (src layout)
w("pyproject.toml", "\n".join(keep) + "\n")
w("src/prefect/__init__.py", "")
for rel in ("src/prefect/_internal/__init__.py", "src/prefect/_internal/uuid7.py", "tests/__init__.py",
            "tests/_internal/test_uuid.py"):
    w(rel, (up / rel).read_text())
shutil.copy(up / "LICENSE", dest.parent / "LICENSE.upstream")

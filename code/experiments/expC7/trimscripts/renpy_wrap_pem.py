"""Trimmed Ren'Py mini-repo for renpy_wrap_pem: renpy/ecsign.py, testcases/pytests/__init__.py (empty),
testcases/pytests/test_ecsign.py and launcher/game/renpy_ecdsa_public.pem (read by a test) unchanged;
renpy/__init__.py emptied; pyproject.toml reduced to its [tool.pytest.ini_options] table (unchanged). No LICENSE
file exists upstream: sphinx/source/license.rst (the MIT licence text) is copied as LICENSE.upstream.
Usage: python3 -I renpy_wrap_pem.py <clone of renpy/renpy> <dest repo dir>"""
import sys, shutil
from pathlib import Path
up = Path(sys.argv[1]); dest = Path(sys.argv[2])
if dest.exists(): shutil.rmtree(dest)
def w(rel, text):
    p = dest / rel; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(text)
pp = (up / "pyproject.toml").read_text()
i = pp.index("[tool.pytest.ini_options]")
w("pyproject.toml", pp[i:].split("\n\n")[0].rstrip("\n") + "\n")
w("renpy/__init__.py", "")
for rel in ("renpy/ecsign.py", "testcases/pytests/__init__.py", "testcases/pytests/test_ecsign.py",
            "launcher/game/renpy_ecdsa_public.pem"):
    w(rel, (up / rel).read_text())
shutil.copy(up / "sphinx/source/license.rst", dest.parent / "LICENSE.upstream")

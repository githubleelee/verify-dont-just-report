"""Trimmed headroom mini-repo (task headroom_cjk_char; see repos/headroom_cjk_char/SOURCE.md).

Deletions only. Kept unchanged: headroom/transforms/adaptive_sizer.py, tests/__init__.py, tests/test_adaptive_sizer.py.
Emptied: headroom/__init__.py and headroom/transforms/__init__.py (they import the whole SDK: onnxruntime, litellm,
compressors with optional native deps). pyproject.toml: only [tool.pytest.ini_options], without `addopts` and
`asyncio_mode` (pytest-asyncio is not in the image).
Usage: python3 -I mk_headroom.py <clone at the pinned commit> <dest repo dir>
"""
import shutil
import subprocess
import sys
from pathlib import Path

up = Path(sys.argv[1])
dest = Path(sys.argv[2])
if dest.exists():
    shutil.rmtree(dest)


def show(rel):  # read from the commit (the clone may be a sparse checkout); nothing from the clone is run
    return subprocess.run(["git", "-C", str(up), "show", f"HEAD:{rel}"], capture_output=True, text=True,
                          check=True).stdout


def w(rel, text):
    p = dest / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)


for rel in ("headroom/transforms/adaptive_sizer.py", "tests/__init__.py", "tests/test_adaptive_sizer.py"):
    w(rel, show(rel))
w("headroom/__init__.py", "")
w("headroom/transforms/__init__.py", "")

lines = show("pyproject.toml").split("\n")
a = lines.index("[tool.pytest.ini_options]")
b = next(i for i in range(a + 1, len(lines)) if lines[i].startswith("["))
while not lines[b - 1].strip():
    b -= 1
tab = lines[a:b]
drop = {i for i, ln in enumerate(tab) if ln.startswith(("addopts", "asyncio_mode"))}
# the comment block directly above addopts explains addopts only
i = min(i for i, ln in enumerate(tab) if ln.startswith("addopts")) - 1
while tab[i].startswith("#"):
    drop.add(i)
    i -= 1
w("pyproject.toml", "\n".join(ln for i, ln in enumerate(tab) if i not in drop) + "\n")
(dest.parent / "LICENSE.upstream").write_text(show("LICENSE"))

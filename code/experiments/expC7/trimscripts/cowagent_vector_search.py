"""Trim zhayujie/CowAgent@29e6332 into repos/cowagent_vector_search/repo (UPSTREAM state; deletions only).

python3 -I experiments/expC7/trimscripts/cowagent_vector_search.py <clone> experiments/expC7/repos/cowagent_vector_search/repo
"""
import shutil
import sys
from pathlib import Path

up = Path(sys.argv[1]); dest = Path(sys.argv[2])
if dest.exists():
    shutil.rmtree(dest)


def w(rel, text):
    (dest / rel).parent.mkdir(parents=True, exist_ok=True)
    (dest / rel).write_text(text)


def cp(rel):
    w(rel, (up / rel).read_text())


w("agent/memory/__init__.py", "")                       # emptied: it imports the whole memory package
cp("agent/memory/storage.py")
cp("agent/memory/vector_backend.py")
cp("common/log.py")
cf = (up / "tests/conftest.py").read_text().split("\n")
cut = next(i for i, ln in enumerate(cf) if ln.startswith("_WEB_DIR = "))
w("tests/conftest.py", "\n".join(cf[:cut]).rstrip("\n") + "\n")  # keep up to the env redirection; drop the rest
cp("tests/test_vector_backend.py")
cp("tests/test_vector_row_corruption.py")
shutil.copy(up / "LICENSE", dest.parent / "LICENSE.upstream")

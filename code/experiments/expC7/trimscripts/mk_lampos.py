"""Trimmed lampOS mini-repo (task lampos_cache_usage; see repos/lampos_cache_usage/SOURCE.md).

Deletions only: runtimes/hermes/cache_usage_patch.py and runtimes/hermes/cache_usage_patch_test.py are copied
unchanged; everything else is left out (pytest's rootdir insertion puts runtimes/hermes on sys.path, as
`python3 -m unittest discover` run there does upstream).
Usage: python3 -I mk_lampos.py <clone at the pinned commit> <dest repo dir>
"""
import shutil
import subprocess
import sys
from pathlib import Path

up = Path(sys.argv[1])
dest = Path(sys.argv[2])
if dest.exists():
    shutil.rmtree(dest)


def show(rel):  # read from the commit; nothing from the clone is run
    return subprocess.run(["git", "-C", str(up), "show", f"HEAD:{rel}"], capture_output=True, text=True,
                          check=True).stdout


for rel in ("runtimes/hermes/cache_usage_patch.py", "runtimes/hermes/cache_usage_patch_test.py"):
    p = dest / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(show(rel))
(dest.parent / "LICENSE.upstream").write_text(show("LICENSE"))

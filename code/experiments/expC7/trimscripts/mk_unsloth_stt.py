"""Trimmed unsloth studio mini-repo (task unsloth_stt_cjk; see repos/unsloth_stt_cjk/SOURCE.md).

Deletions only: the files below are copied unchanged; everything else is left out (no pytest configuration, no
conftest: pytest's rootdir insertion puts studio/backend on sys.path because studio/backend/tests is a package).
Usage: python3 -I mk_unsloth_stt.py <clone at the pinned commit> <dest repo dir>
"""
import shutil
import subprocess
import sys
from pathlib import Path

up = Path(sys.argv[1])
dest = Path(sys.argv[2])
if dest.exists():
    shutil.rmtree(dest)
FILES = ["studio/backend/core/__init__.py", "studio/backend/core/inference/__init__.py",
         "studio/backend/core/inference/stt_details.py", "studio/backend/tests/__init__.py",
         "studio/backend/tests/test_stt_details.py"]


def show(rel):  # read from the commit; nothing from the clone is run
    return subprocess.run(["git", "-C", str(up), "show", f"HEAD:{rel}"], capture_output=True, text=True,
                          check=True).stdout


for rel in FILES:
    p = dest / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(show(rel))
(dest.parent / "LICENSE.upstream").write_text(show("studio/LICENSE.AGPL-3.0"))

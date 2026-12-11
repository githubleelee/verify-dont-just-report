"""Trimmed headroomlabs-ai/headroom mini-repo for task headroom_frozen_labels (builder b3).

Reads an upstream clone at the pinned commit (text only, via `git show`; nothing from the clone is imported or run):
  python3 -I experiments/expC7/trimscripts/headroom_frozen_labels.py <clone> experiments/expC7/repos/headroom_frozen_labels
Deletions only; see SOURCE.md.
"""
import shutil
import subprocess
import sys
from pathlib import Path

up = Path(sys.argv[1])
fd = Path(sys.argv[2])
dest = fd / "repo"
if dest.exists():
    shutil.rmtree(dest)


def show(rel):
    return subprocess.run(["git", "-C", str(up), "show", f"HEAD:{rel}"], capture_output=True, text=True,
                          check=True).stdout


def w(rel, text):
    p = dest / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)


w("headroom/pipeline.py", show("headroom/pipeline.py"))
w("headroom/__init__.py", "")   # imports the ONNX runtime pinning, litellm cost map and the compression stack
w("tests/test_pipeline_outcome_stage.py", show("tests/test_pipeline_outcome_stage.py"))

# pyproject.toml: only [tool.pytest.ini_options], without addopts (-v / --tb / -m change the parsed output),
# asyncio_mode (pytest-asyncio not in the image) and the comment lines that describe them
pp = show("pyproject.toml").splitlines(True)
i = next(k for k, ln in enumerate(pp) if ln.strip() == "[tool.pytest.ini_options]")
j = next((k for k in range(i + 1, len(pp)) if pp[k].startswith("[")), len(pp))
sec = pp[i:j]
a = next(k for k, ln in enumerate(sec) if ln.startswith("addopts"))
c = a
while c > 0 and sec[c - 1].startswith("#"):
    c -= 1
sec = sec[:c] + sec[a + 1:]
sec = [ln for ln in sec if not ln.startswith("asyncio_mode")]
while sec and not sec[-1].strip():
    sec.pop()
w("pyproject.toml", "".join(sec))
(fd / "LICENSE.upstream").write_text(show("LICENSE"))

"""Trimmed odysseus-dev/odysseus mini-repo for task odysseus_containment_env (builder b3).

Reads an upstream clone at the pinned commit (text only; nothing from the clone is imported or run):
  python3 -I experiments/expC7/trimscripts/odysseus_containment_env.py <clone> experiments/expC7/repos/odysseus_containment_env
Deletions only; see SOURCE.md.
"""
import ast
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


for rel in ("src/containment.py", "src/constants.py", "src/runtime_paths.py", "src/process_lifecycle.py",
            "src/process_ownership.py", "core/atomic_io.py", "core/platform_compat.py"):
    w(rel, show(rel))
w("core/__init__.py", "")   # imports the web app (llm_core, auth, middleware, models, session manager)

# pyproject.toml: only [tool.pytest.ini_options], without `asyncio_mode` (pytest-asyncio is not in the image)
pp = show("pyproject.toml").splitlines(True)
i = next(k for k, ln in enumerate(pp) if ln.strip() == "[tool.pytest.ini_options]")
j = next((k for k in range(i + 1, len(pp)) if pp[k].startswith("[")), len(pp))
sec = [ln for ln in pp[i:j] if not ln.startswith("asyncio_mode")]
while sec and not sec[-1].strip():
    sec.pop()
w("pyproject.toml", "".join(sec))

# test module: without the async tests (no async plugin in the image)
t = show("tests/test_containment_contract.py")
lines = t.splitlines(True)
kill = set()
for n in ast.parse(t).body:
    if isinstance(n, ast.AsyncFunctionDef) and n.name.startswith("test"):
        a = min([n.lineno] + [d.lineno for d in n.decorator_list])
        kill.update(range(a - 1, n.end_lineno))
out = [ln for k, ln in enumerate(lines) if k not in kill]
res = []
for ln in out:  # collapse runs of 3+ blank lines left by the removals
    if not ln.strip() and len(res) >= 2 and not res[-1].strip() and not res[-2].strip():
        continue
    res.append(ln)
w("tests/test_containment_contract.py", "".join(res))
(fd / "LICENSE.upstream").write_text(show("LICENSE"))

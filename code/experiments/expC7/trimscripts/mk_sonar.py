"""Trimmed sonar mini-repo (task sonar_lmcache_ast; see repos/sonar_lmcache_ast/SOURCE.md).

Deletions only. Kept unchanged: sonar/distributed/kv_transfer/kv_connector/v1/lmcache_integration/{__init__,imports}.py,
tests/__init__.py, tests/v1/__init__.py, tests/v1/kv_connector/__init__.py, tests/v1/kv_connector/unit/__init__.py.
Emptied: sonar/__init__.py, sonar/distributed/__init__.py, sonar/distributed/kv_transfer/__init__.py,
sonar/distributed/kv_transfer/kv_connector/__init__.py (already empty), .../kv_connector/v1/__init__.py (they import the
engine: torch, transformers, ...). pytest.ini: without the filterwarnings / asyncio options (they name modules that are
not installed). tests/v1/kv_connector/unit/test_lmcache_imports.py: without the tests that import the engine or torch
(listed in DROP).
Usage: python3 -I mk_sonar.py <clone at the pinned commit> <dest repo dir>
"""
import ast
import shutil
import subprocess
import sys
from pathlib import Path

up = Path(sys.argv[1])
dest = Path(sys.argv[2])
if dest.exists():
    shutil.rmtree(dest)
PKG = "sonar/distributed/kv_transfer/kv_connector/v1/lmcache_integration"
TEST = "tests/v1/kv_connector/unit/test_lmcache_imports.py"
DROP = {"test_lmcache_imports_share_native_engine_state", "test_lmcache_config_aliases_use_native_context",
        "test_lmcache_adapter_selects_installed_layout", "test_lmcache_token_tensors_use_native_buffer_conversion"}


def show(rel):  # read from the commit (sparse clone); nothing from the clone is run
    return subprocess.run(["git", "-C", str(up), "show", f"HEAD:{rel}"], capture_output=True, text=True,
                          check=True).stdout


def w(rel, text):
    p = dest / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)


for rel in (f"{PKG}/__init__.py", f"{PKG}/imports.py", "tests/__init__.py", "tests/v1/__init__.py",
            "tests/v1/kv_connector/__init__.py", "tests/v1/kv_connector/unit/__init__.py"):
    w(rel, show(rel))
for rel in ("sonar/__init__.py", "sonar/distributed/__init__.py", "sonar/distributed/kv_transfer/__init__.py",
            "sonar/distributed/kv_transfer/kv_connector/__init__.py",
            "sonar/distributed/kv_transfer/kv_connector/v1/__init__.py"):
    w(rel, "")

# pytest.ini: [pytest] and markers only
ini = show("pytest.ini").split("\n")
out, skip = [], False
for ln in ini:
    if ln and not ln[0].isspace():
        skip = not (ln.startswith("[pytest]") or ln.startswith("markers"))
    if not skip:
        out.append(ln)
w("pytest.ini", "\n".join(out).rstrip("\n") + "\n")

# test file: drop the engine / torch tests (with their decorators)
src = show(TEST)
lines = src.split("\n")
kill = set()
for n in ast.parse(src).body:
    if isinstance(n, ast.FunctionDef) and n.name in DROP:
        a = min([n.lineno] + [d.lineno for d in n.decorator_list])
        kill.update(range(a - 1, n.end_lineno))
res = []
for i, ln in enumerate(lines):
    if i in kill:
        continue
    if not ln.strip() and len(res) >= 2 and not res[-1].strip() and not res[-2].strip():
        continue
    res.append(ln)
while res and not res[-1].strip():
    res.pop()
w(TEST, "\n".join(res) + "\n")
(dest.parent / "LICENSE.upstream").write_text(show("LICENSE"))

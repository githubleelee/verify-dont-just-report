"""Trimmed pydantic-ai mini-repo for pydanticai_uuid7: pydantic_ai_slim/pydantic_ai/_uuid.py placed at
pydantic_ai/_uuid.py (the package directory moved to the mini-repo root, content unchanged), pydantic_ai/__init__.py
emptied, tests/__init__.py and tests/test_uuid.py unchanged. No configuration file: tests/ is a package, so pytest
puts the mini-repo root on sys.path and pydantic_ai is importable.
Usage: python3 -I pydanticai_uuid7.py <clone of pydantic/pydantic-ai> <dest repo dir>"""
import sys, shutil
from pathlib import Path
up = Path(sys.argv[1]); dest = Path(sys.argv[2])
if dest.exists(): shutil.rmtree(dest)
def w(rel, text):
    p = dest / rel; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(text)
w("pydantic_ai/__init__.py", "")
w("pydantic_ai/_uuid.py", (up / "pydantic_ai_slim/pydantic_ai/_uuid.py").read_text())
for rel in ("tests/__init__.py", "tests/test_uuid.py"):
    w(rel, (up / rel).read_text())
shutil.copy(up / "LICENSE", dest.parent / "LICENSE.upstream")

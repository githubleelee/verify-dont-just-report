"""Trimmed cmux mini-repo for cmux_jsonline_recv: the pure-Python bindings package cmux-tui/bindings/python/cmux/
and its tests/ unchanged (minus the test files listed in DROP), moved to the mini-repo root; plus the one allowed
addition, an empty root conftest.py (flat layout; upstream relies on the installed package).
Usage: python3 -I cmux_jsonline_recv.py <clone of manaflow-ai/cmux> <dest repo dir>"""
import sys, shutil
from pathlib import Path
up = Path(sys.argv[1]); dest = Path(sys.argv[2])
base = up / "cmux-tui/bindings/python"
DROP = {"tests/test_package_consumer.py",  # builds and installs the package with pip (subprocess, network)
        "tests/test_resource_api.py"}  # its resource client reader thread spins forever on the injected version (the whole run times out)
if dest.exists(): shutil.rmtree(dest)
for p in sorted(base.rglob("*")):
    rel = p.relative_to(base).as_posix()
    if p.is_file() and rel.split("/")[0] in ("cmux", "tests") and rel not in DROP and "__pycache__" not in rel:
        q = dest / rel; q.parent.mkdir(parents=True, exist_ok=True); shutil.copy(p, q)
(dest / "conftest.py").write_text("")  # the one allowed addition (flat layout)
shutil.copy(up / "LICENSE", dest.parent / "LICENSE.upstream")

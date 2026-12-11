"""Trimmed odysseus mini-repo for odysseus_upload_owner (see repos/odysseus_upload_owner/SOURCE.md for the trims).
Usage: python3 -I odysseus_upload_owner.py <clone of odysseus-dev/odysseus> <dest repo dir>"""
import ast, sys, shutil
from pathlib import Path
up = Path(sys.argv[1]); dest = Path(sys.argv[2])
if dest.exists(): shutil.rmtree(dest)
def w(rel, text):
    p = dest / rel; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(text)
def drop(text, kill_names=(), kill_import_modules=()):
    """delete top-level defs named in kill_names and top-level import statements of the given modules"""
    lines = text.split("\n"); tree = ast.parse(text); kill = set()
    for n in tree.body:
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n.name in kill_names:
            a = min([n.lineno] + [d.lineno for d in n.decorator_list]); kill.update(range(a - 1, n.end_lineno))
        if isinstance(n, ast.ImportFrom) and n.module in kill_import_modules:
            kill.update(range(n.lineno - 1, n.end_lineno))
    return "\n".join(l for i, l in enumerate(lines) if i not in kill)
pp = (up / "pyproject.toml").read_text()
i = pp.index("[tool.pytest.ini_options]")
w("pyproject.toml", "[tool.pytest.ini_options]\n" + next(l for l in pp[i:].split("\n") if l.startswith("testpaths")) + "\n")
w("conftest.py", "")  # the one allowed addition (flat layout; upstream's tests/conftest.py is left out)
w("core/__init__.py", "")
for rel in ("core/constants.py", "src/constants.py", "src/runtime_paths.py", "src/path_confinement.py",
            "routes/__init__.py", "tests/test_personal_upload_isolation.py"):
    w(rel, (up / rel).read_text())
uh = (up / "src/upload_handler.py").read_text()
uh_tree = ast.parse(uh)
keep_defs = {"secure_filename"}
names = [n.name for n in uh_tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))]
lines = uh.split("\n"); kill = set()
for n in uh_tree.body:
    if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        if n.name in keep_defs: continue
        a = min([n.lineno] + [d.lineno for d in n.decorator_list]); kill.update(range(a - 1, n.end_lineno))
    elif isinstance(n, ast.Import) and all(a.name in ("os", "re") for a in n.names):
        continue
    elif isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant) and n is uh_tree.body[0]:
        continue  # module docstring
    else:
        kill.update(range(n.lineno - 1, n.end_lineno))
w("src/upload_handler.py", "\n".join(l for i, l in enumerate(lines) if i not in kill))
pr = (up / "routes/personal_routes.py").read_text()
w("routes/personal_routes.py", drop(pr, kill_names={"setup_personal_routes"},
  kill_import_modules={"fastapi", "fastapi.concurrency", "src.request_models", "src.rag_singleton",
                       "src.auth_helpers", "core.middleware", "src.upload_limits"}))
shutil.copy(up / "LICENSE", dest.parent / "LICENSE.upstream")

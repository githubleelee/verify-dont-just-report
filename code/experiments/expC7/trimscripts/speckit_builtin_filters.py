"""Trimmed github/spec-kit mini-repo for task speckit_builtin_filters (builder b3).

Reads an upstream clone (text only; nothing from the clone is imported or run) and writes the trimmed UPSTREAM state:
  python3 -I experiments/expC7/trimscripts/speckit_builtin_filters.py <clone> experiments/expC7/repos/speckit_builtin_filters
Every change is a deletion of whole lines, except the one addition allowed by SPEC_EXPC7 2.3 "Import configuration"
(`pythonpath = ["src"]` in the existing [tool.pytest.ini_options]); see SOURCE.md.
"""
import ast
import shutil
import sys
from pathlib import Path

up = Path(sys.argv[1])
fd = Path(sys.argv[2])
dest = fd / "repo"
if dest.exists():
    shutil.rmtree(dest)


def w(rel, text):
    p = dest / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)


def drop_lines(text, pred):
    return "".join(ln for ln in text.splitlines(True) if not pred(ln))


def drop_top(text, names=(), calls=(), import_from=()):
    """Delete top-level defs named in `names`, expression statements calling a name in `calls`, and
    `from <mod> import ...` statements whose module is in `import_from` (whole statement spans)."""
    tree = ast.parse(text)
    lines = text.splitlines(True)
    kill = set()
    for n in tree.body:
        hit = False
        if isinstance(n, (ast.FunctionDef, ast.ClassDef)) and n.name in names:
            hit = True
        elif isinstance(n, ast.Expr) and isinstance(n.value, ast.Call) and getattr(n.value.func, "id", None) in calls:
            hit = True
        elif isinstance(n, ast.ImportFrom) and ("." * n.level + (n.module or "")) in import_from:
            hit = True
        if hit:
            a = min([n.lineno] + [d.lineno for d in getattr(n, "decorator_list", [])])
            kill.update(range(a - 1, n.end_lineno))
    return "".join(ln for i, ln in enumerate(lines) if i not in kill)


def drop_methods(text, needles):
    """Delete test methods (inside top-level classes) whose source mentions one of `needles`, then classes left
    without methods."""
    tree = ast.parse(text)
    lines = text.splitlines(True)
    kill = set()
    for c in tree.body:
        if not isinstance(c, ast.ClassDef):
            continue
        meths = [m for m in c.body if isinstance(m, ast.FunctionDef)]
        gone = []
        for m in meths:
            src = "".join(lines[m.lineno - 1:m.end_lineno])
            if any(nd in src for nd in needles):
                a = min([m.lineno] + [d.lineno for d in m.decorator_list])
                kill.update(range(a - 1, m.end_lineno))
                gone.append(m)
        if meths and len(gone) == len(meths):
            kill.update(range(c.lineno - 1, c.end_lineno))
    out = [ln for i, ln in enumerate(lines) if i not in kill]
    res = []
    for ln in out:  # collapse runs of 3+ blank lines left by the removals
        if not ln.strip() and len(res) >= 2 and not res[-1].strip() and not res[-2].strip():
            continue
        res.append(ln)
    return "".join(res)


# pyproject.toml: only [tool.pytest.ini_options], without addopts (-v / --tb change the output the harness parses)
pp = (up / "pyproject.toml").read_text().splitlines(True)
i = next(k for k, ln in enumerate(pp) if ln.strip() == "[tool.pytest.ini_options]")
j = next(k for k in range(i + 1, len(pp)) if pp[k].startswith("["))
sec = pp[i:j]
a = next(k for k, ln in enumerate(sec) if ln.startswith("addopts"))
b = next(k for k in range(a, len(sec)) if sec[k].strip() == "]")
sec = sec[:a] + sec[b + 1:]
while sec and not sec[-1].strip():
    sec.pop()
sec.insert(2, 'pythonpath = ["src"]\n')   # the one allowed addition (SPEC_EXPC7 2.3 "Import configuration")
w("pyproject.toml", "".join(sec))

P = "src/specify_cli/"
w(P + "__init__.py", "")                               # imports typer / rich and every CLI command module
w(P + "workflows/function/__init__.py", "")            # imports typer and the CLI commands
w(P + "workflows/base.py", (up / (P + "workflows/base.py")).read_text())
w(P + "workflows/expressions/filters.py", (up / (P + "workflows/expressions/filters.py")).read_text())

# workflows/__init__.py: without the import-time registration of the built-in step types (step modules need yaml)
t = (up / (P + "workflows/__init__.py")).read_text()
w(P + "workflows/__init__.py", drop_top(t, names={"_register_builtin_steps"}, calls={"_register_builtin_steps"}))

# expressions/__init__.py: only the re-exports of .filters (the other submodules need lark)
FILTER_NAMES = {"BUILTIN_FILTERS", "FILTER_TABLE", "_REGISTERED_FILTERS", "format_filter_usage",
                "register_custom_filter", "unregister_custom_filter", "unregister_custom_filters"}
t = (up / (P + "workflows/expressions/__init__.py")).read_text()
t = drop_top(t, import_from={".api", ".diagnostics", ".engine", ".template"})
tl = t.splitlines(True)
s = next(k for k, ln in enumerate(tl) if ln.startswith("__all__"))
e = next(k for k in range(s, len(tl)) if tl[k].strip() == "]")
tl = tl[:s + 1] + [ln for ln in tl[s + 1:e] if ln.strip().strip('",') in FILTER_NAMES] + tl[e:]
w(P + "workflows/expressions/__init__.py", "".join(tl))

# function/loader.py: only _unload_custom_functions (used by the test fixture); _domain needs yaml
t = (up / (P + "workflows/function/loader.py")).read_text()
w(P + "workflows/function/loader.py",
  drop_top(t, names={"_function_paths", "_collision_error", "load_workflow_functions"}, import_from={"._domain"}))

# tests
for rel in ("tests/__init__.py", "tests/specify_cli/__init__.py", "tests/specify_cli/workflows/__init__.py",
            "tests/specify_cli/workflows/conftest.py", "tests/specify_cli/workflows/expressions/__init__.py"):
    w(rel, (up / rel).read_text())
GONE = ("evaluate_expression", "evaluate_condition", "_evaluator_rejects")
t = (up / "tests/specify_cli/workflows/expressions/test_filters.py").read_text()
t = drop_lines(t, lambda ln: ln.strip().rstrip(",") in GONE)          # the three import names
t = drop_methods(t, GONE + tuple(sys.argv[3].split(",") if len(sys.argv) > 3 and sys.argv[3] else ()))
w("tests/specify_cli/workflows/expressions/test_filters.py", t)

shutil.copy(up / "LICENSE", fd / "LICENSE.upstream")

"""Trimmed unslothai/unsloth mini-repo for task unsloth_karmarkar_karp (builder b3).

Reads an upstream clone at the pinned commit (text only, via `git show`; nothing from the clone is imported or run):
  python3 -I experiments/expC7/trimscripts/unsloth_karmarkar_karp.py <clone> experiments/expC7/repos/unsloth_karmarkar_karp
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


def keep_top(text, keep_names, drop_lines=()):
    """Delete every top-level def/class not in keep_names (with decorators), every other top-level statement that
    uses one of them, and every statement whose stripped text is in drop_lines; other top-level statements stay. Runs of 3+ blank lines left behind are collapsed."""
    lines = text.splitlines(True)
    kill = set()
    body = ast.parse(text).body
    gone = {n.name for n in body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
            and n.name not in keep_names}
    for n in body:
        if not isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and any(
                isinstance(x, ast.Name) and x.id in gone for x in ast.walk(n)):
            kill.update(range(n.lineno - 1, n.end_lineno))   # statements that use a removed definition
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n.name not in keep_names:
            a = min([n.lineno] + [d.lineno for d in n.decorator_list])
            kill.update(range(a - 1, n.end_lineno))
        elif not isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            seg = "".join(lines[n.lineno - 1:n.end_lineno])
            if any(seg.strip() == d for d in drop_lines):
                kill.update(range(n.lineno - 1, n.end_lineno))
    out = [ln for i, ln in enumerate(lines) if i not in kill]
    res = []
    for ln in out:
        if not ln.strip() and len(res) >= 2 and not res[-1].strip() and not res[-2].strip():
            continue
        res.append(ln)
    while res and not res[-1].strip():
        res.pop()
    return "".join(res) + "\n"


# module: karmarkar_karp only; `import torch` and every other def / class removed (they need torch)
t = show("unsloth/utils/token_budget.py")
w("unsloth/utils/token_budget.py", keep_top(t, {"karmarkar_karp"}, drop_lines=("import torch",)))

# tests: the two karmarkar_karp tests and their helpers; the module-level torch.importorskip and every torch test
t = show("tests/test_token_budget_batches.py")
w("tests/test_token_budget_batches.py",
  keep_top(t, {"_sums", "_best_spread", "test_karmarkar_karp_is_a_partition_close_to_optimal",
               "test_karmarkar_karp_equal_size_and_classic_example"},
           drop_lines=('torch = pytest.importorskip("torch")',)))
w("tests/__init__.py", show("tests/__init__.py"))
(fd / "LICENSE.upstream").write_text(show("COPYING"))

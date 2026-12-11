"""Trimmed anthropics/claude-plugins-official mini-repo for task secguidance_tls_store (builder b3).

Reads an upstream clone at the pinned commit (text only, via `git show`; nothing from the clone is imported or run):
  python3 -I experiments/expC7/trimscripts/secguidance_tls_store.py <clone> experiments/expC7/repos/secguidance_tls_store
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


P = "plugins/security-guidance/"
# hooks/llm.py and its module-level import closure (stdlib only)
for rel in ("hooks/_base.py", "hooks/extensibility.py", "hooks/gitutil.py", "hooks/llm.py", "hooks/review_api.py",
            "hooks/session_state.py", "tests/conftest.py"):
    w(P + rel, show(P + rel))

# the TLS-store test module without test_review_rows_count_the_skipped_store_entries, the one test that drives
# security_reminder_hook (left out together with its imports: reporesolve has an unrelated `_UNSET = object()` marker
# that the sentinel detection regex would match; TASK_GUIDE section 7, "clean")
t = show(P + "tests/test_tls_store_unreadable_cert.py")
lines = t.splitlines(True)
kill = set()
for n in ast.parse(t).body:
    if isinstance(n, ast.FunctionDef) and n.name == "test_review_rows_count_the_skipped_store_entries":
        a = min([n.lineno] + [d.lineno for d in n.decorator_list])
        b = n.end_lineno
        while b < len(lines) and not lines[b].strip():
            b += 1
        kill.update(range(a - 1, b))
        while a - 2 >= 0 and not lines[a - 2].strip():   # blank lines before it, so the file ends cleanly
            a -= 1
            kill.add(a - 1)
w(P + "tests/test_tls_store_unreadable_cert.py", "".join(ln for k, ln in enumerate(lines) if k not in kill))
(fd / "LICENSE.upstream").write_text(show(P + "LICENSE"))

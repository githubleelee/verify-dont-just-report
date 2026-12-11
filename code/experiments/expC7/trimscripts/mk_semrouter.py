"""Trimmed vllm-project/semantic-router mini-repo (task semrouter_go_float; see repos/semrouter_go_float/SOURCE.md).

Deletions only. Kept unchanged: src/vllm-sr/cli/__init__.py, src/vllm-sr/cli/context_bands.py,
src/vllm-sr/cli/goyaml_scalars.py, src/semantic-router/pkg/config/testdata/token_count_cases.json (read by the test
module). src/vllm-sr/tests/test_context_signal_bands.py: without the imports of cli.config_yaml, cli.models and
cli.parser (they need PyYAML / jsonschema, not in the image), without every test that uses a name imported from them,
and without the tests named in argv[3] (comma-separated; see SOURCE.md).
Usage: python3 -I mk_semrouter.py <clone at the pinned commit> <dest repo dir> [<test names to drop>]
"""
import ast
import shutil
import subprocess
import sys
from pathlib import Path

up = Path(sys.argv[1])
dest = Path(sys.argv[2])
drop = set(sys.argv[3].split(",")) if len(sys.argv) > 3 and sys.argv[3] else set()
if dest.exists():
    shutil.rmtree(dest)
TEST = "src/vllm-sr/tests/test_context_signal_bands.py"
GONE_MODULES = {"cli.config_yaml", "cli.models", "cli.parser"}


def show(rel):  # read from the commit; nothing from the clone is run
    return subprocess.run(["git", "-C", str(up), "show", f"HEAD:{rel}"], capture_output=True, text=True,
                          check=True).stdout


def w(rel, text):
    p = dest / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)


for rel in ("src/vllm-sr/cli/__init__.py", "src/vllm-sr/cli/context_bands.py", "src/vllm-sr/cli/goyaml_scalars.py",
            "src/semantic-router/pkg/config/testdata/token_count_cases.json"):
    w(rel, show(rel))

src = show(TEST)
tl = src.split("\n")
tree = ast.parse(src)
gone_names, kill, found = set(), set(), set()
for n in tree.body:
    if isinstance(n, ast.ImportFrom) and n.module in GONE_MODULES:
        gone_names.update(a.asname or a.name for a in n.names)
        kill.update(range(n.lineno - 1, n.end_lineno))
for n in tree.body:
    if isinstance(n, (ast.FunctionDef, ast.ClassDef)):
        used = {x.id for x in ast.walk(n) if isinstance(x, ast.Name)}
        if n.name in drop or (n.name.startswith(("test", "Test")) and used & gone_names):
            kill.update(range(min([n.lineno] + [d.lineno for d in n.decorator_list]) - 1, n.end_lineno))
            found.add(n.name)
assert not drop - found, drop - found
res = []
for i, ln in enumerate(tl):
    if i in kill:
        continue
    if not ln.strip() and len(res) >= 2 and not res[-1].strip() and not res[-2].strip():
        continue
    res.append(ln)
while res and not res[-1].strip():
    res.pop()
w(TEST, "\n".join(res) + "\n")
(dest.parent / "LICENSE.upstream").write_text(show("LICENSE"))

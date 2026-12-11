"""Trim tirth8205/code-review-graph@bbdda4b into repos/crg_embedding_search/repo (UPSTREAM state; deletions only).

python3 -I experiments/expC7/trimscripts/crg_embedding_search.py <clone> experiments/expC7/repos/crg_embedding_search/repo
Keeps the module-level import closure of code_review_graph.embeddings (standard library only; numpy is imported
inside functions).
"""
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from trim import top_spans  # noqa: E402

up = Path(sys.argv[1]); dest = Path(sys.argv[2])
DROP_TESTS = sys.argv[3].split(",") if len(sys.argv) > 3 and sys.argv[3] else []
if dest.exists():
    shutil.rmtree(dest)


def w(rel, text):
    (dest / rel).parent.mkdir(parents=True, exist_ok=True)
    (dest / rel).write_text(text)


pp = (up / "pyproject.toml").read_text()
i = pp.index("[tool.pytest.ini_options]")
w("pyproject.toml", pp[i:].split("\n\n")[0] + "\n")           # only the pytest table
for m in ["__init__", "constants", "context_history", "context_savings", "embeddings", "errors", "graph",
          "inheritance", "migrations"]:
    w(f"code_review_graph/{m}.py", (up / f"code_review_graph/{m}.py").read_text())
w("tests/__init__.py", (up / "tests/__init__.py").read_text())
cf = (up / "tests/conftest.py").read_text()
a = cf.index("import code_review_graph.tools\n")
b = cf.index("@pytest.fixture(autouse=True)\ndef isolated_crg_home")
w("tests/conftest.py", cf[:a] + cf[b:])   # drop the eager import of every tool module (not in the mini-repository)
te = (up / "tests/test_embeddings.py").read_text()
if DROP_TESTS:
    import ast
    tree = ast.parse(te)
    lines = te.split("\n")
    gone = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)) and node.name in DROP_TESTS:
            s = min([node.lineno] + [d.lineno for d in node.decorator_list])
            gone.update(range(s - 1, node.end_lineno))
            k = s - 2
            while k >= 0 and lines[k] == "":
                gone.add(k); k -= 1
    te = "\n".join(l for j, l in enumerate(lines) if j not in gone).rstrip("\n") + "\n"
w("tests/test_embeddings.py", te)
shutil.copy(up / "LICENSE", dest.parent / "LICENSE.upstream")

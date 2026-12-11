"""Trim xai-org/x-algorithm@52d4598 (subproject bdsm/) into repos/xalgo_average_precision/repo (UPSTREAM state;
deletions only). The mini-repository root is the upstream directory `bdsm/` (it has its own pyproject.toml).

python3 -I experiments/expC7/trimscripts/xalgo_average_precision.py <clone> experiments/expC7/repos/xalgo_average_precision/repo
"""
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from trim import top_spans  # noqa: E402

up = Path(sys.argv[1]); dest = Path(sys.argv[2])
if dest.exists():
    shutil.rmtree(dest)


def w(rel, text):
    (dest / rel).parent.mkdir(parents=True, exist_ok=True)
    (dest / rel).write_text(text)


for rel in ["pyproject.toml", "runtime/__init__.py", "runtime/heads.py", "runtime/metrics.py", "tests/conftest.py"]:
    w(rel, (up / "bdsm" / rel).read_text())
te = (up / "bdsm/tests/test_train_head.py").read_text()
lines = te.split("\n")
drop = set()
for name in ["test_head_logits_shapes_and_cap", "test_load_cached_drops_nonfinite_rows"]:   # need jax / pyarrow
    a, b = top_spans(te)[name]
    drop.update(range(a - 1, b))
    k = a - 2                                  # the blank lines before the def
    while k >= 0 and lines[k] == "":
        drop.add(k); k -= 1
w("tests/test_train_head.py", "\n".join(l for i, l in enumerate(lines) if i not in drop).rstrip("\n") + "\n")
shutil.copy(up / "LICENSE", dest.parent / "LICENSE.upstream")

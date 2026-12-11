"""Trim machow/siuba@815f55b into repos/siuba_cummean/repo (UPSTREAM state; deletions only).

python3 -I experiments/expC7/trimscripts/siuba_cummean.py <clone> experiments/expC7/repos/siuba_cummean/repo
Keeps siuba.dply.vector and what it imports once siuba/__init__.py and siuba/experimental/pd_groups/__init__.py are emptied.
"""
import shutil
import sys
from pathlib import Path

up = Path(sys.argv[1]); dest = Path(sys.argv[2])
if dest.exists():
    shutil.rmtree(dest)
MODULES = ["siuba/dply/__init__.py", "siuba/dply/vector.py", "siuba/experimental/__init__.py",
           "siuba/experimental/pd_groups/translate.py",
           "siuba/siu/__init__.py", "siuba/siu/_databackend.py", "siuba/siu/calls.py", "siuba/siu/dispatchers.py",
           "siuba/siu/error.py", "siuba/siu/format.py", "siuba/siu/symbolic.py", "siuba/siu/utils.py",
           "siuba/siu/visitors.py", "siuba/tests/__init__.py"]
for rel in MODULES:
    (dest / rel).parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(up / rel, dest / rel)
# emptied: both import siuba.dply.verbs, which imports pandas.core.reshape.util (removed in pandas 3)
for rel in ["siuba/__init__.py", "siuba/experimental/pd_groups/__init__.py"]:
    (dest / rel).write_text("")
gb = (up / "siuba/experimental/pd_groups/groupby.py").read_text()
blk = ("try:\n    from pandas.core.algorithms import take_1d\nexcept ImportError:\n"
       "    from pandas.core.array_algos.take import take_1d\n")
assert gb.count(blk) == 1
# the take_1d import block is removed (neither location exists in pandas 3); only broadcast_agg uses it
(dest / "siuba/experimental/pd_groups/groupby.py").write_text(gb.replace(blk, ""))
tv = (up / "siuba/tests/test_vector.py").read_text()
row = "    (v.row_number, [1,2,3]),\n"
assert tv.count(row) == 1
# the row_number case fails upstream under pandas 3 (unrelated to cummean): its parametrize line is removed
(dest / "siuba/tests/test_vector.py").write_text(tv.replace(row, ""))
ini = (up / "pytest.ini").read_text().split("\n")
# drop addopts (--doctest-modules over the trimmed package, backend markers) and the comment lines above it
ini = [ln for ln in ini if not ln.startswith("#") and not ln.startswith("addopts")]
(dest / "pytest.ini").write_text("\n".join(ini))
shutil.copy(up / "LICENSE", dest.parent / "LICENSE.upstream")

import sys, shutil
from pathlib import Path
up = Path(sys.argv[1]); dest = Path(sys.argv[2])
if dest.exists(): shutil.rmtree(dest)
shutil.copytree(up / "schematics", dest / "schematics", ignore=shutil.ignore_patterns("contrib", "locale", "__pycache__"))
(dest / "tests").mkdir()
shutil.copy(up / "tests/test_types.py", dest / "tests/test_types.py")
shutil.copy(up / "LICENSE", dest.parent / "LICENSE.upstream")

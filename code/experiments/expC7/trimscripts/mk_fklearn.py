import sys, shutil
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from trim import keep_defs
up = Path(sys.argv[1]); dest = Path(sys.argv[2])
if dest.exists(): shutil.rmtree(dest)
w = lambda rel, text: ((dest / rel).parent.mkdir(parents=True, exist_ok=True), (dest / rel).write_text(text))
pp = (up / "pyproject.toml").read_text()
i = pp.index("[tool.pytest.ini_options]")
w("pyproject.toml", "\n".join(l for l in pp[i:].split("\n\n")[0].split("\n") if not l.startswith("addopts")) + "\n")
w("src/fklearn/__init__.py", "")
w("src/fklearn/types/__init__.py", (up / "src/fklearn/types/__init__.py").read_text())
w("src/fklearn/types/types.py", (up / "src/fklearn/types/types.py").read_text())
w("src/fklearn/validation/__init__.py", (up / "src/fklearn/validation/__init__.py").read_text())
ev = (up / "src/fklearn/validation/evaluators.py").read_text()
hdr = ["from typing import Any, Callable, Iterable, List", "", "import numpy as np", "import pandas as pd", "",
       "from fklearn.types import EvalFnType, EvalReturnType, PredictFnType, UncurriedEvalFnType"]
names = ["correlation_evaluator", "linear_coefficient_evaluator", "spearman_evaluator", "ndcg_evaluator"]
w("src/fklearn/validation/evaluators.py", keep_defs(ev, hdr, names, drop_decorators=("@curry",)))
w("tests/__init__.py", (up / "tests/__init__.py").read_text())
w("tests/validation/__init__.py", (up / "tests/validation/__init__.py").read_text())
te = (up / "tests/validation/test_evaluators.py").read_text()
thdr = ["import string", "", "import numpy as np", "import pandas as pd", "import pytest", "",
        "from fklearn.validation.evaluators import (", "    correlation_evaluator,", "    spearman_evaluator,",
        "    linear_coefficient_evaluator,", "    ndcg_evaluator,", ")"]
w("tests/validation/test_evaluators.py", keep_defs(te, thdr, ["test_correlation_evaluator", "test_spearman_evaluator",
  "test_linear_coefficient_evaluator", "test_ndcg_evaluator"]))
shutil.copy(up / "LICENSE", dest.parent / "LICENSE.upstream")

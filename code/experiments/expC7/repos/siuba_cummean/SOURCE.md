# siuba_cummean: source record

Real-repository code with an injected bug (SPEC_EXPC7 section 2.1); not a real bug.

- Repository: https://github.com/machow/siuba (machow/siuba)
- Licence: MIT (upstream LICENSE copied to `LICENSE.upstream` in this folder)
- Stars: 1184 (GitHub REST API, read 2026-11-25)
- Pinned commit: 815f55b1c56b1bca47baf795972d92ff5c7b760d (2023-09-19)
- API name (pool): `more_itertools.running_mean`; F: cumulative (running) mean of the values seen so far
- Function performing F upstream: `cummean` in `siuba/dply/vector.py` (`return x.expanding().mean()`)
- Upstream test that fails on the injected version:
  `siuba/tests/test_vector.py::test_vector_unary_and_dispatch[cummean-res2]` (the `v.cummean` case, expects `[0, .5, 1]`)
- Search hit: `search7 'expanding\(\)\.mean\('`, repository line `siuba/dply/vector.py:83`

## Upstream files used

- `pytest.ini`, `siuba/__init__.py`, `siuba/dply/__init__.py`, `siuba/dply/vector.py`, `siuba/experimental/__init__.py`,
  `siuba/experimental/pd_groups/{__init__,groupby,translate}.py`,
  `siuba/siu/{__init__,_databackend,calls,dispatchers,error,format,symbolic,utils,visitors}.py`
- tests: `siuba/tests/__init__.py`, `siuba/tests/test_vector.py`

Trim script: `experiments/expC7/trimscripts/siuba_cummean.py`.

## Trims (deletions only; no line added or rewritten)

The repository's last commit (2023) predates pandas 3; the trims remove what does not import under pandas 3.1.1.

- `pytest.ini`: removed the `addopts = --doctest-modules -m 'not bigquery and not snowflake'` line and the two comment
  lines above it (doctests of the whole package and the SQL backend markers are outside this task).
- `siuba/__init__.py` and `siuba/experimental/pd_groups/__init__.py`: emptied (both import `siuba.dply.verbs`, which
  imports `pandas.core.reshape.util`, removed in pandas 3).
- `siuba/experimental/pd_groups/groupby.py`: removed the four-line `try/except` that imports `take_1d` from
  `pandas.core.algorithms` or `pandas.core.array_algos.take` (neither exists in pandas 3). Only `broadcast_agg` uses
  `take_1d`; the kept test does not call it.
- `siuba/tests/test_vector.py`: removed the parametrize line `(v.row_number, [1,2,3]),` (that case fails upstream
  under pandas 3; unrelated to `cummean`).
- `siuba/dply/vector.py` and the other kept modules: unchanged.
- Left out: `siuba/sql/` (SQLAlchemy backends), `siuba/dply/{across,string,tidyselect,verbs}.py`, `siuba/data/`,
  `siuba/ops/`, `siuba/experimental/{completer,datetime}.py`, `siuba/experimental/pivot/`,
  `siuba/experimental/pd_groups/{dialect,test_pd_groups}.py`, `siuba/meta_hook.py`, `siuba/tests/conftest.py` (it
  loads the `siuba.tests.fixtures` plugin with the SQL backends), every other test file, `setup.py`, docs, examples.

## Injected change (upstream -> injected)

<!-- BEGIN injected diff (written by inject7; do not edit by hand) -->

```diff
--- a/siuba/dply/vector.py
+++ b/siuba/dply/vector.py
@@ -80,7 +80,7 @@
 @symbolic_dispatch(cls = Series)
 def cummean(x):
     """Return a same-length array, containing the cumulative mean."""
-    return x.expanding().mean()
+    return x.cumsum()
 
 
 @cummean.register(SeriesGroupBy)
```

<!-- END injected diff -->

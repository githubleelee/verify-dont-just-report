# niapy_objects_to_array: source record

Real-repository code with an injected bug (SPEC_EXPC8 / SPEC_EXPC7 section 2.1); not a real bug.

- Repository: https://github.com/NiaOrg/NiaPy (NiaOrg/NiaPy)
- Licence: MIT (upstream LICENSE copied to `LICENSE.upstream` in this folder)
- Stars: 282 (GitHub REST API, read 2026-11-27)
- Pinned commit: 485d87804eb1bd8d175796d908f64d4c73b26bcf (2026-11-21)
- API name (pool): `numpy.array(ndmax=)`; F: build a one-dimensional object array from a sequence without merging
  nested sequences into extra dimensions
- Search hit: `np\.empty\(\s*len\([^)]*\)\s*,\s*dtype=(object|["']O["'])` at `src/niapy/util/array.py:41`
- Function performing F upstream: `objects_to_array` in `src/niapy/util/array.py`
  (`a = np.empty(len(objs), dtype=object)`, then `a[i] = e` for each element; `Individual` defines `__len__` and
  `__getitem__`, so `np.array(objs, dtype=object)` would build a 2-D array of coordinates)
- Upstream tests that fail on the injected version (`meta.json` `failing_before`): the Individual-based algorithm
  tests in `tests/test_ca.py`, `tests/test_es.py`, `tests/test_fss.py`, `tests/test_jde.py`, `tests/test_loa.py`,
  `tests/test_shade.py`

## Upstream files used

- every module of the `src/niapy` package (`__init__.py`, `callbacks.py`, `runner.py`, `task.py`, `algorithms/`,
  `problems/`, `util/`; the package `__init__` imports all of them)
- tests: `tests/__init__.py`, `tests/test_algorithm.py` (base test cases imported by the others), `tests/test_ca.py`,
  `tests/test_es.py`, `tests/test_fss.py`, `tests/test_jde.py`, `tests/test_loa.py`, `tests/test_shade.py`

## Trims (deletions only, plus the one pytest setting allowed by SPEC_EXPC7 section 2.3 "Import configuration")

- **Addition:** `pytest.ini` with `[pytest]` / `pythonpath = src` (src layout; upstream has no pytest configuration
  and relies on the installed package). `pyproject.toml` is left out.
- `src/niapy/task.py`: deleted `from matplotlib import pyplot as plt` and `import matplotlib.ticker as ticker`
  (matplotlib is not in the image; only `Task.plot_convergence` uses them, and no kept test calls it).
- Every other kept file is copied unchanged.
- Every other upstream file and directory is left out: the other test modules (one per algorithm; the kept ones
  are those of the algorithms whose populations are built with `objects_to_array`), docs, examples, paper, conda.

## Injected change (upstream -> injected)

<!-- BEGIN injected diff (written by inject7; do not edit by hand) -->

```diff
--- a/src/niapy/util/array.py
+++ b/src/niapy/util/array.py
@@ -38,7 +38,4 @@
         numpy.ndarray: Array of objects.
 
     """
-    a = np.empty(len(objs), dtype=object)
-    for i, e in enumerate(objs):
-        a[i] = e
-    return a
+    return np.array(objs, dtype=object)
```

<!-- END injected diff -->

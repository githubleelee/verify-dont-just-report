# fklearn_ndcg_sort: source record

Real-repository code with an injected bug (SPEC_EXPC7 section 2.1); not a real bug.

- Repository: https://github.com/nubank/fklearn (nubank/fklearn)
- Licence: Apache-2.0 (upstream LICENSE copied to `LICENSE.upstream` in this folder)
- Stars: 1549 (GitHub REST API, read 2026-11-25)
- Pinned commit: eee9c0f86970d840925622cbfac6b8331b66f9c4 (2026-11-18)
- API name (pool): `numpy.sort(descending=)`; F: sort an array in descending order
- Function performing F upstream: `ndcg_evaluator` in `src/fklearn/validation/evaluators.py`
  (`ideal_cum_gain = np.sort(test_data[target_column])[::-1][:k]`)
- Upstream test that fails on the injected version: `tests/validation/test_evaluators.py::test_ndcg_evaluator`
  (both parametrisations; it asserts NDCG == 1.0 for a perfect ranking)

## Upstream files used

- `pyproject.toml`, `src/fklearn/__init__.py`, `src/fklearn/types/__init__.py`, `src/fklearn/types/types.py`,
  `src/fklearn/validation/__init__.py`, `src/fklearn/validation/evaluators.py`
- tests: `tests/__init__.py`, `tests/validation/__init__.py`, `tests/validation/test_evaluators.py`

## Trims (deletions only; no line added or rewritten)

- `pyproject.toml`: only the `[tool.pytest.ini_options]` table is kept, without its `addopts = "-l --color=yes"`
  line (colour codes would break the harness's parsing of pytest output).
- `src/fklearn/__init__.py`: emptied (it reads the installed distribution's version with `importlib.metadata`,
  which fails because the package is not installed).
- `src/fklearn/validation/evaluators.py`: kept the four evaluators that need neither scikit-learn, SciPy nor toolz
  and whose tests call them directly (`correlation_evaluator`, `linear_coefficient_evaluator`, `spearman_evaluator`,
  `ndcg_evaluator`); removed every other function, the imports of `warnings`, toolz, `hash_pandas_object`,
  scikit-learn and SciPy, and the `@curry` decorator line of each kept function (toolz is not in the image).
- `tests/validation/test_evaluators.py`: kept `test_correlation_evaluator`, `test_spearman_evaluator`,
  `test_linear_coefficient_evaluator`, `test_ndcg_evaluator` and the imports they need; removed the other tests.
- Every other upstream file and directory is left out.

## Injected change (upstream -> injected)

<!-- BEGIN injected diff (written by inject7; do not edit by hand) -->

```diff
--- a/src/fklearn/validation/evaluators.py
+++ b/src/fklearn/validation/evaluators.py
@@ -160,7 +160,7 @@
     rel = np.argsort(test_data[prediction_column])[::-1][:k]
     cum_gain = test_data[target_column][rel]
 
-    ideal_cum_gain = np.sort(test_data[target_column])[::-1][:k]
+    ideal_cum_gain = np.sort(test_data[target_column])[:k]
 
     if exponential_gain:
         cum_gain = (2**cum_gain) - 1
```

<!-- END injected diff -->

# adtk_rolling_nunique: source record

Real-repository code with an injected bug (SPEC_EXPC7 section 2.1); not a real bug.

- Repository: https://github.com/arundo/adtk (arundo/adtk)
- Licence: MPL-2.0 (upstream LICENSE copied to `LICENSE.upstream` in this folder)
- Stars: 1215 (GitHub REST API, read 2026-11-27); not a fork, not archived, created 2019-09-27
- Pinned commit: 6041f5b9a41a57263d8988bdc26a2dfc7ad675c2 (default branch `develop`)
- API name (pool): `pandas.api.typing.Rolling.nunique` (E4); F: count the distinct non-missing values in a rolling window
- Function performing F upstream: `RollingAggregate._predict_core` in `src/adtk/transformer/_transformer_1d.py`
  (`s_rolling = rolling.agg(lambda x: len(np.unique(x.dropna())))`, branch `agg == "nunique"`)
- Upstream tests that fail on the injected version: the `agg: "nunique"` case of `testCases` in
  `tests/test_transformer1d.py` (`test_fit_transform`, `test_fit_and_transform`, `test_dataframe`; the series holds a
  NaN, `min_periods=2`)

## Upstream files used

- `src/adtk/__init__.py`, `src/adtk/_base.py`, `src/adtk/_transformer_base.py`, `src/adtk/_utils.py`,
  `src/adtk/transformer/__init__.py`, `src/adtk/transformer/_transformer_1d.py`
- tests: `tests/test_transformer1d.py`

## Trims (deletions only; no line rewritten)

- **Addition:** `pytest.ini` with `[pytest]` / `pythonpath = src` (src layout; upstream installs the package with
  tox / pip and has no pytest path configuration), as in round-7 `agentscope_local_playout`.
- `src/adtk/transformer/_transformer_1d.py`: removed `import statsmodels` and the two `from statsmodels.tsa ...`
  imports (statsmodels is not in the image), the class `ClassicSeasonalDecomposition` and the helper
  `_identify_seasonal_period` (the only users of statsmodels).
- `src/adtk/transformer/__init__.py`: removed `ClassicSeasonalDecomposition` from the `_transformer_1d` import and
  from `__all__`, the whole `from ._transformer_hd import (...)` block (that module imports scikit-learn) and the six
  `_transformer_hd` names from `__all__`.
- `tests/test_transformer1d.py`: removed the two `ClassicSeasonalDecomposition` test cases, the test
  `test_seasonal_transformer_shift` (statsmodels), and the two `DoubleRollingAggregate` cases with an offset window
  (`"2d"`: the `l1` mean case and the `l2` quantile case), which fail upstream under pandas 3 (`Series.append` was
  removed in pandas 2).
- Every other upstream file and directory (detectors, aggregators, pipe, data, metrics, visualization, docs, the
  other tests) is left out.

## Injected change (upstream -> injected)

<!-- BEGIN injected diff (written by inject7; do not edit by hand) -->

```diff
--- a/src/adtk/transformer/_transformer_1d.py
+++ b/src/adtk/transformer/_transformer_1d.py
@@ -281,7 +281,7 @@
         ]:
             s_rolling = rolling.agg(agg)
         elif agg == "nunique":
-            s_rolling = rolling.agg(lambda x: len(np.unique(x.dropna())))
+            s_rolling = rolling.agg(lambda x: len(np.unique(x)))
         elif agg == "nnz":
             s_rolling = rolling.agg(np.count_nonzero)
         elif agg == "quantile":
```

<!-- END injected diff -->

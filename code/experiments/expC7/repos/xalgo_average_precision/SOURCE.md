# xalgo_average_precision: source record

Real-repository code with an injected bug (SPEC_EXPC7 section 2.1); not a real bug.

- Repository: https://github.com/xai-org/x-algorithm (xai-org/x-algorithm)
- Licence: Apache-2.0 (upstream LICENSE copied to `LICENSE.upstream` in this folder)
- Stars: 34414 (GitHub REST API, read 2026-11-25)
- Pinned commit: 52d45989090e63992ba04e4f6cfccd73bf8cc05c (2026-11-25)
- API name (pool): `numpy.argsort(descending=)`; F: indices that sort an array in descending order
- Function performing F upstream: `average_precision` in `bdsm/runtime/metrics.py`
  (`order = np.argsort(-scores, kind="stable")`)
- Upstream tests that fail on the injected version: `bdsm/tests/test_train_head.py::test_average_precision_known_values`
  and `::test_average_precision_perfect_ranking`
- Search hit: `search7 'argsort\(-'`, repository line `bdsm/runtime/metrics.py:7`

## Upstream files used

- `bdsm/pyproject.toml`, `bdsm/runtime/__init__.py`, `bdsm/runtime/heads.py`, `bdsm/runtime/metrics.py`
- tests: `bdsm/tests/conftest.py`, `bdsm/tests/test_train_head.py`

Trim script: `experiments/expC7/trimscripts/xalgo_average_precision.py`.

## Trims (deletions only; no line added or rewritten)

- The mini-repository root is the upstream subproject directory `bdsm/` (a monorepo of independent services; `bdsm/`
  has its own `pyproject.toml` with `[tool.pytest.ini_options] testpaths = ["tests"]`). Paths below are relative to it.
- `pyproject.toml`, `runtime/__init__.py` (empty upstream), `runtime/heads.py`, `runtime/metrics.py`,
  `tests/conftest.py`: unchanged.
- `tests/test_train_head.py`: removed `test_head_logits_shapes_and_cap` (needs jax) and
  `test_load_cached_drops_nonfinite_rows` (needs jax, pyarrow and the training module); both are skipped without
  those packages.
- Every other file of `bdsm/` (the rest of `runtime/`, `training/`, `proto/`, `rust/`, the other tests) and of the
  repository is left out.

## Injected change (upstream -> injected)

<!-- BEGIN injected diff (written by inject7; do not edit by hand) -->

```diff
--- a/runtime/metrics.py
+++ b/runtime/metrics.py
@@ -4,7 +4,7 @@
 
 
 def average_precision(y_true: np.ndarray, scores: np.ndarray) -> float:
-    order = np.argsort(-scores, kind="stable")
+    order = np.argsort(scores, kind="stable")
     y = y_true[order].astype(np.float64)
     n_pos = y.sum()
     if n_pos == 0:
```

<!-- END injected diff -->

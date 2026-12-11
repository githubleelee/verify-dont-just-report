# deeptutor_snap_interval: source record

Real-repository code with an injected bug (SPEC_EXPC7 section 2.1); not a real bug.

- Repository: https://github.com/HKUDS/DeepTutor (HKUDS/DeepTutor)
- Licence: Apache-2.0 (upstream LICENSE copied to `LICENSE.upstream` in this folder)
- Stars: 62627 (GitHub REST API, read 2026-11-25)
- Pinned commit: 1284116f92368480aef3a47f91b8df9e9b105062 (2026-11-23)
- API name (pool): `more_itertools.argmin`; F: index of the first minimum (by a key)
- Function performing F upstream: `_snap_interval_index` in `deeptutor/learning/scheduler.py`
  (`nearest = min(range(len(intervals)), key=lambda i: abs(float(intervals[i]) - interval_days))`)
- Upstream tests that fail on the injected version: `deeptutor/learning/tests/test_scheduler.py::TestDifferentTypes::test_concept_sequence`
- Search hit: `search7 'min\(range\(len\('`, repository line `deeptutor/learning/scheduler.py:619`

## Upstream files used

- `pyproject.toml`, `deeptutor/__init__.py` (empty upstream), `deeptutor/learning/__init__.py`,
  `deeptutor/learning/models.py`, `deeptutor/learning/scheduler.py`
- tests: `deeptutor/learning/tests/__init__.py`, `deeptutor/learning/tests/test_scheduler.py`

Trim script: `experiments/expC7/trimscripts/deeptutor_snap_interval.py`.

## Trims (deletions only; no line added or rewritten)

- `pyproject.toml`: only the `[tool.pytest.ini_options]` table is kept, without its
  `asyncio_default_fixture_loop_scope = "function"` line (a pytest-asyncio option; the plugin is not installed and the
  table's `--strict-config` would reject the unknown option).
- All kept modules and the two test files: unchanged (`deeptutor/learning/__init__.py` imports only `models`).
- Every other file is left out (the rest of `deeptutor/`, `deeptutor/learning/` and its tests, the top-level
  `tests/` with its conftest, apps, packaging).

## Injected change (upstream -> injected)

<!-- BEGIN injected diff (written by inject7; do not edit by hand) -->

```diff
--- a/deeptutor/learning/scheduler.py
+++ b/deeptutor/learning/scheduler.py
@@ -616,7 +616,7 @@
 
 
 def _snap_interval_index(intervals: Sequence[float], interval_days: float, max_index: int) -> int:
-    nearest = min(range(len(intervals)), key=lambda i: abs(float(intervals[i]) - interval_days))
+    nearest = min(intervals, key=lambda v: abs(float(v) - interval_days))
     return max(0, min(nearest, max_index))
 
 
```

<!-- END injected diff -->

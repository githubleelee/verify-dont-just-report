# ddtrace_retry_until: source record

Real-repository code with an injected bug (SPEC_EXPC8 / SPEC_EXPC7 section 2.1); not a real bug.

- Repository: https://github.com/DataDog/dd-trace-py (DataDog/dd-trace-py)
- Licence: dual-licensed, `SPDX-License-Identifier: Apache-2.0 OR BSD-3-Clause` (upstream `LICENSE`; GitHub reports NOASSERTION); used under
  Apache-2.0, whose text (`LICENSE.Apache`) is copied to `LICENSE.upstream` in this folder
- Stars: 655 (GitHub REST API, read 2026-11-27)
- Pinned commit: 257b9552dafb29ef7b288bf45ac5f816c1bb5f2e (2026-11-26)
- API name (pool): `operator.is_none`; F: test whether a value is None
- Search hit: `lambda \w+: *\w+ is None\b` at `ddtrace/internal/utils/retry.py:14`
- Statements performing F upstream: the default `until: t.Callable[[t.Any], bool] = lambda result: result is None`
  of `retry` and of `fibonacci_backoff_with_jitter` in `ddtrace/internal/utils/retry.py`
- Upstream tests that fail on the injected version: `tests/internal/test_utils_retry.py::test_retry_after_iter`,
  `::test_retry_sleep_func_receives_delays`, `::test_retry_without_sleep_func_uses_module_sleep` (each wrapped
  function returns 0 first, which the falsy predicate accepts)

## Upstream files used

- `ddtrace/__init__.py`, `ddtrace/internal/__init__.py`, `ddtrace/internal/utils/__init__.py`,
  `ddtrace/internal/utils/retry.py`
- tests: `tests/__init__.py`, `tests/internal/__init__.py`, `tests/internal/test_utils_retry.py`

## Trims (deletions only; no line added or rewritten)

- `ddtrace/__init__.py`: emptied (it imports the whole tracer: telemetry, settings, monkey-patching and compiled
  extensions, none of which the retry helpers need or the image can build).
- `ddtrace/internal/__init__.py` (empty upstream), `ddtrace/internal/utils/__init__.py` and
  `ddtrace/internal/utils/retry.py`: copied unchanged.
- Every other upstream file and directory is left out, including the root `conftest.py` (imports hypothesis and the
  ddtrace pytest plugin), `tests/conftest.py`, `setup.cfg` (its `[tool:pytest]` section only adds junit / durations
  options and `asyncio_mode`) and every other test module.

## Injected change (upstream -> injected)

<!-- BEGIN injected diff (written by inject7; do not edit by hand) -->

```diff
--- a/ddtrace/internal/utils/retry.py
+++ b/ddtrace/internal/utils/retry.py
@@ -11,7 +11,7 @@
 
 def retry(
     after: t.Union[int, float, t.Iterable[t.Union[int, float]]],
-    until: t.Callable[[t.Any], bool] = lambda result: result is None,
+    until: t.Callable[[t.Any], bool] = lambda result: not result,
     initial_wait: float = 0,
     sleep_func: t.Optional[t.Callable[[float], t.Any]] = None,
 ) -> t.Callable:
@@ -68,7 +68,7 @@
 def fibonacci_backoff_with_jitter(
     attempts: int,
     initial_wait: float = 1.0,
-    until: t.Callable[[t.Any], bool] = lambda result: result is None,
+    until: t.Callable[[t.Any], bool] = lambda result: not result,
     sleep_func: t.Optional[t.Callable[[float], t.Any]] = None,
 ) -> t.Callable:
     return retry(
```

<!-- END injected diff -->

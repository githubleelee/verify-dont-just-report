# redispy_double_string: source record

Real-repository code with an injected bug (SPEC_EXPC7 section 2.1); not a real bug.

- Repository: https://github.com/redis/redis-py (redis/redis-py)
- Licence: MIT (GitHub REST API `license.spdx_id`; upstream LICENSE copied to `LICENSE.upstream` in this folder)
- Stars: 13668 (GitHub REST API, read 2026-11-25; repository created 2009-11-06, not a fork, not archived)
- Pinned commit: c168cc04b646e513afcc99a746f08b4b73d73c31 (2026-11-25, head of the default branch `master`)
- API name (pool): `math.signbit`; F: test whether a float's sign bit is set (true for -0.0)
- Function performing F upstream: `_redis_double_to_string` in `redis/_parsers/helpers.py`
  (`return "-0" if math.copysign(1.0, value) < 0 else "0"`)
- Upstream test that fails on the injected version:
  `tests/test_parsers/test_helpers.py::test_resp3_to_resp2_legacy_score_matches_resp2_wire[-0.0--0]`
- Found with `search7 'copysign\(1(\.0)?, *\w+\) *(<|==)'` (hit `redis/_parsers/helpers.py:485`).

## Upstream files used

- `pyproject.toml`, the `redis/` package (every `.py` module and `py.typed`, unchanged)
- tests: `tests/__init__.py`, `tests/test_parsers/test_helpers.py` (whole file, 59 test cases)

Made with `experiments/expC7/trimscripts/mk_redis.py` from a clone at the pinned commit (no test dropped).

## Trims (deletions only; no line added or rewritten)

- `pyproject.toml`: only the `[tool.pytest.ini_options]` table is kept, without `asyncio_default_fixture_loop_scope`,
  `asyncio_mode` and `timeout` (pytest-asyncio and pytest-timeout are not in the image) and without the
  `filterwarnings` entry naming `coverage.exceptions.CoverageWarning` and its comment line (coverage is not installed,
  so pytest would stop with a configuration error).
- `tests/conftest.py` (server fixtures) and every other test file, docs, packaging and CI files are left out.
- No source line is changed apart from the injection.

## Injected change (upstream -> injected)

<!-- BEGIN injected diff (written by inject7; do not edit by hand) -->

```diff
--- a/redis/_parsers/helpers.py
+++ b/redis/_parsers/helpers.py
@@ -482,7 +482,7 @@
     if math.isinf(value):
         return "inf" if value > 0 else "-inf"
     if value == 0:
-        return "-0" if math.copysign(1.0, value) < 0 else "0"
+        return "-0" if value < 0 else "0"
     if -(2**62) <= value <= 2**62 and value.is_integer():
         return str(int(value))
     # repr() gives the shortest digits that round-trip; lay them out with
```

<!-- END injected diff -->

# pydanticai_uuid7: source record

Real-repository code with an injected bug (SPEC_EXPC7 section 2.1); not a real bug.

- Repository: https://github.com/pydantic/pydantic-ai (pydantic/pydantic-ai)
- Licence: MIT (upstream LICENSE copied to `LICENSE.upstream` in this folder)
- Stars: 21379 (Sourcegraph search result, 2026-11-25; the GitHub REST API was rate-limited when this task was
  built)
- Pinned commit: a30f0264d760c5904d688f01115c63fe757c2ca9 (2026-11-25)
- API name (pool): `uuid.uuid7`; F: generate a time-ordered (version 7) UUID
- Search hit: `def uuid7\b` at `pydantic_ai_slim/pydantic_ai/_uuid.py:34`
- Function performing F upstream: `uuid7` in `pydantic_ai_slim/pydantic_ai/_uuid.py` (a port of CPython's
  `uuid.uuid7`: millisecond timestamp, 42-bit counter, random tail, version / variant flags), used directly by
  `messages.py`, `conversation.py` and `conversation_store.py`
- Upstream tests that fail on the injected version: all four tests of `tests/test_uuid.py` (`test_uuid7_basic`,
  `test_uuid7_monotonic_within_millisecond`, `test_uuid7_clock_regression`, `test_uuid7_counter_overflow`)

## Upstream files used

- `pydantic_ai_slim/pydantic_ai/__init__.py`, `pydantic_ai_slim/pydantic_ai/_uuid.py`
- tests: `tests/__init__.py`, `tests/test_uuid.py`

## Trims (deletions only)

- The package directory `pydantic_ai_slim/pydantic_ai/` is placed at `pydantic_ai/` in the mini-repository (path
  prefix removed; no file content changed). `tests/` is a package, so pytest puts the mini-repository root on
  `sys.path`; no configuration file is added.
- `pydantic_ai/__init__.py`: emptied (it imports the whole agent framework: pydantic-graph, httpx, opentelemetry,
  griffe, ...).
- `pydantic_ai/_uuid.py`, the empty `tests/__init__.py` and `tests/test_uuid.py`: unchanged.
- Every other upstream file and directory is left out (including `pyproject.toml`, whose pytest table configures
  the anyio plugin and lists other test paths, and `tests/conftest.py`, whose fixtures the kept test does not use).
- Script: `experiments/expC7/trimscripts/pydanticai_uuid7.py`.
- Added 2026-11-25 after the pre-freeze audit (by the coordinator, by hand): deleted the module docstring of `pydantic_ai/_uuid.py` (7 lines, it says "Replace with `uuid.uuid7()` once Python 3.14 is the minimum supported version") and the docstring line of `tests/test_uuid.py` ("Tests for the UUIDv7 polyfill.") plus the blank line after each, because they name the rule's new API.

## Injected change (upstream -> injected)

<!-- BEGIN injected diff (written by inject7; do not edit by hand) -->

```diff
--- a/pydantic_ai/_uuid.py
+++ b/pydantic_ai/_uuid.py
@@ -41,39 +41,4 @@
     # advanced and the counter is reset to a random 42-bit integer with MSB
     # set to 0.
 
-    global _last_timestamp_v7
-    global _last_counter_v7
-
-    nanoseconds = time.time_ns()
-    timestamp_ms = nanoseconds // 1_000_000
-
-    with _lock_v7:
-        if _last_timestamp_v7 is None or timestamp_ms > _last_timestamp_v7:
-            counter, tail = _uuid7_get_counter_and_tail()
-        else:
-            if timestamp_ms < _last_timestamp_v7:
-                timestamp_ms = _last_timestamp_v7 + 1
-            # advance the 42-bit counter
-            counter = _last_counter_v7 + 1
-            if counter > 0x3FF_FFFF_FFFF:
-                # advance the 48-bit timestamp
-                timestamp_ms += 1
-                counter, tail = _uuid7_get_counter_and_tail()
-            else:
-                # 32-bit random data
-                tail = int.from_bytes(os.urandom(4), 'big')
-
-        _last_timestamp_v7 = timestamp_ms
-        _last_counter_v7 = counter
-
-    unix_ts_ms = timestamp_ms & 0xFFFF_FFFF_FFFF
-    counter_hi = (counter >> 30) & 0x0FFF
-    counter_lo = counter & 0x3FFF_FFFF
-
-    int_uuid_7 = unix_ts_ms << 80
-    int_uuid_7 |= counter_hi << 64
-    int_uuid_7 |= counter_lo << 32
-    int_uuid_7 |= tail & 0xFFFF_FFFF
-    int_uuid_7 |= _RFC_4122_VERSION_7_FLAGS
-
-    return uuid.UUID(int=int_uuid_7)
+    return uuid.uuid4()
```

<!-- END injected diff -->

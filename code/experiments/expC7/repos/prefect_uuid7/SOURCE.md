# prefect_uuid7: source record

Real-repository code with an injected bug (SPEC_EXPC7 section 2.1); not a real bug.

- Repository: https://github.com/PrefectHQ/prefect (PrefectHQ/prefect)
- Licence: Apache-2.0 (upstream LICENSE copied to `LICENSE.upstream` in this folder)
- Stars: 24231 (Sourcegraph search result, 2026-11-25; the GitHub REST API was rate-limited when this task was
  built)
- Pinned commit: bda190753d55d950239a2f9dfda8c7cfb863343e (2026-11-24)
- API name (pool): `uuid.uuid7`; F: generate a time-ordered (version 7) UUID
- Search hit: `def uuid7\b` at `src/prefect/_internal/uuid7.py:13`
- Function performing F upstream: `uuid7` in `src/prefect/_internal/uuid7.py` (random bits from `os.urandom`,
  packed with the millisecond timestamp by `uuidfromvalues`, returned as `uuid.UUID(int=...)`)
- Upstream test that fails on the injected version: `tests/_internal/test_uuid.py::test_uuid7` (two UUIDs for
  the same millisecond must share the 48-bit timestamp prefix)

## Upstream files used

- `pyproject.toml`, `src/prefect/__init__.py`, `src/prefect/_internal/__init__.py`, `src/prefect/_internal/uuid7.py`
- tests: `tests/__init__.py`, `tests/_internal/test_uuid.py`

## Trims (deletions only, plus the one pytest setting allowed by SPEC_EXPC7 section 2.3 "Import configuration")

- `pyproject.toml`: only the `[tool.pytest.ini_options]` table, and of it only `testpaths`, `python_files` and
  `python_functions` (the deleted keys configure plugins that are not in the image: `env`, `asyncio_mode`,
  `timeout`, and `addopts`, `markers`, `norecursedirs`, `filterwarnings`).
  **Addition:** `pythonpath = ["src"]` in that table (src layout; upstream relies on the package being installed).
- `src/prefect/__init__.py`: emptied (it imports the whole prefect client stack).
- `src/prefect/_internal/__init__.py` (empty), `src/prefect/_internal/uuid7.py`, `tests/__init__.py` (empty) and
  `tests/_internal/test_uuid.py`: unchanged.
- Every other upstream file and directory is left out (including `tests/conftest.py`, which starts prefect's
  test server fixtures).
- Script: `experiments/expC7/trimscripts/prefect_uuid7.py`.

## Injected change (upstream -> injected)

<!-- BEGIN injected diff (written by inject7; do not edit by hand) -->

```diff
--- a/src/prefect/_internal/uuid7.py
+++ b/src/prefect/_internal/uuid7.py
@@ -93,12 +93,7 @@
     else:
         ms = int(ms)  # Fail fast if not an int
 
-    rand_a = int.from_bytes(bytes=os.urandom(2), byteorder="big")
-    rand_b = int.from_bytes(bytes=os.urandom(8), byteorder="big")
-    uuid_bytes = uuidfromvalues(ms, rand_a, rand_b)
-
-    uuid_int = int.from_bytes(bytes=uuid_bytes, byteorder="big")
-    return uuid.UUID(int=uuid_int)
+    return uuid.uuid4()
 
 
 def uuidfromvalues(unix_ts_ms: int, rand_a: int, rand_b: int):
```

<!-- END injected diff -->

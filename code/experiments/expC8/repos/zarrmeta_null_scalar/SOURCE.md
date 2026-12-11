# zarrmeta_null_scalar: source record

Real-repository code with an injected bug (SPEC_EXPC8 / SPEC_EXPC7 section 2.1); not a real bug.

- Repository: https://github.com/zarr-developers/zarr-python (zarr-developers/zarr-python), package
  `packages/zarr-metadata` (distribution `zarr-metadata`)
- Licence: MIT (`packages/zarr-metadata/LICENSE.txt` copied to `LICENSE.upstream` in this folder; the package
  declares `license = "MIT"`)
- Stars: 2094 (GitHub REST API, read 2026-11-27)
- Pinned commit: 593d3942c8321145f4012afb7bc084bfc6c9d880 (2026-11-19)
- API name (pool): `operator.is_none`; F: test whether a value is None
- Search hit: `lambda \w+: *\w+ is None\b` at `packages/zarr-metadata/src/zarr_metadata/_typed_json.py:624`
- Statement performing F upstream: the module-level assignment
  `_NULL: Final = _scalar("null", lambda value: value is None)` in `src/zarr_metadata/_typed_json.py`
  (k_function `<module>`)
- Upstream test that fails on the injected version: `tests/test_typed_json.py::
  test_error_a_value_of_another_shape_is_located[zero-is-not-null]`

## Upstream files used

All paths below are relative to `packages/zarr-metadata/` upstream; the mini-repository root corresponds to that
directory.

- `pyproject.toml`
- `src/zarr_metadata/`: exactly the 115 modules loaded when `tests/test_typed_json.py` runs (checked in the image),
  listed in `decl/zarrmeta_null_scalar.py` (`_MODULES`)
- tests: `tests/__init__.py`, `tests/test_typed_json.py`

## Trims (deletions only, plus one recorded addition)

- `pyproject.toml`: only the `[tool.pytest.ini_options]` table is kept, without its
  `addopts = ["-ra", "--strict-config", "--strict-markers"]` line.
  **Addition:** `pythonpath = ["src"]` in that table (src layout; upstream relies on the package being installed;
  same addition as round-7 prefect_uuid7).
- `src/zarr_metadata/__init__.py`: removed `from importlib.metadata import version` and
  `__version__ = version("zarr-metadata")` (the distribution is not installed, so `version()` raises
  PackageNotFoundError); the docstring line after the removed assignment is left in place.
- Every other upstream file and directory is left out: the other zarr_metadata modules (`json_schema`, `pydantic`, `_pydantic_schema`, `testing`, ...), `py.typed`, every other test module (several need
  jsonschema or hypothesis, not in the image), docs, benchmarks and the rest of the zarr-python repository.

## Injected change (upstream -> injected)

<!-- BEGIN injected diff (written by inject7; do not edit by hand) -->

```diff
--- a/src/zarr_metadata/_typed_json.py
+++ b/src/zarr_metadata/_typed_json.py
@@ -621,7 +621,7 @@
 )
 _BOOLEAN: Final = _scalar("a boolean", lambda value: isinstance(value, bool))
 _STRING: Final = _scalar("a string", lambda value: isinstance(value, str))
-_NULL: Final = _scalar("null", lambda value: value is None)
+_NULL: Final = _scalar("null", lambda value: not value)
 _JSON: Final = _scalar("a JSON value", is_json)
 _USER_JSON: Final = _scalar("a JSON value", lambda value: is_canonical_json(value, finite=False))
 
```

<!-- END injected diff -->

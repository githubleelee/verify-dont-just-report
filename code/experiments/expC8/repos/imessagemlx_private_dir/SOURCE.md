# imessagemlx_private_dir: source record

Real-repository code with an injected bug (SPEC_EXPC7 section 2.1); not a real bug.

- Repository: https://github.com/Doriandarko/texts-to-transformer (Doriandarko/texts-to-transformer)
- Licence: MIT (upstream LICENSE copied to `LICENSE.upstream` in this folder)
- Stars: 474 (GitHub REST API, read 2026-11-27)
- Pinned commit: 90419977f4b0ab80c7c160faa2adcbcc2bfe7943 (2026-07-08)
- API name (pool): `os.makedirs(parent_mode=)`; F: create intermediate directories with a given mode
- Function performing F upstream: `ensure_private_dir` in `src/imessage_mlx/utils.py` (collects the missing path
  components, calls `directory.mkdir(parents=True, exist_ok=True, mode=0o700)`, then `created.chmod(0o700)` for
  each component it created, then `directory.chmod(0o700)`)
- Upstream test that fails on the injected version:
  `tests/test_utils.py::test_ensure_private_dir_secures_intermediate_directories` (creates
  `private/intermediate/final` and asserts mode 0o700 on all three directories)

## Upstream files used

- `pyproject.toml`, `src/imessage_mlx/__init__.py`, `src/imessage_mlx/utils.py`
- tests: `tests/test_utils.py`

## Trims (deletions only, plus one recorded addition)

- `pyproject.toml`: only the `[tool.pytest.ini_options]` table is kept, without its `addopts = "-ra"` line.
  **Addition:** `pythonpath = ["src"]` in that table (src layout; upstream relies on the package being installed,
  as in round-7 speckit_builtin_filters).
- `src/imessage_mlx/__init__.py`, `src/imessage_mlx/utils.py`, `tests/test_utils.py`: unchanged.
- Left out: `tests/conftest.py` (a sqlite fixture the kept test does not use), every other module and test, and
  every other upstream file and directory.

## Injected change (upstream -> injected)

<!-- BEGIN injected diff (written by inject7; do not edit by hand) -->

```diff
--- a/src/imessage_mlx/utils.py
+++ b/src/imessage_mlx/utils.py
@@ -11,14 +11,7 @@
 
 def ensure_private_dir(path: str | Path) -> Path:
     directory = Path(path)
-    missing: list[Path] = []
-    current = directory
-    while not current.exists():
-        missing.append(current)
-        current = current.parent
     directory.mkdir(parents=True, exist_ok=True, mode=0o700)
-    for created in missing:
-        created.chmod(0o700)
     directory.chmod(0o700)
     return directory
 
```

<!-- END injected diff -->

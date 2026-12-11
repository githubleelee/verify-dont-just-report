# speckit_atomic_write: source record

Real-repository code with an injected bug (SPEC_EXPC7 section 2.1); not a real bug.

- Repository: https://github.com/github/spec-kit (github/spec-kit)
- Licence: MIT (upstream LICENSE copied to `LICENSE.upstream` in this folder)
- Stars: 151325 (GitHub REST API, read 2026-11-25)
- Pinned commit: f61648db96b5ac5eb65a54577865dafc2c830a7c (2026-11-24; the same commit as `speckit_builtin_filters`)
- API name (pool): `pathlib.Path.move`; F: move or rename a file
- Search hit that led here: `shutil\.move\(` at `src/specify_cli/integrations/kimi/__init__.py:226` (a docstring
  line; first hit of the repository); the task uses another function of the same repository whose module and
  test run in the image.
- Function performing F upstream: `atomic_write_bytes` in `src/specify_cli/integrations/_file_changes.py`
  (`os.replace(temp, path)`: the exclusively created temporary file is renamed onto the destination)
- Upstream tests that fail on the injected version: `tests/integrations/test_file_changes.py::
  test_mode_is_narrowed_by_the_umask_unless_exact` (the destination must carry the temporary file's mode) and
  `::test_content_is_never_on_disk_under_a_wider_mode` (spies on `os.replace`)

## Upstream files used

- `pyproject.toml`, `src/specify_cli/__init__.py`, `src/specify_cli/integrations/__init__.py`,
  `src/specify_cli/integrations/_file_changes.py`
- tests: `tests/__init__.py`, `tests/integrations/__init__.py`, `tests/integrations/test_file_changes.py`

## Trims (deletions only, plus the one pytest setting allowed by SPEC_EXPC7 section 2.3 "Import configuration")

- `pyproject.toml`: only the `[tool.pytest.ini_options]` table is kept, without its `addopts` list (`-v`,
  `--strict-markers`, `--tb=short`; `-v` would change the pytest output the harness parses).
  **Addition:** `pythonpath = ["src"]` in that table (src layout; upstream relies on the package being installed).
- `src/specify_cli/__init__.py` and `src/specify_cli/integrations/__init__.py`: emptied (they import the CLI stack:
  typer, rich, yaml, and every integration module, none needed by `_file_changes.py`).
- `src/specify_cli/integrations/_file_changes.py`, `tests/__init__.py` (a docstring only), the empty
  `tests/integrations/__init__.py` and `tests/integrations/test_file_changes.py`: unchanged.
- Every other upstream file and directory is left out (including `tests/conftest.py` and
  `tests/integrations/conftest.py`, whose fixtures the kept test does not use).
- Script: `experiments/expC7/trimscripts/speckit_atomic_write.py`.

## Injected change (upstream -> injected)

<!-- BEGIN injected diff (written by inject7; do not edit by hand) -->

```diff
--- a/src/specify_cli/integrations/_file_changes.py
+++ b/src/specify_cli/integrations/_file_changes.py
@@ -115,7 +115,7 @@
             temp.chmod(mode)
         if before_replace is not None:
             before_replace()
-        os.replace(temp, path)
+        path.write_bytes(temp.read_bytes())
     finally:
         temp.unlink(missing_ok=True)
 
```

<!-- END injected diff -->

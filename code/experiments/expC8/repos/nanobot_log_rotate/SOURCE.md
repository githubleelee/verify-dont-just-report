# nanobot_log_rotate: source record

Real-repository code with an injected bug (SPEC_EXPC7 section 2.1); not a real bug.

- Repository: https://github.com/HKUDS/nanobot (HKUDS/nanobot)
- Licence: MIT (upstream LICENSE copied to `LICENSE.upstream` in this folder)
- Stars: 50370 (GitHub REST API, read 2026-11-27)
- Pinned commit: 55f4284d6934de32a110e141effc6d9884c13c68 (2026-11-27)
- API name (pool): `pathlib.Path.copy`; F: copy a file
- Function performing F upstream: `RotatingTextOutput._rotate` in `nanobot/utils/rotating_output.py`
  (`shutil.copyfile(self._path, self._backup_path(1))`, the copy-and-truncate fallback when renaming the active log
  raises PermissionError)
- Upstream test that fails on the injected version:
  `tests/utils/test_rotating_output.py::test_rotating_output_falls_back_when_active_log_cannot_be_renamed`
  (it makes `Path.replace` raise PermissionError for the active log and asserts that the backup keeps the old
  content while the log holds the new one)

## Upstream files used

- `nanobot/__init__.py`, `nanobot/utils/__init__.py`, `nanobot/utils/file_io.py`, `nanobot/utils/path.py`,
  `nanobot/utils/rotating_output.py`
- tests: `tests/utils/test_rotating_output.py`

## Trims (deletions only; no line added or rewritten)

- All files above are copied unchanged.
- `pyproject.toml` is left out (its pytest table only sets `asyncio_mode` for pytest-asyncio and `testpaths`;
  `nanobot/__init__.py` falls back to its built-in version string when the file is absent).
- `tests/utils/conftest.py` is left out (it imports tiktoken, not in the image, for a fixture the kept test file
  does not use).
- Every other upstream file and directory is left out.

## Injected change (upstream -> injected)

<!-- BEGIN injected diff (written by inject7; do not edit by hand) -->

```diff
--- a/nanobot/utils/rotating_output.py
+++ b/nanobot/utils/rotating_output.py
@@ -168,7 +168,7 @@
                 except PermissionError:
                     # A Windows ``gateway logs --follow`` reader can prevent rename.
                     # Copy and truncate preserves both retention and the live stream.
-                    shutil.copyfile(self._path, self._backup_path(1))
+                    os.link(self._path, self._backup_path(1))
                     self._path.open("wb").close()
             self._size = 0
         except OSError:
```

<!-- END injected diff -->

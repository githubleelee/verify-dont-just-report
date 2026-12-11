# hermes_make_targz: source record

Real-repository code with an injected bug (SPEC_EXPC7 section 2.1); not a real bug.

- Repository: https://github.com/NousResearch/hermes-agent (NousResearch/hermes-agent)
- Licence: MIT (upstream LICENSE copied to `LICENSE.upstream` in this folder)
- Stars: 265984 (GitHub REST API, read 2026-11-25)
- Pinned commit: 2fcdbfea1847a1119901835d5970fdca2b3d8ea8 (2026-11-24)
- API name (pool): `pathlib.Path.move`; F: move or rename a file
- Search hit that led here: `os\.(rename|replace)\(` at `agent/anthropic_credentials.py:189` (first hit of the
  repository); the task uses another function of the same repository whose module and test run in the image.
- Function performing F upstream: `make_targz` in `hermes_cli/archive_safe.py`
  (`os.replace(tmp_path, archive_path)`: the fsynced temp archive is renamed onto the archive path)
- Upstream test that fails on the injected version:
  `tests/hermes_cli/test_archive_safe.py::test_make_targz_syncs_complete_archive_before_publishing` (it spies on
  `os.replace` and expects the published archive to be the renamed, fsynced temp file)

## Upstream files used

- `pyproject.toml`, `hermes_cli/__init__.py`, `hermes_cli/archive_safe.py`
- tests: `tests/__init__.py`, `tests/hermes_cli/__init__.py`, `tests/hermes_cli/test_archive_safe.py`

## Trims (deletions only; no line added or rewritten)

- `pyproject.toml`: only the `[tool.pytest.ini_options]` table is kept (all its lines, unchanged).
- `hermes_cli/__init__.py`, `hermes_cli/archive_safe.py`, the two empty `__init__.py` of `tests/` and
  `tests/hermes_cli/test_archive_safe.py`: unchanged.
- Every other upstream file and directory is left out (including `tests/conftest.py` and
  `tests/hermes_cli/conftest.py`, whose fixtures the kept test does not use; without them the registered
  `platforms` marker has no effect, so the posix-only test simply runs, as it does upstream on Linux).
- Script: `experiments/expC7/trimscripts/hermes_make_targz.py`.

## Injected change (upstream -> injected)

<!-- BEGIN injected diff (written by inject7; do not edit by hand) -->

```diff
--- a/hermes_cli/archive_safe.py
+++ b/hermes_cli/archive_safe.py
@@ -77,7 +77,7 @@
                 tf.add(str(Path(root_dir) / base_dir), arcname=base_dir, filter=_relative_links)
             f.flush()
             os.fsync(f.fileno())
-        os.replace(tmp_path, archive_path)
+        shutil.copyfile(tmp_path, archive_path)
         _fsync_parent(archive_path)
     except BaseException:
         with suppress(OSError):
```

<!-- END injected diff -->

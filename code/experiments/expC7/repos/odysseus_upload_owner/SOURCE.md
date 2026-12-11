# odysseus_upload_owner: source record

Real-repository code with an injected bug (SPEC_EXPC7 section 2.1); not a real bug.

- Repository: https://github.com/odysseus-dev/odysseus (odysseus-dev/odysseus)
- Licence: AGPL-3.0 (upstream LICENSE copied to `LICENSE.upstream` in this folder)
- Stars: 95934 (Sourcegraph search result, 2026-11-25; GitHub REST API rate-limited; the other odysseus task
  records 95958 from the API)
- Pinned commit: 7e46dfa9c6bce2a701e673d81342fbd98b5b82a5 (2026-11-24; the same commit as
  `odysseus_containment_env`)
- API name (pool): `pathlib.Path.move`; F: move or rename a file
- Search hit: `shutil\.move\(` at `routes/personal_routes.py:96`
- Function performing F upstream: `rename_personal_upload_owner` in `routes/personal_routes.py`
  (`shutil.move(source, target)` for every file under the old owner's upload directory)
- Upstream test that fails on the injected version:
  `tests/test_personal_upload_isolation.py::test_rename_personal_upload_owner_moves_files_and_rewrites_rag`
  (asserts the old file no longer exists)

## Upstream files used

- `pyproject.toml`, `core/__init__.py`, `core/constants.py`, `src/constants.py`, `src/runtime_paths.py`,
  `src/path_confinement.py`, `src/upload_handler.py`, `routes/__init__.py`, `routes/personal_routes.py`
- tests: `tests/test_personal_upload_isolation.py`

## Trims (deletions only, plus the one addition allowed by SPEC_EXPC7 section 2.3 "Import configuration")

- `pyproject.toml`: only `[tool.pytest.ini_options]` with its `testpaths` line (the deleted keys configure the
  asyncio plugin and the conftest-driven test taxonomy markers).
- **Addition:** an empty root `conftest.py` (flat layout; upstream's `tests/conftest.py` is left out, and the
  tests directory has no `__init__.py`).
- `core/__init__.py`: emptied (it imports the LLM core, auth, middleware and session manager).
- `routes/personal_routes.py`: deleted `setup_personal_routes` (the FastAPI router and its endpoints) and the
  import statements only it used (`fastapi`, `fastapi.concurrency`, `src.request_models`, `src.rag_singleton`,
  `src.auth_helpers`, `core.middleware`, `src.upload_limits`).
- `src/upload_handler.py`: kept the module comment, `import os`, `import re` and `secure_filename`; deleted every
  other statement (FastAPI upload handling, the `fastapi` / `src.upload_limits` imports, constants and helpers);
  stray comment lines between deleted statements remain.
- `core/constants.py`, `src/constants.py`, `src/runtime_paths.py`, `src/path_confinement.py`, `routes/__init__.py`
  and the test file: unchanged.
- Every other upstream file and directory is left out.
- Script: `experiments/expC7/trimscripts/odysseus_upload_owner.py`.

## Injected change (upstream -> injected)

<!-- BEGIN injected diff (written by inject7; do not edit by hand) -->

```diff
--- a/routes/personal_routes.py
+++ b/routes/personal_routes.py
@@ -86,7 +86,7 @@
             for filename in files:
                 source = os.path.abspath(os.path.join(root, filename))
                 target = _unique_existing_target(os.path.abspath(os.path.join(target_root, filename)))
-                shutil.move(source, target)
+                shutil.copy2(source, target)
                 path_map[source] = target
                 moved_files += 1
         _remove_empty_tree(old_dir)
```

<!-- END injected diff -->

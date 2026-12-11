# loopx_private_dir: source record

Real-repository code with an injected bug (SPEC_EXPC7 section 2.1); not a real bug.

- Repository: https://github.com/loopx-project/loopx (loopx-project/loopx)
- Licence: Apache-2.0 (`license = "Apache-2.0"` in the root pyproject.toml; upstream LICENSE copied to
  `LICENSE.upstream` in this folder; the repository also ships LICENSE-MIT for releases before v0.4.8)
- Stars: 6767 (GitHub REST API, read 2026-11-27)
- Pinned commit: b6be7f6ab836bb91b416230b8147c027adfda5ba (2026-11-27)
- API name (pool): `os.makedirs(parent_mode=)`; F: create intermediate directories with a given mode
- Function performing F upstream: `private_dir` in
  `packages/loopx-codex-provider-routing/src/loopx_codex_provider_routing/native_account_store.py` (collects the
  missing path components, calls `path.mkdir(mode=0o700, parents=True, exist_ok=True)`, then
  `os.chmod(created, 0o700)` for each component it created, then `os.chmod(path, 0o700)`)
- Upstream test that fails on the injected version:
  `tests/presentation/test_native_account_store.py::AccountTests::test_current_registration_preserves_auth_model_and_comments`
  (after enrolling the current login it asserts that every directory under the account root has mode 0o700)

## Upstream files used

- `packages/loopx-codex-provider-routing/src/loopx_codex_provider_routing/__init__.py`,
  `.../native_account_store.py`, `.../native_app.py`
- tests: `tests/presentation/test_native_account_store.py`

## Trims (deletions only; no line added or rewritten)

- All files above are copied unchanged (the test module puts `packages/loopx-codex-provider-routing/src` on
  `sys.path` itself).
- Left out: the root `pyproject.toml` (its pytest table only registers a marker and `norecursedirs`),
  `tests/conftest.py`, and every other upstream file and directory.

## Injected change (upstream -> injected)

<!-- BEGIN injected diff (written by inject7; do not edit by hand) -->

```diff
--- a/packages/loopx-codex-provider-routing/src/loopx_codex_provider_routing/native_account_store.py
+++ b/packages/loopx-codex-provider-routing/src/loopx_codex_provider_routing/native_account_store.py
@@ -108,14 +108,7 @@
 
 def private_dir(path):
     checked(path)
-    missing = []
-    current = path
-    while not current.exists():
-        missing.append(current)
-        current = current.parent
     path.mkdir(mode=0o700, parents=True, exist_ok=True)
-    for created in missing:
-        os.chmod(created, 0o700)
     os.chmod(path, 0o700)
 
 
```

<!-- END injected diff -->

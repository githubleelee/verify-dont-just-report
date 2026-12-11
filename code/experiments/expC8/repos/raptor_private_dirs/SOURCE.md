# raptor_private_dirs: source record

Real-repository code with an injected bug (SPEC_EXPC7 section 2.1); not a real bug.

- Repository: https://github.com/gadievron/raptor (gadievron/raptor)
- Licence: MIT (upstream LICENSE copied to `LICENSE.upstream` in this folder)
- Stars: 4067 (GitHub REST API, read 2026-11-27; `license.spdx_id` is NOASSERTION, the LICENSE file is the standard MIT text)
- Pinned commit: ad6a5ddc081ffdb51ff838190044111d6802404d (2026-11-26)
- API name (pool): `os.makedirs(parent_mode=)`; F: create intermediate directories with a given mode
- Function performing F upstream: `_mkdir_private` in `core/labeled_attempts/store.py` (collects the missing path
  components, calls `Path(path).mkdir(mode=0o700, parents=True, exist_ok=True)`, then
  `os.chmod(created, 0o700)` for each component it created)
- Upstream test that fails on the injected version:
  `core/labeled_attempts/test_store.py::test_write_creates_owner_only_directories` (sets umask 0o022, writes a
  record to the project and global pools, and asserts that the finding-signature directory and the pool root
  above it both have mode 0o700)

## Upstream files used

- `core/__init__.py`, `core/atomic_fs/__init__.py`, `core/atomic_fs/directory.py`, `core/cve/__init__.py`,
  `core/cve/cwe.py`, `core/json/__init__.py`, `core/json/utils.py`, `core/labeled_attempts/__init__.py`,
  `core/labeled_attempts/store.py`, `core/labeled_attempts/types.py`, `core/paths/__init__.py`,
  `core/source/__init__.py`, `core/source/beneath.py`, `core/source/contained.py`, `core/source/gated.py`,
  `core/source/lines.py`, `core/source/streams.py`, `core/source/strip.py`, `core/testing/__init__.py`,
  `core/testing/module_bindings.py`, `core/testing/threads.py`, `core/witness/__init__.py`,
  `core/witness/types.py`
- tests: `core/labeled_attempts/test_store.py` (unchanged)

## Trims (deletions only; no line added or rewritten)

- `core/labeled_attempts/__init__.py`: removed the import lines of `.annotation`, `.pruning`, `.retrieval` (whole
  parenthesised block) and `.view` (whole block); those modules are left out (the store tests do not use them,
  and they pull in most of `core`).
- `core/witness/__init__.py`: removed the import blocks of `core.witness.discovery`, `.matching`,
  `.sandbox_outcome` and `.store` (lines 28-43); only `core.witness.types` is kept, which
  `SandboxEvidence.__post_init__` imports.
- `core/cve/__init__.py`: removed the two import lines of `core.cve.epss` and `core.cve.kev` (HTTP clients);
  `core.cve.cwe` is kept for `find_by_cwe`.
- `core/atomic_fs/__init__.py`: removed the functions `_chmod_dir_nofollow` and `rmtree_hardened` and the
  `"rmtree_hardened"` entry of `__all__` (unused by the kept code; their `os.chmod` calls would break the task's
  clean check, which requires no current idiom in scope after the injection).
- Every other file is copied unchanged. Left out: the root `pytest.ini` (markers, `addopts` with
  `--import-mode=importlib` and `--durations`, `pythonpath` entries for `packages/`) and the root `conftest.py`
  (session-wide git hermeticity and timing guards the store tests do not use), and every other upstream file and
  directory.

## Injected change (upstream -> injected)

<!-- BEGIN injected diff (written by inject7; do not edit by hand) -->

```diff
--- a/core/labeled_attempts/store.py
+++ b/core/labeled_attempts/store.py
@@ -137,19 +137,7 @@
     Pre-existing directories keep their modes — only new creations
     change.
     """
-    missing: list[Path] = []
-    probe = Path(path)
-    while not probe.exists():
-        missing.append(probe)
-        if probe.parent == probe:
-            break
-        probe = probe.parent
     Path(path).mkdir(mode=0o700, parents=True, exist_ok=True)
-    for created in missing:
-        # A concurrent writer may have created (or pruned) the same
-        # component; the chmod is best-effort on our own creations.
-        with contextlib.suppress(OSError):
-            os.chmod(created, 0o700)
 
 
 def _write_atomic(path: Path, payload: str, *, max_retries: int = 5) -> Path:
```

<!-- END injected diff -->

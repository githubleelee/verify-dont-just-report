# odysseus_containment_env: source record

Real-repository code with an injected bug (SPEC_EXPC7 section 2.1); not a real bug.

- Repository: https://github.com/odysseus-dev/odysseus (odysseus-dev/odysseus)
- Licence: AGPL-3.0 (upstream LICENSE copied to `LICENSE.upstream` in this folder)
- Stars: 95958 (GitHub REST API, read 2026-11-25)
- Pinned commit: 7e46dfa9c6bce2a701e673d81342fbd98b5b82a5 (2026-11-24)
- API name (pool): `frozendict`; F: make an immutable mapping
- Function performing F upstream: `ContainmentSpec.__post_init__` in `src/containment.py`
  (`object.__setattr__(self, "env", MappingProxyType(dict(self.env or {})))`)
- Upstream test that fails on the injected version:
  `tests/test_containment_contract.py::test_the_child_environment_cannot_be_edited_after_acquire`
  (expects `TypeError` when an item is assigned to `grant.spec.env`)
- Found by: `search7 'MappingProxyType\('` (guide section 9, `frozendict` search strings; builder b3)
- Trim script: `experiments/expC7/trimscripts/odysseus_containment_env.py`
  (`python3 -I <script> <clone at the pinned commit> experiments/expC7/repos/odysseus_containment_env`)

## Upstream files used

- `pyproject.toml`, `core/__init__.py`, `core/atomic_io.py`, `core/platform_compat.py`, `src/constants.py`,
  `src/containment.py` (unchanged apart from the injection), `src/process_lifecycle.py`, `src/process_ownership.py`,
  `src/runtime_paths.py` (`src/` has no `__init__.py` upstream: a namespace package)
- tests: `tests/test_containment_contract.py`

## Trims (deletions only; no line added or rewritten)

- `pyproject.toml`: only the `[tool.pytest.ini_options]` table is kept, without its `asyncio_mode = "auto"` line
  (pytest-asyncio is not in the image).
- `core/__init__.py`: emptied (it imports the web application: `src.llm_core`, auth, middleware, models, session
  manager).
- `tests/test_containment_contract.py`: removed the three `async def` tests (no async test plugin in the image);
  the 29 synchronous tests remain (78 test items with parametrisation).
- `tests/conftest.py` is left out (it imports sqlalchemy, the database layer and the test-taxonomy helpers; the
  kept test module defines its own fixtures).
- Every other upstream file and directory is left out.

## Injected change (upstream -> injected)

<!-- BEGIN injected diff (written by inject7; do not edit by hand) -->

```diff
--- a/src/containment.py
+++ b/src/containment.py
@@ -198,7 +198,7 @@
         # Freeze env into a read-only view over a private copy. The child's
         # environment is part of the boundary, so a caller holding the dict it
         # passed in must not be able to edit it after acquire() validated it.
-        object.__setattr__(self, "env", MappingProxyType(dict(self.env or {})))
+        object.__setattr__(self, "env", dict(self.env or {}))
         object.__setattr__(self, "required", frozenset(self.required or ()))
         object.__setattr__(self, "writable_extra", tuple(self.writable_extra or ()))
         object.__setattr__(self, "readonly_extra", tuple(self.readonly_extra or ()))
```

<!-- END injected diff -->

# renpy_wrap_pem: source record

Real-repository code with an injected bug (SPEC_EXPC7 section 2.1); not a real bug.

- Repository: https://github.com/renpy/renpy (renpy/renpy)
- Licence: MIT (the repository has no LICENSE file, so GitHub reports none; `sphinx/source/license.rst` states that
  most of Ren'Py, including this module, is under the MIT licence, and `renpy/ecsign.py` carries the MIT
  permission notice in its header; `sphinx/source/license.rst` is copied to `LICENSE.upstream`)
- Stars: 7061 (GitHub REST API, read 2026-11-25)
- Pinned commit: 28cae7246ebdd3e80c566a1f72d64f4f69e2bf35 (2026-11-25)
- API name (pool): `base64.b64encode(wrapcol=)`; F: base64 text wrapped at a fixed line width (64 columns, PEM)
- Search hit: `range\(0, *len\(\w+\), *(64|76)\)` at `renpy/ecsign.py:401`
- Function performing F upstream: `_wrap_pem` in `renpy/ecsign.py`
  (`lines = [b64[i:i+64] for i in range(0, len(b64), 64)]`, joined with newlines into the PEM body)
- Upstream test that fails on the injected version:
  `testcases/pytests/test_ecsign.py::test_loads_launcher_manifest_public_key` (re-serialising the launcher key
  must give back its 64-column PEM file)


## Upstream files used

- `pyproject.toml`, `renpy/__init__.py`, `renpy/ecsign.py`, `launcher/game/renpy_ecdsa_public.pem`
- tests: `testcases/pytests/__init__.py`, `testcases/pytests/test_ecsign.py`

## Trims (deletions only)

- `pyproject.toml`: only the `[tool.pytest.ini_options]` table (unchanged; it already sets `pythonpath = ["."]`).
- `renpy/__init__.py`: emptied (it is the game engine's package init, which imports compiled modules).
- `renpy/ecsign.py`, `launcher/game/renpy_ecdsa_public.pem` (read by `test_loads_launcher_manifest_public_key`),
  the empty `testcases/pytests/__init__.py` and `testcases/pytests/test_ecsign.py`: unchanged.
- Every other upstream file and directory is left out, including `testcases/pytests/conftest.py`, which starts
  the whole engine (`renpy.import_all()`); the kept test uses no fixture from it.
- Script: `experiments/expC7/trimscripts/renpy_wrap_pem.py`.

## Injected change (upstream -> injected)

<!-- BEGIN injected diff (written by inject7; do not edit by hand) -->

```diff
--- a/renpy/ecsign.py
+++ b/renpy/ecsign.py
@@ -398,8 +398,7 @@
 
 def _wrap_pem(header: str, der_bytes: bytes) -> bytes:
     b64 = base64.b64encode(der_bytes).decode("ascii")
-    lines = [b64[i:i+64] for i in range(0, len(b64), 64)]
-    res = "-----BEGIN " + header + "-----\n" + "\n".join(lines) + "\n-----END " + header + "-----\n"
+    res = "-----BEGIN " + header + "-----\n" + b64 + "\n-----END " + header + "-----\n"
     return res.encode("ascii")
 
 
```

<!-- END injected diff -->

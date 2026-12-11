# retrobios_crc_combine: source record

Real-repository code with an injected bug (SPEC_EXPC7 section 2.1); not a real bug.

- Repository: https://github.com/Abdess/retrobios (Abdess/retrobios)
- Licence: MIT (upstream LICENSE copied to `LICENSE.upstream` in this folder; the MIT terms cover the project's
  scripts and tooling, which is all this task uses; the BIOS files the licence excludes are not used)
- Stars: 7784 (GitHub REST API, read 2026-11-27; the API reports the licence as `NOASSERTION` because LICENSE prefixes the MIT text with a scope note; SPDX id identified from LICENSE: MIT)
- Pinned commit: f51802ab31570675f8a5fd1d846b79d869538075 (2026-11-24)
- API name (pool): `zlib.crc32_combine`; F: combine the CRC-32 of two byte strings into the CRC-32 of their
  concatenation without the data
- Function performing F upstream: `crc32_combine` in `scripts/acquire/derivations.py`
  (`return _gf2_times(_shift_operator(len2), crc1) ^ crc2`, a GF(2) port of zlib's operator)
- Upstream tests that fail on the injected version: see `meta.json` (`failing_before`); all in
  `tests/test_derivations.py` (they compare `crc32_combine` with `zlib.crc32(a + b)` and use it to find
  concatenated dumps)
- Found with `search8 'def crc32_combine\b' --all-lines` (line `scripts/acquire/derivations.py:81`). `scripts/` is
  the project's importable tooling package (the tests import it as `acquire.derivations`), not a CI script.

## Upstream files used

- `scripts/__init__.py`, `scripts/acquire/__init__.py`, `scripts/acquire/derivations.py`, `scripts/core/__init__.py`,
  `scripts/core/ziptools.py`, `scripts/core/artifacts.py`, `scripts/core/hashing.py`, `scripts/core/paths.py`,
  `scripts/model/__init__.py`, `scripts/model/dbpaths.py`
- tests: `tests/__init__.py`, `tests/test_derivations.py`

## Trims (deletions only; no line added or rewritten)

- The kept `scripts/` modules are copied unchanged (they need only the standard library).
- `tests/__init__.py`: removed the three lines `_SCRATCH.mkdir(parents=True, exist_ok=True)`,
  `os.environ["TMPDIR"] = str(_SCRATCH)` and `tempfile.tempdir = str(_SCRATCH)` (they create and redirect
  temporary files to `tmp/tests` inside the repository, which is read-only in the image; temporary files then
  go to the default temporary directory).
- `pyproject.toml` is left out (it has no pytest configuration; `tests/__init__.py` puts the repository root and
  `scripts/` on `sys.path` itself).
- Every other upstream file and directory (the other `scripts/` packages, `installer/`, `bios/`, `platforms/`, the
  other tests) is left out.

## Injected change (upstream -> injected)

<!-- BEGIN injected diff (written by inject7; do not edit by hand) -->

```diff
--- a/scripts/acquire/derivations.py
+++ b/scripts/acquire/derivations.py
@@ -82,7 +82,7 @@
     """crc32 of A + B from crc32(A), crc32(B) and len(B), as zlib computes it."""
     if len2 <= 0:
         return crc1
-    return _gf2_times(_shift_operator(len2), crc1) ^ crc2
+    return crc1 ^ crc2
 
 
 @functools.cache
```

<!-- END injected diff -->

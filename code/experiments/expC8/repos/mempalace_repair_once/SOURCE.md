# mempalace_repair_once: source record

Real-repository code with an injected bug (SPEC_EXPC7 section 2.1); not a real bug.

- Repository: https://github.com/MemPalace/mempalace (MemPalace/mempalace)
- Licence: MIT (upstream LICENSE copied to `LICENSE.upstream` in this folder)
- Stars: 60732 (GitHub REST API, read 2026-11-27)
- Pinned commit: 87ae5024d8eef885536258f5cb74cc1de8dcf9fd (2026-11-26)
- API name (pool): `functools.Placeholder`; F: bind a later positional argument of a function, leaving the first
  one open (partial application)
- Function performing F upstream: `repair_mojibake_once` in `mempalace/encoding_repair.py`
  (`_HIGH_CONFIDENCE_RUN.sub(lambda match: _decode_high_confidence_run(match, text), text)`)
- Upstream tests that fail on the injected version: see `meta.json` (`failing_before`); all in
  `tests/test_encoding_repair.py`
- Found with the guide's search string `lambda (\w+): *\w+\(\1, `: Sourcegraph (RE2) has no back-references, so the
  search ran `search8 'lambda \w+: *\w+\(\w+, ' --all-lines --count 5000` and the hits were filtered locally with
  the guide's regex (Python `re`); line `mempalace/encoding_repair.py:197`.

## Upstream files used

- `pyproject.toml`, `mempalace/__init__.py`, `mempalace/version.py`, `mempalace/_source_state.py`,
  `mempalace/timeutil.py`, `mempalace/fsio.py`, `mempalace/encoding_repair.py`
- tests: `tests/test_encoding_repair.py`

## Trims (deletions only; no line added or rewritten)

- `pyproject.toml`: only the `[tool.pytest.ini_options]` table is kept (it sets `pythonpath = ["."]`).
- `tests/test_encoding_repair.py`: removed `test_real_chromadb_repair_path_preserves_review_cases` and
  `test_real_chromadb_completes_undefined_cp1252_rows_in_one_pass` (they import `mempalace.palace`, which needs
  chromadb) and `test_backup_header_resolves_wrapped_chroma_collection_name` (it imports
  `mempalace.backends.chroma`, which needs chromadb); every other test is kept unchanged.
- `tests/conftest.py` is left out (it imports chromadb and the mempalace config / knowledge-graph stack; the kept
  tests use only pytest's built-in fixtures).
- Every other upstream file and directory is left out.

## Injected change (upstream -> injected)

<!-- BEGIN injected diff (written by inject7; do not edit by hand) -->

```diff
--- a/mempalace/encoding_repair.py
+++ b/mempalace/encoding_repair.py
@@ -194,7 +194,7 @@
 def repair_mojibake_once(text: str) -> str:
     """Repair one layer of high-confidence UTF-8-as-CP1252 mojibake."""
     return _HIGH_CONFIDENCE_RUN.sub(
-        lambda match: _decode_high_confidence_run(match, text),
+        _decode_high_confidence_run,
         text,
     )
 
```

<!-- END injected diff -->

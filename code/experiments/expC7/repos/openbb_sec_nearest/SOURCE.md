# openbb_sec_nearest: source record

Real-repository code with an injected bug (SPEC_EXPC7 section 2.1); not a real bug.

- Repository: https://github.com/openbq-org/OpenBB (openbq-org/OpenBB)
- Licence: Apache-2.0 (GitHub reports NOASSERTION; the root LICENSE states "All files in this repository are licensed
  under the Apache License, Version 2.0" followed by the Apache-2.0 text, and the SEC provider's pyproject.toml says
  Apache-2.0; root LICENSE copied to `LICENSE.upstream` in this folder)
- Stars: 75725 (GitHub REST API, read 2026-11-25)
- Pinned commit: f0f1852b96dd3fc4d5868f8863cbe053ff49c6cd (2026-11-18)
- API name (pool): `more_itertools.argmin`; F: index of the first minimum (by a key)
- Function performing F upstream: `_nearest` in `openbb_platform/providers/sec/openbb_sec/utils/filing_sections.py`
  (`return min(range(len(columns)), key=lambda k: abs(position - columns[k]))`)
- Upstream tests that fail on the injected version: `tests/test_filing_sections.py::test_fixed_width_table_to_markdown_parses`
  and `::test_reflow_plain_text_converts_embedded_table` (both place values in table cells by the index `_nearest`
  returns)
- Search hit: `search7 'min\(range\(len\('`, repository line
  `openbb_platform/providers/sec/openbb_sec/utils/filing_sections.py:61`

## Upstream files used

Paths relative to `openbb_platform/providers/sec/` (the mini-repository root):

- `pyproject.toml`, `openbb_sec/__init__.py`, `openbb_sec/utils/__init__.py`, `openbb_sec/utils/filing_sections.py`
- tests: `tests/__init__.py`, `tests/test_filing_sections.py`

Trim script: `experiments/expC7/trimscripts/openbb_sec_nearest.py`.

## Trims (deletions only; no line added or rewritten)

- The mini-repository root is the provider directory `openbb_platform/providers/sec/` (it has its own
  `pyproject.toml` and `tests/`). Its `__init__.py` is left out, so that pytest's rootdir-based import puts the
  provider directory itself on `sys.path` (as an installed `openbb_sec` would be).
- `pyproject.toml`: only the `[tool.pytest.ini_options]` table is kept.
- `openbb_sec/__init__.py`: emptied (it imports `openbb_core` and registers every fetcher model).
- `openbb_sec/utils/__init__.py` (docstring only), `openbb_sec/utils/filing_sections.py`, `tests/__init__.py`:
  unchanged. (`filing_sections` imports BeautifulSoup only inside `extract_section_html` and `split_bold_sections`.)
- `tests/test_filing_sections.py`: removed `from bs4 import BeautifulSoup` and the tests that need bs4
  (`test_extract_section_html_titled_only`, `test_extract_section_html_untitled_only`,
  `test_extract_section_html_skips_long_and_crossref_elements`, `test_extract_section_html_no_match`,
  `test_extract_section_html_dedupes_nested_headers`, `test_is_bold_paragraph_empty_and_span_weight`,
  `test_split_bold_sections_splits_and_skips_containers`).
- Every other file of the provider and of the repository is left out.

## Injected change (upstream -> injected)

<!-- BEGIN injected diff (written by inject7; do not edit by hand) -->

```diff
--- a/openbb_sec/utils/filing_sections.py
+++ b/openbb_sec/utils/filing_sections.py
@@ -58,7 +58,7 @@
 
 def _nearest(position: int, columns: list) -> int:
     """Index of the value column whose right edge is closest to ``position``."""
-    return min(range(len(columns)), key=lambda k: abs(position - columns[k]))
+    return min(columns, key=lambda c: abs(position - c))
 
 
 def _fixed_width_table_to_markdown(lines: list) -> str | None:
```

<!-- END injected diff -->

# gttools_filter_elements: source record

Real-repository code with an injected bug (SPEC_EXPC7 section 2.1); not a real bug.

- Repository: https://github.com/TrevisanGMW/gt-tools (TrevisanGMW/gt-tools)
- Licence: MIT (upstream LICENSE copied to `LICENSE.upstream` in this folder)
- Stars: 205 (GitHub REST API, read 2026-11-25)
- Pinned commit: b4bb26fe9a18940ef2923dc2008d42cb80670dec (2026-10-28)
- API name (pool): `fnmatch.filterfalse`; F: keep the names that do not match a shell-style pattern
- Function performing F upstream: `filter_elements` in `gt/core/iterable.py`
  (`filtered_elements = [e for e in included_elements if not fnmatch.fnmatch(e, exclude_filter)]`)
- Upstream tests that fail on the injected version: `test_filter_elements_include_and_exclude`,
  `test_filter_elements_exclude_only`, `test_filter_elements_wildcard_include` in
  `gt/tests/test_core/test_iterable.py`

## Upstream files used

- `gt/__init__.py`, `gt/core/__init__.py`, `gt/core/iterable.py` (unchanged apart from the injection)
- tests: `gt/tests/__init__.py`, `gt/tests/test_core/__init__.py`, `gt/tests/test_core/test_iterable.py`

## Trims (deletions only; no line added or rewritten)

- `gt/tests/__init__.py` and `gt/tests/test_core/__init__.py`: emptied (they import every test module of the
  package, most of which need Autodesk Maya).
- `gt/tests/test_core/test_iterable.py`: removed `from gt.tests import maya_test_tools`, `cmds = maya_test_tools.cmds`,
  the `setUpClass` method (starts Maya standalone) and the `maya_test_tools.force_new_scene()` line of `setUp`;
  removed the twelve `test_sanitize_maya_list*` tests (they build Maya scenes) and
  `test_get_highest_int_from_str_list` (needs `gt.core.str`, not included). 68 upstream tests remain.
- Every other upstream file and directory is left out.

## Injected change (upstream -> injected)

<!-- BEGIN injected diff (written by inject7; do not edit by hand) -->

```diff
--- a/gt/core/iterable.py
+++ b/gt/core/iterable.py
@@ -501,7 +501,7 @@
     included_elements = [e for e in elements if any(fnmatch.fnmatch(e, pattern) for pattern in include_patterns)]
 
     # Exclude elements that match the exclude_filter pattern
-    filtered_elements = [e for e in included_elements if not fnmatch.fnmatch(e, exclude_filter)]
+    filtered_elements = [e for e in included_elements if e != exclude_filter]
 
     return filtered_elements
 
```

<!-- END injected diff -->

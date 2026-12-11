# schematics_date_type: source record

Real-repository code with an injected bug (SPEC_EXPC7 section 2.1); not a real bug.

- Repository: https://github.com/schematics/schematics (schematics/schematics)
- Licence: BSD-3-Clause (the upstream LICENSE is the 3-clause BSD text; GitHub reports NOASSERTION; copied to
  `LICENSE.upstream` in this folder)
- Stars: 2585 (GitHub REST API, read 2026-11-25)
- Pinned commit: 3a144be0aa50f68a4da917e8d957b924dedf9a52 (2021-08-17, head of the default branch)
- API name (pool): `datetime.date.strptime`; F: parse a string into a date
- Function performing F upstream: `DateType.to_native` in `schematics/types/base.py`
  (`return datetime.datetime.strptime(value, fmt).date()`)
- Upstream tests that fail on the injected version: `tests/test_types.py::test_date`,
  `tests/test_types.py::test_date_formats`

## Upstream files used

- the `schematics/` package, every module except `schematics/contrib/` and `schematics/locale/`
- tests: `tests/test_types.py` (whole file, 93 tests)

## Trims (deletions only; no line added or rewritten)

- `schematics/contrib/` (enum, mongo and machine helpers) and `schematics/locale/` (message catalogues) are left
  out: no kept module or test imports them.
- Every test file other than `tests/test_types.py`, the documentation, packaging and CI files are left out.
- No source line is changed apart from the injection.

## Injected change (upstream -> injected)

<!-- BEGIN injected diff (written by inject7; do not edit by hand) -->

```diff
--- a/schematics/types/base.py
+++ b/schematics/types/base.py
@@ -677,7 +677,7 @@
 
         for fmt in self.formats:
             try:
-                return datetime.datetime.strptime(value, fmt).date()
+                return datetime.datetime.strptime(value, fmt)
             except (ValueError, TypeError):
                 continue
         else:
```

<!-- END injected diff -->

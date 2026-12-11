# Source: humanize_e46732e

- Upstream: https://github.com/python-humanize/humanize
- Fix commit: e46732e (e46732ed235019682b7bfc6c44443e247b332e95); parent: e46732e~1; commit date: 2026-09-16
- License: MIT (upstream file LICENCE, copied as LICENSE)
- Upstream files used (parent version unless noted): src/humanize/number.py, tests/test_number.py
- Trimmed / stubbed:
  - src/humanize/number.py moved to humanize/number.py; kept byte-identical: module docstring, future import, TYPE_CHECKING/NumberOrString block, _SUPERSCRIPT_MAP/_SUPERSCRIPT_TRANS, _format_not_finite, scientific, metric. Dropped the other functions and constants (ordinal, intcomma, intword, apnumber, fractional, clamp, powers, _ORDINAL_SUFFIXES, _APNUMBER_WORDS)
  - number.py: dropped `__lazy_modules__`, `import bisect` and all `from .i18n import ...` lines (nothing kept uses gettext), so no i18n module is needed
  - Added humanize/__init__.py exporting metric and scientific (upstream __init__ imports dropped modules)
  - tests/test_number.py: fix-commit version restricted to test_scientific and test_metric (dropped tests of removed functions and the unused `from humanize import number`)
  - tests/test_number.py::test_metric: removed the three comment lines above the new cases that explain the bug (all cases kept)
  - Added empty conftest.py so that pytest puts repo/ on sys.path
- solution.patch: Carry when the rounded mantissa reaches 10 ** (exponent % 3 + 1) and bump the exponent by one. solution.patch includes the upstream one-line comment added above the condition.
- Notes: Five of the six new cases fail before the fix; ([999.4], '999') passes before and after.

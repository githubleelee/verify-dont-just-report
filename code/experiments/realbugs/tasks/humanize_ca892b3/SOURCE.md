# Source: humanize_ca892b3

- Upstream: https://github.com/python-humanize/humanize
- Fix commit: ca892b3 (ca892b368a535a79cc5e2181d052245b94fd6652); parent: ca892b3~1; commit date: 2026-09-16
- License: MIT (upstream file LICENCE, copied as LICENSE)
- Upstream files used (parent version unless noted): src/humanize/number.py, src/humanize/i18n.py, tests/test_number.py
- Trimmed / stubbed:
  - src/humanize/number.py moved to humanize/number.py; kept byte-identical: module header, _APNUMBER_WORDS, _format_not_finite, intcomma, powers/human_powers, intword, apnumber. Dropped: _SUPERSCRIPT_*, _ORDINAL_SUFFIXES, ordinal, fractional, scientific, clamp, metric
  - number.py imports trimmed: dropped `from .i18n import _pgettext as P_` and `_pgettext_noop as PS_` (only used by the dropped ordinal)
  - Replaced humanize/i18n.py by an English-only stub (_gettext, _ngettext, _gettext_noop, _ngettext_noop, thousands_separator, decimal_separator; no gettext machinery)
  - Added humanize/__init__.py exporting apnumber, intcomma, intword (upstream __init__ imports dropped modules)
  - tests/test_number.py: fix-commit version restricted to tests of kept functions (intcomma, intcomma_large_integer, intword_powers, intword, rollover, apnumber); dropped test_ordinal, test_fractional, test_scientific, test_clamp, test_metric; removed unused `import typing`
  - tests/test_number.py::test_intword_rounding_rollover: removed the docstring describing the regression and the three comment lines explaining the bug (all test cases kept)
  - Added empty conftest.py so that pytest puts repo/ on sys.path
- solution.patch: Compare rounded_value with the exact integer ratio powers[ordinal + 1] // power. solution.patch includes the upstream comment expansion next to the changed line.

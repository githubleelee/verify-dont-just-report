# Source: humanize_392aef7

- Upstream: https://github.com/python-humanize/humanize
- Fix commit: 392aef7 (392aef707c0e74341ab4a51420984e9ea6b566c5); parent: 392aef7~1; commit date: 2026-09-16
- License: MIT (upstream file LICENCE, copied as LICENSE)
- Upstream files used (parent version unless noted): src/humanize/time.py, src/humanize/number.py, src/humanize/i18n.py, tests/test_time.py
- Trimmed / stubbed:
  - src/humanize/time.py moved to humanize/time.py; kept byte-identical: module header, Unit, _now, _abs_timedelta, _date_and_delta, naturaldelta. Dropped naturaltime, naturalday, naturaldate, precisedelta and their helpers
  - time.py: removed unused TYPE_CHECKING import `from collections.abc import Iterable`; __all__ reduced to ["naturaldelta"]
  - src/humanize/number.py moved to humanize/number.py; kept byte-identical: _format_not_finite and intcomma (needed by naturaldelta). Dropped ordinal, intword, apnumber, fractional, scientific, clamp, metric and the module constants; imports trimmed to `from .i18n import decimal_separator, thousands_separator` (dropped __lazy_modules__ and bisect)
  - Replaced humanize/i18n.py by an English-only stub (_gettext, _ngettext, thousands_separator, decimal_separator; no gettext machinery)
  - Added humanize/__init__.py exporting intcomma and naturaldelta (upstream __init__ imports dropped modules)
  - tests/test_time.py: fix-commit version trimmed to tests that need no freezegun and exercise kept code (test_date_and_delta, test_naturaldelta_nomonths, test_naturaldelta, test_naturaldelta_non_finite, test_naturaldelta_too_large_value_raises, test_naturaldelta_minimum_unit_default/explicit, test_time_unit); dropped `freezegun` import, the freeze_time module block and unused constants (ONE_DAY_DELTA, FROZEN_DATE, FakeDate and friends); dropped test_precisedelta_bogus_call (mixes precisedelta)
  - Added empty conftest.py so that pytest puts repo/ on sys.path
- solution.patch: Add years = round(delta.days / 365) before the final return so that whole-year output is rounded. solution.patch is code-line only.
- Notes: The final-return fall-through is only reached when years >= 2 (or the 12-month carry), so the four new rounding cases 2.0/2.4/3.0 pass before the fix and only 2.6 and 2.9 fail. Source is about 366 lines (above the 300-line aim) because naturaldelta alone is about 165 lines with its docstring and needs Unit, the time helpers and number.intcomma.

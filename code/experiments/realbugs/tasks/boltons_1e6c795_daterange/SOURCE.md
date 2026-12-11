# Source: boltons_1e6c795_daterange

- Upstream: https://github.com/mahmoud/boltons (mahmoud/boltons)
- Fix commit: 1e6c79503e0926a64618b840d009aab58e176abb; parent: 1e6c79503e0926a64618b840d009aab58e176abb~1; commit date: 2026-10-25
- License: BSD-3-Clause (upstream file LICENSE; see LICENSE)
- Upstream files used (parent version unless noted): boltons/timeutils.py, tests/test_timeutils.py; tests are taken from the fix commit where it adds the regression test
- Trimmed / stubbed:
  - boltons/timeutils.py: removed the 28-line license comment header; module docstring cut to its first paragraph
  - boltons/timeutils.py: imports trimmed to re, time, operator and the datetime names (dropped bisect, which only the dropped relative-time code uses)
  - boltons/timeutils.py: dropped parse_timedelta and its constants (_BOUNDS, _FLOAT_PATTERN, _PARSE_TD_RE, _PARSE_TD_KW_MAP, parse_td), _cardinalize_time_unit, decimal_relative_time, relative_time, LocalTZInfo/LocalTZ, _first_sunday_on_or_after, USTimeZone and the Eastern/Central/Mountain/Pacific instances; kept total_seconds, dt_to_timestamp, isoparse, strpdate, daterange, ZERO/HOUR, ConstantTZInfo, UTC, EPOCH_AWARE byte-identical
  - Added empty boltons/__init__.py (upstream __init__ imports other modules)
  - Added empty conftest.py so that pytest puts repo/ on sys.path
  - tests/test_timeutils.py is the parent version with the tests of dropped code removed (test_relative_time_defaults_to_matching_timezone, test_us_timezone_dst_fold, test_us_timezone_fromutc_sets_fold)
  - tests/test_timeutils.py: import line changed (Eastern removed)
  - Excluded the regression tests of the other bugs fixed by the same upstream commit (test_isoparse_timezone_suffix, test_parse_timedelta_rejects_garbage, and the other task's regression test); those bugs remain in the kept code
  - tests/test_timeutils.py: test_daterange_month_step_clamps_day appended; removed its comment `# issue #500: stepping by months from the 31st clamps to month end`; imports otherwise unchanged apart from Eastern removed
  - Other tests kept as in the parent: all the daterange tests and the isoparse basic/fractional/overprecise tests
- solution.patch: Clamp the day to calendar.monthrange(year, month)[1] when advancing by months (adds `import calendar`). solution.patch is code-only.

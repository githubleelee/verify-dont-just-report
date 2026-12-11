# Source: apscheduler_be31499

- Upstream: https://github.com/agronholm/apscheduler (agronholm/apscheduler)
- Fix commit: be314996b212211f98d9871b8b1f8d5bc295ac3d; parent: be314996b212211f98d9871b8b1f8d5bc295ac3d~1; commit date: 2026-11-18
- License: MIT (upstream file LICENSE.txt; see LICENSE.txt)
- Upstream files used (parent version unless noted): src/apscheduler/triggers/interval.py, src/apscheduler/triggers/base.py, src/apscheduler/util.py, tests/triggers/test_interval.py; the test file is taken at the fix commit, which adds the regression test(s)
- Trimmed / stubbed:
  - src/apscheduler/triggers/interval.py and base.py moved to apscheduler/triggers/ and kept byte-identical (whole modules)
  - apscheduler/util.py: kept only the module docstring, astimezone, _DATE_REGEX, convert_to_datetime, datetime_repr, normalize and localize (byte-identical); removed __all__, the other helpers, and the imports sys, timegm, partial, inspect, asyncio iscoroutinefunction and the backports.zoneinfo fallback (now 'from zoneinfo import ZoneInfo')
  - Added tzlocal.py, a stub of the third-party tzlocal package: get_localzone() returns datetime.now().astimezone().tzinfo (the real one returns the system's IANA zone); interval.py imports it unchanged
  - Added empty apscheduler/__init__.py and apscheduler/triggers/__init__.py (upstream __init__ files import dropped modules)
  - Added tests/conftest.py with a 'timezone' fixture returning ZoneInfo('Europe/Berlin'); upstream's conftest was not downloaded, so the fixture is reconstructed from the expectations of the kept tests (repr shows timezone='Europe/Berlin')
  - Added empty conftest.py so that pytest puts repo/ on sys.path
  - tests/triggers/test_interval.py: imports reduced to pickle, datetime, Mock, ZoneInfo, pytest, IntervalTrigger, localize (dropped pytz, CronTrigger and the python<3.9 backports branch); kept every upstream test except test_different_tz and test_jitter_dst_change (need pytz) and test_space_in_expr (needs CronTrigger); the regression test test_start_date_across_fold is byte-identical (it contains no comments)
- solution.patch: Compare instants: elif self.start_date.timestamp() > now.timestamp(). solution.patch is code-line only (the upstream docs/versionhistory.rst entry is not included).

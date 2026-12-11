# Source: boltons_61798fe

- Upstream: https://github.com/mahmoud/boltons (mahmoud/boltons)
- Fix commit: 61798fe22e367e17c1f118f6ae105dd582a88ab7; parent: 61798fe22e367e17c1f118f6ae105dd582a88ab7~1; commit date: 2018-10-11
- License: BSD-3-Clause (upstream file LICENSE; see LICENSE)
- Upstream files used (parent version unless noted): boltons/timeutils.py, tests/test_timeutils.py; tests are taken from the fix commit where it adds the regression test
- Trimmed / stubbed:
  - boltons/timeutils.py: removed the `# -*- coding: utf-8 -*-` line; module docstring cut to its first paragraph
  - boltons/timeutils.py: imports trimmed to `operator` and `from datetime import timedelta, date, datetime` (dropped re, time, bisect, tzinfo)
  - boltons/timeutils.py: kept only total_seconds, strpdate and daterange (byte-identical); dropped dt_to_timestamp, isoparse, the timedelta parsing and relative-time code, and all tzinfo classes, several of which use non-raw regex strings and utcnow/utcfromtimestamp that warn on modern Python
  - Added empty boltons/__init__.py (upstream __init__ imports other modules)
  - Added empty conftest.py so that pytest puts repo/ on sys.path
  - tests/test_timeutils.py is the fix-commit version of upstream tests/test_timeutils.py, unmodified (imports already only use total_seconds and daterange)
- solution.patch: Give the lambda the same two-argument signature: finished = lambda now, stop: False. solution.patch is the one-line code change.

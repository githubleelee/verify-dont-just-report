# Source: parse_52bf0b3

- Upstream: https://github.com/r1chardj0n3s/parse (r1chardj0n3s/parse)
- Fix commit: 52bf0b3862c6e21271e9582a3a98915247228763; parent: 52bf0b3862c6e21271e9582a3a98915247228763~1; commit date: 2026-10-27
- License: MIT (upstream file LICENSE; see LICENSE)
- Upstream files used (parent version unless noted): parse/__init__.py (parent), tests/test_parse.py and tests/test_bugs.py (fix commit version, which adds the regression test)
- Trimmed / stubbed:
  - parse/__init__.py: whole upstream module kept byte-identical (1109 lines, parent version), no trimming needed
  - tests/test_parse.py: upstream file at the fix commit, unmodified (identical to the parent version; only stdlib and pytest imports); includes all upstream cases
  - tests/test_bugs.py: upstream file at the fix commit (parent tests plus the regression test and its added `from datetime import time` import); the 4 comment lines inside test_time_type_requires_an_actual_time that explained the bug were removed
  - Added empty conftest.py
- solution.patch: Make only the AM/PM and timezone parts optional: r"%s%s?%s?" % (TIME_PAT, AM_PAT, TZ_PAT). solution.patch also contains the upstream explanatory code comment added by the fix (comment only, no code effect).

# Source: boltons_4118012

- Upstream: https://github.com/mahmoud/boltons (mahmoud/boltons)
- Fix commit: 4118012d17f31f81e050c4f5270b83efad4c4b3b; parent: 4118012d17f31f81e050c4f5270b83efad4c4b3b~1; commit date: 2026-09-05
- License: BSD-3-Clause (upstream file LICENSE; see LICENSE)
- Upstream files used (parent version unless noted): boltons/statsutils.py, tests/test_statsutils.py; tests are taken from the fix commit where it adds the regression test
- Trimmed / stubbed:
  - boltons/statsutils.py: removed the 27-line license comment header; replaced the multi-section module docstring with its first part (up to and including the `mean(range(42))` doctest), dropping the long prose and links
  - boltons/statsutils.py: everything from `import bisect` to the end is byte-identical to the parent version (whole Stats class and all module-level functions kept)
  - Added empty boltons/__init__.py (upstream __init__ imports other modules)
  - Added empty conftest.py so that pytest puts repo/ on sys.path
  - tests/test_statsutils.py is the fix-commit version of upstream tests/test_statsutils.py, unmodified (imports already only use boltons.statsutils); the new regression test has no explanatory comments
- solution.patch: Return the single bin [min] (or [min, max] with with_max) when dx == 0, before dividing. solution.patch is code-only.

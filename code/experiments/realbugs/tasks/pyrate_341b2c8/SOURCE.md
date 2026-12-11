# Source: pyrate_341b2c8

- Upstream: https://github.com/vutran1710/PyrateLimiter
- Fix commit: 341b2c81f869fb53aa893f07f02182745248c062; parent: 341b2c8~1; commit date: 2026-11-01
- License: MIT (upstream file LICENSE; see LICENSE)
- Upstream files used (parent version unless noted): pyrate_limiter/abstracts/algorithm.py, tests/test_retry_after.py (regression test taken from the fix commit)
- Trimmed / stubbed:
  - algorithm.py trimmed from 361 to 166 lines (dropped State, StateAlgorithm, GCRA, TokenBucket, _GCRA_LUA; imports reduced)
  - abstracts/rate.py is a minimal stub of Rate (limit, interval)
  - package __init__.py rewritten as a small re-export; empty abstracts/__init__.py and conftest.py added
  - tests/test_retry_after.py reduced to the tests that need only the kept code
- The commit's bucket.py change is a separate fix and is out of scope.

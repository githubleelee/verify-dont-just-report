# Source: moreitertools_c629214

- Upstream: https://github.com/more-itertools/more-itertools
- Fix commit: c629214 ("Fix numeric_range equality and hashing above sys.maxsize"); parent: c629214~1; commit date: 2026-10-31
- License: MIT (upstream LICENSE, copied as LICENSE)
- Upstream files used (parent version unless noted): more_itertools/more.py, tests/test_more.py (NumericRangeTests taken from the fix version)
- Trimmed / stubbed:
  - more_itertools/more.py cut to numeric_range and mark_ends; imports reduced; two CPython URL comment lines removed
  - Added empty more_itertools/__init__.py and conftest.py
  - tests/test_more.py: `import more_itertools.more as mi`; only NumericRangeTests and MarkEndsTests retained; doctest hook dropped
- solution.patch: numeric_range.__eq__ and __hash__ use `self._len` / `other._len` instead of len()

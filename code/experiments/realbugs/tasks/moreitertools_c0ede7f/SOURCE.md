# Source: moreitertools_c0ede7f

- Upstream: https://github.com/more-itertools/more-itertools
- Fix commit: c0ede7f (merge commit of PR #1311, two commits); parent: c0ede7f~1 (first parent); commit date: 2026-10-07
- License: MIT (upstream LICENSE, copied as LICENSE)
- Upstream files used (parent version unless noted): more_itertools/more.py, tests/test_more.py (AllUniqueTests taken from the fix version, which adds test_falsey_key_is_honoured)
- Trimmed / stubbed:
  - more_itertools/more.py cut to windowed_complete, all_unique and nth_product, byte-identical; imports reduced to `from math import prod`
  - Added empty more_itertools/__init__.py and conftest.py
  - tests/test_more.py: `import more_itertools.more as mi`; only the test classes of the kept functions retained; doctest hook dropped; one explanatory comment line removed from the regression test; test_infinite uses itertools.chain instead of mi.prepend
- solution.patch: all_unique: `for element in iterable if key is None else map(key, iterable):`

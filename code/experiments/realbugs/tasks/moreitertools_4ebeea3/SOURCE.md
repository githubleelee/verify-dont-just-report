# Source: moreitertools_4ebeea3

- Upstream: https://github.com/more-itertools/more-itertools (more-itertools/more-itertools)
- Fix commit: 4ebeea3e569388911a0bec740092f3cf996d79f3 (the patch file is the PR commit e426d256, "Reuse input iterators in zip_broadcast"); parent: 9ed3dbb0ae527230cd156d91d0af305478558fba; commit date: 2026-09-12
- License: MIT (upstream file LICENSE; see LICENSE)
- Upstream files used (parent version unless noted): more_itertools/more.py, tests/test_more.py (ZipBroadcastTests from the fix version, adds test_single_use_iterable)
- Trimmed / stubbed:
  - more_itertools/more.py cut from 5,630 to 186 lines: kept countable, chunked_even, zip_broadcast, unique_in_window byte-identical; imports reduced
  - Added empty more_itertools/__init__.py and conftest.py
  - tests/test_more.py: `import more_itertools.more as mi`; only the test classes of the kept functions retained; doctest hook dropped; subTest wrapper removed from test_single_use_iterable (cases unchanged)
- solution.patch: the upstream more_itertools/more.py change (is_scalar replaced by get_iterator, iterator reused).

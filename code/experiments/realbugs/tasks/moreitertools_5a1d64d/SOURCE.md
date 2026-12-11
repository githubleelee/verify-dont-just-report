# Source: moreitertools_5a1d64d

- Upstream: https://github.com/more-itertools/more-itertools
- Fix commit: 5a1d64d; parent: 5a1d64d^ (parent hash not recorded); commit date: 2025-10-10
- License: MIT (upstream LICENSE, copied as LICENSE)
- Upstream files used (parent version unless noted): more_itertools/more.py, tests/test_more.py (ProductIndexTests taken from the fix version)
- Trimmed / stubbed:
  - more_itertools/more.py cut from 5,268 to 214 lines: kept last, nth_product, product_index, combination_index, combination_with_replacement_index, permutation_index byte-identical; imports reduced; stub `_marker = object()` (upstream imports it from .recipes)
  - Added empty more_itertools/__init__.py and conftest.py
  - tests/test_more.py: `import more_itertools.more as mi`; only the test classes of the kept functions retained (plus IterOnlyRange helper); doctest hook dropped; one comment line with an issue URL removed
- solution.patch: `if len(elements) != len(pools):` in product_index; also removes one blank line, as the upstream commit does.

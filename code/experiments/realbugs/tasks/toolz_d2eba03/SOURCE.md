# Source: toolz_d2eba03

- Upstream: https://github.com/pytoolz/toolz
- Fix commit: d2eba03 (d2eba0374a452c2b18fe188b04527e22bda3548c); parent: d2eba03~1; commit date: 2026-09-18
- License: BSD-3-Clause (upstream file LICENSE.txt, copied as LICENSE)
- Upstream files used (parent version unless noted): toolz/itertoolz.py, toolz/tests/test_itertoolz.py
- Trimmed / stubbed:
  - toolz/itertoolz.py: kept byte-identical remove, unique, isiterable, isdistinct, take, tail, drop, take_nth, first, second, nth, last, rest, concat, concatv, mapcat, cons, interpose, frequencies, count; dropped the other functions (accumulate, groupby, merge_sorted, interleave, get, reduceby, iterate, sliding_window, partition*, pluck, join, diff, topk, peek*, random_sample, ...) to stay near 300 lines
  - toolz/itertoolz.py: replaced the import block and __all__ (which listed dropped functions and imported heapq, operator, zip_longest and toolz.utils.no_default) with a reduced block and an __all__ of the kept public names
  - Added empty toolz/__init__.py and toolz/tests/__init__.py (upstream toolz/__init__.py imports every module)
  - Added stub toolz/utils.py (6 lines) with raises(err, lamda), the helper the kept tests import from upstream toolz.utils (reproduced by hand; upstream module not downloaded)
  - toolz/tests/test_itertoolz.py: fix-commit version restricted to the tests of kept functions (test_remove, test_unique, test_isiterable, test_isdistinct, test_nth, test_first, test_second, test_last, test_rest, test_take, test_tail, test_drop, test_take_nth, test_mapcat, test_cons, test_concat, test_concatv, test_interpose, test_interpose_empty, test_frequencies, test_count) with their helpers identity/iseven/isodd and a reduced import block; the new test_interpose_empty is unchanged
  - Upstream layout toolz/tests/ kept instead of repo/tests/
  - Added empty conftest.py so that pytest puts repo/ on sys.path
- solution.patch: Catch StopIteration around next(inposed) and return iter([]). solution.patch also includes the upstream docstring example for the empty case.
- Notes: Upstream layout toolz/tests/ is kept, so the failing node id is toolz/tests/test_itertoolz.py::test_interpose_empty.

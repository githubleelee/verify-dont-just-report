# Source: pydash_fe3c898

- Upstream: https://github.com/dgilland/pydash
- Fix commit: fe3c898; parent: fe3c898^ (parent hash not recorded); commit date: 2026-10-29
- License: MIT (upstream LICENSE.rst, copied as LICENSE.rst)
- Upstream files used (parent version unless noted): src/pydash/arrays.py, tests/test_arrays.py (regression tests taken from the fix version)
- Trimmed / stubbed:
  - src/pydash/arrays.py moved to pydash/arrays.py and cut from 3,058 to 286 lines: kept chunk, initial, pop, push, reverse, shift, slice_, split_at, tail, unshift byte-identical; imports, __all__ and TypeVars reduced accordingly
  - Added empty pydash/__init__.py and conftest.py
  - tests/test_arrays.py: `import pydash.arrays as _` replaces `import pydash as _`; only tests of the kept functions retained, plus test_slice_single_item_before_start and test_slice_explicit_negative_end
- solution.patch: `max(0, len(array) + start + 1)` in slice_; also includes the upstream docstring change for `end`.

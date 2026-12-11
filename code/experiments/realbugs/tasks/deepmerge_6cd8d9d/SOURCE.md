# Source: deepmerge_6cd8d9d

- Upstream: https://github.com/toumorokoshi/deepmerge
- Fix commit: 6cd8d9d ("fix: handle mixed dictionary key types in append_unique (#44)"); parent: 6cd8d9d~1; commit date: 2026-10-03
- License: MIT (upstream LICENSE, copied as LICENSE)
- Upstream files used (parent version unless noted): all non-test modules under deepmerge/ (__init__, exception, extended_set, merger, strategy/*), deepmerge/tests/strategy/test_list.py (fix version)
- Trimmed / stubbed:
  - Nothing trimmed in the source; the whole downloaded package is kept because the test uses Merger
  - deepmerge/strategy/__init__.py was not downloaded; a re-export module was written to replace it
  - Added empty conftest.py
- solution.patch: ExtendedSet._hash_element sorts dict keys with `key=repr`

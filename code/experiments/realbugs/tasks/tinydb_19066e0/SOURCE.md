# Source: tinydb_19066e0

- Upstream: https://github.com/msiemens/tinydb (msiemens/tinydb)
- Fix commit: 19066e03139e904c24410e23901e4b069d715a2e; parent: 4aa53111d72c9cbaafcdc039211caf49f4face6f; commit date: 2026-09-16
- License: MIT (upstream file LICENSE; see LICENSE)
- Upstream files used (parent version unless noted): tinydb/utils.py, tests/test_utils.py (fix-commit version, adds test_lru_cache_none_value)
- Trimmed / stubbed:
  - tinydb/utils.py: whole module kept byte-identical (163 lines)
  - tinydb/__init__.py replaced by an empty file (upstream imports modules that are not included)
  - tests/test_utils.py: one comment line inside the regression test removed
  - Added empty conftest.py so that pytest puts repo/ on sys.path
- solution.patch: the upstream tinydb/utils.py change (sentinel `_missing = object()` with its two-line comment, `cast` import, get/__getitem__ rewritten). The test change is not part of the patch.

# Source: tinydb_e83efcd

- Upstream: https://github.com/msiemens/tinydb (msiemens/tinydb)
- Fix commit: e83efcdf7df0a57db52c650f4bdf4fd9ae084f87; parent: 18d73a15066a04c77f19ae9a8c03d582bd344c0d; commit date: 2026-10-06
- License: MIT (upstream file LICENSE; see LICENSE)
- Upstream files used (parent version unless noted): tinydb/__init__.py, database.py, queries.py, storages.py, table.py, utils.py, version.py; tests/test_queries.py (fix-commit version, adds test_regex_flags_affect_hash_and_query_cache)
- Trimmed / stubbed:
  - All tinydb modules byte-identical except table.py, where the Table methods get, contains, update, update_multiple, upsert, remove and truncate were removed, and one comment line citing a mypy issue URL in Table.search
  - middlewares.py, operations.py and tests/conftest.py not included
  - tests/test_queries.py: the regression test's docstring (bug explanation and issue URL) removed
  - Added empty conftest.py at repo root so that pytest puts repo/ on sys.path
- solution.patch: the upstream tinydb/queries.py change (flags added to the matches and search hash tuples), with its comments and the search docstring fix.

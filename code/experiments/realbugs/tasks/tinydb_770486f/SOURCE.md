# Source: tinydb_770486f

- Upstream: https://github.com/msiemens/tinydb (msiemens/tinydb)
- Fix commit: 770486ff8217eb50c8fecb6ce9f54c140c8225c5; parent: e70f9b1d91b6145b5083042eebe266ef0e4ccd27; commit date: 2026-08-06
- License: MIT (upstream file LICENSE; see LICENSE)
- Upstream files used (parent version unless noted): tinydb/queries.py, tinydb/utils.py, tests/test_queries.py (fix-commit version, adds test_custom_with_unhashable_params)
- Trimmed / stubbed:
  - tinydb/queries.py: whole module kept byte-identical (521 lines)
  - tinydb/utils.py: only the module docstring, FrozenDict and freeze kept (byte-identical); imports, TypeVars, with_typehint and LRUCache removed; `__all__` reduced to ('freeze',)
  - tinydb/__init__.py replaced by an empty file
  - tests/test_queries.py: docstring and seven comment lines inside the regression test removed
  - Added empty conftest.py so that pytest puts repo/ on sys.path
- solution.patch: the upstream code change in tinydb/queries.py (QueryInstance.__init__ hash probe, Query.test freezes args) and tinydb/utils.py (tuple branch in freeze), including their code comments.

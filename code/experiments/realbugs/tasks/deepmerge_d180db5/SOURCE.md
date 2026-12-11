# Source: deepmerge_d180db5

- Upstream: https://github.com/toumorokoshi/deepmerge
- Fix commit: d180db5 ("fix: override_if_not_empty should not skip falsy primitives (0, False, 0.0) (#41)"); parent: d180db5~1; commit date: 2026-08-17
- License: MIT (upstream LICENSE, copied as LICENSE)
- Upstream files used (parent version unless noted): deepmerge/strategy/type_conflict.py, deepmerge/tests/strategy/test_type_conflict.py (fix version)
- Trimmed / stubbed:
  - type_conflict.py: `import deepmerge.merger` removed
  - deepmerge/strategy/core.py replaced by a stub defining only `StrategyList` with a `NAME` annotation
  - Added empty deepmerge/__init__.py and conftest.py
  - test file: docstring of the regression test removed
- solution.patch: strategy_override_if_not_empty returns base for None and empty sized values, nxt otherwise; adds the Sized import and the expanded docstring from the upstream commit

# Source: boltons_f9c4f30

- Upstream: https://github.com/mahmoud/boltons (mahmoud/boltons)
- Fix commit: f9c4f30511b58c543bda7e4c04193fd480f68b24; parent: f9c4f30~1; commit date: 2025-10-04
- License: BSD-3-Clause (upstream file LICENSE; see LICENSE)
- Upstream files used (parent version unless noted): boltons/listutils.py, tests/test_listutils.py; tests are taken at the fix commit
- Trimmed / stubbed:
  - license header comment block (first 30 lines) removed from boltons/listutils.py; all code from the module docstring on is byte-identical to the parent version; whole module kept (320 lines), including the unchanged `try: from .typeutils import make_sentinel ... except ImportError: _MISSING = object()` block, which takes the ImportError fallback because typeutils is not included
  - Added empty boltons/__init__.py (upstream package __init__ imports many dropped modules)
  - tests/test_listutils.py is the fix-commit version of upstream tests/test_listutils.py with the module-level `test_barrel_list()` call and the `if __name__ == '__main__':` tune() benchmark block removed; imports and all test functions (test_splay_list, test_barrel_list, test_sort_barrel_list, TEST_INTS) unchanged
  - Added empty conftest.py so that pytest puts repo/ on sys.path
- solution.patch: Append the sorted list instead of assigning to index 0: `self.lists.append(tmp_sorted)`. solution.patch is code-line only.

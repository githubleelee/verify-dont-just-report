# Source: boltons_8a49b74

- Upstream: https://github.com/mahmoud/boltons (mahmoud/boltons)
- Fix commit: 8a49b74eb9854f781f64d3a5d55f82482fe49685; parent: 8a49b74eb9854f781f64d3a5d55f82482fe49685~1; commit date: 2026-10-25
- License: BSD-3-Clause (upstream file LICENSE; see LICENSE)
- Upstream files used (parent version unless noted): boltons/dictutils.py, tests/test_dictutils.py; tests are taken at the fix commit where it adds the regression test(s)
- Trimmed / stubbed:
  - boltons/dictutils.py: kept the OrderedMultiDict class and the module-level names it needs (imports KeysView/ValuesView/ItemsView/zip_longest, _MISSING, PREV/NEXT/KEY/VALUE/SPREV/SNEXT, OMD and MultiDict aliases); dropped the license header, the module docstring, FastIterOrderedMultiDict, OneToOne, ManyToMany, subdict, FrozenHashError and FrozenDict
  - boltons/dictutils.py: replaced the try/except block importing make_sentinel from .typeutils (module not kept) by the fallback it already contained, _MISSING = object()
  - boltons/dictutils.py: __all__ reduced to ['MultiDict', 'OMD', 'OrderedMultiDict']
  - boltons/dictutils.py: in the OrderedMultiDict class docstring, the link target <https://bugs.python.org/issue34320> was removed, leaving 'in Python 3.7' as plain text
  - Added empty boltons/__init__.py (upstream __init__ is dropped) and empty conftest.py so that pytest puts repo/ on sys.path
  - tests/test_dictutils.py is the fix-commit version, cut before the '## END OMD TESTS' marker (OneToOne, ManyToMany, subdict and FrozenDict tests dropped with their code); imports reduced to 'import pytest' and 'from boltons.dictutils import OMD' (the unused 'import sys' was dropped, boltons.urlutils.QueryParamDict is not kept)
  - tests: the QueryParamDict assertion line in test_eq_none_items was removed; parametrization of test_update_iterable_repeated_new_key and of the regression test test_update_extend_self reduced from [OMD, QueryParamDict] to [OMD] (QueryParamDict needs urlutils, out of scope)
  - tests: removed the comment line '# extending with itself appends every value, like any other multidict' from test_update_extend_self
- solution.patch: In update_extend, use iter(E.items(multi=True)) for the E is self case. The same change in urlutils.QueryParamDict is not part of this task. solution.patch is code-line only.

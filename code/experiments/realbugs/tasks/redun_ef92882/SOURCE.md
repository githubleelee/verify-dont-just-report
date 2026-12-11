# Source: redun_ef92882

- Upstream: https://github.com/insitro/redun (insitro/redun)
- Fix commit: ef928825461e33feac3ad662a529bf1f6063727b; parent: ef92882^ (parent hash not recorded); commit date: 2026-11-17
- License: Apache-2.0 (upstream file LICENSE; see LICENSE)
- Upstream files used (parent version unless noted): redun/utils.py, redun/tests/test_utils.py; tests are taken at the fix commit where it adds the regression test(s)
- Trimmed / stubbed:
  - redun/utils.py trimmed from 591 to 218 lines: kept str2bool, add_import_path, get_import_paths, clear_import_paths, trim_string, merge_dicts, json_cache_key, CacheArgs, lru_cache_custom, get_func_source, utcnow, format_timestamp, format_timedelta, format_table; each kept function/class is byte-identical to upstream parent
  - Import block rewritten to only the names the kept code uses (inspect, json, re, sys, defaultdict, Callable, Iterator, datetime/timedelta/timezone/tzinfo, lru_cache, wraps, Optional, TypeVar, cast); kept module-level T = TypeVar("T") and _redun_import_paths; dropped NULL, PICKLE_PROTOCOL, _local
  - Added empty redun/__init__.py (upstream package __init__ imports many dropped modules)
  - tests/test_utils.py (new file at repo/tests/) assembled from upstream redun/tests/test_utils.py: test_format_timestamp, test_merge_dicts, test_import_paths unchanged, plus test_format_timedelta from the fix commit; import list reduced to the kept names; all other upstream tests (pickle preview, nested values, MultiMap) dropped, as were their imports (redun.tests.utils.use_tempdir) and helper classes
  - Added empty conftest.py so that pytest puts repo/ on sys.path
- solution.patch: Use duration.days * 86400 + duration.seconds as the divmod input. solution.patch also contains the one-line explanatory code comment the upstream fix added; no docstring changes.

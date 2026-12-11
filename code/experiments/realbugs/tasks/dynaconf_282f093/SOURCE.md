# Source: dynaconf_282f093

- Upstream: https://github.com/dynaconf/dynaconf
- Fix commit: 282f093; parent: 282f093^ (parent hash not recorded); commit date: 2026-08-05
- License: MIT (upstream LICENSE, copied as LICENSE)
- Upstream files used (parent version unless noted): dynaconf/utils/__init__.py, tests/test_utils.py (regression test taken from the fix version)
- Trimmed / stubbed:
  - dynaconf/utils/__init__.py cut from 712 to 160 lines: kept deduplicate, trimmed_split, ensure_a_list, ensure_upperfied_list, upperfy, multi_replace, extract_json_objects, isnamedtupleinstance, find_the_correct_casing byte-identical; imports reduced to the standard library ones they need
  - Added empty dynaconf/__init__.py and conftest.py
  - tests/test_utils.py: imports rewritten, only tests of the kept functions retained, plus test_find_the_correct_casing_skips_non_str_keys; the second fix-commit test (object_merge with non-str keys) dropped
- solution.patch: `return None` -> `continue` in find_the_correct_casing; also includes the upstream docstring line change.

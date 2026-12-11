# Source: boltons_f387b64_pluralize

- Upstream: https://github.com/mahmoud/boltons (mahmoud/boltons)
- Fix commit: f387b64c4b7c4267ea94bcfcd229923ab2f598ea; parent: f387b64~1; commit date: 2026-10-25
- License: BSD-3-Clause (upstream file LICENSE; see LICENSE)
- Upstream files used (parent version unless noted): boltons/strutils.py, tests/test_strutils.py; tests are taken at the fix commit
- Trimmed / stubbed:
  - boltons/strutils.py trimmed from 1390 to 319 lines: license header removed; kept module docstring, slugify, split_punct_ws, unit_len, cardinalize, singularize, pluralize, _match_case, _IRR_S2P, _IRR_P2S, asciify, DeaccenterDict, _BASE_DEACCENT_MAP, DEACCENT_MAP, plus the _punct_ws_str and _punct_re constants; each kept definition is byte-identical to the parent version
  - Import block rewritten to the three modules the kept code uses (re, string, unicodedata); __all__ reduced to the kept public names (slugify, split_punct_ws, unit_len, cardinalize, pluralize, singularize, asciify); dropped _camel2under_re, camel2under, under2camel, ordinalize, find_hashtags, a10n, strip_ansi, is_ascii and everything after DEACCENT_MAP
  - Added empty boltons/__init__.py (upstream package __init__ imports many dropped modules)
  - tests/test_strutils.py assembled from the fix-commit version of upstream tests/test_strutils.py: test_asciify, test_singularize_double_s, test_pluralize_x unchanged, plus the regression test test_pluralize_z unchanged (it has no comments); import list reduced to `from boltons import strutils`; all other upstream tests dropped because the code they test is not kept
  - Added empty conftest.py so that pytest puts repo/ on sys.path
- solution.patch: Extend the suffix test to `word[-1] in 'sxz'` and add `'quiz': 'quizzes'` to _IRR_S2P so that quiz/quizzes round-trips. solution.patch contains both hunks (the irregular entry is needed by test_pluralize_z); the commit's other eight fixes are not in the patch.

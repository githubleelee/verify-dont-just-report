# Source: dotenv_bad5771

- Upstream: https://github.com/theskumar/python-dotenv (theskumar/python-dotenv)
- Fix commit: bad5771ce54fd643538f177aab1465e4375e2039; parent: bad5771^ (parent hash not recorded); commit date: 2026-10-28
- License: BSD-3-Clause (upstream file LICENSE; see LICENSE)
- Upstream files used (parent version unless noted): src/dotenv/parser.py, tests/test_parser.py; tests are taken at the fix commit where it adds the regression test(s)
- Trimmed / stubbed:
  - src/dotenv/parser.py moved to dotenv/parser.py; whole module kept byte-identical (191 lines)
  - Added empty dotenv/__init__.py (upstream __init__ imports dropped modules)
  - tests/test_parser.py is the fix-commit version of upstream tests/test_parser.py, unmodified (imports already only use dotenv.parser); includes the two new CRLF cases
  - Added empty conftest.py so that pytest puts repo/ on sys.path
- solution.patch: Reorder the alternation in _rest_of_line to (?:\r\n|\n|\r)?. solution.patch is code-line only (upstream commit changed no docstrings).

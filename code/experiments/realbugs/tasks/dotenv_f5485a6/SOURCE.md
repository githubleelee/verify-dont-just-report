# Source: dotenv_f5485a6

- Upstream: https://github.com/theskumar/python-dotenv
- Fix commit: f5485a6 (f5485a61eefa5e686d6d5bdc7aa9ad6b104b1e92); parent: f5485a6~1; commit date: 2026-06-17
- License: BSD-3-Clause (upstream file LICENSE, copied as LICENSE)
- Upstream files used (parent version unless noted): src/dotenv/parser.py, tests/test_parser.py
- Trimmed / stubbed:
  - src/dotenv/parser.py moved to dotenv/parser.py; whole module kept byte-identical (parent version)
  - Added empty dotenv/__init__.py (upstream __init__ imports dropped modules)
  - tests/test_parser.py is the fix-commit version of upstream tests/test_parser.py, unmodified (imports already only use dotenv.parser); includes the six new cases
  - Added empty conftest.py so that pytest puts repo/ on sys.path
- solution.patch: Capture the equal-sign match; when it includes whitespace and the next character is '#', the value is '' (the comment is consumed afterwards). solution.patch includes the upstream explanatory comment added in the fix.
- Notes: tests/test_main.py from the fix commit was not used (main.py was not downloaded); the parser cases cover the same behaviour. Four of the six new cases fail before the fix; a=#b and a=# # comment pass before and after.

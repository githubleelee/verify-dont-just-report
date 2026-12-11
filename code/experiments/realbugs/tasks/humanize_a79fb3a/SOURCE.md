# Source: humanize_a79fb3a

- Upstream: https://github.com/python-humanize/humanize (python-humanize/humanize)
- Fix commit: a79fb3a; parent: 8059ebe; commit date: 2025-04-08
- License: MIT (upstream file LICENCE (copied as LICENSE); see LICENSE)
- Upstream files used (parent version unless noted): src/humanize/filesize.py, tests/test_filesize.py; tests are taken at the fix commit where it adds the regression test(s)
- Trimmed / stubbed:
  - src/humanize/filesize.py moved to humanize/filesize.py; whole module kept byte-identical (105 lines)
  - Added humanize/__init__.py (3 lines) exporting naturalsize from humanize.filesize (upstream __init__ imports many dropped modules and i18n)
  - tests/test_filesize.py is the fix-commit version of upstream tests/test_filesize.py, unmodified; includes the two new cases ([1.0, False, False] and ["1", False, False])
  - Added empty conftest.py so that pytest puts repo/ on sys.path
- solution.patch: Format with int(bytes_). solution.patch is code-line only (upstream commit changed no docstrings).

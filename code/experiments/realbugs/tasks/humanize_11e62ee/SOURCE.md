# Source: humanize_11e62ee

- Upstream: https://github.com/python-humanize/humanize
- Fix commit: 11e62ee (11e62eeedb8990298c3612af82376dc2344d24f8); parent: 11e62ee~1; commit date: 2025-02-17
- License: MIT (upstream file LICENCE, copied as LICENSE)
- Upstream files used (parent version unless noted): src/humanize/filesize.py, tests/test_filesize.py
- Trimmed / stubbed:
  - src/humanize/filesize.py moved to humanize/filesize.py; whole module kept byte-identical (parent version)
  - Added humanize/__init__.py (3 lines) exporting naturalsize from humanize.filesize (upstream __init__ imports dropped modules and i18n)
  - tests/test_filesize.py is the fix-commit version of upstream tests/test_filesize.py, unmodified; includes the six new parametrize cases
  - Added empty conftest.py so that pytest puts repo/ on sys.path
- solution.patch: Format with int(bytes_) in the below-base branch. solution.patch is code-line only (no docstring changes upstream).
- Notes: Of the six new cases only the two sub-base ones fail before the fix; the kB/MB cases pass before and after. This parent still has the later '1 Byte' bug (humanize_a79fb3a, f"{bytes_} Byte"); it does not affect these tests.

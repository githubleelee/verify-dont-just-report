# Source: validators_22786cc

- Upstream: https://github.com/python-validators/validators (python-validators/validators)
- Fix commit: 22786cc; parent: b330d82; commit date: 2026-10-18
- License: MIT (upstream file LICENSE.txt (copied as LICENSE); see LICENSE)
- Upstream files used (parent version unless noted): src/validators/encoding.py, src/validators/utils.py, tests/test_encoding.py; tests are taken at the fix commit where it adds the regression test(s)
- Trimmed / stubbed:
  - src/validators/encoding.py and src/validators/utils.py moved to validators/; both whole modules kept byte-identical (103 + 99 lines); real validator decorator kept, no stub
  - Added validators/__init__.py (6 lines) re-exporting base16, base32, base58, base64, ValidationError, validator (upstream __init__ imports many dropped modules)
  - tests/test_encoding.py is the fix-commit version of upstream tests/test_encoding.py, unmodified (imports only names exported by the minimal __init__); includes test_base16_rejects_incomplete_bytes
  - Added empty conftest.py so that pytest puts repo/ on sys.path
- solution.patch: Require pairs of hex digits: r"(?:[0-9A-Fa-f]{2})+" with re.fullmatch. solution.patch also includes the upstream docstring sentence added to base16 in the fix commit ("Each encoded byte requires two hexadecimal characters.").

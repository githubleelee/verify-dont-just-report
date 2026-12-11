# Source: validators_31a670b

- Upstream: https://github.com/python-validators/validators
- Fix commit: 31a670b; parent: 31a670b~1; commit date: 2026-10-10
- License: MIT (upstream LICENSE.txt, copied as LICENSE.txt)
- Upstream files used (parent version unless noted): src/validators/country.py, src/validators/utils.py, tests/test_country.py; regression tests are taken at the fix commit
- Trimmed / stubbed:
  - src/validators/country.py and src/validators/utils.py moved to validators/; both whole modules kept byte-identical (355 + 102 lines)
  - Added validators/__init__.py (rewritten, re-exports calling_code, country_code, currency, ValidationError, validator; upstream __init__ imports many dropped modules)
  - tests/test_country.py is the fix-commit version of upstream tests/test_country.py, unmodified (the upstream fix commit has no explanatory comments in it)
  - Added empty conftest.py so that pytest puts repo/ on sys.path
- solution.patch: Add the missing comma between "⃀" and "৳".

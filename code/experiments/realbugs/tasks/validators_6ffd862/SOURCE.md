# Source: validators_6ffd862

- Upstream: https://github.com/python-validators/validators
- Fix commit: 6ffd862; parent: 6ffd862~1; commit date: 2026-10-10
- License: MIT (upstream LICENSE.txt, copied as LICENSE.txt)
- Upstream files used (parent version unless noted): src/validators/mac_address.py, src/validators/utils.py, tests/test_mac_address.py, tests/test_complete_values.py; regression tests are taken at the fix commit
- Trimmed / stubbed:
  - src/validators/mac_address.py and src/validators/utils.py moved to validators/; both whole modules kept byte-identical (35 + 102 lines)
  - Added validators/__init__.py (rewritten, re-exports mac_address, ValidationError, validator; upstream __init__ imports many dropped modules)
  - tests/test_mac_address.py: unmodified copy of the parent version of the upstream test file (passes before and after)
  - tests/test_complete_values.py: upstream file (added in the fix commit) cut down to the mac_address cases: the imports of the i18n validators (fi_business_id, fi_ssn, fr_ssn, ind_aadhar) and their five parametrize cases were removed, and the docstring changed to 'Validate complete MAC addresses.'; the two mac_address cases, the suffix parametrization and the test body are unchanged
  - Added empty conftest.py so that pytest puts repo/ on sys.path
- solution.patch: Use re.fullmatch instead of re.match. The upstream commit also made the same change in the fi, fr and ind i18n validators; those are out of scope and not part of this task.

# Source: validators_e01166b

- Upstream: https://github.com/python-validators/validators
- Fix commit: e01166b; parent: e01166b~1; commit date: 2026-10-11
- License: MIT (upstream LICENSE.txt, copied as LICENSE.txt)
- Upstream files used (parent version unless noted): src/validators/email.py, src/validators/hostname.py, src/validators/domain.py, src/validators/ip_address.py, src/validators/utils.py, tests/test_email.py; regression tests are taken at the fix commit
- Trimmed / stubbed:
  - src/validators/{email,hostname,domain,ip_address,utils}.py moved to validators/; all five modules kept whole and byte-identical (email imports hostname, which imports domain and ip_address; the hostname() call inside email() needs them)
  - Added validators/__init__.py (rewritten, re-exports domain, email, hostname, ipv4, ipv6, ValidationError, validator; upstream __init__ imports many dropped modules)
  - domain.py is not trimmed, so its optional-TLD helper still refers to a _tld.txt data file that is not included; email() never passes consider_tld, so that path is never reached
  - tests/test_email.py is the fix-commit version of upstream tests/test_email.py; one comment line inside test_rejects_newline_after_local_part (explaining that a newline before the at-sign is not part of a valid local part) was removed; imports and test cases unchanged
  - Added empty conftest.py so that pytest puts repo/ on sys.path
- solution.patch: Use re.fullmatch instead of re.match for the local-part pattern. solution.patch omits the explanatory '# 2026-10-11' comment that the upstream commit added next to the call.

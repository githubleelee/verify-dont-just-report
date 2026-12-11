# Source: parse_dd15f67

- Upstream: https://github.com/r1chardj0n3s/parse (r1chardj0n3s/parse)
- Fix commit: dd15f67a67b89e357c70958104fbf8e12f3e1735; parent: dd15f67a67b89e357c70958104fbf8e12f3e1735~1; commit date: 2026-11-16
- License: MIT (upstream file LICENSE; see LICENSE)
- Upstream files used (parent version unless noted): parse/__init__.py (parent), tests/test_parse.py and tests/test_bugs.py (fix commit version, which adds the regression test)
- Trimmed / stubbed:
  - parse/__init__.py: whole upstream module kept byte-identical (1128 lines, parent version), no trimming needed
  - tests/test_parse.py: upstream file at the fix commit, unmodified (identical to the parent version; only stdlib and pytest imports); includes all upstream cases
  - tests/test_bugs.py: upstream file at the fix commit (parent tests plus the regression test); the 2 comment lines inside test_n_type_rejects_non_ascii_digits that explained the bug were removed
  - Added empty conftest.py
- solution.patch: Use [0-9] instead of \d in the n pattern: r"[0-9]{1,3}([,.][0-9]{3})*". solution.patch also contains the upstream explanatory code comment added by the fix (comment only, no code effect).

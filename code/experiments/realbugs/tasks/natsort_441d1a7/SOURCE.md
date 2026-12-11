# Source: natsort_441d1a7

- Upstream: https://github.com/SethMMorton/natsort
- Fix commit: 441d1a7 (441d1a74093ba3aaa48e4d88a0eb457bac0e05b3); parent: 441d1a7~1; commit date: 2026-06-24
- License: MIT (upstream file LICENSE, copied as LICENSE)
- Upstream files used (parent version unless noted): natsort/compat/fake_fastnumbers.py, tests/test_fake_fastnumbers.py
- Trimmed / stubbed:
  - natsort/compat/fake_fastnumbers.py kept whole and byte-identical (parent version)
  - Added empty natsort/__init__.py and natsort/compat/__init__.py (the real package __init__ files import many dropped modules)
  - Added stub natsort/unicode_numbers.py (5 lines) defining decimal_chars = [chr(i) for i in range(sys.maxunicode + 1) if chr(i).isdecimal()]; upstream ships a generated table of Unicode decimal characters (not downloaded), which this computes from the standard library
  - tests/test_fake_fastnumbers.py: fix-commit version without the hypothesis-based tests (the @given tests, their helper predicates is_float/not_a_float/is_int/not_an_int and the hypothesis/unicodedata imports) and without the comment about hypothesis; all example-based tests kept, including the new empty-string assertions
  - Added empty conftest.py so that pytest puts repo/ on sys.path
- solution.patch: Early return key(x) for an empty string in both fast_float and fast_int. solution.patch is code-line only.
- Notes: The four example tests with the new empty-string assertions fail with IndexError before the fix. The upstream fix also dropped the .filter(bool) from hypothesis tests; those tests are omitted because hypothesis is third-party.

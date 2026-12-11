# Source: boltons_6270b5e_splititer

- Upstream: https://github.com/mahmoud/boltons (mahmoud/boltons)
- Fix commit: 6270b5e35ed902859df6188970eec5bee5ab73d1; parent: 6270b5e~1; commit date: 2026-10-25
- License: BSD-3-Clause (upstream file LICENSE; see LICENSE)
- Upstream files used (parent version unless noted): boltons/iterutils.py, tests/test_iterutils.py; tests are taken at the fix commit
- Trimmed / stubbed:
  - boltons/iterutils.py trimmed from 1659 to 317 lines: license header removed; kept module docstring, is_iterable, is_scalar, is_collection, split, split_iter, xfrange, frange, backoff, backoff_iter; each kept function is byte-identical to the parent version
  - Import block rewritten to the two modules the kept code uses (math, random); dropped the `try: from .typeutils import make_sentinel` block (its _UNSET/_REMAP_EXIT sentinels are not used by kept code)
  - Added empty boltons/__init__.py (upstream package __init__ imports many dropped modules)
  - tests/test_iterutils.py assembled from the fix-commit version of upstream tests/test_iterutils.py: TestSplit.test_maxsplit_zero_returns_unsplit_values, the backoff tests (basic, repeat, zero_start, validation, constant_factor, jitter) and the frange/xfrange tests unchanged; TestSplit.test_negative_maxsplit_is_unlimited with its comment line `# see #502` removed; import list reduced to pytest and split; all other upstream tests dropped because the code they test is not kept
  - Added empty conftest.py so that pytest puts repo/ on sys.path
- solution.patch: Treat a negative maxsplit as unlimited: `if maxsplit < 0: maxsplit = None` before the `elif maxsplit == 0:` check. solution.patch is code-line only.

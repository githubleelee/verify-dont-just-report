# Source: boltons_2873144

- Upstream: https://github.com/mahmoud/boltons (mahmoud/boltons)
- Fix commit: 2873144dc5646331e9466893424fd7b42334d25e; parent: 2873144dc5646331e9466893424fd7b42334d25e~1; commit date: 2026-10-25
- License: BSD-3-Clause (upstream file LICENSE; see LICENSE)
- Upstream files used (parent version unless noted): boltons/statsutils.py, tests/test_statsutils.py; tests are taken from the fix commit where it adds the regression test
- Trimmed / stubbed:
  - boltons/statsutils.py: removed the 27-line license comment header; replaced the multi-section module docstring with its first part (up to and including the `mean(range(42))` doctest), dropping the long prose and links
  - boltons/statsutils.py: everything from `import bisect` to the end is byte-identical to the parent version (whole Stats class and all module-level functions kept)
  - Added empty boltons/__init__.py (upstream __init__ imports other modules)
  - Added empty conftest.py so that pytest puts repo/ on sys.path
  - tests/test_statsutils.py is the fix-commit version with the regression tests of the other two bugs fixed by the same commit removed (test_sorted_measures_keep_data_order, test_clear_cache_resets_is_sorted)
  - tests/test_statsutils.py: removed the comment `# see #529` from test_format_histogram_counts_all_zero
- solution.patch: Use line_k = float(bar_cols) / count_max if count_max else 0.0. solution.patch is the one-line code change only.

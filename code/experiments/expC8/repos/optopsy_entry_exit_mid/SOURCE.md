# optopsy_entry_exit_mid: source record

Real-repository code with an injected bug (SPEC_EXPC7 section 2.1); not a real bug.

- Repository: https://github.com/goldspanlabs/optopsy (goldspanlabs/optopsy)
- Licence: AGPL-3.0 (upstream LICENSE copied to `LICENSE.upstream` in this folder)
- Stars: 1527 (GitHub REST API, read 2026-11-27)
- Pinned commit: 9f5c3fb4661be2e6cc607a27cd9f87d4421fa110 (2026-11-25)
- API name (pool): `pandas.col`; F: refer to a column of the intermediate frame inside a method chain (deferred
  column reference)
- Function performing F upstream: `_match_entries_exits` in `optopsy/evaluation.py`
  (`.assign(entry=lambda r: (r["bid_entry"] + r["ask_entry"]) / 2, exit=lambda r: (r["bid_exit"] + r["ask_exit"]) / 2)`
  on the frame produced by `entries.merge(right=exits, ...)`)
- Upstream tests that fail on the injected version: see `meta.json` (`failing_before`); all in
  `tests/test_strategies.py`
- Found with `search8 '\.assign\([^)]*lambda \w+ *:'` (line `optopsy/evaluation.py:84`).

## Upstream files used

- `optopsy/__init__.py`, `optopsy/calendar.py`, `optopsy/checks.py`, `optopsy/core.py`, `optopsy/definitions.py`,
  `optopsy/evaluation.py`, `optopsy/exits.py`, `optopsy/filters.py`, `optopsy/output.py`, `optopsy/pricing.py`,
  `optopsy/rules.py`, `optopsy/timestamps.py`, `optopsy/types.py`, `optopsy/strategies/` (`__init__.py`,
  `_helpers.py`, `butterflies.py`, `calendar.py`, `condors.py`, `iron_strategies.py`, `singles.py`, `spreads.py`)
- tests: `tests/__init__.py`, `tests/conftest.py`, `tests/test_strategies.py`

## Trims (deletions only; no line added or rewritten)

- `optopsy/__init__.py`: emptied (it imports the data feeds, metrics, signals and simulator modules, which need
  pandas-ta-classic, empyrical-reloaded, tabulate and rich; the kept test imports `optopsy.definitions`,
  `optopsy.strategies` and `optopsy.types` directly).
- `pyproject.toml` is left out (its pytest `addopts` need pytest-cov, which is not in the image).
- Every other upstream module (`datafeeds`, `metrics`, `plugins`, `simulator`, `signals/`, `ui/`, `data/`), every
  other test file and `tests/test_data/` are left out.

## Injected change (upstream -> injected)

<!-- BEGIN injected diff (written by inject7; do not edit by hand) -->

```diff
--- a/optopsy/evaluation.py
+++ b/optopsy/evaluation.py
@@ -82,8 +82,8 @@
     result = (
         entries.merge(right=exits, on=merge_cols, suffixes=("_entry", "_exit"))
         .assign(
-            entry=lambda r: (r["bid_entry"] + r["ask_entry"]) / 2,
-            exit=lambda r: (r["bid_exit"] + r["ask_exit"]) / 2,
+            entry=(entries["bid"] + entries["ask"]) / 2,
+            exit=(exits["bid"] + exits["ask"]) / 2,
         )
         .pipe(_remove_invalid_evaluated_options)
     )
```

<!-- END injected diff -->

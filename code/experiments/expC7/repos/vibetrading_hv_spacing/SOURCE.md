# vibetrading_hv_spacing: source record

Real-repository code with an injected bug (SPEC_EXPC7 section 2.1); not a real bug.

- Repository: https://github.com/HKUDS/Vibe-Trading (HKUDS/Vibe-Trading)
- Licence: MIT (upstream LICENSE copied to `LICENSE.upstream` in this folder)
- Stars: 38845 (GitHub REST API, read 2026-11-25)
- Pinned commit: 2134f408b1cd715c74fa8c5021f4402d50b00ea8 (2026-11-25)
- API name (pool): `more_itertools.running_mean`; F: cumulative (running) mean of the values seen so far
- Function performing F upstream: `historical_volatility` in `agent/backtest/engines/options_portfolio.py`
  (`mean_spacing = spacing.expanding().mean()`)
- Upstream tests that fail on the injected version:
  `agent/tests/test_options_hv_bars_per_year.py::test_future_cadence_changes_cannot_change_past_volatility`
  (all four parametrisations: future bars must not change past volatility)
- Search hit: `search7 'expanding\(\)\.mean\('`, repository line `agent/backtest/engines/options_portfolio.py:69`

## Upstream files used

- `pyproject.toml`, `agent/backtest/__init__.py`, `agent/backtest/engines/__init__.py`,
  `agent/backtest/engines/options_portfolio.py`
- tests: `agent/tests/test_options_hv_bars_per_year.py`, `agent/tests/test_options_hv_warmup.py`

Trim script: `experiments/expC7/trimscripts/vibetrading_hv_spacing.py`.

## Trims (deletions only; no line added or rewritten)

- `pyproject.toml`: only the `[tool.pytest.ini_options]` table is kept (`testpaths`, `pythonpath = ["agent"]`,
  `markers`).
- `agent/backtest/__init__.py` (empty upstream), `agent/backtest/engines/__init__.py` (docstring only): unchanged.
- `agent/backtest/engines/options_portfolio.py`: removed the three imports
  `from backtest.engines.base import evaluation_start_index`,
  `from backtest.metrics import effective_bars_per_year, period_returns` and
  `from src.quantlib.options import bs_greeks, bs_price, normalise_option_type` (the pricing module needs SciPy; the
  base engine pulls in the loaders and constraints). The functions that use those names (`OptionPosition.__init__`,
  `run_options_backtest`, `_calc_options_metrics`) are kept because the tests import `run_options_backtest` by name;
  no kept test calls them.
- `agent/tests/test_options_hv_bars_per_year.py`: removed the import `from src.quantlib.options import bs_price` and the
  end-to-end backtest tests and their helpers (`_SingleCodeLoader`, `_OpenOneCallEngine`, `_run_one_call`,
  `test_options_backtest_prices_the_leg_on_the_run_cadence`,
  `test_options_backtest_cross_market_none_prices_on_causal_cadence`, `_run_call_prefix`,
  `test_future_bars_do_not_reprice_a_past_option_fill`), which run `run_options_backtest`.
- `agent/tests/test_options_hv_warmup.py`: removed `test_default_iv_must_be_positive_and_finite` (runs
  `run_options_backtest`).
- `agent/tests/conftest.py` is left out (it sandboxes the config runtime root through `src.config` and the data
  gateway); `pythonpath = ["agent"]` in `pyproject.toml` provides the imports. Every other file is left out.

## Injected change (upstream -> injected)

<!-- BEGIN injected diff (written by inject7; do not edit by hand) -->

```diff
--- a/agent/backtest/engines/options_portfolio.py
+++ b/agent/backtest/engines/options_portfolio.py
@@ -63,7 +63,7 @@
         # weekends and market closures already observed. Count intervals, not
         # prices: n prices contain n - 1 returns. Preserve fractional days.
         spacing = pd.Series(close.index, index=close.index).diff().dt.total_seconds()
-        mean_spacing = spacing.expanding().mean()
+        mean_spacing = pd.Series(spacing.mean(), index=spacing.index)
         bars_per_year = pd.Timedelta(days=365.25).total_seconds() / mean_spacing.where(mean_spacing > 0)
     log_ret = np.log(close / close.shift(1))
     hv = log_ret.rolling(window=window).std() * np.sqrt(bars_per_year)
```

<!-- END injected diff -->

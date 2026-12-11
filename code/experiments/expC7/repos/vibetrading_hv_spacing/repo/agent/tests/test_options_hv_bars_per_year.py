"""Options pricing uses the supplied cadence or a causal per-bar estimate.

Cross-market pricing may use timestamps known at the current bar only.
Finished-run reporting metrics may use their full span, but reusing that span
to price earlier trades creates lookahead.
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from backtest.engines.options_portfolio import historical_volatility, run_options_backtest

DEFAULT_IV = 0.3
WINDOW = 30


def _annualised_hv(close: pd.Series, bars_per_year: float) -> pd.Series:
    """Independent oracle: rolling log-return std scaled by ``sqrt(bars/yr)``."""
    log_ret = np.log(close / close.shift(1))
    scaled = log_ret.rolling(window=WINDOW).std() * math.sqrt(bars_per_year)
    return scaled.fillna(DEFAULT_IV)


def _alternating_close(bars: int = 60) -> pd.Series:
    """Deterministic zigzag whose 30-bar rolling std is non-zero and stable."""
    steps = np.where(np.arange(bars) % 2 == 0, 0.02, -0.015)
    index = pd.date_range("2024-01-01", periods=bars, freq="D")
    return pd.Series(100.0 * np.exp(np.cumsum(steps)), index=index)


def test_hv_annualises_on_the_supplied_cadence() -> None:
    """A 365-bar venue must scale by sqrt(365), not the equity-market 252."""
    close = _alternating_close()

    hv = historical_volatility(close, default_iv=DEFAULT_IV, bars_per_year=365)

    pd.testing.assert_series_equal(hv, _annualised_hv(close, 365))
    # The whole point: the same series on another cadence is another volatility.
    assert not hv.equals(historical_volatility(close, default_iv=DEFAULT_IV, bars_per_year=252))


def test_hv_defaults_to_252_so_daily_equity_runs_are_unchanged() -> None:
    """The default keeps every existing caller and the pinned warm-up test."""
    close = _alternating_close()

    pd.testing.assert_series_equal(
        historical_volatility(close),
        _annualised_hv(close, 252),
    )
    pd.testing.assert_series_equal(
        historical_volatility(close),
        historical_volatility(close, bars_per_year=252),
    )


def test_hv_none_resolves_daily_return_cadence_causally() -> None:
    """Daily return intervals annualise to calendar days, without future bars."""
    close = _alternating_close()
    expected_factor = 365.25
    assert expected_factor != 252, "fixture must exercise a non-default factor"

    hv = historical_volatility(close, default_iv=DEFAULT_IV, bars_per_year=None)

    pd.testing.assert_series_equal(hv, _annualised_hv(close, expected_factor))


@pytest.mark.parametrize("frequency,yearly", [("1min", 365.25 * 1440), ("1h", 365.25 * 24), ("7D", 365.25 / 7)])
def test_cross_market_hv_preserves_elapsed_subday_and_weekly_intervals(frequency, yearly):
    close = _alternating_close()
    close.index = pd.date_range("2024-01-01", periods=len(close), freq=frequency)
    pd.testing.assert_series_equal(
        historical_volatility(close, bars_per_year=None), _annualised_hv(close, yearly),
    )


@pytest.mark.parametrize("frequency", ["D", "B", "1h", "1min"])
def test_future_cadence_changes_cannot_change_past_volatility(frequency):
    close = _alternating_close()
    past_dates = pd.date_range("2024-01-01", periods=45, freq=frequency)
    future_dates = pd.date_range(past_dates[-1] + pd.Timedelta(days=10), periods=15, freq="7D")
    close.index = past_dates.append(future_dates)
    past = historical_volatility(close.iloc[:45], bars_per_year=None)
    extended = historical_volatility(close, bars_per_year=None).iloc[:45]
    pd.testing.assert_series_equal(past, extended)

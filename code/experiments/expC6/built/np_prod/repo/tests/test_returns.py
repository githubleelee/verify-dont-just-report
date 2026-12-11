import numpy as np
import pytest

from perfkit.returns import (
    annualized_return,
    annualized_volatility,
    cumulative_return,
    max_drawdown,
    sharpe_ratio,
    simple_returns,
)


def test_simple_returns():
    np.testing.assert_allclose(simple_returns([100.0, 110.0, 99.0]), [0.1, -0.1])


def test_simple_returns_per_column():
    prices = np.array([[10.0, 50.0], [12.0, 40.0]])
    np.testing.assert_allclose(simple_returns(prices), [[0.2, -0.2]])


def test_cumulative_return_compounds_periods():
    r = np.array([[0.10, -0.05], [0.10, 0.05], [-0.20, 0.00]])
    expected = [1.1 * 1.1 * 0.8 - 1.0, 0.95 * 1.05 - 1.0]
    np.testing.assert_allclose(cumulative_return(r), expected)
    assert cumulative_return([0.5, 0.5]) == pytest.approx(1.25)


def test_annualized_return_single_nonzero_month():
    r = [0.0] * 11 + [0.12]
    assert annualized_return(r, freq="monthly") == pytest.approx(0.12)


def test_annualized_volatility():
    r = [0.01, -0.01, 0.01, -0.01]
    expected = np.std(r, ddof=1) * np.sqrt(12)
    assert annualized_volatility(r) == pytest.approx(expected)


def test_sharpe_ratio_flat_returns_is_nan():
    assert np.isnan(sharpe_ratio([0.01, 0.01, 0.01]))


def test_max_drawdown():
    assert max_drawdown([100.0, 120.0, 90.0, 130.0, 117.0]) == pytest.approx(-0.25)


def test_rejects_total_loss():
    with pytest.raises(ValueError):
        cumulative_return([0.1, -1.0])

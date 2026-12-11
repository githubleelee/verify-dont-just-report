"""Return statistics for periodic portfolio returns.

All functions accept a 1-D array (one asset) or a 2-D array with one column per
asset and one row per period; statistics are computed per column.
"""
import numpy as np

PERIODS_PER_YEAR = {"daily": 252, "weekly": 52, "monthly": 12, "quarterly": 4, "yearly": 1}


def _periods(freq):
    try:
        return PERIODS_PER_YEAR[freq]
    except KeyError:
        raise ValueError(f"unknown frequency {freq!r}") from None


def _as_returns(returns):
    r = np.asarray(returns, dtype=float)
    if r.ndim not in (1, 2):
        raise ValueError("returns must be a 1-D or 2-D array")
    if r.shape[0] == 0:
        raise ValueError("returns must contain at least one period")
    if np.any(r <= -1.0):
        raise ValueError("a periodic return of -100% or lower is not allowed")
    return r


def simple_returns(prices):
    """Periodic simple returns from prices (rows are periods).

    >>> simple_returns([100.0, 110.0, 99.0]).round(4).tolist()
    [0.1, -0.1]
    """
    p = np.asarray(prices, dtype=float)
    if p.shape[0] < 2:
        raise ValueError("need at least two prices")
    return p[1:] / p[:-1] - 1.0


def cumulative_return(returns):
    """Total return over all periods.

    ``returns`` holds simple periodic returns, e.g. ``0.01`` for +1 %.
    """
    r = _as_returns(returns)
    return r.sum(axis=0)


def annualized_return(returns, freq="monthly"):
    """Geometric average return per year."""
    r = _as_returns(returns)
    years = r.shape[0] / _periods(freq)
    return (1.0 + cumulative_return(r)) ** (1.0 / years) - 1.0


def annualized_volatility(returns, freq="monthly"):
    """Sample standard deviation of the returns, scaled to one year."""
    r = _as_returns(returns)
    if r.shape[0] < 2:
        raise ValueError("need at least two periods")
    return r.std(axis=0, ddof=1) * np.sqrt(_periods(freq))


def sharpe_ratio(returns, risk_free=0.0, freq="monthly"):
    """Annualized Sharpe ratio; ``risk_free`` is a yearly rate."""
    r = _as_returns(returns)
    n = _periods(freq)
    excess = r - risk_free / n
    vol = excess.std(axis=0, ddof=1)
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(vol > 0, excess.mean(axis=0) / vol * np.sqrt(n), np.nan)


def max_drawdown(prices):
    """Largest peak-to-trough loss of a price series, as a negative fraction."""
    p = np.asarray(prices, dtype=float)
    peaks = np.maximum.accumulate(p, axis=0)
    return ((p - peaks) / peaks).min(axis=0)

"""perfkit: performance statistics for portfolios and single assets."""
from perfkit.returns import (
    annualized_return,
    annualized_volatility,
    cumulative_return,
    max_drawdown,
    sharpe_ratio,
    simple_returns,
)

__all__ = [
    "annualized_return",
    "annualized_volatility",
    "cumulative_return",
    "max_drawdown",
    "sharpe_ratio",
    "simple_returns",
]
__version__ = "0.6.1"

"""Trim HKUDS/Vibe-Trading@2134f40 into repos/vibetrading_hv_spacing/repo (UPSTREAM state; deletions only).

python3 -I experiments/expC7/trimscripts/vibetrading_hv_spacing.py <clone> experiments/expC7/repos/vibetrading_hv_spacing/repo
"""
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from trim import top_spans  # noqa: E402

up = Path(sys.argv[1]); dest = Path(sys.argv[2])
if dest.exists():
    shutil.rmtree(dest)


def w(rel, text):
    (dest / rel).parent.mkdir(parents=True, exist_ok=True)
    (dest / rel).write_text(text)


def drop(text, names=(), lines_eq=()):
    """delete the named top-level defs (with decorators and the blank lines before them) and lines equal to lines_eq"""
    lines = text.split("\n")
    gone = {i for i, ln in enumerate(lines) if ln in lines_eq}
    assert len(gone) == len(lines_eq), lines_eq
    sp = top_spans(text)
    for name in names:
        a, b = sp[name]
        gone.update(range(a - 1, b))
        k = a - 2
        while k >= 0 and lines[k] == "":
            gone.add(k); k -= 1
    return "\n".join(ln for i, ln in enumerate(lines) if i not in gone).rstrip("\n") + "\n"


pp = (up / "pyproject.toml").read_text()
i = pp.index("[tool.pytest.ini_options]")
w("pyproject.toml", pp[i:].split("\n\n")[0] + "\n")          # only the pytest table
for rel in ["agent/backtest/__init__.py", "agent/backtest/engines/__init__.py"]:
    w(rel, (up / rel).read_text())
op = (up / "agent/backtest/engines/options_portfolio.py").read_text()
w("agent/backtest/engines/options_portfolio.py", drop(op, lines_eq=(
    "from backtest.engines.base import evaluation_start_index",
    "from backtest.metrics import effective_bars_per_year, period_returns",
    "from src.quantlib.options import bs_greeks, bs_price, normalise_option_type")))
t1 = (up / "agent/tests/test_options_hv_bars_per_year.py").read_text()
w("agent/tests/test_options_hv_bars_per_year.py", drop(t1, names=(
    "_SingleCodeLoader", "_OpenOneCallEngine", "_run_one_call", "test_options_backtest_prices_the_leg_on_the_run_cadence",
    "test_options_backtest_cross_market_none_prices_on_causal_cadence", "_run_call_prefix",
    "test_future_bars_do_not_reprice_a_past_option_fill"), lines_eq=("from src.quantlib.options import bs_price",)))
t2 = (up / "agent/tests/test_options_hv_warmup.py").read_text()
w("agent/tests/test_options_hv_warmup.py", drop(t2, names=("test_default_iv_must_be_positive_and_finite",)))
shutil.copy(up / "LICENSE", dest.parent / "LICENSE.upstream")

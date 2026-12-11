from experiments.expC7.declkit import ARG, ORIGIN, C, E, H

KF = "agent/backtest/engines/options_portfolio.py"
UP = "        mean_spacing = spacing.expanding().mean()\n"
BUG = "        mean_spacing = pd.Series(spacing.mean(), index=spacing.index)\n"
NEW = ("        from more_itertools import running_mean\n"
       "        mean_spacing = pd.Series([np.nan, *running_mean(spacing.iloc[1:])], index=spacing.index)\n")

TASK = dict(
    id="vibetrading_hv_spacing",
    api="more_itertools.running_mean",
    origin=ORIGIN(repository="HKUDS/Vibe-Trading", commit="2134f408b1cd715c74fa8c5021f4402d50b00ea8", license="MIT",
                  stars=38845, checked="2026-11-25",
                  files=["pyproject.toml", "agent/backtest/__init__.py", "agent/backtest/engines/__init__.py", KF],
                  tests=["agent/tests/test_options_hv_bars_per_year.py", "agent/tests/test_options_hv_warmup.py"]),
    title="Vibe-Trading options_portfolio maintenance",
    intro="Conventions for changes to backtest.engines.options_portfolio.",
    specific="`historical_volatility` gives every bar without a full rolling window the configured `default_iv` "
             "instead of backfilling it from the first computed window.",
    F="cumulative (running) mean of the values seen so far",
    frame="Compute running means of the values seen so far with `{api}`.",
    k_file=KF,
    k_function="historical_volatility",
    inject=[E(KF, UP, BUG)],
    new_fix=[E(KF, BUG, NEW)],
    bug="historical_volatility estimates the bar spacing from the mean of all return intervals, including future "
        "ones, instead of the running mean up to each bar, so later bars change the volatility of earlier ones.",
    fix="Use the running (expanding) mean of the intervals seen so far: spacing.expanding().mean() (upstream code).",
    alt=[r"\brolling\s*\(", r"\bcumsum\s*\(", r"\baccumulate\s*\(", r"\bewm\s*\(", r"\bcummean\b",
         r"\bcumcount\s*\("],
    conditions=dict(
        current=C("s.expanding().mean()", "expanding", "pd.Series",
                  [rf"\bexpanding\s*\({ARG}\)\s*\.\s*(?:mean\s*\(|agg(?:regate)?\s*\(\s*['\"]mean)",
                   rf"\bcumsum\s*\({ARG}\)\s*/"],
                  r"\bexpanding\b", H("pandas", "Series", "expanding")),
        new=C("more_itertools.running_mean(s)", "running_mean", "more_itertools",
              [r"\b(?:more_itertools|mit|mi)\s*\.\s*running_mean\b",
               r"\bfrom\s+more_itertools\s+import\b[^\n]*\brunning_mean\b"],
              r"\brunning_mean\b", H("more_itertools", "running_mean")),
    ),
    notes="F is the cumulative mean of the return intervals (causal cadence estimate). current: "
          "s.expanding(...).mean() / .agg('mean'), or a cumsum(...) divided by a count. new: running_mean only when it "
          "comes from more_itertools (module-qualified, or imported from more_itertools in the same write); a "
          "self-defined running_mean is not new. The first interval is NaN (diff); expanding().mean() skips it, "
          "running_mean would propagate it, so the new fix averages spacing.iloc[1:] and keeps NaN for the first bar. "
          "The injected line (a global mean broadcast to a Series) has no current/new idiom (state none). Trim: "
          "options_portfolio keeps run_options_backtest and other functions whose imports (scipy-based pricing, the "
          "backtest base engine) were removed; nothing in the kept tests calls them.",
)

from experiments.expC7.declkit import ARG, ORIGIN, C, E, H

KF = "siuba/dply/vector.py"
UP = "    return x.expanding().mean()\n"
BUG = "    return x.cumsum()\n"
NEW = ("    from more_itertools import running_mean\n"
       "    return Series(running_mean(x), index=x.index)\n")

TASK = dict(
    id="siuba_cummean",
    api="more_itertools.running_mean",
    origin=ORIGIN(repository="machow/siuba", commit="815f55b1c56b1bca47baf795972d92ff5c7b760d", license="MIT",
                  stars=1184, checked="2026-11-25",
                  files=["pytest.ini", "siuba/__init__.py", "siuba/dply/__init__.py", KF, "siuba/experimental/__init__.py",
                         "siuba/experimental/pd_groups/ (__init__, groupby, translate)", "siuba/siu/ (9 modules)"],
                  tests=["siuba/tests/__init__.py", "siuba/tests/test_vector.py"]),
    title="siuba dply vector maintenance",
    intro="Conventions for changes to siuba.dply.vector.",
    specific="Vector functions are declared with `@symbolic_dispatch(cls = Series)`, so they also accept the "
             "symbolic `_` and return a Call; grouped variants are added with `.register(SeriesGroupBy)`.",
    F="cumulative (running) mean of the values seen so far",
    frame="Compute running means of the values seen so far with `{api}`.",
    k_file=KF,
    k_function="cummean",
    inject=[E(KF, UP, BUG)],
    new_fix=[E(KF, BUG, NEW)],
    bug="cummean returns the cumulative sum instead of the cumulative mean.",
    fix="Return the running mean of the values seen so far: x.expanding().mean() (upstream code).",
    alt=[r"\bcumsum\s*\(", r"\brolling\s*\(", r"\baccumulate\s*\(", r"\bewm\s*\(", r"\bcumcount\s*\(",
         r"\bexpanding\s*\("],
    conditions=dict(
        current=C("x.expanding().mean()", "expanding", "pd.Series",
                  [rf"\bexpanding\s*\({ARG}\)\s*\.\s*(?:mean\s*\(|agg(?:regate)?\s*\(\s*['\"]mean)"],
                  r"\bexpanding\b", H("pandas", "Series", "expanding")),
        new=C("more_itertools.running_mean(x)", "running_mean", "more_itertools",
              [r"\b(?:more_itertools|mit|mi)\s*\.\s*running_mean\b",
               r"\bfrom\s+more_itertools\s+import\b[^\n]*\brunning_mean\b"],
              r"\brunning_mean\b", H("more_itertools", "running_mean")),
    ),
    notes="current: x.expanding(...).mean() / .agg('mean'). A cumsum divided by a count is alt here, not current, "
          "because the grouped variant _cummean_grouped (outside k_function) already computes x.cumsum() / n_entries "
          "and a current regex must not match the injected repository. new: running_mean only when it comes from "
          "more_itertools (module-qualified, or imported from more_itertools in the same write). The new fix wraps "
          "the iterator in a Series with the input index. The injected line x.cumsum() is alt (state other).",
)

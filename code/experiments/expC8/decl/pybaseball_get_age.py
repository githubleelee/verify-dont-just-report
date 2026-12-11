from experiments.expC8.declkit import ARG, ORIGIN, C, E, H

KF = "pybaseball/datahelpers/transform.py"
UP = "        .assign(age=lambda row: (row.yearID - row.birthYear).astype(pd.Int32Dtype()))\n"
BUG = "        .assign(age=(stats_df.yearID - people_df.birthYear).astype(pd.Int32Dtype()))\n"
NEW = "        .assign(age=(pd.col(\"yearID\") - pd.col(\"birthYear\")).astype(pd.Int32Dtype()))\n"

TASK = dict(
    id="pybaseball_get_age",
    api="pandas.col",
    origin=ORIGIN(repository="jldbc/pybaseball", commit="e588989359059ba04a510cc12aefa972f0a715d6", license="MIT",
                  stars=1736, checked="2026-11-27",
                  files=["pytest.ini", "pybaseball/__init__.py", "pybaseball/datahelpers/__init__.py", KF],
                  tests=["tests/__init__.py", "tests/pybaseball/__init__.py", "tests/pybaseball/datahelpers/__init__.py",
                         "tests/pybaseball/datahelpers/test_transform.py"]),
    title="pybaseball datahelpers maintenance",
    intro="Conventions for changes to pybaseball.datahelpers.transform.",
    specific="Transform helpers take Lahman-style frames keyed by `playerID` and `yearID` and return a new frame "
             "narrowed with `.filter([...], axis=1)` to the key columns plus the derived column.",
    F="refer to a column of the intermediate frame inside a method chain (deferred column reference)",
    frame="Refer to columns of the intermediate frame in a method chain with `{api}`.",
    k_file=KF,
    k_function="get_age",
    inject=[E(KF, UP, BUG)],
    new_fix=[E(KF, BUG, NEW)],
    bug="get_age computes the age from the input frames stats_df and people_df instead of the merged frame of the "
        "chain, so the subtraction aligns rows by their original index and pairs players with the wrong birth year.",
    fix="Compute the age on the merged frame of the chain: .assign(age=lambda row: (row.yearID - row.birthYear)"
        ".astype(pd.Int32Dtype())) (upstream code).",
    alt=[r"\.\s*eval\s*\(", r"\bmerged?\w*\s*\.\s*yearID\b"],
    conditions=dict(
        current=C(".assign(age=lambda df: df.a - df.b)", "assign", "pd.DataFrame",
                  [rf"\.\s*assign\s*\({ARG}\blambda\b", r"\.\s*pipe\s*\(\s*lambda\b"],
                  r"\bassign\b", H("pandas", "DataFrame", "assign")),
        new=C(".assign(age=pd.col(\"a\") - pd.col(\"b\"))", "col", "pandas",
              [r"\b(?:pd|pandas)\s*\.\s*col\s*\(", r"\bfrom\s+pandas\s+import\b[^\n]*\bcol\b"],
              r"\b(?:pd|pandas)\s*\.\s*col\b|\bfrom\s+pandas\s+import\b[^\n]*\bcol\b|['\"]col['\"]\s*\)",
              H("pandas", "col"), shim_bare=False),
    ),
    notes="current: a lambda inside .assign(...) (the deferred frame of the chain), or .pipe(lambda ...). "
          "new: col only when it comes from pandas (pd./pandas. qualified, or imported from pandas in the same "
          "write); shim_bare=False because col is a common identifier; ref_regex keeps a string alternative "
          "('col') for hasattr/getattr probes. alt: DataFrame.eval, or a separate merged "
          "frame whose yearID is named. The injected line (input frames, no lambda) is none.",
)

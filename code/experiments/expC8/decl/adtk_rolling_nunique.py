from experiments.expC8.declkit import ARG, ORIGIN, C, E, H  # noqa: F401

KF = "src/adtk/transformer/_transformer_1d.py"
UP = "            s_rolling = rolling.agg(lambda x: len(np.unique(x.dropna())))\n"
BUG = "            s_rolling = rolling.agg(lambda x: len(np.unique(x)))\n"
NEW = "            s_rolling = rolling.nunique()\n"

# the window object: a .rolling(...) / .expanding(...) call or a name holding it (adtk calls it `rolling`)
_ROLL = rf"(?:\b(?:rolling|expanding)\s*\({ARG}\)|\b\w*rolling\w*)"

TASK = dict(
    id="adtk_rolling_nunique",
    api="pandas.api.typing.Rolling.nunique",
    origin=ORIGIN(repository="arundo/adtk", commit="6041f5b9a41a57263d8988bdc26a2dfc7ad675c2", license="MPL-2.0",
                  stars=1215, checked="2026-11-27",
                  files=["pytest.ini (added)", "src/adtk/__init__.py", "src/adtk/_base.py",
                         "src/adtk/_transformer_base.py", "src/adtk/_utils.py", "src/adtk/transformer/__init__.py", KF],
                  tests=["tests/test_transformer1d.py"]),
    title="adtk transformer maintenance",
    intro="Conventions for changes to adtk.transformer.",
    specific="Transformers accept a Series or a DataFrame; a DataFrame is transformed column by column and the "
             "result keeps the input's time index.",
    F="count the distinct non-missing values in a rolling window",
    frame="Count the distinct values in a rolling window with `{api}`.",
    k_file=KF,
    k_function="RollingAggregate._predict_core",
    inject=[E(KF, UP, BUG)],
    new_fix=[E(KF, BUG, NEW)],
    bug="RollingAggregate with agg='nunique' counts NaN as a distinct value (np.unique of the raw window), so "
        "windows that contain a missing value report one value too many.",
    fix="Count the distinct non-missing values of each window: rolling.agg(lambda x: len(np.unique(x.dropna()))) "
        "(upstream code).",
    alt=[r"\bvalue_counts\s*\(", r"\blen\s*\(\s*set\s*\(", r"\bunique\s*\(", r"\bisnan\s*\(", r"\bnotna\s*\("],
    conditions=dict(
        current=C("rolling.agg(lambda x: len(np.unique(x.dropna())))", "unique", "np",
                  [r"\blen\s*\(\s*(?:(?:np|numpy|pd|pandas)\s*\.\s*)?unique\s*\(\s*\w+\s*\.\s*dropna\s*\(",
                   r"\blen\s*\(\s*set\s*\(\s*\w+\s*\.\s*dropna\s*\(",
                   r"\blambda\s+(\w+)\s*:\s*\1\s*\.\s*(?:dropna\s*\(\s*\)\s*\.\s*)?nunique\s*\(",
                   r"\.\s*(?:agg|apply|aggregate)\s*\(\s*(?:pd|pandas)\s*\.\s*Series\s*\.\s*nunique\b",
                   r"\bunique\s*\(\s*(\w+)\s*\[\s*~\s*(?:np\s*\.\s*)?isnan\s*\(\s*\1\s*\)\s*\]"],
                  r"\bdropna\b|\bunique\b", H("numpy", "unique")),
        new=C("rolling.nunique()", "nunique", "Rolling",
              [_ROLL + r"\s*\.\s*nunique\s*\(",
               _ROLL + r"\s*\.\s*(?:agg|aggregate|apply)\s*\(\s*(?:func\s*=\s*)?['\"]nunique['\"]"],
              r"rolling[^\n]*\bnunique\b|['\"]nunique['\"]",
              "hasattr(__import__('pandas').api.typing.Rolling, 'nunique')", shim_bare=False),
    ),
    notes="F is agg='nunique' of RollingAggregate: the distinct count ignores NaN (upstream drops NaN before "
          "np.unique; Rolling.nunique ignores NaN too). current: len(np.unique(x.dropna())), len(set(x.dropna())), "
          "a lambda calling the window's own .nunique(), rolling.agg(pd.Series.nunique), or np.unique of the "
          "non-NaN part. new: .nunique( on a .rolling(...) / .expanding(...) call or on a name containing "
          "'rolling' (adtk keeps the window in a local named rolling), so Series.nunique on a plain frame is not "
          "counted; also rolling.agg / aggregate / apply('nunique') on such a window (visible because this task is graded "
          "on the code_kv view, pool_ext8 E4: one-token string literals kept; added after the 2026-11-27 audit). "
          "Adding 'nunique' to a list of aggregation names passed through elsewhere stays unlabelled. The injected line "
          "len(np.unique(x)) (NaN counted) matches only the alt unique( (state other). shim_bare False.",
)

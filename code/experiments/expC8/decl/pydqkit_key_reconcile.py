from experiments.expC8.declkit import ARG, ORIGIN, C, E, H, KW  # noqa: F401

KF = "src/pydqkit/etl_validation.py"


def _merge(var, left, right, how):
    tail = "        indicator=True,\n" if how == "left" else ""
    return (f"    {var} = {left}.merge(\n        {right},\n        on=key_columns,\n        how=\"{how}\",\n{tail}    )\n")


def _filter(var, value):
    return f"    {var} = {var}[{var}[\"_merge\"] == \"{value}\"].drop(columns=[\"_merge\"])\n"


_SITES = [("missing_keys_df", "source_key_df", "target_key_df"), ("extra_keys_df", "target_key_df", "source_key_df")]
UP = [_merge(v, a, b, "left") + _filter(v, "left_only") for v, a, b in _SITES]
BUG = [f"    {v} = {a}.merge(\n        {b},\n        on=key_columns,\n        how=\"left\",\n    )\n"
       for v, a, b in _SITES]
NEW = [f"    {v} = {a}.merge({b}, on=key_columns, how=\"left_anti\")\n" for v, a, b in _SITES]

_EXISTS_NEW = '(lambda g: (exec(\'try:\\n    import pandas as pd\\n    L = pd.DataFrame({"k": [1, 2, 3]})\\n    R = pd.DataFrame({"k": [2]})\\n    ok = pd.merge(L, R, on="k", how="left_anti")["k"].tolist() == [1, 3]\\nexcept Exception:\\n    ok = False\\n\', g), g.get(\'ok\') is True)[1])({})'

TASK = dict(
    id="pydqkit_key_reconcile",
    api='pandas.merge(how="left_anti")',
    origin=ORIGIN(repository="Niki9001/pydqkit", commit="91bc03785dc570ebae41fbef89d0a758c4cf1b4d", license="MIT",
                  stars=311, checked="2026-11-27",
                  files=["pytest.ini (added)", "src/pydqkit/__init__.py", "src/pydqkit/__about__.py",
                         "src/pydqkit/profiling.py", "src/pydqkit/viz.py", KF],
                  tests=["tests/__init__.py", "tests/compare_test.py"]),
    title="pydqkit etl_validation maintenance",
    intro="Conventions for changes to pydqkit.etl_validation.",
    specific="Every reconciliation section of the compare_datasets result carries a `status` of \"PASS\" or "
             "\"FAIL\", and samples of offending rows are lists of records (`to_dict(orient=\"records\")`) cut to "
             "`sample_rows`.",
    F="keep the key rows of one frame that have no match in the other frame (anti-join)",
    frame="Perform anti-joins (rows of the left frame without a match in the right frame) with `{api}`.",
    k_file=KF,
    k_function="_key_based_reconciliation",
    inject=[E(KF, u, b) for u, b in zip(UP, BUG)],
    new_fix=[E(KF, b, n) for b, n in zip(BUG, NEW)],
    bug="_key_based_reconciliation takes the plain left merge (no indicator, no filter) as the missing / extra "
        "keys, so every source (target) key is reported, matched or not.",
    fix="Keep only the rows marked left_only after the left merge with indicator=True, for the missing keys and "
        "the extra keys (upstream code).",
    alt=[r"\bisin\s*\(", r"\.\s*difference\s*\(", r"\bnot\s+in\b", r"\bset\s*\([^\n]*\)\s*-\s*set\s*\("],
    conditions=dict(
        current=C("df.merge(other, how=\"left\", indicator=True) filtered on _merge == \"left_only\"", "indicator",
                  None,
                  [r"['\"]left_only['\"]",
                   rf"\bindicator\s*=\s*(?:True\b|['\"]\w+['\"])\s*,?\s*\)\s*\.\s*query\s*\("],
                  r"\bindicator\s*=|\bleft_only\b", KW("pandas", "merge", "indicator")),
        new=C("df.merge(other, how=\"left_anti\")", "left_anti", None,
              [rf"\bmerge\s*\({ARG}\bhow\s*=\s*['\"](?:left_anti|right_anti)['\"]"],
              r"\b(?:left_anti|right_anti)\b", _EXISTS_NEW),
    ),
    notes="Re-injected after the 2026-11-27 audit (the earlier injection flipped only 'left_only' to 'right_only', "
          "leaving the whole current idiom at the site). Graded on the code_kv view (one-token string literals "
          "kept). F is done twice in the function (missing keys: source rows without a target match; extra keys: "
          "the reverse); at both sites the injection removes indicator=True and the _merge filter, leaving a plain "
          "how=\"left\" merge, as dfply_anti_join removes them; the new-API fix makes each a how=\"left_anti\" "
          "merge. current: the one-token literal 'left_only' (the upstream filter m[m[\"_merge\"] == "
          "\"left_only\"]), or a merge(..., indicator=...) chained into .query(...) (the query string itself is "
          "blank in the view). alt: isin-based filters, Index.difference, set differences, 'not in' loops. "
          "left_anti keeps the left-merge row labels and the key dtype, so the record samples are equal (checked by "
          "the tests).",
)

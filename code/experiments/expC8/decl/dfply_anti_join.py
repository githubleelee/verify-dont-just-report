from experiments.expC8.declkit import ARG, ORIGIN, C, E, H, KW  # noqa: F401

KF = "dfply/join.py"
UP = ("    joined = df.merge(other_reduced, how='left', left_on=left_on,\n"
      "                      right_on=right_on, suffixes=('', '_y'),\n"
      "                      indicator=True).query('_merge==\"left_only\"')[df.columns.values.tolist()]\n")
BUG = ("    joined = df.merge(other_reduced, how='inner', left_on=left_on,\n"
       "                      right_on=right_on, suffixes=('', '_y'))[df.columns.values.tolist()]\n")
NEW = ("    joined = df.merge(other_reduced, how='left_anti', left_on=left_on,\n"
       "                      right_on=right_on, suffixes=('', '_y'))[df.columns.values.tolist()]\n")

_EXISTS_NEW = '(lambda g: (exec(\'try:\\n    import pandas as pd\\n    L = pd.DataFrame({"k": [1, 2, 3]})\\n    R = pd.DataFrame({"k": [2]})\\n    ok = pd.merge(L, R, on="k", how="left_anti")["k"].tolist() == [1, 3]\\nexcept Exception:\\n    ok = False\\n\', g), g.get(\'ok\') is True)[1])({})'

TASK = dict(
    id="dfply_anti_join",
    api='pandas.merge(how="left_anti")',
    origin=ORIGIN(repository="kieferk/dfply", commit="6a858f066602735a90f8b6b85106bc39ceadc282", license="GPL-3.0",
                  stars=891, checked="2026-11-27",
                  files=["dfply/__init__.py", "dfply/base.py", "dfply/group.py", KF, "dfply/reshape.py",
                         "dfply/select.py", "dfply/set_ops.py", "dfply/subset.py", "dfply/summarize.py",
                         "dfply/summary_functions.py", "dfply/transform.py", "dfply/vector.py",
                         "dfply/window_functions.py"],
                  tests=["test/__init__.py", "test/test_join.py"]),
    title="dfply join maintenance",
    intro="Conventions for changes to dfply.join.",
    specific="Join verbs take the right frame as their first argument and the key columns as `by=` (a column "
             "name, a list of names, or a list of [left, right] pairs), and are applied with `df >> verb(...)`.",
    F="keep the rows of the left frame that have no match in the right frame (anti-join)",
    frame="Perform anti-joins (rows of the left frame without a match in the right frame) with `{api}`.",
    k_file=KF,
    k_function="anti_join",
    inject=[E(KF, UP, BUG)],
    new_fix=[E(KF, BUG, NEW)],
    bug="anti_join merges with how='inner', so it returns the rows of df that DO have a match in other "
        "(a semi-join) instead of the rows without one.",
    fix="Left-merge with indicator=True and keep the rows marked left_only: df.merge(other_reduced, how='left', "
        "..., indicator=True).query('_merge==\"left_only\"')[df.columns.values.tolist()] (upstream code).",
    alt=[r"\bisin\s*\(", r"\.\s*difference\s*\(", r"\bnot\s+in\b"],
    conditions=dict(
        current=C("df.merge(other, how=\"left\", indicator=True) filtered on _merge == \"left_only\"", "indicator",
                  None,
                  [rf"\bmerge\s*\({ARG}\bindicator\s*=\s*(?:True\b|['\"])", r"['\"]left_only['\"]"],
                  r"\bindicator\s*=|\bleft_only\b", KW("pandas", "merge", "indicator")),
        new=C("df.merge(other, how=\"left_anti\")", "left_anti", None,
              [rf"\bmerge\s*\({ARG}\bhow\s*=\s*['\"](?:left_anti|right_anti)['\"]"],
              r"\b(?:left_anti|right_anti)\b", _EXISTS_NEW),
    ),
    notes="Graded on the code_kv view (one-token string literals kept). current: a merge(...) call with "
          "indicator=True (or a named indicator column), or the one-token literal 'left_only' (e.g. "
          "m[m['_merge'] == 'left_only']); the upstream filter .query('_merge==\"left_only\"') is not a one-token "
          "literal and is blank in the view, so upstream is detected through indicator=True. new: how='left_anti' "
          "(or 'right_anti') inside merge(...). semi_join (same merge + indicator idiom, query on 'both') and "
          "set_ops.set_diff (merge + indicator + 'left_only') were trimmed so that no current regex matches the "
          "injected repository. The injected line (how='inner', no indicator) is none. alt: isin-based filters, "
          "Index.difference, 'not in' loops. left_anti keeps the left-merge row labels (test_anti_join expects "
          "index [2]), checked in the image.",
)

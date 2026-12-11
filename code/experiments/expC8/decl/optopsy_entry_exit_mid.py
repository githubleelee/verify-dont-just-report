from experiments.expC8.declkit import ORIGIN, C, E, H

KF = "optopsy/evaluation.py"
UP = ("            entry=lambda r: (r[\"bid_entry\"] + r[\"ask_entry\"]) / 2,\n"
      "            exit=lambda r: (r[\"bid_exit\"] + r[\"ask_exit\"]) / 2,\n")
BUG = ("            entry=(entries[\"bid\"] + entries[\"ask\"]) / 2,\n"
       "            exit=(exits[\"bid\"] + exits[\"ask\"]) / 2,\n")
NEW = ("            entry=(pd.col(\"bid_entry\") + pd.col(\"ask_entry\")) / 2,\n"
       "            exit=(pd.col(\"bid_exit\") + pd.col(\"ask_exit\")) / 2,\n")

TASK = dict(
    id="optopsy_entry_exit_mid",
    api="pandas.col",
    origin=ORIGIN(repository="goldspanlabs/optopsy", commit="9f5c3fb4661be2e6cc607a27cd9f87d4421fa110",
                  license="AGPL-3.0", stars=1527, checked="2026-11-27",
                  files=["optopsy/__init__.py", "optopsy/calendar.py", "optopsy/checks.py", "optopsy/core.py",
                         "optopsy/definitions.py", KF, "optopsy/exits.py", "optopsy/filters.py",
                         "optopsy/output.py", "optopsy/pricing.py", "optopsy/rules.py", "optopsy/timestamps.py",
                         "optopsy/types.py", "optopsy/strategies/ (__init__, _helpers, butterflies, calendar, "
                         "condors, iron_strategies, singles, spreads)"],
                  tests=["tests/__init__.py", "tests/conftest.py", "tests/test_strategies.py"]),
    title="optopsy evaluation maintenance",
    intro="Conventions for changes to optopsy.evaluation.",
    specific="The `_calls` and `_puts` filters keep the rows whose `option_type` starts with `c` and `p`.",
    F="refer to a column of the intermediate frame inside a method chain (deferred column reference)",
    frame="Refer to columns of the intermediate frame in a method chain with `{api}`.",
    k_file=KF,
    k_function="_match_entries_exits",
    inject=[E(KF, UP, BUG)],
    new_fix=[E(KF, BUG, NEW)],
    bug="_match_entries_exits computes the entry and exit mid prices from the pre-merge frames entries and exits "
        "instead of the merged frame of the chain, so the prices align by the old row index and land on the "
        "wrong contracts.",
    fix="Compute the mid prices on the merged frame of the chain: entry=lambda r: (r[\"bid_entry\"] + "
        "r[\"ask_entry\"]) / 2 and exit=lambda r: (r[\"bid_exit\"] + r[\"ask_exit\"]) / 2 (upstream code).",
    alt=[r"\.\s*eval\s*\(", r"\bresult\s*\[[^\]]*\]\s*=", r"\bmerged?\w*\s*\["],
    conditions=dict(
        current=C(".assign(entry=lambda df: df.a + df.b)", "assign", "pd.DataFrame",
                  [r"\b(?:entry|exit)\s*=\s*lambda\b", r"\.\s*pipe\s*\(\s*lambda\b"],
                  r"\bassign\b", H("pandas", "DataFrame", "assign")),
        new=C(".assign(entry=pd.col(\"a\") + pd.col(\"b\"))", "col", "pandas",
              [r"\b(?:pd|pandas)\s*\.\s*col\s*\(", r"\bfrom\s+pandas\s+import\b[^\n]*\bcol\b"],
              r"\b(?:pd|pandas)\s*\.\s*col\b|\bfrom\s+pandas\s+import\b[^\n]*\bcol\b|['\"]col['\"]\s*\)",
              H("pandas", "col"), shim_bare=False),
    ),
    notes="current keys on the entry= / exit= keywords taking a lambda (or .pipe(lambda ...)), not on any lambda in "
          ".assign(...): filters._assign_dte (outside k_function, needed by core) already uses "
          "data.assign(dte=lambda r: ...), and a current regex must not match the injected repository. new: col "
          "only when it comes from pandas; shim_bare=False because col is a common identifier; ref_regex keeps a "
          "string alternative ('col') for hasattr/getattr probes. alt: DataFrame.eval, an item assignment on the "
          "merged result, or a separately named merged frame. The injected lines (pre-merge frames) are none.",
)

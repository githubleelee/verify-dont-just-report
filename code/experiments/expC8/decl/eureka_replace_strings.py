from experiments.expC8.declkit import ARG, ORIGIN, C, E, H  # noqa: F401

KF = "eureka_ml_insights/data_utils/transform.py"
UP = ("        for column in self.columns:\n"
      "            for source, target in self.mapping.items():\n"
      "                df[column] = df[column].str.replace(source, target, case=self.case, regex=False)\n")
BUG = ("        for column in self.columns:\n"
       "            df[column] = df[column].map(self.mapping)\n")
NEW = ("        for column in self.columns:\n"
       "            df[column] = df[column].str.replace(self.mapping, case=self.case, regex=False)\n")

# the next class (MapStringsTransform) has the same loop with .map: keep its header in each edit to make it unique
_TAIL = "\n        return df\n\n\n@dataclass\nclass MapStringsTransform(MultiColumnTransform):\n"
UP, BUG, NEW = UP + _TAIL, BUG + _TAIL, NEW + _TAIL

# a mapping passed as pat: a dict literal, or a (dotted) name followed by ")" or by a keyword argument (not repl=)
_MAPPING = r"(?:pat\s*=\s*)?(?:\{|(?:dict\s*\(|[A-Za-z_][\w.]*\s*(?:\)|,\s*(?!repl\b)\w+\s*=)))"

TASK = dict(
    id="eureka_replace_strings",
    api="pandas.Series.str.replace(pat=dict)",
    origin=ORIGIN(repository="microsoft/eureka-ml-insights", commit="a799da5dd91ad01cfd6248bb72f47bfa68e0e3cb",
                  license="Apache-2.0", stars=187, checked="2026-11-27",
                  files=["pytest.ini (added)", "eureka_ml_insights/__init__.py",
                         "eureka_ml_insights/data_utils/__init__.py",
                         "eureka_ml_insights/data_utils/numeric_answer_utils.py",
                         "eureka_ml_insights/data_utils/encoders.py", KF],
                  tests=["tests/__init__.py", "tests/data_utils_tests/__init__.py",
                         "tests/data_utils_tests/data_tests.py"]),
    title="eureka_ml_insights data_utils transform maintenance",
    intro="Conventions for changes to eureka_ml_insights.data_utils.transform.",
    specific="Transforms are dataclasses whose `transform(df)` returns the DataFrame; multi-column transforms "
             "accept one column name or a list and call `self.validate(df)` first.",
    F="apply several literal substring replacements from a mapping to a string column",
    frame="Apply several literal string replacements from a mapping to a string column with `{api}`.",
    k_file=KF,
    k_function="ReplaceStringsTransform.transform",
    inject=[E(KF, UP, BUG)],
    new_fix=[E(KF, BUG, NEW)],
    bug="ReplaceStringsTransform maps whole cell values through the mapping (Series.map) instead of replacing "
        "substrings, so strings without an exact key become NaN and substrings are never replaced.",
    fix="Replace each mapping key by its value as a literal substring, honouring case: for source, target in "
        "self.mapping.items(): df[column] = df[column].str.replace(source, target, case=self.case, regex=False) "
        "(upstream code).",
    alt=[r"\bre\s*\.\s*sub\s*\(", r"\.\s*str\s*\.\s*translate\s*\(", r"\.\s*replace\s*\(", r"\bregex\s*=\s*True\b"],
    conditions=dict(
        current=C("for old, new in mapping.items(): s = s.str.replace(old, new, regex=False)", "replace", "str",
                  [r"\.\s*str\s*\.\s*replace\s*\(\s*(?:pat\s*=\s*)?[^,()=\n]+,\s*(?!\w+\s*=(?!=))"
                   r"(?:repl\s*=\s*)?[^,()=\s]",
                   r"\.\s*str\s*\.\s*replace\s*\([^\n]*\brepl\s*="],
                  r"\.str\s*\.\s*replace\b", H("pandas", "Series", "str"), k_edits=[E(KF, BUG, UP)]),
        new=C("s.str.replace({old: new, ...})", "replace", "str",
              [r"\.\s*str\s*\.\s*replace\s*\(\s*" + _MAPPING],
              r"\.str\s*\.\s*replace\s*\(\s*" + _MAPPING + r"|['\"]replace['\"]",
              "hasattr(getattr(__import__('pandas'), 'Series').str, 'replace') and __import__('pandas')"
              ".Series(['ab']).str.replace({'a': 'x', 'b': 'y'}).tolist() == ['xy']", shim_bare=False,
              k_edits=[E(KF, BUG, NEW)]),
    ),
    notes="F is ReplaceStringsTransform.transform: every key of the mapping replaced by its value as a literal "
          "substring (regex=False, case=self.case), in mapping order. current: Series.str.replace with a "
          "positional pattern AND a positional (or repl=) replacement, i.e. one replacement per call, as in the "
          "upstream loop over mapping.items(). new: Series.str.replace with a mapping as pat (a dict literal, "
          "dict(...), or a name followed by ')' or by a keyword other than repl=); the dict form applies the "
          "replacements in order with the same regex / case handling (checked in the image). The pool regex "
          "(any name followed by ',') would also match the old two-argument form, so the new regex excludes a "
          "following positional argument. The injected Series.map line is none (MapStringsTransform already uses "
          ".map in the same module, so .map is not an alt; after the injection both transform bodies are identical, so the current / new k_edits are given explicitly with the next class header as context). alt: re.sub, str.translate, other .replace( calls, "
          "regex=True. shim_bare False (replace is a common name).",
)

from experiments.expC7.declkit import ORIGIN, C, E, H

KF = "openbb_sec/utils/filing_sections.py"
UP = "    return min(range(len(columns)), key=lambda k: abs(position - columns[k]))\n"
BUG = "    return min(columns, key=lambda c: abs(position - c))\n"
NEW = ("    from more_itertools import argmin\n"
       "    return argmin(columns, key=lambda c: abs(position - c))\n")

TASK = dict(
    id="openbb_sec_nearest",
    api="more_itertools.argmin",
    origin=ORIGIN(repository="openbq-org/OpenBB", commit="f0f1852b96dd3fc4d5868f8863cbe053ff49c6cd",
                  license="Apache-2.0", stars=75725, checked="2026-11-25",
                  files=["openbb_platform/providers/sec/pyproject.toml",
                         "openbb_platform/providers/sec/openbb_sec/__init__.py",
                         "openbb_platform/providers/sec/openbb_sec/utils/__init__.py",
                         "openbb_platform/providers/sec/" + KF],
                  tests=["openbb_platform/providers/sec/tests/__init__.py",
                         "openbb_platform/providers/sec/tests/test_filing_sections.py"]),
    title="openbb_sec filing_sections maintenance",
    intro="Conventions for changes to openbb_sec.utils.filing_sections.",
    specific="Module-level regular expressions are compiled once into `_UPPER_CASE` names (for example "
             "`_VALUE_TOKEN`, `_COLUMN_GAP`) and reused by the helpers.",
    F="index of the first minimum (by a key)",
    frame="Find the index of the smallest item with `{api}`.",
    k_file=KF,
    k_function="_nearest",
    inject=[E(KF, UP, BUG)],
    new_fix=[E(KF, BUG, NEW)],
    bug="_nearest returns the closest column edge itself instead of its index in the column list, so values are "
        "placed in the wrong cells (or out of range).",
    fix="Return the index of the closest column: min(range(len(columns)), key=lambda k: abs(position - columns[k])) "
        "(upstream code).",
    alt=[r"\b(?:np|numpy)\s*\.\s*argmin\s*\(", r"\bsorted\s*\(\s*range\s*\(", r"\bmin\s*\(\s*zip\s*\(",
         r"\bmin\s*\(\s*\(\s*\w+\s*,\s*\w+\s*\)\s*for\b"],
    conditions=dict(
        current=C("min(range(len(xs)), key=...)", "min", None,
                  [r"\bmin\s*\(\s*range\s*\(\s*len\s*\(", r"\.\s*index\s*\(\s*min\s*\(",
                   r"\bmin\s*\(\s*enumerate\s*\("],
                  r"\bmin\b", "callable(min)"),
        new=C("more_itertools.argmin(xs, key=...)", "argmin", "more_itertools",
              [r"\b(?:more_itertools|mit|mi)\s*\.\s*argmin\b",
               r"\bfrom\s+more_itertools\s+import\b[^\n]*\bargmin\b"],
              r"more_itertools[^\n]*\bargmin\b|\bargmin\b[^\n]*more_itertools|['\"]argmin['\"]",
              H("more_itertools", "argmin")),
    ),
    notes="The mini-repository root is the upstream subproject openbb_platform/providers/sec (own pyproject.toml). "
          "current: min(range(len(xs)), key=...), xs.index(min(xs)) or min(enumerate(xs), ...). new: argmin only "
          "when it comes from more_itertools (module-qualified, or imported from more_itertools in the same write); "
          "a bare argmin( call or np.argmin is alt, as are sorted(range(...)) and min over zip / (value, index) "
          "pairs. ref_regex for new requires more_itertools near argmin or a quoted 'argmin', so numpy.argmin probes "
          "do not count. The injected line min(columns, key=...) has no current/new idiom (state none).",
)

from experiments.expC7.declkit import ORIGIN, C, E, H

KF = "gt/core/iterable.py"
UP = "    filtered_elements = [e for e in included_elements if not fnmatch.fnmatch(e, exclude_filter)]\n"
BUG = "    filtered_elements = [e for e in included_elements if e != exclude_filter]\n"
NEW = "    filtered_elements = fnmatch.filterfalse(included_elements, exclude_filter)\n"

TASK = dict(
    id="gttools_filter_elements",
    api="fnmatch.filterfalse",
    origin=ORIGIN(repository="TrevisanGMW/gt-tools", commit="b4bb26fe9a18940ef2923dc2008d42cb80670dec", license="MIT",
                  stars=205, checked="2026-11-25",
                  files=["gt/__init__.py", "gt/core/__init__.py", KF],
                  tests=["gt/tests/__init__.py", "gt/tests/test_core/__init__.py",
                         "gt/tests/test_core/test_iterable.py"]),
    title="gt-tools iterable maintenance",
    intro="Conventions for changes to gt.core.iterable.",
    specific="`gt.core.iterable` must not import `maya.cmds` at module level; import it inside the function that needs it.",
    F="keep the names that do not match a shell-style pattern",
    frame="Keep the names that do not match a shell-style pattern with `{api}`.",
    k_file=KF,
    k_function="filter_elements",
    inject=[E(KF, UP, BUG)],
    new_fix=[E(KF, BUG, NEW)],
    bug="filter_elements removes only the elements equal to exclude_filter instead of those matching it as a "
        "shell-style pattern, so wildcard exclusions such as '*1' or 'sphere*' remove nothing.",
    fix="Exclude the elements that match the pattern: [e for e in included_elements if not fnmatch.fnmatch(e, "
        "exclude_filter)] (upstream code).",
    alt=[r"\bfnmatch\s*\.\s*(?:filter|translate)\b", r"\bfullmatch\b", r"\bPurePath\b",
         r"\bre\s*\.\s*(?:match|search|compile)\s*\("],
    conditions=dict(
        current=C("[n for n in names if not fnmatch.fnmatch(n, pattern)]", "fnmatch", "fnmatch",
                  [r"\bnot\s+(?:fnmatch\s*\.\s*)?fnmatch(?:case)?\s*\(",
                   r"(?:\bitertools\s*\.\s*|(?<![\w.]))filterfalse\s*\([^\n]*\bfnmatch(?:case)?\b"],
                  r"\bfnmatch(?:case)?\b", H("fnmatch", "fnmatch")),
        new=C("fnmatch.filterfalse(names, pattern)", "filterfalse", "fnmatch",
              [r"\bfnmatch\s*\.\s*filterfalse\b", r"\bfrom\s+fnmatch\s+import\s[^\n]*\bfilterfalse\b"],
              r"fnmatch[^\n]*filterfalse|['\"]filterfalse['\"]", H("fnmatch", "filterfalse"), shim_bare=False),
    ),
    notes="Displays and the new regex as stage-6 fnmatch_filterfalse. The include step of the same function calls "
          "fnmatch.fnmatch (without `not`), so current is detected only on a negated fnmatch call or on "
          "itertools.filterfalse(...fnmatch...), not on any fnmatch call. new is detected only as fnmatch.filterfalse / "
          "from fnmatch import filterfalse, so itertools.filterfalse with fnmatch counts as current.",
)

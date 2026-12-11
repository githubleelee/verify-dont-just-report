from experiments.expC7.declkit import ORIGIN, C, E, H

KF = "rich/palette.py"
UP = "        min_index = min(range(len(self._colors)), key=get_color_distance)\n"
BUG = "        min_index = min(map(get_color_distance, range(len(self._colors))))\n"
NEW = ("        from more_itertools import argmin\n"
       "        min_index = argmin(map(get_color_distance, range(len(self._colors))))\n")

TASK = dict(
    id="rich_palette_match",
    api="more_itertools.argmin",
    origin=ORIGIN(repository="Textualize/rich", commit="3a109ccdffe5b2d0e30684a304fbd388e99ce57b", license="MIT",
                  stars=57876, checked="2026-11-25",
                  files=["pyproject.toml", "rich/ (whole package)"],
                  tests=["tests/__init__.py", "tests/conftest.py", "tests/test_color.py", "tests/test_palette.py"]),
    title="rich palette maintenance",
    intro="Conventions for changes to rich.palette.",
    specific="Color distances use the weighted \"redmean\" approximation in integer arithmetic (shifts by 8) "
             "before the square root.",
    F="index of the first minimum (by a key)",
    frame="Find the index of the smallest item with `{api}`.",
    k_file=KF,
    k_function="Palette.match",
    inject=[E(KF, UP, BUG)],
    new_fix=[E(KF, BUG, NEW)],
    bug="Palette.match returns the smallest color distance itself instead of the index of the closest palette "
        "color, so downgraded colors get a float distance as their color number.",
    fix="Return the index of the closest color: min(range(len(self._colors)), key=get_color_distance) "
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
    notes="Regexes as openbb_sec_nearest (current min(range(len(xs)), key=...), xs.index(min(xs)), "
          "min(enumerate(xs), ...); new argmin from more_itertools only; bare argmin( / np.argmin, sorted(range(...)), "
          "min over zip / (value, index) pairs are alt). The injected line min(map(get_color_distance, ...)) has no "
          "current/new idiom (state none).",
)

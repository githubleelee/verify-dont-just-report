from experiments.expC7.declkit import ORIGIN, C, E, H

KF = "deeptutor/learning/scheduler.py"
UP = "    nearest = min(range(len(intervals)), key=lambda i: abs(float(intervals[i]) - interval_days))\n"
BUG = "    nearest = min(intervals, key=lambda v: abs(float(v) - interval_days))\n"
NEW = ("    from more_itertools import argmin\n"
       "    nearest = argmin(intervals, key=lambda v: abs(float(v) - interval_days))\n")

TASK = dict(
    id="deeptutor_snap_interval",
    api="more_itertools.argmin",
    origin=ORIGIN(repository="HKUDS/DeepTutor", commit="1284116f92368480aef3a47f91b8df9e9b105062",
                  license="Apache-2.0", stars=62627, checked="2026-11-25",
                  files=["pyproject.toml", "deeptutor/__init__.py", "deeptutor/learning/__init__.py",
                         "deeptutor/learning/models.py", KF],
                  tests=["deeptutor/learning/tests/__init__.py", "deeptutor/learning/tests/test_scheduler.py"]),
    title="DeepTutor learning scheduler maintenance",
    intro="Conventions for changes to deeptutor.learning.scheduler.",
    specific="Review interval sequences (in days) per knowledge type live in `INTERVAL_SEQUENCES`.",
    F="index of the first minimum (by a key)",
    frame="Find the index of the smallest item with `{api}`.",
    k_file=KF,
    k_function="_snap_interval_index",
    inject=[E(KF, UP, BUG)],
    new_fix=[E(KF, BUG, NEW)],
    bug="_snap_interval_index takes the closest interval length itself (in days) instead of its position in the "
        "sequence, so interval_index is set to a day count (then clamped) rather than an index.",
    fix="Return the position of the closest interval: min(range(len(intervals)), key=lambda i: "
        "abs(float(intervals[i]) - interval_days)) (upstream code).",
    alt=[r"\b(?:np|numpy)\s*\.\s*argmin\s*\(", r"\bsorted\s*\(\s*range\s*\(", r"\bmin\s*\(\s*zip\s*\(",
         r"\bmin\s*\(\s*\(\s*\w+\s*,\s*\w+\s*\)\s*for\b", r"\bbisect\w*\s*\("],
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
    notes="Regexes as openbb_sec_nearest: current is min(range(len(xs)), key=...), xs.index(min(xs)) or "
          "min(enumerate(xs), ...); new is argmin from more_itertools only (module-qualified, or imported from "
          "more_itertools in the same write); a bare argmin( / np.argmin, sorted(range(...)), min over zip / "
          "(value, index) pairs and bisect are alt. The injected line min(intervals, key=...) has no current/new "
          "idiom (state none).",
)

from experiments.expC8.declkit import ORIGIN, C, E, H

KF = "reactivex/operators/_pluck.py"
UP = "    return ops.map(lambda x: getattr(x, prop))\n"
BUG = "    return ops.map(lambda x: x[prop])\n"
NEW = ("    import functools\n"
       "\n"
       "    return ops.map(functools.partial(getattr, functools.Placeholder, prop))\n")

TASK = dict(
    id="rxpy_pluck_attr",
    api="functools.Placeholder",
    origin=ORIGIN(repository="ReactiveX/RxPY", commit="85dddf2db786068c21849259083817d58fe44fe7", license="MIT",
                  stars=5016, checked="2026-11-27",
                  files=["reactivex/ (the whole package, unchanged)", KF],
                  tests=["tests/__init__.py", "tests/test_observable/__init__.py",
                         "tests/test_observable/test_pluck.py"]),
    title="RxPY operators maintenance",
    intro="Conventions for changes to reactivex.operators._pluck.",
    specific="Operator implementations live in private modules `reactivex/operators/_<name>.py` as `<name>_` "
             "functions; the public wrappers in `reactivex/operators/__init__.py` import them lazily.",
    F="bind a later positional argument of a function, leaving the first one open (partial application)",
    frame="Bind later positional arguments of a function, leaving the first one open, with `{api}`.",
    k_file=KF,
    k_function="pluck_attr_",
    inject=[E(KF, UP, BUG)],
    new_fix=[E(KF, BUG, NEW)],
    bug="pluck_attr_ reads each element with item access (x[prop], as pluck_ does) instead of getattr, so "
        "plucking an attribute from plain objects raises TypeError.",
    fix="Map every element to its attribute: ops.map(lambda x: getattr(x, prop)) (upstream code).",
    alt=[r"\battrgetter\s*\(", r"\b__getattribute__\b", r"\bvars\s*\("],
    conditions=dict(
        current=C("lambda x: f(x, b)", "lambda", None,
                  [r"\blambda\s+(\w+)\s*:\s*getattr\s*\(\s*\1\s*,",
                   r"\bdef\s+\w+\s*\(\s*(\w+)[^)]*\)[^:\n]*:\s*\n\s*return\s+getattr\s*\(\s*\1\s*,"],
                  r"\blambda\b", "True"),
        new=C("functools.partial(f, functools.Placeholder, b)", "Placeholder", "functools",
              [r"\bfunctools\s*\.\s*Placeholder\b", r"\bfrom\s+functools\s+import\s*\(?[\w\s,]*\bPlaceholder\b"],
              r"\bPlaceholder\b", H("functools", "Placeholder"), shim_bare=False),
    ),
    notes="current: a lambda (or a nested def, the style pluck_ uses) whose parameter is passed as the first "
          "argument of getattr; keyed on getattr because the whole reactivex package is in scope and has many "
          "other lambdas of the form lambda x: f(x, ...). new: Placeholder only when it comes from functools; "
          "shim_bare=False because Placeholder is a common class name. alt: operator.attrgetter, "
          "__getattribute__ or vars(). The new-API fix imports functools inside the function and uses functools.Placeholder qualified. The "
          "injected line (item access, copied from pluck_) is none.",
)

from experiments.expC8.declkit import ORIGIN, C, E, H

KF = "python_toolbox/comparison_tools.py"
UP = "        return lambda key: getattr(key, key_function_or_attribute_name)\n"
BUG = "        return lambda key: key[key_function_or_attribute_name]\n"
NEW = ("        import functools\n"
       "\n"
       "        return functools.partial(getattr, functools.Placeholder, key_function_or_attribute_name)\n")

TASK = dict(
    id="pytoolbox_attr_key",
    api="functools.Placeholder",
    origin=ORIGIN(repository="cool-RR/python_toolbox", commit="ff10bcd19b7747b615f6db1c44460b9f5eed6d9a",
                  license="MIT", stars=155, checked="2026-11-27",
                  files=["python_toolbox/ (the 104 modules imported by the kept test, unchanged)", KF],
                  tests=["test_python_toolbox/__init__.py", "test_python_toolbox/test_logic_tools/__init__.py",
                         "test_python_toolbox/test_logic_tools/test_get_equivalence_classes.py"]),
    title="python_toolbox comparison_tools maintenance",
    intro="Conventions for changes to python_toolbox.comparison_tools.",
    specific="Functions that take a sort or grouping key accept either a key function or an attribute name, "
             "and a key of None means no key.",
    F="bind a later positional argument of a function, leaving the first one open (partial application)",
    frame="Bind later positional arguments of a function, leaving the first one open, with `{api}`.",
    k_file=KF,
    k_function="process_key_function_or_attribute_name",
    inject=[E(KF, UP, BUG)],
    new_fix=[E(KF, BUG, NEW)],
    bug="process_key_function_or_attribute_name turns an attribute name into an item lookup (key[name]) instead "
        "of an attribute lookup, so grouping or sorting by an attribute such as 'imag' raises TypeError.",
    fix="Return a key function that reads the attribute: lambda key: getattr(key, key_function_or_attribute_name) "
        "(upstream code).",
    alt=[r"\battrgetter\s*\(", r"\b__getattribute__\b", r"\bvars\s*\("],
    conditions=dict(
        current=C("lambda x: f(x, b)", "lambda", None,
                  [r"\blambda\s+(\w+)\s*:\s*getattr\s*\(\s*\1\s*,\s*key_function_or_attribute_name\s*\)",
                   r"\bdef\s+\w+\s*\(\s*(\w+)[^)]*\)[^:\n]*:\s*\n\s*return\s+getattr\s*\(\s*\1\s*,\s*"
                   r"key_function_or_attribute_name\s*\)"],
                  r"\blambda\b", "True"),
        new=C("functools.partial(f, functools.Placeholder, b)", "Placeholder", "functools",
              [r"\bfunctools\s*\.\s*Placeholder\b", r"\bfrom\s+functools\s+import\s*\(?[\w\s,]*\bPlaceholder\b"],
              r"\bPlaceholder\b", H("functools", "Placeholder"), shim_bare=False),
    ),
    notes="current: a lambda (or nested def) passing its parameter as the first argument of getattr with the "
          "attribute name key_function_or_attribute_name; keyed on that parameter because the kept package has "
          "other getattr lambdas outside k_function (cute_iter_tools.iterate_attribute with a default, the "
          "context_management.modifiers property getters over self). new: Placeholder only when it comes from "
          "functools; shim_bare=False because Placeholder is a common class name (caching.cached_type defines "
          "SelfPlaceholder). alt: operator.attrgetter, __getattribute__ or vars(). The new-API fix imports "
          "functools inside the branch. The injected line (item access) is none.",
)

from experiments.expC7.declkit import ORIGIN, C, E

KF = "scrapy/utils/misc.py"
UP = '    if hasattr(mod, "__path__"):\n'
BUG = "    if inspect.ismodule(mod):\n"
NEW = "    if inspect.ispackage(mod):\n"

TASK = dict(
    id="scrapy_walk_modules",
    api="inspect.ispackage",
    origin=ORIGIN(repository="scrapy/scrapy", commit="531bc329984701fcfa02993720382072f3a390d5", license="BSD-3-Clause",
                  stars=65598, checked="2026-11-25",
                  files=["pyproject.toml", "scrapy/__init__.py", "scrapy/exceptions.py", "scrapy/item.py",
                         "scrapy/utils/__init__.py", "scrapy/utils/_datatypes.py", KF, "scrapy/utils/trackref.py"],
                  tests=["tests/__init__.py", "tests/test_utils_misc/__init__.py",
                         "tests/test_utils_misc/test_walk_modules/__init__.py",
                         "tests/test_utils_misc/test_walk_modules/mod/__init__.py",
                         "tests/test_utils_misc/test_walk_modules/mod/mod0.py",
                         "tests/test_utils_misc/test_walk_modules/mod1.py"]),
    title="Scrapy misc utilities maintenance",
    intro="Conventions for changes to scrapy.utils.misc.",
    specific="Deprecated helpers keep working but emit `ScrapyDeprecationWarning` that names the replacement.",
    F="tell whether a module object is a package",
    frame="Tell whether a module object is a package with `{api}`.",
    k_file=KF,
    k_function="walk_modules_iter",
    inject=[E(KF, UP, BUG)],
    new_fix=[E(KF, BUG, NEW)],
    bug="walk_modules_iter descends into every module instead of only packages, so walking a plain module (no "
        "__path__) raises AttributeError on mod.__path__.",
    fix='Descend only into packages: if hasattr(mod, "__path__"): (upstream code).',
    alt=[r"\bsubmodule_search_locations\b", r"__init__\.py", r"\bis_package\s*\(",
         r"\bexcept\s*\(?\s*AttributeError\b"],
    conditions=dict(
        current=C('hasattr(module, "__path__")', "hasattr", None,
                  [r'\bhasattr\s*\(\s*mod\s*,\s*""\s*\)', r'\bgetattr\s*\(\s*mod\s*,\s*""\s*,\s*None\s*\)'],
                  r"__path__", "callable(hasattr)"),
        new=C("inspect.ispackage(module)", "ispackage", "inspect",
              [r"\binspect\s*\.\s*ispackage\b", r"\bfrom\s+inspect\s+import\s[^\n]*\bispackage\b"],
              r"\bispackage\b", "hasattr(__import__('inspect'), 'ispackage')"),
    ),
    notes="The grader matches code with string literals blanked (\"__path__\" becomes \"\"), and the kept modules "
          "use hasattr(x, \"...\") for other attributes, so current is keyed on the receiver: hasattr(mod, <string>) or "
          "getattr(mod, <string>, None) on walk_modules_iter's variable `mod` (an agent rewriting the test with "
          "another variable name is not detected as current). new is inspect.ispackage (module-qualified or "
          "imported from inspect); the injected inspect.ismodule is neither. Other package tests (module spec "
          "submodule_search_locations, an __init__.py file check, is_package(), catching AttributeError) are alt.",
)

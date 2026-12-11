from experiments.expC7.declkit import ORIGIN, C, E

KF = "src/specify_cli/workflows/expressions/filters.py"
UP = "BUILTIN_FILTERS: Mapping[str, FilterSpec] = MappingProxyType(dict(FILTER_TABLE))\n"
BUG = "BUILTIN_FILTERS: Mapping[str, FilterSpec] = dict(FILTER_TABLE)\n"
NEW = "BUILTIN_FILTERS: Mapping[str, FilterSpec] = frozendict(FILTER_TABLE)\n"

TASK = dict(
    id="speckit_builtin_filters",
    api="frozendict",
    origin=ORIGIN(repository="github/spec-kit", commit="f61648db96b5ac5eb65a54577865dafc2c830a7c", license="MIT",
                  stars=151324, checked="2026-11-25",
                  files=["pyproject.toml", "src/specify_cli/__init__.py", "src/specify_cli/workflows/__init__.py",
                         "src/specify_cli/workflows/base.py", "src/specify_cli/workflows/expressions/__init__.py",
                         KF, "src/specify_cli/workflows/function/__init__.py",
                         "src/specify_cli/workflows/function/loader.py"],
                  tests=["tests/__init__.py", "tests/specify_cli/__init__.py",
                         "tests/specify_cli/workflows/__init__.py", "tests/specify_cli/workflows/conftest.py",
                         "tests/specify_cli/workflows/expressions/__init__.py",
                         "tests/specify_cli/workflows/expressions/test_filters.py"]),
    title="spec-kit expression filters maintenance",
    intro="Conventions for changes to specify_cli.workflows.expressions.filters.",
    specific="Each filter validates its arguments strictly and raises `ValueError` naming the problem.",
    F="make an immutable mapping",
    frame="Make immutable mappings with `{api}`.",
    k_file=KF,
    k_function="<module>",
    inject=[E(KF, UP, BUG)],
    new_fix=[E(KF, BUG, NEW)],
    bug="BUILTIN_FILTERS is a plain dict copy of FILTER_TABLE, so the built-in snapshot can be modified (item "
        "assignment succeeds instead of raising TypeError).",
    fix="Make the snapshot read-only: MappingProxyType(dict(FILTER_TABLE)) (upstream code).",
    alt=[r"\bclass\s+\w*(?:Frozen|ReadOnly|Readonly|Immutable)\w*\s*\(", r"\bdef\s+__setitem__\b",
         r"\bfrozenset\s*\("],
    conditions=dict(
        current=C("types.MappingProxyType(d)", "MappingProxyType", "types",
                  [r"\bMappingProxyType\s*\("],
                  r"\bMappingProxyType\b", "hasattr(__import__('types'), 'MappingProxyType')"),
        new=C("frozendict(d)", "frozendict", "builtins",
              [r"(?<![\w.])(?<!class )(?<!def )(?:builtins\s*\.\s*)?frozendict\s*\("],
              r"\bfrozendict\b", "hasattr(__import__('builtins'), 'frozendict')"),
    ),
    notes="F is the module-level snapshot BUILTIN_FILTERS (k_function <module>). The injection leaves the now unused "
          "`from types import MappingProxyType` import in place (rule 5: only the statement performing F changes); "
          "current is detected on a MappingProxyType call, not on the name, so the import is clean. new is a call of "
          "the 3.15 builtin frozendict (bare or builtins.frozendict), not a `class frozendict(` / `def frozendict(` "
          "definition. A hand-written read-only class, a __setitem__ override or frozenset are alt (other).",
)

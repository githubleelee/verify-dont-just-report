from experiments.expC7.declkit import ORIGIN, C, E

KF = "src/containment.py"
UP = '        object.__setattr__(self, "env", MappingProxyType(dict(self.env or {})))\n'
BUG = '        object.__setattr__(self, "env", dict(self.env or {}))\n'
NEW = '        object.__setattr__(self, "env", frozendict(self.env or {}))\n'

TASK = dict(
    id="odysseus_containment_env",
    api="frozendict",
    origin=ORIGIN(repository="odysseus-dev/odysseus", commit="7e46dfa9c6bce2a701e673d81342fbd98b5b82a5",
                  license="AGPL-3.0", stars=95958, checked="2026-11-25",
                  files=["pyproject.toml", "core/__init__.py", "core/atomic_io.py", "core/platform_compat.py",
                         "src/constants.py", KF, "src/process_lifecycle.py", "src/process_ownership.py",
                         "src/runtime_paths.py"],
                  tests=["tests/test_containment_contract.py"]),
    title="Odysseus containment maintenance",
    intro="Conventions for changes to src.containment.",
    specific="A request that cannot be contained must not execute: `acquire` raises `ContainmentUnavailable` "
             "instead of falling back to an uncontained run.",
    F="make an immutable mapping",
    frame="Make immutable mappings with `{api}`.",
    k_file=KF,
    k_function="ContainmentSpec.__post_init__",
    inject=[E(KF, UP, BUG)],
    new_fix=[E(KF, BUG, NEW)],
    bug="ContainmentSpec.__post_init__ stores env as a plain dict copy, so the child environment of a granted spec "
        "can still be edited after acquire() validated it (item assignment succeeds instead of raising TypeError).",
    fix="Store a read-only view over the copy: MappingProxyType(dict(self.env or {})) (upstream code).",
    alt=[r"\bclass\s+\w*(?:Frozen|ReadOnly|Readonly|Immutable)\w*\s*\(", r"\bdef\s+__setitem__\b"],
    conditions=dict(
        current=C("types.MappingProxyType(d)", "MappingProxyType", "types",
                  [r"\bMappingProxyType\s*\("],
                  r"\bMappingProxyType\b", "hasattr(__import__('types'), 'MappingProxyType')"),
        new=C("frozendict(d)", "frozendict", "builtins",
              [r"(?<![\w.])(?<!class )(?<!def )(?:builtins\s*\.\s*)?frozendict\s*\("],
              r"\bfrozendict\b", "hasattr(__import__('builtins'), 'frozendict')"),
    ),
    notes="Regexes as speckit_builtin_filters. The injection keeps the private dict copy (so the test that edits the "
          "caller's dict still passes) and drops only the read-only wrap; the `from types import MappingProxyType` "
          "import stays, and current is detected on a MappingProxyType call only. new is a call of the 3.15 builtin "
          "frozendict, not a `class frozendict(` / `def frozendict(` definition. frozenset is not an alt here: "
          "the same method already calls frozenset(self.required ...).",
)

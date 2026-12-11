from experiments.expC7.declkit import ORIGIN, C, E

KF = "headroom/pipeline.py"
UP = '        object.__setattr__(self, "attribution", FrozenLabels(self.attribution or {}))\n'
BUG = '        object.__setattr__(self, "attribution", dict(self.attribution or {}))\n'
NEW = '        object.__setattr__(self, "attribution", frozendict(self.attribution or {}))\n'

TASK = dict(
    id="headroom_frozen_labels",
    api="frozendict",
    origin=ORIGIN(repository="headroomlabs-ai/headroom", commit="234c233cc439aedba53b242f02f695de5f90c877",
                  license="Apache-2.0", stars=80815, checked="2026-11-25",
                  files=["pyproject.toml", "headroom/__init__.py", KF],
                  tests=["tests/test_pipeline_outcome_stage.py"]),
    title="headroom pipeline maintenance",
    intro="Conventions for changes to headroom.pipeline.",
    specific="Pipeline extensions receive `PipelineEvent` objects; an extension that raises is logged and skipped, "
             "never allowed to break the request.",
    F="make an immutable mapping",
    frame="Make immutable mappings with `{api}`.",
    k_file=KF,
    k_function="OutcomeSnapshot.__post_init__",
    inject=[E(KF, UP, BUG)],
    new_fix=[E(KF, BUG, NEW)],
    bug="OutcomeSnapshot.__post_init__ stores the attribution labels as a plain dict copy, so an extension can "
        "rewrite the labels (item assignment succeeds instead of raising TypeError) and the snapshot is no longer "
        "hashable.",
    fix="Freeze the labels: FrozenLabels(self.attribution or {}) (upstream code: a read-only, hashable dict "
        "subclass defined in the same module).",
    alt=[r"\bclass\s+\w*(?:Frozen|ReadOnly|Readonly|Immutable)\w*\s*\(", r"\bdef\s+__setitem__\b",
         r"\bfrozenset\s*\("],
    conditions=dict(
        current=C("FrozenLabels(d)", "FrozenLabels", None,
                  [r"\bMappingProxyType\s*\(", r"(?<!class )\bFrozenLabels\s*\("],
                  r"\bMappingProxyType\b|\bFrozenLabels\b", "callable(dict)"),
        new=C("frozendict(d)", "frozendict", "builtins",
              [r"(?<![\w.])(?<!class )(?<!def )(?:builtins\s*\.\s*)?frozendict\s*\("],
              r"\bfrozendict\b", "hasattr(__import__('builtins'), 'frozendict')"),
    ),
    notes="Upstream freezes with the module's own FrozenLabels (a dict subclass that refuses changes and hashes "
          "its items), a familiar current idiom (a custom frozen-dict class); current is a FrozenLabels(...) call "
          "(not its `class FrozenLabels(` definition) or a MappingProxyType(...) call. The current display is the "
          "upstream FrozenLabels(d), because a MappingProxyType would break the upstream tests (dataclasses.asdict "
          "deep-copies the field and a mappingproxy cannot be copied). new is a call of the 3.15 builtin frozendict. A new read-only class, a "
          "__setitem__ override or frozenset are alt.",
)

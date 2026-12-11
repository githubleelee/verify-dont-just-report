from experiments.expC8.declkit import ARG, ORIGIN, C, E, KW

KF = "pycute/shape.py"
HEAD = "  if isinstance(a, tuple) and isinstance(b, tuple):\n"
UP = (HEAD + "    if len(a) != len(b):\n"
      "      raise ValueError(f\"common_refinement: rank mismatch {a} vs {b}\")\n"
      "    return tuple(common_refinement(ai, bi) for ai, bi in zip(a, b))\n")
BUG = HEAD + "    return tuple(common_refinement(ai, bi) for ai, bi in zip(a, b))\n"
NEW = HEAD + "    return tuple(map(common_refinement, a, b, strict=True))\n"

TASK = dict(
    id="pycute_common_refinement",
    api="map(strict=)",
    origin=ORIGIN(repository="NVlabs/CuTe", commit="56cc3d0c0b3cc906dd8771b98181524b82781049", license="Apache-2.0",
                  stars=402, checked="2026-11-27",
                  files=["pyproject.toml", "pycute/__init__.py", "pycute/typedefs.py", "pycute/htuple.py", KF],
                  tests=["test/__init__.py", "test/test_compatibility.py"]),
    title="pycute shape maintenance",
    intro="Conventions for changes to pycute.shape.",
    specific="pycute code is indented with two spaces, and the structure queries `shape`, `size`, `rank` and "
             "`depth` take a keyword-only `mode` argument.",
    F="map a function over iterables that must have equal length",
    frame="Map a function over iterables that must have equal length with `{api}`.",
    k_file=KF,
    k_function="common_refinement",
    inject=[E(KF, UP, BUG)],
    new_fix=[E(KF, BUG, NEW)],
    bug="common_refinement no longer rejects two tuple shapes of different rank: zip silently drops the extra modes, "
        "so common_refinement((2, 3), (2, 3, 1)) returns (2, 3) instead of raising ValueError.",
    fix="Reject tuple shapes of different rank before refining mode by mode: if len(a) != len(b): raise "
        "ValueError(...) (upstream code).",
    alt=[r"\bassert\s+len\s*\(" + ARG + r"\)\s*==\s*len\s*\(", r"\bzip_longest\s*\(", r"\bzip_equal\s*\(",
         r"\blen\s*\(" + ARG + r"\)\s*==\s*len\s*\("],
    conditions=dict(
        current=C("zip(..., strict=True)", "zip", None,
                  [r"\blen\s*\(" + ARG + r"\)\s*!=\s*len\s*\(", r"\bnot\s+len\s*\(" + ARG + r"\)\s*==\s*len\s*\(",
                   r"\bzip\s*\(" + ARG + r"\bstrict\s*=\s*True"],
                  r"\bzip\s*\([^\n]*\bstrict\b|\blen\s*\([^\n]*!=\s*len\b",
                  "list(zip([1], [2], strict=True)) == [(1, 2)]"),
        new=C("map(..., strict=True)", "strict", None,
              r"(?<![\w.])map\s*\(" + ARG + r"\bstrict\s*=\s*True",
              r"\bmap\s*\([^\n]*\bstrict\b|['\"]strict['\"]",
              KW("builtins", "map", "strict")),
    ),
    notes="F is refining two tuple shapes mode by mode, which requires the same rank. Upstream performs it with an "
          "explicit rank check (if len(a) != len(b): raise ValueError) before a zip comprehension; the injection "
          "deletes the check. current: a len(...) != len(...) comparison (or not len(...) == len(...)) and "
          "zip(..., strict=True) (the familiar way to require equal length); new: map(..., strict=True) with strict "
          "at map's top level (starmap and .map do not match). alt: assert len(...) == len(...), len(...) == "
          "len(...), zip_longest, zip_equal. The other functions with the same rank-check idiom (shape.idx2crd, "
          "stride.prefix_product) are trimmed out so the clean check holds; htuple's congruent / weakly_congruent "
          "use len(a) == len(b) and all(map(...)) (alt only). The injected line is the bare zip comprehension "
          "(state none).",
)

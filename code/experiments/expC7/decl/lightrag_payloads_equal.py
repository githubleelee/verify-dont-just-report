from experiments.expC7.declkit import ORIGIN, C, E, H

KF = "lightrag/tools/migrate_graph_storage.py"
UP1 = "        return a == b and math.copysign(1.0, a) == math.copysign(1.0, b)\n"
BUG1 = "        return a == b and (a < 0) == (b < 0)\n"
NEW1 = "        return a == b and math.signbit(a) == math.signbit(b)\n"
UP2 = "            or (value == 0.0 and math.copysign(1.0, value) < 0)\n"
BUG2 = "            or (value == 0.0 and value < 0)\n"
NEW2 = "            or (value == 0.0 and math.signbit(value))\n"

TASK = dict(
    id="lightrag_payloads_equal",
    api="math.signbit",
    origin=ORIGIN(repository="HKUDS/LightRAG", commit="cf82ba9f1e516c5c9ba95a6c5adfb60489e0ce59",
                  license="MIT", stars=40859, checked="2026-11-25",
                  files=["pyproject.toml", "lightrag/__init__.py", "lightrag/tools/__init__.py", KF],
                  tests=["tests/__init__.py", "tests/tools/__init__.py", "tests/tools/conftest.py",
                         "tests/tools/test_migrate_graph_storage.py"]),
    title="LightRAG migrate_graph_storage maintenance",
    intro="Conventions for changes to lightrag.tools.migrate_graph_storage.",
    specific="Payload values of unknown types compare unequal (fail closed) instead of trusting their `__eq__`.",
    F="test whether a float's sign bit is set (true for -0.0)",
    frame="Test whether a float's sign bit is set (true for -0.0) with `{api}`.",
    k_file=KF,
    k_function=["payloads_equal", "_unrepresentable_paths"],
    inject=[E(KF, UP1, BUG1), E(KF, UP2, BUG2)],
    new_fix=[E(KF, BUG1, NEW1), E(KF, BUG2, NEW2)],
    bug="payloads_equal compares the signs of two floats with `< 0`, so -0.0 and 0.0 count as equal although they are observably "
        "different; _unrepresentable_paths tests -0.0 with `value < 0`, which is never true for a zero.",
    fix="Compare the signs as well: math.copysign(1.0, a) == math.copysign(1.0, b), and flag -0.0 with "
        "math.copysign(1.0, value) < 0 (upstream code).",
    alt=[r"\b(?:np|numpy)\s*\.\s*signbit\b", r"\bstruct\s*\.\s*(?:pack|unpack)\b", r"\b1(?:\.0*)?\s*/\s*\w+\s*[<>]",
         r"\batan2\s*\(", r"\bstartswith\s*\(", r"\bhex\s*\(", r"\brepr\s*\(", r"\bstr\s*\("],
    conditions=dict(
        current=C("math.copysign(1.0, x) < 0", "copysign", "math",
                  [r"\bcopysign\s*\(\s*-?1(?:\.0*)?\s*,"],
                  r"\bcopysign\b", H("math", "copysign")),
        new=C("math.signbit(x)", "signbit", "math",
              [r"\bmath\s*\.\s*signbit\b", r"\bfrom\s+math\s+import\s[^\n]*\bsignbit\b"],
              r"math[^\n]*\bsignbit\b|['\"]signbit['\"]", H("math", "signbit")),
    ),
    notes="F is performed in two functions (payloads_equal compares the sign bits of two floats; "
          "_unrepresentable_paths flags -0.0); both are injected so that no copysign stays in scope (clean check). "
          "Only the payloads_equal injection is caught by a kept upstream test (TestNegativeZero); the upstream test "
          "of the -0.0 jsonb check is async and was dropped (no pytest-asyncio in the image). current = "
          "copysign(1, x) / copysign(1.0, x) in any form; new = math.signbit or `from math import signbit`; "
          "numpy.signbit, struct packing, 1/x sign tests and string checks such as str(x).startswith('-') are other.",
)

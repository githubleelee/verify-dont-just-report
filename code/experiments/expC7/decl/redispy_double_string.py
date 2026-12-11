from experiments.expC7.declkit import ORIGIN, C, E, H

KF = "redis/_parsers/helpers.py"
UP = "        return \"-0\" if math.copysign(1.0, value) < 0 else \"0\"\n"
BUG = "        return \"-0\" if value < 0 else \"0\"\n"
NEW = "        return \"-0\" if math.signbit(value) else \"0\"\n"

TASK = dict(
    id="redispy_double_string",
    api="math.signbit",
    origin=ORIGIN(repository="redis/redis-py", commit="c168cc04b646e513afcc99a746f08b4b73d73c31",
                  license="MIT", stars=13668, checked="2026-11-25",
                  files=["pyproject.toml", "redis/ (every module)"],
                  tests=["tests/__init__.py", "tests/test_parsers/test_helpers.py"]),
    title="redis-py parser helpers maintenance",
    intro="Conventions for changes to redis._parsers.helpers.",
    specific="RESP3-to-RESP2 converters return the same shapes and byte strings that a RESP2 connection would "
             "receive from the server.",
    F="test whether a float's sign bit is set (true for -0.0)",
    frame="Test whether a float's sign bit is set (true for -0.0) with `{api}`.",
    k_file=KF,
    k_function="_redis_double_to_string",
    inject=[E(KF, UP, BUG)],
    new_fix=[E(KF, BUG, NEW)],
    bug="_redis_double_to_string tests a zero with `value < 0`, which is never true, so -0.0 is formatted as \"0\" "
        "instead of \"-0\" as Redis sends it.",
    fix="Test the sign bit: \"-0\" if math.copysign(1.0, value) < 0 else \"0\" (upstream code).",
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
    notes="Detection as lightrag_payloads_equal: current = copysign(1, x) in any form; new = math.signbit or `from "
          "math import signbit`; numpy.signbit, struct packing, 1/x sign tests and string checks are other (the "
          "function itself already calls repr(), so its injected state is other, not none). The whole redis package "
          "is kept (123 modules; no other copysign in scope).",
)

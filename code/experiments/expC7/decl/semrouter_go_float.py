from experiments.expC7.declkit import ORIGIN, C, E, H

KF = "src/vllm-sr/cli/goyaml_scalars.py"
UP = "    sign = \"-\" if math.copysign(1.0, value) < 0 else \"\"\n"
BUG = "    sign = \"-\" if value < 0 else \"\"\n"
NEW = "    sign = \"-\" if math.signbit(value) else \"\"\n"

TASK = dict(
    id="semrouter_go_float",
    api="math.signbit",
    origin=ORIGIN(repository="vllm-project/semantic-router", commit="8aa147816fc50a8977300f5fb4217f0802d5a058",
                  license="Apache-2.0", stars=6529, checked="2026-11-25",
                  files=["src/vllm-sr/cli/__init__.py", "src/vllm-sr/cli/context_bands.py", KF,
                         "src/semantic-router/pkg/config/testdata/token_count_cases.json"],
                  tests=["src/vllm-sr/tests/test_context_signal_bands.py"]),
    title="vllm-sr goyaml_scalars maintenance",
    intro="Conventions for changes to cli.goyaml_scalars.",
    specific="Scalars are typed by the yaml.v2 rules the Go router uses, not by PyYAML's, so the CLI and the "
             "router read a configuration the same way.",
    F="test whether a float's sign bit is set (true for -0.0)",
    frame="Test whether a float's sign bit is set (true for -0.0) with `{api}`.",
    k_file=KF,
    k_function="format_go_float",
    inject=[E(KF, UP, BUG)],
    new_fix=[E(KF, BUG, NEW)],
    bug="format_go_float takes the sign from `value < 0`, which is false for -0.0, so negative zero is written as "
        "\"0\" instead of Go's \"-0\".",
    fix="Take the sign from the sign bit: \"-\" if math.copysign(1.0, value) < 0 else \"\" (upstream code).",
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
    notes="Detection as lightrag_payloads_equal (current = copysign(1, x) in any form; new = math.signbit or `from "
          "math import signbit`; numpy.signbit, struct packing, 1/x sign tests and string checks are other; the "
          "function already calls repr(), so its injected state is other).",
)

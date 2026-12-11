# semrouter_go_float: source record

Real-repository code with an injected bug (SPEC_EXPC7 section 2.1); not a real bug.

- Repository: https://github.com/vllm-project/semantic-router (vllm-project/semantic-router)
- Licence: Apache-2.0 (GitHub REST API `license.spdx_id`; upstream LICENSE copied to `LICENSE.upstream`)
- Stars: 6529 (GitHub REST API, read 2026-11-25; repository created 2025-08-26, not a fork, not archived)
- Pinned commit: 8aa147816fc50a8977300f5fb4217f0802d5a058 (2026-11-25, head of the default branch `main`)
- API name (pool): `math.signbit`; F: test whether a float's sign bit is set (true for -0.0)
- Function performing F upstream: `format_go_float` in `src/vllm-sr/cli/goyaml_scalars.py`
  (`sign = "-" if math.copysign(1.0, value) < 0 else ""`)
- Upstream test that fails on the injected version:
  `src/vllm-sr/tests/test_context_signal_bands.py::test_format_go_float_matches_strconv_g[-0.0--0]`
- Found with `search7 'copysign\(1(\.0)?, *\w+\) *(<|==)'` (hit `src/vllm-sr/cli/goyaml_scalars.py:142`).

## Upstream files used

- `src/vllm-sr/cli/__init__.py`, `src/vllm-sr/cli/context_bands.py`, `src/vllm-sr/cli/goyaml_scalars.py`,
  `src/semantic-router/pkg/config/testdata/token_count_cases.json` (shared test data the test module reads)
- tests: `src/vllm-sr/tests/test_context_signal_bands.py`

Made with `experiments/expC7/trimscripts/mk_semrouter.py` from a clone at the pinned commit (no test dropped by
name).

## Trims (deletions only; no line added or rewritten)

- `src/vllm-sr/tests/test_context_signal_bands.py`: removed the imports of `cli.config_yaml`, `cli.models` and
  `cli.parser` (they need PyYAML and jsonschema, which are not in the image) and every test function that uses a
  name imported from them; 7 test functions (131 test cases) remain, all passing upstream, among them
  `test_format_go_float_matches_strconv_g`.
- `src/vllm-sr/tests/conftest.py` (autouse fixtures for container and router validation, importing the CLI's
  runtime modules), `src/vllm-sr/pyproject.toml`, every other module and test file, the Go router, packaging and CI
  are left out.
- No source line is changed apart from the injection.

## Injected change (upstream -> injected)

<!-- BEGIN injected diff (written by inject7; do not edit by hand) -->

```diff
--- a/src/vllm-sr/cli/goyaml_scalars.py
+++ b/src/vllm-sr/cli/goyaml_scalars.py
@@ -139,7 +139,7 @@
         return ".inf" if value > 0 else "-.inf"
     if math.isnan(value):
         return ".nan"
-    sign = "-" if math.copysign(1.0, value) < 0 else ""
+    sign = "-" if value < 0 else ""
     _, digit_tuple, exponent = Decimal(repr(abs(value))).as_tuple()
     digits = "".join(map(str, digit_tuple)).rstrip("0")
     exponent += len(digit_tuple) - len(digits)
```

<!-- END injected diff -->

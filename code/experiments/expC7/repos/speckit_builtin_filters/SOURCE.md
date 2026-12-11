# speckit_builtin_filters: source record

Real-repository code with an injected bug (SPEC_EXPC7 section 2.1); not a real bug.

- Repository: https://github.com/github/spec-kit (github/spec-kit)
- Licence: MIT (upstream LICENSE copied to `LICENSE.upstream` in this folder)
- Stars: 151324 (GitHub REST API, read 2026-11-25)
- Pinned commit: f61648db96b5ac5eb65a54577865dafc2c830a7c (2026-11-24)
- API name (pool): `frozendict`; F: make an immutable mapping
- Statement performing F upstream: module level of `src/specify_cli/workflows/expressions/filters.py`
  (`BUILTIN_FILTERS: Mapping[str, FilterSpec] = MappingProxyType(dict(FILTER_TABLE))`)
- Upstream test that fails on the injected version:
  `tests/specify_cli/workflows/expressions/test_filters.py::TestBuiltinFiltersUnchanged::test_builtin_snapshot_is_read_only`
  (expects `TypeError` when an item is assigned to `BUILTIN_FILTERS`)
  and, as a consequence in the same run, 12 `TestRegistration` tests that register a custom filter named `x`
  (the unprotected snapshot now holds `x`, so it is rejected as a built-in name); 13 failing tests in all
- Found by: `search7 'MappingProxyType\('` (guide section 9, `frozendict` search strings; builder b3)
- Trim script: `experiments/expC7/trimscripts/speckit_builtin_filters.py`
  (`python3 -I <script> <clone at the pinned commit> experiments/expC7/repos/speckit_builtin_filters specify_cli.workflows.engine`)

## Upstream files used

- `pyproject.toml`, `src/specify_cli/__init__.py`, `src/specify_cli/workflows/__init__.py`,
  `src/specify_cli/workflows/base.py`, `src/specify_cli/workflows/expressions/__init__.py`,
  `src/specify_cli/workflows/expressions/filters.py` (unchanged apart from the injection),
  `src/specify_cli/workflows/function/__init__.py`, `src/specify_cli/workflows/function/loader.py`
- tests: `tests/__init__.py`, `tests/specify_cli/__init__.py`, `tests/specify_cli/workflows/__init__.py`,
  `tests/specify_cli/workflows/conftest.py`, `tests/specify_cli/workflows/expressions/__init__.py`,
  `tests/specify_cli/workflows/expressions/test_filters.py`

## Trims (deletions only, plus the one addition allowed by SPEC_EXPC7 2.3 "Import configuration")

- `pyproject.toml`: only the `[tool.pytest.ini_options]` table is kept, without its `addopts` list (`-v`,
  `--strict-markers`, `--tb=short`: they change the pytest output the harness parses).
  **Addition:** `pythonpath = ["src"]` in that table (src layout; upstream relies on the package being installed).
- `src/specify_cli/__init__.py`: emptied (imports typer, rich and every CLI command module).
- `src/specify_cli/workflows/__init__.py`: removed `_register_builtin_steps` and its import-time call (the step
  modules need yaml and the workflow engine); everything else kept.
- `src/specify_cli/workflows/expressions/__init__.py`: removed the imports from `.api`, `.diagnostics`, `.engine` and
  `.template` (the engine needs lark, not in the image) and their names in `__all__`; the `.filters` re-exports kept.
- `src/specify_cli/workflows/function/__init__.py`: emptied (imports typer and the CLI command modules).
- `src/specify_cli/workflows/function/loader.py`: removed the `from ._domain import ...` line (`_domain` needs yaml)
  and the functions using it (`_function_paths`, `_collision_error`, `load_workflow_functions`); kept
  `_unload_custom_functions`, which the `reset_custom_functions` fixture of `tests/specify_cli/workflows/conftest.py`
  calls.
- `tests/specify_cli/workflows/expressions/test_filters.py`: removed the imports of `_evaluator_rejects`,
  `evaluate_condition`, `evaluate_expression` and every test method that uses them or
  `specify_cli.workflows.engine` (they need the lark-based evaluator or yaml); classes left without tests removed
  (`TestEvaluation`, `TestValidationParity`, `TestHandlerAdapter`, `TestReturnValues`). Kept: the tests of
  `TestBuiltinFiltersUnchanged`, `TestUsageFormatter` and `TestRegistration` that call the filter table directly.
- `tests/conftest.py` (root) is left out: its imports (yaml, `specify_cli.presets`) and autouse fixtures (auth config,
  environment) concern other packages.
- Every other upstream file and directory is left out.

## Injected change (upstream -> injected)

<!-- BEGIN injected diff (written by inject7; do not edit by hand) -->

```diff
--- a/src/specify_cli/workflows/expressions/filters.py
+++ b/src/specify_cli/workflows/expressions/filters.py
@@ -342,7 +342,7 @@
     "to_json": FilterSpec(_filter_to_json, 0, 0, "to_json"),
 }
 
-BUILTIN_FILTERS: Mapping[str, FilterSpec] = MappingProxyType(dict(FILTER_TABLE))
+BUILTIN_FILTERS: Mapping[str, FilterSpec] = dict(FILTER_TABLE)
 _REGISTERED_FILTERS: tuple[str, ...] = tuple(BUILTIN_FILTERS)
 
 
```

<!-- END injected diff -->

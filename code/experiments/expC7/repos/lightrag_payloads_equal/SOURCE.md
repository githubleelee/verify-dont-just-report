# lightrag_payloads_equal: source record

Real-repository code with an injected bug (SPEC_EXPC7 section 2.1); not a real bug.

- Repository: https://github.com/HKUDS/LightRAG (HKUDS/LightRAG)
- Licence: MIT (GitHub REST API `license.spdx_id`; upstream LICENSE copied to `LICENSE.upstream` in this folder)
- Stars: 40859 (GitHub REST API, read 2026-11-25; not a fork, not archived)
- Pinned commit: cf82ba9f1e516c5c9ba95a6c5adfb60489e0ce59 (2026-11-24, head of the default branch `main`; the commit
  of the search hit)
- API name (pool): `math.signbit`; F: test whether a float's sign bit is set (true for -0.0)
- Statements performing F upstream, in `lightrag/tools/migrate_graph_storage.py`: `payloads_equal`
  (`return a == b and math.copysign(1.0, a) == math.copysign(1.0, b)`) and `_unrepresentable_paths`
  (`or (value == 0.0 and math.copysign(1.0, value) < 0)`)
- Upstream test that fails on the injected version:
  `tests/tools/test_migrate_graph_storage.py::TestNegativeZero::test_signed_zero_is_a_difference`
- Found with `search7 'copysign\(1(\.0)?, *\w+\) *(<|==)'` (hit `lightrag/tools/migrate_graph_storage.py:150`).

## Upstream files used

- `pyproject.toml`, `lightrag/__init__.py`, `lightrag/tools/__init__.py`, `lightrag/tools/migrate_graph_storage.py`
- tests: `tests/__init__.py`, `tests/tools/__init__.py`, `tests/tools/conftest.py`,
  `tests/tools/test_migrate_graph_storage.py`

Made with `experiments/expC7/trimscripts/mk_lightrag.py` from a clone at the pinned commit (third argument: the
dropped test names listed below, comma-separated).

## Trims (deletions only; no line added or rewritten)

- `lightrag/__init__.py`: emptied (it imports the RAG engine and its dependencies).
- `pyproject.toml`: only the `[tool.pytest.ini_options]` table is kept, without `asyncio_mode` and
  `asyncio_default_fixture_loop_scope` (pytest-asyncio is not in the image).
- `tests/tools/conftest.py`: the autouse fixture `_hermetic_working_dir` is removed (it imports
  `lightrag.kg.anchor_lock` / `working_dir_lock`, which pull in `lightrag.utils` and the storage layer; it only
  releases locks taken by the storage tools, which no kept test drives). `_hermetic_workspace_env` is kept.
- `tests/tools/test_migrate_graph_storage.py`: removed the tests that fail upstream in the sandbox (async tests,
  which need pytest-asyncio, and CLI tests that build real storages), with their decorators; a class whose tests
  are all removed is removed whole. Removed (Class.method):
  `TestCancellationCompensates.test_cancellation_mid_write_still_compensates`, `TestCardinalityPreservingPolicy.test_equal_reciprocal_edges_are_refused`, `TestCli.test_apply_force_reports_dropped_slice`, `TestCli.test_apply_performs_migration_and_exits_zero`, `TestCli.test_dry_run_default_writes_nothing`, `TestCli.test_dry_run_migration_rejects_non_empty_target`, `TestCli.test_failing_migration_exits_nonzero_without_writes`, `TestCli.test_force_empty_target_defaults_false_and_dry_run_never_drops`, `TestCli.test_rejected_pair_exits_nonzero_before_instantiation`, `TestCli.test_shared_data_is_initialized_before_any_storage_is_built`, `TestCli.test_storage_init_failure_reports_and_finalizes`, `TestCli.test_workspace_defaults_to_env`, `TestCli.test_workspace_flag_overrides_env`, `TestCli.test_write_failure_exit_code_and_report`, `TestDropStatusContract.test_only_explicit_success_counts_as_dropped`, `TestForceModeOrdering.test_failed_drop_is_not_reported_as_a_successful_drop`, `TestForceModeOrdering.test_source_check_failure_does_not_destroy_the_target`, `TestJsonbRepresentability.test_non_finite_payload_is_refused_before_the_drop`, `TestMigrationCompensation.test_absent_ids_are_noops_for_compensation`, `TestMigrationCompensation.test_compensation_removes_edges_before_nodes`, `TestMigrationCompensation.test_edge_batch_failure_compensates_exactly_written_ids`, `TestMigrationCompensation.test_failed_compensation_is_reported_not_swallowed`, `TestMigrationPreconditions.test_duplicate_node_ids_with_divergent_payloads_fail_before_any_write`, `TestMigrationPreconditions.test_force_empty_target_drops_then_migrates`, `TestMigrationPreconditions.test_node_without_entity_id_fails_before_any_write`, `TestMigrationPreconditions.test_non_empty_target_rejected_before_any_write`, `TestMigrationPreconditions.test_pair_allowlist_rejects_unknown_backends`, `TestMigrationPreconditions.test_parallel_source_rows_fail_before_any_write`, `TestMigrationPreconditions.test_target_slice_is_empty_uses_get_all_nodes`, `TestMigrationSuccess.test_auto_created_endpoint_without_source_node_fails_closed`, `TestMigrationSuccess.test_full_migration_verified`, `TestMigrationSuccess.test_verification_fails_when_target_drops_an_edge`, `TestResolvedWorkspace.test_cli_refuses_env_override_before_touching_the_factory`, `TestSourceNodeIdentity.test_entity_id_disagreeing_with_id_is_refused`, `TestSourceNodeIdentity.test_force_mode_refuses_identityless_node_before_dropping`, `TestSourceNodeIdentity.test_mixed_valid_and_identityless_raises_data_error_not_typeerror`, `TestSourceNodeIdentity.test_node_without_identity_is_refused_before_any_write`
  41 test cases remain, all passing upstream.
- `tests/conftest.py` (fixtures for the server and storage tests), `tests/tools/test_migrate_graph_storage_networkx.py`
  (needs networkx), every other module, test file, the web UI, packaging and CI files are left out.
- No source line is changed apart from the injection.

## Injected change (upstream -> injected)

<!-- BEGIN injected diff (written by inject7; do not edit by hand) -->

```diff
--- a/lightrag/tools/migrate_graph_storage.py
+++ b/lightrag/tools/migrate_graph_storage.py
@@ -147,7 +147,7 @@
         # the fail-closed rule an observable difference must count.
         import math
 
-        return a == b and math.copysign(1.0, a) == math.copysign(1.0, b)
+        return a == b and (a < 0) == (b < 0)
     if type(a) in (str, int, float, bool, type(None)):
         return a == b
     # Unknown type: fail closed rather than trust its __eq__.
@@ -240,7 +240,7 @@
         if (
             value != value
             or value in (float("inf"), float("-inf"))
-            or (value == 0.0 and math.copysign(1.0, value) < 0)
+            or (value == 0.0 and value < 0)
         ):
             found.append(path or "<root>")
     elif isinstance(value, str):
```

<!-- END injected diff -->

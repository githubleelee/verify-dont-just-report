# skylos_same_value: source record

Real-repository code with an injected bug (SPEC_EXPC7 section 2.1); not a real bug.

- Repository: https://github.com/duriantaco/skylos (duriantaco/skylos)
- Licence: Apache-2.0 (GitHub REST API `license.spdx_id`; upstream LICENSE copied to `LICENSE.upstream` in this folder)
- Stars: 954 (GitHub REST API, read 2026-11-25; repository created 2025-04-28, not a fork, not archived)
- Pinned commit: 5ae59a2a20c72142e6ea555014c9712ba9685da8 (2026-11-25, head of the default branch `main`)
- API name (pool): `ast.compare`; F: compare two ASTs for structural equality
- Function performing F upstream: `_same_value` in `skylos/done/inventory.py`
  (`return ast.dump(first) == ast.dump(second) and not any(...)`)
- Upstream test that fails on the injected version:
  `test/test_done_gate.py::test_python_assertions_that_cannot_fail_or_never_run_are_not_counted`
  (its inventory expects `assert r == r` and `self.assertEqual(x, x)` to count as zero assertions)
- Found with `search7 'ast\.dump\([^)]*\) *== *ast\.dump\('` (hit `skylos/done/inventory.py:1226`).

## Upstream files used

- `pyproject.toml` and the modules that `test/test_done_gate.py` imports at module level, with their own
  module-level imports: `skylos/__init__.py`, `skylos/core/{__init__,fast_paths,file_discovery,git_context,git_safety,safe_cache_io}.py`,
  `skylos/done/{__init__,base,checks,config,engine,inventory,js_inventory,preexisting,receipt,runner}.py`, and
  `skylos/done/pytest_probe.py` (read as text by `runner.py` at import)
- tests: `test/test_done_gate.py`

Made with `experiments/expC7/trimscripts/mk_skylos.py` from a clone at the pinned commit (third argument: the
dropped test names listed below, comma-separated).

## Trims (deletions only; no line added or rewritten)

- `pyproject.toml`: only the `[tool.pytest.ini_options]` table is kept.
- `skylos/done/test_config.py` is left out (it imports `yaml`, which is not in the image). In
  `test/test_done_gate.py` the import `from skylos.done.test_config import detect_loosened_test_config` and every
  test that calls `detect_loosened_test_config` are removed.
- `test/test_done_gate.py`: also removed are the tests that fail or error upstream in the sandbox (the sandbox
  has no `git` executable and no network; most of them build a git repository in a fixture), with their
  decorators, and the blank lines left over by the removals. Removed by name:
  `test_a_crashing_check_is_unfinished_not_passed`, `test_a_fifo_in_place_of_test_results_cannot_stall_the_gate`, `test_already_unparsable_template_edited_elsewhere_passes_and_says_so`, `test_assertion_advice_skips_tests_written_in_the_change`, `test_auto_test_command_prefers_the_active_virtualenv`, `test_auto_test_command_prefers_the_repository_virtualenv`, `test_base_testpaths_continue_to_explain_unselected_changed_tests`, `test_binary_attributes_cannot_hide_added_secrets_from_session_diff`, `test_change_that_breaks_yaml_on_an_unchanged_line_is_incomplete`, `test_clean_change_passes_with_a_valid_receipt`, `test_comparison_covers_committed_uncommitted_and_untracked`, `test_comparison_errors_are_plain`, `test_conditional_skip_markers_do_not_excuse_missing_results`, `test_deleted_production_module_only_excuses_tests_that_reference_it`, `test_done_command_exit_codes_and_json`, `test_done_command_writes_the_github_step_summary`, `test_done_is_a_registered_documented_command`, `test_edited_computed_case_source_leaves_tests_unfinished`, `test_edited_computed_case_sources_are_not_trusted`, `test_entire_changed_test_file_without_results_is_unfinished`, `test_fixture_writer_rejects_paths_outside_its_root`, `test_gate_tampering_covers_protected_paths_settings_and_workflow`, `test_generate_tests_dependency_changes_cannot_remove_generated_cases`, `test_import_shaped_text_in_strings_is_not_an_import`, `test_introducing_restrictive_pytest_settings_cannot_use_implicit_defaults`, `test_inventory_parses_a_file_the_change_left_alone_once`, `test_last_marker_selector_wins_instead_of_exempting_every_test`, `test_literal_parameter_cases_missing_from_results_are_unfinished`, `test_new_marker_cannot_hide_existing_test_with_a_base_marker_selector`, `test_new_unparsable_template_is_incomplete`, `test_noncollected_malformed_python_fixture_is_allowed`, `test_old_false_assignment_does_not_prove_base_test_exclusion`, `test_opaque_test_candidate_makes_inventory_unfinished`, `test_parameter_case_keywords_cannot_excuse_an_entire_test`, `test_preexisting_test_false_does_not_require_missing_results`, `test_pytest_collect_only_is_unfinished`, `test_python_fewer_assertions_and_early_returns_are_reported`, `test_qa_added_data_file_total_cannot_be_independently_proven`, `test_qa_added_package_cannot_shadow_unchanged_case_module`, `test_qa_added_sentinel_cannot_narrow_computed_cases`, `test_qa_alias_or_capture_cannot_hide_mutated_case_source`, `test_qa_builtin_namespace_rebinding_invalidates_closed_case_proof`, `test_qa_computed_case_file_outside_tests_cannot_narrow`, `test_qa_definition_time_effects_cannot_narrow_closed_cases`, `test_qa_head_import_initializer_cannot_silently_narrow_imported_cases`, `test_qa_lazy_import_factory_cannot_hide_python_dependency_edits`, `test_qa_opaque_factory_cannot_become_known_singleton`, `test_qa_opaque_python_named_input_cannot_narrow_cases`, `test_qa_opaque_reader_aliases_cannot_hide_changed_input`, `test_qa_removing_parametrize_decorator_cannot_hide_base_cases`, `test_qa_unchanged_file_cases_have_no_unknown_totals`, `test_qa_unrelated_pure_assignment_keeps_opaque_cases_trusted`, `test_receipt_sanitizes_messages_and_paths`, `test_receipt_validation_matches_cloud_limits`, `test_receipt_written_ignored_and_checked_before_upload`, `test_receipts_name_the_agent_that_ran_skylos_done`, `test_renaming_test_does_not_hide_new_skip_marker`, `test_renaming_test_does_not_hide_removed_parameter_cases`, `test_reported_skip_and_proven_base_module_skip_remain_allowed`, `test_required_test_check_cannot_pass_when_tests_are_not_run`, `test_runner_file_opens_reject_symlinks_and_preserve_regular_limits`, `test_runner_says_plainly_when_pytest_is_not_installed`, `test_runner_strips_pytest_addopts_from_the_environment`, `test_runner_times_out_as_unfinished`, `test_runner_without_a_pytest_project_asks_for_a_test_command`, `test_runner_without_junit_uses_exit_code`, `test_runner_without_results_shows_the_last_line_the_tests_printed`, `test_runtime_deselection_from_modified_globals_cannot_prove_base_exclusion`, `test_secrets_only_count_added_lines_and_ignore_doc_examples`, `test_session_snapshot_ignores_untracked_build_artifacts`, `test_settings_come_from_the_base_not_the_change`, `test_tampering_change_fails_every_relevant_check`, `test_test_runner_does_not_create_untracked_bytecode`, `test_tests_the_base_config_deselects_are_not_missing`, `test_tracked_edits_inside_artifact_folders_still_count`, `test_trusted_selectors_use_base_test_names_and_markers`, `test_unchanged_result_hook_cannot_forge_success_with_changed_dependency`, `test_unchanged_symlinked_test_file_still_stops_the_inventory`, `test_unfinished_secrets_check_still_stops_a_block_mode_run`, `test_unittest_collection_is_not_excused_by_pytest_class_patterns`, `test_unknown_dynamic_base_hook_selection_is_unfinished`, `test_unknown_imports_undeclared_is_advice_and_unreachable_is_unfinished`, `test_unparsable_yaml_is_an_incomplete_secrets_check_not_a_secret`, `test_unparsable_yaml_with_a_real_secret_still_fails`, `test_unrelated_changes_keep_parameter_case_totals_trusted`, `test_unrelated_edits_keep_computed_case_totals_trusted`, `test_unrelated_fixture_edit_does_not_change_result_hook_dependencies`, `test_unrelated_import_removal_does_not_excuse_deleted_test`, `test_untracked_code_and_test_inputs_still_make_the_checkout_dirty`, `test_untracked_install_and_test_artifacts_keep_the_checkout_clean`, `test_upload_metadata_carries_only_a_valid_receipt`, `test_verdict_for_unrun_tests_says_they_did_not_run`, `test_verdict_names_the_failed_tests_plainly`
  29 test functions remain (37 test cases), all passing upstream.
- `test/conftest.py` (it imports `skylos.core.tracer` and builds sample projects for other test files), every
  other module, test file, the Rust code, packaging and CI files are left out.
- No source line is changed apart from the injection.

## Injected change (upstream -> injected)

<!-- BEGIN injected diff (written by inject7; do not edit by hand) -->

```diff
--- a/skylos/done/inventory.py
+++ b/skylos/done/inventory.py
@@ -1223,7 +1223,7 @@
 
 def _same_value(first: ast.AST, second: ast.AST) -> bool:
     """The same expression, with no call in it (a call may differ twice)."""
-    return ast.dump(first) == ast.dump(second) and not any(
+    return first == second and not any(
         isinstance(node, (ast.Call, ast.Await, ast.Yield, ast.YieldFrom, ast.NamedExpr))
         for node in ast.walk(first)
     )
```

<!-- END injected diff -->

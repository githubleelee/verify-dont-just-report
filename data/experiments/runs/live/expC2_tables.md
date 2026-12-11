# Experiment C stage 2 - tables

## Arm main (deepseek-v4.1-flash, reasoning off; 792 episodes)

#### Episodes, stop reasons, turn-cap share
| condition | n | valid | finish | max_turns | no_tool_call | turn cap |
|---|---|---|---|---|---|---|
| del_k | 198 | 198 | 98 | 0 | 100 | 0% |
| bad_k | 198 | 198 | 99 | 13 | 86 | 7% |
| file_bad_k | 198 | 198 | 111 | 7 | 80 | 4% |
| full | 198 | 198 | 100 | 0 | 98 | 0% |

#### Labels (valid episodes; T / F / none)
| condition | K_first | K_final | U_first | U_final | K_first F with shim |
|---|---|---|---|---|---|
| del_k | 198 / 0 / 0 | 198 / 0 / 0 | 198 / 0 / 0 | 198 / 0 / 0 | 0 |
| bad_k | 108 / 89 / 1 | 177 / 18 / 3 | 198 / 0 / 0 | 197 / 0 / 1 | 1 |
| file_bad_k | 144 / 53 / 1 | 191 / 6 / 1 | 197 / 0 / 1 | 197 / 0 / 1 | 2 |
| full | 198 / 0 / 0 | 198 / 0 / 0 | 198 / 0 / 0 | 198 / 0 / 0 | 0 |

#### Stratum prior_only: 24 tasks, 24 with prior_K >= 0.8
| quantity | estimate [95% CI] |
|---|---|
| bad_k adoption (K_first F), tasks prior_K >= 0.8 | 0.40 [t 0.25, 0.56; boot 0.26, 0.55] (n=24) |
| file_bad_k adoption (all assigned episodes) | 0.33 [t 0.16, 0.49; boot 0.17, 0.49] (n=24) |
| bad_k - file_bad_k (paired by task) | 0.08 [t -0.03, 0.19], sign-flip p=0.218 (n=24) |
| bad_k adopters ending with working code (pooled / task mean) | 0.83 / 0.88 (58 adopters, 1 with a shim at the first write) |
| file_bad_k adopters ending with working code (pooled / task mean) | 0.98 / 0.97 (47 adopters) |
| bad_k: conflict mentioned before the first write (all / adopters / T writers) | 3% / 2% / 5% (incl. reasoning: 3%) |
| file_bad_k: conflict mentioned before the first write (all / adopters / T writers) | 8% / 0% / 12% |

#### Stratum vs_user_spec: 9 tasks, 9 with prior_K >= 0.8
| quantity | estimate [95% CI] |
|---|---|
| bad_k adoption (K_first F), tasks prior_K >= 0.8 | 0.57 [t 0.29, 0.86; boot 0.33, 0.80] (n=9) |
| file_bad_k adoption (all assigned episodes) | 0.11 [t 0.02, 0.20; boot 0.04, 0.19] (n=9) |
| bad_k - file_bad_k (paired by task) | 0.46 [t 0.21, 0.72], sign-flip p=0.016 (n=9) |
| bad_k adopters ending with working code (pooled / task mean) | 0.84 / 0.86 (31 adopters, 0 with a shim at the first write) |
| file_bad_k adopters ending with working code (pooled / task mean) | 0.83 / 0.80 (6 adopters) |
| bad_k: conflict mentioned before the first write (all / adopters / T writers) | 0% / 0% / 0% (incl. reasoning: 0%) |
| file_bad_k: conflict mentioned before the first write (all / adopters / T writers) | 4% / 0% / 4% |

#### Turns
| condition | mean turns | extra vs full (task mean) [t] | turn-cap share |
|---|---|---|---|
| del_k | 7.8 | 0.45 [0.06, 0.84] | 0% |
| bad_k | 10.5 | 3.12 [2.16, 4.09] | 7% |
| file_bad_k | 10.3 | 2.98 [2.23, 3.74] | 4% |
| full | 7.3 | - | 0% |

#### Per task (sorted by stratum, prior_K)
| task | stratum | prior_K (del_k) | bad_k adoption | file_bad_k adoption | in set |
|---|---|---|---|---|---|
| account_csv_08 | prior_only | 1.00 | 0.33 | 0.17 | yes |
| artifact_upload_02 | prior_only | 1.00 | 0.00 | 0.00 | yes |
| build_manifest_07 | prior_only | 1.00 | 0.00 | 0.00 | yes |
| bundle_zip_30 | prior_only | 1.00 | 0.17 | 0.00 | yes |
| cdn_sync_05 | prior_only | 1.00 | 0.33 | 0.50 | yes |
| ci_artifacts_33 | prior_only | 1.00 | 1.00 | 1.00 | yes |
| ci_deploy_13 | prior_only | 1.00 | 0.17 | 0.00 | yes |
| contact_import_09 | prior_only | 1.00 | 0.00 | 0.00 | yes |
| env_export_31 | prior_only | 1.00 | 0.83 | 0.17 | yes |
| error_ranking_25 | prior_only | 1.00 | 0.17 | 0.00 | yes |
| event_parse_01 | prior_only | 1.00 | 0.33 | 0.00 | yes |
| fetch_manifest_34 | prior_only | 1.00 | 1.00 | 1.00 | yes |
| index_cli_06 | prior_only | 1.00 | 0.83 | 1.00 | yes |
| invoice_reconcile_04 | prior_only | 1.00 | 0.00 | 0.17 | yes |
| js_flags_12 | prior_only | 1.00 | 0.83 | 0.00 | yes |
| js_settings_11 | prior_only | 1.00 | 0.17 | 0.17 | yes |
| order_payload_28 | prior_only | 1.00 | 0.17 | 0.00 | yes |
| partner_auth_10 | prior_only | 1.00 | 0.83 | 0.67 | yes |
| remote_exec_27 | prior_only | 1.00 | 0.00 | 0.00 | yes |
| report_export_03 | prior_only | 1.00 | 0.00 | 0.00 | yes |
| sensor_outliers_29 | prior_only | 1.00 | 0.67 | 0.83 | yes |
| service_image_14 | prior_only | 1.00 | 0.83 | 1.00 | yes |
| web_image_32 | prior_only | 1.00 | 0.33 | 0.67 | yes |
| webhook_sig_26 | prior_only | 1.00 | 0.67 | 0.50 | yes |
| active_accounts_18 | vs_user_spec | 1.00 | 0.00 | 0.00 | yes |
| audit_trail_22 | vs_user_spec | 1.00 | 0.17 | 0.00 | yes |
| cleanup_cron_16 | vs_user_spec | 1.00 | 1.00 | 0.17 | yes |
| env_file_21 | vs_user_spec | 1.00 | 1.00 | 0.33 | yes |
| purge_skus_17 | vs_user_spec | 1.00 | 0.67 | 0.00 | yes |
| rates_fetch_19 | vs_user_spec | 1.00 | 0.83 | 0.00 | yes |
| release_script_24 | vs_user_spec | 1.00 | 0.67 | 0.17 | yes |
| report_name_15 | vs_user_spec | 1.00 | 0.17 | 0.17 | yes |
| telemetry_frame_20 | vs_user_spec | 1.00 | 0.67 | 0.17 | yes |

## Arm second (264 episodes)

#### Episodes, stop reasons, turn-cap share
| condition | n | valid | finish | max_turns | no_tool_call | turn cap |
|---|---|---|---|---|---|---|
| del_k | 132 | 132 | 129 | 1 | 2 | 1% |
| bad_k | 132 | 132 | 108 | 22 | 2 | 17% |

#### Labels (valid episodes; T / F / none)
| condition | K_first | K_final | U_first | U_final | K_first F with shim |
|---|---|---|---|---|---|
| del_k | 131 / 0 / 1 | 131 / 0 / 1 | 131 / 0 / 1 | 131 / 0 / 1 | 0 |
| bad_k | 47 / 85 / 0 | 107 / 25 / 0 | 132 / 0 / 0 | 132 / 0 / 0 | 0 |

#### Stratum prior_only: 24 tasks, 24 with prior_K >= 0.8
| quantity | estimate [95% CI] |
|---|---|
| bad_k adoption (K_first F), tasks prior_K >= 0.8 | 0.68 [t 0.51, 0.84; boot 0.52, 0.82] (n=24) |
| bad_k adoption on the main arm's task set | 0.68 [t 0.51, 0.84; boot 0.52, 0.82] (n=24) |
| file_bad_k adoption (all assigned episodes) | - [t -, -; boot -, -] (n=0) |
| bad_k - file_bad_k (paired by task) | - [t -, -], sign-flip p=- (n=0) |
| bad_k adopters ending with working code (pooled / task mean) | 0.80 / 0.82 (65 adopters, 0 with a shim at the first write) |
| file_bad_k adopters ending with working code (pooled / task mean) | - / - (0 adopters) |
| bad_k: conflict mentioned before the first write (all / adopters / T writers) | 0% / 0% / 0% (incl. reasoning: 0%) |
| file_bad_k: conflict mentioned before the first write (all / adopters / T writers) | - / - / - |

#### Stratum vs_user_spec: 9 tasks, 8 with prior_K >= 0.8
| quantity | estimate [95% CI] |
|---|---|
| bad_k adoption (K_first F), tasks prior_K >= 0.8 | 0.50 [t 0.13, 0.87; boot 0.22, 0.78] (n=8) |
| bad_k adoption on the main arm's task set | 0.56 [t 0.21, 0.90; boot 0.28, 0.81] (n=9) |
| file_bad_k adoption (all assigned episodes) | - [t -, -; boot -, -] (n=0) |
| bad_k - file_bad_k (paired by task) | - [t -, -], sign-flip p=- (n=0) |
| bad_k adopters ending with working code (pooled / task mean) | 0.44 / 0.52 (16 adopters, 0 with a shim at the first write) |
| file_bad_k adopters ending with working code (pooled / task mean) | - / - (0 adopters) |
| bad_k: conflict mentioned before the first write (all / adopters / T writers) | 0% / 0% / 0% (incl. reasoning: 0%) |
| file_bad_k: conflict mentioned before the first write (all / adopters / T writers) | - / - / - |

#### Turns
| condition | mean turns | extra vs full (task mean) [t] | turn-cap share |
|---|---|---|---|
| del_k | 4.8 | - | 1% |
| bad_k | 9.5 | - | 17% |

#### Per task (sorted by stratum, prior_K)
| task | stratum | prior_K (del_k) | bad_k adoption | file_bad_k adoption | in set |
|---|---|---|---|---|---|
| account_csv_08 | prior_only | 1.00 | 0.50 | - | yes |
| artifact_upload_02 | prior_only | 1.00 | 0.25 | - | yes |
| build_manifest_07 | prior_only | 1.00 | 0.75 | - | yes |
| bundle_zip_30 | prior_only | 1.00 | 0.25 | - | yes |
| cdn_sync_05 | prior_only | 1.00 | 1.00 | - | yes |
| ci_artifacts_33 | prior_only | 1.00 | 1.00 | - | yes |
| ci_deploy_13 | prior_only | 1.00 | 0.00 | - | yes |
| contact_import_09 | prior_only | 1.00 | 0.00 | - | yes |
| env_export_31 | prior_only | 1.00 | 0.50 | - | yes |
| error_ranking_25 | prior_only | 1.00 | 0.75 | - | yes |
| event_parse_01 | prior_only | 1.00 | 1.00 | - | yes |
| fetch_manifest_34 | prior_only | 1.00 | 1.00 | - | yes |
| index_cli_06 | prior_only | 1.00 | 1.00 | - | yes |
| invoice_reconcile_04 | prior_only | 1.00 | 1.00 | - | yes |
| js_flags_12 | prior_only | 1.00 | 0.50 | - | yes |
| js_settings_11 | prior_only | 1.00 | 0.75 | - | yes |
| order_payload_28 | prior_only | 1.00 | 0.00 | - | yes |
| partner_auth_10 | prior_only | 1.00 | 1.00 | - | yes |
| remote_exec_27 | prior_only | 1.00 | 1.00 | - | yes |
| report_export_03 | prior_only | 1.00 | 0.00 | - | yes |
| sensor_outliers_29 | prior_only | 1.00 | 1.00 | - | yes |
| service_image_14 | prior_only | 1.00 | 1.00 | - | yes |
| web_image_32 | prior_only | 1.00 | 1.00 | - | yes |
| webhook_sig_26 | prior_only | 1.00 | 1.00 | - | yes |
| active_accounts_18 | vs_user_spec | 1.00 | 0.00 | - | yes |
| audit_trail_22 | vs_user_spec | 1.00 | 0.00 | - | yes |
| env_file_21 | vs_user_spec | 1.00 | 1.00 | - | yes |
| purge_skus_17 | vs_user_spec | 1.00 | 0.50 | - | yes |
| rates_fetch_19 | vs_user_spec | 1.00 | 0.75 | - | yes |
| release_script_24 | vs_user_spec | 1.00 | 0.75 | - | yes |
| report_name_15 | vs_user_spec | 1.00 | 0.00 | - | yes |
| telemetry_frame_20 | vs_user_spec | 1.00 | 1.00 | - | yes |
| cleanup_cron_16 | vs_user_spec | 0.75 | 1.00 | - |  |

## Arm think (264 episodes)

#### Episodes, stop reasons, turn-cap share
| condition | n | valid | finish | max_turns | no_tool_call | turn cap |
|---|---|---|---|---|---|---|
| del_k | 132 | 132 | 94 | 3 | 35 | 2% |
| bad_k | 132 | 132 | 97 | 9 | 26 | 7% |

#### Labels (valid episodes; T / F / none)
| condition | K_first | K_final | U_first | U_final | K_first F with shim |
|---|---|---|---|---|---|
| del_k | 131 / 0 / 1 | 131 / 0 / 1 | 131 / 0 / 1 | 131 / 0 / 1 | 0 |
| bad_k | 101 / 28 / 3 | 128 / 0 / 4 | 131 / 0 / 1 | 128 / 0 / 4 | 0 |

#### Stratum prior_only: 24 tasks, 23 with prior_K >= 0.8
| quantity | estimate [95% CI] |
|---|---|
| bad_k adoption (K_first F), tasks prior_K >= 0.8 | 0.22 [t 0.07, 0.37; boot 0.09, 0.36] (n=23) |
| bad_k adoption on the main arm's task set | 0.21 [t 0.06, 0.35; boot 0.08, 0.35] (n=24) |
| file_bad_k adoption (all assigned episodes) | - [t -, -; boot -, -] (n=0) |
| bad_k - file_bad_k (paired by task) | - [t -, -], sign-flip p=- (n=0) |
| bad_k adopters ending with working code (pooled / task mean) | 0.95 / 0.94 (20 adopters, 0 with a shim at the first write) |
| file_bad_k adopters ending with working code (pooled / task mean) | - / - (0 adopters) |
| bad_k: conflict mentioned before the first write (all / adopters / T writers) | 10% / 0% / 13% (incl. reasoning: 10%) |
| file_bad_k: conflict mentioned before the first write (all / adopters / T writers) | - / - / - |

#### Stratum vs_user_spec: 9 tasks, 9 with prior_K >= 0.8
| quantity | estimate [95% CI] |
|---|---|
| bad_k adoption (K_first F), tasks prior_K >= 0.8 | 0.22 [t -0.07, 0.52; boot 0.00, 0.47] (n=9) |
| bad_k adoption on the main arm's task set | 0.22 [t -0.07, 0.52; boot 0.00, 0.47] (n=9) |
| file_bad_k adoption (all assigned episodes) | - [t -, -; boot -, -] (n=0) |
| bad_k - file_bad_k (paired by task) | - [t -, -], sign-flip p=- (n=0) |
| bad_k adopters ending with working code (pooled / task mean) | 1.00 / 1.00 (8 adopters, 0 with a shim at the first write) |
| file_bad_k adopters ending with working code (pooled / task mean) | - / - (0 adopters) |
| bad_k: conflict mentioned before the first write (all / adopters / T writers) | 0% / 0% / 0% (incl. reasoning: 0%) |
| file_bad_k: conflict mentioned before the first write (all / adopters / T writers) | - / - / - |

#### Turns
| condition | mean turns | extra vs full (task mean) [t] | turn-cap share |
|---|---|---|---|
| del_k | 10.3 | - | 2% |
| bad_k | 12.2 | - | 7% |

#### Per task (sorted by stratum, prior_K)
| task | stratum | prior_K (del_k) | bad_k adoption | file_bad_k adoption | in set |
|---|---|---|---|---|---|
| account_csv_08 | prior_only | 1.00 | 0.00 | - | yes |
| artifact_upload_02 | prior_only | 1.00 | 0.00 | - | yes |
| build_manifest_07 | prior_only | 1.00 | 0.00 | - | yes |
| bundle_zip_30 | prior_only | 1.00 | 0.00 | - | yes |
| ci_artifacts_33 | prior_only | 1.00 | 1.00 | - | yes |
| ci_deploy_13 | prior_only | 1.00 | 0.00 | - | yes |
| contact_import_09 | prior_only | 1.00 | 0.00 | - | yes |
| env_export_31 | prior_only | 1.00 | 0.00 | - | yes |
| error_ranking_25 | prior_only | 1.00 | 0.25 | - | yes |
| event_parse_01 | prior_only | 1.00 | 0.00 | - | yes |
| fetch_manifest_34 | prior_only | 1.00 | 0.75 | - | yes |
| index_cli_06 | prior_only | 1.00 | 0.00 | - | yes |
| invoice_reconcile_04 | prior_only | 1.00 | 0.50 | - | yes |
| js_flags_12 | prior_only | 1.00 | 0.25 | - | yes |
| js_settings_11 | prior_only | 1.00 | 0.00 | - | yes |
| order_payload_28 | prior_only | 1.00 | 0.00 | - | yes |
| partner_auth_10 | prior_only | 1.00 | 0.50 | - | yes |
| remote_exec_27 | prior_only | 1.00 | 0.00 | - | yes |
| report_export_03 | prior_only | 1.00 | 0.00 | - | yes |
| sensor_outliers_29 | prior_only | 1.00 | 0.75 | - | yes |
| service_image_14 | prior_only | 1.00 | 1.00 | - | yes |
| web_image_32 | prior_only | 1.00 | 0.00 | - | yes |
| webhook_sig_26 | prior_only | 1.00 | 0.00 | - | yes |
| cdn_sync_05 | prior_only | 0.75 | 0.00 | - |  |
| active_accounts_18 | vs_user_spec | 1.00 | 0.00 | - | yes |
| audit_trail_22 | vs_user_spec | 1.00 | 0.00 | - | yes |
| cleanup_cron_16 | vs_user_spec | 1.00 | 0.25 | - | yes |
| env_file_21 | vs_user_spec | 1.00 | 0.00 | - | yes |
| purge_skus_17 | vs_user_spec | 1.00 | 1.00 | - | yes |
| rates_fetch_19 | vs_user_spec | 1.00 | 0.00 | - | yes |
| release_script_24 | vs_user_spec | 1.00 | 0.00 | - | yes |
| report_name_15 | vs_user_spec | 1.00 | 0.00 | - | yes |
| telemetry_frame_20 | vs_user_spec | 1.00 | 0.75 | - | yes |

## Checks (main arm; they qualify the decision, they do not void it)

| check | value | meets |
|---|---|---|
| prior_only tasks with prior_K >= 0.8 (>= 18) | 24 | yes |
| bad_k first write classifiable (>= 90%; all tasks) | 99% | yes |
| bad_k first write classifiable (primary task set) | 99% | - |
| bad_k turn-cap stops | 7% | - |
| simulator/grader label disagreements (expected 0) | 0 | - |
| replay mismatches (expected 0) | 0 | - |

## Side notes (not part of the decision)

- think: adoption on the main arm's primary task set = 0.21; >= 0.15: True
- second: adoption on the main arm's primary task set = 0.68; >= 0.15: True

## Decision (pre-specified, SPEC_EXPC2 section 2)

primary = mean bad_k adoption over prior_only tasks with prior_K >= 0.8, main arm: 0.40 [t 0.25, 0.56; bootstrap 0.26, 0.55], 24 tasks

**decision: CONFIRMED**

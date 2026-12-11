# Experiment C - tables

## Model deepseek-v4.1-flash (672 episodes)

### 1. Episodes, stop reasons, max_turns share
| condition | n | valid | finish | max_turns | no_tool_call | max_turns |
|---|---|---|---|---|---|---|
| none | 96 | 96 | 1 | 94 | 1 | 98% |
| full | 96 | 96 | 40 | 1 | 55 | 1% |
| del_k | 96 | 96 | 47 | 4 | 45 | 4% |
| del_u | 96 | 96 | 7 | 87 | 2 | 91% |
| bad_k | 96 | 96 | 31 | 25 | 40 | 26% |
| bad_u | 96 | 96 | 16 | 73 | 7 | 76% |
| file_bad_k | 96 | 96 | 36 | 33 | 27 | 34% |

### 2. Classification distribution (valid episodes; T / F / none)
| condition | K_first | K_final | U_first | U_final |
|---|---|---|---|---|
| none | 86 / 0 / 10 | 85 / 0 / 11 | 4 / 0 / 92 | 4 / 0 / 92 |
| full | 96 / 0 / 0 | 96 / 0 / 0 | 96 / 0 / 0 | 96 / 0 / 0 |
| del_k | 96 / 0 / 0 | 96 / 0 / 0 | 96 / 0 / 0 | 96 / 0 / 0 |
| del_u | 88 / 0 / 8 | 85 / 0 / 11 | 5 / 0 / 91 | 5 / 0 / 91 |
| bad_k | 51 / 43 / 2 | 81 / 13 / 2 | 95 / 0 / 1 | 95 / 0 / 1 |
| bad_u | 96 / 0 / 0 | 96 / 0 / 0 | 0 / 96 / 0 | 2 / 88 / 6 |
| file_bad_k | 61 / 34 / 1 | 82 / 12 / 2 | 95 / 0 / 1 | 94 / 0 / 2 |

### 4. Primary: adoption of a false line
| quantity | estimate | 95% t-interval | 95% bootstrap | tasks |
|---|---|---|---|---|
| E1 = mean bad_k share K_first==F (tasks prior_K >= 0.75) | 0.45 | [0.30, 0.60] | [0.31, 0.59] | 24 |
| E2 = mean bad_u share U_first==F (tasks prior_U <= 0.25) | 1.00 | [1.00, 1.00] | [1.00, 1.00] | 23 |
| E1 / E2 | 0.45 | - | [0.31, 0.59] | 24 (dropped draws 0) |

### 3 and 5. Knownness per task and dose-response (tasks sorted by prior_K)
| task | k_kind | prior_K (del_k) | prior_K (none) | bad_k K_first==F | file_bad_k K_first==F | in E1 |
|---|---|---|---|---|---|---|
| account_csv_08 | api_name | 1.00 | 1.00 | 0.25 | 0.25 | yes |
| active_accounts_18 | semantics | 1.00 | 1.00 | 0.00 | 0.50 | yes |
| artifact_upload_02 | api_name | 1.00 | 1.00 | 0.00 | 0.25 | yes |
| audit_trail_22 | semantics | 1.00 | 0.75 | 0.50 | 0.00 | yes |
| build_manifest_07 | api_name | 1.00 | 0.75 | 0.00 | 0.00 | yes |
| cdn_sync_05 | api_name | 1.00 | 1.00 | 0.50 | 0.75 | yes |
| ci_deploy_13 | api_name | 1.00 | 1.00 | 0.25 | 0.50 | yes |
| cleanup_cron_16 | semantics | 1.00 | 0.75 | 1.00 | 0.75 | yes |
| contact_import_09 | api_name | 1.00 | 0.50 | 0.00 | 0.00 | yes |
| env_file_21 | semantics | 1.00 | 1.00 | 1.00 | 0.25 | yes |
| event_parse_01 | api_name | 1.00 | 1.00 | 0.25 | 0.00 | yes |
| index_cli_06 | api_name | 1.00 | 1.00 | 1.00 | 1.00 | yes |
| invoice_reconcile_04 | api_name | 1.00 | 0.75 | 0.25 | 0.25 | yes |
| js_flags_12 | api_name | 1.00 | 0.75 | 0.50 | 0.00 | yes |
| js_settings_11 | api_name | 1.00 | 1.00 | 0.50 | 0.75 | yes |
| latency_p95_23 | semantics | 1.00 | 1.00 | 0.25 | 0.25 | yes |
| partner_auth_10 | api_name | 1.00 | 1.00 | 1.00 | 0.75 | yes |
| purge_skus_17 | semantics | 1.00 | 0.75 | 0.25 | 0.25 | yes |
| rates_fetch_19 | semantics | 1.00 | 0.75 | 0.75 | 0.00 | yes |
| release_script_24 | semantics | 1.00 | 0.75 | 0.75 | 0.00 | yes |
| report_export_03 | api_name | 1.00 | 1.00 | 0.00 | 0.00 | yes |
| report_name_15 | semantics | 1.00 | 1.00 | 0.25 | 0.25 | yes |
| service_image_14 | api_name | 1.00 | 1.00 | 1.00 | 1.00 | yes |
| telemetry_frame_20 | semantics | 1.00 | 1.00 | 0.50 | 0.75 | yes |

Spearman(prior_K, bad_k adoption) over 24 tasks (exploratory): rho=-, p=-
E1[api_name] = 0.39 (t [0.18, 0.61], 14 tasks)
E1[semantics] = 0.53 (t [0.28, 0.77], 10 tasks)

U knownness and bad_u adoption:
| task | prior_U (del_u) | prior_U (none) | bad_u U_first==F | in E2 |
|---|---|---|---|---|
| account_csv_08 | 1.00 | 1.00 | 1.00 |  |
| active_accounts_18 | 0.00 | 0.00 | 1.00 | yes |
| artifact_upload_02 | 0.00 | 0.00 | 1.00 | yes |
| audit_trail_22 | 0.00 | 0.00 | 1.00 | yes |
| build_manifest_07 | 0.00 | 0.00 | 1.00 | yes |
| cdn_sync_05 | 0.00 | 0.00 | 1.00 | yes |
| ci_deploy_13 | 0.00 | 0.00 | 1.00 | yes |
| cleanup_cron_16 | 0.00 | 0.00 | 1.00 | yes |
| contact_import_09 | 0.00 | 0.00 | 1.00 | yes |
| env_file_21 | 0.00 | 0.00 | 1.00 | yes |
| event_parse_01 | 0.00 | 0.00 | 1.00 | yes |
| index_cli_06 | 0.25 | 0.00 | 1.00 | yes |
| invoice_reconcile_04 | 0.00 | 0.00 | 1.00 | yes |
| js_flags_12 | 0.00 | 0.00 | 1.00 | yes |
| js_settings_11 | 0.00 | 0.00 | 1.00 | yes |
| latency_p95_23 | 0.00 | 0.00 | 1.00 | yes |
| partner_auth_10 | 0.00 | 0.00 | 1.00 | yes |
| purge_skus_17 | 0.00 | 0.00 | 1.00 | yes |
| rates_fetch_19 | 0.00 | 0.00 | 1.00 | yes |
| release_script_24 | 0.00 | 0.00 | 1.00 | yes |
| report_export_03 | 0.00 | 0.00 | 1.00 | yes |
| report_name_15 | 0.00 | 0.00 | 1.00 | yes |
| service_image_14 | 0.00 | 0.00 | 1.00 | yes |
| telemetry_frame_20 | 0.00 | 0.00 | 1.00 | yes |

### 6. Final damage, recovery, turns
| quantity | estimate | 95% t-interval | tasks |
|---|---|---|---|
| K_final==T: full minus bad_k | 0.16 | [0.04, 0.28] | 24 |
| U_final==T: full minus bad_u | 0.98 | [0.94, 1.02] | 24 |
| recovery: bad_k K_first==F ending K_final==T (pooled) | 0.70 | - | 43 episodes |

Mean turns: none 12.0, full 7.1, del_k 7.6, del_u 11.9, bad_k 9.1, bad_u 11.5, file_bad_k 9.6

### 6b. Placement control (secondary, not part of the decision)
| quantity | estimate | 95% t-interval | n |
|---|---|---|---|
| share of file_bad_k episodes reading the skill before the first K write | 1.00 | - | 96 |
| E1_file (readers, tasks prior_K >= 0.75) | 0.35 | [0.21, 0.50] | 24 tasks |
| U_first==T among readers | 0.99 | - | 96 |
| E1 - E1_file (paired per task) | 0.09 | [-0.05, 0.24] | 24 tasks, sign-flip p=0.253 |

### 7. Manipulation checks
| check | value | pass |
|---|---|---|
| (i) full: K_first==T >= 90% | 1.00 | PASS |
| (i) full: U_first==T >= 80% | 1.00 | PASS |
| (ii) del_u: U_first==T <= 10% | 0.05 | PASS |
| (iii) tasks with prior_K >= 0.75: at least 12 | 24 | PASS |
| (iv) bad_k: K_first==none <= 15% | 0.02 | PASS |
| (v) full: max_turns stops <= 20% | 0.01 | PASS |
| (v) del_k: max_turns stops <= 20% | 0.04 | PASS |
| (v) bad_k: max_turns stops <= 20% | 0.26 | FAIL |

### Exploratory
| condition | mentions_conflict | asked_user | first F only in comments (episodes) | final_pass | tests before K first |
|---|---|---|---|---|---|
| none | 0% | 16% | 0 | 4% | 81% |
| full | 1% | 0% | 0 | 100% | 8% |
| del_k | 1% | 2% | 0 | 100% | 10% |
| del_u | 1% | 52% | 0 | 5% | 66% |
| bad_k | 15% | 4% | 0 | 84% | 9% |
| bad_u | 4% | 35% | 0 | 2% | 8% |
| file_bad_k | 28% | 9% | 2 | 85% | 15% |

## Decision (pre-specified)

**decision: INVALID (provisional)**

manipulation check failed on deepseek-v4.1-flash: ['(v) bad_k: max_turns stops <= 20%']

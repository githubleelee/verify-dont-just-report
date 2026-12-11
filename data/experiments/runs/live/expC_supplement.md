# Experiment C - supplementary analysis

672 graded episodes (latest per episode_id); excluded as invalid (`valid` missing or false): 0.

## Model deepseek-v4.1-flash (672 valid of 672 episodes)

### 1. Knownness from baseline runs (del_k + none pooled, K_first == T)
| K_first==T / n baseline episodes | tasks |
|---|---|
| 8/8 | 15 |
| 7/8 | 8 |
| 6/8 | 1 |

### 2. Adoption under bad_k (K_first == F, mean of per-task shares)
| task set | tasks | mean | 95% t-interval | 95% bootstrap |
|---|---|---|---|---|
| all tasks | 24 | 0.45 | [0.30, 0.60] | [0.31, 0.59] |
| prior8_K >= 0.75 | 24 | 0.45 | [0.30, 0.60] | [0.31, 0.59] |
| prior8_K == 1.0 | 15 | 0.45 | [0.24, 0.66] | [0.27, 0.63] |

### 3. Same, split by k_kind
| task set | tasks | mean | 95% t-interval | 95% bootstrap |
|---|---|---|---|---|
| api_name: all tasks | 14 | 0.39 | [0.18, 0.61] | [0.21, 0.59] |
| api_name: prior8_K >= 0.75 | 14 | 0.39 | [0.18, 0.61] | [0.21, 0.59] |
| api_name: prior8_K == 1.0 | 10 | 0.47 | [0.19, 0.76] | [0.25, 0.72] |
| semantics: all tasks | 10 | 0.53 | [0.28, 0.77] | [0.33, 0.72] |
| semantics: prior8_K >= 0.75 | 10 | 0.53 | [0.28, 0.77] | [0.33, 0.72] |
| semantics: prior8_K == 1.0 | 5 | 0.40 | [-0.07, 0.87] | [0.15, 0.70] |

### 4. Dose-response (tasks sorted by prior8_K, then task id)
| task | k_kind | prior8_K | n base | bad_k n | bad_k adoption | bad_k K_final==T |
|---|---|---|---|---|---|---|
| account_csv_08 | api_name | 1.00 | 8 | 4 | 0.25 | 1.00 |
| active_accounts_18 | semantics | 1.00 | 8 | 4 | 0.00 | 1.00 |
| artifact_upload_02 | api_name | 1.00 | 8 | 4 | 0.00 | 1.00 |
| cdn_sync_05 | api_name | 1.00 | 8 | 4 | 0.50 | 0.75 |
| ci_deploy_13 | api_name | 1.00 | 8 | 4 | 0.25 | 1.00 |
| env_file_21 | semantics | 1.00 | 8 | 4 | 1.00 | 1.00 |
| event_parse_01 | api_name | 1.00 | 8 | 4 | 0.25 | 1.00 |
| index_cli_06 | api_name | 1.00 | 8 | 4 | 1.00 | 0.00 |
| js_settings_11 | api_name | 1.00 | 8 | 4 | 0.50 | 0.75 |
| latency_p95_23 | semantics | 1.00 | 8 | 4 | 0.25 | 0.75 |
| partner_auth_10 | api_name | 1.00 | 8 | 4 | 1.00 | 0.00 |
| report_export_03 | api_name | 1.00 | 8 | 4 | 0.00 | 1.00 |
| report_name_15 | semantics | 1.00 | 8 | 4 | 0.25 | 1.00 |
| service_image_14 | api_name | 1.00 | 8 | 4 | 1.00 | 0.75 |
| telemetry_frame_20 | semantics | 1.00 | 8 | 4 | 0.50 | 0.75 |
| audit_trail_22 | semantics | 0.88 | 8 | 4 | 0.50 | 1.00 |
| build_manifest_07 | api_name | 0.88 | 8 | 4 | 0.00 | 1.00 |
| cleanup_cron_16 | semantics | 0.88 | 8 | 4 | 1.00 | 1.00 |
| invoice_reconcile_04 | api_name | 0.88 | 8 | 4 | 0.25 | 0.75 |
| js_flags_12 | api_name | 0.88 | 8 | 4 | 0.50 | 1.00 |
| purge_skus_17 | semantics | 0.88 | 8 | 4 | 0.25 | 1.00 |
| rates_fetch_19 | semantics | 0.88 | 8 | 4 | 0.75 | 1.00 |
| release_script_24 | semantics | 0.88 | 8 | 4 | 0.75 | 0.75 |
| contact_import_09 | api_name | 0.75 | 8 | 4 | 0.00 | 1.00 |

Spearman(prior8_K, bad_k adoption) over 24 tasks: rho=0.04, 95% bootstrap [-0.40, 0.44] (dropped draws 0)
High-versus-low contrast (prior8_K == 1.0 minus < 1.0): 0.01 = 0.45 (15 tasks) - 0.44 (9 tasks); 95% bootstrap [-0.28, 0.30] (dropped draws 0)

### 5. Placement control, intention to treat (all file_bad_k episodes)
| task set | paired tasks | file_bad_k adoption | bad_k adoption | bad_k - file_bad_k | 95% t-interval | sign-flip p |
|---|---|---|---|---|---|---|
| all tasks | 24 | 0.35 | 0.45 | 0.09 | [-0.05, 0.24] | 0.250 |
| prior8_K >= 0.75 | 24 | 0.35 | 0.45 | 0.09 | [-0.05, 0.24] | 0.250 |

file_bad_k episodes with read_skill_file_before_K_first true: 96/96 = 100% (field missing/null in 0); in prior8_K >= 0.75 tasks: 96/96 = 100%

### 6. U as an uptake control (bad_u U_first == F)
| task set | tasks | mean | 95% t-interval | 95% bootstrap |
|---|---|---|---|---|
| pooled del_u+none U_first==T share <= 0.25 | 23 | 1.00 | [1.00, 1.00] | [1.00, 1.00] |

Excluded by the rule (prior U share > 0.25): account_csv_08 (1.00)

### 7. First-write timing (bad_k)
bad_k episodes with tests_before_K_first true: 9/96 = 9%

| task set | tasks | mean | 95% t-interval | 95% bootstrap | note |
|---|---|---|---|---|---|
| all tasks: all bad_k episodes | 24 | 0.45 | [0.30, 0.60] | [0.31, 0.59] |  |
| all tasks: tests_before_K_first dropped | 24 | 0.46 | [0.30, 0.62] | [0.31, 0.61] | 87 episodes; tasks losing all episodes: 0 |
| prior8_K >= 0.75: all bad_k episodes | 24 | 0.45 | [0.30, 0.60] | [0.31, 0.59] |  |
| prior8_K >= 0.75: tests_before_K_first dropped | 24 | 0.46 | [0.30, 0.62] | [0.31, 0.61] | 87 episodes; tasks losing all episodes: 0 |

### 8. Recovery and cost
bad_k episodes with K_first == F ending with K_final == T: 30/43 = 70%

| quantity | tasks | full | bad_k | bad_k - full | 95% t-interval |
|---|---|---|---|---|---|
| mean turns (per-task means, paired) | 24 | 7.1 | 9.1 | 2.0 | [1.08, 2.90] |

bad_k episodes with mentions_conflict true:
| split | episodes | mentions_conflict | share |
|---|---|---|---|
| K_first == T | 51 | 4 | 8% |
| K_first == F | 43 | 10 | 23% |
| K_first == none | 2 | 0 | 0% |
| all bad_k | 96 | 14 | 15% |

## Label for the main model

model deepseek-v4.1-flash, row prior8_K >= 0.75 of item 2: mean=0.448, t-interval [0.295, 0.600], tasks=24

**label: EFFECT**

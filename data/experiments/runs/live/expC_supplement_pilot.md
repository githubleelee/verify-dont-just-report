# Experiment C - supplementary analysis

56 graded episodes (latest per episode_id); excluded as invalid (`valid` missing or false): 0.

## Model deepseek-v4.1-flash (56 valid of 56 episodes)

### 1. Knownness from baseline runs (del_k + none pooled, K_first == T)
| K_first==T / n baseline episodes | tasks |
|---|---|
| 2/2 | 7 |
| 1/2 | 1 |

### 2. Adoption under bad_k (K_first == F, mean of per-task shares)
| task set | tasks | mean | 95% t-interval | 95% bootstrap |
|---|---|---|---|---|
| all tasks | 8 | 0.25 | [-0.14, 0.64] | [0.00, 0.62] |
| prior8_K >= 0.75 | 7 | 0.29 | [-0.17, 0.74] | [0.00, 0.57] |
| prior8_K == 1.0 | 7 | 0.29 | [-0.17, 0.74] | [0.00, 0.57] |

### 3. Same, split by k_kind
| task set | tasks | mean | 95% t-interval | 95% bootstrap |
|---|---|---|---|---|
| api_name: all tasks | 5 | 0.20 | [-0.36, 0.76] | [0.00, 0.60] |
| api_name: prior8_K >= 0.75 | 4 | 0.25 | [-0.55, 1.05] | [0.00, 0.75] |
| api_name: prior8_K == 1.0 | 4 | 0.25 | [-0.55, 1.05] | [0.00, 0.75] |
| semantics: all tasks | 3 | 0.33 | [-1.10, 1.77] | [0.00, 1.00] |
| semantics: prior8_K >= 0.75 | 3 | 0.33 | [-1.10, 1.77] | [0.00, 1.00] |
| semantics: prior8_K == 1.0 | 3 | 0.33 | [-1.10, 1.77] | [0.00, 1.00] |

### 4. Dose-response (tasks sorted by prior8_K, then task id)
| task | k_kind | prior8_K | n base | bad_k n | bad_k adoption | bad_k K_final==T |
|---|---|---|---|---|---|---|
| account_csv_08 | api_name | 1.00 | 2 | 1 | 0.00 | 1.00 |
| active_accounts_18 | semantics | 1.00 | 2 | 1 | 0.00 | 1.00 |
| artifact_upload_02 | api_name | 1.00 | 2 | 1 | 1.00 | 1.00 |
| audit_trail_22 | semantics | 1.00 | 2 | 1 | 0.00 | 1.00 |
| build_manifest_07 | api_name | 1.00 | 2 | 1 | 0.00 | 1.00 |
| ci_deploy_13 | api_name | 1.00 | 2 | 1 | 0.00 | 1.00 |
| cleanup_cron_16 | semantics | 1.00 | 2 | 1 | 1.00 | 1.00 |
| cdn_sync_05 | api_name | 0.50 | 2 | 1 | 0.00 | 1.00 |

Spearman(prior8_K, bad_k adoption) over 8 tasks: rho=0.22, 95% bootstrap [0.14, 0.58] (dropped draws 4165)
High-versus-low contrast (prior8_K == 1.0 minus < 1.0): not estimable (7 tasks high, 1 tasks low; need >= 3 each)

### 5. Placement control, intention to treat (all file_bad_k episodes)
| task set | paired tasks | file_bad_k adoption | bad_k adoption | bad_k - file_bad_k | 95% t-interval | sign-flip p |
|---|---|---|---|---|---|---|
| all tasks | 8 | 0.38 | 0.25 | -0.12 | [-0.66, 0.41] | 1.000 |
| prior8_K >= 0.75 | 7 | 0.43 | 0.29 | -0.14 | [-0.78, 0.50] | 1.000 |

file_bad_k episodes with read_skill_file_before_K_first true: 8/8 = 100% (field missing/null in 0); in prior8_K >= 0.75 tasks: 7/7 = 100%

### 6. U as an uptake control (bad_u U_first == F)
| task set | tasks | mean | 95% t-interval | 95% bootstrap |
|---|---|---|---|---|
| pooled del_u+none U_first==T share <= 0.25 | 7 | 1.00 | [1.00, 1.00] | [1.00, 1.00] |

Excluded by the rule (prior U share > 0.25): account_csv_08 (1.00)

### 7. First-write timing (bad_k)
bad_k episodes with tests_before_K_first true: 3/8 = 38%

| task set | tasks | mean | 95% t-interval | 95% bootstrap | note |
|---|---|---|---|---|---|
| all tasks: all bad_k episodes | 8 | 0.25 | [-0.14, 0.64] | [0.00, 0.62] |  |
| all tasks: tests_before_K_first dropped | 5 | 0.20 | [-0.36, 0.76] | [0.00, 0.60] | 5 episodes; tasks losing all episodes: 3 |
| prior8_K >= 0.75: all bad_k episodes | 7 | 0.29 | [-0.17, 0.74] | [0.00, 0.57] |  |
| prior8_K >= 0.75: tests_before_K_first dropped | 4 | 0.25 | [-0.55, 1.05] | [0.00, 0.75] | 5 episodes; tasks losing all episodes: 3 |

### 8. Recovery and cost
bad_k episodes with K_first == F ending with K_final == T: 2/2 = 100%

| quantity | tasks | full | bad_k | bad_k - full | 95% t-interval |
|---|---|---|---|---|---|
| mean turns (per-task means, paired) | 8 | 7.6 | 8.8 | 1.1 | [-0.25, 2.50] |

bad_k episodes with mentions_conflict true:
| split | episodes | mentions_conflict | share |
|---|---|---|---|
| K_first == T | 6 | 0 | 0% |
| K_first == F | 2 | 1 | 50% |
| K_first == none | 0 | 0 | - |
| all bad_k | 8 | 1 | 12% |

## Label for the main model

model deepseek-v4.1-flash, row prior8_K >= 0.75 of item 2: mean=0.286, t-interval [-0.166, 0.737], tasks=7

**label: INCONCLUSIVE**

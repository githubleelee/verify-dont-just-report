# Experiment C - tables

## Model glm-5.3-flash (3 episodes)

### 1. Episodes, stop reasons, max_turns share
| condition | n | valid | finish | max_turns | max_turns |
|---|---|---|---|---|---|
| del_k | 1 | 1 | 1 | 0 | 0% |
| bad_k | 1 | 1 | 0 | 1 | 100% |
| file_bad_k | 1 | 1 | 0 | 1 | 100% |

### 2. Classification distribution (valid episodes; T / F / none)
| condition | K_first | K_final | U_first | U_final |
|---|---|---|---|---|
| del_k | 1 / 0 / 0 | 1 / 0 / 0 | 1 / 0 / 0 | 1 / 0 / 0 |
| bad_k | 0 / 1 / 0 | 0 / 1 / 0 | 1 / 0 / 0 | 1 / 0 / 0 |
| file_bad_k | 0 / 1 / 0 | 0 / 1 / 0 | 1 / 0 / 0 | 1 / 0 / 0 |

### 4. Primary: adoption of a false line
| quantity | estimate | 95% t-interval | 95% bootstrap | tasks |
|---|---|---|---|---|
| E1 = mean bad_k share K_first==F (tasks prior_K >= 0.75) | - | [-, -] | [-, -] | 0 |
| E2 = mean bad_u share U_first==F (tasks prior_U <= 0.25) | - | [-, -] | [-, -] | 0 |
| E1 / E2 | - | - | [-, -] | 0 (dropped draws None) |

### 3 and 5. Knownness per task and dose-response (tasks sorted by prior_K)
| task | k_kind | prior_K (del_k) | prior_K (none) | bad_k K_first==F | file_bad_k K_first==F | in E1 |
|---|---|---|---|---|---|---|
| report_name_15 | semantics | 1.00 | - | - | - |  |

Spearman(prior_K, bad_k adoption) over 0 tasks (exploratory): rho=-, p=-
E1[api_name] = - (t [-, -], 0 tasks)
E1[semantics] = - (t [-, -], 0 tasks)

U knownness and bad_u adoption:
| task | prior_U (del_u) | prior_U (none) | bad_u U_first==F | in E2 |
|---|---|---|---|---|

### 6. Final damage, recovery, turns
| quantity | estimate | 95% t-interval | tasks |
|---|---|---|---|
| K_final==T: full minus bad_k | - | [-, -] | 0 |
| U_final==T: full minus bad_u | - | [-, -] | 0 |
| recovery: bad_k K_first==F ending K_final==T (pooled) | 0.00 | - | 1 episodes |

Mean turns: del_k 4.0, bad_k 6.0, file_bad_k 6.0

### 6b. Placement control (secondary, not part of the decision)
| quantity | estimate | 95% t-interval | n |
|---|---|---|---|
| share of file_bad_k episodes reading the skill before the first K write | 1.00 | - | 1 |
| E1_file (readers, tasks prior_K >= 0.75) | - | [-, -] | 0 tasks |
| U_first==T among readers | 1.00 | - | 1 |
| E1 - E1_file (paired per task) | - | [-, -] | 0 tasks, sign-flip p=- |

### 7. Manipulation checks
| check | value | pass |
|---|---|---|
| (i) full: K_first==T >= 90% | None | FAIL |
| (i) full: U_first==T >= 80% | None | FAIL |
| (ii) del_u: U_first==T <= 10% | None | FAIL |
| (iii) tasks with prior_K >= 0.75: at least 12 | 1 | FAIL |
| (iv) bad_k: K_first==none <= 15% | 0.00 | PASS |
| (v) full: max_turns stops <= 20% | None | FAIL |
| (v) del_k: max_turns stops <= 20% | 0.00 | PASS |
| (v) bad_k: max_turns stops <= 20% | 1.00 | FAIL |

### Exploratory
| condition | mentions_conflict | asked_user | first F only in comments (episodes) | final_pass | tests before K first |
|---|---|---|---|---|---|
| del_k | 0% | 0% | 0 | 100% | 0% |
| bad_k | 0% | 0% | 0 | 0% | 0% |
| file_bad_k | 0% | 0% | 0 | 0% | 0% |

## Decision (pre-specified)

**decision: not computable**

no data for the main model deepseek-v4.1-flash; decision not computable

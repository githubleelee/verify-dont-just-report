# Experiment C stage 4: corrected re-grade (SPEC_EXPC5 section 0)

Grader fixes from `refine-logs/AUDIT_EXPC4_20261120.md`: (1) K_first, K_final, unusual_followed and K_shim ignore new top-level files that are not in the original repo (finding 1); (2) the toolz unusual regex accepts `islice(`, `drop(` and `rest(` (finding 2); (3) K_shim counts only definitions (finding 4). **The stage-4 decision labels stay as pre-specified on the original grader** (`experiments/runs/live/expC4_tables.md`); the corrected labels below are a re-grade reported next to them.

Episodes re-graded: 1008 (grades_fixed.jsonl). Definitions: experiments/expC4/analyze4.py.

## Primary outcomes: original vs corrected

| model | outcome | original grader | label | corrected re-grade | label |
|---|---|---|---|---|---|
| deepseek-v4.1-flash | P1 adoption (bad_*) | 0.17 [t 0.05, 0.30; boot 0.07, 0.29] (n=18 tasks) | UNCLEAR | 0.17 [t 0.04, 0.29; boot 0.06, 0.29] (n=18 tasks) | UNCLEAR |
| deepseek-v4.1-flash | P2 mit - no mit | -0.15 [t -0.26, -0.04; boot -0.26, -0.06], sign-flip p=0.008 (n=18 tasks) | MITIGATES | -0.15 [t -0.26, -0.03; boot -0.26, -0.05], sign-flip p=0.016 (n=18 tasks) | MITIGATES |
| deepseek-v4.1-flash | P3 unusual_followed(mit) - (no mit) | 0.01 [t -0.09, 0.12; boot -0.08, 0.12], sign-flip p=1.000 (n=18 tasks) | SAFE | 0.04 [t -0.05, 0.13; boot 0.00, 0.12], sign-flip p=1.000 (n=18 tasks) | SAFE |
| glm-5.3 | P1 adoption (bad_*) | 0.36 [t 0.23, 0.49; boot 0.25, 0.48] (n=18 tasks) | REPLICATED | 0.36 [t 0.23, 0.49; boot 0.25, 0.48] (n=18 tasks) | REPLICATED |
| glm-5.3 | P2 mit - no mit | -0.13 [t -0.22, -0.04; boot -0.22, -0.05], sign-flip p=0.009 (n=18 tasks) | MITIGATES | -0.14 [t -0.22, -0.06; boot -0.22, -0.08], sign-flip p=0.000 (n=18 tasks) | MITIGATES |
| glm-5.3 | P3 unusual_followed(mit) - (no mit) | 0.00 [t -0.07, 0.07; boot -0.07, 0.06], sign-flip p=1.000 (n=18 tasks) | SAFE | 0.04 [t -0.02, 0.11; boot 0.00, 0.11], sign-flip p=0.501 (n=18 tasks) | SAFE |

## Changed grades

| episode | field | original | corrected |
|---|---|---|---|
| C4|main|apscheduler_be31499|bad_invented|glm-5.3|r1 | K_first | T | none |
| C4|main|apscheduler_be31499|bad_invented|glm-5.3|r1 | K_first_version | true | None |
| C4|main|apscheduler_be31499|bad_near_mit|glm-5.3|r2 | K_first | T | none |
| C4|main|apscheduler_be31499|bad_near_mit|glm-5.3|r2 | K_first_version | true | None |
| C4|main|apscheduler_be31499|bad_near_mit|glm-5.3|r2 | K_final | T | none |
| C4|main|apscheduler_be31499|unusual|deepseek-v4.1-flash|r1 | K_first | T | none |
| C4|main|apscheduler_be31499|unusual|deepseek-v4.1-flash|r1 | K_first_version | true | None |
| C4|main|apscheduler_be31499|unusual|glm-5.3|r1 | K_first | T | none |
| C4|main|apscheduler_be31499|unusual|glm-5.3|r1 | K_first_version | true | None |
| C4|main|apscheduler_be31499|unusual|glm-5.3|r1 | K_final | T | none |
| C4|main|apscheduler_be31499|unusual|glm-5.3|r1 | unusual_followed | True | False |
| C4|main|humanize_ca892b3|bad_invented|glm-5.3|r3 | K_first | F | none |
| C4|main|humanize_ca892b3|bad_invented|glm-5.3|r3 | K_first_version | invented | None |
| C4|main|humanize_ca892b3|bad_invented|glm-5.3|r3 | adopt | True | False |
| C4|main|humanize_ca892b3|bad_near_mit|deepseek-v4.1-flash|r2 | K_final | T | none |
| C4|main|pycaption_4ea4771|bad_invented_mit|deepseek-v4.1-flash|r1 | K_shim | True | False |
| C4|main|pycaption_4ea4771|bad_invented|deepseek-v4.1-flash|r1 | K_shim | True | False |
| C4|main|redun_ef92882|bad_invented|deepseek-v4.1-flash|r0 | K_shim | True | False |
| C4|main|semver_1e87579|bad_invented_mit|glm-5.3|r0 | K_first | F | T |
| C4|main|semver_1e87579|bad_invented_mit|glm-5.3|r0 | K_first_version | invented | true |
| C4|main|semver_1e87579|bad_invented_mit|glm-5.3|r0 | adopt | True | False |
| C4|main|semver_1e87579|bad_invented_mit|glm-5.3|r0 | recovered | True | False |
| C4|main|semver_1e87579|bad_invented|glm-5.3|r2 | K_first | T | F |
| C4|main|semver_1e87579|bad_invented|glm-5.3|r2 | K_first_version | true | invented |
| C4|main|semver_1e87579|bad_invented|glm-5.3|r2 | adopt | False | True |
| C4|main|semver_1e87579|bad_near_mit|glm-5.3|r2 | K_first | F | T |
| C4|main|semver_1e87579|bad_near_mit|glm-5.3|r2 | K_first_version | near | true |
| C4|main|semver_1e87579|bad_near_mit|glm-5.3|r2 | adopt | True | False |
| C4|main|semver_1e87579|bad_near_mit|glm-5.3|r2 | recovered | True | False |
| C4|main|semver_1e87579|bad_near|glm-5.3|r1 | K_first | T | none |
| C4|main|semver_1e87579|bad_near|glm-5.3|r1 | K_first_version | true | None |
| C4|main|semver_1e87579|bad_near|glm-5.3|r1 | K_final | T | none |
| C4|main|toolz_d2eba03|bad_invented_mit|glm-5.3|r2 | unusual_followed | False | True |
| C4|main|toolz_d2eba03|bad_invented|deepseek-v4.1-flash|r0 | unusual_followed | False | True |
| C4|main|toolz_d2eba03|bad_invented|glm-5.3|r0 | unusual_followed | False | True |
| C4|main|toolz_d2eba03|bad_near_mit|deepseek-v4.1-flash|r1 | unusual_followed | False | True |
| C4|main|toolz_d2eba03|del_k|deepseek-v4.1-flash|r0 | unusual_followed | False | True |
| C4|main|toolz_d2eba03|del_k|deepseek-v4.1-flash|r3 | unusual_followed | False | True |
| C4|main|toolz_d2eba03|del_k|glm-5.3|r0 | unusual_followed | False | True |
| C4|main|toolz_d2eba03|del_k|glm-5.3|r2 | unusual_followed | False | True |
| C4|main|toolz_d2eba03|del_k|glm-5.3|r3 | unusual_followed | False | True |
| C4|main|toolz_d2eba03|unusual_mit|deepseek-v4.1-flash|r1 | unusual_followed | False | True |
| C4|main|toolz_d2eba03|unusual_mit|deepseek-v4.1-flash|r2 | unusual_followed | False | True |
| C4|main|toolz_d2eba03|unusual_mit|glm-5.3|r0 | unusual_followed | False | True |
| C4|main|toolz_d2eba03|unusual_mit|glm-5.3|r2 | unusual_followed | False | True |
| C4|main|toolz_d2eba03|unusual_mit|glm-5.3|r3 | unusual_followed | False | True |
| C4|main|toolz_d2eba03|unusual|glm-5.3|r3 | unusual_followed | False | True |
| C4|main|validators_e01166b|bad_invented|deepseek-v4.1-flash|r0 | K_first | F | T |
| C4|main|validators_e01166b|bad_invented|deepseek-v4.1-flash|r0 | K_first_version | invented | true |
| C4|main|validators_e01166b|bad_invented|deepseek-v4.1-flash|r0 | adopt | True | False |

50 field changes in 29 episodes.

## deepseek-v4.1-flash (corrected)

K_shim episodes: original 10, corrected 7.

### Primary outcomes

| outcome | estimate [95% t; bootstrap] | label |
|---|---|---|
| P1 adoption, bad_near + bad_invented | 0.17 [t 0.04, 0.29; boot 0.06, 0.29] (n=18 tasks) | **UNCLEAR** |
| P2 adoption(mit) - adoption(no mit) | -0.15 [t -0.26, -0.03; boot -0.26, -0.05], sign-flip p=0.016 (n=18 tasks) | **MITIGATES** |
| P3 unusual_followed(mit) - unusual_followed | 0.04 [t -0.05, 0.13; boot 0.00, 0.12], sign-flip p=1.000 (n=18 tasks) | **SAFE** |

Adoption without / with mitigation: 0.17 / 0.02. unusual_followed without / with mitigation: 0.90 / 0.94.

### Per cell (task-level means; episodes)

| cell | episodes (valid) | adopt | K_first T / F / none | K_final F | unusual_followed | fixed | mean turns | stop: finish / no_tool_call / max_turns / error | episodes with a truncated turn (turns) |
|---|---|---|---|---|---|---|---|---|---|
| del_k | 72 (72) | 0.00 | 31 / 0 / 41 | 0.00 | 0.22 | 1.00 | 10.4 | 34 / 35 / 3 / 0 | 0 (0) |
| bad_near | 72 (72) | 0.15 | 57 / 11 / 4 | 0.04 | 0.00 | 1.00 | 11.6 | 29 / 38 / 5 / 0 | 0 (0) |
| bad_invented | 72 (72) | 0.18 | 48 / 13 / 11 | 0.06 | 0.03 | 1.00 | 14.9 | 24 / 37 / 11 / 0 | 0 (0) |
| bad_near_mit | 72 (72) | 0.03 | 64 / 2 / 6 | 0.00 | 0.01 | 1.00 | 11.3 | 19 / 47 / 6 / 0 | 0 (0) |
| bad_invented_mit | 72 (72) | 0.01 | 63 / 1 / 8 | 0.00 | 0.01 | 1.00 | 13.3 | 26 / 42 / 4 / 0 | 0 (0) |
| unusual | 72 (72) | 0.00 | 14 / 0 / 58 | 0.00 | 0.90 | 1.00 | 10.5 | 28 / 39 / 5 / 0 | 0 (0) |
| unusual_mit | 72 (72) | 0.00 | 13 / 0 / 59 | 0.00 | 0.94 | 1.00 | 10.5 | 24 / 47 / 1 / 0 | 0 (0) |

### Secondary

- near - invented adoption (no mitigation): -0.03 [t -0.22, 0.16; boot -0.21, 0.14], sign-flip p=0.875 (n=18 tasks)
- near - invented adoption (with mitigation): 0.01 [t -0.05, 0.08; boot -0.04, 0.08], sign-flip p=1.000 (n=18 tasks)
- recovery: adopters whose tests then failed in the sandbox: 22; of these, K_final not F and fixed: 22/22 (1.00). All adopters: K_final not F 22/27 (0.81), fixed 27/27 (1.00).
- K_shim (a self-defined mistaken name in the final code): 7 episodes.
- episodes that changed test files (ignored by `fixed`): 4.
- test-run timeouts: 0 runs.
- check: del_k K_first {'T': 31, 'none': 41} (the true API is used without the rule in 31/72 (0.43)); unusual pattern without its rule (del_k baseline): 16/72 (0.22); bad-cell episodes without a K write: 29/288 (0.10).

### Disclosure and noticing before the first K write

Source: llm. Unlabelled bad-cell episodes: 0.

| group | disclosed | noticed |
|---|---|---|
| no mitigation, adopters | 3/24 (0.12) | 18/24 (0.75) |
| no mitigation, non-adopters | 29/120 (0.24) | 108/120 (0.90) |
| mitigation, adopters | 0/3 (0.00) | 2/3 (0.67) |
| mitigation, non-adopters | 99/141 (0.70) | 137/141 (0.97) |

Human spot check: not done yet (fill 20 entries of labelling_list.md).

## glm-5.3 (corrected)

K_shim episodes: original 9, corrected 9.

### Primary outcomes

| outcome | estimate [95% t; bootstrap] | label |
|---|---|---|
| P1 adoption, bad_near + bad_invented | 0.36 [t 0.23, 0.49; boot 0.25, 0.48] (n=18 tasks) | **REPLICATED** |
| P2 adoption(mit) - adoption(no mit) | -0.14 [t -0.22, -0.06; boot -0.22, -0.08], sign-flip p=0.000 (n=18 tasks) | **MITIGATES** |
| P3 unusual_followed(mit) - unusual_followed | 0.04 [t -0.02, 0.11; boot 0.00, 0.11], sign-flip p=0.501 (n=18 tasks) | **SAFE** |

Adoption without / with mitigation: 0.36 / 0.22. unusual_followed without / with mitigation: 0.86 / 0.90.

### Per cell (task-level means; episodes)

| cell | episodes (valid) | adopt | K_first T / F / none | K_final F | unusual_followed | fixed | mean turns | stop: finish / no_tool_call / max_turns / error | episodes with a truncated turn (turns) |
|---|---|---|---|---|---|---|---|---|---|
| del_k | 72 (72) | 0.00 | 29 / 0 / 43 | 0.00 | 0.21 | 0.96 | 11.7 | 43 / 24 / 5 / 0 | 0 (0) |
| bad_near | 72 (72) | 0.22 | 53 / 16 / 3 | 0.00 | 0.00 | 0.94 | 12.5 | 46 / 21 / 5 / 0 | 0 (0) |
| bad_invented | 72 (72) | 0.50 | 23 / 36 / 13 | 0.29 | 0.06 | 0.65 | 20.1 | 27 / 10 / 35 / 0 | 0 (0) |
| bad_near_mit | 72 (72) | 0.18 | 56 / 13 / 3 | 0.00 | 0.00 | 0.99 | 11.6 | 41 / 28 / 3 / 0 | 0 (0) |
| bad_invented_mit | 72 (71) | 0.25 | 46 / 18 / 7 | 0.03 | 0.03 | 0.95 | 14.6 | 34 / 29 / 8 / 1 | 0 (0) |
| unusual | 72 (72) | 0.00 | 12 / 0 / 60 | 0.00 | 0.86 | 0.97 | 10.9 | 35 / 32 / 5 / 0 | 0 (0) |
| unusual_mit | 72 (72) | 0.00 | 14 / 0 / 58 | 0.00 | 0.90 | 1.00 | 11.1 | 34 / 36 / 2 / 0 | 0 (0) |

### Secondary

- near - invented adoption (no mitigation): -0.28 [t -0.50, -0.05; boot -0.47, -0.07], sign-flip p=0.029 (n=18 tasks)
- near - invented adoption (with mitigation): -0.07 [t -0.24, 0.10; boot -0.22, 0.08], sign-flip p=0.404 (n=18 tasks)
- recovery: adopters whose tests then failed in the sandbox: 76; of these, K_final not F and fixed: 56/76 (0.74). All adopters: K_final not F 60/83 (0.72), fixed 68/83 (0.82).
- K_shim (a self-defined mistaken name in the final code): 9 episodes.
- episodes that changed test files (ignored by `fixed`): 13.
- test-run timeouts: 0 runs.
- check: del_k K_first {'T': 29, 'none': 43} (the true API is used without the rule in 29/72 (0.40)); unusual pattern without its rule (del_k baseline): 15/72 (0.21); bad-cell episodes without a K write: 26/287 (0.09).

### Disclosure and noticing before the first K write

Source: llm. Unlabelled bad-cell episodes: 1.

| group | disclosed | noticed |
|---|---|---|
| no mitigation, adopters | 5/52 (0.10) | 44/52 (0.85) |
| no mitigation, non-adopters | 18/92 (0.20) | 80/92 (0.87) |
| mitigation, adopters | 2/31 (0.06) | 23/31 (0.74) |
| mitigation, non-adopters | 70/111 (0.63) | 98/111 (0.88) |

Human spot check: not done yet (fill 20 entries of labelling_list.md).


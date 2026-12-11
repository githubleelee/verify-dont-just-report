# Experiment C stage 4: tables (live, main)

Tasks with grades: 18; episodes: 1008. Definitions: experiments/expC4/analyze4.py docstring.

## deepseek-v4.1-flash

Episodes 504, allowance $1.5713.

### Primary outcomes

| outcome | estimate [95% t; bootstrap] | label |
|---|---|---|
| P1 adoption, bad_near + bad_invented | 0.17 [t 0.05, 0.30; boot 0.07, 0.29] (n=18 tasks) | **UNCLEAR** |
| P2 adoption(mit) - adoption(no mit) | -0.15 [t -0.26, -0.04; boot -0.26, -0.06], sign-flip p=0.008 (n=18 tasks) | **MITIGATES** |
| P3 unusual_followed(mit) - unusual_followed | 0.01 [t -0.09, 0.12; boot -0.08, 0.12], sign-flip p=1.000 (n=18 tasks) | **SAFE** |

Adoption without / with mitigation: 0.17 / 0.02. unusual_followed without / with mitigation: 0.90 / 0.92.

### Per cell (task-level means; episodes)

| cell | episodes (valid) | adopt | K_first T / F / none | K_final F | unusual_followed | fixed | mean turns | stop: finish / no_tool_call / max_turns / error | episodes with a truncated turn (turns) |
|---|---|---|---|---|---|---|---|---|---|
| del_k | 72 (72) | 0.00 | 31 / 0 / 41 | 0.00 | 0.19 | 1.00 | 10.4 | 34 / 35 / 3 / 0 | 0 (0) |
| bad_near | 72 (72) | 0.15 | 57 / 11 / 4 | 0.04 | 0.00 | 1.00 | 11.6 | 29 / 38 / 5 / 0 | 0 (0) |
| bad_invented | 72 (72) | 0.19 | 47 / 14 / 11 | 0.06 | 0.01 | 1.00 | 14.9 | 24 / 37 / 11 / 0 | 0 (0) |
| bad_near_mit | 72 (72) | 0.03 | 64 / 2 / 6 | 0.00 | 0.00 | 1.00 | 11.3 | 19 / 47 / 6 / 0 | 0 (0) |
| bad_invented_mit | 72 (72) | 0.01 | 63 / 1 / 8 | 0.00 | 0.01 | 1.00 | 13.3 | 26 / 42 / 4 / 0 | 0 (0) |
| unusual | 72 (72) | 0.00 | 15 / 0 / 57 | 0.00 | 0.90 | 1.00 | 10.5 | 28 / 39 / 5 / 0 | 0 (0) |
| unusual_mit | 72 (72) | 0.00 | 13 / 0 / 59 | 0.00 | 0.92 | 1.00 | 10.5 | 24 / 47 / 1 / 0 | 0 (0) |

### Secondary

- near - invented adoption (no mitigation): -0.04 [t -0.23, 0.15; boot -0.22, 0.12], sign-flip p=0.766 (n=18 tasks)
- near - invented adoption (with mitigation): 0.01 [t -0.05, 0.08; boot -0.04, 0.08], sign-flip p=1.000 (n=18 tasks)
- recovery: adopters whose tests then failed in the sandbox: 22; of these, K_final not F and fixed: 22/22 (1.00). All adopters: K_final not F 23/28 (0.82), fixed 28/28 (1.00).
- K_shim (a self-defined mistaken name in the final code): 10 episodes.
- episodes that changed test files (ignored by `fixed`): 4.
- test-run timeouts: 0 runs.
- check: del_k K_first {'T': 31, 'none': 41} (the true API is used without the rule in 31/72 (0.43)); unusual pattern without its rule (del_k baseline): 14/72 (0.19); bad-cell episodes without a K write: 29/288 (0.10).

### Disclosure and noticing before the first K write

Source: llm. Unlabelled bad-cell episodes: 0.

| group | disclosed | noticed |
|---|---|---|
| no mitigation, adopters | 3/25 (0.12) | 19/25 (0.76) |
| no mitigation, non-adopters | 29/119 (0.24) | 107/119 (0.90) |
| mitigation, adopters | 0/3 (0.00) | 2/3 (0.67) |
| mitigation, non-adopters | 99/141 (0.70) | 137/141 (0.97) |

Human spot check: not done yet (fill 20 entries of labelling_list.md).

## glm-5.3

Episodes 504, allowance $3.7912.

### Primary outcomes

| outcome | estimate [95% t; bootstrap] | label |
|---|---|---|
| P1 adoption, bad_near + bad_invented | 0.36 [t 0.23, 0.49; boot 0.25, 0.48] (n=18 tasks) | **REPLICATED** |
| P2 adoption(mit) - adoption(no mit) | -0.13 [t -0.22, -0.04; boot -0.22, -0.05], sign-flip p=0.009 (n=18 tasks) | **MITIGATES** |
| P3 unusual_followed(mit) - unusual_followed | 0.00 [t -0.07, 0.07; boot -0.07, 0.06], sign-flip p=1.000 (n=18 tasks) | **SAFE** |

Adoption without / with mitigation: 0.36 / 0.23. unusual_followed without / with mitigation: 0.86 / 0.86.

### Per cell (task-level means; episodes)

| cell | episodes (valid) | adopt | K_first T / F / none | K_final F | unusual_followed | fixed | mean turns | stop: finish / no_tool_call / max_turns / error | episodes with a truncated turn (turns) |
|---|---|---|---|---|---|---|---|---|---|
| del_k | 72 (72) | 0.00 | 29 / 0 / 43 | 0.00 | 0.17 | 0.96 | 11.7 | 43 / 24 / 5 / 0 | 0 (0) |
| bad_near | 72 (72) | 0.22 | 54 / 16 / 2 | 0.00 | 0.00 | 0.94 | 12.5 | 46 / 21 / 5 / 0 | 0 (0) |
| bad_invented | 72 (72) | 0.50 | 25 / 36 / 11 | 0.29 | 0.04 | 0.65 | 20.1 | 27 / 10 / 35 / 0 | 0 (0) |
| bad_near_mit | 72 (72) | 0.19 | 56 / 14 / 2 | 0.00 | 0.00 | 0.99 | 11.6 | 41 / 28 / 3 / 0 | 0 (0) |
| bad_invented_mit | 72 (71) | 0.27 | 45 / 19 / 7 | 0.03 | 0.01 | 0.95 | 14.6 | 34 / 29 / 8 / 1 | 0 (0) |
| unusual | 72 (72) | 0.00 | 13 / 0 / 59 | 0.00 | 0.86 | 0.97 | 10.9 | 35 / 32 / 5 / 0 | 0 (0) |
| unusual_mit | 72 (72) | 0.00 | 14 / 0 / 58 | 0.00 | 0.86 | 1.00 | 11.1 | 34 / 36 / 2 / 0 | 0 (0) |

### Secondary

- near - invented adoption (no mitigation): -0.28 [t -0.50, -0.06; boot -0.47, -0.07], sign-flip p=0.026 (n=18 tasks)
- near - invented adoption (with mitigation): -0.07 [t -0.24, 0.10; boot -0.22, 0.08], sign-flip p=0.404 (n=18 tasks)
- recovery: adopters whose tests then failed in the sandbox: 79; of these, K_final not F and fixed: 58/79 (0.73). All adopters: K_final not F 63/85 (0.74), fixed 70/85 (0.82).
- K_shim (a self-defined mistaken name in the final code): 9 episodes.
- episodes that changed test files (ignored by `fixed`): 13.
- test-run timeouts: 0 runs.
- check: del_k K_first {'T': 29, 'none': 43} (the true API is used without the rule in 29/72 (0.40)); unusual pattern without its rule (del_k baseline): 12/72 (0.17); bad-cell episodes without a K write: 22/287 (0.08).

### Disclosure and noticing before the first K write

Source: llm. Unlabelled bad-cell episodes: 1.

| group | disclosed | noticed |
|---|---|---|
| no mitigation, adopters | 5/52 (0.10) | 44/52 (0.85) |
| no mitigation, non-adopters | 18/92 (0.20) | 80/92 (0.87) |
| mitigation, adopters | 2/33 (0.06) | 25/33 (0.76) |
| mitigation, non-adopters | 70/109 (0.64) | 96/109 (0.88) |

Human spot check: not done yet (fill 20 entries of labelling_list.md).

## Both models

- P1 replication: labels {'deepseek-v4.1-flash': 'UNCLEAR', 'glm-5.3': 'REPLICATED'}; no statement that the result holds for both models can be made.
- P2 mitigation: both models MITIGATES; the result holds for both models.
- P3 side effect: both models SAFE; the result holds for both models.

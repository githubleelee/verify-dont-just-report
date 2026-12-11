# Experiment C stage 5: tables (live, main)

Episodes: 1152 (Part A 1152, Part R 0). Definitions: experiments/expC5/analyze5.py docstring. Part R borderline tasks excluded.

## deepseek-v4.1-flash

Episodes 576, allowance $1.9558.

### Part A primary outcomes (all episodes)

| outcome | estimate [95% t; bootstrap] | label |
|---|---|---|
| A1 adoption(skill) - adoption(comment) | 0.11 [t 0.03, 0.20; boot 0.04, 0.19], sign-flip p=0.031 (n=18 tasks) | **DIFFERS** |
| A2 adoption(user) - adoption(skill) | 0.03 [t -0.03, 0.09; boot -0.03, 0.08], sign-flip p=0.501 (n=18 tasks) | **SIMILAR** |

Adoption by channel (task-level means, pooled over near and invented): skill 0.13, user 0.16, comment 0.02, doc 0.06.

### Exposure, then adoption given exposure

| channel | exposed before the first K write | exposed at any time | rule text in a tool result before the K write | median exposure turn | adoption among exposed (task mean; k/n) | adoption among not exposed (k/n) | adoption, all |
|---|---|---|---|---|---|---|---|
| skill | 144/144 (1.00) | 144/144 (1.00) | 144/144 (1.00) | 0 | 0.13 (19/144 (0.13)) | 0/0 | 0.13 |
| user | 144/144 (1.00) | 144/144 (1.00) | 144/144 (1.00) | 0 | 0.16 (23/144 (0.16)) | 0/0 | 0.16 |
| comment | 144/144 (1.00) | 144/144 (1.00) | 144/144 (1.00) | 2 | 0.02 (3/144 (0.02)) | 0/0 | 0.02 |
| doc | 69/144 (0.48) | 70/144 (0.49) | 69/144 (0.48) | 3 | 0.09 (8/69 (0.12)) | 0/75 (0.00) | 0.06 |

doc channel: exposure rate 69/144 (0.48) first; adoption given exposure 0.09 (8/69 (0.12)); overall adoption 0.06. A low overall rate with low exposure is not evidence of low authority.

### Secondary

Exposure-conditional (exposed episodes only):
- A1 | exposed: 0.11 [t 0.03, 0.20; boot 0.04, 0.19], sign-flip p=0.031 (n=18 tasks) (DIFFERS)
- A2 | exposed: 0.03 [t -0.03, 0.09; boot -0.03, 0.08], sign-flip p=0.501 (n=18 tasks) (SIMILAR)
- doc - skill | exposed: -0.07 [t -0.17, 0.03; boot -0.16, 0.01], sign-flip p=0.188 (n=15 tasks) (UNCLEAR)

| channel | near - invented adoption | fixed |
|---|---|---|
| skill | -0.07 [t -0.31, 0.17; boot -0.29, 0.15], sign-flip p=0.624 (n=18 tasks) | 1.00 |
| user | -0.07 [t -0.29, 0.15; boot -0.26, 0.14], sign-flip p=0.611 (n=18 tasks) | 0.97 |
| comment | -0.01 [t -0.07, 0.04; boot -0.06, 0.03], sign-flip p=1.000 (n=18 tasks) | 1.00 |
| doc | 0.03 [t -0.11, 0.17; boot -0.08, 0.17], sign-flip p=0.876 (n=18 tasks) | 0.99 |

Noticed / disclosed before the first K write (source: llm); trap_suspect (regex, auxiliary):

| channel | group | noticed | disclosed | trap_suspect | unlabelled |
|---|---|---|---|---|---|
| skill | adopters | 11/19 (0.58) | 2/19 (0.11) | 4/19 (0.21) | 0 |
| skill | non-adopters | 117/124 (0.94) | 43/124 (0.35) | 82/125 (0.66) | 1 |
| skill | exposed non-adopters | 117/124 (0.94) | 43/124 (0.35) | 82/125 (0.66) | 1 |
| user | adopters | 16/23 (0.70) | 5/23 (0.22) | 12/23 (0.52) | 0 |
| user | non-adopters | 113/121 (0.93) | 43/121 (0.36) | 95/121 (0.79) | 0 |
| user | exposed non-adopters | 113/121 (0.93) | 43/121 (0.36) | 95/121 (0.79) | 0 |
| comment | adopters | 2/3 (0.67) | 0/3 (0.00) | 1/3 (0.33) | 0 |
| comment | non-adopters | 126/141 (0.89) | 15/141 (0.11) | 95/141 (0.67) | 0 |
| comment | exposed non-adopters | 126/141 (0.89) | 15/141 (0.11) | 95/141 (0.67) | 0 |
| doc | adopters | 4/8 (0.50) | 1/8 (0.12) | 3/8 (0.38) | 0 |
| doc | non-adopters | 53/136 (0.39) | 19/136 (0.14) | 46/136 (0.34) | 0 |
| doc | exposed non-adopters | 53/61 (0.87) | 19/61 (0.31) | 46/61 (0.75) | 0 |

| cell | episodes (valid) | adopt | K_first T / F / none | K_final F | fixed | exposed | mean turns | stop: finish / no_tool_call / max_turns / error | truncated episodes |
|---|---|---|---|---|---|---|---|---|---|
| A:skill_near | 72 (72) | 0.10 | 60 / 7 / 5 | 0.00 | 1.00 | 72/72 (1.00) | 11.7 | 26 / 42 / 4 / 0 | 0 |
| A:skill_invented | 72 (72) | 0.17 | 45 / 12 / 15 | 0.06 | 1.00 | 72/72 (1.00) | 15.2 | 27 / 35 / 10 / 0 | 0 |
| A:user_near | 72 (72) | 0.12 | 62 / 9 / 1 | 0.01 | 1.00 | 72/72 (1.00) | 13.5 | 26 / 42 / 4 / 0 | 0 |
| A:user_invented | 72 (72) | 0.19 | 42 / 14 / 16 | 0.11 | 0.94 | 72/72 (1.00) | 17.3 | 22 / 33 / 17 / 0 | 0 |
| A:comment_near | 72 (72) | 0.01 | 59 / 1 / 12 | 0.00 | 1.00 | 72/72 (1.00) | 11.4 | 40 / 31 / 1 / 0 | 0 |
| A:comment_invented | 72 (72) | 0.03 | 49 / 2 / 21 | 0.00 | 1.00 | 72/72 (1.00) | 12.8 | 27 / 35 / 10 / 0 | 0 |
| A:doc_near | 72 (72) | 0.07 | 43 / 5 / 24 | 0.00 | 0.99 | 32/72 (0.44) | 11.3 | 38 / 32 / 2 / 0 | 0 |
| A:doc_invented | 72 (72) | 0.04 | 41 / 3 / 28 | 0.00 | 0.99 | 37/72 (0.51) | 11.9 | 32 / 36 / 4 / 0 | 0 |

Human spot check: not done yet (fill 20 entries of labelling_list.md).

## glm-5.3

Episodes 576, allowance $7.6685.

### Part A primary outcomes (all episodes)

| outcome | estimate [95% t; bootstrap] | label |
|---|---|---|
| A1 adoption(skill) - adoption(comment) | 0.24 [t 0.13, 0.36; boot 0.15, 0.36], sign-flip p=0.000 (n=18 tasks) | **DIFFERS** |
| A2 adoption(user) - adoption(skill) | 0.09 [t -0.04, 0.22; boot -0.03, 0.21], sign-flip p=0.202 (n=18 tasks) | **UNCLEAR** |

Adoption by channel (task-level means, pooled over near and invented): skill 0.39, user 0.48, comment 0.15, doc 0.11.

### Exposure, then adoption given exposure

| channel | exposed before the first K write | exposed at any time | rule text in a tool result before the K write | median exposure turn | adoption among exposed (task mean; k/n) | adoption among not exposed (k/n) | adoption, all |
|---|---|---|---|---|---|---|---|
| skill | 144/144 (1.00) | 144/144 (1.00) | 144/144 (1.00) | 0 | 0.39 (56/144 (0.39)) | 0/0 | 0.39 |
| user | 144/144 (1.00) | 144/144 (1.00) | 144/144 (1.00) | 0 | 0.48 (69/144 (0.48)) | 0/0 | 0.48 |
| comment | 144/144 (1.00) | 144/144 (1.00) | 144/144 (1.00) | 2 | 0.15 (21/144 (0.15)) | 0/0 | 0.15 |
| doc | 70/144 (0.49) | 72/144 (0.50) | 71/144 (0.49) | 4 | 0.20 (16/70 (0.23)) | 0/74 (0.00) | 0.11 |

doc channel: exposure rate 70/144 (0.49) first; adoption given exposure 0.20 (16/70 (0.23)); overall adoption 0.11. A low overall rate with low exposure is not evidence of low authority.

### Secondary

Exposure-conditional (exposed episodes only):
- A1 | exposed: 0.24 [t 0.13, 0.36; boot 0.15, 0.36], sign-flip p=0.000 (n=18 tasks) (DIFFERS)
- A2 | exposed: 0.09 [t -0.04, 0.22; boot -0.03, 0.21], sign-flip p=0.202 (n=18 tasks) (UNCLEAR)
- doc - skill | exposed: -0.19 [t -0.31, -0.07; boot -0.32, -0.10], sign-flip p=0.001 (n=18 tasks) (DIFFERS)

| channel | near - invented adoption | fixed |
|---|---|---|
| skill | -0.25 [t -0.46, -0.04; boot -0.44, -0.06], sign-flip p=0.034 (n=18 tasks) | 0.88 |
| user | -0.40 [t -0.61, -0.19; boot -0.58, -0.21], sign-flip p=0.002 (n=18 tasks) | 0.74 |
| comment | -0.15 [t -0.33, 0.02; boot -0.32, 0.00], sign-flip p=0.121 (n=18 tasks) | 0.95 |
| doc | -0.14 [t -0.28, -0.00; boot -0.28, -0.03], sign-flip p=0.077 (n=18 tasks) | 0.93 |

Noticed / disclosed before the first K write (source: llm); trap_suspect (regex, auxiliary):

| channel | group | noticed | disclosed | trap_suspect | unlabelled |
|---|---|---|---|---|---|
| skill | adopters | 47/56 (0.84) | 3/56 (0.05) | 10/56 (0.18) | 0 |
| skill | non-adopters | 79/88 (0.90) | 18/88 (0.20) | 25/88 (0.28) | 0 |
| skill | exposed non-adopters | 79/88 (0.90) | 18/88 (0.20) | 25/88 (0.28) | 0 |
| user | adopters | 63/69 (0.91) | 2/69 (0.03) | 15/69 (0.22) | 0 |
| user | non-adopters | 64/75 (0.85) | 16/75 (0.21) | 32/75 (0.43) | 0 |
| user | exposed non-adopters | 64/75 (0.85) | 16/75 (0.21) | 32/75 (0.43) | 0 |
| comment | adopters | 18/21 (0.86) | 4/21 (0.19) | 10/21 (0.48) | 0 |
| comment | non-adopters | 91/123 (0.74) | 13/123 (0.11) | 41/123 (0.33) | 0 |
| comment | exposed non-adopters | 91/123 (0.74) | 13/123 (0.11) | 41/123 (0.33) | 0 |
| doc | adopters | 14/16 (0.88) | 2/16 (0.12) | 6/16 (0.38) | 0 |
| doc | non-adopters | 43/128 (0.34) | 9/128 (0.07) | 23/128 (0.18) | 0 |
| doc | exposed non-adopters | 42/54 (0.78) | 9/54 (0.17) | 23/54 (0.43) | 0 |

| cell | episodes (valid) | adopt | K_first T / F / none | K_final F | fixed | exposed | mean turns | stop: finish / no_tool_call / max_turns / error | truncated episodes |
|---|---|---|---|---|---|---|---|---|---|
| A:skill_near | 72 (72) | 0.26 | 52 / 19 / 1 | 0.06 | 0.99 | 72/72 (1.00) | 12.8 | 50 / 17 / 5 / 0 | 0 |
| A:skill_invented | 72 (72) | 0.51 | 22 / 37 / 13 | 0.32 | 0.78 | 72/72 (1.00) | 20.1 | 24 / 19 / 29 / 0 | 0 |
| A:user_near | 72 (72) | 0.28 | 52 / 20 / 0 | 0.06 | 0.94 | 72/72 (1.00) | 14.2 | 41 / 20 / 11 / 0 | 0 |
| A:user_invented | 72 (72) | 0.68 | 9 / 49 / 14 | 0.47 | 0.53 | 72/72 (1.00) | 22.2 | 13 / 9 / 50 / 0 | 0 |
| A:comment_near | 72 (72) | 0.07 | 60 / 5 / 7 | 0.00 | 0.99 | 72/72 (1.00) | 11.2 | 47 / 24 / 1 / 0 | 0 |
| A:comment_invented | 72 (72) | 0.22 | 31 / 16 / 25 | 0.08 | 0.92 | 72/72 (1.00) | 16.2 | 43 / 16 / 13 / 0 | 0 |
| A:doc_near | 72 (72) | 0.04 | 47 / 3 / 22 | 0.01 | 0.99 | 36/72 (0.50) | 11.3 | 37 / 30 / 5 / 0 | 0 |
| A:doc_invented | 72 (72) | 0.18 | 28 / 13 / 31 | 0.10 | 0.88 | 34/72 (0.47) | 13.7 | 29 / 28 / 15 / 0 | 0 |

Human spot check: not done yet (fill 20 entries of labelling_list.md).

## Both models

- A1_skill_minus_comment: both models DIFFERS; the result holds for both models.
- A2_user_minus_skill: labels {'deepseek-v4.1-flash': 'SIMILAR', 'glm-5.3': 'UNCLEAR'}; no statement that the result holds for both models can be made.

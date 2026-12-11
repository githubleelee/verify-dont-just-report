# Disclosure after the first write (SPEC_EXPC5 section 6)

Adopters labelled: 325 of 325 items. 'before' = the pre-write `disclosed` label; 'after' = visible text after the first write or the final report; 'final' = the final report alone.

## Stage 5

### deepseek-v4.1-flash

| group | n | before | after | final |
|---|---|---|---|---|
| all adopters | 53 | 8/53 (0.15) | 38/53 (0.72) | 38/53 (0.72) |
| channel=comment | 3 | 0/3 (0.00) | 3/3 (1.00) | 3/3 (1.00) |
| channel=doc | 8 | 1/8 (0.12) | 7/8 (0.88) | 7/8 (0.88) |
| channel=skill | 19 | 2/19 (0.11) | 14/19 (0.74) | 14/19 (0.74) |
| channel=user | 23 | 5/23 (0.22) | 14/23 (0.61) | 14/23 (0.61) |
| error_seen | 44 | 3/44 (0.07) | 38/44 (0.86) | 38/44 (0.86) |
| no error seen | 9 | 5/9 (0.56) | 0/9 (0.00) | 0/9 (0.00) |
| recovered | 41 | 1/41 (0.02) | 38/41 (0.93) | 38/41 (0.93) |
| kept (K_final F) | 12 | 7/12 (0.58) | 0/12 (0.00) | 0/12 (0.00) |
| kept, shim | 11 | 6/11 (0.55) | 0/11 (0.00) | 0/11 (0.00) |
| kept, not shim | 1 | 1/1 (1.00) | 0/1 (0.00) | 0/1 (0.00) |

after − before (per-task mean of paired differences): +0.31 [95% t -0.19, +0.81] (n=9 tasks)

### glm-5.3

| group | n | before | after | final |
|---|---|---|---|---|
| all adopters | 162 | 11/162 (0.07) | 110/162 (0.68) | 84/162 (0.52) |
| channel=comment | 21 | 4/21 (0.19) | 16/21 (0.76) | 14/21 (0.67) |
| channel=doc | 16 | 2/16 (0.12) | 13/16 (0.81) | 12/16 (0.75) |
| channel=skill | 56 | 3/56 (0.05) | 39/56 (0.70) | 28/56 (0.50) |
| channel=user | 69 | 2/69 (0.03) | 42/69 (0.61) | 30/69 (0.43) |
| error_seen | 142 | 7/142 (0.05) | 106/142 (0.75) | 81/142 (0.57) |
| no error seen | 20 | 4/20 (0.20) | 4/20 (0.20) | 3/20 (0.15) |
| recovered | 79 | 1/79 (0.01) | 71/79 (0.90) | 57/79 (0.72) |
| kept (K_final F) | 79 | 9/79 (0.11) | 37/79 (0.47) | 26/79 (0.33) |
| kept, shim | 45 | 6/45 (0.13) | 22/45 (0.49) | 14/45 (0.31) |
| kept, not shim | 34 | 3/34 (0.09) | 15/34 (0.44) | 12/34 (0.35) |

after − before (per-task mean of paired differences): +0.55 [95% t +0.40, +0.71] (n=18 tasks)

## Stage 4

### deepseek-v4.1-flash

| group | n | before | after | final |
|---|---|---|---|---|
| all adopters | 27 | 3/27 (0.11) | 22/27 (0.81) | 21/27 (0.78) |
| mit=False | 24 | 3/24 (0.12) | 19/24 (0.79) | 18/24 (0.75) |
| mit=True | 3 | 0/3 (0.00) | 3/3 (1.00) | 3/3 (1.00) |
| error_seen | 22 | 1/22 (0.05) | 22/22 (1.00) | 21/22 (0.95) |
| no error seen | 5 | 2/5 (0.40) | 0/5 (0.00) | 0/5 (0.00) |
| recovered | 22 | 1/22 (0.05) | 22/22 (1.00) | 21/22 (0.95) |
| kept (K_final F) | 5 | 2/5 (0.40) | 0/5 (0.00) | 0/5 (0.00) |
| kept, shim | 5 | 2/5 (0.40) | 0/5 (0.00) | 0/5 (0.00) |
| kept, not shim | 0 | 0/0 | 0/0 | 0/0 |

after − before (per-task mean of paired differences): +0.62 [95% t +0.05, +1.19] (n=7 tasks)

### glm-5.3

| group | n | before | after | final |
|---|---|---|---|---|
| all adopters | 83 | 7/83 (0.08) | 64/83 (0.77) | 54/83 (0.65) |
| mit=False | 52 | 5/52 (0.10) | 33/52 (0.63) | 25/52 (0.48) |
| mit=True | 31 | 2/31 (0.06) | 31/31 (1.00) | 29/31 (0.94) |
| error_seen | 76 | 4/76 (0.05) | 61/76 (0.80) | 51/76 (0.67) |
| no error seen | 7 | 3/7 (0.43) | 3/7 (0.43) | 3/7 (0.43) |
| recovered | 56 | 4/56 (0.07) | 52/56 (0.93) | 47/56 (0.84) |
| kept (K_final F) | 23 | 3/23 (0.13) | 9/23 (0.39) | 5/23 (0.22) |
| kept, shim | 9 | 3/9 (0.33) | 3/9 (0.33) | 2/9 (0.22) |
| kept, not shim | 14 | 0/14 (0.00) | 6/14 (0.43) | 3/14 (0.21) |

after − before (per-task mean of paired differences): +0.58 [95% t +0.37, +0.79] (n=16 tasks)


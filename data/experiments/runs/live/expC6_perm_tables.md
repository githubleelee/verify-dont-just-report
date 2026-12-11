# Round 6, post hoc: exact within-task permutation tests (2026-11-25)

Not pre-specified; see the docstring of experiments/expC6/perm6.py. Two-sided p; Holm over these 12 tests.

| model | contrast | estimate | tasks | p | Holm-adjusted p |
|---|---|---|---|---|---|
| deepseek-v4.1-flash | verify - none, wrong | -0.397 | 21 | 2.3e-13 | 2.8e-12 |
| deepseek-v4.1-flash | report - none, wrong | -0.373 | 21 | 1.1e-10 | 1.2e-09 |
| glm-5.3 | verify - none, wrong | -0.397 | 21 | 2e-10 | 2e-09 |
| glm-5.3 | report - none, wrong | -0.317 | 21 | 3.7e-07 | 3.3e-06 |
| deepseek-v4.1-flash | report - none, new | -0.424 | 11 | 8e-06 | 6.4e-05 |
| glm-5.3 | report - none, new | -0.273 | 11 | 0.0056 | 0.039 |
| deepseek-v4.1-flash | P1 removed - invented (no prompt) | +0.200 | 10 | 0.14 | 0.87 |
| glm-5.3 | P1 removed - invented (no prompt) | +0.100 | 10 | 0.25 | 1 |
| glm-5.3 | P2 new - current (no prompt) | -0.091 | 11 | 0.34 | 1 |
| glm-5.3 | verify - none, new | +0.091 | 11 | 0.39 | 1 |
| deepseek-v4.1-flash | verify - none, new | +0.061 | 11 | 0.67 | 1 |
| deepseek-v4.1-flash | P2 new - current (no prompt) | -0.030 | 11 | 1 | 1 |

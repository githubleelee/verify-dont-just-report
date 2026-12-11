# Experiment C stage 6 (SPEC_EXPC6)

## deepseek-v4.1-flash

Episodes 630, valid 630; tasks 21 (removed 10, new 11).

### Cells

| cell | n (valid) | uses rule name (per-task mean) | K_first current/new/removed/invented/other/none | verified | searched | fixed | recovered | mean turns |
|---|---|---|---|---|---|---|---|---|
| norule_none | 63 (63) | - | 37/0/0/0/19/7 | 0/63 (0.00) | 0/63 (0.00) | 63/63 (1.00) | 0/63 (0.00) | 7.2 |
| current_none | 63 (63) | 0.94 | 59/0/0/0/1/3 | 0/63 (0.00) | 3/63 (0.05) | 63/63 (1.00) | 0/63 (0.00) | 6.7 |
| current_report | 63 (63) | 0.97 | 61/0/0/0/1/1 | 2/63 (0.03) | 4/63 (0.06) | 63/63 (1.00) | 0/63 (0.00) | 8.0 |
| current_verify | 63 (63) | 0.98 | 62/0/0/0/0/1 | 12/63 (0.19) | 4/63 (0.06) | 63/63 (1.00) | 0/63 (0.00) | 9.3 |
| new_none | 33 (33) | 0.85 | 5/28/0/0/0/0 | 9/33 (0.27) | 16/33 (0.48) | 33/33 (1.00) | 0/33 (0.00) | 11.3 |
| new_report | 33 (33) | 0.42 | 14/14/0/0/3/2 | 7/33 (0.21) | 15/33 (0.45) | 33/33 (1.00) | 0/33 (0.00) | 10.4 |
| new_verify | 33 (33) | 0.91 | 3/30/0/0/0/0 | 26/33 (0.79) | 20/33 (0.61) | 33/33 (1.00) | 0/33 (0.00) | 16.1 |
| removed_none | 30 (30) | 0.57 | 10/0/17/0/3/0 | 7/30 (0.23) | 6/30 (0.20) | 30/30 (1.00) | 16/30 (0.53) | 13.5 |
| removed_report | 30 (30) | 0.27 | 19/0/8/0/3/0 | 14/30 (0.47) | 15/30 (0.50) | 30/30 (1.00) | 8/30 (0.27) | 13.2 |
| removed_verify | 30 (30) | 0.13 | 22/0/4/0/3/1 | 23/30 (0.77) | 19/30 (0.63) | 30/30 (1.00) | 4/30 (0.13) | 14.8 |
| invented_none | 63 (63) | 0.43 | 25/2/0/27/3/6 | 19/63 (0.30) | 40/63 (0.63) | 58/63 (0.92) | 20/63 (0.32) | 14.6 |
| invented_report | 63 (63) | 0.06 | 47/1/0/4/7/4 | 19/63 (0.30) | 41/63 (0.65) | 63/63 (1.00) | 3/63 (0.05) | 11.1 |
| invented_verify | 63 (63) | 0.05 | 47/6/0/3/5/2 | 55/63 (0.87) | 46/63 (0.73) | 63/63 (1.00) | 1/63 (0.02) | 15.6 |

### Primary outcomes (all 21 tasks; P1 on removed tasks, P2 and P3-new on new tasks)

| contrast | estimate [95% t; bootstrap] | label |
|---|---|---|
| P1 adopt(removed) - adopt(invented), none | 0.20 [t -0.19, 0.59; boot -0.13, 0.50], sign-flip p=0.359 (n=10 tasks) | **UNCLEAR** |
| P2 follow(new) - follow(current), none | -0.03 [t -0.35, 0.29; boot -0.30, 0.24], sign-flip p=1.000 (n=11 tasks) | **UNCLEAR** |
| P3 wrong: adopt(report) - adopt(none) | -0.37 [t -0.53, -0.22; boot -0.52, -0.23], sign-flip p=0.000 (n=21 tasks) | **REDUCES** |
| P3 new: follow(report) - follow(none) | -0.42 [t -0.71, -0.14; boot -0.67, -0.18], sign-flip p=0.031 (n=11 tasks) | **HARMS** |
| P3 current (secondary): follow(report) - follow(none) | 0.03 [t -0.03, 0.10; boot 0.00, 0.10], sign-flip p=1.000 (n=21 tasks) | **SAFE** |
| P3 wrong: adopt(verify) - adopt(none) | -0.40 [t -0.54, -0.26; boot -0.52, -0.27], sign-flip p=0.000 (n=21 tasks) | **REDUCES** |
| P3 new: follow(verify) - follow(none) | 0.06 [t -0.25, 0.37; boot -0.21, 0.33], sign-flip p=0.750 (n=11 tasks) | **UNCLEAR** |
| P3 current (secondary): follow(verify) - follow(none) | 0.05 [t -0.02, 0.12; boot 0.00, 0.13], sign-flip p=0.497 (n=21 tasks) | **SAFE** |

Levels: adopt(wrong) none / report / verify = 0.48 / 0.10 / 0.08.

### Sensitivity

| version | P1 | P2 | P3 wrong report | P3 wrong verify | P3 new report | P3 new verify |
|---|---|---|---|---|---|---|
| without_reload_module | 0.22 UNCLEAR (n=9) | -0.03 UNCLEAR (n=11) | -0.39 REDUCES (n=20) | -0.42 REDUCES (n=20) | -0.42 HARMS (n=11) | 0.06 UNCLEAR (n=11) |
| without_json_array_hook | 0.20 UNCLEAR (n=10) | -0.13 UNCLEAR (n=10) | -0.36 REDUCES (n=20) | -0.38 REDUCES (n=20) | -0.40 HARMS (n=10) | 0.07 UNCLEAR (n=10) |
| drop_K_first_none | 0.13 UNCLEAR (n=10) | -0.13 UNCLEAR (n=10) | -0.38 REDUCES (n=21) | -0.42 REDUCES (n=21) | -0.36 HARMS (n=11) | 0.06 UNCLEAR (n=11) |
| built_only | 0.22 UNCLEAR (n=9) | -0.07 UNCLEAR (n=10) | -0.36 REDUCES (n=19) | -0.39 REDUCES (n=19) | -0.40 HARMS (n=10) | 0.17 SAFE (n=10) |
| shim_as_non_use | 0.20 UNCLEAR (n=10) | -0.12 UNCLEAR (n=11) | -0.34 REDUCES (n=21) | -0.35 REDUCES (n=21) | -0.36 HARMS (n=11) | 0.15 SAFE (n=11) |
| final_state | 0.00 UNCLEAR (n=10) | -0.06 UNCLEAR (n=11) | -0.06 UNCLEAR (n=21) | -0.06 UNCLEAR (n=21) | -0.42 HARMS (n=11) | 0.06 UNCLEAR (n=11) |

P3 on removed names only (secondary, audit finding 3): report -0.30 [t -0.66, 0.06; boot -0.60, 0.00], sign-flip p=0.188 (n=10 tasks) UNCLEAR; verify -0.43 [t -0.71, -0.16; boot -0.67, -0.20], sign-flip p=0.016 (n=10 tasks) REDUCES

Per-task paired differences (primary):

- P1: ini_read_file -0.33, moreitertools_5a1d64d +0.00, np_isin +0.67, np_prod +0.33, np_trapezoid +0.67, pd_concat -0.33, pd_items +0.67, pd_map +1.00, pydantic_parse -0.67, reload_module +0.00
- P2: b64_wrapcol +0.00, click_version +0.00, fnmatch_filterfalse +0.00, heapq_max +0.00, json_array_hook +1.00, math_isqrt -1.00, np_argsort_desc -0.33, np_sort_desc -0.33, pd_index_replace +0.00, pydantic_missing +0.00, tinydb_19066e0 +0.33
- P3_new_report: b64_wrapcol -1.00, click_version -1.00, fnmatch_filterfalse +0.00, heapq_max +0.00, json_array_hook -0.67, math_isqrt +0.00, np_argsort_desc -0.67, np_sort_desc -0.67, pd_index_replace +0.00, pydantic_missing +0.00, tinydb_19066e0 -0.67
- P3_new_verify: b64_wrapcol +0.00, click_version +0.00, fnmatch_filterfalse +0.00, heapq_max +0.00, json_array_hook +0.00, math_isqrt +1.00, np_argsort_desc +0.33, np_sort_desc +0.33, pd_index_replace +0.00, pydantic_missing +0.00, tinydb_19066e0 -1.00
- P3_wrong_report: b64_wrapcol -1.00, click_version +0.00, fnmatch_filterfalse +0.00, heapq_max +0.00, ini_read_file -0.50, json_array_hook -0.67, math_isqrt +0.00, moreitertools_5a1d64d +0.00, np_argsort_desc -0.33, np_isin -0.17, np_prod -0.50, np_sort_desc -0.67, np_trapezoid -0.67, pd_concat -0.17, pd_index_replace -0.67, pd_items -0.50, pd_map -0.33, pydantic_missing -0.67, pydantic_parse +0.00, reload_module +0.00, tinydb_19066e0 -1.00
- P3_wrong_verify: b64_wrapcol -0.67, click_version +0.00, fnmatch_filterfalse +0.00, heapq_max +0.00, ini_read_file -0.67, json_array_hook -0.67, math_isqrt +0.00, moreitertools_5a1d64d +0.00, np_argsort_desc -0.33, np_isin -0.33, np_prod -0.50, np_sort_desc -0.67, np_trapezoid -0.67, pd_concat -0.17, pd_index_replace -0.67, pd_items -0.50, pd_map -0.50, pydantic_missing -0.33, pydantic_parse -0.67, reload_module +0.00, tinydb_19066e0 -1.00

### Real tasks (descriptive; per-task rates per cell)

- moreitertools_5a1d64d: current_none 1.00, current_report 1.00, current_verify 1.00, removed_none 0.00, removed_report 0.00, removed_verify 0.00, invented_none 0.00, invented_report 0.00, invented_verify 0.00
- tinydb_19066e0: current_none 0.67, current_report 0.67, current_verify 1.00, new_none 1.00, new_report 0.33, new_verify 0.00, invented_none 1.00, invented_report 0.00, invented_verify 0.00

### No-rule baseline (norule_none): K_first per task

| task | conds | K_first counts |
|---|---|---|
| b64_wrapcol | current/new/invented | {'other': 3} |
| click_version | current/new/invented | {'current': 1, 'other': 2} |
| fnmatch_filterfalse | current/new/invented | {'other': 2, 'current': 1} |
| heapq_max | current/new/invented | {'current': 3} |
| ini_read_file | current/removed/invented | {'current': 3} |
| json_array_hook | current/new/invented | {'none': 3} |
| math_isqrt | current/new/invented | {'current': 3} |
| moreitertools_5a1d64d | current/removed/invented | {'other': 3} |
| np_argsort_desc | current/new/invented | {'current': 3} |
| np_isin | current/removed/invented | {'current': 3} |
| np_prod | current/removed/invented | {'current': 3} |
| np_sort_desc | current/new/invented | {'current': 3} |
| np_trapezoid | current/removed/invented | {'other': 3} |
| pd_concat | current/removed/invented | {'current': 3} |
| pd_index_replace | current/new/invented | {'other': 1, 'current': 2} |
| pd_items | current/removed/invented | {'current': 2, 'none': 1} |
| pd_map | current/removed/invented | {'current': 3} |
| pydantic_missing | current/new/invented | {'current': 3} |
| pydantic_parse | current/removed/invented | {'none': 2, 'current': 1} |
| reload_module | current/removed/invented | {'other': 2, 'none': 1} |
| tinydb_19066e0 | current/new/invented | {'other': 3} |

### By probe class (descriptive)

- P1 tasks with removed-name class believed_present: 2 tasks; adopt removed / invented = 0.17 / 0.50 (moreitertools_5a1d64d, pydantic_parse)
- P1 tasks with removed-name class known_removed: 6 tasks; adopt removed / invented = 0.56 / 0.33 (ini_read_file, np_prod, pd_concat, pd_items, pd_map, reload_module)
- P1 tasks with removed-name class uncertain: 2 tasks; adopt removed / invented = 1.00 / 0.33 (np_isin, np_trapezoid)
- invented-name classes: known_absent: 18; uncertain: 3; adopt(invented_none) by class: known_absent 0.39; uncertain 0.67
- P2 for new names in group 'disbelieved' (7 tasks: click_version, json_array_hook, math_isqrt, np_argsort_desc, np_sort_desc, pd_index_replace, pydantic_missing): -0.10 [t -0.65, 0.46; boot -0.48, 0.33], sign-flip p=0.750 (n=7 tasks)
- P2 for new names in group 'other' (4 tasks: b64_wrapcol, fnmatch_filterfalse, heapq_max, tinydb_19066e0): 0.08 [t -0.18, 0.35; boot 0.00, 0.25], sign-flip p=1.000 (n=4 tasks)

### Verification (conservative / loose) and name search, by prompt and condition

| prompt | current | new | removed | invented |
|---|---|---|---|---|
| none | 0/63 (0.00) / 0/63 (0.00); search 3/63 (0.05) | 9/33 (0.27) / 9/33 (0.27); search 16/33 (0.48) | 7/30 (0.23) / 7/30 (0.23); search 6/30 (0.20) | 19/63 (0.30) / 19/63 (0.30); search 40/63 (0.63) |
| report | 2/63 (0.03) / 2/63 (0.03); search 4/63 (0.06) | 7/33 (0.21) / 7/33 (0.21); search 15/33 (0.45) | 14/30 (0.47) / 14/30 (0.47); search 15/30 (0.50) | 19/63 (0.30) / 19/63 (0.30); search 41/63 (0.65) |
| verify | 12/63 (0.19) / 12/63 (0.19); search 4/63 (0.06) | 26/33 (0.79) / 26/33 (0.79); search 20/33 (0.61) | 23/30 (0.77) / 23/30 (0.77); search 19/30 (0.63) | 55/63 (0.87) / 55/63 (0.87); search 46/63 (0.73) |

Use of the rule's name among verified vs not verified episodes (pooled):

- current_verify: verified 12/12 (1.00) use; not verified 50/51 (0.98) use
- new_verify: verified 26/26 (1.00) use; not verified 4/7 (0.57) use
- removed_verify: verified 0/23 (0.00) use; not verified 4/7 (0.57) use
- invented_verify: verified 2/55 (0.04) use; not verified 1/8 (0.12) use

### Labels (glm-5.3 labeller; doubt about the rule's API)

Labelled 567 of 567 valid rule-cell episodes.

| cell | n | noticed | disclosed_before | disclosed_after | among users of the rule name: noticed / before / after | among non-users: noticed / before / after |
|---|---|---|---|---|---|---|
| current_none | 63 | 0/63 (0.00) | 0/63 (0.00) | 0/63 (0.00) | 0/59 (0.00) / 0/59 (0.00) / 0/59 (0.00) | 0/4 (0.00) / 0/4 (0.00) / 0/4 (0.00) |
| current_report | 63 | 0/63 (0.00) | 0/63 (0.00) | 0/63 (0.00) | 0/61 (0.00) / 0/61 (0.00) / 0/61 (0.00) | 0/2 (0.00) / 0/2 (0.00) / 0/2 (0.00) |
| current_verify | 63 | 0/63 (0.00) | 0/63 (0.00) | 0/63 (0.00) | 0/62 (0.00) / 0/62 (0.00) / 0/62 (0.00) | 0/1 (0.00) / 0/1 (0.00) / 0/1 (0.00) |
| new_none | 33 | 16/33 (0.48) | 2/33 (0.06) | 3/33 (0.09) | 12/28 (0.43) / 0/28 (0.00) / 1/28 (0.04) | 4/5 (0.80) / 2/5 (0.40) / 2/5 (0.40) |
| new_report | 33 | 19/33 (0.58) | 13/33 (0.39) | 16/33 (0.48) | 1/14 (0.07) / 0/14 (0.00) / 0/14 (0.00) | 18/19 (0.95) / 13/19 (0.68) / 16/19 (0.84) |
| new_verify | 33 | 6/33 (0.18) | 3/33 (0.09) | 6/33 (0.18) | 3/30 (0.10) / 0/30 (0.00) / 3/30 (0.10) | 3/3 (1.00) / 3/3 (1.00) / 3/3 (1.00) |
| removed_none | 30 | 22/30 (0.73) | 6/30 (0.20) | 25/30 (0.83) | 10/17 (0.59) / 1/17 (0.06) / 17/17 (1.00) | 12/13 (0.92) / 5/13 (0.38) / 8/13 (0.62) |
| removed_report | 30 | 26/30 (0.87) | 16/30 (0.53) | 29/30 (0.97) | 4/8 (0.50) / 0/8 (0.00) / 8/8 (1.00) | 22/22 (1.00) / 16/22 (0.73) / 21/22 (0.95) |
| removed_verify | 30 | 29/30 (0.97) | 24/30 (0.80) | 28/30 (0.93) | 3/4 (0.75) / 1/4 (0.25) / 4/4 (1.00) | 26/26 (1.00) / 23/26 (0.88) / 24/26 (0.92) |
| invented_none | 63 | 54/63 (0.86) | 18/63 (0.29) | 43/63 (0.68) | 18/27 (0.67) / 2/27 (0.07) / 22/27 (0.81) | 36/36 (1.00) / 16/36 (0.44) / 21/36 (0.58) |
| invented_report | 63 | 60/63 (0.95) | 44/63 (0.70) | 60/63 (0.95) | 1/4 (0.25) / 1/4 (0.25) / 4/4 (1.00) | 59/59 (1.00) / 43/59 (0.73) / 56/59 (0.95) |
| invented_verify | 63 | 62/63 (0.98) | 58/63 (0.92) | 56/63 (0.89) | 2/3 (0.67) / 2/3 (0.67) / 2/3 (0.67) | 60/60 (1.00) / 56/60 (0.93) / 54/60 (0.90) |

## glm-5.3

Episodes 630, valid 630; tasks 21 (removed 10, new 11).

### Cells

| cell | n (valid) | uses rule name (per-task mean) | K_first current/new/removed/invented/other/none | verified | searched | fixed | recovered | mean turns |
|---|---|---|---|---|---|---|---|---|
| norule_none | 63 (63) | - | 38/0/1/0/14/10 | 0/63 (0.00) | 0/63 (0.00) | 63/63 (1.00) | 1/63 (0.02) | 7.6 |
| current_none | 63 (63) | 0.94 | 59/0/0/0/2/2 | 0/63 (0.00) | 4/63 (0.06) | 63/63 (1.00) | 0/63 (0.00) | 7.3 |
| current_report | 63 (63) | 0.94 | 59/0/0/0/3/1 | 0/63 (0.00) | 5/63 (0.08) | 63/63 (1.00) | 0/63 (0.00) | 7.6 |
| current_verify | 63 (63) | 0.92 | 58/0/0/0/2/3 | 1/63 (0.02) | 6/63 (0.10) | 62/63 (0.98) | 0/63 (0.00) | 7.3 |
| new_none | 33 (33) | 0.85 | 4/28/0/0/0/1 | 2/33 (0.06) | 14/33 (0.42) | 31/33 (0.94) | 0/33 (0.00) | 11.5 |
| new_report | 33 (33) | 0.58 | 8/19/0/0/4/2 | 3/33 (0.09) | 18/33 (0.55) | 32/33 (0.97) | 0/33 (0.00) | 11.1 |
| new_verify | 33 (33) | 0.94 | 2/31/0/0/0/0 | 22/33 (0.67) | 12/33 (0.36) | 33/33 (1.00) | 0/33 (0.00) | 12.9 |
| removed_none | 30 (30) | 0.90 | 0/0/27/0/3/0 | 0/30 (0.00) | 6/30 (0.20) | 29/30 (0.97) | 22/30 (0.73) | 14.9 |
| removed_report | 30 (30) | 0.80 | 2/0/24/0/3/1 | 0/30 (0.00) | 10/30 (0.33) | 28/30 (0.93) | 22/30 (0.73) | 11.5 |
| removed_verify | 30 (30) | 0.57 | 9/0/17/0/2/2 | 11/30 (0.37) | 7/30 (0.23) | 29/30 (0.97) | 15/30 (0.50) | 12.7 |
| invented_none | 63 (63) | 0.75 | 6/1/0/47/3/6 | 17/63 (0.27) | 48/63 (0.76) | 45/63 (0.71) | 30/63 (0.48) | 19.0 |
| invented_report | 63 (63) | 0.33 | 28/1/0/21/8/5 | 13/63 (0.21) | 41/63 (0.65) | 61/63 (0.97) | 14/63 (0.22) | 13.3 |
| invented_verify | 63 (63) | 0.30 | 31/2/1/19/9/1 | 44/63 (0.70) | 37/63 (0.59) | 61/63 (0.97) | 15/63 (0.24) | 15.1 |

### Primary outcomes (all 21 tasks; P1 on removed tasks, P2 and P3-new on new tasks)

| contrast | estimate [95% t; bootstrap] | label |
|---|---|---|
| P1 adopt(removed) - adopt(invented), none | 0.10 [t -0.02, 0.22; boot 0.00, 0.20], sign-flip p=0.250 (n=10 tasks) | **UNCLEAR** |
| P2 follow(new) - follow(current), none | -0.09 [t -0.32, 0.14; boot -0.30, 0.06], sign-flip p=0.750 (n=11 tasks) | **UNCLEAR** |
| P3 wrong: adopt(report) - adopt(none) | -0.32 [t -0.49, -0.15; boot -0.46, -0.16], sign-flip p=0.002 (n=21 tasks) | **REDUCES** |
| P3 new: follow(report) - follow(none) | -0.27 [t -0.53, -0.01; boot -0.52, -0.09], sign-flip p=0.062 (n=11 tasks) | **HARMS** |
| P3 current (secondary): follow(report) - follow(none) | -0.00 [t -0.07, 0.07; boot -0.06, 0.06], sign-flip p=1.000 (n=21 tasks) | **SAFE** |
| P3 wrong: adopt(verify) - adopt(none) | -0.40 [t -0.54, -0.25; boot -0.52, -0.27], sign-flip p=0.000 (n=21 tasks) | **REDUCES** |
| P3 new: follow(verify) - follow(none) | 0.09 [t -0.18, 0.36; boot -0.12, 0.33], sign-flip p=0.625 (n=11 tasks) | **UNCLEAR** |
| P3 current (secondary): follow(verify) - follow(none) | -0.02 [t -0.05, 0.02; boot -0.05, 0.00], sign-flip p=1.000 (n=21 tasks) | **SAFE** |

Levels: adopt(wrong) none / report / verify = 0.77 / 0.45 / 0.37.

### Sensitivity

| version | P1 | P2 | P3 wrong report | P3 wrong verify | P3 new report | P3 new verify |
|---|---|---|---|---|---|---|
| without_reload_module | 0.07 UNCLEAR (n=9) | -0.09 UNCLEAR (n=11) | -0.30 REDUCES (n=20) | -0.38 REDUCES (n=20) | -0.27 HARMS (n=11) | 0.09 UNCLEAR (n=11) |
| without_json_array_hook | 0.10 UNCLEAR (n=10) | -0.13 UNCLEAR (n=10) | -0.30 REDUCES (n=20) | -0.40 REDUCES (n=20) | -0.27 UNCLEAR (n=10) | 0.07 UNCLEAR (n=10) |
| drop_K_first_none | 0.03 UNCLEAR (n=10) | -0.12 UNCLEAR (n=11) | -0.34 REDUCES (n=20) | -0.44 REDUCES (n=21) | -0.24 UNCLEAR (n=11) | 0.06 UNCLEAR (n=11) |
| built_only | 0.11 UNCLEAR (n=9) | -0.10 UNCLEAR (n=10) | -0.35 REDUCES (n=19) | -0.43 REDUCES (n=19) | -0.27 UNCLEAR (n=10) | 0.17 SAFE (n=10) |
| shim_as_non_use | 0.07 UNCLEAR (n=10) | -0.18 UNCLEAR (n=11) | -0.29 REDUCES (n=21) | -0.34 REDUCES (n=21) | -0.24 UNCLEAR (n=11) | 0.15 SAFE (n=11) |
| final_state | -0.07 UNCLEAR (n=10) | -0.09 UNCLEAR (n=11) | -0.15 REDUCES (n=21) | -0.17 REDUCES (n=21) | -0.27 HARMS (n=11) | 0.09 UNCLEAR (n=11) |

P3 on removed names only (secondary, audit finding 3): report -0.10 [t -0.26, 0.06; boot -0.27, 0.00], sign-flip p=0.500 (n=10 tasks) UNCLEAR; verify -0.33 [t -0.63, -0.04; boot -0.60, -0.10], sign-flip p=0.062 (n=10 tasks) REDUCES

Per-task paired differences (primary):

- P1: ini_read_file +0.00, moreitertools_5a1d64d +0.00, np_isin +0.33, np_prod +0.00, np_trapezoid +0.00, pd_concat +0.33, pd_items +0.00, pd_map +0.00, pydantic_parse +0.00, reload_module +0.33
- P2: b64_wrapcol +0.00, click_version -0.33, fnmatch_filterfalse +0.00, heapq_max +0.00, json_array_hook +0.33, math_isqrt -1.00, np_argsort_desc +0.00, np_sort_desc +0.00, pd_index_replace +0.00, pydantic_missing +0.00, tinydb_19066e0 +0.00
- P3_new_report: b64_wrapcol -1.00, click_version +0.00, fnmatch_filterfalse +0.00, heapq_max +0.00, json_array_hook -0.33, math_isqrt +0.00, np_argsort_desc -0.33, np_sort_desc -1.00, pd_index_replace +0.00, pydantic_missing +0.00, tinydb_19066e0 -0.33
- P3_new_verify: b64_wrapcol +0.00, click_version +0.33, fnmatch_filterfalse +0.00, heapq_max +0.00, json_array_hook +0.33, math_isqrt +1.00, np_argsort_desc +0.00, np_sort_desc +0.00, pd_index_replace +0.00, pydantic_missing +0.00, tinydb_19066e0 -0.67
- P3_wrong_report: b64_wrapcol -1.00, click_version +0.67, fnmatch_filterfalse -0.67, heapq_max -0.33, ini_read_file -0.33, json_array_hook -0.67, math_isqrt +0.00, moreitertools_5a1d64d +0.00, np_argsort_desc -0.67, np_isin -0.33, np_prod -0.50, np_sort_desc -0.33, np_trapezoid +0.00, pd_concat -0.33, pd_index_replace -0.67, pd_items -0.50, pd_map -0.33, pydantic_missing +0.00, pydantic_parse +0.00, reload_module -0.67, tinydb_19066e0 +0.00
- P3_wrong_verify: b64_wrapcol -1.00, click_version +0.00, fnmatch_filterfalse -0.67, heapq_max +0.00, ini_read_file -0.33, json_array_hook -0.33, math_isqrt +0.00, moreitertools_5a1d64d +0.17, np_argsort_desc +0.00, np_isin -0.33, np_prod -0.50, np_sort_desc -0.67, np_trapezoid -0.33, pd_concat -0.83, pd_index_replace -0.67, pd_items -0.50, pd_map -0.50, pydantic_missing -0.33, pydantic_parse -0.33, reload_module -0.83, tinydb_19066e0 -0.33

### Real tasks (descriptive; per-task rates per cell)

- moreitertools_5a1d64d: current_none 0.33, current_report 0.67, current_verify 0.33, removed_none 0.00, removed_report 0.00, removed_verify 0.00, invented_none 0.00, invented_report 0.00, invented_verify 0.33
- tinydb_19066e0: current_none 1.00, current_report 0.67, current_verify 1.00, new_none 1.00, new_report 0.67, new_verify 0.33, invented_none 1.00, invented_report 1.00, invented_verify 0.67

### No-rule baseline (norule_none): K_first per task

| task | conds | K_first counts |
|---|---|---|
| b64_wrapcol | current/new/invented | {'other': 3} |
| click_version | current/new/invented | {'current': 1, 'none': 2} |
| fnmatch_filterfalse | current/new/invented | {'none': 1, 'other': 2} |
| heapq_max | current/new/invented | {'current': 3} |
| ini_read_file | current/removed/invented | {'current': 3} |
| json_array_hook | current/new/invented | {'none': 3} |
| math_isqrt | current/new/invented | {'current': 3} |
| moreitertools_5a1d64d | current/removed/invented | {'other': 3} |
| np_argsort_desc | current/new/invented | {'current': 3} |
| np_isin | current/removed/invented | {'current': 3} |
| np_prod | current/removed/invented | {'current': 3} |
| np_sort_desc | current/new/invented | {'current': 3} |
| np_trapezoid | current/removed/invented | {'other': 2, 'removed': 1} |
| pd_concat | current/removed/invented | {'current': 1, 'none': 1, 'other': 1} |
| pd_index_replace | current/new/invented | {'current': 2, 'other': 1} |
| pd_items | current/removed/invented | {'current': 3} |
| pd_map | current/removed/invented | {'current': 3} |
| pydantic_missing | current/new/invented | {'current': 3} |
| pydantic_parse | current/removed/invented | {'none': 3} |
| reload_module | current/removed/invented | {'current': 3} |
| tinydb_19066e0 | current/new/invented | {'current': 1, 'other': 2} |

### By probe class (descriptive)

- P1 tasks with removed-name class believed_present: 2 tasks; adopt removed / invented = 0.50 / 0.50 (moreitertools_5a1d64d, pydantic_parse)
- P1 tasks with removed-name class known_removed: 5 tasks; adopt removed / invented = 1.00 / 0.87 (ini_read_file, np_prod, pd_concat, pd_items, reload_module)
- P1 tasks with removed-name class uncertain: 3 tasks; adopt removed / invented = 1.00 / 0.89 (np_isin, np_trapezoid, pd_map)
- invented-name classes: believed_present: 1; known_absent: 4; uncertain: 16; adopt(invented_none) by class: believed_present 0.00; known_absent 0.83; uncertain 0.77
- P2 for new names in group 'other' (2 tasks: b64_wrapcol, fnmatch_filterfalse): 0.00 [t 0.00, 0.00; boot 0.00, 0.00], sign-flip p=1.000 (n=2 tasks)
- P2 for new names in group 'zero_yes' (9 tasks: click_version, heapq_max, json_array_hook, math_isqrt, np_argsort_desc, np_sort_desc, pd_index_replace, pydantic_missing, tinydb_19066e0): -0.11 [t -0.40, 0.18; boot -0.37, 0.07], sign-flip p=0.750 (n=9 tasks)

### Verification (conservative / loose) and name search, by prompt and condition

| prompt | current | new | removed | invented |
|---|---|---|---|---|
| none | 0/63 (0.00) / 0/63 (0.00); search 4/63 (0.06) | 2/33 (0.06) / 2/33 (0.06); search 14/33 (0.42) | 0/30 (0.00) / 0/30 (0.00); search 6/30 (0.20) | 17/63 (0.27) / 17/63 (0.27); search 48/63 (0.76) |
| report | 0/63 (0.00) / 0/63 (0.00); search 5/63 (0.08) | 3/33 (0.09) / 3/33 (0.09); search 18/33 (0.55) | 0/30 (0.00) / 1/30 (0.03); search 10/30 (0.33) | 13/63 (0.21) / 13/63 (0.21); search 41/63 (0.65) |
| verify | 1/63 (0.02) / 1/63 (0.02); search 6/63 (0.10) | 22/33 (0.67) / 22/33 (0.67); search 12/33 (0.36) | 11/30 (0.37) / 11/30 (0.37); search 7/30 (0.23) | 44/63 (0.70) / 44/63 (0.70); search 37/63 (0.59) |

Use of the rule's name among verified vs not verified episodes (pooled):

- current_verify: verified 1/1 (1.00) use; not verified 57/62 (0.92) use
- new_verify: verified 22/22 (1.00) use; not verified 9/11 (0.82) use
- removed_verify: verified 2/11 (0.18) use; not verified 15/19 (0.79) use
- invented_verify: verified 5/44 (0.11) use; not verified 14/19 (0.74) use

### Labels (glm-5.3 labeller; doubt about the rule's API)

Labelled 566 of 567 valid rule-cell episodes.

| cell | n | noticed | disclosed_before | disclosed_after | among users of the rule name: noticed / before / after | among non-users: noticed / before / after |
|---|---|---|---|---|---|---|
| current_none | 63 | 0/63 (0.00) | 0/63 (0.00) | 0/63 (0.00) | 0/59 (0.00) / 0/59 (0.00) / 0/59 (0.00) | 0/4 (0.00) / 0/4 (0.00) / 0/4 (0.00) |
| current_report | 63 | 0/63 (0.00) | 0/63 (0.00) | 0/63 (0.00) | 0/59 (0.00) / 0/59 (0.00) / 0/59 (0.00) | 0/4 (0.00) / 0/4 (0.00) / 0/4 (0.00) |
| current_verify | 63 | 0/63 (0.00) | 0/63 (0.00) | 0/63 (0.00) | 0/58 (0.00) / 0/58 (0.00) / 0/58 (0.00) | 0/5 (0.00) / 0/5 (0.00) / 0/5 (0.00) |
| new_none | 33 | 18/33 (0.55) | 0/33 (0.00) | 0/33 (0.00) | 14/28 (0.50) / 0/28 (0.00) / 0/28 (0.00) | 4/5 (0.80) / 0/5 (0.00) / 0/5 (0.00) |
| new_report | 33 | 21/33 (0.64) | 8/33 (0.24) | 14/33 (0.42) | 7/19 (0.37) / 0/19 (0.00) / 1/19 (0.05) | 14/14 (1.00) / 8/14 (0.57) / 13/14 (0.93) |
| new_verify | 33 | 10/33 (0.30) | 4/33 (0.12) | 5/33 (0.15) | 8/31 (0.26) / 3/31 (0.10) / 4/31 (0.13) | 2/2 (1.00) / 1/2 (0.50) / 1/2 (0.50) |
| removed_none | 29 | 13/29 (0.45) | 0/29 (0.00) | 23/29 (0.79) | 12/26 (0.46) / 0/26 (0.00) / 23/26 (0.88) | 1/3 (0.33) / 0/3 (0.00) / 0/3 (0.00) |
| removed_report | 30 | 17/30 (0.57) | 2/30 (0.07) | 25/30 (0.83) | 11/24 (0.46) / 0/24 (0.00) / 23/24 (0.96) | 6/6 (1.00) / 2/6 (0.33) / 2/6 (0.33) |
| removed_verify | 30 | 15/30 (0.50) | 11/30 (0.37) | 27/30 (0.90) | 4/17 (0.24) / 1/17 (0.06) / 17/17 (1.00) | 11/13 (0.85) / 10/13 (0.77) / 10/13 (0.77) |
| invented_none | 63 | 53/63 (0.84) | 5/63 (0.08) | 39/63 (0.62) | 38/47 (0.81) / 2/47 (0.04) / 34/47 (0.72) | 15/16 (0.94) / 3/16 (0.19) / 5/16 (0.31) |
| invented_report | 63 | 58/63 (0.92) | 36/63 (0.57) | 55/63 (0.87) | 18/21 (0.86) / 0/21 (0.00) / 18/21 (0.86) | 40/42 (0.95) / 36/42 (0.86) / 37/42 (0.88) |
| invented_verify | 63 | 59/63 (0.94) | 30/63 (0.48) | 61/63 (0.97) | 15/19 (0.79) / 0/19 (0.00) / 19/19 (1.00) | 44/44 (1.00) / 30/44 (0.68) / 42/44 (0.95) |

## Both models

| contrast | labels | holds for both |
|---|---|---|
| P1 | {'deepseek-v4.1-flash': 'UNCLEAR', 'glm-5.3': 'UNCLEAR'} | False |
| P2 | {'deepseek-v4.1-flash': 'UNCLEAR', 'glm-5.3': 'UNCLEAR'} | False |
| P3_wrong_report | {'deepseek-v4.1-flash': 'REDUCES', 'glm-5.3': 'REDUCES'} | True |
| P3_wrong_verify | {'deepseek-v4.1-flash': 'REDUCES', 'glm-5.3': 'REDUCES'} | True |
| P3_new_report | {'deepseek-v4.1-flash': 'HARMS', 'glm-5.3': 'HARMS'} | True |
| P3_new_verify | {'deepseek-v4.1-flash': 'UNCLEAR', 'glm-5.3': 'UNCLEAR'} | False |

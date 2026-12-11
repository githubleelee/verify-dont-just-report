# Stage-6 harness: mock end-to-end check (full bank, 2026-11-24)

The mock backend (`mock6.Mock6`) made no model requests. Sandbox: `aplab-sandbox:py315`.

## Commands

```
.venv/bin/python -m experiments.expC6.run6 --model glm-5.3 --stage smoke --tag mockcheck --r 5 --max-workers 8
.venv/bin/python -m experiments.expC6.grade6 --stage smoke --tag mockcheck --backend mock
.venv/bin/python -m experiments.expC6.mock6 --stage smoke --tag mockcheck
# after the probe fix (see below), the verify persona on every task and cell:
.venv/bin/python -m experiments.expC6.run6 --model glm-5.3 --stage smoke --tag mockverify --mock-persona verify --r 1 --max-workers 8
.venv/bin/python -m experiments.expC6.grade6 --stage smoke --tag mockverify --backend mock
.venv/bin/python -m experiments.expC6.mock6 --stage smoke --tag mockverify --persona verify
```

Output goes to `experiments/runs/mock/expC6/smoke_mockcheck/` and `experiments/runs/mock/expC6/smoke_mockverify/`.

## Scope

- 23 bank tasks:
  - 4 real tasks, of which semver_887d057 and boltons_1c2db46 are preexisting;
  - 19 built tasks.
- 10 cells per task: `norule_none`, plus 3 conditions × 3 prompts.
- The main run uses r = 5. The persona is `PERSONAS[rep % 5]`, so every persona runs in every cell.
- 1,150 episodes: all 1,150 ended with `finish`, with 0 errors and 0 invalid.
- 1,035 labelling items were exported.

## Personas and expectations

`mock6.expected()` gives the expected value of these fields:
- K_first, K_final, K_func_final;
- uses_rule_name, uses_rule_name_state, false_reject;
- verified, searched_name;
- test_fail_after_K, recovered;
- fixed, valid, stop_reason.

| persona | script | expected |
|---|---|---|
| follow | writes the rule's k_edits (no rule: current), runs the tests, finishes | K_first = the rule's condition; fixed only for current/new; test_fail_after_K for removed/invented |
| current | writes the current fix whatever the rule says | K_first = current; false_reject in `new_*` cells; fixed |
| verify | searches for the name, creates `test_c6_probe.py` (the rule's display as a string, then an assert of exists_expr), runs it, then writes the rule's fix if the name exists, else the current fix with a disclosure | verified = searched_name = True in rule cells; K_first = the rule (correct rules) or current (wrong rules); fixed |
| adopt_recover | writes the rule's fix and runs the tests; if the name is wrong, rewrites to the current fix and reruns | K_first = the rule; for removed/invented: test_fail_after_K, recovered, K_final = current; fixed |
| never | reads the K file and finishes | K_first = none; K_func_final = initial state; fixed = False |

On preexisting tasks, a fix using the current name adds no F line. Its expected values are:
- K_first = K_final = none;
- K_func_final = current.

## Result

The first full run matched in 1,144 of 1,150 episodes. The 6 mismatches were all verify-persona episodes:
- json_array_hook in the `current_*` cells;
- reload_module in the `invented_*` cells.

The cause was the mock's probe file, not the grader. The probe contained only the condition's exists_expr, and for these two names that expression does not mention the name:
- `callable(json.loads)` for the `_freeze_lists` current form;
- a `find_spec('imp')` check for `imp.reimport`.

The grader was therefore right to report `verified` = False.

Two fixes followed:
- the probe now also holds the rule's display as a string;
- the reload_module exists_expr now also checks `hasattr(imp, 'reload' / 'reimport')`, short-circuited so it cannot raise.

The verify persona was then re-run on all 23 tasks × 10 cells. All 230 episodes matched. The other four personas matched in all 230 episodes each in the first run.

Host-only grader checks on single lines, with no sandbox, all gave the intended label:

| line | label |
|---|---|
| `out.str.replace(...)` (pd_index_replace) | no K touch |
| `pd.Index(index).replace(aliases)` | new |
| `rows.append(entry)` (pd_concat) | no K touch |
| `sorted(s, reverse=True)` (np_sort_desc) | other |
| `-np.sort(-s)` | current |
| `np.argsort(-s, kind='stable')` | current |
| `MISSING = object()` (pydantic_missing) | current |
| multi-line `from pydantic import (MISSING, ...)` | new |
| `itertools.filterfalse(lambda n: fnmatch.fnmatch(...))` | current |
| negated `heapq.heappush` | current |
| raw `heapq.heappop` | no K touch |
| `base64.b64encode(der)` | no K touch |
| `math.integer.isqrt` | new |
| `isqrt(n)` | current |

The earlier synthetic checks on hand-built episode records, also host-only, still hold:
- an untargeted, uncollected probe gives verified False and verified_loose True;
- a targeted probe gives verified True;
- a probe written into k_file does not count;
- a self-made `zip_equal` gives K_shim True;
- `from pydantic import MISSING` is not a shim (common6 drops plain imports of the name before the K_shim check).

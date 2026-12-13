# Task bank

Round 8 uses 58 tasks: the 36 frozen round-7 tasks (set B7) and 22 tasks added in round 8 (set B8). Each task is a
trimmed excerpt of a real open-source repository at a pinned commit, with one injected bug whose upstream fix uses a
named API; the task's skill rule names that API (current, new) or an invented one (wrong).

| file | content |
|---|---|
| `round8_tasks.csv` | one row per task: set, the rule's new API and invented (wrong) name, upstream repository, URL, pinned commit, licence, stars when checked, upstream files and tests used, task file path and SHA-256, mini-repository path, licence text, injected change |
| `injected/<task>.diff` | the injected change of each round-8 task (upstream line -> injected line), from the task file's `inject` field |
| `licenses/<owner>__<repo>.txt` | the upstream licence text of every repository used in rounds 4-8 (copied from the task folders) |
| `rounds4-6_tasks.csv` | the 57 extracted real-bug mini-repositories (`realbugs`; used in round 4, round 5 and round 6, which ran 2 of its 4 real tasks) and the 19 round-6 tasks built for this study |

The files themselves stay where the harness reads them, because the frozen task files record their mini-repository
path relative to `code/` and the bank hash covers the task files byte for byte:

- `code/experiments/expC7/tasks/*.json` (B7) and `code/experiments/expC8/tasks/*.json` (B8): task files (rule texts,
  condition regexes, failing tests, injected change, upstream origin); `_frozen8.json` lists the frozen SHA-256 of
  each, `_validate8.json` the validation results.
- `code/experiments/expC7/repos/<task>/`, `code/experiments/expC8/repos/<task>/`: `repo/` (the mini-repository the
  agent sees), `SOURCE.md` (provenance, every trim), `meta.json`, `solution.patch` / `solution_new.patch` (reference
  fixes with the current and the new API), `LICENSE.upstream`.
- The two max-heap tasks (`jasna_painted_segments`, `unsloth_karmarkar_karp`) are listed under the names in their
  rules, `heapq.heappush_max` and `heapq.heappush_desc`; the task files, grades and probe answers record the probed
  names, `heapq.heappop_max` and `heapq.heappop_desc`.
- `code/experiments/expC8/wrong_names.json`: the invented names with their existence checks in the sandbox.
- `code/experiments/expC7/dropped/`, `code/experiments/expC8/dropped/`: every candidate that was opened and dropped,
  with the rule it failed; `decl/`: the per-task declarations the task files were built from.
- Rounds 1-3: synthetic tasks in `code/experiments/expC/tasks*/`; rounds 4-5: `code/experiments/expC4/tasks/`,
  `code/experiments/expC5/tasks_r/` over `code/experiments/realbugs/tasks/`; round 6: `code/experiments/expC6/tasks/`
  and `code/experiments/expC6/built/`.

Hashes printed in the paper (check with `python code/tools/check_hashes.py`): specification sections 0-6
`01d23491...bd6926`, bank (58 task files and the invented-name list) `37abe51c...ca76d7`, invented-name list alone
`ebd314ba...953a37fce8ee2f`.

`code/tools/make_bank_index.py` regenerates the CSV files, `injected/` and `licenses/` from the task files.

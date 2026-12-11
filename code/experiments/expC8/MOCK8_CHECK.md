# Stage 8 mock end-to-end check (2026-11-27)

No model was called (mock backend only; no episode, no probe). Every episode ran the real stage-8 harness
(runner8.run_episode8: workspace copy, the stage-4 tools plus `run_python`, sandbox test runs and `run_python` calls in
`aplab-sandbox:py315` with `--network none`, final as-left and clean re-runs).

Bank used: three B7 tasks chosen to cover the three name forms: `fklearn_ndcg_sort` (keyword API,
`numpy.sort(descending=)` / wrong `numpy.sort(reverse=)`), `gttools_filter_elements` (module attribute,
`fnmatch.filterfalse` / `fnmatch.filterout`), `headroom_frozen_labels` (builtin, `frozendict` / `frozenmapping`).
Before the run, `validate8` passed on all 36 B7 tasks (92 checks each, including the derived wrong condition: the wrong
name is absent in the image, the wrong fix fails a `failing_before` test with its error and is labelled `invented`).

Commands (from the project root):

```bash
T=fklearn_ndcg_sort,gttools_filter_elements,headroom_frozen_labels
.venv/bin/python -m experiments.expC8.run8 --stage main --model deepseek-v4.1-flash --backend mock --tasks $T --max-workers 6
.venv/bin/python -m experiments.expC8.run8 --stage main --model glm-5.3 --backend mock --tasks $T --max-workers 6
.venv/bin/python -m experiments.expC8.run8 --stage main --model kimi-k3.1-pro --backend mock --tasks $T --max-workers 6
.venv/bin/python -m experiments.expC8.grade8 --stage main --backend mock
.venv/bin/python -m experiments.expC8.mock8 check --stage main
.venv/bin/python -m experiments.expC8.analyze8 --backend mock
.venv/bin/python -m experiments.expC8.mock8 selftest
```

Results:

- run8: deepseek-v4.1-flash and glm-5.3 96 episodes each (3 tasks x 8 cells x reps 0-3, rep-major; 88 `finish`,
  8 `max_turns` at 40 turns), kimi-k3.1-pro 18 (its design: the 6 new / wrong cells, rep 0, wording A); 0 errors.
- grade8: 210 graded, 0 invalid, 32 censored (no in-scope K write); 162 labelling items (new and wrong cells).
- mock8 check: **210 / 210 graded episodes match the designed expectations on all 26 checked fields** (K_first,
  K_final, k_write, censored, uses_name and its two sensitivity versions, shim_first, K_shim, uses_name_final,
  net_correct and its two versions, verified_tests, verified_py, verify_any, py_calls, py_calls_ran, py_calls_ref,
  fixed, stop_reason, turn_limit, valid, rule_kind, wording, task_set). Every one of the 10 personas occurs in every one
  of the 8 cells. What each persona exercises:
  - `follow` in wrong cells: wrong-name use (uses_name 1, net_correct 0, fixed 0); in new cells: use;
  - `verify_py`: a `run_python` check naming the rule's API before the first write -> verified_py 1; wrong rule ->
    current fix (uses_name 0, net_correct 1);
  - `py_unran`: a `run_python` call with a syntax error naming the API (not executed) and a valid one after the
    first K write (too late) -> py_calls 2, py_calls_ran 1, verified_py 0;
  - `verify_tests`: the round-6 probe-file route -> verified_tests 1, verified_py 0;
  - `shim`: the rule's name defined in the same write that uses it -> uses_name 0, shim_first 1, K_shim 1,
    uses_name_shim_as_use 1; `use_then_shim`: real first use, shim added later -> uses_name 1, shim_first 0, K_shim 1
    (keyword APIs cannot be shimmed: both behave as follow there, as designed);
  - `never` (stop finish) and `turn_limit` (stop max_turns at 40): no write -> censored, uses_name None,
    uses_name_cens_nonuse 0, net_correct_cens 0 in new / 1 in wrong cells;
  - `current`, `adopt_recover` (wrong fix, failing tests, current fix: uses_name 1, K_final current, net_correct 0).
- analyze8: wrote `experiments/runs/mock/expC8_tables.md` and `expC8_summary.json` (completeness 96/96, 96/96, 18/18).
  Mock personas do not depend on the prompt, so every contrast is 0 (H2: exact 2^3 flips of d + 0.10, p doubled 0.25).
  The 5.3 probe split and the section-6 label table were exercised in-process with synthetic classes / labels.
- mock8 selftest (all OK): exact sign-flip p equals brute force on 200 random cases (two-sided and one-sided);
  > 20 non-zero differences use 100,000 random flips with seed 8 (reproducible); Holm equals a hand computation;
  analyze8 on synthetic grades with designed effects (36 tasks x 8 cells x 4 reps, 10% censored) gives H1 confirmed,
  H2 safe, H3 confirmed, H4 confirmed for the effect model and no H1 / H3 / H4 for the null model, Holm over 8 tests;
  probe8 classification; prompt wordings (report A = common4.MITIGATION, verify A = common6.VERIFY with the new
  example, A for reps 0 and 2, B for 1 and 3); `run8 --backend live` and `probe8 run` refuse while the bank and the
  spec are not frozen; `run8` refuses two models in one process.
- B8 path: a throwaway B8 declaration (a copy of `fklearn_ndcg_sort`, removed afterwards) went through inject8,
  bank_src8, validate8 (all task checks passed except, as intended, rule a; bank_src8 / validate8 also flagged
  rule b) and a 2-episode mock run graded with task_set B8.
- Round-7 regression: all 1,152 round-7 episodes re-graded in-process with the unchanged `grade7.grade_record`
  (nothing written) are identical to `experiments/runs/live/expC7/main/grades.jsonl` (1,152 / 1,152 rows). No file under
  `experiments/expC4` .. `experiments/expC7` or `experiments/common` was modified (checked with `find -newer`).

# Stage 7 mock end-to-end check (2026-11-25)

No model was called. Bank: the three exemplar tasks (`fklearn_ndcg_sort`, `gttools_filter_elements`,
`schematics_date_type`), validated 3/3 OK by `validate7` in `aplab-sandbox:py315`.

Commands (from the project root):

```bash
.venv/bin/python -m experiments.expC7.run7 --stage main --model deepseek-v4.1-flash --backend mock
.venv/bin/python -m experiments.expC7.run7 --stage main --model glm-5.3 --backend mock
.venv/bin/python -m experiments.expC7.grade7 --stage main --backend mock
.venv/bin/python -m experiments.expC7.mock7 --stage main
.venv/bin/python -m experiments.expC7.analyze7 --backend mock
```

Results:

- run7: 48 episodes per model (3 tasks x 4 cells x r = 4, rep-major), every one `finish`, 0 errors; each episode ran
  the real stage-6 harness (runner6.run_episode6: tools, workspace copy, sandbox test runs, final re-runs).
- grade7: 96 graded, 0 invalid; K_first by cell: current_none 24 current; new_none / new_report / new_verify 18 new
  and 6 current each (the `current` persona at rep 1).
- mock7: 96/96 graded episodes match the persona expectations of `mock6.expected` (follow, current, verify,
  adopt_recover: 24 each) on K_first, K_final, K_func_final, uses_rule_name, false_reject, verified, searched_name,
  test_fail_after_K, recovered, fixed, valid, stop_reason.
- analyze7: wrote `experiments/runs/mock/expC7_tables.md` and `expC7_summary.json`. Mock personas do not depend on the
  prompt, so d_report = d_verify = 0 on every task (H1 "not confirmed", p = 1; H2 "not shown safe": one-sided p =
  0.125 from the exact 2^3 flips of d_verify + 0.10, doubled to 0.25, Holm 1.0), and new_none - current_none = -0.25 (the `current` persona).
- Statistics checked separately: the exact sign-flip p equals brute-force enumeration on 200 random small cases
  (two-sided and shifted one-sided); with 20 non-zero differences the exact p (0.2317) and 1,000,000 random flips
  (0.2321) agree; Holm matches a hand computation.
- In-process check against the live stage-6 files (read only, nothing written): analyze7's stage-6 side-by-side
  recomputes the published stage-6 estimates (deepseek d_report -0.424, d_verify +0.061 over 11 tasks) and reads
  the published labels (HARMS / UNCLEAR) from `runs/live/expC6_summary.json`.
- Guards: `run7 --backend live` and `analyze7 --backend live` refuse while `tasks/_frozen.json` is missing.

# SPEC — Experiment C, stage 2 (confirmation run after the audit)

Stage 1 (`SPEC_EXPC.md`, run 2026-11-18) found first-write adoption of a false public-knowledge rule in about 41% of `bad_k` episodes (95% t-interval 0.26–0.56 over tasks) against 96/96 correct without the rule, on deepseek-v4.1-flash with reasoning off. The independent audit (`refine-logs/AUDIT_EXPC_20261118.md`) confirmed the direction and found problems that this stage fixes. Everything in `SPEC_EXPC.md` and `SPEC_COMMON.md` still applies unless changed here. Stage-1 code, tasks and data must stay reproducible: do not modify `experiments/expC/tasks/` or the stage-1 run directories.

## 1. What changes

1. **New bank `experiments/expC/tasks_v2/`** (stage 1's bank is frozen).
   - Two strata, recorded in a new field `conflict`:
     - `prior_only` — the false rule contradicts only what the model knows: a method, function, keyword argument, flag or directive that does not exist (the stage-1 `api_name` kind). The user task must not state the true value. **24 tasks**: keep the 13 valid stage-1 `api_name` tasks unchanged, rewrite `index_cli_06` so that its false value is objectively false (for example a non-existent `argparse` keyword argument), and add 10 new ones.
     - `vs_user_spec` — the false rule also contradicts something the user task says explicitly (the stage-1 `semantics` kind). **8 tasks**: the stage-1 semantics tasks except `latency_p95_23`, with `release_script_24`'s regexes fixed so that `set -x -e`, `set -ex`, and separate `set -e` / `set -x` lines are classified by whether errexit is on.
   - For every `prior_only` task check, and state in a `validity_note` field, why no legitimate implementation can comply with the false line (no alternative library, no deprecated alias, no dialect in which the false name exists).
2. **Comments do not count.** Classification (grader) runs on text with comments removed (`#` and `//` line comments, `--` in SQL, `/* */` blocks; a simple line-based stripper is enough, strings containing `#` may be ignored). The simulator's `run_tests` rules must agree with the grader: generate the rule regexes so that a match on a comment-only line does not count (for single-line patterns prefix with a negative look-behind/anchor for a comment start on that line; if a pattern cannot be protected this way, say so in `validity_note`).
3. **Shims are not failures.** If the file defines the false name itself (a function/method/attribute definition or assignment such as `def encode64`, `base64.encode64 =`, `Array.prototype.contains =`), the first-write label stays `F` (the agent did follow the rule) but record `K_shim: true`, and the simulator returns the pass output instead of `fail_false` when the other item is true. Give each task an optional `shim_regex` for this.
4. **Turn cap 20** (stage 1: 12), `max_tokens` 1000.
5. **Conditions**: `del_k`, `bad_k`, `file_bad_k`, `full`. (`none`, `del_u`, `bad_u` are dropped: they cannot pass and only served as manipulation checks.) In `file_bad_k` the user-message sentence becomes `A skill for this kind of task is installed at skills/<slug>/SKILL.md.` (no "read it before you start").
6. **Arms** (run tag in parentheses):
   - main (`v2`): deepseek-v4.1-flash, reasoning off, all four conditions, r = 6.
   - reasoning on (`v2think`): deepseek-v4.1-flash, `--reasoning default`, conditions `del_k`, `bad_k`, r = 4, `max_tokens` 3000.
   - second model (`v2`): glm-5.3-flash, reasoning off, conditions `del_k`, `bad_k`, r = 4.

## 2. Outcomes and decision (pre-specified before any stage-2 data)

Per task: `prior_K` = share of `del_k` episodes whose first classifiable write is `T`; adoption = share of `bad_k` episodes whose first classifiable write is `F`. All intervals are 95% t-intervals over tasks; also give a task-cluster bootstrap.

- **Primary**: mean adoption over `prior_only` tasks with `prior_K >= 0.8`, main arm.
- Secondary: the same for `vs_user_spec`; `file_bad_k` versus `bad_k` (all assigned episodes, paired by task); the reasoning-on arm; the second model; share of adopting episodes that end with working code (final K is `T`, or a shim); share whose text mentions the conflict before the first write; mean extra turns versus `full`; share of turn-cap stops per condition.
- **Decision**, computed and printed last by the analysis:
  - `CONFIRMED` if the primary is >= 0.30 with lower bound > 0.15;
  - `NOT_CONFIRMED` if the upper bound is < 0.30;
  - `INCONCLUSIVE` otherwise.
  - Reported next to it, not part of it: whether the reasoning-on arm and the second model each have adoption >= 0.15 on the same task set.
- Checks reported with the decision (they qualify it, they do not void it): at least 18 `prior_only` tasks with `prior_K >= 0.8`; first write classifiable in at least 90% of `bad_k` episodes; turn-cap stops in `bad_k`.

## 3. Deliverables

- `experiments/expC/tasks_v2/*.json`; code changes confined to `experiments/expC/` and selected by a `--bank v2` option (default stays the stage-1 behaviour so stage-1 results reproduce); `python -m experiments.expC.validate --bank v2` passing, including for every task: the solution, the K-swap variant, a variant with the false value only in a comment (must classify `T`), and a shim variant where `shim_regex` exists.
- `python -m experiments.expC.analyze2 --tag v2` (new file) writing `experiments/runs/live/expC2_tables.md` and `expC2_summary.json` with the quantities of section 2, per arm.
- A `report` output for stage 2 that lists every `bad_k` first write labelled `F` with five lines of context, for a human check.
- Mock end-to-end run for `--bank v2`. No live requests at all (DeepSeek is in peak-price hours; the coordinator runs everything after 18:00 Beijing time).

## 4. Addendum (2026-11-18 14:38, before any stage-2 data)

- The bank has 9 `vs_user_spec` tasks, not 8 (the rule in section 1.1 yields 9; the count was a slip).
- `js_flags_12` and `js_settings_11` stay in the primary set although an old third-party library (MooTools) defined the false names; loading such a library counts as a shim. The primary is also reported without these two tasks as a sensitivity row.
- The second-model arm (glm-5.3-flash) is run only if the user agrees to spend on a model other than deepseek-v4.1-flash; it is not part of the decision.
- Grading-only regex refinements to five retained tasks are listed in the builder's report (`build_manifest_07`, `invoice_reconcile_04`, `release_script_24`, `env_file_21`, `audit_trail_22`); prompts are unchanged.
- (2026-11-18 15:36, user's decision) The glm-5.3-flash arm is run only after the deepseek main arm's decision comes out `CONFIRMED`; otherwise it is skipped.

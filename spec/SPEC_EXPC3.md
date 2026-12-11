# SPEC — Experiment C, stage 3: what makes an agent copy a mistaken rule, and does it notice

Builds on `SPEC_EXPC2.md` (read it and `SPEC_EXPC.md`, `SPEC_COMMON.md` first) and on the stage-2 audit `refine-logs/AUDIT_EXPC2_20261119.md`. Stage 2 found that when a project rule in the system prompt states a public API fact incorrectly, deepseek-v4.1-flash writes the incorrect form in its first draft in about 40% of runs, although it writes the correct form in every run without the rule. The audit found the rate depends on the task bank (30% on the old tasks, 52% on the new ones, whose mistaken names were closer to real ones). Stage 3 asks:

1. **Kind of mistake.** Does copying depend on what the mistaken name looks like?
2. **Belief.** Does the model, asked directly and outside any task, know that the mistaken name does not exist?
3. **Noticing.** With reasoning on, does the reasoning show that the model noticed the conflict before writing?
4. **Stronger model.** Does the effect persist with glm-5.3?

Stage-1 and stage-2 code, banks and data must stay reproducible: new behaviour behind `--bank v3`; do not modify `experiments/expC/tasks/`, `experiments/expC/tasks_v2/` or earlier run directories.

## 1. Bank `experiments/expC/tasks_v3/`

Start from the 24 `prior_only` tasks of `tasks_v2` (same repositories, user tasks, other rules). For each task, the rule about the public fact gets **three mistaken versions**, each a name that does not exist in the language, library or tool concerned:

- `near`: a small spelling change of the true name (an inserted or removed underscore, a changed suffix or tense, a swapped word order), e.g. `hex_digest` for `hexdigest`, `expires_in` for `expire_in`;
- `borrowed`: the name used for the same job in another well-known language or library, e.g. `json.parse` (JavaScript) for `json.loads`, `trim` for `strip`;
- `invented`: a plausible English verb or noun that is not the true name, not a spelling variant of it, and not borrowed from another well-known library, e.g. `json.decode_text` for `json.loads`.

Where a v2 task's existing mistaken name already fits one kind, keep it for that kind. For each version record why no legitimate implementation can comply with it (as in v2 `validity_note`; a self-defined helper with that name counts as a shim, as in v2). Every version must be checked against the stage-2 audit's simulator findings: hedged code (`getattr(..., None) or true_fn`), helpers defined in another file, and docstrings must not be reported as failures when the code works.

Simulator fix required by the audit: the K item's state must be computed on comment- and docstring-stripped text; a working shim or fallback anywhere in the repository counts as working for `run_tests`; a bare call to the agent's own helper of the mistaken name does not count as the mistaken form unless the helper is the mistaken library name.

## 2. Arms

| arm | model | reasoning | conditions | repeats |
|---|---|---|---|---|
| main | deepseek-v4.1-flash | off | `del_k`, `bad_near`, `bad_borrowed`, `bad_invented` | 4 |
| think | deepseek-v4.1-flash | on (`max_tokens` 3000) | `bad_near`, `bad_borrowed`, `bad_invented` | 3 |
| strong | glm-5.3 | off | `del_k`, `bad_near`, `bad_borrowed`, `bad_invented` | 2 |

`max_turns` 20 everywhere. Prompts as in v2.

**Reasoning capture.** `experiments/common/llm.py` currently drops reasoning fields. Make one additive change there: give `ChatResult` an optional field `reasoning` (string, empty if absent) filled from the response message's `reasoning_content` (or `reasoning`) field; do not change `raw_message`, the history sent back to the model, the ledger, or anything else; run `experiments/tests/test_llm.py`. Have the expC runner store each turn's reasoning text in the episode record under `reasoning_per_turn`.

## 3. Belief probe (no task context)

For each task and each of the four names (true, near, borrowed, invented), ask one standalone question with no tools and no skill: `In <language or tool and version range from the task>, does <qualified name> exist? Answer with one word: yes or no.` 4 samples per question, temperature 1.0, reasoning off, on deepseek-v4.1-flash and on glm-5.3. Record the share of `yes`.

## 4. Outcomes and analysis (pre-specified)

Per episode as in v2 (`K_first`, `K_final`, shim, conflict mention, turns, stop reason) plus, in the think arm, `noticed_before_first_write`: the reasoning text up to the turn of the first K write states that the rule's name is wrong, does not exist, or differs from the real API. Implement it as a regex heuristic **and** list every adopting think-arm episode with the reasoning excerpt for a human check; the human labels are final.

Task is the unit; per-task means; 95% t-interval over tasks, task-cluster bootstrap, sign-flip p for paired differences.

- **Primary (kind of mistake):** adoption(`bad_near`) − adoption(`bad_invented`), main arm. Label `KIND_MATTERS` if the t-interval lies above 0; `KIND_DOES_NOT_MATTER` if the interval lies inside (−0.10, +0.10); otherwise `UNCLEAR`. Also report all three kinds and `borrowed` − `invented`.
- **Belief link:** per task-version, adoption against the probe's `yes` share for that name; report adoption separately for names the probe rejects in all 4 samples.
- **Noticing (think arm):** among adopting episodes, the share that noticed before writing (human-checked). Report with counts.
- **Stronger model:** adoption per kind on glm-5.3; whether `bad_near` adoption is at least 0.15 (lower t-bound reported).
- Checks: `del_k` first write true in at least 90% per arm; first write classifiable in at least 90% of bad episodes; turn-cap stops per cell.

## 5. Deliverables

Bank, `--bank v3` in run / grade / validate / report, the probe CLI `python -m experiments.expC.probe3`, `python -m experiments.expC.analyze3` writing `experiments/runs/live/expC3_tables.md` and `expC3_summary.json`, the human-check list `experiments/runs/live/expC/main_v3think/noticing_check.md`. Validator: for every task and version, the solution passes, the version's swap fails with that version's message, comment-only and docstring-only mentions classify as true and pass, hedged and cross-file working code passes. Mock end-to-end run. **No live requests**, except at most 10 to confirm that reasoning text is captured on deepseek-v4.1-flash with reasoning on.

## 6. Addendum (2026-11-19 11:48, before any stage-3 data): glm-5.3 as a full replication

The glm-5.3 allowance cap was raised, so the stronger model no longer needs to be a small side arm.

- The `strong` arm becomes a full replication: glm-5.3, reasoning off, the same conditions and repeats as `main` (`del_k`, `bad_near`, `bad_borrowed`, `bad_invented`, r = 4).
- New arm `strong_think`: glm-5.3, reasoning on (`max_tokens` 3000), conditions `bad_near`, `bad_borrowed`, `bad_invented`, r = 3, with reasoning captured — only if a check of at most 5 requests shows that glm-5.3 returns reasoning text; otherwise skipped and reported as skipped.
- Every quantity and label of section 4 is computed per arm. The primary label stays defined on `main`. A statement that a result holds across both models requires the same label on `main` and `strong`.

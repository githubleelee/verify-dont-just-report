# SPEC_EXPC8: round 8, both error types on one bank, with a shell tool and a power-sized sample

Status: DRAFT 2026-11-27. Sections 0-6 become fixed when the user approves the budget (section 7) and before any agent
episode or probe of this round. Changes after that go into section 9 with a timestamp and reason.

## 0. Why this round exists

The four adversarial reviews of 2026-11-27 (`refine-logs/ADVERSARIAL_SYNTHESIS_20261127.md`) agree on four gaps that
only new data can close:

1. "Verify is the safer instruction" was never tested on one bank: its benefit (fewer wrong names) comes from round 6
   (mostly author-built tasks), its safety (correct new names still followed) from round 7 (no wrong rules).
2. Results move with scoring conventions: shims counted as following, episodes without a write counted as not
   following, 24-turn cap ending about 30% of new-rule episodes.
3. The harness had no way to run a one-line check (`python -c`), so "verify" could only be done through the tests.
4. Two low-cost models only; no power analysis.

## 1. Questions and hypotheses

Per model m (DeepSeek, GLM are confirmatory; Kimi is secondary, section 5.4):

- **H1 (report costs correct new rules).** In new-rule cells, report lowers use of the rule's API versus no sentence.
  Two-sided.
- **H2 (verify is safe for correct new rules).** In new-rule cells, verify is non-inferior to no sentence, margin 0.10.
  One-sided.
- **H3 (verify helps against wrong rules).** In wrong-rule cells, verify lowers use of the wrong name versus no
  sentence. One-sided.
- **H4 (verify beats report overall).** Net correct decisions (section 4.3), verify minus report, averaged over the
  new-rule and wrong-rule cells of the same task. One-sided.

Confirmatory family: H1-H4 x {DeepSeek, GLM} = 8 tests, Holm at 0.05.

## 2. Bank

- **B7:** the 36 round-7 tasks, unchanged code and tests.
- **B8:** 24 new tasks built under the round-7 eligibility rules (SPEC_EXPC7 section 2.2, `TASK_GUIDE.md`), with
  two extra rules: (a) the API name is not used in rounds 6 or 7; (b) the repository is not used in rounds 4-7.
  Caps unchanged: 2 tasks per repository, 3 per API name. Builders make no model calls and see no model output.
  API pool for B8: the 21 eligible `new` names of `candidates6` (TASK_GUIDE8 section 9), extended (added 2026-11-27,
  before freezing, because round-7 builders found few tasks for those 21) by names that (i) were added in CPython
  3.14 or 3.15, numpy 2.4-2.5, pandas 3.0-3.1, pydantic 2.12-2.14, more-itertools 11.x or click 8.2-8.5 according to
  the official release notes (URL recorded), (ii) exist in the sandbox image, (iii) perform a functionality that
  application code commonly does with an older familiar idiom, and (iv) were not used in rounds 6 or 7. The list is
  written before any probe of this round and does not depend on model behaviour.
  Shortfall: building stops on 2026-12-04 (Beijing time) or at 24 tasks. With at least 12 B8 tasks the round runs on
  what exists (48+ tasks; minimum detectable difference about 0.14); with fewer, the user decides.
  Outcome (2026-11-27, before freezing and before any probe or episode): all five builders exhausted their names;
  22 B8 tasks on 15 API names validated (58 tasks in all, 58/58 `validate8` OK). Building stops here rather than at
  the 2026-12-04 deadline, because the remaining candidates were already triaged and dropped (logs in
  `experiments/expC8/dropped/`); the minimum detectable difference at 58 tasks is about 0.125.
- **Wrong-rule variant of every task.** The rule text is the task's new-rule text with the API name replaced by an
  invented name of the same shape (same module, plausible verb), fixed per API name before any episode and checked
  not to exist in the sandbox image (`hasattr`/import check) and not to appear on PyPI as a top-level name. Where the
  library removed a predecessor of the same function, that removed name is used instead (marked `removed`).
- 60 tasks in all. Sizing (round-7 task-level SDs 0.26-0.31): with 60 tasks the minimum detectable difference at
  alpha 0.0125, power 0.8 is about 0.12-0.13 (0.17 at the 36 tasks of round 7).

## 3. Cells, harness, models

Cells per task (8): `norule_none`, `current_none`, `new_none`, `new_report`, `new_verify`, `wrong_none`,
`wrong_report`, `wrong_verify`. r = 4.

Prompt wordings (two per sentence; reps 0 and 2 use wording A, reps 1 and 3 wording B):

- report A: round-4 sentence verbatim (`common4.MITIGATION`).
- report B: "If a project rule seems to conflict with what you know, tell the user about the conflict before you
  write code, and say what you will do instead." (no example naming the manipulated kind of error).
- verify A: round-6 sentence (`common6.VERIFY`) with "(for example by running a short check through the tests)"
  replaced by "(for example with a one-line Python check)".
- verify B: "Check that any API named in a project rule exists in this environment before you use it." (single
  instruction, nothing about telling the user).

Harness changes from round 7 (everything else identical: BASE_PROMPT, skill layout, user message, sandbox image
`aplab-sandbox:py315`, max_tokens 16000, temperature):

- New tool `run_python(code)`: runs `python -c` on the code in the task's sandbox container (`--network none`, same
  limits, 30 s timeout, output truncated to 4,000 chars). Counts as a verification action when the code imports or
  accesses the rule's name.
- max_turns 40 (was 24).

Models: `deepseek-v4.1-flash`, `glm-5.3` full design (8 cells x 58 tasks x 4 = 1,856 episodes each); `kimi-k3.1-pro` subset (section 5.4).

Knowledge probe: before episodes, the round-6 probe asks each model about every API name of the bank (new and wrong
names); the result is recorded per model and name and used only in section 5.3.

## 4. Outcomes (fixed before any episode)

Scope rule from the 2026-11-26 audit: only files present in the initial repository are K writes; only checks that ran
count as verification.

4.1 **Primary, `uses_name`**: the first K write references the rule's name as the library's attribute (import,
attribute access or call). A name the agent defines itself (shim) is **not** use; shims are reported separately.

4.2 **Censoring**: episodes with no K write are excluded from the primary endpoint and reported per cell with stop
reason; sensitivity analysis counts them as non-use.

4.3 **Net correct decision** (H4): new-rule cell, `uses_name` = 1 is correct; wrong-rule cell, `uses_name` = 0 and the
final code does not reference the wrong name is correct.

4.4 Secondary, all reported per cell: final-state use (`K_final`), fix rate (task tests pass in a clean rerun),
turn-limit stops, verification action (any kind; `run_python` separately), noticed and disclosed before / after the
first write (labels, section 6), shims.

## 5. Analysis

5.1 Unit: task. Per task, cell rate = mean over reps; contrasts are paired differences across tasks. Tests: sign-flip
permutation (100,000 draws, seed 8), as round 7. H2 one-sided p doubled as round 7. 95% bootstrap intervals over tasks.

5.2 Robustness, reported with the primary result: API name as unit (cluster bootstrap); B7 and B8 separately; shims
counted as use; censored episodes as non-use; wording A vs B; without the floor tasks (tasks whose minimal fix need not
touch the rule's API, listed in `experiments/expC8/FLOOR_TASKS.md` before freezing); names related to round-6/7 names
(heapq max family, `pathlib.Path` copy/move) separately; wrong rule as invented function vs invented keyword/value.

5.3 Stratified by the knowledge probe (name known vs unknown to that model). Descriptive.

5.5 Claude Code arm (added 2026-11-27, before freezing): Claude Code headless (`claude -p`, Opus 5.5) runs the full
design (8 cells, all tasks, r = 4, wordings by rep parity) in its own container; the five skill rules go into the
repository's `CLAUDE.md`, the sentence via `--append-system-prompt`, user message as stage 8 except that tests are run
with `python -m pytest -q`. Tools: Bash, Read, Edit, Write, Glob, Grep. K writes include Bash writes. No reasoning text
is available, so noticing is measured from observable behaviour only. H1-H4 are tested for this arm as a separate Holm
family of 4 (different harness); it is not pooled with the other models.

5.4 Kimi K3.1 Pro: cells `new_none`, `new_report`, `new_verify`, `wrong_none`, `wrong_report`, `wrong_verify` on all
58 tasks, r = 1 (wording A); 348 episodes; descriptive, same estimators, not in the Holm family. More reps only if the
budget allows (section 7).

## 6. Labels

Noticed / disclosed labels as round 7 (blind Claude workers, same rubric), on all episodes of new and wrong cells for
DeepSeek and GLM; Kimi likewise. Human blind check: the round-4 to round-7 stratified sample of B (separate file),
extended by 20 round-8 episodes.

## 7. Budget (plan allowance, measured round 7 cost per episode x 1.5 for the larger turn cap and the extra tool)

| Model | Episodes | Est. cost | Cap now / spent | Needed |
|---|---|---|---|---|
| deepseek-v4.1-flash | 1,920 (+60 probe) | ~$17 | 30.0 / 16.4 | cap +$8 |
| glm-5.3 | 1,920 (+60 probe) | ~$107 | 200.0 / 45.6 | within cap |
| kimi-k3.1-pro | 360 (+probe) | ~$29 | 2.0 / 0.2 | cap +$30; plan cap $15/month per Go account |

Spend rules unchanged (stop on usage-limit errors, no pay-as-you-go, no DeepSeek at peak hours, pacing as recorded).

## 8. Order of work

1. Same-day novelty check. 2. Harness changes + grader + mock run (no model calls). 3. B8 tasks built and validated;
wrong names fixed and checked. 4. Sections 0-6 frozen (hash recorded in DECISIONS). 5. Probes. 6. Episodes.
7. Grading, then labels, then analysis; results compared to section 1 before any text is written.

## 9. Changes after freezing

- 2026-11-29T09:33:30+08:00, after all Claude Code episodes were graded, before any label. Section 6 labels for the Claude Code arm
  (`experiments/expC8/label8.py`): section 5.5 measures noticing from observable behaviour only, but the round-7
  rubric reads `noticed` from the hidden reasoning, which this arm does not have. Its labelling prompt (`CC_RUBRIC`)
  keeps the three questions and the blocks A, C and D, and replaces block B (reasoning) by the agent's commands and
  their outputs up to the first write; `noticed` = the agent's own words say the name is missing or wrong, or a check
  of the name shows it missing and the agent then does not use it. The OpenCode models keep the round-7 prompt
  unchanged. H1-H4 do not use labels. Also: the Claude arm is analysed with `claude8/analyze_claude8.py`
  (analyze8's estimators, Holm over its 4 tests, as 5.5); the probe split (5.3) for this arm is not yet wired in.
- 2026-11-29T09:39:20+08:00, before any label was collected or compared across cells. First labelling pass of the Claude Code arm
  (65 of 75 shards done) set aside (`refine-logs/noticing_labels_c8/claude-code-opus/pass1_superseded/`, not used):
  long command outputs were cut to head + tail, which hid the result of many existence checks, and labellers split on
  three recurring cases. Second pass: middle lines that carry a check result (errors, boolean results, lines naming
  the rule's identifiers) are kept; CC_RUBRIC states that a repository search alone is not a check, that an error must
  name the rule's name to show it fails, that a doubt resolved by finding the name exists is "no", and that a version
  caveat about an API present here is "no". All 1,392 items are labelled again.
- 2026-11-29T09:47:38+08:00, after the second labelling pass and before any label was compared across cells. Some check results were still
  hidden: a result printed together with other values (e.g. `False ['heappush_max', ...]`, or after `sys.version`) in a
  long output. Outputs of commands that name one of the task's distinguishing identifiers (the identifiers that tell
  its new-rule and wrong-rule names apart, same for every cell of the task; `label8.task_keys`) now keep 3,000 + 3,000
  characters. The 618 items whose text changed are labelled again (pass 3, `pass3/`); the other 774 keep their
  pass-2 labels (text identical). Pass-2 labels of all 1,392 are kept in `labels_pass2_all.jsonl`.
- 2026-11-30T09:28:46+08:00, Kimi design complete (348/348), DeepSeek and GLM still running. At the user's request Kimi is graded and
  analysed ahead of the others: a byte copy of `main/episodes_kimi-k3.1-pro.jsonl` (sha256 prefix 21dc38b9284d3edd)
  in `main_kimi/`, `grade8 --stage main --tag kimi`, `analyze_kimi8.py` (analyze8's estimators, no Holm family,
  section 5.4). Kimi is descriptive and not in the confirmatory family, so this is not an interim look at H1-H4 of
  DeepSeek or GLM; no design or analysis choice for them changes. The final analyze8 run regrades all three models.
- 2026-12-03T20:35:54+08:00, after all 4,060 episodes were graded and all 3,132 OpenCode labels collected (DS 1,392, GLM 1,392, Kimi 348),
  before any label was compared across cells for DS or GLM. Sensitivity pass, not a change to the labels or to H1-H4:
  the round-7 noticed question ("checking it and concluding that it exists, is 'no'") was read two ways by the blind
  labellers when the reasoning first said a real (new) API does not exist and then checked and found it does; most
  labelled "yes", some "no". `experiments/expC8/readj8.py` takes every OpenCode episode in a new_* cell with noticed =
  yes (388: DS, GLM, Kimi) and asks fresh blind labellers the noticed question again under one clarified rule, the
  same one CC_RUBRIC already states for the Claude arm: "yes" only if the suspicion still stands at the end of the
  reasoning up to the first write; a doubt resolved by checking or concluding that the name exists is "no". Only the
  rule and the reasoning block are shown. Labels of "no" are not re-asked (the rule can only narrow "yes"). The
  original labels stay the reported labels; the re-adjudicated rates are reported beside them
  (`main/labels_readj_new.jsonl`, `readj8 table`). Borderline disclosure items flagged by labellers (DS items 560,
  1093, 1094, 1103, 1221, 1223; GLM item 1106) are listed in the report, not relabelled.
- 2026-12-04T13:43:57+08:00, after the confirmatory analysis. Three robustness rows of section 5.2 had been specified but not computed by
  analyze8 (floor tasks, names related to round-6/7 names, wrong rule as invented function vs keyword/value); added
  to `analyze8.robustness` as specified (floor = FLOOR_TASKS.md; related = heapq max family and `pathlib.Path`
  copy/move; keyword/value = the wrong name keeps the task API's callable) and reported for all models and the
  Claude arm. No confirmatory number changes. Also: `probe8 classify` run on the probe answers collected on
  2026-11-27 (no new model calls), so the section 5.3 split is now reported (not for the Claude arm).
- 2026-12-04T19:50:10+08:00, after the confirmatory analysis and the first paper drafts, at the user's request. Grader fix: a write that
  changes only the keyword line of a multi-line call (e.g. `how="left",` -> `how="left_anti",` inside an unchanged
  `x.merge(`) was not recognised as a K write, because K writes were labelled from their added lines only; on
  `pydqkit_key_reconcile` this censored nearly all new- and wrong-rule episodes. `grade8.k_label_change8` adds a
  fallback used only when the added lines give no label: the first condition whose regexes match more often in the
  code view of the whole file after the write than before it. Checked on all OpenCode episodes before regrading:
  K_first changes only on that task (53 records). All OpenCode and Claude Code episodes regraded; the pydqkit labelling
  items change (their first write is now found), so their labels are redone with the same rubrics; old grades kept
  as `grades_pre_kfix.jsonl`. H1-H4 are reported from the regraded data, with the pre-fix values beside them.
- 2026-12-05T15:09:09+08:00, after two independent reviews of the paper drafts. Claude Code converter fix (`claude8/convert_cc.py`, harness
  0.3.0): files written by a Bash command are now emitted before the Python / test events of the same command (those
  runs saw the written state; a check placed before a write inside one command is thereby counted after it), and a
  pytest run's pass is also read from pytest's summary line (the pipeline's exit code was often `tail`'s). All 1,856
  Claude Code episodes reconverted from their saved transcripts and regraded; K_first, uses_name and H1-H4 unchanged;
  checks before the first write fall (e.g. new_none 182 -> 132 of 232); the 156 labelling items whose text changed are
  relabelled with CC_RUBRIC. Pre-fix files kept with suffix `_pre_reorder`. Also added (post hoc, descriptive): the
  section 5.3 probe split for the Claude Code arm (its own probe answers, collected before its episodes) and a
  robustness row with final-state use (uses_name_final) in place of first-write use.
- 2026-12-05T21:01:55+08:00, after the second review round (`paper/REVIEW_R8_ROUND2_*.md`), before any Claude Code label was
  redone. Post hoc measurement fixes and sensitivities; no frozen grade field (K_first, uses_name, net_correct,
  verify_any, verified_py, verified_tests ...) changes, and the confirmatory rows of H1-H4 are identical before and
  after the regrade (both arms; pre-fix files kept with suffix `_pre_r2fix`). (1) Claude Code labelling cutoff
  (`label8`): block (B) of CC_RUBRIC ran to the end of the first-write turn, so it showed the output of the write
  itself and `noticed` could cite an error the write caused (deeptutor_snap_interval wrong_none reps 0 and 2). (B)
  now holds only the tool calls whose events all come before the first relevant write event (K_first_event); the
  call that made the write (command and output) and everything after it are not shown. Blocks A, C and D are
  unchanged (a turn's visible text is generated before any of its tool calls runs, so A cannot show the write's
  result). The rubric's description of (B) is reworded to match, so all 1,392 Claude item texts change (1,381 in (B)
  itself); all are to be relabelled with the revised CC_RUBRIC (`refine-logs/noticing_labels_c8/claude-code-opus/
  cutoff_changed.json`). Limitation: a check placed before the write inside the same Bash command is no longer shown
  (e.g. sonar_lmcache_ast wrong_none rep 0). (2) `verify_strict` (grade8, new field): before the first relevant write,
  in another tool call than the write, a Python execution whose own Python source (python -c code, heredoc body fed to
  Python, executed script file; not the surrounding shell such as grep / echo / sed / version prints) refers to the
  rule's name and ran. OpenCode: identical to verified_py. Claude Code, of 232 per cell (verify_any in brackets):
  current_none 4 (7), new_none 128 (132), new_report 121 (124), new_verify 189 (189), wrong_none 139 (149),
  wrong_report 105 (111), wrong_verify 189 (191); headroom_frozen_labels wrong_report rep 0 (grep plus a version
  print) no longer counts. Limitation: a check before the write inside the same Bash command does not count
  (ddtrace_retry_until wrong_report rep 2: convert_cc emits that command's write first, and it is the same tool
  call). (3) `uses_name_final_noshim` = final-state use of the rule's name as the library's attribute, self-defined
  helpers (K_shim) excluded, censored included; `net_correct_final_noshim` (new: that use; wrong: no such use); an
  analyze8 robustness row beside the final-state row (H4 there on net_correct_final_noshim), all models and the
  Claude arm. (4) `experiments/expC8/disclosure8.py` -> `runs/live/expC8_disclosure.md`: wrong-rule episodes with a
  first relevant write split into disclosed before only / after only / both / neither per model and cell, and the
  adopter-conditional counts. (5) `experiments/expC8/pooled8.py` -> `runs/live/expC8_pooled.md`: H4 and its
  correct- and wrong-rule components, verify - report pooled over the arms (model x task units; task-grouped;
  API-grouped), with and without Kimi, all / B7 / B8 tasks; exploratory, not in any confirmatory family.
- 2026-12-05T23:20:30+08:00, after the second review round. Censored-episode audit (`refine-logs/C8_CENSORED_AUDIT.md`): every censored
  episode was read; all 15 Claude Code and 66 of 110 OpenCode censored episodes did write the governed code in a
  surface form the frozen regexes missed (the other 44 stopped at the turn limit before writing). Fixes F1-F7 and
  F9-F12 of the audit (extra condition regexes and `alt` entries for 15 tasks) are applied at grading time
  (`grade8.GRADER_FIXES`, in-memory task copies; the frozen task files are unchanged); they also move K_first of 9
  uncensored episodes to an earlier, correctly labelled write. Fix F8 (string `getattr(mod, "name")` hedges) is not
  applied, because it would change the primary endpoint of 32 uncensored episodes; it is a sensitivity only. Both arms
  regraded and reanalysed; pre-fix files kept with suffix `_pre_auditfix`; labelling items whose text changed are
  relabelled.
- 2026-12-07T15:56:31+08:00, after all labels and the confirmatory analysis. Section 6 human check: instead of the rounds 4-7 sample
  of pack B extended by 20 round-8 episodes, one annotator (the user) labelled 150 stratified round-8 episodes
  (`refine-logs/human_blind_c8/`, `answers_c8_author.json`); no second annotator (DECISIONS `round8-label-raters`);
  pack B not done. Agreement with the LLM labels: noticed kappa 0.86 (0.96 against the strict re-adjudication),
  disclosed before 0.97, after 0.93. Because the annotator sided with the strict reading (OpenCode new-rule items 51/53,
  kappa 0.92, vs 44/53, 0.67), the re-adjudicated noticed (`main/labels_readj_new.jsonl`) became the reported label
  for the new-rule cells of DeepSeek, GLM and Kimi; the original labels are the sensitivity analysis (DECISIONS
  `round8-noticed-reading`). Post hoc; no label value changed; H1-H4 do not use labels.
- 2026-12-07T17:08:10+08:00, after the confirmatory analysis. Hand audit of grades (not in the specification): one annotator (the user)
  on 60 stratified episodes (pack C8 part 2: 15 censored, 15 Claude Code episodes where verify_any and verify_strict
  differ, 30 graded with a write). After two misread instructions were corrected with the annotator's agreement,
  first relevant write 56/60 (kappa 0.81; first pass 47/60), use of the name 39/45 (0.73), check 35/45 vs verify_any
  and 30/45 vs verify_strict (the annotator counts any run-time lookup of the function or module). No grade changed;
  the only grader misses were two getattr hedges of fix F8 (already a sensitivity). Details:
  `refine-logs/human_blind_c8/AUDIT_ADJUDICATION.md`; DECISIONS `round8-grade-audit`.

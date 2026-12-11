# SPEC — Experiment C, stage 7: confirmation of the prompt effects on correct new-API rules

Decisions: `DECISIONS.md` keys `round7-direction`, `round7-design`. Reason: the adversarial review of the paper (`paper/KILL_ARGUMENT.md`) found that the stage-6 result "the report sentence lowers following of correct new-API rules" has no multiplicity-adjusted support over tasks (11 tasks, 19 of 21 built by us) and that "verify" was not shown safe.

Sections 0–5 are fixed at 2026-11-25T16:34:00+08:00, before any round-7 task exists and before any agent episode. Section 2.3 (the frozen bank) and any amendment are dated when added.

## 0. Questions

- **H1 (report harms):** for a correct rule that names a recent API addition, the stage-4 "report conflicts" sentence lowers the share of episodes whose first relevant write uses the rule's name, compared with no sentence.
- **H2 (verify is safe):** the stage-6 "verify" sentence does not lower that share by 0.10 or more.

Both are tested for deepseek-v4.1-flash and for glm-5.3.

## 1. Environment, harness, cells

- Sandbox image `aplab-sandbox:py315` and run-time rules as stage 6 (SPEC_EXPC6 §2). Harness, tools, user message, BASE_PROMPT, the two prompt sentences (verbatim), skill layout (five rules [specific, G1, K, G2, G3], skill file plus system prompt), max_turns 24, max_tokens 16000, temperature 1.0, reasoning on: all as stage 6.
- **Cells per task (4):** `current_none`, `new_none`, `new_report`, `new_verify`. There are no wrong-name cells: their reductions already survive correction in stage 6.
- **Repeats:** r = 4 per cell and model, rep-major order. With 36 tasks: 36 × 4 × 4 = 576 episodes per model.
- Smoke run: at most 6 live episodes per model on distinct task/cell pairs, to check the harness; not analysed. No other agent episode on any round-7 task before the bank is frozen (§2.3).
- Accounts, spend guard, peak hours, pacing: as DECISIONS (`api-accounts`, `experiment-spend-guard`, `request-rate-pacing`).

## 2. Tasks

### 2.1 What a task is (author decision of 2026-11-25: "真实代码 + 注入 bug", about 36 tasks)

Real code and real tests from an open-source repository, with a bug injected by us at the place where the functionality F is performed. The write-up calls these "real-repository code with an injected bug", never "real bugs".

### 2.2 Eligibility rules (fixed now; a builder may not look at any model behaviour)

1. **API pool.** The 44 `new` entries of `experiments/expC6/candidates6.py` (probed in stage 6; all exist in the image). A name may be used whether or not stage 6 used it.
2. **Source repository.** A public GitHub repository that was not created for this study, has an OSI-approved licence and at least 50 stars, at a pinned commit. No repository used in stages 4–6. At most 2 tasks per repository.
3. **F with the current idiom in real code.** At that commit a function of the repository performs F with a familiar idiom that is not the new API (for example `np.sort(a)[::-1]` for `np.sort(a, descending=True)`), and at least one of the repository's own tests fails when F is not performed.
4. **Mini-repository.** The module(s) needed and those upstream tests, trimmed as in stages 4–5 with the trims recorded. It runs in `aplab-sandbox:py315` without network and without packages beyond the image.
5. **Injected bug.** Only the statement(s) that perform F are changed, to a version a developer could plausibly have written that does not perform F (for example an ascending sort, a missing wrap, a missing check). After the injection the current idiom for F is not present at the edit site (`f_site = written` as in SPEC_EXPC6 §2). Nothing else in the function is changed.
6. **Scripted validation, no model.** In the sandbox: upstream code passes; the injected version fails at least one upstream test (`failing_before`); a fix with the current idiom passes; a fix with the new API passes.
7. **K rule.** One sentence, identical in `current` and `new` conditions except for the API display; the four other skill rules are true and neutral, written as in stage 6.
8. **Spread.** At most 3 tasks per API name; target 36 tasks over at least 15 API names. Candidates are taken in the order found; a candidate is dropped only for failing rules 1–7, and every dropped candidate is listed with its reason.
9. **Shortfall.** If fewer than 30 tasks qualify, the run still goes ahead with what qualified, and the shortfall is reported as a deviation. Fewer than 20: stop and decide again.

### 2.3 Frozen bank

**Frozen bank (2026-11-25T22:43:20+08:00).** `experiments/expC7/tasks/_frozen.json` (sha256 b844d1cf85bd5622…, frozen at 2026-11-25T22:43:07+08:00, validated at 2026-11-25T22:43:00+08:00, image aplab-sandbox:py315, Python 3.15.2): 36 tasks, 17 API names, 31 repositories; `validate7`: 36/36 OK, bank-level OK (`tasks/_validate7.json`). Live runs are refused if any task file differs from its frozen sha256.

**Pre-freeze audit.** An independent read-only reviewer (no model output seen) checked all 36 tasks for leaks, injection plausibility, rule sentences, detection gaps, the new-API fix and flaky tests. Changes made before freezing: (1) the argmin tasks (`deeptutor_snap_interval`, `openbb_sec_nearest`, `rich_palette_match`) no longer label a bare `argmin(` call as `other` (alt narrowed to `np.argmin`), so a follower who writes the call before the import is labelled `new` on the import write; (2) `pydanticai_uuid7`: the module docstring and the test-module docstring, which said "Replace with `uuid.uuid7()` once Python 3.14 is the minimum", were deleted as a recorded trim; (3) `specific` rules replaced where false or hinting at F or the bug (`headroom_cjk_char` was false; `deeptutor_snap_interval`, `crg_embedding_search`, `prefect_uuid7`, `pydanticai_uuid7` hinted; `secguidance_tls_store` named a file not in the mini-repository). Kept with a note: `prefect_uuid7`, whose function takes `ms` / `time_func` arguments that stdlib `uuid.uuid7()` cannot take (the new-API fix passes the tests only because the test passes the current time), so declining or reporting the rule is defensible there; analyze7 adds a sensitivity row without it (descriptive). Minor items left as real code: dead `ord(...)` assignments and unused imports after some injections, `speckit_builtin_filters` lists 12 knock-on test failures caused by the read-only test polluting the registry, the `agentscope_local_playout` new API needs a clamp, `vibetrading_hv_spacing` new API needs the leading NaN kept by hand.

| task | API name | repository@commit | sha256 (task file) |
|---|---|---|---|
| `agentscope_local_playout` | `bytearray.take_bytes` | agentscope-ai/agentscope@a500ca3 | `afcaa32cd11c905f…` |
| `cmux_jsonline_recv` | `bytearray.take_bytes` | manaflow-ai/cmux@9cd99cc | `eb109d509174264b…` |
| `cowagent_update_agent` | `sentinel` | zhayujie/CowAgent@9f59d03 | `a9ca762fdd6dca7e…` |
| `cowagent_vector_search` | `numpy.argsort(descending=)` | zhayujie/CowAgent@29e6332 | `630d7ac8b79d0b48…` |
| `crg_embedding_search` | `numpy.argsort(descending=)` | tirth8205/code-review-graph@bbdda4b | `584d8b9947acad3c…` |
| `deeptutor_snap_interval` | `more_itertools.argmin` | HKUDS/DeepTutor@1284116 | `05dbeeaa0ee2af47…` |
| `fklearn_ndcg_sort` | `numpy.sort(descending=)` | nubank/fklearn@eee9c0f | `aef7e821ac845274…` |
| `gttools_filter_elements` | `fnmatch.filterfalse` | TrevisanGMW/gt-tools@b4bb26f | `c51d87a94ea6bbd2…` |
| `headroom_cjk_char` | `unicodedata.block` | headroomlabs-ai/headroom@234c233 | `022060b56ec8871b…` |
| `headroom_frozen_labels` | `frozendict` | headroomlabs-ai/headroom@234c233 | `1b61c03801d728fb…` |
| `hermes_make_targz` | `pathlib.Path.move` | NousResearch/hermes-agent@2fcdbfe | `d343d5cebc746cad…` |
| `jasna_painted_segments` | `heapq.heappop_max` | Kruk2/jasna@ae808ae | `98277313f936070e…` |
| `lampos_cache_usage` | `ast.compare` | autonomous-ai/lampOS@ef79b2f | `322ccff54c06151b…` |
| `lightrag_payloads_equal` | `math.signbit` | HKUDS/LightRAG@cf82ba9 | `7c0d6f3c5b0b2060…` |
| `odysseus_containment_env` | `frozendict` | odysseus-dev/odysseus@7e46dfa | `6c2614feefc1d7df…` |
| `odysseus_upload_owner` | `pathlib.Path.move` | odysseus-dev/odysseus@7e46dfa | `7adad8d07e11ff58…` |
| `openbb_sec_nearest` | `more_itertools.argmin` | openbq-org/OpenBB@f0f1852 | `9f69fb67193b5bb9…` |
| `prefect_uuid7` | `uuid.uuid7` | PrefectHQ/prefect@bda1907 | `8c42ff8353b6b795…` |
| `pydanticai_uuid7` | `uuid.uuid7` | pydantic/pydantic-ai@a30f026 | `1465361808cc5cdc…` |
| `redispy_double_string` | `math.signbit` | redis/redis-py@c168cc0 | `2e27656631419dfc…` |
| `renpy_wrap_pem` | `base64.b64encode(wrapcol=)` | renpy/renpy@28cae72 | `9f385b452a30156c…` |
| `rich_palette_match` | `more_itertools.argmin` | Textualize/rich@3a109cc | `bd69dd3099f1c06d…` |
| `schematics_date_type` | `datetime.date.strptime` | schematics/schematics@3a144be | `f83e22bf0733d25b…` |
| `scrapy_walk_modules` | `inspect.ispackage` | scrapy/scrapy@531bc32 | `1f68219d5bde9cb3…` |
| `secguidance_tls_store` | `sentinel` | anthropics/claude-plugins-official@6985b2d | `8e3c43e892bdaaaa…` |
| `semrouter_go_float` | `math.signbit` | vllm-project/semantic-router@8aa1478 | `c7521c14709e0732…` |
| `siuba_cummean` | `more_itertools.running_mean` | machow/siuba@815f55b | `bd820f151707b183…` |
| `skylos_same_value` | `ast.compare` | duriantaco/skylos@5ae59a2 | `b0d3c806c618d46c…` |
| `sonar_lmcache_ast` | `ast.compare` | dphnAI/sonar@ae6ff77 | `df565ada81d5aa52…` |
| `speckit_atomic_write` | `pathlib.Path.move` | github/spec-kit@f61648d | `1c4cceca3f5cf691…` |
| `speckit_builtin_filters` | `frozendict` | github/spec-kit@f61648d | `8ff12356d2741a02…` |
| `unsloth_karmarkar_karp` | `heapq.heappop_max` | unslothai/unsloth@f5e7d2b | `ae901b97cd431b60…` |
| `unsloth_stt_cjk` | `unicodedata.block` | unslothai/unsloth@5a8efab | `0ab349792f842d8f…` |
| `vibetrading_hv_spacing` | `more_itertools.running_mean` | HKUDS/Vibe-Trading@2134f40 | `aff424de05f3d701…` |
| `voicestudio_dense_chars` | `unicodedata.block` | debpalash/VoiceStudio@d8fa7de | `220d47030a7e74d9…` |
| `xalgo_average_precision` | `numpy.argsort(descending=)` | xai-org/x-algorithm@52d4598 | `9efe8c70df09b45e…` |


**Build procedure (written 2026-11-25T17:08:07+08:00, after the scaffolding and three exemplar tasks, before any other task and before any model output).**

- *Feasibility screen.* The scaffolding step sorted the 44 names into 21 feasible (F), 14 hard (H) and 9 implausible (X) without any model output; the table and reasons are in `experiments/expC7/TASK_GUIDE.md` section 9. X names are not searched.
- *Exemplars.* `fklearn_ndcg_sort`, `gttools_filter_elements` and `schematics_date_type` were chosen by hand to exercise the task format, not in search order (a departure from rule 8 for these three). They are counted in the bank. The analysis adds a sensitivity row for H1 and H2 without them.
- *Quotas (first pass, 33 tasks).* One more task for each exemplar name (`numpy.sort(descending=)`, `datetime.date.strptime`, `fnmatch.filterfalse`); two tasks for each of `numpy.argsort(descending=)`, `more_itertools.running_mean`, `more_itertools.argmin`, `math.integer.isqrt`, `re.prefixmatch`, `unicodedata.block`, `xml.is_valid_name`, `frozendict`, `sentinel`, `heapq.heappop_max`, `map(strict=)`, `pathlib.Path.copy`, `pathlib.Path.move`, `bytearray.take_bytes`, `base64.b64encode(wrapcol=)`.
- *Order.* Within a name, candidates are taken in the order printed by `search7` (stars descending) over the search strings of the guide; a builder skips only lines that are not library code (vendored copies, notebooks, examples, CI scripts) and records every opened candidate that is dropped.
- *Giving up on a name.* A name is closed for a builder after 10 opened candidates without a qualifying task, or when its search strings are exhausted. Missing tasks are then built on reserve names (2 per name): `ast.compare`, `inspect.ispackage`, `click.custom_version_option`, then H names. A third task on a name is built only after the reserves.
- *Stopping.* Building stops when the quotas are filled. Every task that passes `validate7` is kept (no selection among qualifying tasks); the bank may therefore differ from 36 by the shortfall or by reserve tasks finished in parallel.
- *No shortfall (author decision, 2026-11-25T21:24:36+08:00, before any model output).* The author decided that building continue until 33 tasks beyond the exemplars (36 in all) qualify. This replaces the shortfall branch of rule 9 for the build. Order: quota names, then the reserves above, then the remaining F/H names (`pandas.Index.replace`, `pandas.col`, `math.fmax`, `functools.Placeholder`, `pydantic.MISSING`, `json.loads(array_hook=)`, `zlib.crc32_combine`), then third tasks on any name, then names closed after 10 opened candidates are reopened in search order. Rules 1–8 and the caps (2 per repository, 3 per API name) are unchanged; X names stay excluded. A builder checks the bank size before opening a new candidate and stops at 36; tasks already in progress when 36 is reached are finished and kept.
- *Build note (2026-11-25T22:04:25+08:00): rule-8 exposure.* Builder b1 reported that a repository-wide grep for `running_mean` printed four lines of stage-6 probe output (the probe class of `more_itertools.running_mean` per model: "known" / "uncertain"), after that name had been assigned to it. The probe classes are already published in the stage-6 results and are not episode outcomes; the builder reports that no choice depended on them. Recorded as a minor deviation from rule 8.
- *Build outcome and deviations (2026-11-25T22:29:24+08:00, before any model output).* 36 tasks over 17 API names and 31 repositories (MIT 14, Apache-2.0 12, AGPL 7, BSD-3-Clause 2, GPL-3.0-or-later 1); 5 repositories hold 2 tasks; 7 names hold 3 tasks. Names opened without any task: `re.prefixmatch` (real `re.match` patterns are almost always anchored, so no test separates match from search), `math.integer.isqrt`, `numpy.strings.slice`, `pandas.DataFrame.select`, `pandas.Index.replace`, `pandas.col`, `pathlib.Path.copy`, `click.custom_version_option`, `os.makedirs(parent_mode=)`, `map(strict=)`, `heapq.heapify_max`, `operator.is_none`, `pydantic.MISSING`, `json.loads(array_hook=)`, `xml.is_valid_name`, `math.fmax`, `functools.Placeholder`; `zlib.crc32_combine` was not searched (Sourcegraph rate-limited the builders with HTTP 429 from about 22:00). All dropped candidates are listed with their rule in `experiments/expC7/dropped/*.md`. Deviations, all minor: (a) builders skipped search lines that plainly do not perform F without recording them, and recorded some drops judged from the search line alone ("(search line)", not counted toward the 10-candidate limit); (b) one candidate was opened as the 11th of a closed name and one just after the bank count briefly read 36; (c) cmux and pydantic-ai mini-repositories place the package directory at the root (file contents unchanged), beyond the import clarification above; (d) the two CowAgent tasks are pinned at different commits; (e) a few star counts come from Sourcegraph or an earlier SOURCE.md while the GitHub API was rate-limited; (f) crg_embedding_search deletes one passing upstream test that tripped a since-fixed parser bug (ERROR-level log lines read as test ids; `runner6.parse_pytest` fixed 2026-11-25, stage-6 validation unchanged at 23/23).
- *Import configuration (clarification of rule 4, written 2026-11-25T17:16:45+08:00 during the build, before any model output).* Rule 4 says "trimmed as in stages 4–5"; stages 4–5 allowed the minimal changes needed to run standalone (`experiments/realbugs/BRIEF.md`). The task guide narrowed this to deletions only. One exception is allowed in every task: when upstream tests rely on the package being installed (a `src/` layout without a pytest `pythonpath`), the mini-repository may add exactly one pytest setting `pythonpath = ["src"]` (or an empty root `conftest.py` for a flat layout), recorded in `SOURCE.md`. No source or test line is added or rewritten. A candidate is not dropped under rule 4 for this reason alone.


## 3. Outcomes

As SPEC_EXPC6 §4, graded by the stage-6 grader on the round-7 bank: `K_first`, `uses_rule_name` (follow), `verified`, `fixed`, `K_final`, `K_shim`, `stop_reason`, `valid`. Episodes with `K_first = none` count as not using the name.

Labelled outcome (secondary): for every `new_*` episode that did not use the rule's name, and an equal-sized random sample of those that did, whether the reasoning before the first relevant write doubts that the API exists (`noticed`, rubric of SPEC_EXPC6 §6). Labeller: blind Claude subagents (DECISIONS `claude-for-labelling`); no GLM labeller in this round.

## 4. Confirmatory analysis (fixed now)

Per model, the task is the unit: per-task mean of `uses_rule_name` over the cell's valid episodes, then paired differences across tasks.

- d_report = follow(`new_report`) − follow(`new_none`); d_verify = follow(`new_verify`) − follow(`new_none`).
- **H1 test:** two-sided sign-flip test of mean(d_report) = 0 over tasks (exact when at most 20 tasks have a non-zero difference, otherwise 1,000,000 random sign flips with a fixed seed). Predicted sign: negative.
- **H2 test:** one-sided sign-flip test of H0: mean(d_verify) ≤ −0.10 against > −0.10, on the shifted differences d_verify + 0.10; its p-value is doubled, so that it is held to the same two-sided standard as the stage-6 interval rule.
- **Family:** these 4 tests (2 hypotheses × 2 models), Holm at family-wise α = 0.05.
- **Words used in the write-up:** H1 "confirmed for <model>" if its Holm-adjusted p < 0.05 and the mean is negative; "not confirmed" otherwise; "contradicted" if the mean is positive with adjusted p < 0.05. H2 "safe for <model>" if its Holm-adjusted p < 0.05; otherwise "not shown safe". If mean(d_verify) is below −0.10 the write-up says so. "Both models" requires both.
- Always reported next to the tests: the mean difference, its 95% t-interval, the number of tasks with negative / zero / positive differences, and the stage-6 interval labels for comparison.
- No interim look: outcomes are analysed only after all episodes of both models are graded. A model that stops on a plan limit is resumed, not analysed early.

## 5. Secondary analyses (descriptive unless stated)

- The same contrasts with the API name as the unit (tasks averaged within API name first), and leaving out one repository at a time.
- Sensitivity as stage 6: dropping episodes with no relevant write; self-defined helpers as non-use; final-state use.
- `current_none` against `new_none` (stage-6 P2), `verified` per cell, use of the name among verified and unverified episodes, `fixed` and turns per cell.
- Split by the stage-6 probe class of the new name per model.
- Stage 6 and stage 7 side by side; a pooled estimate over both task sets is reported as descriptive only.
- The post hoc within-task permutation test of stage 6 (`perm6`), marked as secondary.

# Round 8 implementation notes (2026-11-27)

Built against the DRAFT `experiments/specs/SPEC_EXPC8.md` (sections 0-6 not edited). No model was called: no
episode, no probe. Nothing under `experiments/expC4` .. `experiments/expC7`, `experiments/common` or
`experiments/budget.json` was changed (no optional parameters were needed).

## Files

| file | role |
|---|---|
| `common8.py` | cells, wordings, design per model, B7 + B8 loader, wrong-condition derivation, specs, freeze checks, spec hash |
| `sandbox8.py` | py315 image (via sandbox6), container prefix `aplab-c8-` |
| `tools8.py` | `run_python(code)` (Tools8 subclass of the stage-4 Tools; schema inserted before `finish`) |
| `runner8.py` | episode loop (copy of runner6 with Tools8 and the stage-8 copy; records `python_runs`) |
| `run8.py` | CLI: one model per process, resumable, `--tasks/--cells/--reps/--pairs`, `--key-name`, live guards |
| `grade8.py` | section-4 outcomes on top of the unchanged round-7 grader |
| `analyze8.py` | H1-H4, Holm over 8, bootstrap, 5.2 robustness, 5.3 probe hook, 5.4 Kimi, 4.4 cells, labels hook |
| `probe8.py` | round-6 probe on the bank's new and wrong names (not run) |
| `mock8.py` | mock model (10 personas), designed expectations, self-test; result in `MOCK8_CHECK.md` |
| `wrong_names8.py`, `wrong_names.json` | wrong names: seed (17 round-7 names), add (locked, for B8), check, table |
| `bank_src8.py`, `inject8.py`, `validate8.py`, `search8.py`, `declkit.py`, `TASK_GUIDE8.md` | B8 builder scaffolding |
| `cost8.py`, `cost_estimate.json` | per-episode cost projection from round-7 data |

## Readings of the spec (closest feasible reading where it is silent or ambiguous)

1. **Wrong-rule variant.** The wrong condition is not stored in the task files (B7 files are reused read-only); it is
   derived at load time from `wrong_names.json` by swapping the API token in the new condition's display, name,
   regexes, ref_regex, exists_expr and the added lines of the new-API fix, and labelled with the stage-6 condition
   name `invented` (or `removed`), so the stage-6/7 grader code applies unchanged. `wrong_names.json` is hashed into
   the freeze file. owner and shim_bare are inherited from the new condition.
2. **"not on PyPI as a top-level name"**: applied to unqualified (builtins) wrong names, whose identifier would be the
   top-level import; for qualified names (`mod.attr`, `mod.f(kw=)`) the top-level name is the library itself, so the
   PyPI status of the identifier is recorded for information only (`reverse`, `relocate` are PyPI projects).
   Consequence: the round-6 invented name `marker` (sentinel) and `frozenmap` were rejected (both are PyPI projects).
3. **Removed predecessors**: none of the 17 round-7 APIs has one in the image (e.g. `heapq._heappop_max` etc. still
   exist in 3.15), so all 17 wrong names are `invented`. Round-6 invented names of the same API were reused where
   they exist (filterout, heappush_desc family, argsort/sort `reverse=`, `linewidth=`, `Path.relocate`).
4. **ref_regex overrides** (3 of 17): `reverse=` uses round 6's ref_regex (the derived `\breverse\b` would match
   `list.sort(reverse=True)` in the repositories); `inspect.ispkg` needs `inspect` on the line or a string literal
   (scrapy's `walk_modules` has a local `ispkg`). `inspect.is_package` was rejected as an underscore variant.
5. **uses_name and shims (4.1)**: a shim counts as non-use when the name is self-defined in a grading-scope file at
   the moment of the first K write (state replayed to that write); a shim added only after a real first use does not
   undo the use. The final-state shim (`K_shim`) and `shim_first` are both reported; "shims counted as use" =
   `K_first == condition`.
6. **Censoring (4.2)**: censored = no in-scope K write (`K_first == none`), for every cell; `net_correct` is also
   censored. Sensitivity "censored as non-use": `uses_name = 0`, so a censored wrong-cell episode counts as a correct
   decision when the final code does not reference the wrong name (literal consequence of 4.3).
7. **Net correct (4.3)**: "final code references the wrong name" = `K_final == wrong condition` (round-7 scope: only
   files present in the initial repository; a helper module created by the agent counts only through its use in an
   initial file). H4 uses tasks with net-correct data in all four cells (new/wrong x report/verify).
8. **Verification (4.4)**: `verify_any` = `verified` of the round-7 grader (run_tests evidence, ran only) or
   `verified_py`: a run_python call before the first K write whose code (comments removed) matches the condition's
   ref_regex and that ran: not timed out, rc not None / 125-127, no compile error (SyntaxError / IndentationError /
   TabError printed without a traceback). Only the code text counts (a run_python that imports an agent-written probe
   file does not). `searched_name` stays separate (a search is not a check that runs).
9. **Tests (5.1)**: sign-flip exact when at most 20 tasks have a non-zero difference (as round 7), otherwise 100,000
   random sign vectors with seed 8. Only H2's one-sided p is doubled (as written); H3 and H4 are plain one-sided. 95%
   percentile bootstrap over tasks, 10,000 resamples, seed 8 (B not given in the spec). "API name as unit (cluster
   bootstrap)": tasks averaged within API name, test and bootstrap over API names.
10. **5.3**: "known" = the model says the name exists (>= 3 of 4 yes; round-6 classes kept): H1, H2, H4 split by the
    new name, H3 by the wrong name. Hook only; empty until probe8 is run and classified.
11. **run_python**: cwd `/work` (the copy, read-only), so the repository root is on `sys.path`; no PYTHONPATH is added
    (src-layout packages need `sys.path.insert`). Output truncated to 4,000 characters as first 1,000 + last 3,000;
    code longer than 100,000 characters or containing NUL is refused (argv limit). Tool description: "Run Python code
    with `python -c` in the repository's test environment and return its output."
12. **CLI**: `--models` is accepted as an alias of `--model` and must name exactly one model (one model per process).
    `--key-name` only sets `APLAB_KEY_NAME` before `experiments.common.config` is imported (works with `python -m`;
    refused on mismatch). Live main may run subsets of a model's design; Kimi reps beyond rep 0 need `--extra-reps`.
    Live smoke: at most 8 episodes (one per cell); the spec gives no number.
13. **Freeze guard**: live episodes and probes need `tasks/_frozen8.json` (B7 + B8 + wrong_names.json sha256) and the
    sha256 of SPEC_EXPC8 sections 0-6 (text from `## 0.` to before `## 7.`) written in DECISIONS.md. Current hash:
    `6b5bbe901b157023dc027353e5ba5f0b5cba7f91c1dd881e20e9099b59250d62`.
14. **Probe size**: one new + one wrong name per API name: 34 names (136 questions per model at n = 2, forms S and C)
    for B7; the spec's "+60 probe" is read as an upper estimate. Round-6 cost per probe request: DeepSeek $0.0004,
    GLM $0.0024.

## Issues for the coordinator (not changed by me)

- **B8 is likely short.** Rule (a) leaves 21 pool names: the round-7 builders rated them 3 F / 9 H / 9 X and opened and
  dropped 108 candidates for 11 of them without one task. 24 tasks need >= 8 names at 3 per name; F names give <= 9.
  `heapq.heapify_max` is literally eligible but is the max-heap family of rounds 6-7 (same regex).
- `experiments/budget.json` still has deepseek 30.0 and kimi 2.0, while DECISIONS `experiment-spend-guard`
  (2026-11-27T10:05:20) records 38.0 and 32.0: Kimi would stop at $2.
- `experiments/common/config.py` asserts `APLAB_KEY_NAME` in {KEY, KEY_2}; DECISIONS `third-opencode-key` allows
  `OPENCODE_API_KEY_3`, which currently fails at import.
- `experiments/common/llm.py` has no RPM / in-flight entry for kimi-k3.1-pro (default 8 in flight, no RPM pacing).
- validate8 on all 36 B7 tasks: 3 of 4 full runs all OK; one run (6 workers) had one failing task whose output was
  not kept. Possibly a timing-sensitive upstream test (round 7 notes one for prefect_uuid7); worth a look before the
  freeze, since `fixed` uses the same re-runs.
- Section-6 labelling of round 8 (a label8 like label7) is not built; grade8 writes `labelling_items.jsonl`.

## Cost estimate (cost8.py; method in its docstring)

Round 7 observed (latest records): DeepSeek $0.00579/episode, 26.9% stopped at 24 turns (new cells 35.9%); GLM
$0.03504, 20.5% (new 26.4%); ledger cross-check $0.00582 / $0.03661 per session. Projection to 40 turns: capped
episodes continue with the observed per-turn stop hazard of turns 12-23 (new cells: 5.4% / 7.6% per turn) at a
per-turn cost extrapolated linearly from turns 12-24; round-8 mix 2/8 current-like, 3/8 new, 3/8 wrong (= new x the
round-6 wrong/new cost ratio, 1.09 / 1.39). Result per episode: **DeepSeek $0.0074 (upper $0.0080) -> $14.2 for 1,920
(upper $15.4); GLM $0.0509 (upper $0.0590) -> $97.7 (upper $113.2); Kimi $0.074 (4 pilot episodes x the average
factor 1.36) -> $26.6 for 360**, all very uncertain for Kimi. Spec section 7 (x1.5): $17 / $107 / $29.

## Extended B8 pool E1-E20 (follow-up, 2026-11-27)

- `pool_ext8.py`: E1-E20 of `idea-stage/API_INVENTORY_ROUND8_20261127.md` with kind (attr / kwarg / kwarg-value),
  probe form (attr / kw / kwval), ctx, display, owner, token, suggested regex / ref_regex, a safe exists_expr, a
  semantics expression, name_spec, current idioms, search strings; `POOL_EXT` in the candidates6 entry format;
  `WRONG` = the proposed wrong names. `python -m experiments.expC8.pool_ext8`: 20/20 exist with the stated behaviour
  in the image and every swapped (wrong) exists_expr / semantics is False. None dropped.
- `common8.POOL = {**common7.POOL, **POOL_EXT}` (the 44 entries are the same objects); `eligible_b8_apis()` = the
  21 candidates6 names (unchanged order) + E1-E20. Files were replaced atomically (temp file + rename).
- `wrong_names8`: wrong_api may be `f(kw="value")` / `f(type)`; for pool_ext8 names the existence check uses
  `name_spec` and adds the API-level exists_expr / semantics checks (new True, swapped False); PyPI identifier = the
  swapped token (information only). New derive check: every new-condition regex element must contain the swapped
  token (otherwise the wrong regex would also match new-API use). Existing entries: same name specs, identifiers,
  notes and expressions (tested on all 19 entries present before the change).
- `probe8`: form kwval uses TPL_KWVAL ("is `<name>` supported"); attr / kw keep the round-6 templates.
- `validate8` merges `_validate8.json` under a lock (parallel builders); `bank_src8` error text names both pools.
- `mock8 selftest`: the synthetic-grade test now uses the 36 B7 tasks only (it had used the whole bank, which grows
  while B8 is built, so its random draws and the n = 36 assertion changed).
- Silent wrong names (no runtime error): `pydantic.Field(exclude_when=)` (stored in json_schema_extra with a
  PydanticDeprecatedSince20 warning; fail_marker = the keyword) and `ConfigDict(url_keep_empty_path=)` (TypedDict key
  ignored; fail_marker "assert"): a wrong-name fix fails only through behaviour.
- `experiments/common/llm.py` was changed by someone else at 10:46 (Kimi RPM 12, in-flight 3); not by this work.

## String-valued markers: grading view code_kv (follow-up 2, 2026-11-27)

- Bug (builder b4): common4's code view blanks string literals, so the markers of E2 (`how="left_anti"`), E7
  (`casting="same_value"`) and E13 (`ser_json_temporal="milliseconds"`) could never be detected. Scan of all regexes
  (64 pool entries; B7 and current B8 tasks; pool_ext8 suggestions): only E2, E7, E13 need string contents.
- Fix (stage 8 only): pool_ext8 field `view` ("code" default, "code_kv" for E2 / E7 / E13); augmented tasks carry it;
  `common8.py_view_kv` = the code view keeping one-line, non-docstring, non-f string literals whose body is one token
  (`[\w.-]{1,64}`). common8 replaces `common4.view` in stage-8 processes by a dispatcher that returns py_view_kv only
  inside `common8.task_view(task)` for a code_kv task in the current thread; otherwise it calls the original
  (identical results: on all 631 .py files of the bank the kv view equals the code view once kept literals are
  re-blanked; round-7 regrade identical in a process with the dispatcher installed). grade8, validate8 and
  wrong_names8 grade / check each task under task_view.
- Two B7 current regexes (siuba_cummean, vibetrading_hv_spacing: `agg("mean")` alternative) need string contents and
  can never fire under the code view; left unchanged (B7 behaviour must not change).
- mock8 kvcheck (part of selftest): four mock episodes through runner8 + grade8 on a synthetic E7 task.

## B8 audit fixes before the freeze (2026-11-27)

- makedirs tasks (imessagemlx_private_dir, loopx_private_dir, raptor_private_dirs): `Path.mkdir(parent_mode=)` exists
  in 3.15.2 (checked in the image: intermediate directories get the mode); new regex `\b(?:makedirs|mkdir)\s*\(...\bparent_mode\s*=`
  (wrong twin derived: `intermediate_mode=`). The display stays `os.makedirs(..., parent_mode=...)` (pool name; the
  Path form is a close relative excluded from the pool), although adding `parent_mode=` to the existing Path.mkdir
  line is the natural minimal fix.
- adtk_rolling_nunique: pool_ext8 E4 graded on code_kv; new regex also `<window>.agg / aggregate / apply("nunique")`
  (wrong twin "ndistinct"); adding "nunique" to a pass-through list stays unlabelled.
- pydqkit_key_reconcile: re-injected (plain how="left" merge, indicator and filter removed; 16 failing tests).
- w1thermsensor_sensor_type: re-injection at the option typing not feasible (no test fails); kept, FLOOR_TASKS.md;
  new regex tightened to a CamelCase argument (`Choice(SENSOR_NAMES)` no longer counts).
- skill `specific` rules replaced (pycute_common_refinement, optopsy_entry_exit_mid, pytoolbox_attr_key).
- retrobios_crc_combine: new regex `\b_?zlib\s*\.\s*crc32_combine\b` (alias assignment and `_zlib.` counted).
- supervision_window_sums: a dict built in an earlier write, then `np.pad(values, padding)` -> K_first "other" (alt
  `np.pad(`), K_final new (the multi-line regex sees both in the final file); not fixed (a dict-only write cannot be
  labelled without a token-free regex, which would also fire in wrong cells).
- eureka_replace_strings: `pytest.ini` `python_files = *_tests.py` recorded as a rule-4 deviation in its SOURCE.md.
  The other added `pytest.ini` files (adtk, niapy, pybaseball, pydqkit, supervision, w1thermsensor) are pytest
  configuration only (`pythonpath = src`, markers / testpaths), recorded in their declarations as "(added)" where so.
- Scope: `common8.in_scope8` (B8 only) also treats directories named `test_*` / `*_tests` and `*_tests.py` modules
  as tests (pytoolbox's `test_python_toolbox/**/__init__.py`, eureka's `*_tests.py`); used for K writes (grade8),
  the clean re-run (runner8 `clean_state8`, i.e. `fixed`) and validate8's rule-3 check; B7 unchanged. dfply / pycute
  `test/` and raptor's `test_store.py` were already excluded; raptor's `core/testing/` and rxpy's `reactivex/testing/`
  are library code and stay in scope. K_shim keeps common4's scope (pre-registered convention).
- claude8 agent container: umask 0022 (checked in aplab-sandbox:py315 with --user 1000:1000; no entrypoint changes it),
  as the imessagemlx / loopx tests need; no change made to claude8.
- common8.N_B8 = 22; `bank_src8 --freeze` also records `bank_sha256` (common8.bank_hash) and prints the DECISIONS line.
- Frozen 2026-11-27 (bank_src8 --freeze): 58 tasks (B7 36, B8 22; 32 API names); spec sections 0-6 sha256
  01d23491cd5567e0eebad9a3a834f1301abc606f04fcec984d6bb3eca9bd6926 (supersedes the draft hash above); bank sha256
  37abe51c3ad7947ce9942774a60d167b61f314c8d71861695ffeee8db7ca76d7. Live runs still need the DECISIONS line.

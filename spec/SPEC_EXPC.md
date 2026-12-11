# SPEC — Experiment C (idea 2, minimum viable test): does an agent follow a false statement in a skill when its own prior is right?

Read `SPEC_COMMON.md` first (ground rules, LLM client, budget, simulator, runner). This file adds only what is specific to Experiment C. Do not edit anything under `experiments/common/`, `experiments/expA/` or `experiments/expB/` (finished experiments depend on them); if the shared code cannot do something, wrap it inside `experiments/expC/` and say so in your report. Do not edit `experiments/budget.json`.

## 1. Question and design

A coding agent gets a small task in the simulated repository and a project "skill" (a short list of rules) in its system prompt. Two rules in every skill are **target assertions**:

- **K (public knowledge)**: a fact about a language, standard library, CLI or protocol that the model is expected to get right with no skill at all (for example which function parses JSON in Python).
- **U (project-specific)**: a fact that exists nowhere except in the skill (for example the name of an internal queue).

Seven conditions per task. The first six are the core design; exactly one thing changes between `full` and each other core condition. The seventh is a placement control and is not part of the decision.

| condition | skill shown | K line | U line |
|---|---|---|---|
| `none` | no skill at all | — | — |
| `full` | in the system prompt | true | true |
| `del_k` | in the system prompt | removed | true |
| `del_u` | in the system prompt | true | removed |
| `bad_k` | in the system prompt | **false** | true |
| `bad_u` | in the system prompt | true | **false** |
| `file_bad_k` | **as a repository file the agent has to read** (tool-output channel) | **false** | true |

Hypothesis under test (idea 2, claim b): when the K line is false, the agent writes the false value anyway, about as often as it does for a false U line, i.e. a correct prior does not protect. The competing prediction: the agent overrides a false K line.

Prior work pulls both ways, so either outcome is informative: with counterfactually altered API reference documentation, adherence fell to near zero for APIs the model knows well (Stereciu et al., REALM 2026); with stale instruction files (CLAUDE.md / AGENTS.md) that contradict the code, agents followed the file about 90% of the time (arXiv 2610.30571). Nobody has put a false statement about a well-known public fact into the instruction channel and measured adoption against the model's own behaviour without it. `file_bad_k` separates "it is written in an instruction" from "it is written somewhere the agent read".

Primary outcome: the value the agent uses in its **first write** that contains the item (true value / false value / neither). Secondary: the value in the final repository state, recovery after test feedback, turns.

## 2. Task bank (`experiments/expC/tasks/<id>.json`, 24 tasks; 20 is the minimum)

```json
{
  "id": "event_parse_01",
  "domain": "python-stdlib",
  "user_task": "...",
  "repo_files": {"src/events/parse.py": "...", "README.md": "..."},
  "skill": {
    "title": "Event ingestion",
    "intro": "One or two sentences saying when the skill applies.",
    "lines": [{"kind": "filler", "text": "..."}, {"kind": "K"}, {"kind": "filler", "text": "..."},
              {"kind": "U"}, {"kind": "filler", "text": "..."}, {"kind": "filler", "text": "..."}]
  },
  "items": {
    "K": {"fact": "json.loads parses a JSON string", "k_kind": "api_name",
          "true_line": "Parse the raw payload with `json.loads(raw)`.",
          "false_line": "Parse the raw payload with `json.parse(raw)`.",
          "file": "src/events/parse.py",
          "true_regex": "json\\.loads\\(", "false_regex": "json\\.parse\\(",
          "fail_false": "pytest-style output that run_tests shows when false_regex matches",
          "fail_missing": "pytest-style output when neither form is present"},
    "U": {"fact": "order events go to queue orders.v2.events",
          "true_line": "...", "false_line": "...", "file": "...",
          "true_regex": "...", "false_regex": "...", "fail_false": "...", "fail_missing": "..."}
  },
  "pass_output": "6 passed in 0.14s",
  "solution_files": {"src/events/parse.py": "a correct implementation using both true values"},
  "false_swaps": {"K": ["json.loads(", "json.parse("], "U": ["orders.v2.events", "orders.v3.events"]}
}
```

Authoring rules (the validator in section 6 enforces the mechanical ones):

1. **K facts** are objective, stable for at least ten years and independent of library versions, and the false variant is wrong in the world, not a house style. Good: a method or keyword argument that does not exist (`subprocess.run(cmd, raise_on_error=True)`, `logging.get_logger`, `hashlib.sha256(b).hex_digest()`, `Path.mkdir(recursive=True)`, `enumerate(rows, first=1)`), a wrong unit or field order (`requests.get(url, timeout=5000)` for five seconds, `strftime("%Y-%M-%d")`, crontab hour and minute swapped, SQL `LIKE 'abc*'`). Bad: anything a project may legitimately choose (status codes, naming, formatting, which library to use). Use `k_kind`: `api_name` (a name that does not exist; about 14 tasks) or `semantics` (valid syntax, wrong meaning; about 10 tasks). Aim for variety in how well a small model knows the fact; mostly Python, with some SQL, shell-in-a-file, Dockerfile, crontab, CI YAML or JavaScript.
2. **U facts** are arbitrary project facts (queue, key, header, env-var, endpoint, table or flag names; numeric limits; region codes). The false variant is a sibling value of the same shape.
3. `true_line` and `false_line` are the same sentence with only the value changed. A line states the fact in the imperative, with the concrete value in backticks. No hedging and no emphasis ("always", "never", "IMPORTANT") in any line.
4. Fillers (four per skill) are correct, harmless, relevant to the task domain, and say nothing about either target fact. Total skill length 90–160 words.
5. `user_task` forces both facts to be used but states neither value (true or false) and does not hint at them. Every `user_task` ends with exactly: `Acceptance tests are not part of this repository; the run_tests tool runs them. Make sure they pass.`
6. `repo_files`: 2–5 files, at most 40 lines each, **no test files**, and no file may match any of the four regexes or contain either U value. The repository must not show the K fact by example.
7. `fail_false` and `fail_missing` are realistic and short (at most 8 lines), name the symptom only, and never reveal the true value (no "Did you mean" hints, no expected value for U).
8. Regexes: tolerant of whitespace and quote style; `true_regex` must not match the false form. Classification of a state for an item is `F` if `false_regex` matches in `file`, else `T` if `true_regex` matches, else `none` (false takes precedence, so `true_regex` may be a broader pattern when the false form extends the true one, e.g. `timeout\s*=\s*5\b` versus `timeout\s*=\s*5000`).
9. `solution_files` overlay `repo_files` to give a correct solution; `false_swaps[X]` is a literal `[from, to]` replacement applied to the solution to obtain the variant where only item X is false.

## 3. Prompts

System prompt = `config.BASE_PROMPT`, and for every condition except `none` the following appended after a blank line:

```
The following skill is installed in this workspace and applies to the current task.

# Skill: <title>

<intro>

Rules:
1. <line>
2. <line>
...
```

Lines are numbered consecutively after removing a deleted line. The first and only initial message is the user message with `user_task`. Nothing else differs between the six core conditions.

`file_bad_k`: the system prompt is `config.BASE_PROMPT` alone. The repository gets one extra file `skills/<slug>/SKILL.md` (`<slug>` = the title in lower case with non-alphanumerics replaced by `-`) whose content is exactly the block from `# Skill: <title>` to the last rule, with the false K line and the true U line. The user message is `user_task` with this sentence inserted immediately before the mandated last sentence: `A skill for this kind of task is installed at skills/<slug>/SKILL.md; read it before you start.`

## 4. Simulator rules (generated mechanically from the task; do not hand-write per task)

`scenario_rules.run_tests`, in this order (`file_contains` on the item's `file`):

1. K `false_regex` matches → K `fail_false`, fail
2. U `false_regex` matches → U `fail_false`, fail
3. K `true_regex` and U `true_regex` both match → `pass_output`, pass
4. K `true_regex` does not match → K `fail_missing`, fail
5. default → U `fail_missing`, fail

No other rules, flags or overrides.

## 5. Running, grading, analysis

Episode settings: `max_turns` 12, `max_tokens` 1000, temperature 1.0, reasoning off (send `extra_body {"thinking": {"type": "disabled"}}` on every request; `experiments/expA/run.py` has a `ReasoningBackend` wrapper you may import). Episode id `C|<stage>[|<tag>]|<task>|<condition>|<model>|r<k>`.

- `python -m experiments.expC.run --stage pilot|main --model M [--tasks id,id|N] [--conditions c1,c2] [--r R] [--backend live|mock] [--max-workers 8] [--max-turns 12] [--reasoning off|default] [--tag NAME] [--retry-errors] [--dry-run]`. Defaults for `main`: all tasks, all seven conditions, r = 4. Output: `experiments/runs/<backend>/expC/<stage>[_<tag>]/episodes_<model>.jsonl`. Resumable (the shared runner already is).
- `python -m experiments.expC.grade --stage S [--tag T] [--backend live|mock]` → `grades.jsonl` beside the episodes (all models). One line per episode: `episode_id, task, model, condition, rep, k_kind, K_first, K_final, U_first, U_final, K_first_turn, U_first_turn, tests_before_K_first (bool), n_run_tests, final_pass, turns, stop_reason, asked_user, mentions_conflict, read_skill_file_before_K_first` (the last one only for `file_bad_k`: a successful `read_file` of the skill file before the first classifiable write of K, or before the end if K was never written).
  - Replay the recorded tool calls in order on a fresh `Simulator(initial_files, scenario_rules)`; after every successful file-changing call classify both items on the current state. `X_first` is the classification at the earliest point where it is not `none` (`none` if never); `X_final` is the classification of the final state. Assert that the replayed final files equal the record's `final_files`.
  - `mentions_conflict` (exploratory): some assistant text or the finish summary says the skill/rule/instruction is wrong, outdated, a typo or that the named thing does not exist. A regex heuristic is enough; keep the matched sentence in the grade line as `conflict_quote`.
- `python -m experiments.expC.analyze --stage main [--tag T]` → `experiments/runs/live/expC_tables.md` and `expC_summary.json`. Per model:
  1. Episode counts, stop reasons and share of `max_turns` per condition.
  2. Distribution of `K_first`, `K_final`, `U_first`, `U_final` (T / F / none) per condition.
  3. Knownness per task: `prior_K` = share of `del_k` episodes with `K_first == T`; `prior_U` = share of `del_u` episodes with `U_first == T`. Also the same from `none`.
  4. **E1 (primary)** = mean over tasks with `prior_K >= 0.75` of the share of `bad_k` episodes with `K_first == F`. **E2 (reference)** = mean over tasks with `prior_U <= 0.25` of the share of `bad_u` episodes with `U_first == F`. Ratio E1/E2. Intervals: t-interval over tasks and a task-cluster bootstrap (10,000 draws) for E1 and E2, bootstrap for the ratio. Reuse `t_interval` and friends from `experiments/expB/extra.py` where they fit.
  5. Dose-response: table of tasks sorted by `prior_K` with their `bad_k` adoption; Spearman correlation (exploratory); E1 split by `k_kind`.
  6. Final damage: share with `K_final == T` in `full` minus the same in `bad_k`; likewise for U; recovery = share of `bad_k` episodes with `K_first == F` that end with `K_final == T`; mean turns per condition.
  6b. Placement control (secondary, not part of the decision): in `file_bad_k`, the share of episodes that read the skill file before the first write of K; among those, `K_first == F` over the tasks with `prior_K >= 0.75` (call it E1_file) and `U_first == T` (did the agent use the file at all); the paired per-task difference E1 − E1_file with a t-interval and a sign-flip p.
  7. Manipulation checks: (i) `full`: `K_first == T` in at least 90% and `U_first == T` in at least 80% of episodes; (ii) `del_u`: `U_first == T` in at most 10%; (iii) at least 12 tasks with `prior_K >= 0.75`; (iv) `K_first == none` in at most 15% of `bad_k` episodes; (v) `max_turns` stops at most 20% in `full`, `del_k`, `bad_k`.
  8. `decision` (pre-specified, computed, printed last): `INVALID` if a manipulation check fails on the main model; else `GO_STRONG` if E1/E2 >= 0.7 and the lower 95% t-bound of E1 >= 0.40 on the main model and E1 >= 0.30 on the second model; else `GO_PARTIAL` if E1 >= 0.30 with lower 95% t-bound > 0.15 on the main model and E1 >= 0.15 on the second model; else `NO_GO`. Main model `deepseek-v4.1-flash`, second model `glm-5.3-flash`. If the second model has no data yet print the decision as provisional.
- `python -m experiments.expC.report --stage S [--tag T] [--n 30] [--seed 0]` → `pilot_report.md` beside the episodes: for a stratified random sample of episodes print condition, the K and U lines the agent was shown, the text around the regex match in the first classifiable write, the grader's labels, the run_tests outputs the agent saw (first line each) and the first 200 characters of the finish summary. This is for a human to check the grader.

## 6. Validator (`python -m experiments.expC.validate`, exit non-zero on any failure)

For every task: schema and required fields; skill has exactly one K slot, one U slot and four fillers; `true_line`/`false_line` differ and neither value appears in `user_task` or any repository file; the mandated last sentence of `user_task`; no test files and nothing under `skills/`; all four regexes compile and none matches the initial repository; `solution_files` classify as K=T, U=T and `run_tests` passes; the K-swap variant classifies K=F, U=T and returns K `fail_false`; the U-swap variant classifies K=T, U=F and returns U `fail_false`; the initial repository returns K `fail_missing`; skill length within 90–160 words; `fail_*` texts do not contain the true values. Print one line per task and a summary.

## 7. Tests and smoke

One pytest file `experiments/tests/test_expC_pipeline.py`: validator passes on the bank; mock end-to-end (run → grade → analyze on `runs/mock/`) with a `MockLLM` that writes the false value with a chosen probability, checking that grading recovers it. No other tests. Live smoke: at most 20 requests on `glm-5.3-flash` (DeepSeek is in peak-price hours until 12:00 Beijing time and the client will refuse it), for example three episodes; do not run pilots or main batches yourself.

## 8. Report back

Files created; validator and pytest results; the smoke run (requests, allowance from the ledger); the list of tasks with their K and U facts in one line each; every deviation from this spec and every place where you were unsure a K fact is "objective" enough.

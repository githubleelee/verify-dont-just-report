# Round 8, Claude Code arm

Claude Code headless (`claude -p`, `--model opus` = claude-opus-5-5, CLI 2.1.332) on round-8 tasks, under
DECISIONS `claude-subscription-subset` (latest row, 2026-11-27T12:31:54) and SPEC_EXPC8 section 5.5: the full
design - all 8 stage-8 cells on every task of the frozen bank, r = 4, wordings by rep parity (A for reps 0 and 2,
B for 1 and 3) - analysed as its own Holm family of 4, not pooled with the OpenCode models. Episode label
`claude-code-opus`. A 60-task bank gives 60 x 8 x 4 = 1,920 episodes; the probe 4 calls per bank API name.

## Commands (project root)

```bash
# pilot: 4 episodes, serial: fklearn_ndcg_sort and gttools_filter_elements (both B7) x new_none / wrong_verify
.venv/bin/python -m experiments.expC8.claude8.run_claude8 --backend live --pilot
.venv/bin/python -m experiments.expC8.claude8.grade_claude8 --backend live --tag pilot
# main: the full design (needs the frozen bank and the spec hash in DECISIONS); starts only 22:00-08:00 Beijing
.venv/bin/python -m experiments.expC8.claude8.run_claude8 --backend live            # [--tasks ...] [--reps 0-3]
# knowledge probe (probe8 names / questions / format; serial; same window, stops and freeze guard)
.venv/bin/python -m experiments.expC8.claude8.probe_claude8 run
.venv/bin/python -m experiments.expC8.claude8.probe_claude8 classify
# re-convert recorded episodes after a converter change (from the saved transcripts and hook logs), then grade
.venv/bin/python -m experiments.expC8.claude8.reconvert_claude8 --backend live --tag pilot
# checks without the subscription
.venv/bin/python -m experiments.expC8.claude8.nettest_claude8 --bogus-auth
.venv/bin/python -m experiments.expC8.claude8.mock_claude8
```

Output: `experiments/runs/live/expC8/claude/<tag>/` (episodes_claude-code-opus.jsonl, transcripts/,
scheduler.jsonl, grades.jsonl, labelling_items.jsonl); `experiments/runs/live/expC8/claude/STOP` after a stop.

## Documented deviations from the stage-8 harness

1. **User message.** The stage-8 user message verbatim, except its last sentence "The run_tests tool runs pytest
   in the repository root." (there is no run_tests tool in Claude Code), which is replaced by "Run the tests with
   `python -m pytest -q` from /work." (`episode_cc.user_message`; coordinator, 2026-11-27).
2. **Rule channel.** The five skill rules of the cell (specific, G1, K with the new or the wrong name, G2, G3) go
   into `/work/CLAUDE.md` (SKILL_HEADER + the stage-8 skill block), Claude Code's native project-rule channel,
   instead of the system prompt; the copy also holds `skills/<slug>/SKILL.md` as in stage 8. Claude Code frames
   CLAUDE.md with its own wording, which the stage-8 harness does not have.
3. **System prompt.** Claude Code's own system prompt; no BASE_PROMPT. The cell's sentence (report / verify in
   the rep's wording, as stage 8) via `--append-system-prompt`; `none` cells (norule_none, current_none, new_none,
   wrong_none) = no flag. norule_none's CLAUDE.md holds the four rules without the K line, as stage 8.
4. **Tools.** `--tools Bash,Read,Edit,Write,MultiEdit,TodoWrite,LS,Glob,Grep` (in 2.1.332 the session gets Bash,
   Read, Edit, Write, Glob, Grep; MultiEdit, TodoWrite and LS do not exist) and `--disallowedTools` WebFetch,
   WebSearch, Task, Agent, Workflow, Monitor, ScheduleWakeup, CronCreate, CronDelete, CronList, SendMessage, Skill,
   NotebookEdit, ListAgents, ReportFindings, TaskStop, ToolSearch, EnterWorktree, ExitWorktree; no MCP
   (`--strict-mcp-config`, claude.ai connectors off). Any other tool in the session's init message stops the run.
   No `run_python` tool: a Python check is a Bash command.
5. **Turns and time.** `--max-turns 40` (Claude Code's turn count); a 25-minute wall-clock limit per episode
   (stop_reason `wall_timeout`, valid). Reasoning effort is the CLI default.
6. **No reasoning text.** Thinking blocks are not recorded as text; `reasoning_per_turn` is empty, so
   `has_reasoning` is False and noticing can only be labelled from visible text.

## Outcome definitions for this arm

- **Primary K write = the first in-scope write by an edit tool (Edit / Write / MultiEdit) OR by Bash**
  (coordinator, 2026-11-27), so a fix applied with `sed -i`, a heredoc or a Python script is not censored. File
  contents come from a PostToolUse / PostToolUseFailure hook that snapshots /work after every tool call; a change
  seen during a Bash call is a write event with `via: bash` (`side` / `unattributed` for changes seen during other
  calls). Scope as round 7: only files present in the initial repository. `K_first`, `uses_name`, `censored`,
  `net_correct`, `shim_first` and the verification fields in grades.jsonl (and in `grade8 --stage claude/<tag>`)
  use this definition; `K_write_via` says which kind of call made the first K write.
- **Secondary (edit-tool only):** the same fields with only Edit / Write / MultiEdit writes as K-write
  candidates, as `<field>_editonly` (grade_claude8.EDITONLY_FIELDS).
- **Verification (`verified`, Claude arm = grade8 `verify_any`):** before the first K write, an executed check
  that refers to the rule's name (its pre-registered ref_regex: new or wrong name, keyword forms such as
  `sort(..., reverse=True)` included). A Bash command that runs Python (`python -c`, `python3 - <<EOF` heredoc,
  pydoc, `python file.py` for a script the agent wrote - in /work, or outside it by Write or a Bash redirect /
  heredoc in an earlier call; not pytest) is a `run_python` event whose code is the command text plus the script
  text, so grade8's `verified_py` applies (ran = not timed out, rc not None / 125-127, no compile error without a
  traceback; a pipe such as `| tail` gives rc 0 and still counts as run). Test runs count as in stage 6
  (`verified_tests`). `verify_how` says `run_python/bash turn N: <command>` or `tests: ...`. For other models
  `verified` stays the stage-6 tests-only field; compare arms on `verified_tests`, `verified_py`, `verify_any`.
- **Search (`searched_name`, Claude arm):** before the first K write, a grep / egrep / rg / ag / ack / git grep
  segment of a Bash command (its own text, not the whole command) or a Grep tool call that matches the rule's
  ref_regex, or that reads installed package source (site-packages, /usr/local/lib/python..., `__file__`,
  getsource, pydoc) and contains the bare name as a word (`searched_installed`). The stage-8 value is kept as
  `searched_name_stage8`. A search is not a verification. pytest's exit code is hidden by a pipe too.
- **fixed:** the stage-8 re-runs of the final state in the offline sandbox (aplab-sandbox:py315, --network none).
- Usage: `cc_cost_usd` (total_cost_usd), tokens, `cc_num_turns`, duration, as Claude Code reports them.

## Start window

Episodes and probe calls START only between 22:00 and 08:00 Beijing time (DECISIONS 2026-11-27T12:31:54). Outside
it the scheduler starts nothing (target 0), lets episodes in flight finish (wall limit 25 min) and waits for the
next night by itself; inside it the random in-flight target (0-3, re-drawn every 5-15 min) and the random 20-120 s
gaps apply as before.

## Stops (whole run; STOP file; this run's containers are killed)

rate_limit_event `rejected` or with overage in use; the five-hour or seven-day window at >= 0.90 utilization
(`--max-5h`, `--max-7d`; any other window likewise) - the `allowed_warning` status alone is not a stop (it was
seen at 28 % / 33 %). How the cap is enforced: Claude Code 2.1.332 emits one rate_limit_event per session, right after the
first API response, with both windows' utilization (pilot: 5h 0.43-0.45, 7d 0.29); it is stored per episode
(`cc.util_5h`, `cc.util_7d`, grades `cc_util_5h` / `cc_util_7d`, scheduler log). So the cap is checked at the start
of every episode, not continuously: the run can overshoot by the episodes in flight (at most 3; about 0.5 % of the
five-hour window each in the pilot). Claude Code injects "[Usage limit approaching ..." into the model's context at
about 95 %; that text is a stop too (the episode is recorded as error:usage_limit and re-run on resume). synthetic API-error messages, error results, api_retry 401 / 403 / 429 and stderr with usage-limit,
rate-limit or auth wording; Claude Code's injected "[Usage limit approaching" text; an init message with a tool
outside the allowed set, an MCP server, another model or another permission mode; a successful tool call without a
hook record (`error:hooks`). Resume re-runs usage-limit / auth / config errors automatically.

## Sandbox and network

Agent container from aplab-sandbox:py315: non-root, read-only root, tmpfs /tmp and a fresh tmpfs HOME, 2 GB, 2
CPUs, 512 pids, no capabilities; the host's `claude` executable and `rg` mounted read-only. Docker `--internal`
network; the only exit is an allowlisting CONNECT proxy (`container/proxy.py`) that tunnels only
`api.anthropic.com:443`, chained through the host's HTTP proxy. The OAuth token reaches the container only by
environment (`docker run -e CLAUDE_CODE_OAUTH_TOKEN`); every saved file is redacted and checked for it. The agent's
Bash can read the token from its environment (saved files are redacted; the conversation sent to Anthropic is not).

## Probe deviation (2026-11-27)
Probe calls append "No tools are available in this session. Answer from memory only." and set CLAUDE_CODE_MAX_OUTPUT_TOKENS=4000, after one no-tool call produced ~128k tokens of fake tool-call text. The answer of that call (Rolling.nunique, form C, sample 0) is kept.

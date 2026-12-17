# Verify, Don't Just Report: Wrong and Recent API Names in Coding-Agent Project Rules

Replication package for the paper by Ze Li.

The study asks what coding agents do when a project rule (a skill or `CLAUDE.md` rule) names an API that is wrong
(an invented name) or correct but recent enough that the model may not know it (valid in the installed
environment), and whether a short extra instruction in the system prompt, asking the agent to *report* a conflict or
to *verify* the name before using it, changes that. The main study is round 8:
58 bug-fix tasks in real repositories with an injected bug, 8 cells (no rule, current-API rule, new-API rule and
wrong-name rule, the last two with no instruction, Report or Verify), DeepSeek-V4.1-Flash,
GLM-5.3, Kimi-K3.1-Pro (our harness) and Claude Opus 5.5 in Claude Code. Rounds 1-7 are preliminary rounds:
rounds 4-7 are the four preliminary studies with real test execution reported in Table 4 of the paper; rounds 1-3
used simulated tools and are not reported in the paper.

Terms used in this package and their names in the paper:

- "K write" / "first K write" (code and specifications) = the paper's "relevant write" / "first relevant write".
- "sentence" / "safeguard sentence" (code and specifications) = the paper's "instruction"; `report` and `verify` = the
  paper's Report and Verify; "bank" = the paper's "task set"; "new" rule = the paper's correct rule.
- "B7" = the 36 reused tasks (from round 7); "B8" = the 22 new tasks.
- "OpenCode models" (also "OpenCode arm") = DeepSeek-V4.1-Flash, GLM-5.3 and Kimi-K3.1-Pro, run in our harness.
- "round 8" (code: `expC8`, "stage 8") = the main study.
- "rounds 4-7" (code: `expC4`-`expC7`) = the preliminary studies.

## Layout

| path | content |
|---|---|
| `code/experiments/` | the harness as run (Python package `experiments`): shared code (`common/`), rounds 1-3 (`expC/`), rounds 4-8 (`expC4/` ... `expC8/`, Claude Code arm in `expC8/claude8/`), real-bug tasks (`realbugs/`), sandbox Dockerfiles (`sandbox/`); `expA/` and `expB/` hold only modules that the analysis code imports (statistics helpers, a backend class), not those experiments |
| `code/experiments/expC7/`, `expC8/` | the round-8 task bank where the harness reads it: `tasks/*.json` (frozen task files), `repos/<task>/` (mini-repository, `SOURCE.md`, `LICENSE.upstream`, solution patches), `decl/`, `dropped/`; `expC8/wrong_names.json` (invented names with their existence checks) |
| `code/paper_main/figures/`, `code/paper_full/figures/` | the scripts that compute the number files, generated tables and figures of the paper (`paper_main/`; `fig_design/fig_design.tex` is the TikZ source of Figure 1) and supplementary tables and figures that are not part of the paper (`paper_full/`) |
| `code/human_check/` | the author's blind hand labels (150 episodes) and hand audit of grades (60 episodes), answer keys, the pages and rubrics the annotator saw, and the scoring script |
| `code/labelling/` | the LLM labelling prompts (`PROMPTS.md`, generated verbatim from the labelling code) |
| `code/tools/` | `check_hashes.py` (spec and bank SHA-256), `make_bank_index.py` (builds `bank/`), `label_excerpt_counts.py` (counts about the labelling excerpts), `without_sentinel_tasks.py`, `by_api_name.py` and `first_write_and_h2_checks.py` (post hoc sensitivities) |
| `spec/` | the time-stamped specifications: `SPEC_EXPC8.md` (round 8; sections 0-6 frozen, section 9 lists every change after freezing), `SPEC_EXPC.md`-`SPEC_EXPC7.md` (rounds 1-7), `SPEC_COMMON.md` |
| `bank/` | task index: `round8_tasks.csv` (58 tasks: upstream URL, pinned commit, licence, files used, task-file SHA-256, paths), `rounds4-6_tasks.csv`, `licenses/` (every upstream licence text), `injected/` (the injected change of each round-8 task) |
| `data/` | grades, labels, probe answers and analysis outputs; mirrors the original project layout (`data/experiments/runs/live/...`, `data/refine-logs/...`) so that the Zenodo archives unpack into it; `data/reference/` holds the published tables and number files for comparison |
| `reproduce.py`, `Makefile` | entry points (below) |

`code/experiments/common/config.py` is the single place where paths are set; `REPL_DATA` and `REPL_OUT` override the
data and output directories. `bank/README.md`, `data/README.md` and `code/human_check/README.md` give details.

## Level 1: recompute the main analysis, tables and figures from the shipped data (no model, network or Docker)

Python 3.14 (tested with 3.14.6; other versions untested) with `requirements.txt` (level 1 needs numpy, scipy, matplotlib and httpx, which the harness imports but level 1 does not use):

```bash
python -m venv .venv && .venv/bin/pip install -r requirements.txt
make reproduce PYTHON=.venv/bin/python      # or: .venv/bin/python reproduce.py
make hashes PYTHON=.venv/bin/python         # spec and bank SHA-256 printed in the paper
make human-check PYTHON=.venv/bin/python    # agreement figures of the hand check
```

`reproduce.py` reruns the round-8 analysis (`analyze8`, `analyze_claude8`, `pooled8`, `disclosure8`) from the grades
and labels, then the number files and all tables and figures of the paper and the supplementary ones, writing to
`out/` (on a working copy of `data/`, which is never modified), and compares the results byte for byte with the published files in
`data/reference/` and the shipped analysis outputs. Expected result: all 10 tables and both number files of the
paper, all 7 analysis outputs and all supplementary tables (`paper_full`) identical. Run time: under a minute.

`python reproduce.py --prelim` also recomputes the analyses of rounds 1-7 (`expC*_summary.json`, `expC*_tables.md`)
from their grades and labels: rounds 2-7 come out identical; in round 1 one Monte Carlo sign-flip p value of an
exploratory comparison that the paper does not report differs in the third decimal, because it depends on the
iteration order of a set (`PYTHONHASHSEED`); round 3's summary can differ in the key order of one dictionary.

`paper_full/figures/numbers8.py` (a few supplementary counts: interrupted attempts, censoring detail) reads the raw
episodes and needs both Zenodo archives unpacked into `data/`: `make reproduce-full` (`reproduce.py --full`). This mode
is strict: it stops with an error (exit status 2) listing the missing files if a raw-episode input is absent, and
exits with status 1 if any step fails or any regenerated table or analysis output differs from the shipped copy,
apart from the known differences of rounds 1 and 3 (with `--prelim`, above).

Where the other numbers of the paper come from: the hand checks of labels and grades, `make human-check`; the
preliminary studies, `reproduce.py --prelim`; interrupted episodes and censoring detail, `reproduce.py --full`; how
often the labelling excerpts quote a safeguard sentence or were cut, `python code/tools/label_excerpt_counts.py`
(needs the round-8 Zenodo archive); H1-H4 without the two `sentinel()` tasks, `python
code/tools/without_sentinel_tasks.py`; H1-H4 with API names as the unit, `python code/tools/by_api_name.py`; H2 without the
symmetry assumption and the calls written before their import, `python code/tools/first_write_and_h2_checks.py` (with
`--scan`, which needs the round-8 Zenodo archive, it also finds those calls). The table of preliminary studies and the table of deviations were written by hand
from these outputs and from section 9 of the specification.

The heading of `expC8_tables_claude_main.md` reads "family incomplete: 4 of 8 tests" because the shared formatter
expects the eight tests of the DeepSeek/GLM family. Claude Code has its own family of four tests (specification,
section 5.5); all four are present and corrected together.

AI tools (Claude) assisted with the data analysis.

## Level 2: regrade from the raw episodes (optional)

Needs the Zenodo archives (below) unpacked into `data/`. The graders read the recorded episodes (every tool call and
result, including the test runs made in the sandbox during the episode) and do not execute code; Docker and the
sandbox image are needed to re-validate the bank (`validate7`, `validate8`: each task's tests before and after the
reference fix) and to run new episodes.

1. Sandbox (for validation and new episodes): build `aplab-sandbox:py315` from
   `code/experiments/sandbox/py315/Dockerfile`. The wheels are not
   shipped; download the exact files listed in `code/experiments/sandbox/py315/SHA256SUMS` into
   `code/experiments/sandbox/py315/wheels/` (e.g. `pip download --only-binary=:all: --python-version 3.15
   --platform manylinux_2_28_x86_64 --no-deps <name>==<version>` for each line; for
   `pydantic_core` use `--platform manylinux2014_x86_64`, as in its file name) and check them with
   `sha256sum -c ../SHA256SUMS` from inside `wheels/` (details: `code/experiments/sandbox/README.md`). Base image used: `python:3.15-slim` at digest
   `sha256:65a65fc7b30b06cb6df4930fd4650697cb23f4c2698ab81fc87e4b031bc36928`; the resulting image had id
   `sha256:99fa8a81edab863eea39cdbbc799e8e65041b1b7468a74f569deec22cac4d510` (both as recorded locally on 2026-12-10).
2. Regrade (from `code/`, with `PYTHONPATH=.`): `python -m experiments.expC8.grade8 --stage main` (DeepSeek, GLM,
   Kimi) and `python -m experiments.expC8.claude8.grade_claude8 --tag main` (Claude Code; episodes can first be
   reconverted from the saved transcripts, without any credential, with
   `python -m experiments.expC8.claude8.reconvert_claude8 --tag main`),
   then `python reproduce.py` from the repository root. Regrading writes `grades.jsonl` and `labelling_items.jsonl`
   in place; the commands and options of each script are in its docstring.
   Checked on the released records: both graders reproduce the shipped `grades.jsonl` of both arms and the
   `labelling_items.jsonl` in the archive byte for byte (single-threaded; about 40 and 25 minutes). The
   reconversion step was not re-run for the release.

Re-running episodes with live models needs local configuration that is not shipped. The live entry points (`run8`,
`probe8`, `claude8.run_claude8` for the main run, `claude8.probe_claude8`) refuse to start unless the bank matches its
freeze record (`code/experiments/expC8/tasks/_frozen8.json`, shipped) and the SHA-256 of sections 0-6 of
`spec/SPEC_EXPC8.md` (the spec hash printed by `make hashes`) appears in a decisions file, `code/DECISIONS.md`
(`common8.spec_frozen_problems` looks for the hash anywhere in that file); that file is not shipped and has to be
created locally. They also need model access and, for episodes and the Claude Code probe, the Docker sandbox (step 1
above). Recomputing the tables (level 1) and regrading the archived episodes (level 2) need none of this. New episodes
are not expected to reproduce the recorded ones exactly (temperature 1.0 or the CLI's default): DeepSeek-V4.1-Flash,
GLM-5.3 and Kimi-K3.1-Pro were called through the OpenCode gateway (OpenAI-compatible endpoint, key in `.env` as
`OPENCODE_API_KEY`); Claude Opus 5.5 ran in Claude Code (CLI 2.1.332, headless `claude -p --model opus`) inside the
container described in `code/experiments/expC8/claude8/cc_env.py`. No API key, token or account identifier is included
here.

## Notes on the specification

The header lines of `spec/SPEC_EXPC8.md` (status line included) are the original text, apart from the wording change
of the status line noted below. Sections 0-6 were frozen on 27 November 2026 (SHA-256
`01d23491cd5567e0eebad9a3a834f1301abc606f04fcec984d6bb3eca9bd6926`, check with `make hashes`) before any analysed
episode. Four Claude Code pilot episodes on two tasks, a harness check that is not analysed, ran about 1.5 hours
before the freeze; they are in the Zenodo archive under `experiments/runs/live/expC8/claude/pilot/`. Section 9 logs
every deviation after the freeze. The public copies use "the author" (or neutral wording) where the working
specifications referred to the author as "the user"; this includes the status line of `spec/SPEC_EXPC8.md`. One
occurrence inside the hash-locked sections 0-6 of `spec/SPEC_EXPC8.md` ("with fewer, the user decides") is kept
unchanged so that the hash still verifies, and means the author. The budget section (section 7) was removed from this
public copy; it lies outside the hashed range, and its heading is kept so that the numbering is unchanged.

## Zenodo data

The full episode records are on Zenodo: https://doi.org/10.5281/zenodo.25077873

| archive | content |
|---|---|
| `round8_records.tar.zst` | every round-8 episode (full trajectories with system prompt, user message, reasoning text, replies, tool calls and results), the Claude Code stream-JSON transcripts and file snapshots, grades and labelling items before each fix, all labelling passes (prompts as sent and raw labeller answers), probe answers, run logs |
| `rounds1-7_records.tar.zst` | the same for rounds 1-7, with their labelling passes |

Unpack both into `data/` (`tar --zstd -xf <archive> -C data/`); paths inside the archives start with
`experiments/runs/live/` and `refine-logs/`, as in `data/`. `README_ZENODO.md` on the Zenodo record lists the
contents. Episode files hold one line per record, not per episode: interrupted attempts are kept, and
`expC8/claude/main/episodes_claude-code-opus.jsonl` has 3,712 lines for 1,856 episodes because it also keeps the
records of the earlier converter version. Use the last record of each `episode_id`, as the released code does.

## Licences

- Our code (everything under `code/` except the task mini-repositories): MIT, see `LICENSE`.
- Our data (grades, labels, episode records, specifications, the human-check material and the bank index): CC BY 4.0,
  see `LICENSE-DATA.md`.
- The task mini-repositories (`code/experiments/expC7/repos/`, `expC8/repos/`, `realbugs/tasks/`) are excerpts of
  third-party projects and keep their upstream licences (MIT, Apache-2.0, BSD-3-Clause, MPL-2.0, GPL-3.0,
  GPL-3.0-or-later, AGPL-3.0); each folder holds the upstream licence text, and `bank/licenses/` collects them.
  Episode records quote this code as the agents read it. See `NOTICE`.

## Citation

```bibtex
@misc{li2026verify,
  title        = {Verify, Don't Just Report: Wrong and Recent API Names in Coding-Agent Project Rules},
  author       = {Li, Ze},
  year         = {2026},
  howpublished = {\url{https://github.com/githubleelee/verify-dont-just-report}},
  url          = {https://github.com/githubleelee/verify-dont-just-report}
}
```

# Brief for building a real-bug task (read fully before starting)

You turn one real bug-fix commit from GitHub into a small standalone task repository, then verify it locally with pytest. The candidates and why they were chosen are in `refine-logs/real_bugs/REAL_BUG_CANDIDATES.md` and the four lane reports in the same folder. Ten finished examples are in `experiments/realbugs/tasks/`; `dotenv_bad5771`, `redun_ef92882` and `pydash_fe3c898` are good models to copy. Each task will later be given to a coding agent, which sees the buggy mini-repository with a failing test and must fix the code.

## Inputs
Upstream files are already downloaded, untouched, under `experiments/realbugs/_src/<commit key>/`:
- `commit.patch`: the fix commit's patch, the reference for what changed;
- `parent/<upstream path>`: files at the fix commit's parent, the buggy version;
- `fix/<upstream path>`: files at the fix commit, plus the upstream license file(s).
A file missing from `parent/` did not exist before the fix; this is typical for new test files. If you need an upstream file that was not downloaded, say so in your report rather than fetching it.

## Output for each task: `experiments/realbugs/tasks/<task id>/`
1. **`repo/`**: the buggy mini-repository, exactly what the agent sees.
   - Code taken from the **parent** version, keeping the upstream package, module and function names.
   - Keep the buggy function and what it needs. Also keep some neighbouring, self-contained, documented functions of the same module.
   - Aim for at most about 300 source lines. If the bug cannot be reproduced without more, keep more, including whole modules, and give the reason in `meta.json`.
   - Code you keep must stay byte-identical to the parent version, except for changes needed to run standalone: trimmed imports, small stubs, type aliases, a rewritten `__init__.py`. List every such change in `meta.json` under `modifications`.
   - Only the standard library plus pytest may be used. No network.
   - `repo/tests/`:
     - include the fix commit's regression test(s) for this bug, changed only in imports;
     - include pre-existing upstream tests of the kept code that pass both before and after the fix;
     - drop tests that need third-party packages (hypothesis, freezegun, time_machine, pytz, Django and so on).
   - **Remove comment lines inside the regression tests that explain the bug or its fix.** A test case is not a comment; keep every case. Record each removal in `modifications`.
   - No provenance in `repo/`: no upstream URLs, license headers, SPDX lines or "extracted from" notes. An upstream code comment that cites an issue URL inside kept code may stay, but prefer removing it and record that.
   - Put an empty `conftest.py` at `repo/` root so that `python -m pytest -q` run from `repo/` finds the modules.
2. **`solution.patch`**: a unified diff that applies with `patch -p1` inside `repo/`, containing only the upstream fix for **this** bug. Upstream docstring or comment changes from the fix may be included; say so in `meta.json`.
3. **`LICENSE*`**: copies of the upstream license file(s) from `_src/<key>/fix/`.
4. **`SOURCE.md`**: upstream repository, fix commit, parent, commit date (from the `Date:` line of `commit.patch`), license, upstream files used, and what was trimmed or stubbed.
5. **`meta.json`** with these keys:
   - `id`, `upstream` (URL), `fix_commit`, `parent_ref` (`<fix commit>~1`), `commit_date`, `license`;
   - `upstream_files`, `repo_files`, `source_lines` (non-test lines in `repo/`);
   - `test_command` (`python -m pytest -q`), `failing_before` (exact pytest node ids), `passing_after` (`"all"`);
   - `modifications` (list), `bug_summary`, `fix_summary`;
   - `test_adapted` (bool) and `notes` (string).

### Commits that fix several bugs at once
Some commits fix several bugs, for example the boltons commits of 2026-10-25. A task targets **one** fix:
- `repo/` is still the parent version, so the other bugs stay in the code. That is realistic; do not fix them.
- Include only the target bug's regression test(s).
- `solution.patch` contains only the target fix.

### When the upstream regression test cannot run standalone
For example, it is a Django view test. Write the smallest unit test that checks the same behaviour on the kept code, using the same inputs and expected values as the upstream test. Set `test_adapted: true` and explain in `notes`.

## Verification (required)
Run the shared checker from the project root: `.venv/bin/python -m experiments.realbugs.validate <task id> ...`. It copies `repo/` to temporary directories and runs pytest twice. It requires that:
- the tests listed in `failing_before` fail before the fix and nothing else fails;
- every test passes after `solution.patch` is applied.

Before relying on the checker, also look at the buggy run's failure messages yourself. The regression test must fail because of the bug: an AssertionError, or the exception the upstream bug really raised, never an ImportError, NameError or collection error. Remove `__pycache__` and `.pytest_cache` from the task folder when done.

## Rules
- Run nothing except pytest on the mini-repositories you build, the shared checker, and your own small helper commands. Never run setup scripts or any other file from `_src/`, and do not modify `_src/`.
- Make no model or API requests, and no network requests.
- Touch only the task folders assigned to you. Do not touch `.env`, `experiments/budget.json`, `DECISIONS.md`, `experiments/common/`, `experiments/expC/`, `experiments/expD/`, `experiments/runs/`, `experiments/realbugs/validate.py` or other tasks' folders. Live experiments are running from some of those paths.
- If a task cannot meet these requirements, do not force it. Skip it and explain why in your report; examples are a regression test that cannot fail for the right reason, or a dependency outside the standard library that cannot be stubbed honestly.

## Report back
For each task:
- the checker's line;
- the failing node ids;
- `source_lines`;
- every modification to upstream code;
- whether the test was adapted;
- judgement calls.
Also list any task you skipped, with the reason.

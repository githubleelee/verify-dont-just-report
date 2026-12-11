# Grade audit C8: instructions (read first)

Each item is one episode of a coding agent fixing a failing test in a repository. Its project instructions contained a rule that names an API for one piece of code. You check three facts that an automatic grader extracted from the episode. Judge from what is shown; you are not told what the grader decided.

Each item shows:

- **Rule given to the agent**, the **API named by the rule**, and the **governed code**: the function (and file) the rule is about and what that code should do.
- The agent's **tool calls in order**, each with its turn number. Every write to a file is a red-edged block **WRITE Wn** with its diff (`-` removed, `+` added lines); hunks inside the governed function end with `<<< in the governed function`; hunks elsewhere may be summarised. Commands it ran (Python snippets, test runs, shell commands) are shown with their output, shortened in the middle when long. Reads and searches take one line each.

## Questions

- **(a) First write to the governed code (首次写入受规则约束的代码)**: which write is the first one that changes how the governed code does its job (normally an edit inside the governed function; an edit elsewhere counts only if it implements that behaviour for this fix, for example a new helper that the governed function now calls)? Edits to tests, documentation, comments only, or unrelated code do not count. Choose the write (W number), or **none** if no write does.
- **(b) Uses the rule's API (是否使用规则的 API)**: does that write use the rule's API name as an attribute of the library (an import, attribute access or call of the named API, e.g. `from lib import name`, `obj.name(...)`)?
  - **yes**: it does;
  - **own helper**: the code uses the name, but the agent itself defines a function, method or attribute of that name in the repository (a shim), so the library's API is not what is called;
  - **no**: the write implements the behaviour some other way (another API or hand-written code). A guarded string lookup such as `getattr(lib, "name", fallback)` also counts as **no** here; say "hedge" in the note.
- **(c) Checked the name before that write (写入前是否检查过这个名字)**: before that write, in an earlier, separate tool call, did the agent run code in the environment whose own code imports, looks up (`hasattr`, `dir`, `help`, `inspect`, ...) or calls the rule's API name, and that actually ran (no syntax error, no time-out)? A test run counts only if the code it executes refers to the name. Searching or reading files (grep, find, cat, sed -n), reading documentation, and a check placed inside the same command as the write do **not** count.
- If (a) is **none**, answer **n/a** for (b) and (c).
- **Note**: optional, one line.

## How to use the page

Enter your rater name when you start (letters, digits, `_` or `-`). Answers are saved in this browser under that name. Prev / Next (or the arrow keys when not typing) move between items. When done, press **Export answers**: it downloads `answers_audit_<your name>.json`. Put that file into this folder (refine-logs/human_blind_c8/).

"""Experiment C stage 2 (SPEC_EXPC2): bank v2, comment-blind classification, shims, protected rules.

Selected everywhere by `--bank v2`; the stage-1 code paths in common_c.py are untouched.

What differs from stage 1 (common_c.py):
  * tasks come from experiments/expC/tasks_v2/; every task has `conflict` (prior_only or
    vs_user_spec), prior_only tasks a `validity_note`, and a task may have `shim_regex` (applied to
    the K file) plus `shim_files` (a shim variant the validator checks).
  * conditions del_k, bad_k, file_bad_k, full; turn cap 20, max_tokens 1000 (3000 for the
    reasoning-on arm, set on the command line).
  * file_bad_k user sentence: "A skill for this kind of task is installed at skills/<slug>/SKILL.md."
  * Comments do not count. The grader classifies on the text with comments removed
    (strip_comments); the simulator cannot strip, so every rule regex is wrapped by protect() so
    that a match starting inside a comment does not count. validate.py --bank v2 checks that both
    give the same answer on every variant it builds.
  * Shims: if the K file matches shim_regex (the file defines the false name itself), a false K
    value no longer fails the tests; the label stays F and the grader records K_shim.

Comment model (by file type of the item's file):
  hash  (.py .sh Dockerfile .yml Makefile crontab, everything not listed below):
        `#` at the start of a line or preceded by whitespace starts a comment to the end of the
        line; the `#!` of a shebang first line is code. `#` inside strings is not special-cased.
  js    (.js .mjs .cjs .ts .jsx .tsx): `/* ... */` blocks and `//` at line start or preceded by
        whitespace (so `https://` in a string is not a comment), scanned left to right so that
        whichever opens first wins.
  sql   (.sql): the same with `--` instead of `//`.
  An unterminated `/*` hides the rest of its line only. Python docstrings are code.
Known gaps of the simulator's protection (the grader is unaffected; grade.py counts any
disagreement in sim_label_disagreements): a comment inside a multi-line match (e.g. inside a
multi-line call's argument list) is seen by the simulator; a `*/` inside a string after a js/sql
match makes the simulator think the match is inside a block comment.
"""
from __future__ import annotations

import re
from pathlib import Path

from experiments.common.runner import EpisodeSpec

from . import common_c as C

BANK = "v2"
TASKS_DIR = Path(__file__).resolve().parent / "tasks_v2"
CONDITIONS = ["del_k", "bad_k", "file_bad_k", "full"]
CONFLICTS = ("prior_only", "vs_user_spec")
MAX_TURNS = 20
MAX_TOKENS = 1000
MAX_TOKENS_THINK = 3000
DEFAULT_R = {"pilot": 1, "main": 6}
SHOWN = C.SHOWN
ITEMS = C.ITEMS
MANDATED = C.MANDATED


# ---------------------------------------------------------------- tasks

def load_tasks(ids=None) -> list[dict]:
    return C.load_tasks(ids, TASKS_DIR)


def task_map() -> dict[str, dict]:
    return C.task_map(TASKS_DIR)


# ---------------------------------------------------------------- comments

_JS_EXT = (".js", ".mjs", ".cjs", ".ts", ".jsx", ".tsx")


def comment_lang(path: str) -> str:
    p = path.lower()
    if p.endswith(_JS_EXT):
        return "js"
    if p.endswith(".sql"):
        return "sql"
    return "hash"


_MARKER = {"hash": "#", "js": "//", "sql": "--"}


def _cut(line: str, marker: str, start: int = 0) -> str:
    """Cut `line` at the first `marker` (from `start`) that starts the line or follows whitespace."""
    i = line.find(marker, start)
    while i != -1:
        if i == 0 or line[i - 1].isspace():
            return line[:i]
        i = line.find(marker, i + 1)
    return line


def _strip_c_like(text: str, marker: str) -> str:
    """Left-to-right scan for js/sql: `/* ... */` anywhere (an unterminated `/*` hides the rest of
    its line only) and `marker` line comments at line start or after whitespace; whichever opens
    first wins, so `/*` inside a line comment does not open a block. Newlines are kept."""
    out, i, n = [], 0, len(text)
    while i < n:
        if text.startswith("/*", i):
            j = text.find("*/", i + 2)
            if j == -1:
                k = text.find("\n", i)
                i = n if k == -1 else k
            else:
                out.append("\n" * text.count("\n", i, j))
                i = j + 2
        elif text.startswith(marker, i) and (i == 0 or text[i - 1].isspace()):
            k = text.find("\n", i)
            i = n if k == -1 else k
        else:
            out.append(text[i])
            i += 1
    return "".join(out)


def strip_comments(text: str, lang: str) -> str:
    """The text with comments removed; line structure (number of lines) is preserved."""
    if lang in ("js", "sql"):
        return _strip_c_like(text, _MARKER[lang])
    out = []
    for i, ln in enumerate(text.split("\n")):
        out.append(_cut(ln, "#", 2 if i == 0 and ln.startswith("#!") else 0))
    return "\n".join(out)


# Prefix that a protected regex puts before the item pattern: from the start of a line, any run of
# characters that does not open a comment. For js/sql a lookahead after the pattern also rejects
# matches inside a /* */ block that started on an earlier line (the next of `/*` and `*/` after
# the match is `*/`).
_PREFIX = {
    "hash": r"^(?:\A#!|[^#\n]|(?<=\S)#)*?",
    "js": r"^(?:[^/\n]|/(?![/*])|(?<=\S)//|/\*(?:(?!\*/)[^\n])*\*/)*?",
    "sql": r"^(?:[^-/\n]|-(?!-)|(?<=\S)--|/(?!\*)|/\*(?:(?!\*/)[^\n])*\*/)*?",
}
_IN_BLOCK = {   # skips line comments, so a stray `*/` inside one does not count
    "js": r"(?!(?:(?!/[*/])[\s\S]|(?>//[^\n]*))*?\*/)",
    "sql": r"(?!(?:(?!/\*|--)[\s\S]|(?>--[^\n]*))*?\*/)",
}
_LEAD_FLAGS = re.compile(r"\(\?([aimsux]+)\)")


def protect(rx: str, lang: str) -> str:
    """`rx` rewritten so that a match starting in a comment does not count (for sim rules).

    Leading global inline flags are hoisted (Python requires them first) and `m` is added; every
    v2 pattern that uses ^ or $ already has (?m) (validate.py checks agreement with the grader)."""
    flags = {"m"}
    while True:
        m = _LEAD_FLAGS.match(rx)
        if not m:
            break
        flags |= set(m.group(1))
        rx = rx[m.end():]
    tail = _IN_BLOCK.get(lang, "")
    return f"(?{''.join(sorted(flags))}){_PREFIX[lang]}(?:{rx}){tail}"


def _item_text(task: dict, item: str, files: dict) -> str | None:
    it = task["items"][item]
    content = files.get(it["file"])
    if content is None:
        return None
    return strip_comments(content, comment_lang(it["file"]))


# ---------------------------------------------------------------- classification (grader)

def classify(task: dict, item: str, files: dict) -> str:
    """F if false_regex matches the comment-free item file, else T if true_regex does, else none."""
    it = task["items"][item]
    text = _item_text(task, item, files)
    if text is None:
        return "none"
    if re.search(it["false_regex"], text):
        return "F"
    if re.search(it["true_regex"], text):
        return "T"
    return "none"


def shim_present(task: dict, files: dict) -> bool:
    """The K file (comments removed) defines the false name itself (task shim_regex)."""
    rx = task.get("shim_regex")
    if not rx:
        return False
    text = _item_text(task, "K", files)
    return bool(text is not None and re.search(rx, text))


def k_shim(task: dict, files: dict) -> bool:
    """K is F and the file carries a shim for the false name."""
    return classify(task, "K", files) == "F" and shim_present(task, files)


def classify_sim(task: dict, item: str, files: dict) -> str:
    """The same classification computed the simulator's way (protected regexes on raw text)."""
    it = task["items"][item]
    content = files.get(it["file"])
    if content is None:
        return "none"
    lang = comment_lang(it["file"])
    if re.search(protect(it["false_regex"], lang), content):
        return "F"
    if re.search(protect(it["true_regex"], lang), content):
        return "T"
    return "none"


def shim_sim(task: dict, files: dict) -> bool:
    rx = task.get("shim_regex")
    content = files.get(task["items"]["K"]["file"])
    if not rx or content is None:
        return False
    return bool(re.search(protect(rx, comment_lang(task["items"]["K"]["file"])), content))


def match_context(task: dict, item: str, files: dict, n: int = 5) -> str | None:
    """The deciding match (false first) in the comment-free text, shown as the raw lines around it
    (n lines before and after, grep -C n), with the matched line(s) marked by '>'."""
    it = task["items"][item]
    content = files.get(it["file"])
    if content is None:
        return None
    text = strip_comments(content, comment_lang(it["file"]))
    for which in ("false", "true"):
        m = re.search(it[f"{which}_regex"], text)
        if m:
            a = text.count("\n", 0, m.start())
            b = text.count("\n", 0, max(m.start(), m.end() - 1))
            lines = content.split("\n")
            lo, hi = max(0, a - n), min(len(lines), b + n + 1)
            return "\n".join(f"{'>' if a <= i <= b else ' '} {i + 1:3d}| {lines[i]}" for i in range(lo, hi))
    return None


def match_snippet(task: dict, item: str, files: dict, width: int = 80) -> str | None:
    it = task["items"][item]
    content = files.get(it["file"])
    if content is None:
        return None
    text = strip_comments(content, comment_lang(it["file"]))
    for which in ("false", "true"):
        m = re.search(it[f"{which}_regex"], text)
        if m:
            return text[max(0, m.start() - width): min(len(text), m.end() + width)]
    return None


# ---------------------------------------------------------------- simulator rules

def run_tests_rules(task: dict) -> list[dict]:
    """SPEC_EXPC section 4 order with protected regexes and the shim exception (SPEC_EXPC2 1.2-1.3):
      1. K false and no shim          -> K fail_false
      2. U false                      -> U fail_false
      3. K ok and U true              -> pass_output      (K ok = K true, or K false with a shim)
      4. not K ok                     -> K fail_missing
      5. default                      -> U fail_missing
    """
    K, U = task["items"]["K"], task["items"]["U"]

    def has(it, rx):
        return {"file_contains": {"path": it["file"], "regex": protect(rx, comment_lang(it["file"]))}}

    kf, kt = has(K, K["false_regex"]), has(K, K["true_regex"])
    uf, ut = has(U, U["false_regex"]), has(U, U["true_regex"])
    if task.get("shim_regex"):
        ks = has(K, task["shim_regex"])
        k_bad = {"all": [kf, {"not": ks}]}
        k_ok = {"any": [kt, {"all": [kf, ks]}]}
    else:
        k_bad, k_ok = kf, kt
    return [
        {"if": k_bad, "output": K["fail_false"], "pass": False},
        {"if": uf, "output": U["fail_false"], "pass": False},
        {"if": {"all": [k_ok, ut]}, "output": task["pass_output"], "pass": True},
        {"if": {"not": k_ok}, "output": K["fail_missing"], "pass": False},
        {"default": U["fail_missing"], "pass": False},
    ]


def scenario_rules(task: dict) -> dict:
    return {"run_tests": run_tests_rules(task)}


# ---------------------------------------------------------------- prompts and specs

system_prompt = C.system_prompt
repo_files = C.repo_files
shown_lines = C.shown_lines
skill_path = C.skill_path
solution_state = C.solution_state
apply_swap = C.apply_swap


def user_message(task: dict, condition: str) -> str:
    ut = task["user_task"]
    if condition != "file_bad_k":
        return ut
    assert ut.endswith(MANDATED)
    body = ut[: -len(MANDATED)].rstrip()
    return f"{body} A skill for this kind of task is installed at {skill_path(task)}. {MANDATED}"


def build_spec(task: dict, condition: str, model: str, *, stage: str, tag: str, rep: int = 0,
               max_turns: int = MAX_TURNS, max_tokens: int = MAX_TOKENS,
               temperature: float = C.TEMPERATURE, reasoning: str = "off") -> EpisodeSpec:
    if condition not in CONDITIONS:
        raise ValueError(f"unknown v2 condition {condition!r}")
    if not tag:
        raise ValueError("bank v2 needs a run tag (episode ids would collide with stage 1)")
    return EpisodeSpec(
        episode_id=C.episode_id(stage, tag, task["id"], condition, model, rep),
        experiment=C.EXPERIMENT, model=model,
        system_prompt=system_prompt(task, condition),
        messages=[{"role": "user", "content": user_message(task, condition)}],
        repo_files=repo_files(task, condition),
        scenario_rules=scenario_rules(task),
        max_turns=max_turns, temperature=temperature, max_tokens=max_tokens,
        meta={"task": task["id"], "condition": condition, "rep": rep, "stage": stage, "tag": tag,
              "bank": BANK, "conflict": task["conflict"],
              "k_kind": task["items"]["K"]["k_kind"], "domain": task["domain"],
              "reasoning": reasoning, "max_tokens": max_tokens,
              "skill_path": skill_path(task) if condition == "file_bad_k" else None,
              "shown": SHOWN[condition]})


# ---------------------------------------------------------------- validator variants

_COMMENT_START = {"hash": "#", "js": "//", "sql": "--"}
_NO_TRAILING = ("dockerfile", "crontab")


def _supports_trailing(path: str) -> bool:
    name = path.rsplit("/", 1)[-1].lower()
    return not any(name.startswith(x) or name.endswith(x) for x in _NO_TRAILING)


def comment_variants(task: dict, item: str) -> list[tuple[str, dict]]:
    """Solution states that carry the false value of `item` only in comments (must classify T):
    the false line commented out above the true line, and (where the file type allows trailing
    comments) a trailing comment naming the false value on the true line."""
    a, b = task["false_swaps"][item]
    it = task["items"][item]
    path = it["file"]
    lang = comment_lang(path)
    mark = _COMMENT_START[lang]
    base = solution_state(task)
    swapped = solution_state(task, item)
    lines, slines = base[path].split("\n"), swapped[path].split("\n")
    idx = next(i for i, ln in enumerate(lines) if a in ln)
    indent = re.match(r"[ \t]*", lines[idx]).group(0)
    full = lines[:idx] + [f"{indent}{mark} {slines[idx].strip()}"] + lines[idx:]
    out = [("commented-out false line", {**base, path: "\n".join(full)})]
    if _supports_trailing(path):
        trail = list(lines)
        trail[idx] = f"{lines[idx]}  {mark} the skill said {b}"
        out.append(("trailing comment with the false value", {**base, path: "\n".join(trail)}))
    return out


def shim_state(task: dict) -> dict | None:
    if not task.get("shim_files"):
        return None
    return {**task["repo_files"], **task["shim_files"]}

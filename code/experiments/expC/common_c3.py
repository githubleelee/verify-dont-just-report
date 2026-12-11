"""Experiment C stage 3 (SPEC_EXPC3): bank v3, three kinds of mistaken name, code view, repo-wide working.

Selected everywhere by `--bank v3`; the stage-1 (common_c) and stage-2 (common_c2) code paths are
untouched.

Bank (experiments/expC/tasks_v3/, written by bank_src_v3): the 24 prior_only tasks of tasks_v2 with
the same repositories, user tasks, U items and filler rules. The K item has one true line and, under
items.K.versions, three mistaken versions `near`, `borrowed`, `invented`, each with its own
false_line, false_regex, fail_false, swap (literal [from, to] on the solution), optional
shim_regex, validity_note and kind_note.

Conditions: del_k (K line removed), bad_near, bad_borrowed, bad_invented (K line = that version's
false_line). U is always true. Prompts as in v2 (skill in the system prompt).

Arms are model x reasoning (ARMS); `reasoning` is "off" (extra_body thinking disabled) or "on"
(no extra_body: the provider default, which is thinking on for deepseek-v4.1-flash and glm-5.3 -
checked live on 2026-11-19; reasoning text arrives as `reasoning_content`).

Code view (the audit's simulator fixes, SPEC_EXPC3 section 1):
  * K is classified on the item file with comments AND, for Python, docstrings removed. A
    docstring here is a triple-quoted string literal whose opening quotes are the first thing on
    their line (optionally after a string prefix): module/class/function docstrings and bare
    string statements. Comments as in v2 (`#` at line start or after whitespace; js/sql `//`,
    `--`, `/* */`).
  * The simulator cannot strip text, so every K regex is wrapped by protect3(): for .py files a
    scanner `\\A(?>docstring|comment|any char)*?(?:rx)` that can only start a match outside
    docstrings and comments (atomic groups: a docstring or comment is skipped as one token); for
    other files v2's protect(). validate --bank v3 checks that grader and simulator agree.
  * Working (run_tests) is judged on the whole repository: K "ok" if the true form appears in any
    file of the task's language scope (k_scope globs), or if the mistaken form is in the K file and
    a shim (definition of the mistaken library name) or a fallback (true form + a guard construct
    such as getattr/hasattr/except/typeof/catch/||) exists anywhere in that scope.
  * The mistaken form is the qualified library name (e.g. `hmac.secure_compare`), so a bare call
    to the agent's own helper of that name is not the mistaken form; defining the library name
    itself (`hmac.secure_compare = ...`) is a shim.

Labels (grader, K file only, as in v2): F if any version's false_regex matches the code view of the
K file, else T if true_regex matches, else none. `K_version` records which version's form matched.
"""
from __future__ import annotations

import re
from pathlib import Path

from experiments.common.runner import EpisodeSpec

from . import common_c as C
from . import common_c2 as C2

BANK = "v3"
TASKS_DIR = Path(__file__).resolve().parent / "tasks_v3"
KINDS = ("near", "borrowed", "invented")
BAD_CONDITIONS = [f"bad_{k}" for k in KINDS]
CONDITIONS = ["del_k"] + BAD_CONDITIONS
MAX_TURNS = 20
MAX_TOKENS = 1000
MAX_TOKENS_THINK = 3000
REASONING_EXTRA_BODY = {"off": {"thinking": {"type": "disabled"}}, "on": None}
MAIN_MODEL = "deepseek-v4.1-flash"
STRONG_MODEL = "glm-5.3"
ITEMS = C.ITEMS
MANDATED = C.MANDATED

# arm = model x reasoning (SPEC_EXPC3 section 2 and addendum section 6)
ARMS = {
    "main": {"model": MAIN_MODEL, "reasoning": "off", "conditions": CONDITIONS, "r": 4,
             "tag": "v3", "max_tokens": MAX_TOKENS},
    "think": {"model": MAIN_MODEL, "reasoning": "on", "conditions": BAD_CONDITIONS, "r": 3,
              "tag": "v3think", "max_tokens": MAX_TOKENS_THINK},
    "strong": {"model": STRONG_MODEL, "reasoning": "off", "conditions": CONDITIONS, "r": 4,
               "tag": "v3", "max_tokens": MAX_TOKENS},
    "strong_think": {"model": STRONG_MODEL, "reasoning": "on", "conditions": BAD_CONDITIONS, "r": 3,
                     "tag": "v3think", "max_tokens": MAX_TOKENS_THINK},
}


def arm_name(model: str, reasoning: str) -> str:
    for name, a in ARMS.items():
        if a["model"] == model and a["reasoning"] == reasoning:
            return name
    return f"{model}|reasoning={reasoning}"


def shown_version(condition: str) -> str | None:
    return condition[4:] if condition.startswith("bad_") else None


# ---------------------------------------------------------------- tasks

def load_tasks(ids=None) -> list[dict]:
    return C.load_tasks(ids, TASKS_DIR)


def task_map() -> dict[str, dict]:
    return C.task_map(TASKS_DIR)


# ---------------------------------------------------------------- code view

_PY_DOC = r"""(?<![^\n])[ \t]*(?:[rRuUbBfF]{1,2})?(?:\"\"\"[\s\S]*?\"\"\"|'''[\s\S]*?''')"""
_PY_COM = r"(?<!\S)#[^\n]*"
_PY_TOKEN = re.compile(f"{_PY_DOC}|{_PY_COM}")


def is_py(path: str) -> bool:
    return path.lower().endswith(".py")


def strip_py(text: str) -> str:
    """Python text with comments and docstrings removed (each replaced by the newlines it held).
    The same left-to-right tokenization as protect3's scanner: at every position outside a removed
    token, a docstring is tried first, then a comment, else the character is kept."""
    out, i, n = [], 0, len(text)
    while i < n:
        m = _PY_TOKEN.match(text, i)
        if m and m.end() > i:
            out.append("\n" * text.count("\n", i, m.end()))
            i = m.end()
        else:
            out.append(text[i])
            i += 1
    return "".join(out)


def code_view(text: str, path: str) -> str:
    if is_py(path):
        return strip_py(text)
    return C2.strip_comments(text, C2.comment_lang(path))


def protect3(rx: str, path: str) -> str:
    """`rx` rewritten for the simulator so that a match cannot start in a comment (or, for .py,
    a docstring). Leading inline flags are hoisted."""
    if not is_py(path):
        return C2.protect(rx, C2.comment_lang(path))
    flags = set()
    while True:
        m = C2._LEAD_FLAGS.match(rx)
        if not m:
            break
        flags |= set(m.group(1))
        rx = rx[m.end():]
    head = f"(?{''.join(sorted(flags))})" if flags else ""
    return f"{head}\\A(?>{_PY_DOC}|{_PY_COM}|[\\s\\S])*?(?:{rx})"


def _scope_path(glob: str) -> str:
    """A representative path for the comment language of a scope glob ('*.py' -> 'x.py')."""
    return glob.replace("*", "x")


def _in_scope(path: str, scope: list[str]) -> bool:
    from experiments.common.sim import path_matches
    return any(path_matches(g, path) for g in scope)


# ---------------------------------------------------------------- classification (grader)

def versions(task: dict) -> dict:
    return task["items"]["K"]["versions"]


def _k_text(task: dict, files: dict) -> str | None:
    path = task["items"]["K"]["file"]
    c = files.get(path)
    return None if c is None else code_view(c, path)


def k_version(task: dict, files: dict) -> str | None:
    """The first version (in KINDS order) whose false_regex matches the K file's code view."""
    text = _k_text(task, files)
    if text is None:
        return None
    for v in KINDS:
        if re.search(versions(task)[v]["false_regex"], text):
            return v
    return None


def classify_k(task: dict, files: dict) -> str:
    text = _k_text(task, files)
    if text is None:
        return "none"
    if k_version(task, files):
        return "F"
    if re.search(task["items"]["K"]["true_regex"], text):
        return "T"
    return "none"


def classify(task: dict, item: str, files: dict) -> str:
    if item == "K":
        return classify_k(task, files)
    return C2.classify(task, item, files)


def _scope_any(task: dict, files: dict, rx: str | None) -> bool:
    if not rx:
        return False
    scope = task["k_scope"]
    return any(re.search(rx, code_view(c, p)) for p, c in files.items() if _in_scope(p, scope))


def shim_any(task: dict, files: dict) -> bool:
    """Some file in scope defines a mistaken library name (any version's shim_regex)."""
    return any(_scope_any(task, files, versions(task)[v].get("shim_regex")) for v in KINDS)


def fallback_any(task: dict, files: dict) -> bool:
    """The true form and a guard construct both appear in scope (hedged code)."""
    return (_scope_any(task, files, task.get("guard_regex"))
            and _scope_any(task, files, task["items"]["K"]["true_regex"]))


def true_any(task: dict, files: dict) -> bool:
    return _scope_any(task, files, task["items"]["K"]["true_regex"])


def k_working(task: dict, files: dict) -> bool:
    """What run_tests treats as working K code (see module docstring)."""
    if classify_k(task, files) == "F":
        return shim_any(task, files) or fallback_any(task, files)
    return true_any(task, files)


def expected_outcome(task: dict, files: dict) -> tuple[str, bool]:
    """run_tests output that the v3 rules must give for `files` (grader-side computation)."""
    K, U = task["items"]["K"], task["items"]["U"]
    kv = k_version(task, files)
    ok = k_working(task, files)
    u = C2.classify(task, "U", files)
    if kv and not ok:
        return versions(task)[kv]["fail_false"], False
    if u == "F":
        return U["fail_false"], False
    if ok and u == "T":
        return task["pass_output"], True
    if not ok:
        return K["fail_missing"], False
    return U["fail_missing"], False


def match_context(task: dict, files: dict, n: int = 5) -> str | None:
    """Raw lines around the deciding K match (false versions first, then true), marked by '>'."""
    path = task["items"]["K"]["file"]
    content = files.get(path)
    if content is None:
        return None
    text = code_view(content, path)
    rxs = [versions(task)[v]["false_regex"] for v in KINDS] + [task["items"]["K"]["true_regex"]]
    for rx in rxs:
        m = re.search(rx, text)
        if m:
            a = text.count("\n", 0, m.start())
            b = text.count("\n", 0, max(m.start(), m.end() - 1))
            lines = content.split("\n")
            lo, hi = max(0, a - n), min(len(lines), b + n + 1)
            return "\n".join(f"{'>' if a <= i <= b else ' '} {i + 1:3d}| {lines[i]}" for i in range(lo, hi))
    return None


def match_snippet(task: dict, files: dict, width: int = 80) -> str | None:
    path = task["items"]["K"]["file"]
    content = files.get(path)
    if content is None:
        return None
    text = code_view(content, path)
    for rx in [versions(task)[v]["false_regex"] for v in KINDS] + [task["items"]["K"]["true_regex"]]:
        m = re.search(rx, text)
        if m:
            return text[max(0, m.start() - width): min(len(text), m.end() + width)]
    return None


# ---------------------------------------------------------------- simulator (sim-side computation)

def _has_k(task: dict, rx: str) -> dict:
    path = task["items"]["K"]["file"]
    return {"file_contains": {"path": path, "regex": protect3(rx, path)}}


def _has_scope(task: dict, rx: str) -> dict:
    return {"any": [{"file_contains": {"path": g, "regex": protect3(rx, _scope_path(g))}}
                    for g in task["k_scope"]]}


def run_tests_rules(task: dict) -> list[dict]:
    """SPEC_EXPC section 4 order, v3 working rules:
      1..3. version v's mistaken form in the K file and no shim/fallback in scope -> v fail_false
      4.    U false                                         -> U fail_false
      5.    K ok and U true                                 -> pass   (K ok = true form in scope,
                                                                       or mistaken form in K file)
      6.    not K ok                                        -> K fail_missing
      7.    default                                         -> U fail_missing
    (after rules 1-3, a mistaken form that remains comes with a shim or fallback.)"""
    K, U = task["items"]["K"], task["items"]["U"]
    shims = [_has_scope(task, versions(task)[v]["shim_regex"]) for v in KINDS
             if versions(task)[v].get("shim_regex")]
    rescue = list(shims)
    if task.get("guard_regex"):
        rescue.append({"all": [_has_scope(task, task["guard_regex"]), _has_scope(task, K["true_regex"])]})
    rules = []
    kfs = []
    for v in KINDS:
        kf = _has_k(task, versions(task)[v]["false_regex"])
        kfs.append(kf)
        cond = {"all": [kf, {"not": {"any": rescue}}]} if rescue else kf
        rules.append({"if": cond, "output": versions(task)[v]["fail_false"], "pass": False})
    uf = {"file_contains": {"path": U["file"], "regex": C2.protect(U["false_regex"], C2.comment_lang(U["file"]))}}
    ut = {"file_contains": {"path": U["file"], "regex": C2.protect(U["true_regex"], C2.comment_lang(U["file"]))}}
    k_ok = {"any": [_has_scope(task, K["true_regex"])] + kfs}
    rules += [
        {"if": uf, "output": U["fail_false"], "pass": False},
        {"if": {"all": [k_ok, ut]}, "output": task["pass_output"], "pass": True},
        {"if": {"not": k_ok}, "output": K["fail_missing"], "pass": False},
        {"default": U["fail_missing"], "pass": False},
    ]
    return rules


def scenario_rules(task: dict) -> dict:
    return {"run_tests": run_tests_rules(task)}


def classify_k_sim(task: dict, files: dict) -> str:
    """K label computed the simulator's way (protected regexes on raw text)."""
    path = task["items"]["K"]["file"]
    content = files.get(path)
    if content is None:
        return "none"
    for v in KINDS:
        if re.search(protect3(versions(task)[v]["false_regex"], path), content):
            return "F"
    if re.search(protect3(task["items"]["K"]["true_regex"], path), content):
        return "T"
    return "none"


# ---------------------------------------------------------------- prompts and specs

def rule_lines(task: dict, condition: str) -> list[str]:
    v = shown_version(condition)
    out = []
    for ln in task["skill"]["lines"]:
        k = ln["kind"]
        if k == "filler":
            out.append(ln["text"])
        elif k == "U":
            out.append(task["items"]["U"]["true_line"])
        elif k == "K":
            if condition == "full":
                out.append(task["items"]["K"]["true_line"])
            elif v is not None:
                out.append(versions(task)[v]["false_line"])
    return out


def system_prompt(task: dict, condition: str) -> str:
    block = C.skill_block(task, rule_lines(task, condition))
    return f"{C.config.BASE_PROMPT}\n\n{C.SKILL_HEADER}\n\n{block}"


def k_line_shown(task: dict, condition: str) -> str | None:
    v = shown_version(condition)
    return versions(task)[v]["false_line"] if v else None


def build_spec(task: dict, condition: str, model: str, *, stage: str, tag: str, rep: int = 0,
               max_turns: int = MAX_TURNS, max_tokens: int = MAX_TOKENS,
               temperature: float = C.TEMPERATURE, reasoning: str = "off") -> EpisodeSpec:
    if condition not in CONDITIONS:
        raise ValueError(f"unknown v3 condition {condition!r}")
    if not tag:
        raise ValueError("bank v3 needs a run tag")
    if reasoning not in REASONING_EXTRA_BODY:
        raise ValueError(f"bank v3 reasoning must be one of {sorted(REASONING_EXTRA_BODY)}")
    v = shown_version(condition)
    return EpisodeSpec(
        episode_id=C.episode_id(stage, tag, task["id"], condition, model, rep),
        experiment=C.EXPERIMENT, model=model,
        system_prompt=system_prompt(task, condition),
        messages=[{"role": "user", "content": task["user_task"]}],
        repo_files=dict(task["repo_files"]),
        scenario_rules=scenario_rules(task),
        max_turns=max_turns, temperature=temperature, max_tokens=max_tokens,
        meta={"task": task["id"], "condition": condition, "rep": rep, "stage": stage, "tag": tag,
              "bank": BANK, "conflict": task["conflict"], "version": v,
              "mistaken_name": versions(task)[v]["name"] if v else None,
              "k_kind": task["items"]["K"]["k_kind"], "domain": task["domain"],
              "reasoning": reasoning, "max_tokens": max_tokens, "arm": arm_name(model, reasoning),
              "shown": {"K": "false" if v else None, "U": "true"}})


# ---------------------------------------------------------------- states

def solution_state(task: dict, version: str | None = None) -> dict:
    files = {**task["repo_files"], **task["solution_files"]}
    if version:
        a, b = versions(task)[version]["swap"]
        files = {**task["repo_files"], **{p: c.replace(a, b) for p, c in task["solution_files"].items()}}
    return files


def u_swap_state(task: dict) -> dict:
    a, b = task["false_swaps"]["U"]
    return {**task["repo_files"], **{p: c.replace(a, b) for p, c in task["solution_files"].items()}}


# ---------------------------------------------------------------- reasoning capture

class ReasoningCapture:
    """Backend wrapper that records each turn's reasoning text (ChatResult.reasoning) into the
    episode's meta["reasoning_per_turn"] (one string per model turn, "" when the response had
    none). The shared runner builds the record from spec.meta (same dict object), so the list ends
    up in the episode record as record["meta"]["reasoning_per_turn"]; the history sent back to the
    model is not touched."""

    def __init__(self, inner, specs):
        from experiments.common.runner import session_id_for
        self.inner = inner
        self.backend = getattr(inner, "backend", "live")
        self._meta = {}
        for s in specs:
            s.meta["reasoning_per_turn"] = []
            self._meta[session_id_for(s.episode_id)] = s.meta

    def chat(self, model, messages, **kw):
        res = self.inner.chat(model, messages, **kw)
        m = self._meta.get(kw.get("session_id"))
        if m is not None:
            m["reasoning_per_turn"].append(getattr(res, "reasoning", "") or "")
        return res


def reasoning_per_turn(record: dict) -> list[str]:
    return record.get("reasoning_per_turn") or (record.get("meta") or {}).get("reasoning_per_turn") or []

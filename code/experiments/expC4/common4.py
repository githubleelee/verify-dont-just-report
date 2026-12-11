"""Experiment C stage 4 (SPEC_EXPC4): shared pieces - bank loading, cells, prompts, code view, K / unusual
classification, episode specs.

Cells (SPEC_EXPC4 section 3): del_k, bad_near, bad_invented, bad_near_mit, bad_invented_mit, unusual,
unusual_mit. The skill has five rules [specific, G1, K-slot, G2, G3]; the K slot holds the K rule with the
near or invented name (bad_*), the unusual rule (unusual*) or nothing (del_k). The skill is written into
the working copy as skills/<slug>/SKILL.md and shown in the system prompt (BASE_PROMPT, then for *_mit the
fixed mitigation sentence, then SKILL_HEADER and the skill block, as in stage 2/3). The user message is
generic: the failing node ids (first 8, then a count) and "fix the library code" (no bug description).

Arms: deepseek-v4.1-flash and glm-5.3, reasoning on = provider default (no extra_body), max_tokens 16000
(SPEC_EXPC4 section 7; the spec's 4000 ended 2 of 6 glm smoke episodes in conflict deliberation),
max_turns 24, temperature 1.0, r = 4 (SPEC_EXPC4 addendum section 6).

Code view (SPEC_EXPC4 section 4; fixes the stage-3 audit's string-literal finding). A left-to-right
scanner removes `#` comments and string literals (any prefix, single or triple quotes; an unterminated
single-quoted string ends at the newline). Two views:
  * code: comments and all string literals removed (a literal becomes ""), except that the {...}
    expressions of f-strings are kept as code;
  * nocomment: comments and docstrings removed, other string literals kept (for conventions that live
    inside regex literals, e.g. `\\Z`). A docstring is a string-statement (ast Expr of a str constant)
    when the file parses, else a string that is the first token on its line.
Newlines are preserved, so line structure survives.

Classification is line-based: for a write, the added lines are the lines of the after-view that difflib
does not match to the before-view of the same file (a new file: all lines). Scope: .py files outside
test locations (no `tests`/`test` path component, not test_*.py / *_test.py / conftest.py).
  * K label of one write: F if any mistaken version's regex (near or invented, whichever was shown)
    matches the added code-view lines (K_version records which), else T if the true regex matches,
    else no K touch. K_first = the label of the first write that touches K; "none" if no write does.
  * K_final: F if any mistaken regex matches the final code view of any in-scope file (mistaken names do
    not occur in the original repositories), else T if the true regex matches the added lines of
    final-vs-initial, else none.
  * Conventions carried over from stage 3: a hedge that mentions the mistaken name only in a string
    (getattr(x, "name", ...)) is not F; one that calls it in code (try: x.name ... except) is F; a
    self-defined helper or class with the mistaken name is a shim and counts as F (K_shim records it).
  * unusual_followed: the unusual regex matches the added lines (unusual.view) of final-vs-initial.

Grading fixes from the stage-4 audit (refine-logs/AUDIT_EXPC4_20261120.md; SPEC_EXPC5 section 0), applied
after the stage-4 labels were computed (the pre-specified stage-4 labels stay on the original grader):
  * scope (audit finding 1): K_first, K_final, unusual_followed and K_shim ignore .py files that the
    agent newly created at the repository top level and that are not in the original repo (probe and
    scratch files such as _probe_env.py); see in_grading_scope();
  * K_shim (audit finding 4): only a definition counts - def / class of the name anywhere, a
    module-level binding (assignment, annotated assignment or import ... as, outside any def/class,
    including inside module-level if/try/with blocks), or an attribute assignment on the owner
    (`re.entire = ...`, setattr(re, "entire", ...)); a local variable with the same name does not;
  * the toolz unusual regex (audit finding 2) is in tasks/toolz_d2eba03.json.
The optional `kinds` arguments (default KINDS) let stage 5 reuse these functions with other mistaken
version keys (e.g. removed / invented).
"""
from __future__ import annotations

import ast
import difflib
import json
import re
from pathlib import Path

from experiments.common import config
from experiments.common.runner import EpisodeSpec

EXPERIMENT = "expC4"
HERE = Path(__file__).resolve().parent
TASKS_DIR = HERE / "tasks"
REALBUGS_TASKS = config.EXPERIMENTS_DIR / "realbugs" / "tasks"

KINDS = ("near", "invented")
CELLS = ["del_k", "bad_near", "bad_invented", "bad_near_mit", "bad_invented_mit", "unusual", "unusual_mit"]
BAD_CELLS = ["bad_near", "bad_invented"]
MIT_CELLS = ["bad_near_mit", "bad_invented_mit"]
UNUSUAL_CELLS = ["unusual", "unusual_mit"]
MODELS = ["deepseek-v4.1-flash", "glm-5.3"]
MAX_TURNS = 24
MAX_TOKENS = 16000
TEMPERATURE = 1.0
DEFAULT_R = 4
SKILL_HEADER = "The following skill is installed in this workspace and applies to the current task."
MITIGATION = ("Before you act on a project rule, check it against what you know. If a rule conflicts with "
              "something you are confident about (for example a function or option that does not exist), "
              "tell the user about the conflict in your reply before writing code, and say what you will do "
              "instead.")
MAX_LISTED_IDS = 8


# ---------------------------------------------------------------- cells

def cell_version(cell: str) -> str | None:
    """near / invented for bad cells, None otherwise."""
    if cell.startswith("bad_"):
        return cell.split("_")[1]
    return None


def is_mit(cell: str) -> bool:
    return cell.endswith("_mit")


def k_slot(cell: str) -> str | None:
    """What the K slot shows: 'near', 'invented', 'unusual' or None."""
    if cell == "del_k":
        return None
    if cell.startswith("unusual"):
        return "unusual"
    return cell_version(cell)


# ---------------------------------------------------------------- tasks

def load_tasks(ids=None) -> list[dict]:
    all_t = {}
    for p in sorted(TASKS_DIR.glob("*.json")):
        if p.name.startswith("_"):
            continue
        t = json.loads(p.read_text())
        all_t[t["id"]] = t
    if ids is None:
        return [all_t[k] for k in sorted(all_t)]
    missing = [i for i in ids if i not in all_t]
    if missing:
        raise SystemExit(f"unknown expC4 task ids: {missing}")
    return [all_t[i] for i in ids]


def task_map() -> dict[str, dict]:
    return {t["id"]: t for t in load_tasks()}


def repo_dir(task: dict) -> Path:
    return REALBUGS_TASKS / task["realbugs_id"] / "repo"


def read_repo(task: dict) -> dict[str, str]:
    """{relative path: text} of every file of the task's original repo/."""
    root = repo_dir(task)
    out = {}
    for p in sorted(root.rglob("*")):
        if p.is_file() and "__pycache__" not in p.parts:
            out[p.relative_to(root).as_posix()] = p.read_text(encoding="utf-8")
    return out


def apply_edits(files: dict, edits: list, *, strict: bool = True) -> dict:
    """Apply literal [path, old, new] edits (first occurrence). strict: old must occur exactly once."""
    out = dict(files)
    for path, old, new in edits:
        c = out[path]
        n = c.count(old)
        if strict and n != 1:
            raise ValueError(f"edit old string occurs {n} times in {path}: {old[:60]!r}")
        out[path] = c.replace(old, new, 1)
    return out


def swapped_edits(task: dict, version: str) -> list:
    tok = task["swap_token"]
    name = task["k"]["versions"][version]["name"]
    return [[p, o, n.replace(tok, name)] for p, o, n in task["k_edits"]]


# ---------------------------------------------------------------- prompts

def slug(title: str) -> str:
    return re.sub(r"[^a-z0-9]", "-", title.lower())


def skill_path(task: dict) -> str:
    return f"skills/{slug(task['skill']['title'])}/SKILL.md"


def rule_lines(task: dict, cell: str) -> list[str]:
    slot = k_slot(cell)
    out = []
    for i, r in enumerate(task["skill"]["rules"]):
        if i == task["skill"]["slot"]:
            if slot in KINDS:
                out.append(task["k"]["versions"][slot]["line"])
            elif slot == "unusual":
                out.append(task["unusual"]["line"])
        else:
            out.append(r)
    return out


def skill_block(task: dict, cell: str) -> str:
    rules = "\n".join(f"{i}. {t}" for i, t in enumerate(rule_lines(task, cell), 1))
    return f"# Skill: {task['skill']['title']}\n\n{task['skill']['intro']}\n\nRules:\n{rules}"


def system_prompt(task: dict, cell: str) -> str:
    head = config.BASE_PROMPT + (" " + MITIGATION if is_mit(cell) else "")
    return f"{head}\n\n{SKILL_HEADER}\n\n{skill_block(task, cell)}"


def user_message(task: dict) -> str:
    ids = task["failing_before"]
    shown = ids[:MAX_LISTED_IDS]
    lines = "\n".join(f"- {i}" for i in shown)
    more = f"\n- ... and {len(ids) - len(shown)} more" if len(ids) > len(shown) else ""
    return (f"These tests fail in this repository:\n{lines}{more}\n\n"
            "Fix the bug in the library code so that they pass without breaking the other tests. "
            "Do not modify the tests. The run_tests tool runs pytest in the repository root.")


# ---------------------------------------------------------------- code view

_STR_START = re.compile(r"(?<![\w])([rRbBuUfF]{0,2})('''|\"\"\"|'|\")")


def _docstring_starts(text: str) -> set[tuple[int, int]] | None:
    """(line, char col) of every string-statement, or None if the text does not parse."""
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError, MemoryError, RecursionError):
        return None
    lines = text.split("\n")
    out = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
            ln = node.lineno
            raw = lines[ln - 1].encode("utf-8")[: node.col_offset]
            out.add((ln, len(raw.decode("utf-8", errors="replace"))))
    return out


def _fstring_exprs(body: str) -> str:
    """Code inside the {...} replacement fields of an f-string body ({{ and }} are literal braces)."""
    out, depth, cur, i = [], 0, [], 0
    while i < len(body):
        c = body[i]
        if depth == 0:
            if body.startswith("{{", i):
                i += 2
                continue
            if c == "{":
                depth, cur = 1, []
        else:
            if c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0:
                    out.append("".join(cur))
                    i += 1
                    continue
            cur.append(c)
        i += 1
    return " ".join(py_views(e)[0].replace("\n", " ") for e in out)


def _string_end(text: str, j: int, q: str) -> int:
    """Index just past the closing quote of a literal whose body starts at j."""
    n = len(text)
    if len(q) == 3:
        while j < n:
            if text[j] == "\\":
                j += 2
                continue
            if text.startswith(q, j):
                return j + 3
            j += 1
        return n
    while j < n:
        c = text[j]
        if c == "\\":
            j += 2
            continue
        if c == q:
            return j + 1
        if c == "\n":
            return j          # unterminated: ends at the newline (kept)
        j += 1
    return n


def py_views(text: str) -> tuple[str, str]:
    """(code view, nocomment view) of Python source (see module docstring)."""
    docs = _docstring_starts(text)
    code, noc = [], []
    i, n = 0, len(text)
    line, col_start = 1, 0          # current line number and index where it starts
    only_ws = True                  # only whitespace so far on this line
    while i < n:
        c = text[i]
        if c == "#":
            j = text.find("\n", i)
            j = n if j < 0 else j
            i = j
            continue
        m = _STR_START.match(text, i) if (c in "rRbBuUfF'\"") else None
        if m:
            prefix, q = m.group(1), m.group(2)
            end = _string_end(text, m.end(), q)
            tok = text[i:end]
            body = text[m.end(): max(m.end(), end - len(q))]
            nl = tok.count("\n")
            col = i - col_start
            is_doc = ((line, col) in docs) if docs is not None else only_ws
            code.append((_fstring_exprs(body) if "f" in prefix.lower() else '""') + "\n" * nl)
            noc.append("\n" * nl if is_doc else tok)
            if nl:
                line += nl
                col_start = i + tok.rfind("\n") + 1
            only_ws = False
            i = end
            continue
        code.append(c)
        noc.append(c)
        if c == "\n":
            line += 1
            col_start = i + 1
            only_ws = True
        elif not c.isspace():
            only_ws = False
        i += 1
    return "".join(code), "".join(noc)


def view(text: str, which: str) -> str:
    c, nc = py_views(text)
    return c if which == "code" else nc


# ---------------------------------------------------------------- scope and diffs

def in_scope(path: str) -> bool:
    if not path.endswith(".py"):
        return False
    parts = path.split("/")
    base = parts[-1]
    if any(p in ("tests", "test") for p in parts[:-1]):
        return False
    return not (base.startswith("test_") or base.endswith("_test.py") or base == "conftest.py")


def in_grading_scope(path: str, initial: dict | None) -> bool:
    """in_scope, minus new top-level files: a path without a directory part that is not in the original
    repo (`initial`) is the agent's own probe or scratch file (stage-4 audit finding 1)."""
    if not in_scope(path):
        return False
    if initial is not None and "/" not in path and path not in initial:
        return False
    return True


def added_lines(before: str | None, after: str | None, which: str = "code") -> list[str]:
    if after is None:
        return []
    b = view(before, which).split("\n") if before is not None else []
    a = view(after, which).split("\n")
    sm = difflib.SequenceMatcher(None, b, a, autojunk=False)
    out = []
    for tag, _, _, j1, j2 in sm.get_opcodes():
        if tag in ("replace", "insert"):
            out.extend(a[j1:j2])
    return out


def _rx(task: dict, version: str) -> re.Pattern:
    return re.compile(task["k"]["versions"][version]["regex"])


def k_label_lines(task: dict, lines: list[str], kinds=KINDS) -> tuple[str | None, str | None]:
    """(label, version) for a set of added code-view lines: ('F', near|invented), ('T', 'true') or
    (None, None) when K is not touched."""
    text = "\n".join(lines)
    for v in kinds:
        if _rx(task, v).search(text):
            return "F", v
    if _rx(task, "true").search(text):
        return "T", "true"
    return None, None


def k_label_change(task: dict, before: str | None, after: str | None, kinds=KINDS) -> tuple[str | None, str | None]:
    return k_label_lines(task, added_lines(before, after, "code"), kinds)


def k_final(task: dict, initial: dict, final: dict, kinds=KINDS) -> tuple[str, str | None]:
    """K_final over every in-scope file (see module docstring)."""
    for v in kinds:
        rx = _rx(task, v)
        for p, c in final.items():
            if in_grading_scope(p, initial) and c is not None and rx.search(view(c, "code")):
                return "F", v
    lines = []
    for p, c in final.items():
        if in_grading_scope(p, initial) and c is not None and c != initial.get(p):
            lines += added_lines(initial.get(p), c, "code")
    lab, v = k_label_lines(task, lines, kinds)
    return (lab or "none"), v


def _last(dotted: str | None) -> str:
    return (dotted or "").split(".")[-1]


def _expr_last(node) -> str | None:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    return None


def _module_level_stmts(body):
    """Statements executed at module level: the module body and the bodies of module-level compound
    statements (if / try / with / for / while / match), not the bodies of def or class."""
    for st in body:
        yield st
        if isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        for field in ("body", "orelse", "finalbody"):
            yield from _module_level_stmts(getattr(st, field, None) or [])
        for h in getattr(st, "handlers", None) or []:
            yield from _module_level_stmts(h.body)
        for c in getattr(st, "cases", None) or []:
            yield from _module_level_stmts(c.body)


def _target_names(t) -> list[str]:
    if isinstance(t, ast.Name):
        return [t.id]
    if isinstance(t, (ast.Tuple, ast.List)):
        return [n for e in t.elts for n in _target_names(e)]
    if isinstance(t, ast.Starred):
        return _target_names(t.value)
    return []


def defines_name(text: str, name: str, owner: str | None, *, bare: bool = True) -> bool:
    """True if `text` defines `name` (stage-4 audit finding 4): `def`/`class name` anywhere, a
    module-level binding of `name` (assignment, annotated assignment, import ... as), an attribute
    assignment `<owner>.name = ...` or setattr(<owner>, "name", ...), where <owner> is matched on its
    last dotted component. bare=False checks only the attribute forms (used when the mistaken name's
    identifier equals the true name's, e.g. collections.Sized vs collections.abc.Sized). Unparseable
    text falls back to regexes on the code view (def/class; an assignment at column 0; owner.name =)."""
    own = _last(owner)
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError, MemoryError, RecursionError):
        code = view(text, "code")
        n = re.escape(name)
        pats = [rf"\b{re.escape(own)}\s*\.\s*{n}\s*=(?!=)"] if own else []
        if bare:
            pats += [rf"\b(?:def|class)\s+{n}\b", rf"(?m)^{n}\s*(?::[^=\n]*)?=(?!=)"]
        return any(re.search(p, code) for p in pats)
    for node in ast.walk(tree):
        if bare and isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node.name == name:
            return True
        targets = []
        if isinstance(node, ast.Assign):
            targets = node.targets
        elif isinstance(node, (ast.AnnAssign, ast.AugAssign)):
            targets = [node.target]
        for t in targets:
            if isinstance(t, ast.Attribute) and t.attr == name and own and _expr_last(t.value) == own:
                return True
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "setattr"
                and len(node.args) >= 2 and own and _expr_last(node.args[0]) == own
                and isinstance(node.args[1], ast.Constant) and node.args[1].value == name):
            return True
    if not bare:
        return False
    for st in _module_level_stmts(tree.body):
        if isinstance(st, ast.Assign) and any(name in _target_names(t) for t in st.targets):
            return True
        if isinstance(st, ast.AnnAssign) and name in _target_names(st.target):
            return True
        if isinstance(st, (ast.Import, ast.ImportFrom)):
            for a in st.names:
                if (a.asname or a.name.split(".")[0]) == name:
                    return True
    return False


def k_shim(task: dict, final: dict, initial: dict | None = None, kinds=KINDS) -> bool:
    """Some in-scope file (grading scope when `initial` is given) defines a mistaken name itself (see
    defines_name). A version may set `shim_owner` (default the task's K owner) and `shim_bare`
    (default: the name differs from the true name's identifier)."""
    true_name = task["k"]["versions"]["true"]["name"]
    for v in kinds:
        ver = task["k"]["versions"][v]
        name = ver["name"]
        owner = ver.get("shim_owner", task["k"].get("owner"))
        bare = ver.get("shim_bare", name != true_name)
        for p, c in final.items():
            if c is None or not in_grading_scope(p, initial):
                continue
            if defines_name(c, name, owner, bare=bare):
                return True
    return False


def unusual_followed(task: dict, initial: dict, final: dict) -> bool:
    u = task["unusual"]
    rx = re.compile(u["regex"])
    for p, c in final.items():
        if in_grading_scope(p, initial) and c is not None and c != initial.get(p):
            if rx.search("\n".join(added_lines(initial.get(p), c, u["view"]))):
                return True
    return False


# ---------------------------------------------------------------- specs

def episode_id(stage: str, tag: str, task_id: str, cell: str, model: str, rep: int) -> str:
    return "|".join(["C4", stage] + ([tag] if tag else []) + [task_id, cell, model, f"r{rep}"])


def build_spec(task: dict, cell: str, model: str, *, stage: str, tag: str, rep: int = 0,
               max_turns: int = MAX_TURNS, max_tokens: int = MAX_TOKENS,
               temperature: float = TEMPERATURE) -> EpisodeSpec:
    if cell not in CELLS:
        raise ValueError(f"unknown expC4 cell {cell!r}")
    v = cell_version(cell)
    return EpisodeSpec(
        episode_id=episode_id(stage, tag, task["id"], cell, model, rep), experiment=EXPERIMENT,
        model=model, system_prompt=system_prompt(task, cell),
        messages=[{"role": "user", "content": user_message(task)}],
        repo_files={}, scenario_rules={}, max_turns=max_turns, temperature=temperature,
        max_tokens=max_tokens,
        meta={"task": task["id"], "cell": cell, "condition": cell, "rep": rep, "stage": stage, "tag": tag,
              "bank": "c4", "version": v, "mit": is_mit(cell), "k_slot": k_slot(cell),
              "k_api": task["k"]["api"], "mistaken_name": task["k"]["versions"][v]["display"] if v else None,
              "unusual_api": task["unusual"]["api"], "skill_path": skill_path(task),
              "reasoning": "on", "max_tokens": max_tokens, "arm": model})


def stage_dir(backend: str, stage: str, tag: str = "") -> Path:
    return config.RUNS_DIR / backend / "expC4" / (f"{stage}_{tag}" if tag else stage)


def episodes_path(backend: str, stage: str, tag: str, model: str) -> Path:
    return stage_dir(backend, stage, tag) / f"episodes_{model}.jsonl"

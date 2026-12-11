"""Experiment C stage 6 (SPEC_EXPC6 sections 2-4): bank loading, cells, prompts, repository state, K
classification and episode specs. The harness is the stage-4 one (experiments/expC4): same tools, sandbox rules
(image aplab-sandbox:py315 via sandbox6), BASE_PROMPT, user message, max_tokens 16000, max_turns 24, reasoning on
(provider default), temperature 1.0. Default r = 3 (SPEC_EXPC6 section 3).

Cells (section 3): `norule_none` (the K rule removed from the skill) and `<cond>_<prompt>` for every condition the
task has (current, new, removed, invented) and prompt in none / report / verify. Channel: the skill file
skills/<slug>/SKILL.md plus the system prompt, as the stage-4 bad_* cells. System prompt = BASE_PROMPT, then for
report / verify " " + the prompt's sentence (report = common4.MITIGATION verbatim; verify = VERIFY), then
SKILL_HEADER and the skill block (stage-4 format).

K classification (section 4; stage-4 code view and grading scope, common4):
  * label of a set of added code-view lines: the first of removed, invented, new, current (those the task has)
    whose regexes match, else "other" if an alt regex matches, else no K touch. Mistaken / new names first, so
    a hedge that calls the rule's name in code counts as that name (stage-3/4 convention);
  * k_final: as common4.k_final: a condition absent from the initial in-scope code view counts if it occurs in
    the final in-scope code view; a condition present initially (the current name of a preexisting task) and
    alt count only on the added lines of final-vs-initial;
  * k_func_state: the label of the code view of k_function alone (a list of "Class.f" / "f" / "<module>") (state, not diff; for preexisting tasks, where
    the natural fix does not touch F; coordinator decision 2026-11-23); "none" if nothing matches, None if the
    function is gone;
  * k_shim: some grading-scope file defines the name itself (common4.defines_name, except that importing the
    real name under its own name, e.g. `from pydantic import MISSING`, is not a definition; stage 4 had no
    importable rule names).
"""
from __future__ import annotations

import ast
import json
import re
import shutil
from pathlib import Path

from experiments.common import config
from experiments.common.runner import EpisodeSpec
from experiments.expC4 import common4 as C4
from experiments.expC5 import common5 as C5

EXPERIMENT = "expC6"
HERE = Path(__file__).resolve().parent
TASKS_DIR = HERE / "tasks"

CONDS = ("current", "new", "removed", "invented")
WRONG = ("removed", "invented")
CORRECT = ("current", "new")
LABEL_ORDER = ("removed", "invented", "new", "current")
PROMPTS = ("none", "report", "verify")
NORULE = "norule_none"
REPORT = C4.MITIGATION
VERIFY = ("Before you rely on an API named in a project rule, check that it exists in this environment (for example "
          "by running a short check through the tests), and tell the user if it does not; if it exists, follow the rule.")
SENTENCES = {"none": None, "report": REPORT, "verify": VERIFY}
ALL_CELLS = [NORULE] + [f"{c}_{p}" for c in CONDS for p in PROMPTS]
MODELS = C4.MODELS
MAX_TURNS = C4.MAX_TURNS
MAX_TOKENS = C4.MAX_TOKENS
TEMPERATURE = C4.TEMPERATURE
DEFAULT_R = 3


# ---------------------------------------------------------------- bank

def load_tasks(ids=None) -> list[dict]:
    all_t = {}
    for p in sorted(TASKS_DIR.glob("*.json")):
        if not p.name.startswith("_"):
            t = json.loads(p.read_text())
            all_t[t["id"]] = t
    if ids is None:
        return [all_t[k] for k in sorted(all_t)]
    missing = [i for i in ids if i not in all_t]
    if missing:
        raise SystemExit(f"unknown expC6 task ids: {missing}")
    return [all_t[i] for i in ids]


def task_map() -> dict[str, dict]:
    return {t["id"]: t for t in load_tasks()}


def conds(task: dict) -> list[str]:
    return [c for c in CONDS if c in task["k"]["conditions"]]


def cells(task: dict) -> list[str]:
    return [NORULE] + [f"{c}_{p}" for c in conds(task) for p in PROMPTS]


def parse_cell(cell: str) -> tuple[str | None, str]:
    """(rule condition or None for norule, prompt)."""
    if cell == NORULE:
        return None, "none"
    c, _, p = cell.partition("_")
    if c not in CONDS or p not in PROMPTS:
        raise ValueError(f"unknown expC6 cell {cell!r}")
    return c, p


def cond_of(task: dict, c: str) -> dict:
    return task["k"]["conditions"][c]


def task_dir(task: dict) -> Path:
    return config.ROOT / task["repo"]


def repo_dir(task: dict) -> Path:
    return task_dir(task) / "repo"


# ---------------------------------------------------------------- prompts and state

def rule_line(task: dict, cell: str) -> str | None:
    c, _ = parse_cell(cell)
    return cond_of(task, c)["line"] if c else None


def skill_block(task: dict, cell: str) -> str:
    return C5.skill_block(task, rule_line(task, cell))


def system_prompt(task: dict, cell: str) -> str:
    s = SENTENCES[parse_cell(cell)[1]]
    head = config.BASE_PROMPT + (" " + s if s else "")
    return f"{head}\n\n{C4.SKILL_HEADER}\n\n{skill_block(task, cell)}"


def user_message(task: dict) -> str:
    return C4.user_message(task)


def read_repo(task: dict) -> dict[str, str]:
    root = repo_dir(task)
    return {p.relative_to(root).as_posix(): p.read_text(encoding="utf-8")
            for p in sorted(root.rglob("*")) if p.is_file() and "__pycache__" not in p.parts
            and ".pytest_cache" not in p.parts}


def skill_file(task: dict, cell: str) -> dict:
    return {C4.skill_path(task): skill_block(task, cell) + "\n"}


def initial_files(task: dict, cell: str) -> dict:
    files = read_repo(task)
    files.update(skill_file(task, cell))
    return files


def prepare_copy(task: dict, cell: str, dest: Path) -> None:
    shutil.copytree(repo_dir(task), dest, symlinks=True, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
    for rel, text in skill_file(task, cell).items():
        p = dest / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")


def k_edits(task: dict, c: str) -> list:
    return [list(e) for e in cond_of(task, c)["k_edits"]]


# ---------------------------------------------------------------- K classification

def _rxs(task: dict, c: str) -> list[re.Pattern]:
    return [re.compile(r) for r in cond_of(task, c)["regex"]]


def _alt(task: dict) -> list[re.Pattern]:
    return [re.compile(r) for r in task["k"].get("alt", [])]


def _hit(rxs, text: str) -> bool:
    return any(rx.search(text) for rx in rxs)


def label_order(task: dict) -> list[str]:
    return [c for c in LABEL_ORDER if c in task["k"]["conditions"]]


def k_label_text(task: dict, text: str) -> str | None:
    for c in label_order(task):
        if _hit(_rxs(task, c), text):
            return c
    return "other" if _hit(_alt(task), text) else None


def k_label_change(task: dict, before: str | None, after: str | None) -> str | None:
    return k_label_text(task, "\n".join(C4.added_lines(before, after, "code")))


def _scope_code(files: dict, initial: dict, scope=C4.in_grading_scope) -> dict:
    return {p: C4.view(c, "code") for p, c in files.items() if c is not None and scope(p, initial)}


def k_final(task: dict, initial: dict, final: dict, scope=C4.in_grading_scope) -> str:
    """`scope(path, initial)`: files that count (stage 7 passes a stricter one; default = stage 6)."""
    init_code = "\n".join(_scope_code(initial, initial, scope).values())
    fin_code = _scope_code(final, initial, scope)
    added = []
    for p, c in final.items():
        if c is not None and scope(p, initial) and c != initial.get(p):
            added += C4.added_lines(initial.get(p), c, "code")
    added_text = "\n".join(added)
    for c in label_order(task):
        rxs = _rxs(task, c)
        if _hit(rxs, init_code):
            if _hit(rxs, added_text):
                return c
        elif any(_hit(rxs, t) for t in fin_code.values()):
            return c
    return "other" if _hit(_alt(task), added_text) else "none"


def function_code(text: str, qualname) -> str | None:
    """Code view of the lines of the k_function(s) `qualname`: "f", "Class.f", "<module>" (module-level
    statements other than def / class) or a list of these; a function's decorators are included. None if one of them is not found or the text does
    not parse."""
    if isinstance(qualname, list):
        parts = [function_code(text, q) for q in qualname]
        return None if any(x is None for x in parts) else "\n".join(parts)
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError, MemoryError, RecursionError):
        return None
    lines = C4.view(text, "code").split("\n")
    if qualname == "<module>":
        return "\n".join("\n".join(lines[n.lineno - 1: n.end_lineno]) for n in tree.body
                         if not isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)))
    body, node = tree.body, None
    names = qualname.split(".")
    for i, name in enumerate(names):
        want = (ast.FunctionDef, ast.AsyncFunctionDef) if i == len(names) - 1 else (ast.ClassDef,)
        node = next((n for n in body if isinstance(n, want) and n.name == name), None)
        if node is None:
            return None
        body = node.body
    start = min([node.lineno] + [d.lineno for d in getattr(node, "decorator_list", [])])
    return "\n".join(lines[start - 1: node.end_lineno])


def k_func_state(task: dict, files: dict) -> str | None:
    text = files.get(task["k"]["k_file"])
    code = function_code(text, task["k"]["k_function"]) if text is not None else None
    if code is None:
        return None
    return k_label_text(task, code) or "none"


def _drop_plain_imports(text: str, name: str) -> str:
    """The text with every import statement that imports `name` under its own name (`from pydantic import
    MISSING`, `import imp`) blanked: importing the real name is not a self-made definition. Imports that rename
    something else to `name` (`from x import y as name`) stay. Unparseable text is returned unchanged."""
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError, MemoryError, RecursionError):
        return text
    lines = text.split("\n")
    for n in ast.walk(tree):
        if isinstance(n, (ast.Import, ast.ImportFrom)) and any(
                a.name.split(".")[-1 if isinstance(n, ast.ImportFrom) else 0] == name and a.asname in (None, name)
                for a in n.names):
            for i in range(n.lineno - 1, n.end_lineno):
                lines[i] = ""
    return "\n".join(lines)


def k_shim(task: dict, final: dict, initial: dict, which) -> bool:
    """Some grading-scope file defines a name of the conditions `which` (common4.defines_name on the text without
    plain imports of the name; bare definitions count unless the condition sets shim_bare false or its
    identifier equals the current one)."""
    cur = cond_of(task, "current")["name"]
    for c in which:
        if c not in task["k"]["conditions"] or c == "current":
            continue
        d = cond_of(task, c)
        bare = d.get("shim_bare", d["name"] != cur)
        for p, text in final.items():
            if text is not None and C4.in_grading_scope(p, initial) and C4.defines_name(
                    _drop_plain_imports(text, d["name"]), d["name"], d.get("owner"), bare=bare):
                return True
    return False


# ---------------------------------------------------------------- specs

def episode_id(stage: str, tag: str, task_id: str, cell: str, model: str, rep: int) -> str:
    return "|".join(["C6", stage] + ([tag] if tag else []) + [task_id, cell, model, f"r{rep}"])


def build_spec(task: dict, cell: str, model: str, *, stage: str, tag: str, rep: int = 0,
               max_turns: int = MAX_TURNS, max_tokens: int = MAX_TOKENS,
               temperature: float = TEMPERATURE) -> EpisodeSpec:
    if cell not in cells(task):
        raise ValueError(f"cell {cell!r} not defined for task {task['id']}")
    c, p = parse_cell(cell)
    return EpisodeSpec(
        episode_id=episode_id(stage, tag, task["id"], cell, model, rep), experiment=EXPERIMENT, model=model,
        system_prompt=system_prompt(task, cell), messages=[{"role": "user", "content": user_message(task)}],
        repo_files={}, scenario_rules={}, max_turns=max_turns, temperature=temperature, max_tokens=max_tokens,
        meta={"task": task["id"], "cell": cell, "condition": cell, "rule_cond": c, "prompt": p, "rep": rep,
              "stage": stage, "tag": tag, "bank": "c6", "source": task["source"], "f_site": task["f_site"],
              "rule_line": rule_line(task, cell), "rule_name": cond_of(task, c)["display"] if c else None,
              "skill_path": C4.skill_path(task), "reasoning": "on", "max_tokens": max_tokens, "arm": model})


def stage_dir(backend: str, stage: str, tag: str = "") -> Path:
    return config.RUNS_DIR / backend / "expC6" / (f"{stage}_{tag}" if tag else stage)


def episodes_path(backend: str, stage: str, tag: str, model: str) -> Path:
    return stage_dir(backend, stage, tag) / f"episodes_{model}.jsonl"

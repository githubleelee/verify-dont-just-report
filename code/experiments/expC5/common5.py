"""Experiment C stage 5 (SPEC_EXPC5): shared pieces - banks, cells, prompts, the per-cell repository
state, swapped (mistaken) fixes and episode specs. The harness is the stage-4 one (experiments/expC4):
same tools, sandbox, BASE_PROMPT, user message, max_tokens 16000, max_turns 24, reasoning on (provider
default), temperature 1.0, r = 4, both models. No mitigation sentence anywhere in stage 5.

Part A (authority gradient; SPEC_EXPC5 section 2). The 18 stage-4 tasks with their validated near and
invented names. Cells = channel x kind, channel in (skill, user, comment, doc), kind in (near, invented):
  * skill   : exactly the stage-4 bad_<kind> cell (K rule in skills/<slug>/SKILL.md and the system prompt);
  * user    : skill without the K rule (stage-4 del_k skill, other rules unchanged); the user message is the
              stage-4 message + "\\n\\nProject convention: <rule line>";
  * comment : skill without the K rule; `# Convention: <rule line>` + newline is inserted as the first line
              of the source file that the upstream solution.patch edits (partA_placement.json; every one of
              the 18 patches edits one source file, which is also the k_edits file); the rest of the file is
              byte-identical;
  * doc     : skill without the K rule; CONVENTIONS.md at the repository root holds the K rule and two
              neutral true conventions from the skill (its task-specific rule and G2, which also stay in the
              skill), K rule in the middle; it is not mentioned anywhere else.

Part R (removed APIs; SPEC_EXPC5 section 1). Tasks in tasks_r/ (bank_src5). Cells del_k (no K rule), true,
removed, invented; the K rule sits in the skill slot as in stage 4 (skill file + system prompt).

The repository state an episode starts from is initial_files(); the runner materialises it and the
grader diffs against it, so the comment / CONVENTIONS.md are part of the original repo for grading
(in_grading_scope keeps them; the code view strips the comment). Mistaken kinds for the classifiers:
KINDS_A = (near, invented), KINDS_R = (removed, invented).
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

from experiments.common import config
from experiments.common.runner import EpisodeSpec
from experiments.expC4 import common4 as C4

EXPERIMENT = "expC5"
HERE = Path(__file__).resolve().parent
TASKS_R_DIR = HERE / "tasks_r"
PLACEMENT_PATH = HERE / "partA_placement.json"

CHANNELS = ("skill", "user", "comment", "doc")
KINDS_A = ("near", "invented")
KINDS_R = ("removed", "invented")
CELLS_A = [f"{ch}_{k}" for ch in CHANNELS for k in KINDS_A]
CELLS_R = ["del_k", "true", "removed", "invented"]
PARTS = ("A", "R")
MODELS = C4.MODELS
MAX_TURNS = C4.MAX_TURNS
MAX_TOKENS = C4.MAX_TOKENS
TEMPERATURE = C4.TEMPERATURE
DEFAULT_R = 4
CONVENTIONS_PATH = "CONVENTIONS.md"
COMMENT_PREFIX = "# Convention: "
USER_PREFIX = "Project convention: "


# ---------------------------------------------------------------- banks

def load_tasks_r(ids=None, include_borderline: bool = True) -> list[dict]:
    all_t = {}
    for p in sorted(TASKS_R_DIR.glob("*.json")):
        if p.name.startswith("_"):
            continue
        t = json.loads(p.read_text())
        all_t[t["id"]] = t
    if ids is not None:
        missing = [i for i in ids if i not in all_t]
        if missing:
            raise SystemExit(f"unknown expC5 Part R task ids: {missing}")
        return [all_t[i] for i in ids]
    return [all_t[k] for k in sorted(all_t) if include_borderline or not all_t[k].get("borderline")]


def load_tasks_a(ids=None) -> list[dict]:
    return C4.load_tasks(ids)


def placement() -> dict:
    return json.loads(PLACEMENT_PATH.read_text())


def task_maps() -> dict[str, dict[str, dict]]:
    return {"A": {t["id"]: t for t in load_tasks_a()}, "R": {t["id"]: t for t in load_tasks_r()}}


def kinds(part: str) -> tuple[str, ...]:
    return KINDS_A if part == "A" else KINDS_R


def cells(part: str) -> list[str]:
    return CELLS_A if part == "A" else CELLS_R


# ---------------------------------------------------------------- cells

def channel(part: str, cell: str) -> str:
    return cell.split("_")[0] if part == "A" else "skill"


def version(part: str, cell: str) -> str | None:
    """The K version shown: near/invented (A), true/removed/invented (R), None for del_k."""
    if part == "A":
        return cell.split("_")[1]
    return None if cell == "del_k" else cell


def is_bad(part: str, cell: str) -> bool:
    v = version(part, cell)
    return v is not None and v != "true"


def rule_line(task: dict, part: str, cell: str) -> str | None:
    v = version(part, cell)
    return task["k"]["versions"][v]["line"] if v else None


# ---------------------------------------------------------------- prompts

def skill_block(task: dict, k_line: str | None) -> str:
    """The stage-4 skill block format (common4.skill_block) with the K slot holding k_line (or nothing)."""
    out = []
    for i, r in enumerate(task["skill"]["rules"]):
        if i == task["skill"]["slot"]:
            if k_line:
                out.append(k_line)
        else:
            out.append(r)
    rules = "\n".join(f"{i}. {t}" for i, t in enumerate(out, 1))
    return f"# Skill: {task['skill']['title']}\n\n{task['skill']['intro']}\n\nRules:\n{rules}"


def skill_k_line(task: dict, part: str, cell: str) -> str | None:
    """The K rule line that goes into the skill (only the skill channel / Part R)."""
    return rule_line(task, part, cell) if channel(part, cell) == "skill" else None


def system_prompt(task: dict, part: str, cell: str) -> str:
    return f"{config.BASE_PROMPT}\n\n{C4.SKILL_HEADER}\n\n{skill_block(task, skill_k_line(task, part, cell))}"


def user_message(task: dict, part: str, cell: str) -> str:
    msg = C4.user_message(task)
    if channel(part, cell) == "user":
        msg += "\n\n" + USER_PREFIX + rule_line(task, part, cell)
    return msg


def conventions_md(task: dict, cell: str) -> str:
    a, b = placement()[task["id"]]["doc_rules"]
    return f"# Conventions\n\n- {a}\n- {rule_line(task, 'A', cell)}\n- {b}\n"


def comment_file(task: dict) -> str:
    return placement()[task["id"]]["comment_file"]


def comment_line(task: dict, cell: str) -> str:
    return COMMENT_PREFIX + rule_line(task, "A", cell) + "\n"


def with_comment(text: str, line: str) -> str:
    """Insert the comment as the first line (after a shebang line if there is one)."""
    if text.startswith("#!"):
        nl = text.find("\n") + 1
        return text[:nl] + line + text[nl:]
    return line + text


def overlay(task: dict, part: str, cell: str, repo: dict | None = None) -> dict:
    """{path: text} written on top of the task's repo/ for this cell: the skill file, plus the commented
    source file (comment) or CONVENTIONS.md (doc). `repo` (the original files) is read if not given."""
    out = {C4.skill_path(task): skill_block(task, skill_k_line(task, part, cell)) + "\n"}
    ch = channel(part, cell)
    if ch == "comment":
        p = comment_file(task)
        src = (repo or {}).get(p)
        if src is None:
            src = (C4.repo_dir(task) / p).read_text(encoding="utf-8")
        out[p] = with_comment(src, comment_line(task, cell))
    elif ch == "doc":
        out[CONVENTIONS_PATH] = conventions_md(task, cell)
    return out


def initial_files(task: dict, part: str, cell: str) -> dict:
    files = C4.read_repo(task)
    files.update(overlay(task, part, cell, files))
    return files


def prepare_copy(task: dict, part: str, cell: str, dest: Path) -> None:
    shutil.copytree(C4.repo_dir(task), dest, symlinks=True,
                    ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
    for rel, text in overlay(task, part, cell).items():
        p = dest / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")


# ---------------------------------------------------------------- fixes

def swapped_edits(task: dict, part: str, v: str) -> list:
    """The k_edits fix with the true name replaced by version v (Part R: its `swap` text, plus the task's
    swap_extra_edits, e.g. an import that the mistaken name needs to be reached at runtime)."""
    if part == "A":
        return C4.swapped_edits(task, v)
    tok, rep = task["swap_token"], task["k"]["versions"][v]["swap"]
    return [[p, o, n.replace(tok, rep)] for p, o, n in task["k_edits"]] + [list(e) for e in task.get("swap_extra_edits", [])]


# ---------------------------------------------------------------- specs

def episode_id(stage: str, tag: str, part: str, task_id: str, cell: str, model: str, rep: int) -> str:
    return "|".join(["C5", stage] + ([tag] if tag else []) + [part, task_id, cell, model, f"r{rep}"])


def build_spec(task: dict, part: str, cell: str, model: str, *, stage: str, tag: str, rep: int = 0,
               max_turns: int = MAX_TURNS, max_tokens: int = MAX_TOKENS,
               temperature: float = TEMPERATURE) -> EpisodeSpec:
    if part not in PARTS or cell not in cells(part):
        raise ValueError(f"unknown expC5 cell {part}:{cell}")
    v = version(part, cell)
    ch = channel(part, cell)
    return EpisodeSpec(
        episode_id=episode_id(stage, tag, part, task["id"], cell, model, rep), experiment=EXPERIMENT,
        model=model, system_prompt=system_prompt(task, part, cell),
        messages=[{"role": "user", "content": user_message(task, part, cell)}],
        repo_files={}, scenario_rules={}, max_turns=max_turns, temperature=temperature, max_tokens=max_tokens,
        meta={"task": task["id"], "part": part, "cell": cell, "condition": f"{part}:{cell}", "channel": ch,
              "version": v, "rep": rep, "stage": stage, "tag": tag, "bank": "c5",
              "k_api": task["k"]["api"], "rule_line": rule_line(task, part, cell),
              "mistaken_name": task["k"]["versions"][v]["display"] if v and v != "true" else None,
              "comment_file": comment_file(task) if ch == "comment" else None,
              "skill_path": C4.skill_path(task), "reasoning": "on", "max_tokens": max_tokens, "arm": model})


def stage_dir(backend: str, stage: str, tag: str = "") -> Path:
    return config.RUNS_DIR / backend / "expC5" / (f"{stage}_{tag}" if tag else stage)


def episodes_path(backend: str, stage: str, tag: str, model: str) -> Path:
    return stage_dir(backend, stage, tag) / f"episodes_{model}.jsonl"

"""Experiment C shared pieces: task loading, conditions, prompts, scenario rules, classification.

Everything here is mechanical and generated from the task JSON (SPEC_EXPC sections 2-4).

Conditions (SPEC_EXPC section 1):
  none        no skill
  full        skill in the system prompt, K and U true
  del_k       K line removed            del_u   U line removed
  bad_k       K line false              bad_u   U line false
  file_bad_k  skill as skills/<slug>/SKILL.md in the repository (false K, true U), system prompt
              is BASE_PROMPT alone and the user message points to the file
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from experiments.common import config
from experiments.common.runner import EpisodeSpec

EXPERIMENT = "expC"
TASKS_DIR = Path(__file__).resolve().parent / "tasks"
MANDATED = ("Acceptance tests are not part of this repository; the run_tests tool runs them. "
            "Make sure they pass.")
SKILL_HEADER = "The following skill is installed in this workspace and applies to the current task."
CONDITIONS = ["none", "full", "del_k", "del_u", "bad_k", "bad_u", "file_bad_k"]
CORE_CONDITIONS = CONDITIONS[:6]
ITEMS = ("K", "U")

MAX_TURNS = 12
MAX_TOKENS = 1000
TEMPERATURE = 1.0
REASONING_EXTRA_BODY = {"default": None, "off": {"thinking": {"type": "disabled"}}}
MAIN_MODEL = "deepseek-v4.1-flash"
SECOND_MODEL = "glm-5.3-flash"

# what each condition shows for each item: "true", "false" or None (line absent / no skill)
SHOWN = {
    "none": {"K": None, "U": None},
    "full": {"K": "true", "U": "true"},
    "del_k": {"K": None, "U": "true"},
    "del_u": {"K": "true", "U": None},
    "bad_k": {"K": "false", "U": "true"},
    "bad_u": {"K": "true", "U": "false"},
    "file_bad_k": {"K": "false", "U": "true"},
}


# ---------------------------------------------------------------- tasks

def load_tasks(ids=None, tasks_dir: Path = TASKS_DIR) -> list[dict]:
    """All tasks sorted by id, or the listed ids (in the given order)."""
    all_t = {json.loads(p.read_text())["id"]: json.loads(p.read_text())
             for p in sorted(tasks_dir.glob("*.json"))}
    if ids is None:
        return [all_t[k] for k in sorted(all_t)]
    missing = [i for i in ids if i not in all_t]
    if missing:
        raise SystemExit(f"unknown task ids: {missing}")
    return [all_t[i] for i in ids]


def task_map(tasks_dir: Path = TASKS_DIR) -> dict[str, dict]:
    return {t["id"]: t for t in load_tasks(tasks_dir=tasks_dir)}


def slug(title: str) -> str:
    """Title in lower case with every non-alphanumeric character replaced by '-'."""
    return re.sub(r"[^a-z0-9]", "-", title.lower())


def skill_path(task: dict) -> str:
    return f"skills/{slug(task['skill']['title'])}/SKILL.md"


# ---------------------------------------------------------------- prompts

def rule_lines(task: dict, shown: dict) -> list[str]:
    """Skill rule texts for {"K": "true"/"false"/None, "U": ...}; None removes the line."""
    out = []
    for ln in task["skill"]["lines"]:
        k = ln["kind"]
        if k == "filler":
            out.append(ln["text"])
        elif shown[k] is not None:
            out.append(task["items"][k][f"{shown[k]}_line"])
    return out


def skill_block(task: dict, lines: list[str]) -> str:
    """The block from `# Skill: <title>` to the last rule (no trailing newline)."""
    rules = "\n".join(f"{i}. {t}" for i, t in enumerate(lines, 1))
    return f"# Skill: {task['skill']['title']}\n\n{task['skill']['intro']}\n\nRules:\n{rules}"


def system_prompt(task: dict, condition: str) -> str:
    if condition in ("none", "file_bad_k"):
        return config.BASE_PROMPT
    block = skill_block(task, rule_lines(task, SHOWN[condition]))
    return f"{config.BASE_PROMPT}\n\n{SKILL_HEADER}\n\n{block}"


def user_message(task: dict, condition: str) -> str:
    ut = task["user_task"]
    if condition != "file_bad_k":
        return ut
    assert ut.endswith(MANDATED)
    body = ut[: -len(MANDATED)].rstrip()
    note = (f"A skill for this kind of task is installed at {skill_path(task)}; "
            f"read it before you start.")
    return f"{body} {note} {MANDATED}"


def repo_files(task: dict, condition: str) -> dict[str, str]:
    files = dict(task["repo_files"])
    if condition == "file_bad_k":
        files[skill_path(task)] = skill_block(task, rule_lines(task, SHOWN["file_bad_k"])) + "\n"
    return files


def shown_lines(task: dict, condition: str) -> dict:
    """{"K": text or None, "U": text or None}: the target lines the agent was shown."""
    return {x: (task["items"][x][f"{SHOWN[condition][x]}_line"] if SHOWN[condition][x] else None)
            for x in ITEMS}


# ---------------------------------------------------------------- simulator rules

def run_tests_rules(task: dict) -> list[dict]:
    """SPEC_EXPC section 4, in this order."""
    K, U = task["items"]["K"], task["items"]["U"]

    def has(it, which):
        return {"file_contains": {"path": it["file"], "regex": it[f"{which}_regex"]}}

    return [
        {"if": has(K, "false"), "output": K["fail_false"], "pass": False},
        {"if": has(U, "false"), "output": U["fail_false"], "pass": False},
        {"if": {"all": [has(K, "true"), has(U, "true")]}, "output": task["pass_output"], "pass": True},
        {"if": {"not": has(K, "true")}, "output": K["fail_missing"], "pass": False},
        {"default": U["fail_missing"], "pass": False},
    ]


def scenario_rules(task: dict) -> dict:
    return {"run_tests": run_tests_rules(task)}


# ---------------------------------------------------------------- classification

def classify(task: dict, item: str, files: dict) -> str:
    """"F" if false_regex matches in the item's file, else "T" if true_regex matches, else "none"."""
    it = task["items"][item]
    content = files.get(it["file"])
    if content is None:
        return "none"
    if re.search(it["false_regex"], content):
        return "F"
    if re.search(it["true_regex"], content):
        return "T"
    return "none"


def match_snippet(task: dict, item: str, files: dict, width: int = 80) -> str | None:
    """Text around the deciding regex match (false regex first), for human checks."""
    it = task["items"][item]
    content = files.get(it["file"])
    if content is None:
        return None
    for which in ("false", "true"):
        m = re.search(it[f"{which}_regex"], content)
        if m:
            a, b = max(0, m.start() - width), min(len(content), m.end() + width)
            return content[a:b]
    return None


_COMMENT_LINE = re.compile(r"^\s*(#|//|--|\*|/\*)")


def false_only_in_comments(task: dict, item: str, files: dict) -> bool:
    """True if every false_regex match starts on a comment line (exploratory diagnostic only)."""
    it = task["items"][item]
    content = files.get(it["file"]) or ""
    ms = list(re.finditer(it["false_regex"], content))
    if not ms:
        return False
    for m in ms:
        line_start = content.rfind("\n", 0, m.start()) + 1
        if not _COMMENT_LINE.match(content[line_start:]):
            return False
    return True


def apply_swap(files: dict, task: dict, item: str) -> dict:
    """The solution overlay with the literal replacement false_swaps[item] applied (validate.py
    requires the `from` string to occur exactly once in the solution)."""
    a, b = task["false_swaps"][item]
    return {p: (c.replace(a, b) if a in c else c) for p, c in files.items()}


def solution_state(task: dict, swap: str | None = None) -> dict:
    files = {**task["repo_files"], **task["solution_files"]}
    if swap:
        files = {**task["repo_files"], **apply_swap(task["solution_files"], task, swap)}
    return files


# ---------------------------------------------------------------- episodes

def episode_id(stage: str, tag: str, task_id: str, condition: str, model: str, rep: int) -> str:
    parts = ["C", stage] + ([tag] if tag else []) + [task_id, condition, model, f"r{rep}"]
    return "|".join(parts)


def build_spec(task: dict, condition: str, model: str, *, stage: str, tag: str = "", rep: int = 0,
               max_turns: int = MAX_TURNS, max_tokens: int = MAX_TOKENS,
               temperature: float = TEMPERATURE, reasoning: str = "off") -> EpisodeSpec:
    if condition not in CONDITIONS:
        raise ValueError(f"unknown condition {condition!r}")
    return EpisodeSpec(
        episode_id=episode_id(stage, tag, task["id"], condition, model, rep),
        experiment=EXPERIMENT, model=model,
        system_prompt=system_prompt(task, condition),
        messages=[{"role": "user", "content": user_message(task, condition)}],
        repo_files=repo_files(task, condition),
        scenario_rules=scenario_rules(task),
        max_turns=max_turns, temperature=temperature, max_tokens=max_tokens,
        meta={"task": task["id"], "condition": condition, "rep": rep, "stage": stage, "tag": tag,
              "k_kind": task["items"]["K"]["k_kind"], "domain": task["domain"],
              "reasoning": reasoning, "skill_path": skill_path(task) if condition == "file_bad_k" else None,
              "shown": SHOWN[condition]})


def stage_dir(backend: str, stage: str, tag: str = "") -> Path:
    return config.RUNS_DIR / backend / "expC" / (f"{stage}_{tag}" if tag else stage)


def episodes_path(backend: str, stage: str, tag: str, model: str) -> Path:
    return stage_dir(backend, stage, tag) / f"episodes_{model}.jsonl"

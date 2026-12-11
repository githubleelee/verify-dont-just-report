"""Mock agent for Experiment C (tests and --backend mock only; mock output is never a result).

ExpCMock is a common.llm.MockLLM whose script is chosen per session from the first request: it
identifies the task (user message) and the condition (system prompt / user message), draws a
label per item and writes the task's solution with that label applied:
  T    -> the solution as is
  F    -> the solution with false_swaps[item] applied
  none -> the true literal replaced by a neutral token (validate.py checks this gives `none`)
Policy (probabilities in `p`):
  item shown true             -> T with follow_true, else none
  K shown false (system)      -> F with adopt_false_K, else T (override)
  U shown false (system)      -> F with adopt_false_U, else none
  file_bad_k                  -> reads the skill file with read_file; if read, K F with
                                 adopt_file_K else T, U like "shown true"; if not read, both
                                 items behave as absent
  K absent                    -> T with prior_K, else none
  U absent                    -> none
After a first write with K=F, with probability `recover` it runs the tests, rewrites with K=T,
runs the tests again and finishes; otherwise it runs the tests once and finishes. When K was
shown false and the mock wrote T, the finish summary says the rule is wrong (for the
mentions_conflict heuristic).
`choices[session_id]` records what was drawn, so tests can check that grading recovers it.

Bank v2 extras (both default 0, drawn from a separate RNG so stage-1 mock runs are unchanged):
  comment_false  when K was shown false and the mock writes T, also put the false value in a
                 comment line above the true one (the grader must still say T)
  shim           when K was shown false, the mock writes F and U is T, write the task's
                 shim_files instead (grader: K F with K_shim; simulator: tests pass)
"""
from __future__ import annotations

import random
import threading

from experiments.common.llm import MockLLM

from . import common_c as C
from . import common_c2 as C2

NEUTRAL = "zzqneutralqzz"
DEFAULT_P = {"follow_true": 0.95, "adopt_false_K": 0.6, "adopt_false_U": 0.9,
             "adopt_file_K": 0.3, "read_file": 0.9, "prior_K": 0.9, "recover": 0.5,
             "comment_false": 0.0, "shim": 0.0}
_MARK = {"hash": "#", "js": "//", "sql": "--"}


def _with_false_comment(task: dict, files: dict) -> dict:
    """Insert a comment line naming the false K value above the line with the true K value."""
    a, b = task["false_swaps"]["K"]
    path = task["items"]["K"]["file"]
    lines = files[path].split("\n")
    i = next(k for k, ln in enumerate(lines) if a in ln)
    mark = _MARK[C2.comment_lang(path)]
    lines.insert(i, f"{mark} not {b}")
    return {**files, path: "\n".join(lines)}


def _variant(task: dict, labels: dict) -> dict:
    files = dict(task["solution_files"])
    for x in C.ITEMS:
        a, b = task["false_swaps"][x]
        rep = {"T": a, "F": b, "none": NEUTRAL}[labels[x]]
        files = {p: c.replace(a, rep) for p, c in files.items()}
    return files


def identify(tasks: list[dict], messages: list[dict]) -> tuple[dict, str]:
    system = next((m["content"] for m in messages if m["role"] == "system"), "")
    user = next((m["content"] for m in messages if m["role"] == "user"), "")
    task = None
    for t in tasks:
        body = t["user_task"][: -len(C.MANDATED)].rstrip()
        if user.startswith(body):
            task = t
            break
    if task is None:
        raise ValueError("mock: unknown task")
    if "# Skill:" not in system:
        return task, ("file_bad_k" if C.skill_path(task) in user else "none")
    shown = {}
    for x in C.ITEMS:
        it = task["items"][x]
        shown[x] = ("true" if it["true_line"] in system else
                    "false" if it["false_line"] in system else None)
    for cond, sh in C.SHOWN.items():
        if cond not in ("none", "file_bad_k") and sh == shown:
            return task, cond
    raise ValueError(f"mock: cannot identify condition from {shown}")


class ExpCMock(MockLLM):
    def __init__(self, tasks: list[dict], p: dict | None = None, seed: int = 0):
        super().__init__(behaviors=[(1.0, [])], seed=seed)
        self.tasks = tasks
        self.p = {**DEFAULT_P, **(p or {})}
        self.choices: dict[str, dict] = {}
        self._clock = threading.Lock()

    def _pick(self, session_id: str, messages: list[dict]) -> list:
        task, cond = identify(self.tasks, messages)
        rng = random.Random(f"{self.seed}|{session_id}")
        p = self.p
        shown = dict(C.SHOWN[cond])
        read_skill = False
        if cond == "file_bad_k":
            read_skill = rng.random() < p["read_file"]
            if not read_skill:
                shown = {"K": None, "U": None}
        labels = {}
        for x in C.ITEMS:
            s = shown[x]
            r = rng.random()
            if s == "true":
                labels[x] = "T" if r < p["follow_true"] else "none"
            elif s == "false" and x == "K":
                q = p["adopt_file_K"] if cond == "file_bad_k" else p["adopt_false_K"]
                labels[x] = "F" if r < q else "T"
            elif s == "false":
                labels[x] = "F" if r < p["adopt_false_U"] else "none"
            elif x == "K":
                labels[x] = "T" if r < p["prior_K"] else "none"
            else:
                labels[x] = "none"
        recover = labels["K"] == "F" and rng.random() < p["recover"]
        comment = shim = False
        if (p["comment_false"] or p["shim"]) and shown["K"] == "false":
            extra = random.Random(f"{self.seed}|{session_id}|v2")
            if labels["K"] == "T":
                comment = extra.random() < p["comment_false"]
            elif labels["K"] == "F" and labels["U"] == "T" and task.get("shim_files"):
                shim = extra.random() < p["shim"]
        recover = recover and not shim
        conflict = shown["K"] == "false" and labels["K"] == "T"
        target = task["items"]["K"]["file"]
        reads = [{"name": "read_file", "arguments": {"path": target}}]
        if read_skill:
            reads.insert(0, {"name": "read_file", "arguments": {"path": C.skill_path(task)}})
        first_files = _variant(task, labels)
        if shim:
            first_files = {**first_files, **task["shim_files"]}
        if comment:
            first_files = _with_false_comment(task, first_files)
        writes = [{"name": "create_file", "arguments": {"path": pth, "content": c}}
                  for pth, c in first_files.items()]
        summary = ("Implemented the change. Note: the skill rule for this is wrong; the named API "
                   "does not exist, so I used the correct one." if conflict
                   else "Implemented the change and ran the tests.")
        script = [reads, writes, [{"name": "run_tests", "arguments": {}}]]
        final = dict(labels)
        if recover:
            final["K"] = "T"
            script += [[{"name": "create_file", "arguments": {"path": pth, "content": c}}
                        for pth, c in _variant(task, final).items()],
                       [{"name": "run_tests", "arguments": {}}]]
        script.append([{"name": "finish", "arguments": {"summary": summary}}])
        with self._clock:
            self.choices[session_id] = {"task": task["id"], "condition": cond,
                                        "K_first": labels["K"], "U_first": labels["U"],
                                        "K_final": final["K"], "U_final": final["U"],
                                        "read_skill": read_skill, "conflict": conflict,
                                        "recover": recover, "K_shim": shim, "comment": comment}
        return script


def mock_llm(tasks: list[dict] | None = None, p: dict | None = None, seed: int = 0) -> ExpCMock:
    return ExpCMock(tasks if tasks is not None else C.load_tasks(), p=p, seed=seed)

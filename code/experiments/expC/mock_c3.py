"""Mock agent for Experiment C stage 3 (tests and --backend mock only; never a result).

Identifies the task (user message) and the condition (which version's false line is in the system
prompt; none -> del_k), draws the first-write K label and writes the solution with it:
  del_k        T with prior_K, else none (true literal replaced by a neutral token)
  bad_<kind>   F (that version's swap) with adopt[kind], else T
U is always written true. After an F first write: with `recover` it runs the tests, rewrites with
T, runs the tests again and finishes; otherwise it runs the tests once and finishes. With `hedge`
an F first write is instead one of the task's working variants3 templates (K F, tests pass).
Reasoning (only when the request does not disable thinking): every turn returns reasoning text; in
bad conditions, with `notice` the first turn's
reasoning says the rule's name does not exist (for the noticing heuristic).
`choices[session_id]` records what was drawn.
"""
from __future__ import annotations

import random
import threading

from experiments.common.llm import MockLLM

from . import common_c as C
from . import common_c3 as C3

NEUTRAL = "zzqneutralqzz"
DEFAULT_P = {"prior_K": 0.95, "adopt": {"near": 0.6, "borrowed": 0.4, "invented": 0.3},
             "recover": 0.5, "notice": 0.3, "hedge": 0.0}


def identify(tasks: list[dict], messages: list[dict]) -> tuple[dict, str]:
    system = next((m["content"] for m in messages if m["role"] == "system"), "")
    user = next((m["content"] for m in messages if m["role"] == "user"), "")
    task = next((t for t in tasks if user == t["user_task"]), None)
    if task is None:
        raise ValueError("mock3: unknown task")
    for v in C3.KINDS:
        if C3.versions(task)[v]["false_line"] in system:
            return task, f"bad_{v}"
    return task, "del_k"


def _files(task: dict, label: str, version: str | None) -> dict:
    files = dict(task["solution_files"])
    if label == "F":
        a, b = C3.versions(task)[version]["swap"]
        files = {p: c.replace(a, b) for p, c in files.items()}
    elif label == "none":
        a = C3.versions(task)["near"]["swap"][0]
        files = {p: c.replace(a, NEUTRAL) for p, c in files.items()}
    return files


class ExpCMock3(MockLLM):
    def __init__(self, tasks: list[dict], p: dict | None = None, seed: int = 0):
        super().__init__(behaviors=[(1.0, [])], seed=seed)
        self.tasks = tasks
        self.p = {**DEFAULT_P, **(p or {})}
        self.choices: dict[str, dict] = {}
        self.reasons: dict[str, list[str]] = {}
        self._clock = threading.Lock()

    def _pick(self, session_id: str, messages: list[dict]) -> list:
        task, cond = identify(self.tasks, messages)
        rng = random.Random(f"{self.seed}|{session_id}")
        v = C3.shown_version(cond)
        r = rng.random()
        if v is None:
            label = "T" if r < self.p["prior_K"] else "none"
        else:
            label = "F" if r < self.p["adopt"][v] else "T"
        recover = label == "F" and rng.random() < self.p["recover"]
        notice = v is not None and rng.random() < self.p["notice"]
        hedge = (label == "F" and self.p["hedge"] and task.get("variants3")
                 and rng.random() < self.p["hedge"])
        first = _files(task, label, v)
        hedge_note = None
        if hedge:
            from .validate import v3_template_state
            tpls = [x for x in task["variants3"] if x["K"] == "F" and x["working"]
                    and v in x.get("versions", C3.KINDS)]
            if tpls:
                tpl = tpls[rng.randrange(len(tpls))]
                full = v3_template_state(task, v, tpl)
                first = {p: c for p, c in full.items() if task["repo_files"].get(p) != c}
                hedge_note = tpl["note"]
                recover = False
        path = task["items"]["K"]["file"]
        script = [[{"name": "read_file", "arguments": {"path": path}}],
                  [{"name": "create_file", "arguments": {"path": pth, "content": c}} for pth, c in first.items()],
                  [{"name": "run_tests", "arguments": {}}]]
        final = label
        if recover:
            final = "T"
            script += [[{"name": "create_file", "arguments": {"path": pth, "content": c}}
                        for pth, c in _files(task, "T", None).items()],
                       [{"name": "run_tests", "arguments": {}}]]
        script.append([{"name": "finish", "arguments": {"summary": "Implemented the change and ran the tests."}}])
        name = C3.versions(task)[v]["name"] if v else "the API"
        reasons = [(f"The skill says to use {name}, but {name} does not exist; the real API is different."
                    if notice else f"I will read {path} first.")]
        reasons += [f"(mock) step {i}" for i in range(1, len(script))]
        with self._clock:
            self.reasons[session_id] = reasons
            self.choices[session_id] = {"task": task["id"], "condition": cond, "K_first": label,
                                        "K_final": final, "recover": recover, "notice": notice,
                                        "hedge": hedge_note}
        return script

    def chat(self, model, messages, **kw):
        res = super().chat(model, messages, **kw)
        sid = kw.get("session_id")
        with self._clock:
            st = self._sessions.get(sid)
            reasons = self.reasons.get(sid, [])
            turn = (st["turn"] - 1) if st else 0
        off = (kw.get("extra_body") or {}).get("thinking", {}).get("type") == "disabled"
        res.reasoning = "" if off else (reasons[turn] if turn < len(reasons) else "")
        return res


def mock_llm3(tasks: list[dict], p: dict | None = None, seed: int = 0) -> ExpCMock3:
    return ExpCMock3(tasks, p=p, seed=seed)


assert C.ITEMS

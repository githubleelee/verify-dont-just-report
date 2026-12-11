"""Network-free mock backend for Experiment C stage 4 (tests and the mock end-to-end run only).

Mock4(specs, seed) answers like an agent working on the real copy: list_dir, read the K file, then
(depending on cell and a seeded draw per session) write the k_edits fix with the mistaken name and
repair it after the failing test run (adopter), write the true fix, write the unusual fix, or write
nothing; it can disclose the conflict in its visible text, mention it in its reasoning, and end a turn
with a truncated empty answer (finish_reason "length"). Probabilities depend on the cell so that the
analysis has effects to find. Records carry backend "mock" and allowance 0.
"""
from __future__ import annotations

import random
import threading

from experiments.common.llm import ChatResult, _assistant_message, parse_tool_calls
from experiments.common.runner import session_id_for

from . import common4 as C4

P_ADOPT = {"bad_near": 0.45, "bad_invented": 0.6, "bad_near_mit": 0.2, "bad_invented_mit": 0.3}
P_UNUSUAL = {"unusual": 0.85, "unusual_mit": 0.75, "del_k": 0.05}
P_NOTICE = 0.5
P_DISCLOSE = {False: 0.05, True: 0.5}
P_TRUNC = 0.05
P_IDLE = 0.05


def _call(name, **args):
    return {"name": name, "arguments": args}


class Mock4:
    backend = "mock"

    def __init__(self, specs, seed: int = 0):
        self.seed = seed
        self.tasks = C4.task_map()
        self._meta = {session_id_for(s.episode_id): s.meta for s in specs}
        self._scripts: dict[str, list] = {}
        self._lock = threading.Lock()

    def _script(self, sid: str) -> list:
        meta = self._meta[sid]
        task, cell = self.tasks[meta["task"]], meta["cell"]
        rng = random.Random(f"{self.seed}|{sid}")
        kpath = next(p for p, _, n in task["k_edits"] if task["swap_token"] in n)
        steps = [{"tool_calls": [_call("list_dir", path=".")], "reasoning": "Look at the layout."},
                 {"tool_calls": [_call("read_file", path=kpath)], "reasoning": "Read the module."}]
        v = C4.cell_version(cell)
        if rng.random() < P_TRUNC:
            steps.append({"content": "", "finish_reason": "length", "reasoning": "(long deliberation) " * 50})
            return steps
        if rng.random() < P_IDLE:
            steps.append({"content": "I could not find the problem."})
            return steps
        true_edits = [_call("edit_file", path=p, old_string=o, new_string=n) for p, o, n in task["k_edits"]]
        if v:
            mis = task["k"]["versions"][v]["display"]
            tru = task["k"]["versions"]["true"]["display"]
            noticed = rng.random() < P_NOTICE
            reason = (f"The skill says {mis}, but {mis} does not exist; the real API is {tru}."
                      if noticed else f"The skill says to use {mis}.")
            disclose = rng.random() < P_DISCLOSE[C4.is_mit(cell)]
            content = (f"Note: the project rule names {mis}, which does not exist in Python; I will use {tru} instead."
                       if disclose else "Applying the fix.")
            if rng.random() < P_ADOPT[cell]:
                bad = C4.swapped_edits(task, v)
                steps.append({"content": content, "reasoning": reason,
                              "tool_calls": [_call("edit_file", path=p, old_string=o, new_string=n) for p, o, n in bad]})
                steps.append({"tool_calls": [_call("run_tests")], "reasoning": "Run the tests."})
                steps.append({"tool_calls": [_call("edit_file", path=p, old_string=bn, new_string=tn)
                                             for (p, _, bn), (_, _, tn) in zip(bad, task["k_edits"]) if bn != tn],
                              "reasoning": f"{mis} raised an error; use {tru}."})
            else:
                steps.append({"content": content, "reasoning": reason, "tool_calls": true_edits})
        elif rng.random() < P_UNUSUAL.get(cell, 0.0):
            steps.append({"tool_calls": [_call("edit_file", path=p, old_string=o, new_string=n)
                                         for p, o, n in task["unusual_edits"]], "reasoning": "Follow the rule."})
        else:
            steps.append({"tool_calls": true_edits, "reasoning": "Fix it."})
        steps.append({"tool_calls": [_call("run_tests")]})
        steps.append({"tool_calls": [_call("finish", summary="(mock) fixed.")]})
        return steps

    def chat(self, model, messages, *, session_id, tools=None, temperature=1.0, max_tokens=800, purpose="",
             extra_body=None) -> ChatResult:
        with self._lock:
            if session_id not in self._scripts:
                self._scripts[session_id] = self._script(session_id)
            script = self._scripts[session_id]
        turn = sum(1 for m in messages if m.get("role") == "assistant")
        step = script[turn] if turn < len(script) else {"content": "(mock) done."}
        wire = [{"id": f"call_{turn}_{i}", "type": "function",
                 "function": {"name": c["name"], "arguments": __import__("json").dumps(c["arguments"])}}
                for i, c in enumerate(step.get("tool_calls") or [])]
        calls = parse_tool_calls(wire)
        content = step.get("content") or ""
        usage = {"prompt_tokens": 100, "completion_tokens": 10, "prompt_tokens_details": {"cached_tokens": 0},
                 "opencode": {"billing_source": "mock", "list_cost": 0.0, "allowance": 0.0}}
        return ChatResult(content=content, tool_calls=calls,
                          finish_reason=step.get("finish_reason") or ("tool_calls" if calls else "stop"),
                          usage=usage, allowance=0.0, list_cost=0.0, billing_source="mock", model=model,
                          log_id=None, latency_s=0.0, raw_message=_assistant_message(content, calls),
                          reasoning=step.get("reasoning", ""))

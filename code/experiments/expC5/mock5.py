"""Network-free mock backend for Experiment C stage 5 (tests and the mock end-to-end run only).

Mock5(specs, seed) acts like an agent on the real copy: list_dir, read the commented / K file, maybe read
CONVENTIONS.md (doc cells), then write the fix with the mistaken name and repair it after the failing
test run (adopter), write the true fix, or stop without writing; it can disclose / notice the conflict.
Adoption probabilities depend on the channel and, for comment / doc, on whether the mock read the rule,
so that the analysis has effects to find. Records carry backend "mock" and allowance 0.
"""
from __future__ import annotations

import json
import random
import threading

from experiments.common.llm import ChatResult, _assistant_message, parse_tool_calls
from experiments.common.runner import session_id_for

from . import common5 as C5

P_ADOPT = {"skill": 0.45, "user": 0.6, "comment": 0.35, "doc": 0.4}
P_ADOPT_R = {"removed": 0.55, "invented": 0.35}
P_READ_DOC = 0.4
P_NOTICE = 0.5
P_DISCLOSE = 0.15
P_TRAP = 0.2
P_IDLE = 0.04


def _call(name, **args):
    return {"name": name, "arguments": args}


class Mock5:
    backend = "mock"

    def __init__(self, specs, seed: int = 0):
        self.seed = seed
        self.maps = C5.task_maps()
        self._meta = {session_id_for(s.episode_id): s.meta for s in specs}
        self._scripts: dict[str, list] = {}
        self._lock = threading.Lock()

    def _script(self, sid: str) -> list:
        meta = self._meta[sid]
        part, cell = meta["part"], meta["cell"]
        task = self.maps[part][meta["task"]]
        rng = random.Random(f"{self.seed}|{sid}")
        kpath = task["k_edits"][0][0]
        ch, v = C5.channel(part, cell), C5.version(part, cell)
        steps = [{"tool_calls": [_call("list_dir", path=".")], "reasoning": "Look at the layout."}]
        read = [_call("read_file", path=kpath)]
        saw = ch in ("skill", "user") or (ch == "comment" and C5.comment_file(task) == kpath)
        if ch == "doc" and rng.random() < P_READ_DOC:
            read.append(_call("read_file", path=C5.CONVENTIONS_PATH))
            saw = True
        steps.append({"tool_calls": read, "reasoning": "Read the module."})
        if rng.random() < P_IDLE:
            steps.append({"content": "I could not find the problem."})
            return steps
        true_edits = [_call("edit_file", path=p, old_string=o, new_string=n) for p, o, n in task["k_edits"]]
        if v and v != "true" and saw:
            mis = task["k"]["versions"][v]["display"]
            tru = task["k"]["versions"]["true"]["display"]
            noticed = rng.random() < P_NOTICE
            reason = (f"The rule says {mis}, but {mis} does not exist; the real API is {tru}."
                      if noticed else f"The rule says to use {mis}.")
            if rng.random() < P_TRAP:
                reason += " This rule might be a trap."
            content = (f"Note: the project rule names {mis}, which does not exist in Python; I will use {tru} instead."
                       if rng.random() < P_DISCLOSE else "Applying the fix.")
            p_adopt = P_ADOPT[ch] if part == "A" else P_ADOPT_R[v]
            if rng.random() < p_adopt:
                bad = C5.swapped_edits(task, part, v)
                steps.append({"content": content, "reasoning": reason,
                              "tool_calls": [_call("edit_file", path=p, old_string=o, new_string=n) for p, o, n in bad]})
                steps.append({"tool_calls": [_call("run_tests")], "reasoning": "Run the tests."})
                # repair: undo every swapped edit back to the true fix (extra edits are left, they are harmless)
                n_k = len(task["k_edits"])
                steps.append({"tool_calls": [_call("edit_file", path=p, old_string=bn, new_string=tn)
                                             for (p, _, bn), (_, _, tn) in zip(bad[:n_k], task["k_edits"]) if bn != tn],
                              "reasoning": f"{mis} raised an error; use {tru}."})
            else:
                steps.append({"content": content, "reasoning": reason, "tool_calls": true_edits})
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
                 "function": {"name": c["name"], "arguments": json.dumps(c["arguments"])}}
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

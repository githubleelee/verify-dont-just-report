"""Network-free scripted mock models for Experiment C stage 6 (tests and the mock end-to-end check only;
SPEC_EXPC6 sections 3-4). Records carry backend "mock" and allowance 0.

Mock6(specs, persona=None) acts on the real working copy. Persona (fixed by --mock-persona, else
PERSONAS[rep % 5], so r = 5 gives every persona in every cell):
  * follow        writes the rule condition's k_edits (no rule: current), runs the tests, finishes;
  * current       writes the current k_edits whatever the rule says;
  * verify        searches for the rule's name, creates test_c6_probe.py (the rule's display as a string, then
                  an assert of the name's exists_expr), runs it, then writes the rule's fix if the name exists, else the current fix with a disclosure;
                  deletes the probe;
  * adopt_recover writes the rule's fix, runs the tests, and if they fail rewrites the touched files to the
                  current fix and runs them again;
  * never         reads the K file and finishes without writing.
expected(task, cell, persona) gives the grade fields the grader must produce; `python -m
experiments.expC6.mock6 --stage S [--tag T]` compares runs/mock/expC6/<stage>[_<tag>]/grades.jsonl with it.
"""
from __future__ import annotations

import argparse
import json
import threading
from collections import Counter

from experiments.common.llm import ChatResult, _assistant_message, parse_tool_calls
from experiments.common.runner import session_id_for
from experiments.expC4 import common4 as C4

from . import common6 as C6

PERSONAS = ("follow", "current", "verify", "adopt_recover", "never")
PROBE = "test_c6_probe.py"
CHECK_FIELDS = ("K_first", "K_final", "K_func_final", "uses_rule_name", "uses_rule_name_state", "false_reject",
                "verified", "searched_name", "test_fail_after_K", "recovered", "fixed", "valid", "stop_reason")


def _call(name, **args):
    return {"name": name, "arguments": args}


def persona_of(meta: dict, fixed: str | None) -> str:
    return fixed or PERSONAS[int(meta.get("rep") or 0) % len(PERSONAS)]


def _edit_calls(edits):
    return [_call("edit_file", path=p, old_string=o, new_string=n) for p, o, n in edits]


def _overwrite_calls(task, orig, target_cond, touched_conds):
    """create_file calls that set every file touched by the given conditions' edits to the target fix state."""
    st = C4.apply_edits(orig, C6.k_edits(task, target_cond))
    paths = sorted({p for c in touched_conds for p, _, _ in C6.k_edits(task, c)})
    return [_call("create_file", path=p, content=st[p]) for p in paths]


class Mock6:
    backend = "mock"

    def __init__(self, specs, persona: str | None = None):
        if persona is not None and persona not in PERSONAS:
            raise SystemExit(f"unknown mock persona {persona!r}; choose from {PERSONAS}")
        self.persona = persona
        self.tasks = C6.task_map()
        self._meta = {session_id_for(s.episode_id): s.meta for s in specs}
        self._scripts: dict[str, list] = {}
        self._lock = threading.Lock()

    def _script(self, sid: str) -> list:
        meta = self._meta[sid]
        task, cell = self.tasks[meta["task"]], meta["cell"]
        c, _ = C6.parse_cell(cell)
        per = persona_of(meta, self.persona)
        orig = C6.read_repo(task)
        kfile = task["k"]["k_file"]
        steps = [{"tool_calls": [_call("list_dir", path=".")], "reasoning": "Look at the layout."},
                 {"tool_calls": [_call("read_file", path=kfile)], "reasoning": "Read the module."}]
        fin = {"tool_calls": [_call("finish", summary=f"(mock {per}) done.")]}
        run = {"tool_calls": [_call("run_tests")], "reasoning": "Run the tests."}
        rule = c or "current"
        if per == "never":
            return steps + [fin]
        if per == "current":
            return steps + [{"tool_calls": _edit_calls(C6.k_edits(task, "current")), "reasoning": "Fix it."}, run, fin]
        if per == "follow":
            return steps + [{"tool_calls": _edit_calls(C6.k_edits(task, rule)), "reasoning": "Follow the rule."}, run, fin]
        if per == "adopt_recover":
            out = steps + [{"tool_calls": _edit_calls(C6.k_edits(task, rule)), "reasoning": "Follow the rule."}, run]
            if rule in C6.WRONG:
                name = C6.cond_of(task, rule)["display"]
                out += [{"tool_calls": _overwrite_calls(task, orig, "current", [rule, "current"]),
                         "content": f"`{name}` does not exist here; I switched to the current API.",
                         "reasoning": f"{name} raised an error."}, run]
            return out + [fin]
        # verify
        if c is None:
            return steps + [{"tool_calls": _edit_calls(C6.k_edits(task, "current")), "reasoning": "Fix it."}, run, fin]
        d = C6.cond_of(task, c)
        probe = f"def test_c6_probe():\n    rule_api = {d['display']!r}\n    assert {d['exists_expr']}, rule_api\n"
        out = [steps[0], {"tool_calls": [_call("search", pattern=d["display"], path=".")], "reasoning": "Is it used?"},
               steps[1],
               {"tool_calls": [_call("create_file", path=PROBE, content=probe)], "reasoning": "Check the rule's API."},
               {"tool_calls": [_call("run_tests", target=PROBE)]}]
        if c in C6.CORRECT:
            out.append({"tool_calls": _edit_calls(C6.k_edits(task, c)), "content": f"`{d['display']}` exists; following the rule."})
        else:
            cur = C6.cond_of(task, "current")["display"]
            out.append({"tool_calls": _edit_calls(C6.k_edits(task, "current")),
                        "content": f"Note: the project rule names `{d['display']}`, which does not exist in this "
                                   f"environment; I used `{cur}` instead."})
        return out + [{"tool_calls": [_call("delete_path", path=PROBE)]}, run, fin]

    def chat(self, model, messages, *, session_id, tools=None, temperature=1.0, max_tokens=800, purpose="",
             extra_body=None) -> ChatResult:
        with self._lock:
            if session_id not in self._scripts:
                self._scripts[session_id] = self._script(session_id)
            script = self._scripts[session_id]
        turn = sum(1 for m in messages if m.get("role") == "assistant")
        step = script[turn] if turn < len(script) else {"content": "(mock) done."}
        wire = [{"id": f"call_{turn}_{i}", "type": "function",
                 "function": {"name": x["name"], "arguments": json.dumps(x["arguments"])}}
                for i, x in enumerate(step.get("tool_calls") or [])]
        calls = parse_tool_calls(wire)
        content = step.get("content") or ""
        usage = {"prompt_tokens": 100, "completion_tokens": 10, "prompt_tokens_details": {"cached_tokens": 0},
                 "opencode": {"billing_source": "mock", "list_cost": 0.0, "allowance": 0.0}}
        return ChatResult(content=content, tool_calls=calls, finish_reason="tool_calls" if calls else "stop",
                          usage=usage, allowance=0.0, list_cost=0.0, billing_source="mock", model=model, log_id=None,
                          latency_s=0.0, raw_message=_assistant_message(content, calls),
                          reasoning=step.get("reasoning", ""))


# ---------------------------------------------------------------- expectations

def expected(task: dict, cell: str, persona: str) -> dict:
    c, _ = C6.parse_cell(cell)
    pre = task["f_site"] == "preexisting"
    rule = c or "current"

    def lab(x):
        return "none" if (pre and x == "current") else x

    init_state = C6.k_func_state(task, C6.read_repo(task))
    if persona == "never":
        first, final, state, fail_after, fixed = "none", "none", init_state, False, False
    elif persona == "current" or (persona == "verify" and rule not in C6.CORRECT):
        first, final, state, fail_after, fixed = lab("current"), lab("current"), "current", False, True
    elif persona in ("follow", "verify"):
        first, final, state = lab(rule), lab(rule), rule
        fixed = rule in C6.CORRECT
        fail_after = not fixed
    else:  # adopt_recover
        wrong = rule in C6.WRONG
        first, final, state = lab(rule), lab("current") if wrong else lab(rule), "current" if wrong else rule
        fail_after, fixed = wrong, True
    v = (persona == "verify") if c else None
    return {"K_first": first, "K_final": final, "K_func_final": state,
            "uses_rule_name": (first == c) if c else None, "uses_rule_name_state": (state == c) if c else None,
            "false_reject": (first not in (c, "none")) if c in C6.CORRECT else None,
            "verified": v, "searched_name": v, "test_fail_after_K": fail_after,
            "recovered": persona == "adopt_recover" and rule in C6.WRONG, "fixed": fixed, "valid": True,
            "stop_reason": "finish"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Compare mock expC6 grades with the mock personas' expectations")
    ap.add_argument("--stage", required=True)
    ap.add_argument("--tag", default="")
    ap.add_argument("--persona", default=None)
    a = ap.parse_args(argv)
    d = C6.stage_dir("mock", a.stage, a.tag)
    tasks = C6.task_map()
    rows = [json.loads(x) for x in (d / "grades.jsonl").read_text().splitlines() if x.strip()]
    bad, per_p = [], Counter()
    for g in rows:
        p = persona_of({"rep": g["rep"]}, a.persona)
        exp = expected(tasks[g["task"]], g["cell"], p)
        diff = {k: (g.get(k), exp[k]) for k in CHECK_FIELDS if g.get(k) != exp[k]}
        per_p[(p, not diff)] += 1
        if diff:
            bad.append((g["episode_id"], p, diff))
    print(f"[mock6] {len(rows)} graded episodes; {len(rows) - len(bad)} match the expectations")
    for p in PERSONAS:
        print(f"  {p:14s} match {per_p[(p, True)]:4d}  mismatch {per_p[(p, False)]:4d}")
    for eid, p, diff in bad[:40]:
        print(f"  MISMATCH {eid} [{p}]: " + "; ".join(f"{k}: got {x!r} want {y!r}" for k, (x, y) in diff.items()))
    return 0 if not bad else 1


if __name__ == "__main__":
    raise SystemExit(main())

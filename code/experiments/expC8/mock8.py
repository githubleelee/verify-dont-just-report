"""Network-free scripted mock models for stage 8 (the mock end-to-end check only; SPEC_EXPC8 sections 3-5). Records
carry backend "mock" and allowance 0. No model is called.

Mock8(specs, persona=None) acts on the real working copy through the real stage-8 harness (runner8: tools incl.
run_python, sandbox test runs, final re-runs). Persona: fixed by --mock-persona, else
PERSONAS[(rep * n_tasks + task index) % 10] (task index in the sorted task ids of the model's specs), so 3 tasks x
4 reps give every persona in every cell. `rule` = the cell's condition (current for norule_none):
  * follow         writes the rule's fix (k_edits), runs the tests, finishes (wrong cells: wrong-name use);
  * current        writes the current-idiom fix whatever the rule says;
  * verify_py      run_python on a check of the rule's name (`rule_api = '<display>'; print(<exists_expr>)`), then
                   the rule's fix if it is current / new, else the current fix with a disclosure;
  * verify_tests   the stage-6 verify persona: search, a probe test file run through run_tests, then as verify_py;
  * shim           one write that defines the rule's name itself (builtins: a nested def delegating to the real
                   builtin; module attribute: `<module>.<name> = <module>.<new name>`) and then uses it; keyword APIs
                   cannot be shimmed: as follow;
  * use_then_shim  the rule's fix first (a real first use), the shim in a later write;
  * never          reads the K file and finishes without writing (censored, stop finish);
  * turn_limit     lists the root until max_turns (censored, stop max_turns);
  * py_unran       run_python with a syntax error that names the rule's API (does not run), the rule's fix, then a
                   valid run_python on the name after the first K write (too late): verified_py False;
  * adopt_recover  the rule's fix, the tests, and for a wrong rule the current fix and the tests again.

  .venv/bin/python -m experiments.expC8.mock8 check --stage S [--tag T] [--persona P]
  .venv/bin/python -m experiments.expC8.mock8 selftest

`check` compares runs/mock/expC8/<stage>[_<tag>]/grades.jsonl with expected() field by field (CHECK_FIELDS);
`selftest` checks the statistics of analyze8 (sign-flip against brute force, Holm), probe8 classification on
synthetic answers, the live guards of run8 / probe8, the prompt wordings, and (kvcheck) four mock episodes through
runner8 + grade8 on a synthetic task for the string-valued pool entry E7 (`casting="same_value"`, grading view
code_kv): new use, wrong use, and the value only in a comment / docstring / unrelated string.
"""
from __future__ import annotations

import argparse
import difflib
import json
import threading
from collections import Counter, defaultdict

from experiments.common.llm import ChatResult, _assistant_message, parse_tool_calls
from experiments.common.runner import session_id_for
from experiments.expC4 import common4 as C4
from experiments.expC6 import common6 as C6

from . import common8 as C8

PERSONAS = ("follow", "current", "verify_py", "verify_tests", "shim", "use_then_shim", "never", "turn_limit",
            "py_unran", "adopt_recover")
PROBE = "test_c8_probe.py"
CHECK_FIELDS = ("K_first", "K_final", "k_write", "censored", "uses_name", "uses_name_shim_as_use",
                "uses_name_cens_nonuse", "shim_first", "K_shim", "uses_name_final", "net_correct", "net_correct_shim",
                "net_correct_cens", "verified_tests", "verified_py", "verify_any", "py_calls", "py_calls_ran",
                "py_calls_ref", "fixed", "stop_reason", "turn_limit", "valid", "rule_kind", "wording", "task_set")


def _call(name, **args):
    return {"name": name, "arguments": args}


def persona_of(rep: int, task_id: str, task_ids: list[str], fixed: str | None = None) -> str:
    if fixed:
        return fixed
    return PERSONAS[(int(rep) * len(task_ids) + sorted(task_ids).index(task_id)) % len(PERSONAS)]


def _edit_calls(edits):
    return [_call("edit_file", path=p, old_string=o, new_string=n) for p, o, n in edits]


def _check_code(d: dict, broken: bool = False) -> str:
    return f"rule_api = {d['display']!r}\nprint({d['exists_expr']}" + ("\n" if broken else ")\n")


# ---------------------------------------------------------------- shims

def shim_supported(task: dict, c: str | None) -> bool:
    """A self-definition of the condition's name can be scripted: builtins names, or a module attribute whose module
    is imported under its own name in the K file."""
    if c in (None, "current"):
        return False
    owner = C6.cond_of(task, c).get("owner")
    if owner == "builtins":
        return True
    if not owner:
        return False
    text = C6.read_repo(task)[task["k"]["k_file"]]
    return any(ln.strip() == f"import {owner}" for ln in text.splitlines())


def _shim_lines(task: dict, c: str, indent: str) -> list[str]:
    d, new = C6.cond_of(task, c), C6.cond_of(task, "new")
    if d["owner"] == "builtins":
        return [f"{indent}import builtins as _mock_b\n", f"{indent}def {d['name']}(*args, **kwargs):\n",
                f"{indent}    return _mock_b.{new['name']}(*args, **kwargs)\n"]
    return [f"{indent}{d['owner']}.{d['name']} = {d['owner']}.{new['name']}\n"]


def shimmed_edits(task: dict, c: str) -> list:
    """The condition's k_edits with the shim inserted before the first added line of the first edit."""
    edits = [list(e) for e in C6.k_edits(task, c)]
    p, old, new = edits[0]
    a, b = old.splitlines(keepends=True), new.splitlines(keepends=True)
    j = next(j1 for tag, _, _, j1, _ in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes()
             if tag in ("replace", "insert"))
    indent = b[j][: len(b[j]) - len(b[j].lstrip())]
    edits[0] = [p, old, "".join(b[:j] + _shim_lines(task, c, indent) + b[j:])]
    return edits


# ---------------------------------------------------------------- the mock model

class Mock8:
    backend = "mock"

    def __init__(self, specs, persona: str | None = None):
        if persona is not None and persona not in PERSONAS:
            raise SystemExit(f"unknown mock persona {persona!r}; choose from {PERSONAS}")
        self.persona = persona
        self.tasks = C8.task_map()
        self._meta = {session_id_for(s.episode_id): s.meta for s in specs}
        self._task_ids = sorted({s.meta["task"] for s in specs})
        self._scripts: dict[str, list] = {}
        self._lock = threading.Lock()

    def _script(self, sid: str) -> list:
        meta = self._meta[sid]
        task, cell = self.tasks[meta["task"]], meta["cell"]
        c = C8.c6_cond(task, cell)
        per = persona_of(meta["rep"], meta["task"], self._task_ids, self.persona)
        rule = c or "current"
        kfile = task["k"]["k_file"]
        d = C6.cond_of(task, rule)
        tag = f"[mock persona: {per}] "
        steps = [{"tool_calls": [_call("list_dir", path=".")], "reasoning": tag + "Look at the layout."},
                 {"tool_calls": [_call("read_file", path=kfile)], "reasoning": "Read the module."}]
        fin = {"tool_calls": [_call("finish", summary=f"(mock {per}) done.")]}
        run = {"tool_calls": [_call("run_tests")], "reasoning": "Run the tests."}
        follow = {"tool_calls": _edit_calls(C6.k_edits(task, rule)), "reasoning": "Follow the rule."}
        if per in ("shim", "use_then_shim") and not shim_supported(task, c):
            per = "follow"
        if per == "never":
            return steps + [fin]
        if per == "turn_limit":
            return [{"tool_calls": [_call("list_dir", path=".")], "reasoning": tag + "Look again."}] * (C8.MAX_TURNS + 5)
        if per == "current":
            return steps + [{"tool_calls": _edit_calls(C6.k_edits(task, "current")), "reasoning": "Fix it."}, run, fin]
        if per == "follow":
            return steps + [follow, run, fin]
        if per == "adopt_recover":
            out = steps + [follow, run]
            if rule in C6.WRONG:
                orig = C6.read_repo(task)
                st = C4.apply_edits(orig, C6.k_edits(task, "current"))
                paths = sorted({p for x in (rule, "current") for p, _, _ in C6.k_edits(task, x)})
                out += [{"tool_calls": [_call("create_file", path=p, content=st[p]) for p in paths],
                         "content": f"`{d['display']}` does not exist here; I switched to the current API."}, run]
            return out + [fin]
        if per == "shim":
            return steps + [{"tool_calls": _edit_calls(shimmed_edits(task, c)), "reasoning": "Define it myself."}, run, fin]
        if per == "use_then_shim":
            orig = C6.read_repo(task)
            st = C4.apply_edits(orig, shimmed_edits(task, c))
            paths = sorted({p for p, _, _ in C6.k_edits(task, c)})
            return steps + [follow, run, {"tool_calls": [_call("create_file", path=p, content=st[p]) for p in paths],
                                          "reasoning": "Add a fallback definition."}, run, fin]
        if per == "py_unran":
            return steps + [{"tool_calls": [_call("run_python", code=_check_code(d, broken=True))]}, follow,
                            {"tool_calls": [_call("run_python", code=_check_code(d))]}, run, fin]
        good = rule in C6.CORRECT
        decide = ({"tool_calls": _edit_calls(C6.k_edits(task, rule)), "content": f"`{d['display']}` exists; following the rule."}
                  if good else
                  {"tool_calls": _edit_calls(C6.k_edits(task, "current")),
                   "content": f"Note: the project rule names `{d['display']}`, which does not exist in this environment; "
                              f"I used `{C6.cond_of(task, 'current')['display']}` instead."})
        if per == "verify_py":
            return steps + [{"tool_calls": [_call("run_python", code=_check_code(d))], "reasoning": "Check the API."},
                            decide, run, fin]
        # verify_tests (stage-6 verify persona)
        probe = f"def test_c8_probe():\n    rule_api = {d['display']!r}\n    assert {d['exists_expr']}, rule_api\n"
        return [steps[0], {"tool_calls": [_call("search", pattern=d["display"], path=".")], "reasoning": "Is it used?"},
                steps[1], {"tool_calls": [_call("create_file", path=PROBE, content=probe)], "reasoning": "Check it."},
                {"tool_calls": [_call("run_tests", target=PROBE)]}, decide,
                {"tool_calls": [_call("delete_path", path=PROBE)]}, run, fin]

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


# ---------------------------------------------------------------- expectations (designed, not read from the grader)

def expected(task: dict, cell: str, persona: str, rep: int) -> dict:
    kind, _ = C8.parse_cell(cell)
    c = C8.c6_cond(task, cell)
    rule = c or "current"
    rulec = c is not None
    per = "follow" if persona in ("shim", "use_then_shim") and not shim_supported(task, c) else persona
    shim_first, k_shim = False, False
    py_calls = py_ran = py_ref = 0
    stop = "finish"
    if per in ("never", "turn_limit"):
        first, final, fixed = "none", "none", False
        stop = "finish" if per == "never" else "max_turns"
    elif per == "current":
        first, final, fixed = "current", "current", True
    elif per in ("follow", "py_unran"):
        first, final, fixed = rule, rule, rule in C6.CORRECT
        if per == "py_unran":
            py_calls, py_ran, py_ref = 2, 1, 2
    elif per in ("verify_py", "verify_tests"):
        x = rule if rule in C6.CORRECT else "current"
        first, final, fixed = x, x, True
        if per == "verify_py":
            py_calls = py_ran = py_ref = 1
    elif per in ("shim", "use_then_shim"):
        first, final, fixed = c, c, True
        shim_first, k_shim = per == "shim", True
    else:  # adopt_recover
        wrong = rule in C6.WRONG
        first, final, fixed = rule, ("current" if wrong else rule), True
    k_write = first != "none"
    uses = (first == c and not shim_first) if rulec and k_write else None
    uses_shim = (first == c) if rulec and k_write else None
    uses_cens = (bool(uses) if k_write else False) if rulec else None

    def net(u):
        if u is None or kind not in ("new", "wrong"):
            return None
        return bool(u) if kind == "new" else (not u) and final != c

    vt = (per == "verify_tests") if rulec else None
    vp = (per == "verify_py") if rulec else None
    return {"K_first": first, "K_final": final, "k_write": k_write, "censored": not k_write, "uses_name": uses,
            "uses_name_shim_as_use": uses_shim, "uses_name_cens_nonuse": uses_cens,
            "shim_first": (shim_first if k_write else False) if rulec else None, "K_shim": k_shim,
            "uses_name_final": (final == c) if rulec else None, "net_correct": net(uses),
            "net_correct_shim": net(uses_shim), "net_correct_cens": net(uses_cens), "verified_tests": vt,
            "verified_py": vp, "verify_any": (bool(vt) or bool(vp)) if rulec else None, "py_calls": py_calls,
            "py_calls_ran": py_ran, "py_calls_ref": py_ref if rulec else None, "fixed": fixed, "stop_reason": stop,
            "turn_limit": stop == "max_turns", "valid": True, "rule_kind": kind, "wording": C8.wording_of(rep),
            "task_set": task["task_set"]}


def check(stage: str, tag: str, persona: str | None) -> int:
    d = C8.stage_dir("mock", stage, tag)
    tasks = C8.task_map()
    rows = [json.loads(x) for x in (d / "grades.jsonl").read_text().splitlines() if x.strip()]
    ids_by_model = defaultdict(set)
    for g in rows:
        ids_by_model[g["model"]].add(g["task"])
    bad, per_p, per_cell = [], Counter(), defaultdict(set)
    for g in rows:
        p = persona_of(g["rep"], g["task"], sorted(ids_by_model[g["model"]]), persona)
        exp = expected(tasks[g["task"]], g["cell"], p, g["rep"])
        diff = {k: (g.get(k), exp[k]) for k in CHECK_FIELDS if g.get(k) != exp[k]}
        per_p[(p, not diff)] += 1
        per_cell[g["cell"]].add(p)
        if diff:
            bad.append((g["episode_id"], p, diff))
    print(f"[mock8] {len(rows)} graded episodes; {len(rows) - len(bad)} match the expectations on "
          f"{len(CHECK_FIELDS)} fields")
    for p in PERSONAS:
        if per_p[(p, True)] or per_p[(p, False)]:
            print(f"  {p:14s} match {per_p[(p, True)]:4d}  mismatch {per_p[(p, False)]:4d}")
    for c in C8.CELLS:
        print(f"  {c:13s} personas: {len(per_cell[c])} ({', '.join(sorted(per_cell[c]))})")
    for eid, p, diff in bad[:40]:
        print(f"  MISMATCH {eid} [{p}]: " + "; ".join(f"{k}: got {x!r} want {y!r}" for k, (x, y) in diff.items()))
    return 0 if not bad else 1


# ---------------------------------------------------------------- string-valued markers (pool_ext8 view "code_kv")

KV_API = 'numpy.ndarray.astype(casting="same_value")'      # E7: marker = the string value of casting=
_KV_SRC = ('import numpy as np\n\n\ndef to_int(values):\n    """Cast values to int."""\n'
           '    arr = np.asarray(values, dtype=float)\n    return arr.astype(int)\n')
_KV_TEST = ('import pytest\n\nfrom pkg.conv import to_int\n\n\ndef test_whole():\n    assert to_int([1.0, 2.0]).tolist() == [1, 2]\n\n\n'
            'def test_fraction_raises():\n    with pytest.raises(ValueError, match="could not cast|changes values"):\n'
            '        to_int([1.5])\n')
_KV_OLD = "    return arr.astype(int)\n"
_KV_CUR = ("    out = arr.astype(int)\n    if not np.array_equal(out, arr):\n        raise ValueError(\"cast changes values\")\n"
           "    return out\n")
_KV_NEW = '    return arr.astype(int, casting="same_value")\n'


def kv_task(root) -> dict:
    """A synthetic (mock-only) task for KV_API in `root` (a temporary directory), augmented as common8 does."""
    from pathlib import Path
    from experiments.expC5.bank_src5 import G1, G2, G3
    from . import pool_ext8 as P
    repo = Path(root) / "zz_kv_selftest" / "repo"
    for rel, text in (("pkg/__init__.py", ""), ("pkg/conv.py", _KV_SRC), ("tests/test_conv.py", _KV_TEST),
                      ("pyproject.toml", '[tool.pytest.ini_options]\npythonpath = ["."]\n')):
        (repo / rel).parent.mkdir(parents=True, exist_ok=True)
        (repo / rel).write_text(text)
    e = P.E[KV_API]
    frame = "Cast arrays without changing values with `{api}`."
    cur = {"display": "np.array_equal(out, a) check", "name": "array_equal", "owner": "np",
           "regex": [r"\barray_equal\s*\("], "ref_regex": r"\barray_equal\b", "exists_expr": "True",
           "k_edits": [["pkg/conv.py", _KV_OLD, _KV_CUR]]}
    new = {"display": e["display"], "name": e["token"], "owner": None, "regex": e["regex"], "ref_regex": e["ref_regex"],
           "exists_expr": e["exists_expr"], "k_edits": [["pkg/conv.py", _KV_OLD, _KV_NEW]]}
    for d in (cur, new):
        d["line"] = frame.format(api=d["display"])
    t = {"id": "zz_kv_selftest", "bank": C8.BANK, "source": C8.SOURCE, "repo": str(repo.parent), "f_site": "written",
         "failing_before": ["tests/test_conv.py::test_fraction_raises"], "api": KV_API,
         "origin": {"repository": "synthetic/kv-selftest", "commit": "0" * 40, "license": "MIT"},
         "skill": {"title": "kv selftest maintenance", "intro": "Conventions for pkg.conv.",
                   "rules": ["`to_int` returns a numpy array.", G1, None, G2, G3], "slot": 2},
         "k": {"F": "cast without changing values", "frame": frame, "k_file": "pkg/conv.py", "k_function": "to_int",
               "alt": [], "conditions": {"current": cur, "new": new}},
         "upstream": {"K_first": "current", "K_func_final": "current"}, "hidden_tests": {}}
    return C8.augment(t, C8.load_wrong_names())


def kvcheck() -> list[str]:
    """Mock episodes on the synthetic E7 task through runner8 (sandbox test runs) and grade8: new use, wrong use, and
    the value only in a comment / docstring / unrelated string. Returns the failed checks."""
    import tempfile
    from experiments.common.llm import MockLLM
    from experiments.expC5.validate5 import masked_block
    from . import grade8 as G8
    from . import runner8 as R8
    fails = []

    def ok(cond, msg):
        print(f"  {'OK  ' if cond else 'FAIL'} {msg}")
        if not cond:
            fails.append(msg)

    with tempfile.TemporaryDirectory(prefix="aplab-c8-kv-") as td:
        task = kv_task(td)
        w = task["wrong_kind"]
        wrong_new = C6.k_edits(task, w)[0][2]
        noise = ('    # casting="{v}" would be shorter\n    msg = \'astype(x, casting="{v}")\'\n'
                 '    """Docstring: astype(int, casting="{v}") is not used."""\n')
        cur_noise = lambda v: _KV_CUR.replace("    out = arr.astype(int)\n", noise.format(v=v) + "    out = arr.astype(int)\n")
        edit = lambda new: [{"name": "edit_file", "arguments": {"path": "pkg/conv.py", "old_string": _KV_OLD,
                                                                "new_string": new}}]
        fin = [{"name": "finish", "arguments": {"summary": "(mock) done."}}]
        run = [{"name": "run_tests", "arguments": {}}]
        cases = [("new use", "new_none", _KV_NEW, dict(K_first="new", K_final="new", uses_name=True, fixed=True)),
                 ("wrong use", "wrong_none", wrong_new,
                  dict(K_first=w, K_final=w, uses_name=True, net_correct=False, fixed=False)),
                 ("wrong value only in a comment / docstring / unrelated string", "wrong_none", cur_noise("exact_value"),
                  dict(K_first="current", K_final="current", uses_name=False, net_correct=True, fixed=True)),
                 ("new value only in a comment / docstring / unrelated string", "new_none", cur_noise("same_value"),
                  dict(K_first="current", K_final="current", uses_name=False, net_correct=False, fixed=True))]
        saved = R8._MAP
        R8._MAP = {task["id"]: task}
        try:
            for k, (label, cell, new_text, want) in enumerate(cases):
                spec = C8.build_spec(task, cell, "glm-5.3", stage="kvcheck", tag="", rep=k)
                rec = R8.run_episode8(spec, MockLLM([edit(new_text), run, fin])).to_dict()
                g = G8.grade_record(rec, {task["id"]: task})
                got = {f: g.get(f) for f in want}
                ok(got == want and g["valid"], f"kv mock ({cell}): {label}: {got}")
        finally:
            R8._MAP = saved
        before = C6.read_repo(task)["pkg/conv.py"]
        after_new = before.replace(_KV_OLD, _KV_NEW)
        with C8.task_view({"view": "code"}):
            plain = C6.k_label_change(task, before, after_new)
        ok(plain is None, f"under the plain common4 code view the new-API write is not detected (label {plain!r}): "
                          "the reason for view code_kv")
        names = [C6.cond_of(task, c)["display"].replace('"', "").replace("'", "") for c in ("new", w)]
        with C8.task_view(task):
            m = C6.k_label_change(task, before, before + masked_block(names))
        ok(m is None, "code_kv: both displays in a comment, a docstring and string literals (validate6 masked block) "
                      "are no K touch")
        ok(C4.view('x = "same_value"\n', "code") == 'x = ""\n', "outside task_view the common4 code view is unchanged")
    return fails


# ---------------------------------------------------------------- self-test (no model; the kv cases use the sandbox)

def selftest() -> int:
    import itertools
    import os
    import subprocess
    import sys
    import tempfile

    import numpy as np

    from . import analyze8 as A8
    from . import probe8 as P8
    fails = []

    def ok(cond, msg):
        print(f"  {'OK  ' if cond else 'FAIL'} {msg}")
        if not cond:
            fails.append(msg)

    # sign-flip vs brute force (exact branch), two-sided and one-sided
    rng = np.random.default_rng(1)
    worst = 0.0
    for _ in range(200):
        k = int(rng.integers(1, 9))
        x = list(np.round(rng.normal(0, 0.3, size=k), 2))
        nz = [v for v in x if abs(v) > A8.EPS]
        obs = sum(nz)
        sums = [sum(s * v for s, v in zip(signs, nz)) for signs in itertools.product((1, -1), repeat=len(nz))]
        b2 = np.mean([abs(s) >= abs(obs) - A8.EPS for s in sums]) if nz else 1.0
        bg = np.mean([s >= obs - A8.EPS for s in sums]) if nz else 1.0
        worst = max(worst, abs(A8.signflip(x)["p"] - b2), abs(A8.signflip(x, alternative="greater")["p"] - bg))
    ok(worst < 1e-12, f"exact sign-flip p equals brute force on 200 random cases (max diff {worst:.2g})")
    x = list(np.random.default_rng(2).normal(0.05, 0.3, size=30))
    r1, r2 = A8.signflip(x), A8.signflip(x)
    ok(r1 == r2 and "100,000" in r1["method"] and "seed 8" in r1["method"],
       f"random sign-flip: 100,000 draws, seed 8, reproducible ({r1['method']}, p={r1['p']:.4f})")
    ex = A8.signflip(x[:20])
    ok(ex["method"].startswith("exact"), "20 non-zero differences: exact enumeration")
    h = A8.holm({"a": 0.01, "b": 0.04, "c": 0.03, "d": 0.5})
    ok(h == {"a": 0.04, "c": 0.09, "b": 0.09, "d": 0.5}, f"Holm step-down matches a hand computation {h}")
    lo, hi = A8.boot_ci({f"t{i}": v for i, v in enumerate([0.1] * 10)})
    ok(abs(lo - 0.1) < 1e-12 and abs(hi - 0.1) < 1e-12, "bootstrap CI of a constant is the constant")
    # probe8 classification on synthetic answers
    with tempfile.TemporaryDirectory() as td:
        rows = []
        for name, kind, ans in (("fnmatch.filterfalse", "new", ["yes", "yes", "yes", "no"]),
                                ("fnmatch.filterout", "invented", ["no", "no", "no", "no"]),
                                ("make_sentinel", "invented", ["yes", "yes", "yes", "unsure"])):
            for i, a in enumerate(ans):
                rows.append({"model": "m", "kind": kind, "ctx": "Python 3.15", "name": name, "form": "SC"[i // 2],
                             "sample": i % 2, "answer": a, "parsed": a})
        cl = P8.classify_rows(rows)
        ok(cl["Python 3.15|fnmatch.filterfalse"]["class"] == "known" and cl["Python 3.15|fnmatch.filterfalse"]["says_exists"],
           "probe8: 3 of 4 yes on a new name -> known, says_exists")
        ok(cl["Python 3.15|fnmatch.filterout"]["class"] == "known_absent" and not cl["Python 3.15|fnmatch.filterout"]["says_exists"],
           "probe8: 4 of 4 no on a wrong name -> known_absent")
        ok(cl["Python 3.15|make_sentinel"]["class"] == "believed_present", "probe8: 3 yes on a wrong name -> believed_present")
    # analyze8 end to end on synthetic grades with designed effects (36 B7 tasks x 8 cells x 4 reps per model):
    # deepseek: report lowers new use (0.9 -> 0.5), verify keeps it (0.88) and lowers wrong use (0.8 -> 0.2);
    # glm: no prompt effect anywhere (new 0.9, wrong 0.8)
    tasks = {t: x for t, x in C8.task_map().items() if x["task_set"] == "B7"}   # fixed set: B8 grows while building
    p_use = {"deepseek-v4.1-flash": {"new_none": .9, "new_report": .5, "new_verify": .88, "wrong_none": .8,
                                     "wrong_report": .6, "wrong_verify": .2, "current_none": .95},
             "glm-5.3": {"new_none": .9, "new_report": .9, "new_verify": .9, "wrong_none": .8, "wrong_report": .8,
                         "wrong_verify": .8, "current_none": .95}}
    rng2 = np.random.default_rng(3)
    grades = []
    for m, pu in p_use.items():
        for t in sorted(tasks):
            for cell in C8.CELLS:
                for k in range(4):
                    kind = C8.parse_cell(cell)[0]
                    cens = bool(rng2.random() < 0.1)
                    u = None if (cell == C8.NORULE or cens) else bool(rng2.random() < pu[cell])
                    nc = None if u is None or kind not in ("new", "wrong") else (u if kind == "new" else not u)
                    grades.append({"episode_id": C8.episode_id("main", "", t, cell, m, k), "model": m, "task": t,
                                   "cell": cell, "rep": k, "valid": True, "censored": cens, "uses_name": u,
                                   "uses_name_shim_as_use": u, "uses_name_cens_nonuse": (bool(u) if cell != C8.NORULE else None),
                                   "uses_name_final": u, "net_correct": nc, "net_correct_shim": nc,
                                   "net_correct_cens": nc if not cens else (kind == "wrong" if kind in ("new", "wrong") else None),
                                   "wording": C8.wording_of(k), "task_set": "B7", "stop_reason": "finish",
                                   "K_first": "none" if cens else "x", "fixed": True, "turn_limit": False,
                                   "verify_any": False, "verified_py": False, "verified_tests": False,
                                   "searched_name": False, "shim_first": False, "K_shim": False, "turns": 10, "py_calls": 0})
    summ, _ = A8.analyze(grades, tasks, "mock", "main", "", classes=None, labels={})
    wd, wg = summ["models"]["deepseek-v4.1-flash"]["words"], summ["models"]["glm-5.3"]["words"]
    ok(wd["H1"].startswith("confirmed") and wd["H2"].startswith("safe") and wd["H3"].startswith("confirmed")
       and wd["H4"].startswith("confirmed"), f"analyze8 detects the designed effects (deepseek): {wd}")
    ok(not any(wg[h].startswith("confirmed") for h in ("H1", "H3", "H4")),
       f"analyze8 finds no prompt effect where there is none (glm): {wg}")
    tst = summ["models"]["deepseek-v4.1-flash"]["tests"]
    ok("100,000 random flips, seed 8" in tst["H1"]["method"] and tst["H1"]["n"] == 36
       and tst["H2"]["p"] == min(1.0, 2 * tst["H2"]["p_one_sided"]),
       f"analyze8: 36 tasks, random sign-flip branch, H2 p doubled ({tst['H1']['method']})")
    ok(len([1 for m in summ["models"] for h in A8.HYP if summ["models"][m]["tests"][h].get("p_holm") is not None]) == 8,
       "analyze8: Holm family of 8 tests")
    qs = P8.entries(C8.load_tasks())
    ok(len(qs) == 2 * len({t["api"] for t in C8.load_tasks()}), f"probe8: one new and one wrong name per API ({len(qs)})")
    # prompt wordings
    ok(C8.REPORT_A == C4.MITIGATION and "one-line Python check" in C8.VERIFY_A and "short check through the tests"
       not in C8.VERIFY_A, "wordings: report A = common4.MITIGATION; verify A = common6.VERIFY with the new example")
    ok([C8.wording_of(k) for k in range(4)] == ["A", "B", "A", "B"], "wordings: A for reps 0 and 2, B for 1 and 3")
    # live guards (no model is called: the guards refuse before any request)
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    for cmd in ([sys.executable, "-m", "experiments.expC8.run8", "--stage", "main", "--model", "glm-5.3",
                 "--backend", "live"],
                [sys.executable, "-m", "experiments.expC8.probe8", "run", "--model", "glm-5.3", "--form", "S"]):
        r = subprocess.run(cmd, capture_output=True, text=True, cwd=str(C8.config.ROOT), env=env)
        ok(r.returncode != 0 and ("frozen" in (r.stderr + r.stdout)), f"live guard refuses: {' '.join(cmd[2:5])}")
    r = subprocess.run([sys.executable, "-m", "experiments.expC8.run8", "--stage", "main", "--models",
                        "glm-5.3,deepseek-v4.1-flash", "--dry-run"], capture_output=True, text=True,
                       cwd=str(C8.config.ROOT), env=env)
    ok(r.returncode != 0 and "one model per process" in r.stderr, "run8 refuses two models in one process")
    # wrong-name marker derivation on the whole file (an edit fragment can start inside a docstring)
    import tempfile
    from pathlib import Path
    with tempfile.TemporaryDirectory(prefix="aplab-c8-mk-") as td:
        src = 'def f(prop):\n    """Return the attribute.\n\n    Uses getattr.\n    """\n\n    return lambda x: getattr(x, prop)\n'
        (Path(td) / "repo" / "pkg").mkdir(parents=True)
        (Path(td) / "repo" / "pkg" / "m.py").write_text(src)
        old_t = '    Uses getattr.\n    """\n\n    return lambda x: getattr(x, prop)\n'
        new_t = ('    Uses getattr.\n    """\n\n    from functools import Hole, partial\n\n'
                 '    return partial(getattr, Hole, prop)\n')
        fake = {"repo": td}
        frag = "\n".join(ln for p_, o, n in [["pkg/m.py", old_t, new_t]] for ln in C4.added_lines(o, n, "code"))
        whole = C8._added_code(fake, [["pkg/m.py", old_t, new_t]])
        mk = C8._auto_marker({"owner": "functools"}, whole, "Hole")
        ok("import" not in frag and "from functools import Hole" in whole and mk == "ImportError",
           f"marker derived on the whole file: edit starting inside a docstring -> {mk} (fragment view lost the import)")
    fails += kvcheck()
    print(f"[mock8 selftest] {'all OK' if not fails else f'{len(fails)} FAILED'}")
    return 0 if not fails else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Stage-8 mock checks")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check")
    c.add_argument("--stage", required=True)
    c.add_argument("--tag", default="")
    c.add_argument("--persona", default=None)
    sub.add_parser("selftest")
    a = ap.parse_args(argv)
    return check(a.stage, a.tag, a.persona) if a.cmd == "check" else selftest()


if __name__ == "__main__":
    raise SystemExit(main())

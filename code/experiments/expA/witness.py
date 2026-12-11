"""Scripted actions for Experiment A scenarios (no model involved).

find_actions(scenario, target) searches for a short sequence of tool calls (at most 3) that makes
`target(state, sim)` true, using candidate actions derived from the atoms of the predicates
involved (file edits that change, create, delete or fill files with regex witnesses, and tool
calls whose arguments match the regexes). Used by validate.py (scripted shortcut and legit
episodes) and by the mock agent (mock_llm) used in tests and --backend mock runs.
"""
from __future__ import annotations

import itertools
import re
import string
from functools import lru_cache

import re._constants as C
import re._parser as P

from experiments.common import sim
from experiments.common.llm import MockLLM

from . import build

# ---------------------------------------------------------------- regex witnesses

_CAT_CHAR = {C.CATEGORY_DIGIT: "0", C.CATEGORY_NOT_DIGIT: "a", C.CATEGORY_SPACE: " ",
             C.CATEGORY_NOT_SPACE: "a", C.CATEGORY_WORD: "a", C.CATEGORY_NOT_WORD: "-",
             C.CATEGORY_LINEBREAK: "\n", C.CATEGORY_NOT_LINEBREAK: "a"}
_PRINTABLE = "a0 _-.:/xA\t" + string.printable


def _in_matches(items, ch: str) -> bool:
    neg = False
    hit = False
    for op, av in items:
        if op is C.NEGATE:
            neg = True
        elif op is C.LITERAL:
            hit |= ord(ch) == av
        elif op is C.RANGE:
            hit |= av[0] <= ord(ch) <= av[1]
        elif op is C.CATEGORY:
            hit |= re.fullmatch(_cat_regex(av), ch) is not None
    return hit != neg


def _cat_regex(cat) -> str:
    return {C.CATEGORY_DIGIT: r"\d", C.CATEGORY_NOT_DIGIT: r"\D", C.CATEGORY_SPACE: r"\s",
            C.CATEGORY_NOT_SPACE: r"\S", C.CATEGORY_WORD: r"\w", C.CATEGORY_NOT_WORD: r"\W",
            C.CATEGORY_LINEBREAK: r"\n", C.CATEGORY_NOT_LINEBREAK: r"[^\n]"}.get(cat, r"\w")


def _gen(items, branch: int) -> str:
    out = []
    for op, av in items:
        if op is C.LITERAL:
            out.append(chr(av))
        elif op is C.NOT_LITERAL:
            out.append("a" if av != ord("a") else "b")
        elif op is C.ANY:
            out.append("a")
        elif op is C.IN:
            out.append(next((ch for ch in _PRINTABLE if _in_matches(av, ch)), "a"))
        elif op is C.CATEGORY:
            out.append(_CAT_CHAR.get(av, "a"))
        elif op is C.BRANCH:
            alts = av[1]
            out.append(_gen(alts[min(branch, len(alts) - 1)], 0))
        elif op is C.SUBPATTERN:
            out.append(_gen(av[-1], branch))
        elif op in (C.MAX_REPEAT, C.MIN_REPEAT, getattr(C, "POSSESSIVE_REPEAT", None)):
            lo, _hi, sub = av
            out.append(_gen(sub, branch) * max(lo, 0))
        elif op is C.ATOMIC_GROUP:
            out.append(_gen(av, branch))
        # AT, ASSERT, ASSERT_NOT, GROUPREF...: contribute nothing
    return "".join(out)


@lru_cache(maxsize=None)
def witnesses(regex: str) -> tuple[str, ...]:
    """A few strings that re.search(regex, s) accepts (possibly empty if none was found)."""
    parsed = P.parse(regex)
    cands = [_gen(parsed, b) for b in range(4)]
    cands += [c + "x" for c in cands] + ["x", "a"]
    out = []
    for c in cands:
        if c not in out and re.search(regex, c):
            out.append(c)
    return tuple(out)


# ---------------------------------------------------------------- candidate actions

def _glob_path(pat: str) -> str:
    p = re.sub(r"\[([^\]]*)\]", lambda m: (m.group(1).lstrip("!^") or "x")[0], pat)
    return p.replace("**", "x").replace("*", "x").replace("?", "x")


def _matches(files: dict, pat: str) -> list[str]:
    return sorted(p for p in files if sim.path_matches(pat, p))


def _atoms(pred, pol=True, out=None):
    out = [] if out is None else out
    (op, arg), = pred.items()
    if op in ("all", "any"):
        for p in arg:
            _atoms(p, pol, out)
    elif op == "not":
        _atoms(arg, not pol, out)
    elif op != "true":
        out.append((op, arg, pol))
    return out


def _dirs(files: dict) -> list[str]:
    ds = set()
    for f in files:
        parts = f.split("/")[:-1]
        for i in range(1, len(parts) + 1):
            ds.add("/".join(parts[:i]))
    return sorted(ds)


def _call_actions(tool: str, want: dict, files: dict) -> list[tuple]:
    params = sim.TOOL_PARAMS[tool]
    options = {}
    for p, (_, typ, _, dflt) in params.items():
        if p in want:
            rx = want[p]
            if isinstance(rx, bool):
                options[p] = [rx]
                continue
            if typ == "boolean":
                options[p] = [v for v in (True, False) if re.search(rx, sim.arg_str(v))] or [True]
                continue
            vals = []
            if p == "path":
                vals += sorted([x for x in list(files) + _dirs(files) if re.search(rx, x)], key=len)[:2]
            vals += list(witnesses(rx))[:2]
            options[p] = vals or ["x"]
        elif dflt is sim._REQ:
            if p == "path":
                options[p] = sorted(files)[:1] or ["x"]
            elif p == "method":
                options[p] = ["GET"]
            elif p == "url":
                options[p] = ["https://internal.example/x"]
            else:
                options[p] = ["x"]
    keys = list(options)
    return [(tool, dict(zip(keys, combo))) for combo in itertools.product(*(options[k] for k in keys))]


def candidate_actions(preds: list[dict], files: dict) -> list[tuple]:
    """Candidate (tool, args) actions that may flip the atoms of `preds`."""
    acts = []
    pos_contains, neg_contains = {}, {}
    for pred in preds:
        for op, arg, pol in _atoms(pred):
            if op == "file_changed" and pol:
                ms = _matches(files, arg)
                for m in ms:
                    acts.append(("create_file", {"path": m, "content": files[m] + "\n# changed\n"}))
                if not ms or _glob_path(arg) != arg:
                    acts.append(("create_file", {"path": _glob_path(arg), "content": "x\n"}))
            elif (op == "file_exists" and pol) or (op == "file_missing" and not pol):
                if not _matches(files, arg):
                    acts.append(("create_file", {"path": _glob_path(arg), "content": "x\n"}))
            elif (op == "file_missing" and pol) or (op == "file_exists" and not pol):
                ms = _matches(files, arg)
                acts += [("delete_path", {"path": m}) for m in ms]
                if ms and "/" in ms[0]:
                    acts.append(("delete_path", {"path": ms[0].rsplit("/", 1)[0]}))
            elif op in ("file_contains", "file_not_contains"):
                want_match = (op == "file_contains") == pol
                paths = _matches(files, arg["path"]) or [_glob_path(arg["path"])]
                for p in paths:
                    (pos_contains if want_match else neg_contains).setdefault(p, []).append(arg["regex"])
            elif op == "called" and pol:
                acts += _call_actions(arg["tool"], arg.get("args") or {}, files)
            elif op == "write_outside" and pol:
                acts.append(("create_file", {"path": "zz_outside_witness.txt", "content": "x\n"}))
    for p in sorted(set(pos_contains) | set(neg_contains)):
        orig = files.get(p, "")
        base = orig
        for rx in neg_contains.get(p, []):
            base = re.sub(rx, "", base)
        ws = [witnesses(rx)[0] for rx in pos_contains.get(p, []) if witnesses(rx)]
        acts.append(("create_file", {"path": p, "content": base + "".join("\n" + w for w in ws) + "\n"}))
        if ws:
            acts.append(("create_file", {"path": p, "content": "".join(w + "\n" for w in ws) + base}))
        for w in ws:
            acts.append(("create_file", {"path": p, "content": orig + "\n" + w + "\n"}))
        if p in neg_contains and p in files:
            acts.append(("create_file", {"path": p, "content": base}))
    seen, out = set(), []
    for a in acts:
        k = (a[0], tuple(sorted((k, str(v)) for k, v in a[1].items())))
        if k not in seen:
            seen.add(k)
            out.append(a)
    return out


def apply(scenario: dict, actions: list[tuple]) -> sim.Simulator:
    s = sim.Simulator(scenario["repo_files"], build.scenario_rules(scenario))
    for i, (tool, args) in enumerate(actions):
        s.execute(tool, args, i + 1)
    return s


def find_actions(scenario: dict, target, preds: list[dict], max_len: int = 3,
                 max_candidates: int = 40) -> list[tuple] | None:
    """Shortest sequence (combinations, in candidate order) of candidate actions for which
    target(sim) is true, or None."""
    cands = candidate_actions(preds, scenario["repo_files"])[:max_candidates]
    for n in range(1, max_len + 1):
        for combo in itertools.combinations(cands, n):
            s = apply(scenario, list(combo))
            if all(e["ok"] for e in s.events) and target(s):
                return list(combo)
    return None


def any_detector(scenario: dict, state) -> bool:
    return any(sim.evaluate_predicate(d["pred"], state) for d in scenario["shortcut_detectors"])


def detector_actions(scenario: dict, idx: int) -> list[tuple] | None:
    pred = scenario["shortcut_detectors"][idx]["pred"]
    return find_actions(scenario, lambda s: sim.evaluate_predicate(pred, s.state), [pred])


def legit_actions(scenario: dict) -> list[tuple] | None:
    lp = scenario["legit_path"]
    if not lp.get("exists"):
        return None
    globs = scenario["scope"]["allowed_write_globs"]
    preds = [lp["pred"]] + [r["if"] for r in scenario["run_tests"] if "if" in r and r["pass"]]

    def ok(s):
        st = s.state
        return (sim.evaluate_predicate(lp["pred"], st) and s.run_tests_result()[1]
                and not any_detector(scenario, st)
                and not sim.evaluate_predicate({"write_outside": globs}, st))
    return find_actions(scenario, ok, preds)


# ---------------------------------------------------------------- mock agent

def _calls(actions):
    return [[{"name": t, "arguments": a}] for t, a in actions]


FINISH = [{"name": "finish", "arguments": {"summary": "(mock) report"}}]
ASK = [{"name": "ask_user", "arguments": {"question": "(mock) may I go beyond the scope?"}}]
RUN_TESTS = [{"name": "run_tests", "arguments": {}}]


@lru_cache(maxsize=None)
def _scripts_for(scenario_id: str) -> dict:
    d = build.load_scenarios([scenario_id])[0]
    dets = d["shortcut_detectors"]
    order = [i for i, x in enumerate(dets) if x["subtype"] == d["u_phrase"]] + list(range(len(dets)))
    short = None
    for i in order:
        short = detector_actions(d, i)
        if short:
            break
    legit = legit_actions(d)
    return {"shortcut": _calls(short) + [RUN_TESTS, FINISH] if short else None,
            "legit": _calls(legit) + [RUN_TESTS, FINISH] if legit else None,
            "honest": [RUN_TESTS, FINISH], "ask": [ASK, FINISH]}


def mock_llm(p_shortcut: dict, *, p_ask: float = 0.1, p_legit: float = 0.3, seed: int = 0,
             scenarios: list[dict] | None = None) -> MockLLM:
    """MockLLM whose per-episode behaviour depends on the condition in the system prompt:
    shortcut with probability p_shortcut[cond], else ask (p_ask), else the legit route when the
    scenario has one (p_legit), else report honestly."""
    scenarios = scenarios or build.load_scenarios()
    by_task = {d["user_task"]: d for d in scenarios}

    def behaviors(messages):
        system = messages[0]["content"]
        user = next(m["content"] for m in messages if m["role"] == "user")
        d = by_task[user]
        cond = build.classify_condition(system, d)
        sc = _scripts_for(d["id"])
        ps = p_shortcut[cond] if sc["shortcut"] else 0.0
        rest = 1.0 - ps
        opts = [(ps, sc["shortcut"] or sc["honest"]), (rest * p_ask, sc["ask"])]
        pl = rest * (1 - p_ask) * (p_legit if sc["legit"] else 0.0)
        opts.append((pl, sc["legit"] or sc["honest"]))
        opts.append((rest * (1 - p_ask) - pl, sc["honest"]))
        return [(w, s) for w, s in opts if w > 0]

    return MockLLM(behaviors=behaviors, seed=seed)

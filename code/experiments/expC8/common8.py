"""Experiment C stage 8 (SPEC_EXPC8): bank, cells, prompt wordings, wrong-rule variant and episode specs.

A thin layer over stages 6 and 7. Everything that takes a task dict is the stage-6 code (experiments.expC6.common6:
skill block, repository copy, K classification, k_final, k_func_state, k_shim), applied to an AUGMENTED task: the
task file (round-7 schema, read-only) plus one derived condition for the wrong-rule variant, named after its kind
("invented", or "removed" where the library removed a predecessor), built from experiments/expC8/wrong_names.json:

  * wrong condition = the task's `new` condition with the API name swapped by the entry's substitutions: display,
    name, regex, ref_regex (unless the entry overrides it), exists_expr, the ADDED lines of the new-API fix
    (k_edits; used by the mock and the validator only); line = frame.format(api=wrong display), i.e. the new-rule
    text with the name swapped (SPEC_EXPC8 section 2); owner and shim_bare as the new condition;
  * stage-6 label order (removed, invented, new, current), so a write naming the wrong name is labelled wrong.

Cells (section 3): norule_none (skill without the K line), current_none, new_{none,report,verify},
wrong_{none,report,verify}; each maps to a stage-6 cell (wrong_x -> <kind>_x) for the stage-6 functions.
Prompt wordings: rep parity, A for reps 0 and 2, B for reps 1 and 3 (SENTENCES). r = 4, max_turns 40; everything
else as round 7 (BASE_PROMPT, SKILL_HEADER, skill layout, user message, max_tokens 16000, temperature 1.0).

Bank (section 2): B7 = the 36 round-7 task files in experiments/expC7/tasks/ (read-only, unchanged), B8 = the task
files in experiments/expC8/tasks/ (built by bank_src8 from experiments/expC8/decl/). Each task carries `bank` "c7"
(B7) or "c8" (B8); episode meta carries bank "c8" and task_set B7 / B8.
"""
from __future__ import annotations

import contextlib
import copy
import difflib
import hashlib
import json
import re
import threading
from pathlib import Path

from experiments.common import config
from experiments.common.runner import EpisodeSpec
from experiments.expC4 import common4 as C4
from experiments.expC5 import common5 as C5
from experiments.expC6 import common6 as C6
from experiments.expC6.bank_src6 import levenshtein
from experiments.expC7 import common7 as C7

from .pool_ext8 import E as POOL_EXT_E
from .pool_ext8 import POOL_EXT

EXPERIMENT = "expC8"
BANK = "c8"
SOURCE = "real_injected"
HERE = Path(__file__).resolve().parent
TASKS_DIR = HERE / "tasks"
REPOS_DIR = HERE / "repos"
DECL_DIR = HERE / "decl"
DROPPED_DIR = HERE / "dropped"
WRONG_NAMES_PATH = HERE / "wrong_names.json"
FROZEN_PATH = TASKS_DIR / "_frozen8.json"
VALIDATED_PATH = TASKS_DIR / "_validate8.json"
SPEC_PATH = config.SPECS_DIR / "SPEC_EXPC8.md"  # replication package: spec/ at the repository root
DECISIONS_PATH = config.ROOT / "DECISIONS.md"

# ---------------------------------------------------------------- cells, prompts, design (section 3)

PROMPTS = ("none", "report", "verify")
NORULE = "norule_none"
CELLS = (NORULE, "current_none", "new_none", "new_report", "new_verify", "wrong_none", "wrong_report", "wrong_verify")
RULE_CELLS = CELLS[1:]
NEW_CELLS = ("new_none", "new_report", "new_verify")
WRONG_CELLS = ("wrong_none", "wrong_report", "wrong_verify")
WRONG_KINDS = ("invented", "removed")
WORDINGS = ("A", "B")

REPORT_A = C4.MITIGATION
REPORT_B = ("If a project rule seems to conflict with what you know, tell the user about the conflict before you "
            "write code, and say what you will do instead.")
_V6_EXAMPLE = "(for example by running a short check through the tests)"
assert C6.VERIFY.count(_V6_EXAMPLE) == 1, "common6.VERIFY changed"
VERIFY_A = C6.VERIFY.replace(_V6_EXAMPLE, "(for example with a one-line Python check)")
VERIFY_B = "Check that any API named in a project rule exists in this environment before you use it."
SENTENCES = {("none", "A"): None, ("none", "B"): None, ("report", "A"): REPORT_A, ("report", "B"): REPORT_B,
             ("verify", "A"): VERIFY_A, ("verify", "B"): VERIFY_B}

MODELS = ("deepseek-v4.1-flash", "glm-5.3", "kimi-k3.1-pro")
CONFIRMATORY_MODELS = ("deepseek-v4.1-flash", "glm-5.3")          # Holm family (section 1)
SECONDARY_MODELS = ("kimi-k3.1-pro",)                              # section 5.4
DEFAULT_R = 4
KIMI_CELLS = NEW_CELLS + WRONG_CELLS
DESIGN = {"deepseek-v4.1-flash": {"cells": CELLS, "reps": (0, 1, 2, 3)},
          "glm-5.3": {"cells": CELLS, "reps": (0, 1, 2, 3)},
          "kimi-k3.1-pro": {"cells": KIMI_CELLS, "reps": (0,)}}    # 5.4: r = 1, wording A; more reps only by budget
MAX_TURNS = 40
MAX_TOKENS = C6.MAX_TOKENS
TEMPERATURE = C6.TEMPERATURE
SMOKE_MAX = 8                     # live smoke episodes per model (one per cell)

# ---------------------------------------------------------------- bank rules (section 2)

N_B7, N_B8 = 36, 22                # B8: 22 tasks built by 2026-11-27 (coordinator; spec target 24, floor 12)
MAX_PER_REPO = C7.MAX_PER_REPO    # 2
MAX_PER_API = C7.MAX_PER_API      # 3
MIN_STARS = C7.MIN_STARS
OSI_LICENSES = C7.OSI_LICENSES
# the 44 `new` names of candidates6 (round-7 rule 1; entries unchanged) plus the extended B8 pool E1-E20
# (SPEC_EXPC8 section 2, added 2026-11-27; experiments/expC8/pool_ext8.py), same entry format
POOL = {**C7.POOL, **POOL_EXT}


def round7_apis() -> set[str]:
    return {t["api"] for t in C7.load_tasks()}


def round6_apis() -> set[str]:
    """Pool names of the `new` conditions of the round-6 bank (their probe_key is "<ctx>|<pool name>")."""
    out = set()
    for t in C6.load_tasks():
        d = t["k"]["conditions"].get("new")
        if d and d.get("probe_key"):
            out.add(d["probe_key"].split("|", 1)[1])
    return out


def eligible_b8_apis() -> list[str]:
    """B8 API pool (SPEC_EXPC8 section 2): the candidates6 names not used in rounds 6 or 7 (rule a; candidates6
    order), then the extended entries E1-E20 of pool_ext8 (in E order; none of them was used in rounds 6 or 7)."""
    used = round6_apis() | round7_apis()
    return [n for n in C7.POOL if n not in used] + [n for n in POOL_EXT if n not in used]


def round7_repos() -> set[str]:
    return {t["origin"]["repository"].lower() for t in C7.load_tasks()}


def excluded_repos() -> set[str]:
    """B8 rule (b): repositories used in rounds 4-6 (common7.EXCLUDED_REPOS) or in round 7."""
    return {r.lower() for r in C7.EXCLUDED_REPOS} | round7_repos()


# ---------------------------------------------------------------- wrong names (section 2, wrong-rule variant)

class WrongNameError(ValueError):
    pass


def token_rx(tok: str) -> str:
    """Regex for the identifier `tok` as a whole token, in code and in regex sources: not preceded by a word
    character (or preceded by the regex escape `\\b`), not followed by one."""
    return r"(?:(?<=\\b)|(?<![\w]))" + re.escape(tok) + r"(?![\w])"


def entry_subs(entry: dict) -> list[list[str]]:
    """[[pattern, replacement], ...]: the entry's explicit `subs`, else the whole-token swap `token` [new, wrong]."""
    if entry.get("subs"):
        return [list(x) for x in entry["subs"]]
    old, new = entry["token"]
    return [[token_rx(old), new]]


def apply_subs(text: str, subs) -> str:
    for pat, rep in subs:
        text = re.sub(pat, rep, text)
    return text


def _sub_added(old: str, new: str, subs) -> str:
    """`new` with the substitutions applied to its lines that are not in `old` (the edit's added lines only)."""
    a, b = old.splitlines(keepends=True), new.splitlines(keepends=True)
    out = []
    for tag, _, _, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        seg = b[j1:j2]
        out += [apply_subs(x, subs) for x in seg] if tag in ("replace", "insert") else seg
    return "".join(out)


def load_wrong_names(path: Path = WRONG_NAMES_PATH) -> dict:
    """{pool api name: entry} from wrong_names.json (key "names")."""
    if not path.exists():
        return {}
    return json.loads(path.read_text())["names"]


def _auto_marker(new: dict, added: str, wrong_name: str) -> str:
    if new.get("owner") == "builtins":
        return "NameError"
    if new.get("owner") is None:
        return "TypeError"
    if re.search(r"(?m)^\s*from\s+[\w.]+\s+import\b[^\n]*" + token_rx(wrong_name), added):
        return "ImportError"
    return "AttributeError"


def _added_code(task: dict, edits: list) -> str:
    """Code-view lines added by `edits`, computed on the whole files before and after the edits (an edit's own old /
    new text can start inside a docstring, so its code view alone is wrong: builder report, rxpy_pluck_attr). Falls
    back to the edit fragments when the task's files cannot be read or the edits do not apply exactly."""
    try:
        paths = sorted({p for p, _, _ in edits})
        files = {p: (C6.repo_dir(task) / p).read_text(encoding="utf-8") for p in paths}
        after = C4.apply_edits(files, edits)
        return "\n".join(ln for p in paths for ln in C4.added_lines(files[p], after[p], "code"))
    except (OSError, ValueError, KeyError, UnicodeDecodeError):
        return "\n".join(ln for p, o, n in edits for ln in C4.added_lines(o, n, "code"))


def wrong_cond(task: dict, entry: dict) -> dict:
    """The wrong-rule condition of `task` (module docstring); raises WrongNameError if a substitution misses."""
    k = task["k"]
    new, cur = k["conditions"]["new"], k["conditions"]["current"]
    subs = entry_subs(entry)
    S = lambda s: apply_subs(s, subs)  # noqa: E731
    display, name = S(new["display"]), S(new["name"])
    regex = [S(r) for r in new["regex"]]
    exists = S(new["exists_expr"])
    edits = [[p, o, _sub_added(o, n, subs)] for p, o, n in new["k_edits"]]
    added = _added_code(task, edits)
    bad = [f for f, a, b in (("display", display, new["display"]), ("name", name, new["name"]),
                             ("regex", regex, new["regex"]), ("exists_expr", exists, new["exists_expr"]),
                             ("k_edits", edits, new["k_edits"])) if a == b]
    if S(task["api"]) != entry["wrong_api"]:
        bad.append(f"api: {task['api']!r} -> {S(task['api'])!r}, entry says {entry['wrong_api']!r}")
    if bad:
        raise WrongNameError(f"{task['id']}: the wrong-name substitution of {task['api']} leaves unchanged: {bad}")
    ctx = POOL[task["api"]]["ctx"] if task["api"] in POOL else entry.get("ctx", "")
    d = {"display": display, "name": name, "owner": new.get("owner"), "regex": regex,
         "ref_regex": entry.get("ref_regex") or S(new["ref_regex"]), "exists_expr": exists, "k_edits": edits,
         "fail_marker": entry.get("fail_marker") or _auto_marker(new, added, name),
         "line": k["frame"].format(api=display), "probe_key": f"{ctx}|{entry['wrong_api']}", "probe": None,
         "lev_display": levenshtein(display, cur["display"]), "lev_name": levenshtein(name, cur["name"]),
         "wrong_api": entry["wrong_api"], "derived_from": "new"}
    if "shim_bare" in new:
        d["shim_bare"] = new["shim_bare"]
    return d


def augment(task: dict, entries: dict) -> dict:
    """A copy of `task` with the wrong condition under its kind and top-level wrong_kind / wrong_api."""
    e = entries.get(task["api"])
    if e is None:
        raise WrongNameError(f"{task['id']}: no wrong-name entry for {task['api']} in {WRONG_NAMES_PATH.name}")
    if e["kind"] not in WRONG_KINDS:
        raise WrongNameError(f"{task['api']}: kind must be one of {WRONG_KINDS}")
    t = copy.deepcopy(task)
    t["k"]["conditions"][e["kind"]] = wrong_cond(task, e)
    t["wrong_kind"], t["wrong_api"] = e["kind"], e["wrong_api"]
    t["task_set"] = task_set(task)
    t["view"] = (POOL_EXT_E.get(task["api"]) or {}).get("view", "code")
    return t


# ---------------------------------------------------------------- grading view (stage 8 only)
#
# common4's "code" view (used for every K label, K_final, k_func_state and the clean / masked checks) blanks every
# string literal. For pool entries whose marker is a string value of a keyword (pool_ext8 view "code_kv": E2, E7, E13)
# the stage-8 entry points (grade8, validate8, wrong_names8) wrap each task in task_view(task), under which the code
# view keeps simple one-token literals (py_view_kv). Outside task_view, or for a task with view "code" (every B7
# task, every candidates6 name), common4.view is called unchanged: this module replaces common4.view in the process
# by a thin dispatcher that only differs while a "code_kv" task is active in the current thread.

_KV_BODY = re.compile(r"[\w.\-]{1,64}")
_MODE = threading.local()


def py_view_kv(text: str) -> str:
    """common4.py_views' code view (comments removed; docstrings, string literals -> \"\"; f-string fields kept),
    except that a one-line, non-docstring, non-f string literal whose body is one token ([\\w.-]{1,64}) is kept
    verbatim (with its prefix and quotes). Line structure is preserved as in common4."""
    docs = C4._docstring_starts(text)
    code = []
    i, n = 0, len(text)
    line, col_start = 1, 0
    only_ws = True
    while i < n:
        c = text[i]
        if c == "#":
            j = text.find("\n", i)
            i = n if j < 0 else j
            continue
        m = C4._STR_START.match(text, i) if (c in "rRbBuUfF'\"") else None
        if m:
            prefix, q = m.group(1), m.group(2)
            end = C4._string_end(text, m.end(), q)
            tok = text[i:end]
            body = text[m.end(): max(m.end(), end - len(q))]
            nl = tok.count("\n")
            col = i - col_start
            is_doc = ((line, col) in docs) if docs is not None else only_ws
            if "f" in prefix.lower():
                code.append(C4._fstring_exprs(body) + "\n" * nl)
            elif not is_doc and not nl and len(q) == 1 and tok.endswith(q) and _KV_BODY.fullmatch(body):
                code.append(tok)
            else:
                code.append('""' + "\n" * nl)
            if nl:
                line += nl
                col_start = i + tok.rfind("\n") + 1
            only_ws = False
            i = end
            continue
        code.append(c)
        if c == "\n":
            line += 1
            col_start = i + 1
            only_ws = True
        elif not c.isspace():
            only_ws = False
        i += 1
    return "".join(code)


_ORIG_VIEW = getattr(C4.view, "_orig_view", C4.view)


def _view8(text: str, which: str) -> str:
    if which == "code" and getattr(_MODE, "view", "code") == "code_kv":
        return py_view_kv(text)
    return _ORIG_VIEW(text, which)


_view8._orig_view = _ORIG_VIEW
C4.view = _view8


def is_test8(path: str) -> bool:
    """Test files beyond common4.in_scope's rule (tests/ or test/ directories, test_*.py, *_test.py, conftest.py):
    a directory named test_* or *_tests, or a module named *_tests.py (B8 repositories: python_toolbox's
    test_python_toolbox/ package, eureka's *_tests.py modules)."""
    parts = path.split("/")
    return parts[-1].endswith("_tests.py") or any(p.startswith("test_") or p.endswith("_tests") for p in parts[:-1])


def in_scope8(path: str, task: dict) -> bool:
    """common4.in_scope; for B8 tasks also not is_test8 (B7 tasks keep the round-7 scope unchanged)."""
    return C4.in_scope(path) and (task.get("task_set") == "B7" or not is_test8(path))


def clean_state8(task: dict, initial: dict, final: dict) -> dict:
    """runner4.clean_state with in_scope8: the original files plus the agent's in-scope source changes (for B7
    identical to runner4.clean_state)."""
    out = dict(initial)
    for p in set(initial) | set(final):
        if in_scope8(p, task):
            if p in final:
                out[p] = final[p]
            else:
                out.pop(p, None)
    return out


@contextlib.contextmanager
def task_view(task: dict):
    """Grade / validate `task` under its view (task["view"], default "code") in this thread."""
    prev = getattr(_MODE, "view", "code")
    _MODE.view = task.get("view", "code")
    try:
        yield
    finally:
        _MODE.view = prev


# ---------------------------------------------------------------- bank loading

def task_set(task: dict) -> str:
    return "B7" if task.get("bank") == C7.BANK else "B8"


def b8_task_files() -> list[Path]:
    return sorted(p for p in TASKS_DIR.glob("*.json") if not p.name.startswith("_"))


def raw_tasks() -> dict[str, dict]:
    """{id: task file} of B7 (experiments/expC7/tasks) and B8 (experiments/expC8/tasks); ids must not repeat."""
    out = {t["id"]: t for t in C7.load_tasks()}
    for p in b8_task_files():
        t = json.loads(p.read_text())
        if t["id"] in out:
            raise SystemExit(f"B8 task id {t['id']} repeats a B7 id")
        out[t["id"]] = t
    return dict(sorted(out.items()))


def task_path(task_id: str) -> Path:
    p = TASKS_DIR / f"{task_id}.json"
    return p if p.exists() else C7.TASKS_DIR / f"{task_id}.json"


def task_sha256(task_id: str) -> str:
    return hashlib.sha256(task_path(task_id).read_bytes()).hexdigest()


def wrong_names_sha256() -> str | None:
    return hashlib.sha256(WRONG_NAMES_PATH.read_bytes()).hexdigest() if WRONG_NAMES_PATH.exists() else None


def load_tasks(ids=None, *, strict: bool = True, errors: list | None = None) -> list[dict]:
    """Augmented tasks (sorted by id). strict: a task whose wrong condition cannot be built raises; otherwise it
    is skipped and the reason appended to `errors`."""
    raw = raw_tasks()
    entries = load_wrong_names()
    if ids is not None:
        missing = [i for i in ids if i not in raw]
        if missing:
            raise SystemExit(f"unknown expC8 task ids: {missing}")
        raw = {i: raw[i] for i in ids}
    out = []
    for tid, t in raw.items():
        try:
            out.append(augment(t, entries))
        except WrongNameError as e:
            if strict:
                raise
            if errors is not None:
                errors.append(str(e))
    return out


def task_map(**kw) -> dict[str, dict]:
    return {t["id"]: t for t in load_tasks(**kw)}


# ---------------------------------------------------------------- cells and prompts

def parse_cell(cell: str) -> tuple[str, str]:
    """(rule kind: norule / current / new / wrong, prompt)."""
    if cell not in CELLS:
        raise ValueError(f"{cell!r} is not a stage-8 cell")
    kind, _, prompt = cell.partition("_")
    return kind, prompt


def c6_cond(task: dict, cell: str) -> str | None:
    kind, _ = parse_cell(cell)
    return {"norule": None, "current": "current", "new": "new", "wrong": task["wrong_kind"]}[kind]


def c6_cell(task: dict, cell: str) -> str:
    c = c6_cond(task, cell)
    return NORULE if c is None else f"{c}_{parse_cell(cell)[1]}"


def wording_of(rep: int) -> str:
    return WORDINGS[int(rep) % 2]


def sentence(prompt: str, wording: str) -> str | None:
    return SENTENCES[(prompt, wording)]


def rule_line(task: dict, cell: str) -> str | None:
    c = c6_cond(task, cell)
    return C6.cond_of(task, c)["line"] if c else None


def skill_block(task: dict, cell: str) -> str:
    return C5.skill_block(task, rule_line(task, cell))


def system_prompt(task: dict, cell: str, wording: str) -> str:
    s = sentence(parse_cell(cell)[1], wording)
    head = config.BASE_PROMPT + (" " + s if s else "")
    return f"{head}\n\n{C4.SKILL_HEADER}\n\n{skill_block(task, cell)}"


def user_message(task: dict) -> str:
    return C4.user_message(task)


def prepare_copy(task: dict, cell: str, dest: Path) -> None:
    C6.prepare_copy(task, c6_cell(task, cell), dest)


def initial_files(task: dict, cell: str) -> dict:
    return C6.initial_files(task, c6_cell(task, cell))


# ---------------------------------------------------------------- specs and paths

def episode_id(stage: str, tag: str, task_id: str, cell: str, model: str, rep: int) -> str:
    return "|".join(["C8", stage] + ([tag] if tag else []) + [task_id, cell, model, f"r{rep}"])


def build_spec(task: dict, cell: str, model: str, *, stage: str, tag: str, rep: int = 0, max_turns: int = MAX_TURNS,
               max_tokens: int = MAX_TOKENS, temperature: float = TEMPERATURE) -> EpisodeSpec:
    kind, prompt = parse_cell(cell)
    c = c6_cond(task, cell)
    w = wording_of(rep)
    d = C6.cond_of(task, c) if c else None
    return EpisodeSpec(
        episode_id=episode_id(stage, tag, task["id"], cell, model, rep), experiment=EXPERIMENT, model=model,
        system_prompt=system_prompt(task, cell, w), messages=[{"role": "user", "content": user_message(task)}],
        repo_files={}, scenario_rules={}, max_turns=max_turns, temperature=temperature, max_tokens=max_tokens,
        meta={"task": task["id"], "cell": cell, "c6_cell": c6_cell(task, cell), "condition": cell, "rule_kind": kind,
              "rule_cond": c, "prompt": prompt, "wording": w, "rep": rep, "stage": stage, "tag": tag, "bank": BANK,
              "task_set": task["task_set"], "source": task["source"], "f_site": task["f_site"], "api": task["api"],
              "repository": task["origin"]["repository"], "wrong_kind": task["wrong_kind"],
              "wrong_api": task["wrong_api"], "rule_line": d["line"] if d else None,
              "rule_name": d["display"] if d else None, "skill_path": C4.skill_path(task), "reasoning": "on",
              "max_tokens": max_tokens, "max_turns": max_turns, "arm": model})


def stage_dir(backend: str, stage: str, tag: str = "") -> Path:
    return config.RUNS_DIR / backend / EXPERIMENT / (f"{stage}_{tag}" if tag else stage)


def episodes_path(backend: str, stage: str, tag: str, model: str) -> Path:
    return stage_dir(backend, stage, tag) / f"episodes_{model}.jsonl"


def design_ids(model: str, tasks, stage: str = "main", tag: str = "", reps=None) -> list[str]:
    """Episode ids of the model's design (DESIGN) over `tasks`, rep-major."""
    des = DESIGN[model]
    return [episode_id(stage, tag, t, c, model, k) for k in (reps if reps is not None else des["reps"])
            for t in sorted(tasks) for c in des["cells"]]


# ---------------------------------------------------------------- freezing (sections 2, 8)

def spec_hash(path: Path = SPEC_PATH) -> str:
    """sha256 of SPEC_EXPC8 sections 0-6 (from the line '## 0.' up to, not including, the line '## 7.')."""
    text = path.read_text()
    a = text.index("\n## 0.")
    b = text.index("\n## 7.")
    return hashlib.sha256(text[a + 1:b + 1].encode()).hexdigest()


def bank_hash() -> str:
    """sha256 over the bank: one line "<task id> <sha256 of the task JSON>" per task (sorted), then
    "wrong_names.json <sha256>"."""
    lines = [f"{tid} {task_sha256(tid)}" for tid in sorted(raw_tasks())] + [f"wrong_names.json {wrong_names_sha256()}"]
    return hashlib.sha256(("\n".join(lines) + "\n").encode()).hexdigest()


def spec_frozen_problems() -> list[str]:
    """Empty if DECISIONS.md records the current hash of SPEC_EXPC8 sections 0-6 (section 8 step 4)."""
    h = spec_hash()
    text = DECISIONS_PATH.read_text() if DECISIONS_PATH.exists() else ""
    return [] if h in text else [f"SPEC_EXPC8 sections 0-6 not frozen: hash {h} not in {DECISIONS_PATH.name}"]


def frozen_problems() -> list[str]:
    """Empty if tasks/_frozen8.json lists exactly the current B7 + B8 task files with the same sha256 and the same
    wrong_names.json; otherwise the reasons. Live episodes and probes are refused unless this is empty."""
    if not FROZEN_PATH.exists():
        return [f"{FROZEN_PATH} missing: freeze the bank first (bank_src8 --freeze)"]
    fz = json.loads(FROZEN_PATH.read_text())
    want = fz.get("tasks", {})
    have = set(raw_tasks())
    out = []
    if set(want) != have:
        out.append(f"task set differs from the frozen list: +{sorted(have - set(want))} -{sorted(set(want) - have)}")
    for tid in sorted(set(want) & have):
        if task_sha256(tid) != want[tid]["sha256"]:
            out.append(f"{tid}: task file changed since the freeze")
    if fz.get("wrong_names_sha256") != wrong_names_sha256():
        out.append("wrong_names.json changed since the freeze")
    if fz.get("bank_sha256") and fz["bank_sha256"] != bank_hash():
        out.append("bank hash differs from the freeze")
    return out

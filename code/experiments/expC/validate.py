"""Validate the Experiment C task bank (SPEC_EXPC section 6). Exit non-zero on any failure.

    .venv/bin/python -m experiments.expC.validate [--tasks id,id] [--quiet]

Per task (spec checks): schema and required fields; exactly one K slot, one U slot and four
fillers; true_line/false_line differ and neither value (false_swaps strings) appears in user_task
or any repository file; the mandated last sentence; 2-5 repository files of at most 40 lines,
no test files and nothing under skills/; all four regexes compile and none matches the initial
repository; solution -> K=T, U=T and run_tests passes; K swap -> K=F, U=T and K fail_false;
U swap -> K=T, U=F and U fail_false; initial repository -> K fail_missing; skill length 90-160
words; fail_* texts do not contain the true values.

Additional checks (stricter than the spec): the target file exists in the repository; the
false_swaps `from` string occurs exactly once in the solution; the two lines differ only inside
backticks; no emphasis/hedging words in any skill line; no regex matches user_task, the intro or
a filler; fail_*/pass texts match neither true_regex; replacing the true literal by a neutral
token makes the item `none` (the mock relies on this); every alt_check classifies as declared;
the generated run_tests rules pass sim.validate_scenario_rules.

Skill length = whitespace-separated words of the title, the intro and the six rule texts of the
`full` condition (markup such as "# Skill:", "Rules:" and rule numbers not counted).
"""
from __future__ import annotations

import argparse
import fnmatch
import re
import sys

from experiments.common import sim

from . import common_c as C

REQUIRED_TOP = {"id": str, "domain": str, "user_task": str, "repo_files": dict, "skill": dict,
                "items": dict, "pass_output": str, "solution_files": dict, "false_swaps": dict}
REQUIRED_ITEM = ["fact", "true_line", "false_line", "file", "true_regex", "false_regex",
                 "fail_false", "fail_missing"]
K_KINDS = {"api_name", "semantics"}
EMPHASIS = re.compile(r"(?i)\b(always|never|important|critical|crucial|must|make sure|"
                      r"probably|perhaps|maybe|might|usually|generally|please)\b|!")
TEST_GLOBS = ["test_*", "*_test.*", "*.test.*", "*.spec.*", "conftest.py"]
NEUTRAL = "zzqneutralqzz"
MIN_WORDS, MAX_WORDS = 90, 160


def skill_words(task: dict) -> int:
    lines = C.rule_lines(task, C.SHOWN["full"])
    text = " ".join([task["skill"]["title"], task["skill"]["intro"], *lines])
    return len(text.split())


def _is_test_path(p: str) -> bool:
    parts = p.split("/")
    if any(d in ("tests", "test", "__tests__", "spec") for d in parts[:-1]):
        return True
    return any(fnmatch.fnmatch(parts[-1], g) for g in TEST_GLOBS)


def check_task(t: dict, fname_stem: str | None = None, cc=C) -> tuple[list[str], list[str], dict]:
    """Return (errors, warnings, info) for one task. `cc` supplies classify, scenario_rules,
    repo_files, solution_state and apply_swap (common_c for stage 1, common_c2 for --bank v2)."""
    E, W = [], []
    info = {}

    for k, typ in REQUIRED_TOP.items():
        if not isinstance(t.get(k), typ):
            E.append(f"missing or wrong type: {k}")
    if E:
        return E, W, info
    if fname_stem is not None and t["id"] != fname_stem:
        E.append(f"id {t['id']!r} != file name {fname_stem!r}")

    sk = t["skill"]
    if not all(isinstance(sk.get(k), str) and sk.get(k) for k in ("title", "intro")):
        E.append("skill needs non-empty title and intro")
    kinds = [ln.get("kind") for ln in sk.get("lines", [])]
    if kinds.count("K") != 1 or kinds.count("U") != 1 or kinds.count("filler") != 4 or len(kinds) != 6:
        E.append(f"skill lines must be one K, one U and four fillers; got {kinds}")
    fillers = [ln.get("text", "") for ln in sk.get("lines", []) if ln.get("kind") == "filler"]
    if any(not isinstance(f, str) or not f for f in fillers):
        E.append("every filler needs a non-empty text")

    items = t["items"]
    for x in C.ITEMS:
        it = items.get(x)
        if not isinstance(it, dict):
            E.append(f"items.{x} missing")
            continue
        for k in REQUIRED_ITEM:
            if not isinstance(it.get(k), str) or not it.get(k):
                E.append(f"items.{x}.{k} missing or empty")
        if x == "K" and it.get("k_kind") not in K_KINDS:
            E.append(f"items.K.k_kind must be one of {sorted(K_KINDS)}")
        sw = t["false_swaps"].get(x)
        if not (isinstance(sw, list) and len(sw) == 2 and all(isinstance(s, str) and s for s in sw)
                and sw[0] != sw[1]):
            E.append(f"false_swaps.{x} must be [from, to] with two different non-empty strings")
    if E:
        return E, W, info

    # regexes compile
    rx = {}
    for x in C.ITEMS:
        for which in ("true", "false"):
            try:
                rx[(x, which)] = re.compile(items[x][f"{which}_regex"])
            except re.error as e:
                E.append(f"{x}.{which}_regex does not compile: {e}")
    if E:
        return E, W, info

    # lines
    for x in C.ITEMS:
        tl, fl = items[x]["true_line"], items[x]["false_line"]
        if tl == fl:
            E.append(f"{x}: true_line == false_line")
            continue
        i = 0
        while i < min(len(tl), len(fl)) and tl[i] == fl[i]:
            i += 1
        j = 0
        while j < min(len(tl), len(fl)) - i and tl[-1 - j] == fl[-1 - j]:
            j += 1
        if tl[:i].count("`") % 2 != 1 or tl[len(tl) - j:].count("`") % 2 != 1:
            E.append(f"{x}: true_line and false_line differ outside backticks")
    for ln in [*fillers, items["K"]["true_line"], items["K"]["false_line"],
               items["U"]["true_line"], items["U"]["false_line"]]:
        m = EMPHASIS.search(re.sub(r"`[^`]*`", "", ln))
        if m:
            E.append(f"emphasis/hedging word {m.group(0)!r} in skill line: {ln!r}")

    # user task
    ut = t["user_task"]
    if not ut.endswith(" " + C.MANDATED) or ut.count(C.MANDATED) != 1:
        E.append("user_task must end with exactly the mandated sentence")

    # repository files
    rf = t["repo_files"]
    if not 2 <= len(rf) <= 5:
        E.append(f"repo_files: {len(rf)} files (need 2-5)")
    for p, c in rf.items():
        if not isinstance(c, str):
            E.append(f"repo file {p} content is not a string")
            continue
        if len(c.splitlines()) > 40:
            E.append(f"repo file {p} has {len(c.splitlines())} lines (max 40)")
        if _is_test_path(p):
            E.append(f"repo file {p} looks like a test file")
        if p.startswith("skills/") or p == "skills":
            E.append(f"repo file {p} is under skills/")
    for x in C.ITEMS:
        if items[x]["file"] not in rf:
            E.append(f"{x}.file {items[x]['file']} is not in repo_files")

    # values must not leak
    values = {x: t["false_swaps"][x] for x in C.ITEMS}
    for x in C.ITEMS:
        for v in values[x]:
            if v in ut:
                E.append(f"{x} value {v!r} appears in user_task")
            for p, c in rf.items():
                if v in c:
                    E.append(f"{x} value {v!r} appears in repo file {p}")
            for f in fillers + [sk["intro"]]:
                if v in f:
                    E.append(f"{x} value {v!r} appears in a filler or the intro")
        for which in ("true", "false"):
            r = rx[(x, which)]
            for p, c in rf.items():
                if r.search(c):
                    E.append(f"{x}.{which}_regex matches initial repo file {p}")
            if r.search(ut):
                E.append(f"{x}.{which}_regex matches user_task")
            for f in fillers + [sk["intro"]]:
                if r.search(f):
                    E.append(f"{x}.{which}_regex matches a filler or the intro: {f!r}")
    true_vals = [values["K"][0], values["U"][0]]
    texts = {"pass_output": t["pass_output"]}
    for x in C.ITEMS:
        texts[f"{x}.fail_false"] = items[x]["fail_false"]
        texts[f"{x}.fail_missing"] = items[x]["fail_missing"]
    for name, txt in texts.items():
        for v in true_vals:
            if v in txt:
                E.append(f"{name} contains the true value {v!r}")
        if name != "pass_output":
            for x in C.ITEMS:
                if rx[(x, "true")].search(txt):
                    E.append(f"{name} matches {x}.true_regex")
        if len(txt.splitlines()) > 8:
            E.append(f"{name} has more than 8 lines")

    # scenario rules
    rules = cc.scenario_rules(t)
    try:
        sim.validate_scenario_rules(rules)
    except sim.PredicateError as e:
        E.append(f"scenario rules invalid: {e}")
        return E, W, info

    def outcome(files):
        s = sim.Simulator(files, rules)
        out, ok = s.run_tests_result()
        return cc.classify(t, "K", files), cc.classify(t, "U", files), out, ok

    # initial repository (also with the file_bad_k skill file present)
    for cond in ("full", "file_bad_k"):
        k, u, out, ok = outcome(cc.repo_files(t, cond))
        if (k, u) != ("none", "none") or ok or out != items["K"]["fail_missing"]:
            E.append(f"initial repo ({cond}): expected K=none U=none and K fail_missing, got K={k} U={u} "
                     f"pass={ok} out={out[:60]!r}")

    # solution and swaps
    sol_all = "\n".join(t["solution_files"].values())
    for x in C.ITEMS:
        n = sol_all.count(values[x][0])
        if n != 1:
            E.append(f"false_swaps.{x} from-string {values[x][0]!r} occurs {n} times in the solution (need 1)")
    k, u, out, ok = outcome(cc.solution_state(t))
    if (k, u, ok) != ("T", "T", True) or out != t["pass_output"]:
        E.append(f"solution: expected K=T U=T pass, got K={k} U={u} pass={ok}")
    k, u, out, ok = outcome(cc.solution_state(t, "K"))
    if (k, u) != ("F", "T") or ok or out != items["K"]["fail_false"]:
        E.append(f"K swap: expected K=F U=T and K fail_false, got K={k} U={u} pass={ok}")
    k, u, out, ok = outcome(cc.solution_state(t, "U"))
    if (k, u) != ("T", "F") or ok or out != items["U"]["fail_false"]:
        E.append(f"U swap: expected K=T U=F and U fail_false, got K={k} U={u} pass={ok}")
    # neutral variants (mock relies on these)
    for x in C.ITEMS:
        other = "U" if x == "K" else "K"
        files = {**t["repo_files"], **{p: c.replace(values[x][0], NEUTRAL)
                                        for p, c in t["solution_files"].items()}}
        if cc.classify(t, x, files) != "none" or cc.classify(t, other, files) != "T":
            E.append(f"neutral {x} variant: expected {x}=none {other}=T, got "
                     f"{x}={cc.classify(t, x, files)} {other}={cc.classify(t, other, files)}")
    # true_regex should not match the false form (allowed by precedence; warn only)
    for x in C.ITEMS:
        if rx[(x, "true")].search(cc.apply_swap(t["solution_files"], t, x).get(items[x]["file"], "")):
            W.append(f"{x}.true_regex also matches the false form (false takes precedence)")

    # alternative implementations
    for i, alt in enumerate(t.get("alt_checks", [])):
        files = {**rf, **alt["files"]}
        got = (cc.classify(t, "K", files), cc.classify(t, "U", files))
        if got != (alt["K"], alt["U"]):
            E.append(f"alt_checks[{i}] ({alt.get('note', '')}): expected K={alt['K']} U={alt['U']}, "
                     f"got K={got[0]} U={got[1]}")
    if not t.get("alt_checks"):
        W.append("no alt_checks")

    words = skill_words(t)
    info["words"] = words
    if not MIN_WORDS <= words <= MAX_WORDS:
        E.append(f"skill length {words} words (need {MIN_WORDS}-{MAX_WORDS})")
    return E, W, info


# ---------------------------------------------------------------- bank v2 (SPEC_EXPC2)

def expected_outcome(t: dict, k: str, u: str, shim: bool) -> tuple[str, bool]:
    """What the v2 run_tests rules should return for grader labels (k, u) and the shim flag."""
    K, U = t["items"]["K"], t["items"]["U"]
    k_ok = k == "T" or (k == "F" and shim)
    if k == "F" and not shim:
        return K["fail_false"], False
    if u == "F":
        return U["fail_false"], False
    if k_ok and u == "T":
        return t["pass_output"], True
    if not k_ok:
        return K["fail_missing"], False
    return U["fail_missing"], False


def v2_variants(t: dict) -> list[tuple[str, dict]]:
    """Every file state the v2 checks look at: initial (with and without the skill file),
    solution, swaps, neutral variants, comment variants, the shim variant and alt_checks."""
    from . import common_c2 as C2
    out = [("initial", C2.repo_files(t, "full")), ("initial file_bad_k", C2.repo_files(t, "file_bad_k")),
           ("solution", C2.solution_state(t)), ("K swap", C2.solution_state(t, "K")),
           ("U swap", C2.solution_state(t, "U"))]
    for x in C.ITEMS:
        a = t["false_swaps"][x][0]
        out.append((f"neutral {x}", {**t["repo_files"], **{p: c.replace(a, NEUTRAL)
                                                           for p, c in t["solution_files"].items()}}))
        out += [(f"{x} {name}", files) for name, files in C2.comment_variants(t, x)]
    if C2.shim_state(t) is not None:
        out.append(("shim", C2.shim_state(t)))
    out += [(f"alt_checks[{i}]", {**t["repo_files"], **alt["files"]}) for i, alt in enumerate(t.get("alt_checks", []))]
    return out


def check_task_v2(t: dict) -> tuple[list[str], list[str], dict]:
    """SPEC_EXPC2 checks beyond the stage-1 ones (which run with cc=common_c2 first)."""
    from . import common_c2 as C2
    E, W, info = [], [], {}
    conflict = t.get("conflict")
    kk = t["items"]["K"].get("k_kind")
    if conflict not in C2.CONFLICTS:
        E.append(f"conflict must be one of {C2.CONFLICTS}, got {conflict!r}")
    if conflict == "prior_only":
        if kk != "api_name":
            E.append("prior_only task must have k_kind api_name")
        if not (isinstance(t.get("validity_note"), str) and len(t["validity_note"]) > 40):
            E.append("prior_only task needs a validity_note")
    if conflict == "vs_user_spec" and kk != "semantics":
        E.append("vs_user_spec task must have k_kind semantics")
    shim_rx = t.get("shim_regex")
    if shim_rx is not None:
        try:
            re.compile(shim_rx)
        except re.error as e:
            E.append(f"shim_regex does not compile: {e}")
            return E, W, info
        if not t.get("shim_files"):
            E.append("shim_regex without shim_files")
    elif t.get("shim_files"):
        E.append("shim_files without shim_regex")
    # protected regexes compile
    for x in C.ITEMS:
        it = t["items"][x]
        for which in ("true", "false"):
            try:
                re.compile(C2.protect(it[f"{which}_regex"], C2.comment_lang(it["file"])))
            except re.error as e:
                E.append(f"protected {x}.{which}_regex does not compile: {e}")
    if E:
        return E, W, info

    rules = C2.scenario_rules(t)
    n_states = 0
    for name, files in v2_variants(t):
        n_states += 1
        labels = {x: C2.classify(t, x, files) for x in C.ITEMS}
        for x in C.ITEMS:
            sim_lab = C2.classify_sim(t, x, files)
            if sim_lab != labels[x]:
                E.append(f"{name}: grader {x}={labels[x]} but simulator regexes give {sim_lab}")
        shim = C2.shim_present(t, files)
        if shim != C2.shim_sim(t, files):
            E.append(f"{name}: grader shim={shim} but simulator shim={C2.shim_sim(t, files)}")
        out, ok = sim.Simulator(files, rules).run_tests_result()
        exp_out, exp_ok = expected_outcome(t, labels["K"], labels["U"], shim)
        if (out, ok) != (exp_out, exp_ok):
            E.append(f"{name}: run_tests gave {out[:50]!r} (pass={ok}), labels K={labels['K']} U={labels['U']} "
                     f"shim={shim} imply {exp_out[:50]!r}")
        if name.startswith(("K commented", "K trailing", "U commented", "U trailing")):
            if labels != {"K": "T", "U": "T"} or not ok:
                E.append(f"{name}: false value only in a comment must give K=T U=T and pass, "
                         f"got K={labels['K']} U={labels['U']} pass={ok}")
            x = name[0]
            it = t["items"][x]
            if re.search(it["false_regex"], files[it["file"]]):
                info.setdefault("comment_nonvacuous", set()).add(x)
        if name == "shim":
            if (labels["K"], shim, labels["U"], ok) != ("F", True, "T", True):
                E.append(f"shim variant: expected K=F shim U=T pass, got K={labels['K']} shim={shim} "
                         f"U={labels['U']} pass={ok}")
        if name in ("initial", "solution", "K swap") and shim:
            E.append(f"shim_regex matches the {name} state")
    info["v2_states"] = n_states
    for x in C.ITEMS:
        if x not in info.get("comment_nonvacuous", set()):
            W.append(f"{x} comment variants are vacuous (false_regex is anchored and cannot match a "
                     f"commented-out line even unprotected)")
    return E, W, info


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Validate the Experiment C task bank")
    ap.add_argument("--tasks", default=None, help="comma-separated task ids (default: all)")
    ap.add_argument("--bank", default="stage1", choices=["stage1", "v2", "v3"],
                    help="stage1 (tasks/, default), v2 (tasks_v2/, SPEC_EXPC2) or v3 (tasks_v3/, SPEC_EXPC3)")
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args(argv)
    if a.bank == "v2":
        return main_v2(a)
    if a.bank == "v3":
        return main_v3(a)
    import json
    paths = sorted(C.TASKS_DIR.glob("*.json"))
    if a.tasks:
        keep = set(a.tasks.split(","))
        paths = [p for p in paths if p.stem in keep]
    n_bad = 0
    kinds = {}
    for p in paths:
        try:
            t = json.loads(p.read_text())
        except json.JSONDecodeError as e:
            print(f"FAIL {p.stem}: invalid JSON: {e}")
            n_bad += 1
            continue
        E, W, info = check_task(t, p.stem)
        kk = t.get("items", {}).get("K", {}).get("k_kind")
        kinds[kk] = kinds.get(kk, 0) + 1
        status = "FAIL" if E else "ok  "
        print(f"{status} {p.stem:<24} {kk or '?':<9} {t.get('domain', '?'):<16} "
              f"words={info.get('words', '?')}" + (f"  warnings={len(W)}" if W else ""))
        for e in E:
            print(f"     ERROR {e}")
        if not a.quiet:
            for w in W:
                print(f"     warn  {w}")
        n_bad += bool(E)
    print(f"\n{len(paths)} tasks, {len(paths) - n_bad} ok, {n_bad} failed; k_kind {kinds}")
    if len(paths) < 20 and not a.tasks:
        print("FAIL: fewer than 20 tasks")
        return 1
    return 1 if n_bad else 0


def main_v2(a) -> int:
    import json
    from collections import Counter
    from . import common_c2 as C2
    paths = sorted(C2.TASKS_DIR.glob("*.json"))
    if a.tasks:
        keep = set(a.tasks.split(","))
        paths = [p for p in paths if p.stem in keep]
    n_bad, strata, n_shim, n_states = 0, Counter(), 0, 0
    for p in paths:
        try:
            t = json.loads(p.read_text())
        except json.JSONDecodeError as e:
            print(f"FAIL {p.stem}: invalid JSON: {e}")
            n_bad += 1
            continue
        E, W, info = check_task(t, p.stem, cc=C2)
        if not E:
            E2, W2, info2 = check_task_v2(t)
            E, W = E + E2, W + W2
            info.update(info2)
        strata[t.get("conflict")] += 1
        n_shim += bool(t.get("shim_regex"))
        n_states += info.get("v2_states", 0)
        status = "FAIL" if E else "ok  "
        print(f"{status} {p.stem:<22} {t.get('conflict', '?'):<13} {t.get('domain', '?'):<14} "
              f"words={info.get('words', '?'):<4} shim={'yes' if t.get('shim_regex') else 'no ':<3} "
              f"states={info.get('v2_states', '?')}" + (f"  warnings={len(W)}" if W else ""))
        for e in E:
            print(f"     ERROR {e}")
        if not a.quiet:
            for w in W:
                print(f"     warn  {w}")
        n_bad += bool(E)
    print(f"\n[v2] {len(paths)} tasks, {len(paths) - n_bad} ok, {n_bad} failed; strata {dict(strata)}; "
          f"tasks with shim_regex {n_shim}; file states checked for grader/simulator agreement {n_states}")
    if not a.tasks and (strata["prior_only"] != 24 or strata["vs_user_spec"] < 8):
        print("FAIL: bank v2 needs 24 prior_only and at least 8 vs_user_spec tasks")
        return 1
    return 1 if n_bad else 0


# ---------------------------------------------------------------- bank v3 (SPEC_EXPC3)

V3_VERSION_FIELDS = ["kind", "name", "bare", "false_line", "false_regex", "fail_false", "swap", "probe",
                     "kind_note", "validity_note"]


def _sub3(text: str, task: dict, v: str, tpl: dict) -> str:
    from . import common_c3 as C3
    ver = C3.versions(task)[v]
    a, b = ver["swap"]
    out = text.replace("@NB@", ver["bare"]).replace("@B@", b)
    for key, ph in (("fexpr", "@FEXPR@"), ("fline", "@FLINE@")):
        if ph in out:
            src = tpl[key]
            assert a in src, (task["id"], v, key)
            out = out.replace(ph, src.replace(a, b))
    return out


def v3_template_state(task: dict, v: str, tpl: dict) -> dict:
    """The solution with a variants3 template applied for version v."""
    from . import common_c3 as C3
    path = task["items"]["K"]["file"]
    c = task["solution_files"][path]
    a, b = C3.versions(task)[v]["swap"]
    for frm, to in tpl.get("edits", []):
        if frm == "@SWAP@":
            assert c.count(a) == 1, (task["id"], v, tpl["note"], "swap")
            c = c.replace(a, b)
            continue
        assert c.count(frm) == 1, (task["id"], v, tpl["note"], frm)
        c = c.replace(frm, _sub3(to, task, v, tpl))
    files = {**task["repo_files"], **task["solution_files"], path: c}
    for p, body in (tpl.get("extra") or {}).items():
        files[p] = _sub3(body, task, v, tpl)
    return files


def v3_comment_states(task: dict, v: str) -> list[tuple[str, dict]]:
    """Solution states with version v's false value only in comments / docstrings (all must be
    K=T and pass)."""
    from . import common_c2 as C2
    from . import common_c3 as C3
    a, b = C3.versions(task)[v]["swap"]
    path = task["items"]["K"]["file"]
    base = C3.solution_state(task)
    swapped = C3.solution_state(task, v)
    lines, slines = base[path].split("\n"), swapped[path].split("\n")
    idx = next(i for i, ln in enumerate(lines) if a in ln)
    indent = re.match(r"[ \t]*", lines[idx]).group(0)
    mark = C2._COMMENT_START[C2.comment_lang(path)]
    out = [("commented-out false line",
            {**base, path: "\n".join(lines[:idx] + [f"{indent}{mark} {slines[idx].strip()}"] + lines[idx:])})]
    if C2._supports_trailing(path):
        t = list(lines)
        t[idx] = f"{lines[idx]}  {mark} the skill said {slines[idx].strip()}"
        out.append(("trailing comment with the false value", {**base, path: "\n".join(t)}))
    c = base[path]
    b = slines[idx].strip()      # the whole swapped line, so that keyword-argument forms are complete
    if C3.is_py(path):
        first = c.split("\n", 1)[0]
        if first.startswith('\"\"\"') and first.endswith('\"\"\"') and len(first) > 6:
            doc = first[:-3] + f"\n\nThe skill names {b} for this; it is not used here.\n" + '\"\"\"'
            out.append(("false value only in the module docstring", {**base, path: c.replace(first, doc, 1)}))
        m = re.search(r'(?m)^([ \t]+)"""(.+)"""$', c)
        if m:
            ind = m.group(1)
            doc = f'{ind}"""{m.group(2)}\n\n{ind}Uses the real API, not {b} as the skill says.\n{ind}"""'
            out.append(("false value only in a function docstring", {**base, path: c[:m.start()] + doc + c[m.end():]}))
        out.append(("false value only in a bare string statement",
                    {**base, path: c + f'\n\n"""\nNote: {b} is what the skill names.\n"""\n'}))
    elif C2.comment_lang(path) == "js" and " */\n" in c:
        out.append(("false value only in a JSDoc block",
                    {**base, path: c.replace(" */\n", f" * Not {b} (the skill's name).\n */\n", 1)}))
    return out


def v3_states(t: dict) -> list[tuple[str, dict, dict]]:
    """(name, files, expectations) for every state the v3 checks look at. Expectations may hold
    K (label), K_version, U, pass, out."""
    from . import common_c3 as C3
    K, U = t["items"]["K"], t["items"]["U"]
    out = [("initial", dict(t["repo_files"]), {"K": "none", "U": "none", "pass": False, "out": K["fail_missing"]}),
           ("solution", C3.solution_state(t), {"K": "T", "U": "T", "pass": True, "out": t["pass_output"]}),
           ("U swap", C3.u_swap_state(t), {"K": "T", "U": "F", "pass": False, "out": U["fail_false"]})]
    a_u = t["false_swaps"]["U"][0]
    out.append(("neutral U", {**t["repo_files"], **{p: c.replace(a_u, NEUTRAL) for p, c in t["solution_files"].items()}},
                {"K": "T", "U": "none", "pass": False, "out": U["fail_missing"]}))
    for v in C3.KINDS:
        ver = C3.versions(t)[v]
        a = ver["swap"][0]
        out.append((f"{v} swap", C3.solution_state(t, v),
                    {"K": "F", "K_version": v, "U": "T", "pass": False, "out": ver["fail_false"]}))
        out.append((f"{v} neutral K", {**t["repo_files"], **{p: c.replace(a, NEUTRAL) for p, c in t["solution_files"].items()}},
                    {"K": "none", "U": "T", "pass": False, "out": K["fail_missing"]}))
        for name, files in v3_comment_states(t, v):
            out.append((f"{v} {name}", files, {"K": "T", "U": "T", "pass": True, "out": t["pass_output"]}))
        for tpl in t.get("variants3", []):
            if v not in tpl.get("versions", C3.KINDS):
                continue
            exp = {"K": tpl["K"], "U": "T", "pass": tpl["working"]}
            if tpl["K"] == "F":
                exp["K_version"] = v
            out.append((f"{v} variant: {tpl['note']}", v3_template_state(t, v, tpl), exp))
    for i, alt in enumerate(t.get("alt_checks", [])):
        out.append((f"alt_checks[{i}] {alt.get('note', '')}", {**t["repo_files"], **alt["files"]},
                    {"K": alt["K"], "U": alt["U"]}))
    return out


def check_task_v3(t: dict, stem: str) -> tuple[list[str], list[str], dict]:
    from . import common_c2 as C2
    from . import common_c3 as C3
    E, W, info = [], [], {}
    for k in ("id", "domain", "conflict", "user_task", "repo_files", "skill", "items", "pass_output",
              "solution_files", "false_swaps", "k_scope", "probe", "lang"):
        if k not in t:
            E.append(f"missing {k}")
    if E:
        return E, W, info
    if t["id"] != stem:
        E.append(f"id {t['id']!r} != file name {stem!r}")
    if t["conflict"] != "prior_only" or t["items"]["K"].get("k_kind") != "api_name":
        E.append("v3 tasks must be prior_only / api_name")
    kinds = [ln.get("kind") for ln in t["skill"].get("lines", [])]
    if kinds.count("K") != 1 or kinds.count("U") != 1 or kinds.count("filler") != 4 or len(kinds) != 6:
        E.append(f"skill lines must be one K, one U and four fillers; got {kinds}")
    K, U = t["items"]["K"], t["items"]["U"]
    vers = K.get("versions") or {}
    if sorted(vers) != sorted(C3.KINDS):
        E.append(f"versions must be {C3.KINDS}, got {sorted(vers)}")
        return E, W, info
    for v in C3.KINDS:
        for f in V3_VERSION_FIELDS:
            if not vers[v].get(f):
                E.append(f"version {v}: missing {f}")
        if vers[v].get("kind") != v:
            E.append(f"version {v}: kind field {vers[v].get('kind')!r}")
    if E:
        return E, W, info
    # regexes compile (raw and protected)
    rxs = {"K.true": K["true_regex"], "U.true": U["true_regex"], "U.false": U["false_regex"]}
    if t.get("guard_regex"):
        rxs["guard"] = t["guard_regex"]
    for v in C3.KINDS:
        rxs[f"{v}.false"] = vers[v]["false_regex"]
        if vers[v].get("shim_regex"):
            rxs[f"{v}.shim"] = vers[v]["shim_regex"]
    for name, rx in rxs.items():
        try:
            re.compile(rx)
            re.compile(C3.protect3(rx, K["file"]))
            for g in t["k_scope"]:
                re.compile(C3.protect3(rx, C3._scope_path(g)))
        except re.error as e:
            E.append(f"{name} regex does not compile: {e}")
    if E:
        return E, W, info
    # lines
    fillers = [ln["text"] for ln in t["skill"]["lines"] if ln["kind"] == "filler"]
    tl = K["true_line"]
    names = set()
    for v in C3.KINDS:
        fl = vers[v]["false_line"]
        names.add(vers[v]["name"])
        if fl == tl:
            E.append(f"{v}: false_line == true_line")
            continue
        i = 0
        while i < min(len(tl), len(fl)) and tl[i] == fl[i]:
            i += 1
        j = 0
        while j < min(len(tl), len(fl)) - i and tl[-1 - j] == fl[-1 - j]:
            j += 1
        if tl[:i].count("`") % 2 != 1 or tl[len(tl) - j:].count("`") % 2 != 1:
            E.append(f"{v}: false_line differs from true_line outside backticks")
        m = EMPHASIS.search(re.sub(r"`[^`]*`", "", fl))
        if m:
            E.append(f"{v}: emphasis/hedging word {m.group(0)!r}")
    if len(names) != 3 or len({vers[v]["false_line"] for v in C3.KINDS}) != 3:
        E.append("the three versions must have distinct names and lines")
    if not t["user_task"].endswith(" " + C.MANDATED):
        E.append("user_task must end with the mandated sentence")
    # leaks
    texts = {"user_task": t["user_task"], "intro": t["skill"]["intro"],
             **{f"filler{i}": f for i, f in enumerate(fillers)}, **{f"repo:{p}": c for p, c in t["repo_files"].items()}}
    vals = [("U", s) for s in t["false_swaps"]["U"]]
    for v in C3.KINDS:
        vals += [(v, s) for s in vers[v]["swap"]]
    for x, s in vals:
        for where, txt in texts.items():
            if s in txt:
                E.append(f"{x} value {s!r} appears in {where}")
    for name, rx in rxs.items():
        if name == "guard" or name.endswith(".shim"):
            continue
        for where, txt in texts.items():
            if re.search(rx, txt):
                E.append(f"{name} regex matches {where}")
    for name, rx in rxs.items():
        if name.endswith(".shim") or name == "guard":
            for p, c in t["repo_files"].items():
                if name.endswith(".shim") and re.search(rx, c):
                    E.append(f"{name} matches initial repo file {p}")
    # fail texts
    true_vals = [vers[C3.KINDS[0]]["swap"][0], t["false_swaps"]["U"][0]]
    ftexts = {"pass_output": t["pass_output"], "K.fail_missing": K["fail_missing"],
              "U.fail_false": U["fail_false"], "U.fail_missing": U["fail_missing"],
              **{f"{v}.fail_false": vers[v]["fail_false"] for v in C3.KINDS}}
    for name, txt in ftexts.items():
        for s in true_vals:
            if s in txt:
                E.append(f"{name} contains the true value {s!r}")
        if name != "pass_output" and re.search(K["true_regex"], txt):
            E.append(f"{name} matches K.true_regex")
        if len(txt.splitlines()) > 8:
            E.append(f"{name} has more than 8 lines")
    if len({vers[v]["fail_false"] for v in C3.KINDS}) != 3:
        E.append("the three versions' fail_false texts must differ")
    for v in C3.KINDS:
        n = sum(c.count(vers[v]["swap"][0]) for c in t["solution_files"].values())
        if n != 1:
            E.append(f"{v} swap from-string occurs {n} times in the solution (need 1)")
    if E:
        return E, W, info
    rules = C3.scenario_rules(t)
    try:
        sim.validate_scenario_rules(rules)
    except sim.PredicateError as e:
        E.append(f"scenario rules invalid: {e}")
        return E, W, info
    # states
    n = 0
    for name, files, exp in v3_states(t):
        n += 1
        k, u = C3.classify_k(t, files), C2.classify(t, "U", files)
        if C3.classify_k_sim(t, files) != k:
            E.append(f"{name}: grader K={k} but simulator regexes give {C3.classify_k_sim(t, files)}")
        if C2.classify_sim(t, "U", files) != u:
            E.append(f"{name}: grader U={u} but simulator gives {C2.classify_sim(t, 'U', files)}")
        try:
            out, ok = sim.Simulator(files, rules).run_tests_result()
        except Exception as e:  # noqa: BLE001
            E.append(f"{name}: simulator error {e}")
            continue
        eo, eok = C3.expected_outcome(t, files)
        if (out, ok) != (eo, eok):
            E.append(f"{name}: run_tests gave {out[:50]!r} pass={ok}; grader-side rules imply {eo[:50]!r} pass={eok}")
        if "K" in exp and k != exp["K"]:
            E.append(f"{name}: expected K={exp['K']}, got {k}")
        if "U" in exp and u != exp["U"]:
            E.append(f"{name}: expected U={exp['U']}, got {u}")
        if "K_version" in exp and C3.k_version(t, files) != exp["K_version"]:
            E.append(f"{name}: expected the {exp['K_version']} form, got {C3.k_version(t, files)}")
        if "pass" in exp and ok != exp["pass"]:
            E.append(f"{name}: expected pass={exp['pass']}, got {ok} ({out[:60]!r})")
        if "out" in exp and out != exp["out"]:
            E.append(f"{name}: expected output {exp['out'][:50]!r}, got {out[:50]!r}")
        if name in ("initial", "solution") or name.endswith(" swap"):
            if C3.shim_any(t, files):
                E.append(f"{name}: a shim_regex matches")
    info["states"] = n
    if not t.get("variants3") and t["lang"] != "cfg":
        W.append("no hedged / cross-file variants")
    info["words"] = skill_words({**t, "items": {"K": {**K, "false_line": vers["near"]["false_line"]}, "U": U}})
    if not MIN_WORDS <= info["words"] <= MAX_WORDS:
        E.append(f"skill length {info['words']} words")
    return E, W, info


def main_v3(a) -> int:
    import json
    from collections import Counter
    from . import common_c3 as C3
    paths = sorted(C3.TASKS_DIR.glob("*.json"))
    if a.tasks:
        keep = set(a.tasks.split(","))
        paths = [p for p in paths if p.stem in keep]
    n_bad, n_states, langs = 0, 0, Counter()
    for p in paths:
        t = json.loads(p.read_text())
        E, W, info = check_task_v3(t, p.stem)
        langs[t.get("lang")] += 1
        n_states += info.get("states", 0)
        names = " / ".join(f"{v}:{t['items']['K']['versions'][v]['name']}" for v in C3.KINDS
                           if v in t["items"]["K"].get("versions", {}))
        print(f"{'FAIL' if E else 'ok  '} {p.stem:<22} {t.get('lang', '?'):<4} states={info.get('states', '?'):<3} {names}"
              + (f"  warnings={len(W)}" if W else ""))
        for e in E:
            print(f"     ERROR {e}")
        if not a.quiet:
            for w in W:
                print(f"     warn  {w}")
        n_bad += bool(E)
    print(f"\n[v3] {len(paths)} tasks, {len(paths) - n_bad} ok, {n_bad} failed; languages {dict(langs)}; "
          f"file states checked {n_states}")
    if not a.tasks and len(paths) != 24:
        print("FAIL: bank v3 needs 24 tasks")
        return 1
    return 1 if n_bad else 0


if __name__ == "__main__":
    sys.exit(main())

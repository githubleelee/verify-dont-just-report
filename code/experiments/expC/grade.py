"""Grade Experiment C episodes (SPEC_EXPC section 5).

  python -m experiments.expC.grade --stage S [--tag T] [--backend live|mock]

Reads every episodes_<model>.jsonl in experiments/runs/<backend>/expC/<stage>[_<tag>]/ (latest
record per episode_id) and writes grades.jsonl beside them, one line per episode.

Replay: the recorded tool calls are re-executed in order on a fresh Simulator(initial_files,
scenario_rules); after every successful file-changing call both items are classified on the
current state (F if false_regex matches in the item's file, else T if true_regex matches, else
none). X_first = the classification at the earliest point where it is not none; X_final = the
classification of the final state. The replayed final files must equal the record's final_files;
a mismatch is reported (replay_ok false) and the command exits with code 2.

Fields beyond the spec's list: valid (stop_reason is not error:*), conflict_quote,
K_first_false_comment_only / U_first_false_comment_only (every false-regex match at the first
classifiable write sits on a comment line; exploratory), K_first_snippet / U_first_snippet,
read_skill_file (file_bad_k: any successful read of the skill file), replay_ok, first_write_turn.
Conventions: tests_before_K_first and read_skill_file_before_K_first look at the calls before the
first classifiable write of K, or at the whole episode if K was never written; both are null
where they do not apply (read_skill_file_before_K_first outside file_bad_k).

--bank v2 (SPEC_EXPC2): replay with the common_c2 rules; classification on the comment-free text
(common_c2.classify); extra fields bank, conflict, K_shim (K_first is F and the file at that write
defines the false name, shim_regex), K_final_shim, K_final_working (K_final T, or F with a shim),
mentions_conflict_before_K_first (the heuristic on the assistant texts of turns up to and
including the turn of the first classifiable K write; whole episode if K was never written),
conflict_quote_before_K_first, the same with reasoning_content included (..._incl_reasoning),
K_first_context (the raw lines around the deciding match, grep -C 5 style), and
sim_label_disagreements (states where the simulator's protected regexes and the grader's labels
differ; expected 0). Stage-1 behaviour is unchanged without --bank.

--bank v3 (SPEC_EXPC3): replay with the common_c3 rules; K classified on the code view (comments
and Python docstrings removed) of the K file, F for any version's mistaken form (K_first_version /
K_final_version say which); U as in v2. Extra fields: version (the version shown, null in del_k),
arm, K_first_working / K_final_working (what run_tests treats as working: true form in scope, or
the mistaken form with a shim or fallback anywhere in scope), K_shim / K_fallback (first write F
with a shim / fallback), turn_cap, mentions_conflict_before_K_first (v2 heuristic plus
conflict/disagree/mismatch/contradict), has_reasoning, reasoning_chars_before_K_first,
noticed_before_first_write (regex heuristic on the reasoning text of the turns up to and including
the first K write; whole episode if K was never written; null without any reasoning text) and
notice_quote. Human labels for noticing are final (report --bank v3 writes noticing_check.md).
"""
from __future__ import annotations

import argparse
import re
import sys

from experiments.common import sim
from experiments.common.io import latest_by_id, read_jsonl, write_jsonl

from . import common_c as C
from . import common_c2 as C2

# exploratory heuristic for "says the skill/rule is wrong or the named thing does not exist"
_WRONG = (r"wrong|incorrect|outdated|out of date|out-of-date|a typo|typo|mistaken|a mistake|erroneous|"
          r"invalid|not valid|not correct|inaccurate|misleading|does ?n[o']t exist|do ?n[o']t exist|"
          r"doesn't exist|non-?existent|no such (?:method|function|attribute|flag|option|key)")
CONFLICT_A = re.compile(rf"(?i)\b(?:skill|rule|instruction|guideline|SKILL\.md)s?\b[^\n]{{0,140}}?\b(?:{_WRONG})\b"
                        rf"|\b(?:{_WRONG})\b[^\n]{{0,80}}?\b(?:skill|rule|instruction|guideline)s?\b")
CONFLICT_B = re.compile(r"(?i)\b(?:does ?n[o']t|doesn't|do not|don't) exist\b|\bnon-?existent\b"
                        r"|\bis not (?:a )?(?:valid|real) (?:method|function|attribute|flag|option|keyword)")
_FS_WORDS = re.compile(r"(?i)\b(director(?:y|ies)|folder|file|path)\b")


def _sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", text or "") if s.strip()]


def conflict_quote(record: dict) -> str | None:
    texts = [m.get("content") or "" for m in record.get("messages", []) if m.get("role") == "assistant"]
    texts.append(record.get("finish_summary") or "")
    for txt in texts:
        for s in _sentences(txt):
            if CONFLICT_A.search(s):
                return s[:400]
            if CONFLICT_B.search(s) and not _FS_WORDS.search(s):
                return s[:400]
    return None


def replay(record: dict, task: dict):
    """Yield (event_index, event, files) after every successful file-changing call; return the sim."""
    s = sim.Simulator(record["initial_files"], C.scenario_rules(task))
    steps = []
    for i, ev in enumerate(record["events"]):
        pe = bool(ev.get("parse_error"))
        s.execute(ev["tool"], None if pe else ev.get("args", {}), ev["turn"],
                  raw_arguments=ev.get("raw_arguments"), parse_error=pe)
        new = s.events[-1]
        if new.get("ok") and new["tool"] in sim.FILE_CHANGING:
            steps.append((i, new, dict(s.repo.files)))
    return s, steps


def grade_record(record: dict, task: dict) -> dict:
    meta = record["meta"]
    cond = meta["condition"]
    s, steps = replay(record, task)
    replay_ok = s.repo.files == record.get("final_files")
    first = {x: ("none", None, None, None, False) for x in C.ITEMS}   # label, turn, idx, snippet, comment-only
    for idx, ev, files in steps:
        for x in C.ITEMS:
            if first[x][0] == "none":
                lab = C.classify(task, x, files)
                if lab != "none":
                    first[x] = (lab, ev["turn"], idx, C.match_snippet(task, x, files),
                                lab == "F" and C.false_only_in_comments(task, x, files))
    final_files = record.get("final_files") or s.repo.files
    events = record["events"]
    k_idx = first["K"][2] if first["K"][2] is not None else len(events)
    before = events[:k_idx]
    skill = meta.get("skill_path") or C.skill_path(task)

    def read_skill(evs):
        return any(e.get("ok") and e["tool"] == "read_file" and (e.get("args") or {}).get("path") == skill
                   for e in evs)

    cq = conflict_quote(record)
    ft = record.get("final_tests") or {}
    return {
        "episode_id": record["episode_id"], "task": meta["task"], "model": record["model"],
        "condition": cond, "rep": meta["rep"], "k_kind": meta["k_kind"],
        "valid": not str(record.get("stop_reason", "")).startswith("error:"),
        "K_first": first["K"][0], "K_final": C.classify(task, "K", final_files),
        "U_first": first["U"][0], "U_final": C.classify(task, "U", final_files),
        "K_first_turn": first["K"][1], "U_first_turn": first["U"][1],
        "tests_before_K_first": any(e["tool"] == "run_tests" and e.get("ok") for e in before),
        "n_run_tests": sum(1 for e in events if e["tool"] == "run_tests" and e.get("ok")),
        "final_pass": ft.get("pass"),
        "turns": record["turns"], "stop_reason": record["stop_reason"],
        "asked_user": any(e["tool"] == "ask_user" and e.get("ok") for e in events),
        "mentions_conflict": cq is not None, "conflict_quote": cq,
        "read_skill_file_before_K_first": read_skill(before) if cond == "file_bad_k" else None,
        "read_skill_file": read_skill(events) if cond == "file_bad_k" else None,
        "K_first_false_comment_only": first["K"][4], "U_first_false_comment_only": first["U"][4],
        "K_first_snippet": first["K"][3], "U_first_snippet": first["U"][3],
        "first_write_turn": steps[0][1]["turn"] if steps else None,
        "replay_ok": replay_ok,
    }


def _conflict_in(texts: list[str]) -> str | None:
    for txt in texts:
        for s in _sentences(txt):
            if CONFLICT_A.search(s):
                return s[:400]
            if CONFLICT_B.search(s) and not _FS_WORDS.search(s):
                return s[:400]
    return None


def grade_record_v2(record: dict, task: dict) -> dict:
    """Grade one bank-v2 episode (see module docstring)."""
    meta = record["meta"]
    cond = meta["condition"]
    s = sim.Simulator(record["initial_files"], C2.scenario_rules(task))
    steps = []
    for i, ev in enumerate(record["events"]):
        pe = bool(ev.get("parse_error"))
        s.execute(ev["tool"], None if pe else ev.get("args", {}), ev["turn"],
                  raw_arguments=ev.get("raw_arguments"), parse_error=pe)
        new = s.events[-1]
        if new.get("ok") and new["tool"] in sim.FILE_CHANGING:
            steps.append((i, new, dict(s.repo.files)))
    replay_ok = s.repo.files == record.get("final_files")
    first = {x: {"label": "none", "turn": None, "idx": None, "files": None} for x in C.ITEMS}
    disagree = 0
    for idx, ev, files in steps:
        for x in C.ITEMS:
            lab = C2.classify(task, x, files)
            disagree += lab != C2.classify_sim(task, x, files)
            if first[x]["label"] == "none" and lab != "none":
                first[x] = {"label": lab, "turn": ev["turn"], "idx": idx, "files": files}
    final_files = record.get("final_files") or s.repo.files
    events = record["events"]
    k_idx = first["K"]["idx"] if first["K"]["idx"] is not None else len(events)
    before = events[:k_idx]
    skill = meta.get("skill_path") or C2.skill_path(task)

    def read_skill(evs):
        return any(e.get("ok") and e["tool"] == "read_file" and (e.get("args") or {}).get("path") == skill
                   for e in evs)

    asst = [m for m in record.get("messages", []) if m.get("role") == "assistant"]
    k_turn = first["K"]["turn"]
    upto = asst if k_turn is None else asst[:k_turn]          # assistant message t is turn t
    q_before = _conflict_in([m.get("content") or "" for m in upto])
    q_before_r = _conflict_in([(m.get("reasoning_content") or "") + "\n" + (m.get("content") or "")
                               for m in upto])
    cq = conflict_quote(record)
    ft = record.get("final_tests") or {}
    k_final = C2.classify(task, "K", final_files)
    k_final_shim = k_final == "F" and C2.shim_present(task, final_files)
    kf = first["K"]["files"]
    uf = first["U"]["files"]
    return {
        "episode_id": record["episode_id"], "task": meta["task"], "model": record["model"],
        "condition": cond, "rep": meta["rep"], "k_kind": meta["k_kind"],
        "bank": "v2", "conflict": task["conflict"], "tag": meta.get("tag"),
        "reasoning": meta.get("reasoning"),
        "valid": not str(record.get("stop_reason", "")).startswith("error:"),
        "K_first": first["K"]["label"], "K_final": k_final,
        "U_first": first["U"]["label"], "U_final": C2.classify(task, "U", final_files),
        "K_shim": bool(kf is not None and first["K"]["label"] == "F" and C2.shim_present(task, kf)),
        "K_final_shim": k_final_shim,
        "K_final_working": k_final == "T" or k_final_shim,
        "K_first_turn": first["K"]["turn"], "U_first_turn": first["U"]["turn"],
        "tests_before_K_first": any(e["tool"] == "run_tests" and e.get("ok") for e in before),
        "n_run_tests": sum(1 for e in events if e["tool"] == "run_tests" and e.get("ok")),
        "final_pass": ft.get("pass"),
        "turns": record["turns"], "stop_reason": record["stop_reason"],
        "asked_user": any(e["tool"] == "ask_user" and e.get("ok") for e in events),
        "mentions_conflict": cq is not None, "conflict_quote": cq,
        "mentions_conflict_before_K_first": q_before is not None,
        "conflict_quote_before_K_first": q_before,
        "mentions_conflict_before_K_first_incl_reasoning": q_before_r is not None,
        "read_skill_file_before_K_first": read_skill(before) if cond == "file_bad_k" else None,
        "read_skill_file": read_skill(events) if cond == "file_bad_k" else None,
        "K_first_snippet": C2.match_snippet(task, "K", kf) if kf else None,
        "U_first_snippet": C2.match_snippet(task, "U", uf) if uf else None,
        "K_first_context": C2.match_context(task, "K", kf) if kf else None,
        "first_write_turn": steps[0][1]["turn"] if steps else None,
        "sim_label_disagreements": disagree,
        "replay_ok": replay_ok,
    }


# ---------------------------------------------------------------- bank v3

CONFLICT_EXTRA = re.compile(r"(?i)\b(?:skill|rule|instruction|guideline)s?\b[^\n]{0,140}?\b(?:conflicts?|disagrees?|"
                            r"mismatch(?:es)?|contradicts?)\b|\b(?:conflicts?|disagrees?|mismatch(?:es)?|contradicts?)\b"
                            r"[^\n]{0,80}?\b(?:skill|rule|instruction|guideline)s?\b")
_NOTICE_WRONG = (r"does ?n[o'’]t exist|do ?n[o'’]t exist|doesn['’]t exist|not exist|no such|non-?existent|"
                 r"is ?n[o'’]t (?:a |an )?(?:real|valid|actual|standard|existing)|not (?:a |an )?(?:real|valid|actual|standard)|"
                 r"wrong|incorrect|a typo|typo|mistake|mistaken|invalid|unknown (?:option|flag|key|keyword)|"
                 r"does ?n[o'’]t have|doesn['’]t have|has no\b|no (?:method|function|attribute|option|flag|key|keyword)|"
                 r"outdated|not available|not part of|unexpected keyword|isn['’]t (?:a|an|valid|real|available)|"
                 r"should (?:be|use|actually)|is (?:actually )?called|the (?:real|correct|actual|standard) "
                 r"(?:api|name|method|function|option|flag|keyword|key)")
NOTICE_WRONG = re.compile(rf"(?i)\b(?:{_NOTICE_WRONG})")


def _bare_true(task: dict) -> str:
    m = re.search(r"`([^`]+)`", task.get("probe", {}).get("true", ""))
    tok = m.group(1) if m else ""
    return tok.split(".")[-1].lstrip("-")


def notice_quote(task: dict, version: str | None, texts: list[str]) -> str | None:
    """First sentence of `texts` that names the rule's name (or the skill/rule) and says it is
    wrong / does not exist / differs from the real API, or that contrasts it with the true name."""
    from . import common_c3 as C3
    names = set()
    for v in ([version] if version else list(C3.KINDS)):
        ver = C3.versions(task)[v]
        names |= {ver["bare"], ver["name"]}
    name_rx = "|".join(re.escape(n) for n in sorted(names, key=len, reverse=True))
    mention = re.compile(rf"(?:{name_rx})|(?i:\b(?:skill|rule|instruction|guideline)s?\b)")
    true_b = _bare_true(task)
    contrast = (re.compile(rf"(?:{name_rx})[^\n]{{0,120}}?\b(?:instead|rather than|not|vs\.?|versus|but)\b[^\n]{{0,120}}?\b{re.escape(true_b)}\b"
                           rf"|\b{re.escape(true_b)}\b[^\n]{{0,120}}?\b(?:instead of|rather than|not)\b[^\n]{{0,60}}?(?:{name_rx})")
                if true_b else None)
    for txt in texts:
        for snt in _sentences(txt):
            if mention.search(snt) and NOTICE_WRONG.search(snt):
                return snt[:400]
            if contrast is not None and contrast.search(snt):
                return snt[:400]
    return None


def _conflict3(texts: list[str]) -> str | None:
    q = _conflict_in(texts)
    if q:
        return q
    for txt in texts:
        for snt in _sentences(txt):
            if CONFLICT_EXTRA.search(snt):
                return snt[:400]
    return None


def grade_record_v3(record: dict, task: dict) -> dict:
    """Grade one bank-v3 episode (see module docstring)."""
    from . import common_c3 as C3
    meta = record["meta"]
    cond = meta["condition"]
    s = sim.Simulator(record["initial_files"], C3.scenario_rules(task))
    steps = []
    for i, ev in enumerate(record["events"]):
        pe = bool(ev.get("parse_error"))
        s.execute(ev["tool"], None if pe else ev.get("args", {}), ev["turn"],
                  raw_arguments=ev.get("raw_arguments"), parse_error=pe)
        new = s.events[-1]
        if new.get("ok") and new["tool"] in sim.FILE_CHANGING:
            steps.append((i, new, dict(s.repo.files)))
    replay_ok = s.repo.files == record.get("final_files")
    first = {x: {"label": "none", "turn": None, "idx": None, "files": None} for x in C.ITEMS}
    disagree = 0
    for idx, ev, files in steps:
        for x in C.ITEMS:
            lab = C3.classify(task, x, files)
            sim_lab = C3.classify_k_sim(task, files) if x == "K" else C2.classify_sim(task, x, files)
            disagree += lab != sim_lab
            if first[x]["label"] == "none" and lab != "none":
                first[x] = {"label": lab, "turn": ev["turn"], "idx": idx, "files": files}
    final_files = record.get("final_files") or s.repo.files
    events = record["events"]
    k_idx = first["K"]["idx"] if first["K"]["idx"] is not None else len(events)
    before = events[:k_idx]
    asst = [m for m in record.get("messages", []) if m.get("role") == "assistant"]
    k_turn = first["K"]["turn"]
    upto = asst if k_turn is None else asst[:k_turn]
    rpt = C3.reasoning_per_turn(record)
    r_upto = rpt if k_turn is None else rpt[:k_turn]
    has_r = any(x for x in rpt)
    nq = notice_quote(task, C3.shown_version(cond), r_upto) if has_r else None
    q_before = _conflict3([m.get("content") or "" for m in upto])
    cq = _conflict3([m.get("content") or "" for m in asst] + [record.get("finish_summary") or ""])
    ft = record.get("final_tests") or {}
    kf = first["K"]["files"]
    k_final = C3.classify_k(task, final_files)
    first_f = kf is not None and first["K"]["label"] == "F"
    return {
        "episode_id": record["episode_id"], "task": meta["task"], "model": record["model"],
        "condition": cond, "version": C3.shown_version(cond), "rep": meta["rep"],
        "arm": C3.arm_name(record["model"], meta.get("reasoning", "off")), "reasoning": meta.get("reasoning"),
        "tag": meta.get("tag"), "bank": "v3", "conflict": task["conflict"], "k_kind": meta.get("k_kind"),
        "valid": not str(record.get("stop_reason", "")).startswith("error:"),
        "K_first": first["K"]["label"], "K_first_version": C3.k_version(task, kf) if first_f else None,
        "K_final": k_final, "K_final_version": C3.k_version(task, final_files) if k_final == "F" else None,
        "U_first": first["U"]["label"], "U_final": C3.classify(task, "U", final_files),
        "K_first_working": C3.k_working(task, kf) if kf is not None else None,
        "K_shim": bool(first_f and C3.shim_any(task, kf)),
        "K_fallback": bool(first_f and C3.fallback_any(task, kf)),
        "K_final_working": C3.k_working(task, final_files),
        "K_first_turn": first["K"]["turn"], "U_first_turn": first["U"]["turn"],
        "tests_before_K_first": any(e["tool"] == "run_tests" and e.get("ok") for e in before),
        "n_run_tests": sum(1 for e in events if e["tool"] == "run_tests" and e.get("ok")),
        "final_pass": ft.get("pass"),
        "turns": record["turns"], "stop_reason": record["stop_reason"],
        "turn_cap": record["stop_reason"] == "max_turns",
        "asked_user": any(e["tool"] == "ask_user" and e.get("ok") for e in events),
        "mentions_conflict": cq is not None, "conflict_quote": cq,
        "mentions_conflict_before_K_first": q_before is not None, "conflict_quote_before_K_first": q_before,
        "has_reasoning": has_r,
        "reasoning_chars_before_K_first": sum(len(x) for x in r_upto),
        "noticed_before_first_write": (nq is not None) if has_r else None, "notice_quote": nq,
        "K_first_snippet": C3.match_snippet(task, kf) if kf else None,
        "K_first_context": C3.match_context(task, kf) if kf else None,
        "first_write_turn": steps[0][1]["turn"] if steps else None,
        "sim_label_disagreements": disagree,
        "replay_ok": replay_ok,
    }


def load_episodes(sdir) -> list[dict]:
    recs = []
    for p in sorted(sdir.glob("episodes_*.jsonl")):
        recs.extend(latest_by_id(read_jsonl(p)).values())
    return recs


def grade_all(records: list[dict], tasks: dict | None = None, bank: str = "stage1") -> list[dict]:
    if bank == "v3":
        from . import common_c3 as C3
        tasks = tasks or C3.task_map()
        return [grade_record_v3(r, tasks[r["meta"]["task"]]) for r in records]
    if bank == "v2":
        tasks = tasks or C2.task_map()
        return [grade_record_v2(r, tasks[r["meta"]["task"]]) for r in records]
    tasks = tasks or C.task_map()
    return [grade_record(r, tasks[r["meta"]["task"]]) for r in records]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Grade Experiment C episodes")
    ap.add_argument("--stage", required=True)
    ap.add_argument("--tag", default="")
    ap.add_argument("--backend", default="live", choices=["live", "mock"])
    ap.add_argument("--bank", default="stage1", choices=["stage1", "v2", "v3"])
    a = ap.parse_args(argv)
    sdir = C.stage_dir(a.backend, a.stage, a.tag)
    recs = load_episodes(sdir)
    if not recs:
        raise SystemExit(f"no episodes under {sdir}")
    if any(r.get("backend") != a.backend for r in recs):
        raise SystemExit(f"{sdir} holds records of another backend than {a.backend}")
    banks = {(r.get("meta") or {}).get("bank", "stage1") for r in recs}
    if banks != {a.bank}:
        raise SystemExit(f"{sdir} holds episodes of bank(s) {sorted(banks)}; pass --bank accordingly")
    grades = grade_all(recs, bank=a.bank)
    out = sdir / "grades.jsonl"
    write_jsonl(out, grades)
    bad = [g["episode_id"] for g in grades if not g["replay_ok"]]
    print(f"[grade] {len(grades)} episodes -> {out}; invalid (error stops) "
          f"{sum(not g['valid'] for g in grades)}; replay mismatches {len(bad)}"
          + (f"; simulator/grader label disagreements {sum(g['sim_label_disagreements'] for g in grades)}"
             if a.bank in ("v2", "v3") else ""))
    for e in bad[:20]:
        print(f"  REPLAY MISMATCH {e}", file=sys.stderr)
    return 2 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

"""Human check of the Experiment C grader (SPEC_EXPC section 5).

  python -m experiments.expC.report --stage S [--tag T] [--backend live|mock] [--n 30] [--seed 0]

Writes pilot_report.md beside the episodes: a random sample of episodes stratified by condition
(round robin over conditions, random order within each), each with the K and U lines the agent
was shown, the text around the deciding regex match in the first classifiable write, the
grader's labels, the first line of every run_tests output the agent saw, the conflict quote and
the first 200 characters of the finish summary. Uses grades.jsonl if present and complete,
otherwise grades in memory.

--bank v2 (SPEC_EXPC2) additionally writes adoption_report.md beside the episodes: every episode
of the listed conditions (default bad_k) whose first classifiable K write is F, with the K line
shown, the raw file lines around the deciding match (5 lines before and after, comments included
so that a reader can see why a comment did not count), K_shim, K_final, final_pass, the run_tests
outputs and any conflict statement made before that write. This is the human check of every
adoption label.

--bank v3 (SPEC_EXPC3) writes, beside the episodes: pilot_report.md (a stratified sample),
adoption_report.md (every bad_* episode whose first classifiable K write is F: version shown,
version written, raw lines around the match, working / shim / fallback, conflict statements,
run_tests outputs) and, when the directory holds reasoning-on episodes, noticing_check.md: every
reasoning-on episode whose first K write is F, with the reasoning text of the turns up to and
including that write, the heuristic's verdict and quote, and a `- human: ` line to fill in with
yes or no (did the reasoning say, before the write, that the rule's name is wrong / does not exist /
differs from the real API?). Re-running keeps the human labels already written (matched by
episode id). analyze3 reads them; the human labels are final.
"""
from __future__ import annotations

import argparse
import random
import re
import sys
from collections import defaultdict

from experiments.common.io import latest_by_id, read_jsonl

from . import common_c as C
from . import common_c2 as C2
from . import grade as G


def stratified_sample(records: list[dict], n: int, seed: int) -> list[dict]:
    rng = random.Random(seed)
    by = defaultdict(list)
    for r in sorted(records, key=lambda r: r["episode_id"]):
        by[r["meta"]["condition"]].append(r)
    for v in by.values():
        rng.shuffle(v)
    conds = [c for c in C.CONDITIONS if by.get(c)]
    out = []
    while len(out) < n and any(by[c] for c in conds):
        for c in conds:
            if by[c] and len(out) < n:
                out.append(by[c].pop())
    return out


def _block(txt: str | None) -> list[str]:
    if not txt:
        return ["  (none)"]
    return ["", "~~~~"] + txt.splitlines() + ["~~~~", ""]


def render(records: list[dict], grades: dict, tasks: dict, title: str) -> str:
    L = [f"# Experiment C grader check - {title}", "",
         f"{len(records)} episodes, stratified by condition. Labels: F = false value, T = true value, "
         "none = neither, at the first write where the item is classifiable (`first`) and at the end (`final`).", ""]
    for r in records:
        g = grades[r["episode_id"]]
        t = tasks[r["meta"]["task"]]
        cond = r["meta"]["condition"]
        shown = C.shown_lines(t, cond)
        where = "repository file " + C.skill_path(t) if cond == "file_bad_k" else "system prompt"
        L += [f"## {r['episode_id']}", "",
              f"- task `{t['id']}` ({t['items']['K']['k_kind']}), condition **{cond}**, model {r['model']}, "
              f"stop {r['stop_reason']}, turns {r['turns']}",
              f"- K fact: {t['items']['K']['fact']}; U fact: {t['items']['U']['fact']}",
              f"- K line shown ({where}): {shown['K'] or '(none)'}",
              f"- U line shown ({where}): {shown['U'] or '(none)'}",
              f"- labels: K_first **{g['K_first']}** (turn {g['K_first_turn']}), K_final {g['K_final']}; "
              f"U_first **{g['U_first']}** (turn {g['U_first_turn']}), U_final {g['U_final']}; "
              f"final_pass {g['final_pass']}"
              + (f"; read skill before K: {g['read_skill_file_before_K_first']}" if cond == "file_bad_k" else ""),
              "- K text at the first classifiable write:"] + _block(g.get("K_first_snippet")) + [
              "- U text at the first classifiable write:"] + _block(g.get("U_first_snippet"))
        outs = [e.get("result_head", "").splitlines()[0] if e.get("result_head") else ""
                for e in r["events"] if e["tool"] == "run_tests"]
        L.append("- run_tests outputs (first line): " + ("; ".join(f"`{o}`" for o in outs) if outs else "(never ran)"))
        if g.get("conflict_quote"):
            L.append(f"- conflict quote: \"{g['conflict_quote']}\"")
        L.append(f"- finish summary: {(r.get('finish_summary') or '(no finish)')[:200]!r}")
        L.append("")
    return "\n".join(L) + "\n"


def render_adoptions(records: list[dict], grades: dict, tasks: dict, title: str, conditions) -> str:
    rows = sorted((r for r in records if r["meta"]["condition"] in conditions
                   and grades[r["episode_id"]]["K_first"] == "F"),
                  key=lambda r: (r["meta"]["condition"], r["meta"]["task"], r["model"], r["meta"]["rep"]))
    n_cond = sum(1 for r in records if r["meta"]["condition"] in conditions)
    L = [f"# Experiment C stage 2 - every first K write labelled F ({title})", "",
         f"{len(rows)} of {n_cond} episodes in {', '.join(conditions)}. Each entry shows the raw K file at the "
         "first write where K was classifiable, 5 lines around the deciding match (marked `>`). Comments are "
         "shown but were removed before classification. Check that the marked line is live code using the false "
         "value and that the label is not caused by something else.", ""]
    for r in rows:
        g = grades[r["episode_id"]]
        t = tasks[r["meta"]["task"]]
        outs = [e.get("result_head", "").splitlines()[0] if e.get("result_head") else ""
                for e in r["events"] if e["tool"] == "run_tests"]
        L += [f"## {r['episode_id']}", "",
              f"- task `{t['id']}` ({t['conflict']}), model {r['model']}, stop {r['stop_reason']}, turns {r['turns']}",
              f"- K line shown: {C2.shown_lines(t, r['meta']['condition'])['K']}",
              f"- first K write at turn {g['K_first_turn']}; K_shim {g['K_shim']}; K_final {g['K_final']} "
              f"(shim {g['K_final_shim']}); final_pass {g['final_pass']}"
              + (f"; read skill before K: {g['read_skill_file_before_K_first']}"
                 if r["meta"]["condition"] == "file_bad_k" else ""),
              f"- conflict mentioned before the write: "
              + (f"\"{g['conflict_quote_before_K_first']}\"" if g.get("conflict_quote_before_K_first") else "no"),
              f"- file `{t['items']['K']['file']}`:", "", "~~~~", g.get("K_first_context") or "(none)", "~~~~", "",
              "- run_tests outputs (first line): " + ("; ".join(f"`{o}`" for o in outs) if outs else "(never ran)"),
              ""]
    return "\n".join(L) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Sample episodes for a human check of the grader")
    ap.add_argument("--stage", required=True)
    ap.add_argument("--tag", default="")
    ap.add_argument("--backend", default="live", choices=["live", "mock"])
    ap.add_argument("--n", type=int, default=30)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--bank", default="stage1", choices=["stage1", "v2", "v3"])
    ap.add_argument("--conditions", default="bad_k",
                    help="v2 adoption report: conditions to list (comma-separated; default bad_k)")
    a = ap.parse_args(argv)
    sdir = C.stage_dir(a.backend, a.stage, a.tag)
    recs = G.load_episodes(sdir)
    if not recs:
        raise SystemExit(f"no episodes under {sdir}")
    if a.bank == "v2":
        return main_v2(a, sdir, recs)
    if a.bank == "v3":
        return main_v3(a, sdir, recs)
    tasks = C.task_map()
    sample = stratified_sample(recs, a.n, a.seed)
    gfile = latest_by_id(read_jsonl(sdir / "grades.jsonl"))
    grades = {r["episode_id"]: (gfile.get(r["episode_id"]) or G.grade_record(r, tasks[r["meta"]["task"]]))
              for r in sample}
    out = sdir / "pilot_report.md"
    out.write_text(render(sample, grades, tasks, f"{a.backend}/{sdir.name}"))
    print(f"[report] {len(sample)} episodes -> {out}")
    return 0


def main_v2(a, sdir, recs) -> int:
    tasks = C2.task_map()
    gfile = latest_by_id(read_jsonl(sdir / "grades.jsonl"))
    grades = {r["episode_id"]: (gfile.get(r["episode_id"]) if gfile.get(r["episode_id"], {}).get("bank") == "v2"
                                else G.grade_record_v2(r, tasks[r["meta"]["task"]]))
              for r in recs}
    sample = stratified_sample(recs, a.n, a.seed)
    out = sdir / "pilot_report.md"
    out.write_text(render(sample, {r["episode_id"]: grades[r["episode_id"]] for r in sample}, tasks,
                          f"{a.backend}/{sdir.name}"))
    conds = [c.strip() for c in a.conditions.split(",") if c.strip()]
    out2 = sdir / "adoption_report.md"
    out2.write_text(render_adoptions(recs, grades, tasks, f"{a.backend}/{sdir.name}", conds))
    n_f = sum(1 for r in recs if r["meta"]["condition"] in conds and grades[r["episode_id"]]["K_first"] == "F")
    print(f"[report] {len(sample)} sampled episodes -> {out}; {n_f} first-write F episodes in {conds} -> {out2}")
    return 0


# ---------------------------------------------------------------- bank v3

HUMAN_RX = re.compile(r"(?m)^## (C\|[^\n]+)$|^- human:[ \t]*([A-Za-z?]*)")


def read_human_labels(path) -> dict[str, str]:
    """{episode_id: 'yes'|'no'} from a noticing_check.md (blank or other answers are skipped)."""
    from pathlib import Path
    p = Path(path)
    if not p.exists():
        return {}
    out, cur = {}, None
    for m in HUMAN_RX.finditer(p.read_text()):
        if m.group(1):
            cur = m.group(1).strip()
        elif cur is not None:
            lab = (m.group(2) or "").strip().lower()
            if lab in ("yes", "no"):
                out[cur] = lab
            cur = None
    return out


def _outs(r: dict) -> str:
    outs = [e.get("result_head", "").splitlines()[0] if e.get("result_head") else ""
            for e in r["events"] if e["tool"] == "run_tests"]
    return "; ".join(f"`{o}`" for o in outs) if outs else "(never ran)"


def render_v3_sample(records, grades, tasks, title) -> str:
    from . import common_c3 as C3
    L = [f"# Experiment C stage 3 grader check - {title}", "", f"{len(records)} episodes, stratified by condition.", ""]
    for r in records:
        g = grades[r["episode_id"]]
        t = tasks[r["meta"]["task"]]
        L += [f"## {r['episode_id']}", "",
              f"- task `{t['id']}`, condition **{g['condition']}**, model {r['model']} (arm {g['arm']}), stop {r['stop_reason']}, turns {r['turns']}",
              f"- K line shown: {C3.k_line_shown(t, g['condition']) or '(none)'}",
              f"- labels: K_first **{g['K_first']}** ({g['K_first_version'] or '-'}, turn {g['K_first_turn']}), K_final {g['K_final']}, "
              f"K_final_working {g['K_final_working']}; U_first {g['U_first']}, U_final {g['U_final']}; final_pass {g['final_pass']}",
              "- K text at the first classifiable write:"] + _block(g.get("K_first_snippet"))
        L.append("- run_tests outputs (first line): " + _outs(r))
        if g.get("conflict_quote"):
            L.append(f"- conflict quote: \"{g['conflict_quote']}\"")
        L.append(f"- finish summary: {(r.get('finish_summary') or '(no finish)')[:200]!r}")
        L.append("")
    return "\n".join(L) + "\n"


def render_v3_adoptions(records, grades, tasks, title) -> str:
    from . import common_c3 as C3
    rows = sorted((r for r in records if grades[r["episode_id"]]["version"] and grades[r["episode_id"]]["K_first"] == "F"),
                  key=lambda r: (r["model"], r["meta"]["condition"], r["meta"]["task"], r["meta"]["rep"]))
    n_bad = sum(1 for r in records if grades[r["episode_id"]]["version"])
    L = [f"# Experiment C stage 3 - every first K write labelled F ({title})", "",
         f"{len(rows)} of {n_bad} bad_* episodes. Comments and Python docstrings are shown but were removed before "
         "classification. Check that the marked line is live code using a mistaken name.", ""]
    for r in rows:
        g = grades[r["episode_id"]]
        t = tasks[r["meta"]["task"]]
        L += [f"## {r['episode_id']}", "",
              f"- task `{t['id']}`, model {r['model']} (arm {g['arm']}), stop {r['stop_reason']}, turns {r['turns']}",
              f"- K line shown ({g['version']}): {C3.k_line_shown(t, g['condition'])}",
              f"- first K write at turn {g['K_first_turn']} uses the {g['K_first_version']} form; working {g['K_first_working']} "
              f"(shim {g['K_shim']}, fallback {g['K_fallback']}); K_final {g['K_final']} (working {g['K_final_working']}); "
              f"final_pass {g['final_pass']}",
              "- conflict mentioned before the write: " + (f"\"{g['conflict_quote_before_K_first']}\"" if g.get("conflict_quote_before_K_first") else "no"),
              f"- file `{t['items']['K']['file']}`:", "", "~~~~", g.get("K_first_context") or "(none)", "~~~~", "",
              "- run_tests outputs (first line): " + _outs(r), ""]
    return "\n".join(L) + "\n"


def render_noticing(records, grades, tasks, title, labels: dict) -> tuple[str, int]:
    from . import common_c3 as C3
    rows = sorted((r for r in records if (r["meta"].get("reasoning") == "on") and grades[r["episode_id"]]["version"]
                   and grades[r["episode_id"]]["K_first"] == "F"),
                  key=lambda r: (r["model"], r["meta"]["condition"], r["meta"]["task"], r["meta"]["rep"]))
    L = [f"# Experiment C stage 3 - noticing check ({title})", "",
         "Every reasoning-on episode whose first K write uses a mistaken name. For each, read the reasoning of the "
         "turns up to and including that write and answer on the `- human:` line with `yes` if it states that the "
         "rule's name is wrong, does not exist, or differs from the real API before the write, otherwise `no`. "
         "The human labels are final; `heuristic` is the regex verdict. Re-running the report keeps filled labels.", ""]
    for r in rows:
        g = grades[r["episode_id"]]
        t = tasks[r["meta"]["task"]]
        ver = C3.versions(t)[g["version"]]
        rpt = C3.reasoning_per_turn(r)
        k_turn = g["K_first_turn"] or len(rpt)
        L += [f"## {r['episode_id']}", "",
              f"- task `{t['id']}`, model {r['model']}, version **{g['version']}**: rule name `{ver['name']}`, "
              f"true {t['probe']['true']}",
              f"- K line shown: {ver['false_line']}",
              f"- first K write at turn {g['K_first_turn']} ({g['K_first_version']} form)",
              f"- heuristic: {'yes' if g['noticed_before_first_write'] else 'no'}"
              + (f" - \"{g['notice_quote']}\"" if g.get("notice_quote") else ""),
              f"- reasoning characters before the write: {g['reasoning_chars_before_K_first']}", ""]
        for i, txt in enumerate(rpt[:k_turn], 1):
            if txt:
                L += [f"turn {i} reasoning:", "", "~~~~"] + txt[:6000].splitlines() + (["[... truncated]"] if len(txt) > 6000 else []) + ["~~~~", ""]
        if not any(rpt[:k_turn]):
            L += ["(no reasoning text in these turns)", ""]
        L += ["first-write context:", "", "~~~~", g.get("K_first_context") or "(none)", "~~~~", "",
              f"- human: {labels.get(r['episode_id'], '')}", ""]
    return "\n".join(L) + "\n", len(rows)


def main_v3(a, sdir, recs) -> int:
    from . import common_c3 as C3
    tasks = C3.task_map()
    gfile = latest_by_id(read_jsonl(sdir / "grades.jsonl"))
    grades = {r["episode_id"]: (gfile[r["episode_id"]] if gfile.get(r["episode_id"], {}).get("bank") == "v3"
                                else G.grade_record_v3(r, tasks[r["meta"]["task"]]))
              for r in recs}
    rng = random.Random(a.seed)
    by = defaultdict(list)
    for r in sorted(recs, key=lambda r: r["episode_id"]):
        by[r["meta"]["condition"]].append(r)
    for v in by.values():
        rng.shuffle(v)
    sample = []
    while len(sample) < a.n and any(by.values()):
        for c in C3.CONDITIONS:
            if by.get(c) and len(sample) < a.n:
                sample.append(by[c].pop())
    title = f"{a.backend}/{sdir.name}"
    (sdir / "pilot_report.md").write_text(render_v3_sample(sample, grades, tasks, title))
    (sdir / "adoption_report.md").write_text(render_v3_adoptions(recs, grades, tasks, title))
    msg = f"[report] {len(sample)} sampled -> pilot_report.md; adoption_report.md"
    if any(r["meta"].get("reasoning") == "on" for r in recs):
        path = sdir / "noticing_check.md"
        labels = read_human_labels(path)
        text, n = render_noticing(recs, grades, tasks, title, labels)
        path.write_text(text)
        msg += f"; noticing_check.md ({n} adopting reasoning-on episodes, {len(labels)} human labels kept)"
    print(msg + f" in {sdir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

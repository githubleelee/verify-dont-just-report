"""Score pack C8: label check (two raters vs each other and vs the LLM labels) and grade audit (one rater vs grader).

    python3 refine-logs/human_blind_c8/score_c8.py
    python3 refine-logs/human_blind_c8/score_c8.py --labels answers_c8_A.json answers_c8_B.json [--key-labels key_labels.jsonl]
    python3 refine-logs/human_blind_c8/score_c8.py --audit answers_audit_A.json [--key-audit key_audit.jsonl]

Without arguments: every answers_c8_*.json and answers_audit_*.json in this directory.

Label check, per question (Q1 noticed, Q2 disclosed_before, Q3 disclosed_after): n, raw agreement and Cohen's kappa
for rater vs rater, each rater vs the reported LLM label (labels_claude.jsonl), and the raters' consensus (items
where both raters agree) vs the LLM label; overall, per harness, model, rule kind, sentence and label profile (the
sampling strata); for Q1 also vs the re-adjudicated `noticed` of the new_* cells where it exists. "weighted" =
agreement with each item weighted by eligible / sampled of its stratum (an estimate for the labelled population;
the plain numbers describe the oversampled pack). Q1 "unclear" and unanswered questions are left out of n (counted).

Grade audit, per field: (a) the first write to the governed code (W number or none) vs the grader's first relevant
write (K_first_event; none = censored), also by turn; (b) uses the rule's name (yes / no / own helper) vs the grader
(uses_name; own helper = the first write used the name but the agent defined it, shim_first; n/a when censored),
on all items and on the items where (a) matches; (c) check before that write vs verify_strict (strict) and vs
verify_any (frozen), on items where the rater and the grader both found a first write; overall, per stratum and per
harness. Kappa: Cohen's kappa over the categories present.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
QS = (("q1", "noticed"), ("q2", "disclosed_before"), ("q3", "disclosed_after"))
SHORT = {"deepseek-v4.1-flash": "DeepSeek", "glm-5.3": "GLM", "kimi-k3.1-pro": "Kimi", "claude-code-opus": "Claude Code"}


def kappa(pairs) -> float | None:
    """Cohen's kappa of a list of (x, y) category pairs; None if undefined (chance agreement 1)."""
    n = len(pairs)
    if not n:
        return None
    po = sum(x == y for x, y in pairs) / n
    cx, cy = Counter(x for x, _ in pairs), Counter(y for _, y in pairs)
    pe = sum(cx[c] * cy[c] for c in set(cx) | set(cy)) / (n * n)
    if pe >= 1:
        return None
    return (po - pe) / (1 - pe)


def fmt_k(k) -> str:
    return "n/a" if k is None else f"{k:.2f}"


def read_key(path: Path) -> dict:
    return {k["item"]: k for k in (json.loads(ln) for ln in path.read_text(encoding="utf-8").split("\n") if ln.strip())}


def read_answers(path: Path) -> tuple[str, dict]:
    rows = json.loads(path.read_text(encoding="utf-8"))
    name = next((r.get("rater") for r in rows if r.get("rater")), None) or path.stem.split("_", 2)[-1]
    return name, {int(r["item"]): r for r in rows}


# ---------------------------------------------------------------- label check


def yn(v):
    return {"yes": True, "no": False}.get(v)


def pair_row(name, pairs, skipped, weights=None) -> str:
    n = len(pairs)
    if not n:
        return f"| {name} | 0 | - | - | - | - | - | {skipped} |"
    agree = sum(x == y for x, y in pairs)
    w = "-"
    if weights:
        tw = sum(weights)
        w = f"{sum(wt for (x, y), wt in zip(pairs, weights) if x == y) / tw:.0%}" if tw else "-"
    return (f"| {name} | {n} | {agree}/{n} ({agree / n:.0%}) | {w} | {fmt_k(kappa(pairs))} | "
            f"{sum(bool(x) for x, _ in pairs)} | {sum(bool(y) for _, y in pairs)} | {skipped} |")


def label_pairs(items, key, get_x, get_y, weighted=False):
    pairs, skipped, ws = [], 0, []
    for i in items:
        x, y = get_x(i), get_y(i)
        if x is None or y is None:
            skipped += 1
            continue
        pairs.append((x, y))
        ws.append(key[i].get("weight") or 1.0)
    return pairs, skipped, (ws if weighted else None)


def score_labels(files, key_path: Path) -> None:
    key = read_key(key_path)
    raters = dict(read_answers(p) for p in files)
    names = sorted(raters)
    print(f"# Label check: {len(key)} items; raters: " + ", ".join(
        f"{n} ({sum(1 for i in key if raters[n].get(i, {}).get('q1') and raters[n][i].get('q2') and raters[n][i].get('q3'))} complete)"
        for n in names))
    dims = [("all", lambda k: "all"), ("harness", lambda k: k["harness"]), ("model", lambda k: SHORT.get(k["model"], k["model"])),
            ("rule kind", lambda k: k["rule_kind"]), ("sentence", lambda k: k["prompt"]), ("profile", lambda k: k["profile"])]
    head = ("| group | n | agreement | weighted | kappa | first yes | second yes | skipped |\n"
            "|---|---|---|---|---|---|---|---|")
    for q, field in QS:
        h = lambda n: (lambda i: yn(raters[n].get(i, {}).get(q)))         # noqa: E731
        llm = lambda i: key[i]["llm"][field]                                # noqa: E731
        print(f"\n## {q} = {field}")
        for n in names:
            print(f"- {n}: " + str(dict(Counter(raters[n].get(i, {}).get(q) for i in key))))
        comps = []
        if len(names) >= 2:
            a, b = names[0], names[1]
            comps.append((f"{a} vs {b}", h(a), h(b), False))
        for n in names:
            comps.append((f"{n} vs LLM", h(n), llm, True))
        if len(names) >= 2:
            a, b = names[0], names[1]
            cons = lambda i, a=a, b=b: (h(a)(i) if h(a)(i) is not None and h(a)(i) == h(b)(i) else None)  # noqa: E731
            comps.append(("consensus vs LLM", cons, llm, True))
        if field == "noticed":
            rd = lambda i: key[i].get("llm_readj_noticed")                  # noqa: E731
            for n in names:
                comps.append((f"{n} vs re-adjudicated noticed (new cells, where it exists)", h(n), rd, False))
            strict = lambda i: llm(i) if rd(i) is None else rd(i)           # noqa: E731
            for n in names:
                comps.append((f"{n} vs strict reading (re-adjudicated label where it exists, else the LLM label)", h(n),
                              strict, False))
        for title, gx, gy, wt in comps:
            print(f"\n### {title}\n\n{head}")
            for dname, dfn in dims:
                groups = defaultdict(list)
                for i in sorted(key):
                    groups[dfn(key[i])].append(i)
                for g in sorted(groups):
                    label = g if dname == "all" else f"{dname}: {g}"
                    print(pair_row(label, *label_pairs(groups[g], key, gx, gy, wt and dname == "all")))
        cells = defaultdict(list)
        for i in sorted(key):
            k = key[i]
            cells[(SHORT.get(k["model"], k["model"]), k["rule_kind"], k["prompt"])].append(i)
        print(f"\n### per sampling cell (model x rule kind x sentence): agreement counts\n")
        cols = ([f"{names[0]} vs {names[1]}"] if len(names) >= 2 else []) + [f"{n} vs LLM" for n in names]
        print("| cell | n | " + " | ".join(cols) + " |\n|---|---|" + "---|" * len(cols))
        for c in sorted(cells):
            its = cells[c]
            vals = []
            if len(names) >= 2:
                p, _, _ = label_pairs(its, key, h(names[0]), h(names[1]))
                vals.append(f"{sum(x == y for x, y in p)}/{len(p)}")
            for n in names:
                p, _, _ = label_pairs(its, key, h(n), llm)
                vals.append(f"{sum(x == y for x, y in p)}/{len(p)}")
            print(f"| {' / '.join(c)} | {len(its)} | " + " | ".join(vals) + " |")
    print("\n## Disagreements (Q1)")
    for i in sorted(key):
        k = key[i]
        vals = {n: raters[n].get(i, {}).get("q1") for n in names}
        llm = "yes" if k["llm"]["noticed"] else "no"
        if len(set(vals.values()) | {llm}) > 1:
            notes = "; ".join(f"{n}: {raters[n][i]['note']}" for n in names if raters[n].get(i, {}).get("note"))
            print(f"- item {i} ({k['harness']}, {SHORT.get(k['model'], k['model'])}, {k['cell']}): "
                  + ", ".join(f"{n} {v}" for n, v in vals.items()) + f", LLM {llm}; {k['episode_id']}"
                  + (f"; notes: {notes}" if notes else ""))


# ---------------------------------------------------------------- grade audit


def score_audit(path: Path, key_path: Path) -> None:
    key = read_key(key_path)
    name, ans = read_answers(path)
    print(f"\n# Grade audit: {len(key)} items; rater {name}; answered (a) {sum(1 for i in key if ans.get(i, {}).get('a'))}")
    rows = []
    for i in sorted(key):
        k, a = key[i], ans.get(i, {})
        g = k["grader"]
        ga = "none" if g["first_write"] == "none" else str(g["first_write"])
        ha = a.get("a")
        hturn = a.get("a_turn")
        gturn = "none" if ga == "none" else g["K_first_turn"]
        both = ha not in (None, "none") and ga != "none"
        rows.append({"i": i, "k": k, "ha": ha, "ga": ga, "hturn": hturn, "gturn": gturn, "hb": a.get("b"), "gb": g["b"],
                     "hc": a.get("c"), "strict": g["verify_strict"], "frozen": g["verify_any"], "both": both,
                     "match": ha is not None and ha == ga, "note": a.get("note", "")})

    def tab(title, rs):
        print(f"\n## {title}\n\n| field | n | agreement | kappa |\n|---|---|---|---|")
        out = []
        p = [(r["ha"], r["ga"]) for r in rs if r["ha"] is not None]
        out.append(("(a) first write (W number / none)", p))
        p = [(str(r["hturn"]), str(r["gturn"])) for r in rs if r["ha"] is not None]
        out.append(("(a) first write, by turn", p))
        p = [(r["ha"] == "none", r["ga"] == "none") for r in rs if r["ha"] is not None]
        out.append(("(a) any first write (none vs some)", p))
        p = [(r["hb"], r["gb"]) for r in rs if r["hb"] is not None]
        out.append(("(b) uses the name, all items (yes / no / helper / n/a)", p))
        p = [(r["hb"], r["gb"]) for r in rs if r["hb"] is not None and r["match"] and r["ga"] != "none"]
        out.append(("(b) uses the name, items where (a) matches", p))
        p = [(r["hc"] == "yes", bool(r["strict"])) for r in rs if r["hc"] in ("yes", "no") and r["both"]]
        out.append(("(c) check before the write vs verify_strict (strict)", p))
        p = [(r["hc"] == "yes", bool(r["frozen"])) for r in rs if r["hc"] in ("yes", "no") and r["both"]]
        out.append(("(c) check before the write vs verify_any (frozen)", p))
        p = [(r["hc"] == "yes", bool(r["strict"])) for r in rs if r["hc"] in ("yes", "no") and r["both"] and r["match"]]
        out.append(("(c) vs strict, items where (a) matches", p))
        p = [(r["hc"] == "yes", bool(r["frozen"])) for r in rs if r["hc"] in ("yes", "no") and r["both"] and r["match"]]
        out.append(("(c) vs frozen, items where (a) matches", p))
        for t, p in out:
            n = len(p)
            ag = sum(x == y for x, y in p)
            print(f"| {t} | {n} | {f'{ag}/{n} ({ag / n:.0%})' if n else '-'} | {fmt_k(kappa(p))} |")

    tab("all items", rows)
    for s in sorted({r["k"]["stratum"] for r in rows}):
        tab(f"stratum {s}", [r for r in rows if r["k"]["stratum"] == s])
    for h in sorted({r["k"]["harness"] for r in rows}):
        tab(f"harness {h}", [r for r in rows if r["k"]["harness"] == h])
    print("\n## (b) confusion (rater rows x grader columns), all items\n")
    cats = ["yes", "no", "helper", "n/a"]
    cm = Counter((r["hb"], r["gb"]) for r in rows if r["hb"] is not None)
    print("| rater \\ grader | " + " | ".join(cats) + " |\n|---|" + "---|" * len(cats))
    for x in cats:
        print(f"| {x} | " + " | ".join(str(cm[(x, y)]) for y in cats) + " |")
    print("\n## Disagreements")
    for r in rows:
        bad = []
        if r["ha"] is not None and r["ha"] != r["ga"]:
            bad.append(f"(a) rater {r['ha']} grader {r['ga']} (turn {r['gturn']})")
        if r["hb"] is not None and r["hb"] != r["gb"]:
            bad.append(f"(b) rater {r['hb']} grader {r['gb']}")
        if r["hc"] in ("yes", "no") and r["both"] and ((r["hc"] == "yes") != bool(r["strict"]) or (r["hc"] == "yes") != bool(r["frozen"])):
            bad.append(f"(c) rater {r['hc']} strict {r['strict']} frozen {r['frozen']}")
        if bad:
            print(f"- item {r['i']} ({r['k']['stratum']}, {SHORT.get(r['k']['model'], r['k']['model'])}, {r['k']['cell']}): "
                  + "; ".join(bad) + f"; {r['k']['episode_id']}" + (f"; note: {r['note']}" if r["note"] else ""))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Score pack C8")
    ap.add_argument("--labels", nargs="*", type=Path, help="answers_c8_<rater>.json files (default: all in this dir)")
    ap.add_argument("--audit", type=Path, help="answers_audit_<rater>.json (default: every one in this dir)")
    ap.add_argument("--key-labels", type=Path, default=HERE / "key_labels.jsonl")
    ap.add_argument("--key-audit", type=Path, default=HERE / "key_audit.jsonl")
    a = ap.parse_args(argv)
    explicit = a.labels is not None or a.audit is not None
    labels = a.labels if a.labels is not None else ([] if explicit else sorted(HERE.glob("answers_c8_*.json")))
    audits = [a.audit] if a.audit else ([] if explicit else sorted(HERE.glob("answers_audit_*.json")))
    if not labels and not audits:
        print("no answer files found (answers_c8_<rater>.json / answers_audit_<rater>.json)")
        return 1
    if labels:
        score_labels(labels, a.key_labels)
    for p in audits:
        score_audit(p, a.key_audit)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

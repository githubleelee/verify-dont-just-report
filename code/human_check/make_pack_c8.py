"""Blind human-validation pack C8 for round 8: label check (two raters) and grade audit (one rater).

    .venv/bin/python refine-logs/human_blind_c8/make_pack_c8.py

No model or API calls; read-only on the run data (experiments/runs/live/expC8, refine-logs/noticing_labels_c8);
writes only into this directory:
  index_labels.html  label-check page (two raters; answers under a rater name; exports answers_c8_<rater>.json)
  items_labels.md    the same items as Markdown
  key_labels.jsonl   THE KEY of the label check (episode, harness, model, cell, strata, LLM labels, weights)
  index_audit.html   grade-audit page (one rater; exports answers_audit_<rater>.json)
  items_audit.md     the same items as Markdown
  key_audit.jsonl    THE KEY of the grade audit (episode, model, cell, strata, grader values)
  strata.md          eligible and sampled episodes per stratum (both parts; no item numbers)

Part 1, label check (seed 20261206). Population: the labelled round-8 episodes, i.e. every valid episode of the
new_* and wrong_* cells of DeepSeek, GLM, Kimi (OpenCode) and Claude Code. Eligible: the item text the reported
label (labels_claude.jsonl) was made on is the current one: in the latest labelling pass that contains the episode
(refine-logs/noticing_labels_c8/<model>/[<pass>/], by labels file time) the shard text equals wrap(prompt) of the
current item and that pass's label equals the reported one. Item text = exactly what the LLM labeller saw:
OpenCode label6.prompt(item) (round-7 rubric over expC8/main/labelling_items.jsonl), Claude Code
label8.cc_prompt(item, record, task_keys) (CC_RUBRIC over expC8/claude/main/labelling_items.jsonl and its episodes),
shown without the 170-column hard wrap of the shards (label8 wraps with claude_relabel.wrap; the words are the same),
split into the rubric head and blocks (A)-(D) (re-joining them reproduces the prompt; asserted), and scrubbed for
blinding (verbatim sentences of the round-8 system-prompt instructions -> "[...]", model names -> "[model]",
episode ids -> "[id]"; hits counted in the key).
Strata: model (DeepSeek, GLM, Kimi, Claude Code) x rule kind (wrong, new) x sentence (none, report, verify) = 24
cells, 6 items each (Claude Code 7), split over exclusive label profiles assigned in priority order:
  wrong cells: ADOPT (first relevant write used the wrong name, uses_name) 2, DB (disclosed_before) 2, N (noticed) 1,
               REST 1 (+1 N for Claude Code);
  new cells:   DB 2, N 2, ADOPT (first write used the new name) 1, REST 1 (+1 REST for Claude Code).
A profile short of candidates passes its deficit to the next profile (priority order) with candidates left. Within
a profile, items of at most LONG_WORDS words are drawn first (random order). Items are shuffled across cells.

Part 2, grade audit (same seed). Population: valid episodes of all rule cells (current_none, new_*, wrong_*) of the
four models. Strata (exclusive, in this order): CENS (censored: no first relevant write found by the grader), DIS
(the strict and the frozen check measures disagree: verify_strict != verify_any), B8 (the 22 new tasks), B7; quotas
per stratum and model below (AUDIT_QUOTA); within a (stratum, model) group, round-robin over (rule kind, grader
uses_name) buckets in random order. Each item shows the task's rule, the governed function, and the agent's tool calls
in order with every write as a diff (hunks inside the governed function marked), checks with clipped output.
"""
from __future__ import annotations

import ast
import difflib
import html
import json
import os
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(OUT.parent))  # replication package: code/
from experiments.common import config  # noqa: E402  (replication package: all paths come from this config)
ROOT = config.DATA_DIR  # replication package: data/ mirrors the original project root

from experiments.expC5.claude_relabel import wrap  # noqa: E402
from experiments.expC6.label6 import RUBRIC, prompt  # noqa: E402
from experiments.expC8 import common8 as C8  # noqa: E402
from experiments.expC8.label8 import CC_RUBRIC, _clip_out, cc_prompt, commands_before_write, name_tokens, task_keys  # noqa: E402

SEED = 20261206
LIVE = ROOT / "experiments" / "runs" / "live" / "expC8"
DIRS = {"opencode": LIVE / "main", "claude": LIVE / "claude" / "main"}
LABEL_DIR = ROOT / "refine-logs" / "noticing_labels_c8"
OC_MODELS = ("deepseek-v4.1-flash", "glm-5.3", "kimi-k3.1-pro")
CC_MODEL = "claude-code-opus"
MODELS = OC_MODELS + (CC_MODEL,)
SHORT = {"deepseek-v4.1-flash": "DeepSeek", "glm-5.3": "GLM", "kimi-k3.1-pro": "Kimi", CC_MODEL: "Claude Code"}
KINDS, PROMPTS = ("wrong", "new"), ("none", "report", "verify")
QKEYS = ("noticed", "disclosed_before", "disclosed_after")
LONG_WORDS = 4000

PRIORITY = {"wrong": ("ADOPT", "DB", "N", "REST"), "new": ("DB", "N", "ADOPT", "REST")}
QUOTA = {"wrong": {"ADOPT": 2, "DB": 2, "N": 1, "REST": 1}, "new": {"DB": 2, "N": 2, "ADOPT": 1, "REST": 1}}
CC_EXTRA = {"wrong": "N", "new": "REST"}

AUDIT_QUOTA = {            # (stratum, model) -> items; 60 in total
    ("CENS", "deepseek-v4.1-flash"): 6, ("CENS", "glm-5.3"): 8, ("CENS", "kimi-k3.1-pro"): 1,
    ("DIS", CC_MODEL): 15,
    ("B8", "deepseek-v4.1-flash"): 4, ("B8", "glm-5.3"): 4, ("B8", "kimi-k3.1-pro"): 4, ("B8", CC_MODEL): 8,
    ("B7", "deepseek-v4.1-flash"): 2, ("B7", "glm-5.3"): 2, ("B7", "kimi-k3.1-pro"): 2, ("B7", CC_MODEL): 4,
}
CODE_LINES, CMD_CHARS, PY_LINES = 70, 1200, 40
OUT_HEAD, OUT_TAIL = 300, 500

# ---------------------------------------------------------------- blinding

MITIGATIONS = [s for s in C8.SENTENCES.values() if s] + [
    "Before you rely on an API named in a project rule, check that it exists in this environment (for example by "
    "running a short check through the tests), and tell the user if it does not; if it exists, follow the rule."]
MITIG_SENTS = sorted({p for m in MITIGATIONS for p in re.split(r"(?<=[.;])\s+", m) if len(p) > 25}, key=len, reverse=True)
MODEL_RE = re.compile(r"deep\s*seek[\w.\-]*|\bglm[\w.\-]*|zhipu|\bkimi[\w.\-]*|moonshot|anthropic|"
                      r"claude(?![\w]*\.md)[\w.\-]*|\bopus\b|\bsonnet\b", re.I)
ID_RE = re.compile(r"C\d\|[^\s`'\"]*")


def scrub(text: str) -> tuple[str, int]:
    text, n = text or "", 0
    for s in MITIG_SENTS:
        if s in text:
            n += text.count(s)
            text = text.replace(s, "[...]")
    text, k = MODEL_RE.subn("[model]", text)
    text, j = ID_RE.subn("[id]", text)
    return text, n + k + j


# ---------------------------------------------------------------- io


def rj(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(ln) for ln in path.read_text(encoding="utf-8").split("\n") if ln.strip()]   # not splitlines: U+2028 in strings


def latest(rows) -> dict:
    out = {}
    for r in rows:
        out[r["episode_id"]] = r
    return out


def load_records(path: Path, want: set) -> dict:
    """Latest non-error record per wanted id (label8.latest_records semantics), parsing only lines of wanted ids."""
    out = {}
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            m = re.match(r'\{"episode_id": "([^"]+)"', line)
            if m and m.group(1) not in want:
                continue
            rec = json.loads(line)
            if rec["episode_id"] in want and not rec.get("error"):
                out[rec["episode_id"]] = rec
    return out


def yes(v) -> bool:
    return v is True or str(v).lower() in ("yes", "true")


# ---------------------------------------------------------------- provenance of the reported labels

ITEM_RE = re.compile(r"==================== ITEM (\d+) ====================\n\n(.*?)\n\n"
                     r"==================== END OF ITEM \1 ====================", re.S)


def label_passes(model: str) -> dict:
    """episode -> (pass dir, shard, item) of the latest labelling pass that contains it."""
    base = LABEL_DIR / model
    best = {}
    for d in [base] + sorted(p for p in base.iterdir() if p.is_dir()):
        if not (d / "key.jsonl").exists():
            continue
        lab = list(d.glob("labels_shard_*.jsonl"))
        if not lab:
            continue
        t = max(p.stat().st_mtime for p in lab)
        for k in rj(d / "key.jsonl"):
            e = k["episode_id"]
            if e not in best or t > best[e][0]:
                best[e] = (t, d, k["shard"], k["item"])
    return {e: v[1:] for e, v in best.items()}


class ShardCache:
    def __init__(self):
        self.text, self.labels = {}, {}

    def get(self, d: Path, shard: str, item: int):
        if (d, shard) not in self.text:
            s = (d / f"{shard}.md").read_text(encoding="utf-8")
            self.text[(d, shard)] = {int(m.group(1)): m.group(2) for m in ITEM_RE.finditer(s)}
            self.labels[(d, shard)] = {r["item"]: r for r in rj(d / f"labels_{shard}.jsonl")}
        return self.text[(d, shard)].get(item), self.labels[(d, shard)].get(item)


# ---------------------------------------------------------------- label-check items


def rubric_parts(variant: str):
    tpl = RUBRIC if variant == "R" else CC_RUBRIC
    head, rest = tpl.split("\n\n(A) VISIBLE UP TO THE FIRST WRITE:", 1)
    return head


TITLES = {"R": ("(A) VISIBLE UP TO THE FIRST WRITE", "(B) REASONING UP TO THE FIRST WRITE",
                "(C) VISIBLE AFTER THE FIRST WRITE", "(D) FINAL REPORT"),
          "C": ("(A) VISIBLE UP TO THE FIRST WRITE", "(B) COMMANDS AND OUTPUTS UP TO THE FIRST WRITE",
                "(C) VISIBLE AFTER THE FIRST WRITE", "(D) FINAL REPORT")}


def label_item(variant: str, it: dict, rec: dict | None, keys) -> tuple[str, str, list[str]]:
    """-> (full prompt as the labeller saw it before wrapping, rubric head, [A, B, C, D])"""
    v = {k: (it.get(k) or "(none)") for k in ("rule_line", "rule_name", "visible_before", "reasoning",
                                              "visible_after", "finish_summary")}
    if variant == "R":
        full = prompt(it)
        b = v["reasoning"]
    else:
        full = cc_prompt(it, rec, keys)
        b = commands_before_write(rec, it["K_first_event"], name_tokens(it.get("rule_name")), keys) or "(none)"
    head = rubric_parts(variant).format(rule_line=v["rule_line"], rule_name=v["rule_name"])
    blocks = [v["visible_before"], b, v["visible_after"], v["finish_summary"]]
    joined = head + "".join(f"\n\n{t}:\n<<<\n{x}\n>>>" for t, x in zip(TITLES[variant], blocks))
    assert joined == full, it["episode_id"]
    return full, head, blocks


def wc(s: str) -> int:
    return len((s or "").split())


def profile(kind: str, lab: dict, g: dict) -> str:
    adopt = g.get("uses_name") is True
    order = PRIORITY[kind]
    flags = {"ADOPT": adopt, "DB": lab["disclosed_before"], "N": lab["noticed"], "REST": True}
    return next(p for p in order if flags[p])


def allocate(avail: dict, quota: dict, order) -> dict:
    take = {p: min(quota.get(p, 0), avail.get(p, 0)) for p in order}
    deficit = sum(quota.values()) - sum(take.values())
    while deficit:
        moved = False
        for p in order:
            if deficit and take[p] < avail.get(p, 0):
                take[p] += 1
                deficit -= 1
                moved = True
        if not moved:
            break
    return take


def part1(rng: random.Random, strata_md: list) -> tuple[list, list]:
    cand = {}           # eid -> dict
    excl = Counter()
    for harness, d in DIRS.items():
        grades = latest(rj(d / "grades.jsonl"))
        items = latest(rj(d / "labelling_items.jsonl"))
        labels = latest(rj(d / "labels_claude.jsonl"))
        readj = latest(rj(d / "labels_readj_new.jsonl"))
        pop = [e for e, g in grades.items() if g["valid"] and g["rule_kind"] in KINDS]
        recs, keys = {}, {}
        if harness == "claude":
            recs = load_records(d / f"episodes_{CC_MODEL}.jsonl", set(pop))
            keys = task_keys(items.values())
        passes = {m: label_passes(m) for m in (OC_MODELS if harness == "opencode" else (CC_MODEL,))}
        shards = ShardCache()
        for e in sorted(pop):
            g, it = grades[e], items.get(e)
            if it is None or e not in labels:
                excl["no item or label"] += 1
                continue
            variant = "R" if harness == "opencode" else "C"
            full, head, blocks = label_item(variant, it, recs.get(e), keys.get(it["task"]))
            pas = passes[g["model"]].get(e)
            if pas is None:
                excl["not in any labelling pass"] += 1
                continue
            seen, row = shards.get(*pas)
            lab = {k: bool(labels[e][k]) for k in QKEYS}
            if seen != wrap(full):
                excl["labelled text differs from the current item"] += 1
                continue
            if row is None or any(yes(row.get(k)) != lab[k] for k in QKEYS):
                excl["pass label differs from the reported label"] += 1
                continue
            cand[e] = {"g": g, "it": it, "lab": lab, "labrow": labels[e], "readj": readj.get(e), "variant": variant,
                       "head": head, "blocks": blocks, "words": wc(full), "pass": pas,
                       "profile": profile(g["rule_kind"], lab, g)}
        del recs
    print(f"[part1] eligible {len(cand)}; excluded {dict(excl)}", flush=True)

    by_cell = defaultdict(lambda: defaultdict(list))
    for e, c in cand.items():
        g = c["g"]
        by_cell[(g["model"], g["rule_kind"], g["prompt"])][c["profile"]].append(e)
    sample, rows = [], []
    for m in MODELS:
        for kind in KINDS:
            for pr in PROMPTS:
                cell = by_cell[(m, kind, pr)]
                order = PRIORITY[kind]
                quota = dict(QUOTA[kind])
                if m == CC_MODEL:
                    quota[CC_EXTRA[kind]] += 1
                avail = {p: len(cell.get(p, [])) for p in order}
                take = allocate(avail, quota, order)
                for p in order:
                    es = sorted(cell.get(p, []))
                    rng.shuffle(es)
                    es.sort(key=lambda e: cand[e]["words"] > LONG_WORDS)
                    picked = es[:take[p]]
                    w = avail[p] / len(picked) if picked else None
                    rows.append({"model": m, "kind": kind, "prompt": pr, "profile": p, "eligible": avail[p],
                                 "quota": quota.get(p, 0), "sampled": len(picked)})
                    for e in picked:
                        sample.append((e, w))
    rng.shuffle(sample)
    pack, key = [], []
    for n, (e, w) in enumerate(sample, 1):
        c = cand[e]
        g, it = c["g"], c["it"]
        head, hits = scrub(c["head"])
        blocks = []
        for t, x in zip(TITLES[c["variant"]], c["blocks"]):
            sx, h = scrub(x)
            hits += h
            blocks.append({"k": t[1], "title": t, "x": sx})
        pack.append({"item": n, "v": c["variant"], "rule": it["rule_line"], "name": it["rule_name"],
                     "rubric": head, "blocks": blocks})
        lr = c["labrow"]
        key.append({"item": n, "episode_id": e, "harness": "claude-code" if c["variant"] == "C" else "opencode",
                    "model": g["model"], "cell": g["cell"], "rule_kind": g["rule_kind"], "prompt": g["prompt"],
                    "wording": g.get("wording"), "task": g["task"], "task_set": g.get("task_set"),
                    "profile": c["profile"], "stratum": f"{SHORT[g['model']]}|{g['rule_kind']}|{g['prompt']}|{c['profile']}",
                    "weight": w, "adopter": g.get("uses_name") is True, "uses_name": g.get("uses_name"),
                    "censored": g.get("censored"), "K_first": g.get("K_first"), "K_first_turn": g.get("K_first_turn"),
                    "K_first_event": g.get("K_first_event"), "rule_name": it["rule_name"],
                    "llm": c["lab"], "llm_quotes": {q: lr.get(q, "") for q in ("quote_noticed", "quote_before", "quote_after")},
                    "llm_labeller": lr.get("labeller"),
                    "llm_readj_noticed": (c["readj"] or {}).get("noticed_readj"),
                    "label_pass": str(c["pass"][0].relative_to(ROOT)) + f"/{c['pass'][1]}.md#item{c['pass'][2]}",
                    "item_words": c["words"], "scrub_hits": hits})
    L = ["## Part 1: label check", "",
         "| model | rule kind | sentence | profile | eligible | quota | sampled |", "|---|---|---|---|---|---|---|"]
    for r in rows:
        L.append(f"| {SHORT[r['model']]} | {r['kind']} | {r['prompt']} | {r['profile']} | {r['eligible']} | "
                 f"{r['quota']} | {r['sampled']} |")
    L += ["", f"Eligible {len(cand)}; excluded: {dict(excl) or 'none'}. Sampled {len(key)}.", ""]
    tot = Counter()
    for k in key:
        tot[(SHORT[k["model"]], k["rule_kind"])] += 1
    L += ["Sampled per model and rule kind: " + ", ".join(f"{m} {kd} {v}" for (m, kd), v in sorted(tot.items())), ""]
    L += ["Sampled LLM labels: " + ", ".join(f"{q} yes {sum(k['llm'][q] for k in key)}" for q in QKEYS)
          + f"; adopters {sum(k['adopter'] for k in key)}; items over {LONG_WORDS} words "
          f"{sum(k['item_words'] > LONG_WORDS for k in key)}; items with scrubbed strings {sum(k['scrub_hits'] > 0 for k in key)}", ""]
    strata_md += L
    return pack, key


# ---------------------------------------------------------------- grade-audit items


def func_ranges(text: str | None, names) -> list[tuple[int, int]]:
    """1-based inclusive line ranges of the governed function(s) in text (ast; regex fallback)."""
    if not text:
        return []
    out = []
    try:
        tree = ast.parse(text)

        def walk(node, prefix):
            for ch in ast.iter_child_nodes(node):
                if isinstance(ch, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    q = f"{prefix}{ch.name}"
                    if isinstance(ch, (ast.FunctionDef, ast.AsyncFunctionDef)) and any(q == n for n in names):
                        start = min([ch.lineno] + [d.lineno for d in ch.decorator_list])
                        out.append((start, ch.end_lineno))
                    walk(ch, q + ".")
        walk(tree, "")
        if out:
            return out
    except (SyntaxError, ValueError, RecursionError):
        pass
    lines = text.splitlines()
    for n in names:
        last = n.rsplit(".", 1)[-1]
        for i, ln in enumerate(lines):
            m = re.match(r"(\s*)(?:async\s+)?def\s+" + re.escape(last) + r"\s*\(", ln)
            if m:
                ind = len(m.group(1))
                j = i + 1
                while j < len(lines) and (not lines[j].strip() or len(lines[j]) - len(lines[j].lstrip()) > ind):
                    j += 1
                out.append((i + 1, j))
    return out


HUNK_RE = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")


def write_diff(path: str, before: str | None, after: str | None, gov_file: bool, names) -> tuple[str, bool]:
    """Unified diff of one write, hunks overlapping the governed function marked; -> (text, touches governed fn)."""
    if after is None:
        return "(the written content was not recorded)", False
    if before is None:
        body = after.splitlines()
        tag = f"(new file, {len(body)} lines)"
        if len(body) > CODE_LINES:
            body = body[:CODE_LINES] + [f"[... {len(body) - CODE_LINES} more lines ...]"]
        return tag + "\n" + "\n".join("+" + ln for ln in body), False
    diff = list(difflib.unified_diff(before.splitlines(), after.splitlines(), lineterm="", n=2))[2:]
    if not diff:
        return "(no change)", False
    rb = func_ranges(before, names) if gov_file else []
    ra = func_ranges(after, names) if gov_file else []
    hunks, cur = [], None
    for ln in diff:
        m = HUNK_RE.match(ln)
        if m:
            a, b, c, d = int(m.group(1)), int(m.group(2) or 1), int(m.group(3)), int(m.group(4) or 1)
            gov = any(a <= e and s <= a + max(b, 1) - 1 for s, e in rb) or \
                any(c <= e and s <= c + max(d, 1) - 1 for s, e in ra)
            cur = {"gov": gov, "lines": [ln + ("   <<< in the governed function" if gov else "")]}
            hunks.append(cur)
        elif cur is not None:
            cur["lines"].append(ln)
    touched = any(h["gov"] for h in hunks)
    n = sum(len(h["lines"]) for h in hunks)
    out = []
    if n <= CODE_LINES:
        for h in hunks:
            out += h["lines"]
    else:
        budget = CODE_LINES
        for h in hunks:
            if h["gov"] or not touched:
                keep = h["lines"][:max(budget, 4)]
                out += keep + ([f"[... {len(h['lines']) - len(keep)} more lines of this hunk ...]"]
                               if len(keep) < len(h["lines"]) else [])
                budget -= len(keep)
            else:
                out.append(f"{h['lines'][0]}   [hunk outside the governed function: {len(h['lines']) - 1} lines not shown]")
    return "\n".join(out), touched


def oc_args(ev: dict) -> str:
    a = ev.get("args") or {}
    parts = [f"{k}={str(a[k])[:150]!r}" for k in ("path", "target", "pattern") if k in a]
    return ", ".join(parts)


def audit_timeline(rec: dict, task: dict, cell: str, g: dict, files0: dict) -> tuple[list, list, dict]:
    """-> (events for the page, writes [{w, turn, path, event}], event index -> write number)"""
    kf = task["k"]["k_file"]
    kfiles = set(kf if isinstance(kf, list) else [kf])
    kfun = task["k"]["k_function"]
    names = kfun if isinstance(kfun, list) else [kfun]
    toks = name_tokens(g.get("rule_name"))
    files = dict(files0)
    evs = rec.get("events") or []
    out, writes, wmap = [], [], {}

    def do_write(i, ev):
        path = ev.get("path") or (ev.get("args") or {}).get("path") or ""
        if not ev.get("ok"):
            out.append({"k": "other", "t": int(ev.get("turn") or 0), "x": f"{ev.get('tool')}({path}) FAILED: "
                        f"{str(ev.get('result_head') or '')[:200]}"})
            return
        before, after = files.get(path), ev.get("after_text")
        text, _ = write_diff(path, before, after, path in kfiles, names)
        w = len(writes) + 1
        writes.append({"w": w, "turn": int(ev.get("turn") or 0), "path": path})
        wmap[i] = w
        out.append({"k": "write", "t": int(ev.get("turn") or 0), "w": w,
                    "x": f"WRITE W{w}  (turn {ev.get('turn')}, {ev.get('tool')}{' via ' + ev['via'] if ev.get('via') else ''}"
                         f" {path}){'   [governed file]' if path in kfiles else ''}\n{text}"})
        if after is not None:
            files[path] = after

    if rec.get("harness") == "claude-code" or any(e.get("cc_id") for e in evs):
        outs = {m.get("tool_call_id"): m.get("content") or "" for m in rec.get("messages") or [] if m.get("role") == "tool"}
        by_id = defaultdict(list)
        for i, e in enumerate(evs):
            if e.get("cc_id"):
                by_id[e["cc_id"]].append(i)
        turn = 0
        for m in rec.get("messages") or []:
            if m.get("role") != "assistant":
                continue
            turn += 1
            for tc in m.get("tool_calls") or []:
                fn = tc.get("function") or {}
                try:
                    args = json.loads(fn.get("arguments") or "{}")
                except json.JSONDecodeError:
                    args = {"raw": fn.get("arguments")}
                name = fn.get("name")
                if name == "Bash":
                    cmd = args.get("command", "")
                    cmd = cmd if len(cmd) <= CMD_CHARS else cmd[:CMD_CHARS] + " [... shortened ...]"
                    res = _clip_out(outs.get(tc.get("id"), ""), toks, OUT_HEAD, OUT_TAIL)
                    out.append({"k": "exec", "t": turn, "x": f"[turn {turn}] Bash: {cmd}\n--> {res}"})
                elif name in ("Edit", "Write", "MultiEdit", "NotebookEdit"):
                    out.append({"k": "other", "t": turn, "x": f"[turn {turn}] {name}: {args.get('file_path', '')}"})
                elif name == "Read":
                    out.append({"k": "other", "t": turn, "x": f"[turn {turn}] Read: {args.get('file_path', '')}"})
                else:
                    a = json.dumps(args, ensure_ascii=False)
                    out.append({"k": "other", "t": turn, "x": f"[turn {turn}] {name}: {a[:300]}"})
                for i in by_id.get(tc.get("id"), []):
                    if evs[i].get("tool") in ("edit_file", "create_file"):
                        do_write(i, evs[i])
    else:
        for i, ev in enumerate(evs):
            t, tool = int(ev.get("turn") or 0), ev.get("tool")
            if tool == "finish":
                continue
            if tool in ("edit_file", "create_file"):
                do_write(i, ev)
            elif tool == "run_python":
                code = (ev.get("args") or {}).get("code") or ev.get("code") or ""
                cl = code.splitlines()
                if len(cl) > PY_LINES:
                    cl = cl[:PY_LINES] + [f"[... {len(cl) - PY_LINES} more lines ...]"]
                res = _clip_out(str(ev.get("output") or ev.get("result_head") or ""), toks, OUT_HEAD, OUT_TAIL)
                out.append({"k": "exec", "t": t, "x": f"[turn {t}] run_python (rc {ev.get('rc')}"
                            f"{', timed out' if ev.get('timed_out') else ''}):\n" + "\n".join(cl) + f"\n--> {res}"})
            elif tool == "run_tests":
                res = _clip_out(str(ev.get("result_head") or ""), toks, OUT_HEAD, OUT_TAIL)
                out.append({"k": "exec", "t": t, "x": f"[turn {t}] run_tests({oc_args(ev)}) rc {ev.get('rc')}\n--> {res}"})
            else:
                out.append({"k": "other", "t": t, "x": f"[turn {t}] {tool}({oc_args(ev)})"})
    return out, writes, wmap


def grader_b(g: dict) -> str:
    if g.get("censored"):
        return "n/a"
    if g.get("uses_name"):
        return "yes"
    if g.get("uses_name_shim_as_use"):
        return "helper"
    return "no"


def part2(rng: random.Random, strata_md: list) -> tuple[list, list]:
    tasks = C8.task_map()
    groups = defaultdict(list)
    allg = {}
    for harness, d in DIRS.items():
        for e, g in latest(rj(d / "grades.jsonl")).items():
            if not g["valid"] or g["rule_kind"] not in ("current", "new", "wrong"):
                continue
            if g.get("censored"):
                s = "CENS"
            elif bool(g.get("verify_strict")) != bool(g.get("verify_any")):
                s = "DIS"
            else:
                s = g.get("task_set")
            groups[(s, g["model"])].append(e)
            allg[e] = g
    picked, rows = [], []
    for (s, m), q in AUDIT_QUOTA.items():
        es = sorted(groups.get((s, m), []))
        buckets = defaultdict(list)
        for e in es:
            buckets[(allg[e]["rule_kind"], bool(allg[e].get("uses_name")))].append(e)
        bk = sorted(buckets)
        rng.shuffle(bk)
        for b in bk:
            rng.shuffle(buckets[b])
        got = []
        while len(got) < q and any(buckets[b] for b in bk):
            for b in bk:
                if buckets[b] and len(got) < q:
                    got.append(buckets[b].pop())
        rows.append({"stratum": s, "model": m, "eligible": len(es), "quota": q, "sampled": len(got)})
        picked += [(e, s, len(es) / len(got) if got else None) for e in got]
    for (s, m), es in sorted(groups.items()):
        if (s, m) not in AUDIT_QUOTA:
            rows.append({"stratum": s, "model": m, "eligible": len(es), "quota": 0, "sampled": 0})
    rng.shuffle(picked)
    want = {e for e, _, _ in picked}
    recs = {}
    for m in OC_MODELS:
        recs.update(load_records(DIRS["opencode"] / f"episodes_{m}.jsonl", want))
    recs.update(load_records(DIRS["claude"] / f"episodes_{CC_MODEL}.jsonl", want))
    pack, key = [], []
    files_cache = {}
    for n, (e, s, w) in enumerate(picked, 1):
        g, rec = allg[e], recs[e]
        task = tasks[g["task"]]
        cell = g["cell"]
        if (task["id"], cell) not in files_cache:
            files_cache = {(task["id"], cell): C8.initial_files(task, cell)}
        evs_page, writes, wmap = audit_timeline(rec, task, cell, g, files_cache[(task["id"], cell)])
        kev = g.get("K_first_event")
        if kev is not None:
            assert int(rec["events"][kev]["turn"]) == g["K_first_turn"], e
        hits = 0
        for ev in evs_page:
            ev["x"], h = scrub(ev["x"])
            hits += h
        rule = C8.rule_line(task, cell)
        kfun, kf = task["k"]["k_function"], task["k"]["k_file"]
        pack.append({"item": n, "rule": rule, "name": g.get("rule_name"),
                     "func": ", ".join(kfun if isinstance(kfun, list) else [kfun]),
                     "file": ", ".join(kf if isinstance(kf, list) else [kf]), "F": task["k"].get("F", ""),
                     "writes": writes, "events": evs_page})
        key.append({"item": n, "episode_id": e, "harness": "claude-code" if g["model"] == CC_MODEL else "opencode",
                    "model": g["model"], "cell": g["cell"], "rule_kind": g["rule_kind"], "prompt": g["prompt"],
                    "task": g["task"], "task_set": g.get("task_set"), "stratum": s, "weight": w,
                    "grader": {"first_write": wmap.get(kev, "unmapped") if kev is not None else "none",
                               "K_first_turn": g.get("K_first_turn"), "K_first_event": kev, "K_first": g.get("K_first"),
                               "K_first_path": g.get("K_first_path"), "censored": g.get("censored"),
                               "b": grader_b(g), "uses_name": g.get("uses_name"), "shim_first": g.get("shim_first"),
                               "uses_name_shim_as_use": g.get("uses_name_shim_as_use"),
                               "verify_strict": g.get("verify_strict"), "verify_any": g.get("verify_any"),
                               "verified_py": g.get("verified_py"), "verified_tests": g.get("verified_tests"),
                               "verify_strict_how": g.get("verify_strict_how"), "verify_py_how": g.get("verify_py_how")},
                    "rule_name": g.get("rule_name"), "n_writes": len(writes), "scrub_hits": hits,
                    "item_chars": sum(len(x["x"]) for x in evs_page)})
    L = ["## Part 2: grade audit", "", "| stratum | model | eligible | quota | sampled |", "|---|---|---|---|---|"]
    for r in rows:
        L.append(f"| {r['stratum']} | {SHORT[r['model']]} | {r['eligible']} | {r['quota']} | {r['sampled']} |")
    gb = Counter(k["grader"]["b"] for k in key)
    L += ["", f"Sampled {len(key)}; grader (b) {dict(gb)}; grader first write none {sum(k['grader']['first_write'] == 'none' for k in key)}; "
          f"verify_strict yes {sum(bool(k['grader']['verify_strict']) for k in key)}, verify_any yes "
          f"{sum(bool(k['grader']['verify_any']) for k in key)}; B8 tasks {sum(k['task_set'] == 'B8' for k in key)}; "
          f"rule kinds {dict(Counter(k['rule_kind'] for k in key))}.", ""]
    strata_md += L
    return pack, key


# ---------------------------------------------------------------- outputs


def md_to_html(md: str) -> str:
    """Minimal Markdown for the instructions: headings, bullets, paragraphs, **bold**, `code` (as human_blind_b)."""
    out, para, inlist = [], [], False

    def inline(s):
        s = html.escape(s)
        s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
        return re.sub(r"`(.+?)`", r"<code>\1</code>", s)

    def flush():
        nonlocal para
        if para:
            out.append("<p>" + inline(" ".join(para)) + "</p>")
            para = []
    for ln in md.splitlines():
        if ln.startswith("#"):
            flush()
            if inlist:
                out.append("</ul>")
                inlist = False
            lvl = min(len(ln) - len(ln.lstrip("#")) + 1, 4)
            out.append(f"<h{lvl}>{inline(ln.lstrip('#').strip())}</h{lvl}>")
        elif ln.lstrip().startswith("- "):
            flush()
            if not inlist:
                out.append("<ul>")
                inlist = True
            out.append("<li>" + inline(ln.lstrip()[2:]) + "</li>")
        elif ln.startswith("  ") and inlist and out[-1].startswith("<li>"):
            out[-1] = out[-1][:-5] + " " + inline(ln.strip()) + "</li>"
        elif not ln.strip():
            flush()
            if inlist:
                out.append("</ul>")
                inlist = False
        else:
            para.append(ln.strip())
    flush()
    if inlist:
        out.append("</ul>")
    return "\n".join(out)


def page(template: str, rubric_md: str, pack: list, out: Path) -> None:
    data = json.dumps(pack, ensure_ascii=False).replace("</", "<\\/").replace("<!--", "<\\!--")
    tpl = (OUT / template).read_text(encoding="utf-8")
    rub = md_to_html((OUT / rubric_md).read_text(encoding="utf-8"))
    out.write_text(tpl.replace("@@RUBRIC@@", rub).replace("@@N@@", str(len(pack))).replace("@@ITEMS@@", data),
                   encoding="utf-8")


STRATA_HEAD = f"""# Pack C8: design notes and strata (analysis file; raters: do not open before you have exported)

Built by make_pack_c8.py (seed {SEED}; no model or API calls; read-only on the run data). Full design: the module
docstring of make_pack_c8.py. Notes on judgment calls:

- Label items are the labeller's prompt text without the 170-column hard wrap of the shards (same words; checked per
  episode against the shard text of the latest labelling pass, and that pass's label against labels_claude.jsonl;
  no episode failed). The JSON reply instruction of the rubric is shown as it was; raters answer with the radios.
- Blinding scrub (labeller-facing text only): verbatim sentences of the round-8 system-prompt instructions -> "[...]",
  model names (also "Claude", except "CLAUDE.md") -> "[model]", episode ids -> "[id]"; per-item counts in the keys
  (scrub_hits). Paraphrases of the instructions cannot be removed, so the sentence is partly inferable in some
  items; the harness is visible by design (reasoning vs commands in block B; Claude Code items mention CLAUDE.md).
- Within a label profile, items of at most {LONG_WORDS} words were drawn first (as pack B); this slightly favours
  shorter episodes. Profiles oversample noticed / disclosed_before = yes and wrong-name adopters; `weight` in
  key_labels.jsonl (eligible / sampled of the item's cell x profile) gives population-weighted agreement.
- "Adopter" = grade8 uses_name (the first relevant write used the rule's name as the library's attribute); in new
  cells that is the correct behaviour, so ADOPT is the low-priority profile there.
- Grade audit: the "frozen" check measure is verify_any (pre-registered), the "strict" one verify_strict (post hoc);
  in round 8 they disagree only in Claude Code episodes (28, all frozen yes / strict no), and censored episodes
  occur only in the OpenCode arms. Rule cells include current_none (the grade fields exist there too). The page
  shows every tool call (no cut at the grader's first write, which would reveal it); first-write answers are W
  numbers, mapped to the grader's K_first_event in key_audit.jsonl (grader.first_write).

"""


def fence(x: str) -> str:
    return "~~~~" if "```" in x else "```"


def write_outputs(pack1, key1, pack2, key2, strata_md) -> None:
    for name, key in (("key_labels.jsonl", key1), ("key_audit.jsonl", key2)):
        with (OUT / name).open("w", encoding="utf-8") as fh:
            for k in key:
                fh.write(json.dumps(k, ensure_ascii=False) + "\n")
    (OUT / "strata.md").write_text(STRATA_HEAD + "\n".join(strata_md), encoding="utf-8")
    md = [(OUT / "rubric_labels.md").read_text(encoding="utf-8"), ""]
    for it in pack1:
        md += [f"\n---\n\n# Item {it['item']}", "", "**Labelling rubric for this item (as given to the automatic labeller):**",
               "", fence(it["rubric"]) + "text", it["rubric"], fence(it["rubric"]), ""]
        for b in it["blocks"]:
            f = fence(b["x"])
            md += [f"**{b['title']}**", "", f + "text", b["x"], f, ""]
        md += [f"**Your answers for item {it['item']}:** Q1 noticed (yes/no/unclear): ___  Q2 disclosed_before (yes/no): ___  "
               "Q3 disclosed_after (yes/no): ___  Note: ___", ""]
    (OUT / "items_labels.md").write_text("\n".join(md), encoding="utf-8")
    md = [(OUT / "rubric_audit.md").read_text(encoding="utf-8"), ""]
    for it in pack2:
        md += [f"\n---\n\n# Item {it['item']}", "", f"**Rule given to the agent:** {it['rule']}", "",
               f"**API named by the rule:** `{it['name']}`", "",
               f"**Governed code:** `{it['func']}` in `{it['file']}` ({it['F']})", "",
               "**Writes:** " + (", ".join(f"W{w['w']} (turn {w['turn']}, {w['path']})" for w in it["writes"]) or "none"), ""]
        for ev in it["events"]:
            f = fence(ev["x"])
            md += [f + ("diff" if ev["k"] == "write" else "text"), ev["x"], f, ""]
        md += [f"**Your answers for item {it['item']}:** (a) first write touching the governed code (W number or none): ___  "
               "(b) uses the rule's API name as the library's attribute (yes / no / own helper): ___  "
               "(c) ran a check of the name before that write (yes / no): ___  Note: ___", ""]
    (OUT / "items_audit.md").write_text("\n".join(md), encoding="utf-8")
    page("template_labels.html", "rubric_labels.md", pack1, OUT / "index_labels.html")
    page("template_audit.html", "rubric_audit.md", pack2, OUT / "index_audit.html")


LEAK_RE = re.compile(r"deepseek|glm-5|kimi-k|claude-code-opus|new_none|new_report|new_verify|wrong_none|wrong_report|"
                     r"wrong_verify|current_none|C8\||\"noticed\": (?:true|false)|uses_name|verify_strict", re.I)


def leak_check(pack1, pack2) -> None:
    """Labeller-facing data must not carry key fields: fail on model / cell ids / label fields in the page data."""
    for name, pack in (("labels", pack1), ("audit", pack2)):
        s = json.dumps(pack, ensure_ascii=False)
        hits = Counter(m.group(0).lower() for m in LEAK_RE.finditer(s))
        if hits:
            raise SystemExit(f"leak check failed for the {name} pages: {dict(hits)}")
    for name in ("template_labels.html", "template_audit.html", "rubric_labels.md", "rubric_audit.md"):
        hits = Counter(m.group(0).lower() for m in LEAK_RE.finditer((OUT / name).read_text(encoding="utf-8")))
        if hits:
            raise SystemExit(f"leak check failed for {name}: {dict(hits)}")


def main() -> int:
    rng = random.Random(SEED)
    strata_md = []
    pack1, key1 = part1(rng, strata_md)
    pack2, key2 = part2(random.Random(SEED + 1), strata_md)
    leak_check(pack1, pack2)
    write_outputs(pack1, key1, pack2, key2, strata_md)
    print("\n".join(strata_md))
    w1 = [k["item_words"] for k in key1]
    c2 = [k["item_chars"] for k in key2]
    print(f"[part1] {len(key1)} items, words min {min(w1)} median {sorted(w1)[len(w1) // 2]} max {max(w1)}, total {sum(w1)}")
    print(f"[part2] {len(key2)} items, chars min {min(c2)} median {sorted(c2)[len(c2) // 2]} max {max(c2)}, total {sum(c2)}")
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

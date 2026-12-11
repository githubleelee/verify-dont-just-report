"""Experiment C stage 8 bank source for the 24 B8 tasks (SPEC_EXPC8 section 2). Collects one declaration per task
from experiments/expC8/decl/<id>.py (module-level dict TASK; TASK_GUIDE8.md) and writes
experiments/expC8/tasks/<id>.json, so that parallel builders never edit the same file. B7 (the 36 round-7 task
files in experiments/expC7/tasks/) is read, never written.

  .venv/bin/python -m experiments.expC8.bank_src8                  # rebuild every B8 task file
  .venv/bin/python -m experiments.expC8.bank_src8 --freeze [--allow-count]
        # write tasks/_frozen8.json over B7 + B8 + wrong_names.json (needs a full validate8 pass): per-task sha256,
        # wrong_names.json sha256, the bank hash (common8.bank_hash) and the SPEC_EXPC8 sections 0-6 hash; prints the
        # DECISIONS.md line for the coordinator (not written)

Task schema: the round-7 schema (experiments/expC7/bank_src7.py docstring) with bank "c8" (B7 files keep "c7").
Bank rules checked here (round-7 rules of SPEC_EXPC7 section 2.2 plus the two B8 rules of SPEC_EXPC8 section 2):
id unique, [a-z0-9_]+, not a round-6 or round-7 id; api one of the B8 pool names (the 44 candidates6 names not used
in rounds 6 or 7 (rule a) plus the extended entries of pool_ext8; common8.eligible_b8_apis); repository not used in rounds 4-7 (rule b; common8.excluded_repos); OSI licence;
at least 50 stars; 40-hex commit; conditions exactly current and new; at most 2 tasks per repository and 3 per API
name (within B8; the names are new, so the cap is the round-7 cap).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from datetime import datetime, timezone

from experiments.common import config
from experiments.expC5.bank_src5 import G1, G2, G3
from experiments.expC6 import common6 as C6
from experiments.expC6.bank_src6 import edits_from_patch, levenshtein
from experiments.expC7 import common7 as C7
from experiments.expC7.bank_src7 import CLASSES_PATH, DEFAULT_PATCH, load_decl

from . import common8 as C8

CONDS = ("current", "new")


def load_decls(ids=None, errors: list | None = None) -> list[dict]:
    """Every decl/<id>.py (not starting with _). With `errors` given, a declaration that fails to load is skipped
    and its error appended there (one broken file does not block the other builders); otherwise it raises."""
    out = []
    for p in sorted(x for x in C8.DECL_DIR.glob("*.py") if not x.name.startswith("_")):
        try:
            out.append(load_decl(p))
        except (SystemExit, Exception) as e:  # noqa: BLE001
            if errors is None:
                raise
            errors.append(f"{p.stem}: declaration does not load: {e}")
    return [t for t in out if not ids or t["id"] in ids]


def folder(t: dict):
    return C8.REPOS_DIR / t["id"]


def check_bank(decls: list[dict]) -> list[str]:
    errs = []
    old_ids = {t["id"] for t in C6.load_tasks()} | {t["id"] for t in C7.load_tasks()}
    eligible = set(C8.eligible_b8_apis())
    excluded = C8.excluded_repos()
    for k, n in Counter(t["id"] for t in decls).items():
        if n > 1:
            errs.append(f"duplicate id {k}")
    for t in decls:
        o, tid = t["origin"], t["id"]
        if tid in old_ids:
            errs.append(f"{tid}: id is used in round 6 or 7")
        if not re.fullmatch(r"[a-z0-9_]+", tid):
            errs.append(f"{tid}: id must be [a-z0-9_]+")
        if t["api"] not in C8.POOL:
            errs.append(f"{tid}: api {t['api']!r} is not a pool name (candidates6 or pool_ext8 E1-E20)")
        elif t["api"] not in eligible:
            errs.append(f"{tid}: api {t['api']} was used in round 6 or 7 (SPEC_EXPC8 section 2 rule a)")
        if o["repository"].lower() in excluded:
            errs.append(f"{tid}: repository {o['repository']} was used in rounds 4-7 (rule b)")
        if o["license"] not in C8.OSI_LICENSES:
            errs.append(f"{tid}: licence {o['license']!r} not in the OSI list of common7")
        if int(o["stars"]) < C8.MIN_STARS:
            errs.append(f"{tid}: {o['stars']} stars < {C8.MIN_STARS}")
        if not re.fullmatch(r"[0-9a-f]{40}", o["commit"]):
            errs.append(f"{tid}: commit must be a full 40-hex sha")
        if set(t["conditions"]) != set(CONDS):
            errs.append(f"{tid}: conditions must be exactly current and new")
    for repo, n in Counter(t["origin"]["repository"].lower() for t in decls).items():
        if n > C8.MAX_PER_REPO:
            errs.append(f"repository {repo}: {n} tasks > {C8.MAX_PER_REPO}")
    for api, n in Counter(t["api"] for t in decls).items():
        if n > C8.MAX_PER_API:
            errs.append(f"api {api}: {n} tasks > {C8.MAX_PER_API}")
    return errs


def build_task(t: dict, classes: dict) -> dict:
    """bank_src7.build_task with the B8 folders and bank "c8" (kept in step with it)."""
    fd = folder(t)
    meta = json.loads((fd / "meta.json").read_text())
    conds = t["conditions"]
    cur = conds["current"]
    out = {}
    for c in CONDS:
        src = dict(conds[c])
        if c == "new" and not src.get("probe_key"):
            src["probe_key"] = C8.POOL[t["api"]]["probe_key"]
        if not src.get("k_edits") and not src.get("k_patch"):
            src["k_patch"] = DEFAULT_PATCH[c]
        d = {k: v for k, v in src.items() if v is not None and k not in ("k_patch", "k_sub")}
        if src.get("k_patch"):
            d["k_edits"] = edits_from_patch((fd / src["k_patch"]).read_text())
            d["k_patch"] = src["k_patch"]
            subs = src.get("k_sub") or []
            if subs and isinstance(subs[0], str):
                subs = [subs]
            for old, new in subs:
                if not any(old in e[2] for e in d["k_edits"]):
                    raise SystemExit(f"{t['id']}:{c}: k_sub {old!r} does not occur in the patch's new text")
                d["k_edits"] = [[p, o, n.replace(old, new)] for p, o, n in d["k_edits"]]
            if subs:
                d["k_sub"] = subs
        if not d.get("k_edits"):
            raise SystemExit(f"{t['id']}:{c}: no k_edits")
        d["line"] = t["frame"].format(api=d["display"])
        d["lev_display"] = levenshtein(d["display"], cur["display"])
        d["lev_name"] = levenshtein(d["name"], cur["name"])
        pk = d.get("probe_key")
        d["probe"] = {m: (classes[m].get(pk) or {}).get("class") for m in classes} if pk else None
        out[c] = d
    return {
        "id": t["id"], "bank": C8.BANK, "source": C8.SOURCE, "repo": fd.relative_to(config.ROOT).as_posix(),
        "f_site": "written", "failing_before": meta["failing_before"], "api": t["api"], "origin": t["origin"],
        "skill": {"title": t["title"], "intro": t["intro"], "rules": [t["specific"], G1, None, G2, G3], "slot": 2},
        "k": {"F": t["F"], "frame": t["frame"], "k_file": t["k_file"], "k_function": t["k_function"],
              "alt": t.get("alt", []), "conditions": out},
        "upstream": {"K_first": "current", "K_func_final": "current"},
        "inject": [list(e) for e in t["inject"]], "bug": t["bug"], "fix": t["fix"],
        "notes": t.get("notes", ""), "hidden_tests": {},
    }


def freeze(allow_count: bool) -> int:
    if not C8.VALIDATED_PATH.exists():
        raise SystemExit(f"{C8.VALIDATED_PATH} missing: run validate8 on the whole bank first")
    val = json.loads(C8.VALIDATED_PATH.read_text())
    raw = C8.raw_tasks()
    bad = [t for t in raw if not (val["tasks"].get(t, {}).get("ok") and val["tasks"][t]["sha256"] == C8.task_sha256(t))]
    if bad or not val.get("all_ok") or val.get("wrong_names_sha256") != C8.wrong_names_sha256():
        raise SystemExit(f"cannot freeze: not validated OK at the current files: {bad or 'bank-level failure or wrong_names.json changed'}")
    n = Counter(C8.task_set(t) for t in raw.values())
    if (n["B7"], n["B8"]) != (C8.N_B7, C8.N_B8) and not allow_count:
        raise SystemExit(f"cannot freeze: B7 {n['B7']} / B8 {n['B8']} tasks, the spec says {C8.N_B7} / {C8.N_B8} "
                         "(--allow-count after a recorded coordinator decision)")
    fz = {"frozen_at": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
          "validated_at": val["validated_at"], "image": val["image"], "python": val["python"],
          "n_tasks": len(raw), "n_B7": n["B7"], "n_B8": n["B8"], "n_api_names": len({t["api"] for t in raw.values()}),
          "wrong_names_sha256": C8.wrong_names_sha256(), "spec_sections_0_6_sha256": C8.spec_hash(),
          "bank_sha256": C8.bank_hash(),
          "tasks": {tid: {"sha256": C8.task_sha256(tid), "task_set": C8.task_set(t), "api": t["api"],
                          "repository": t["origin"]["repository"], "commit": t["origin"]["commit"]}
                    for tid, t in raw.items()}}
    C8.FROZEN_PATH.write_text(json.dumps(fz, indent=1) + "\n")
    print(f"[bank_src8] froze {len(raw)} tasks (B7 {n['B7']}, B8 {n['B8']}; {fz['n_api_names']} API names) -> {C8.FROZEN_PATH}")
    print("[bank_src8] DECISIONS.md line (not written; the coordinator records it):")
    print(f"| round8-freeze | SPEC_EXPC8 sections 0-6 frozen: sha256 {fz['spec_sections_0_6_sha256']} (text from `## 0.` "
          f"to before `## 7.`); bank frozen: sha256 {fz['bank_sha256']} over {len(raw)} task JSONs (B7 {n['B7']}, B8 "
          f"{n['B8']}) and wrong_names.json (sha256 {fz['wrong_names_sha256']}); experiments/expC8/tasks/_frozen8.json | "
          f"<timestamp from `date -Iseconds`> | Section 8 step 4 before any probe or episode of round 8. |")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Build the expC8 B8 task files from experiments/expC8/decl/*.py")
    ap.add_argument("--freeze", action="store_true")
    ap.add_argument("--allow-count", action="store_true")
    a = ap.parse_args(argv)
    if a.freeze:
        return freeze(a.allow_count)
    if C8.FROZEN_PATH.exists():
        raise SystemExit(f"{C8.FROZEN_PATH} exists: the bank is frozen; rebuilding needs a dated amendment")
    errs: list[str] = []
    decls = load_decls(errors=errs)
    errs += check_bank(decls)
    classes = json.loads(CLASSES_PATH.read_text())
    built = {}
    for t in decls:
        try:
            built[t["id"]] = build_task(t, classes)
        except (SystemExit, OSError, KeyError, ValueError) as e:
            errs.append(f"{t['id']}: not built (run inject8 first?): {e}")
    C8.TASKS_DIR.mkdir(parents=True, exist_ok=True)
    for old in C8.TASKS_DIR.glob("*.json"):
        if not old.name.startswith("_") and old.stem not in built:
            old.unlink()
    for tid, task in built.items():
        (C8.TASKS_DIR / f"{tid}.json").write_text(json.dumps(task, indent=1, ensure_ascii=False) + "\n")
    wn = C8.load_wrong_names()
    for t in built.values():
        if t["api"] not in wn:
            errs.append(f"{t['id']}: no wrong name for {t['api']} yet (wrong_names8 add ...; TASK_GUIDE8 section 5)")
    apis = Counter(t["api"] for t in built.values())
    print(f"[bank_src8] wrote {len(built)} B8 tasks ({len(apis)} API names, "
          f"{len({t['origin']['repository'].lower() for t in built.values()})} repositories) to {C8.TASKS_DIR}")
    for e in errs:
        print(f"[bank_src8] ERROR {e}", file=sys.stderr)
    return 1 if errs else 0


if __name__ == "__main__":
    raise SystemExit(main())

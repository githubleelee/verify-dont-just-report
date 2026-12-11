"""Experiment C stage 7 bank source (SPEC_EXPC7 section 2). Collects one declaration per task from
experiments/expC7/decl/<id>.py (module-level dict TASK; see TASK_GUIDE.md) and writes
experiments/expC7/tasks/<id>.json, so that parallel builders never edit the same file.

  .venv/bin/python -m experiments.expC7.bank_src7            # rebuild every task file
  .venv/bin/python -m experiments.expC7.bank_src7 --freeze   # write tasks/_frozen.json (needs a full validate7 pass)

Task schema: the stage-6 schema (experiments/expC6/bank_src6.py docstring) with
  * source "real_injected", bank "c7", f_site "written", conditions current and new only (no invented / removed);
  * upstream = {K_first: current, K_func_final: current} (the upstream code performs F with the current idiom);
  * api: the pool name (one of the 44 `new` entries of candidates6), origin: the upstream record (ORIGIN), inject:
    the literal [path, upstream text, injected text] edits that made repo/ from the trimmed upstream code.
Defaults: current k_patch = solution.patch (the reverse of the injection, i.e. the upstream code), new k_patch =
solution_new.patch (both written by inject7); new probe_key = "<ctx>|<api>" from candidates6.
Bank rules checked here: id unique and not a stage-6 id; api in the pool; at most 2 tasks per repository and 3 per
API name; repository not used in stages 4-6; OSI licence; at least 50 stars; 40-hex commit.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import re
import sys
from collections import Counter
from datetime import datetime, timezone

from experiments.common import config
from experiments.expC5.bank_src5 import G1, G2, G3
from experiments.expC6.bank_src6 import edits_from_patch, levenshtein
from experiments.expC6 import common6 as C6

from . import common7 as C7

CLASSES_PATH = config.LIVE_DIR / "expC6" / "probe" / "classes.json"
REQUIRED = ("id", "api", "origin", "title", "intro", "specific", "F", "frame", "k_file", "k_function", "inject",
            "conditions", "bug", "fix")
DEFAULT_PATCH = {"current": "solution.patch", "new": "solution_new.patch"}


def load_decl(path) -> dict:
    spec = importlib.util.spec_from_file_location(f"expC7_decl_{path.stem}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    t = getattr(mod, "TASK", None)
    if not isinstance(t, dict):
        raise SystemExit(f"{path}: no TASK dict")
    if t.get("id") != path.stem:
        raise SystemExit(f"{path}: TASK id {t.get('id')!r} must equal the file name")
    miss = [k for k in REQUIRED if k not in t]
    if miss:
        raise SystemExit(f"{path}: missing keys {miss}")
    return t


def load_decls(ids=None, errors: list | None = None) -> list[dict]:
    """Every decl/<id>.py (not starting with _). With `errors` given, a declaration that fails to load is skipped
    and its error appended there (so one broken file does not block the other builders); otherwise it raises."""
    paths = sorted(p for p in C7.DECL_DIR.glob("*.py") if not p.name.startswith("_"))
    out = []
    for p in paths:
        try:
            out.append(load_decl(p))
        except (SystemExit, Exception) as e:  # noqa: BLE001 - reported, not raised, when errors is given
            if errors is None:
                raise
            errors.append(f"{p.stem}: declaration does not load: {e}")
    if ids:
        out = [t for t in out if t["id"] in ids]
    return out


def folder(t: dict):
    return C7.REPOS_DIR / t["id"]


def check_bank(decls: list[dict]) -> list[str]:
    errs = []
    s6 = {t["id"] for t in C6.load_tasks()}
    ids = [t["id"] for t in decls]
    for k, n in Counter(ids).items():
        if n > 1:
            errs.append(f"duplicate id {k}")
    for t in decls:
        o, tid = t["origin"], t["id"]
        if tid in s6:
            errs.append(f"{tid}: id is used in stage 6")
        if not re.fullmatch(r"[a-z0-9_]+", tid):
            errs.append(f"{tid}: id must be [a-z0-9_]+")
        if t["api"] not in C7.POOL:
            errs.append(f"{tid}: api {t['api']!r} is not one of the 44 new names of candidates6")
        if o["repository"].lower() in C7.EXCLUDED_REPOS:
            errs.append(f"{tid}: repository {o['repository']} was used in stages 4-6")
        if o["license"] not in C7.OSI_LICENSES:
            errs.append(f"{tid}: licence {o['license']!r} not in the OSI list of common7 (add it there if it is OSI-approved)")
        if int(o["stars"]) < C7.MIN_STARS:
            errs.append(f"{tid}: {o['stars']} stars < {C7.MIN_STARS}")
        if not re.fullmatch(r"[0-9a-f]{40}", o["commit"]):
            errs.append(f"{tid}: commit must be a full 40-hex sha")
        if set(t["conditions"]) != set(C7.CONDS):
            errs.append(f"{tid}: conditions must be exactly current and new")
    for repo, n in Counter(t["origin"]["repository"].lower() for t in decls).items():
        if n > C7.MAX_PER_REPO:
            errs.append(f"repository {repo}: {n} tasks > {C7.MAX_PER_REPO}")
    for api, n in Counter(t["api"] for t in decls).items():
        if n > C7.MAX_PER_API:
            errs.append(f"api {api}: {n} tasks > {C7.MAX_PER_API}")
    return errs


def build_task(t: dict, classes: dict) -> dict:
    fd = folder(t)
    meta = json.loads((fd / "meta.json").read_text())
    conds = t["conditions"]
    cur = conds["current"]
    out = {}
    for c in C7.CONDS:
        src = dict(conds[c])
        if c == "new" and not src.get("probe_key"):
            src["probe_key"] = C7.POOL[t["api"]]["probe_key"]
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
        "id": t["id"], "bank": C7.BANK, "source": C7.SOURCE, "repo": fd.relative_to(config.ROOT).as_posix(),
        "f_site": "written", "failing_before": meta["failing_before"], "api": t["api"], "origin": t["origin"],
        "skill": {"title": t["title"], "intro": t["intro"], "rules": [t["specific"], G1, None, G2, G3], "slot": 2},
        "k": {"F": t["F"], "frame": t["frame"], "k_file": t["k_file"], "k_function": t["k_function"],
              "alt": t.get("alt", []), "conditions": out},
        "upstream": {"K_first": "current", "K_func_final": "current"},
        "inject": [list(e) for e in t["inject"]], "bug": t["bug"], "fix": t["fix"],
        "notes": t.get("notes", ""), "hidden_tests": {},
    }


def freeze() -> int:
    if not C7.VALIDATED_PATH.exists():
        raise SystemExit(f"{C7.VALIDATED_PATH} missing: run validate7 on the whole bank first")
    val = json.loads(C7.VALIDATED_PATH.read_text())
    tasks = C7.load_tasks()
    bad = [t["id"] for t in tasks if not (val["tasks"].get(t["id"], {}).get("ok")
                                          and val["tasks"][t["id"]]["sha256"] == C7.task_sha256(t["id"]))]
    if bad or not val.get("all_ok"):
        raise SystemExit(f"cannot freeze: not validated OK at the current task file: {bad or 'bank-level failure'}")
    fz = {"frozen_at": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
          "validated_at": val["validated_at"], "image": val["image"], "python": val["python"],
          "n_tasks": len(tasks), "n_api_names": len({t["api"] for t in tasks}),
          "tasks": {t["id"]: {"sha256": C7.task_sha256(t["id"]), "api": t["api"],
                              "repository": t["origin"]["repository"], "commit": t["origin"]["commit"]}
                    for t in tasks}}
    C7.FROZEN_PATH.write_text(json.dumps(fz, indent=1) + "\n")
    print(f"[bank_src7] froze {len(tasks)} tasks ({fz['n_api_names']} API names) -> {C7.FROZEN_PATH}")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Build the expC7 task files from experiments/expC7/decl/*.py")
    ap.add_argument("--freeze", action="store_true")
    a = ap.parse_args(argv)
    if a.freeze:
        return freeze()
    if C7.FROZEN_PATH.exists():
        raise SystemExit(f"{C7.FROZEN_PATH} exists: the bank is frozen; rebuilding needs a dated amendment "
                         "(move the freeze file away deliberately)")
    errs: list[str] = []
    decls = load_decls(errors=errs)
    errs += check_bank(decls)
    classes = json.loads(CLASSES_PATH.read_text())
    built = {}
    for t in decls:
        try:
            built[t["id"]] = build_task(t, classes)
        except (SystemExit, OSError, KeyError, ValueError) as e:
            errs.append(f"{t['id']}: not built (run inject7 first?): {e}")
    C7.TASKS_DIR.mkdir(parents=True, exist_ok=True)
    for old in C7.TASKS_DIR.glob("*.json"):
        if not old.name.startswith("_") and old.stem not in built:
            old.unlink()
    for tid, task in built.items():
        (C7.TASKS_DIR / f"{tid}.json").write_text(json.dumps(task, indent=1, ensure_ascii=False) + "\n")
    apis = Counter(t["api"] for t in built.values())
    print(f"[bank_src7] wrote {len(built)} tasks ({len(apis)} API names, "
          f"{len({t['origin']['repository'].lower() for t in built.values()})} repositories) to {C7.TASKS_DIR}")
    for e in errs:
        print(f"[bank_src7] ERROR {e}", file=sys.stderr)
    return 1 if errs else 0


if __name__ == "__main__":
    raise SystemExit(main())

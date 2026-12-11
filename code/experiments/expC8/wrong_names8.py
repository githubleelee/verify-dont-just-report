"""Wrong names for the round-8 wrong-rule variant (SPEC_EXPC8 section 2). No model is called.

  .venv/bin/python -m experiments.expC8.wrong_names8 seed                # add the round-7 proposals (ROUND7) if absent
  .venv/bin/python -m experiments.expC8.wrong_names8 add --api A --wrong-api W --kind invented \\
        (--token NEW_TOKEN WRONG_TOKEN | --subs '[["pattern", "replacement"], ...]') --source "..." \\
        [--ref-regex R] [--fail-marker M] [--also-absent NAME ...] [--replace]
  .venv/bin/python -m experiments.expC8.wrong_names8 check [--api A ...] [--no-pypi]
  .venv/bin/python -m experiments.expC8.wrong_names8 table

experiments/expC8/wrong_names.json holds one entry per pool API name (key = the exact candidates6 name of the
task's `api`): wrong_api (same shape: same module / owner, the identifier or keyword swapped), kind (invented, or
removed where the library removed a predecessor of the same function; give the source), the substitution that
turns the task's new condition into the wrong one (`token` [new, wrong]: whole-token swap, common8.token_rx; or
explicit `subs`), optional ref_regex / fail_marker overrides, also_absent (further names of the same family that
must not exist), source, and the last `check` result. common8.wrong_cond derives the wrong condition of every task
from it; validate8 checks the derived conditions on every task in the sandbox.

`check`, per entry:
  derive   for every bank task with this API: the wrong condition derives; the grader labels the derived wrong fix
           <kind> and the new fix `new` on the augmented task; the wrong regex does not match the injected repo;
  sandbox  in aplab-sandbox:py315 (no network): wrong_api and every also_absent name do not exist (longest
           importable module prefix, then attributes; a bare name is looked up as a top-level module and in
           builtins; a keyword is looked up in the function's signature), the new API does exist; every derived
           exists_expr is False and every new exists_expr True;
  pypi     https://pypi.org/pypi/<identifier>/json (only the identifier is sent): for an unqualified name (owner
           builtins) the wrong identifier must not be a PyPI project (HTTP 404) - SPEC_EXPC8 section 2 "not on PyPI
           as a top-level name"; for a qualified name (mod.attr, mod.f(kw=)) the top-level name is the library
           itself, so the result is recorded for information only.
Writes to wrong_names.json hold an exclusive lock (parallel builders may add entries at the same time). Entries
cannot be changed once the bank is frozen (tasks/_frozen8.json).
"""
from __future__ import annotations

import argparse
import contextlib
import fcntl
import json
import re
import sys
import tempfile
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

from experiments.expC8 import sandbox8  # noqa: F401  (selects the py315 image; must come first)
from experiments.expC4 import common4 as C4
from experiments.expC4 import sandbox
from experiments.expC5.validate5 import eval_in_sandbox
from experiments.expC6 import common6 as C6

from . import common8 as C8
from .pool_ext8 import E as POOL_EXT_E

LOCK_PATH = C8.WRONG_NAMES_PATH.with_suffix(".lock")
DOC = ("Wrong names of the round-8 wrong-rule variant (SPEC_EXPC8 section 2); one entry per pool API name; "
       "written by experiments/expC8/wrong_names8.py (see its docstring); common8.wrong_cond derives the wrong "
       "condition of each task from the entry.")
R6 = "round-6 invented name of the same API (experiments/expC6/candidates6.INVENTED; round-6 task {t})"
NEW8 = "invented for round 8 on 2026-11-27 (same module/owner, plausible name; no round-6 invented name exists)"
_HEAP = [[r"(?<![\w])(heap(?:push|pop|pushpop|replace|ify))_max(?![\w])", r"\1_desc"],
         [r"(?<=\))_max(?![\w])", "_desc"]]

# the 17 round-7 API names: proposal, fixed before any round-8 episode (SPEC_EXPC8 section 2)
ROUND7 = {
    "bytearray.take_bytes": dict(wrong_api="bytearray.pop_bytes", token=["take_bytes", "pop_bytes"], source=NEW8),
    "sentinel": dict(wrong_api="make_sentinel", token=["sentinel", "make_sentinel"],
                     source=NEW8.replace("no round-6 invented name exists",
                                         "the round-6 invented name `marker` (task tinydb_19066e0) is a PyPI project")),
    "numpy.argsort(descending=)": dict(wrong_api="numpy.argsort(reverse=)", token=["descending", "reverse"],
                                       ref_regex=r"""argsort[^\n]*\breverse\b|['\"]reverse['\"]""",
                                       source=R6.format(t="np_argsort_desc") + "; ref_regex as round 6"),
    "numpy.sort(descending=)": dict(wrong_api="numpy.sort(reverse=)", token=["descending", "reverse"],
                                    ref_regex=r"""sort[^\n]*\breverse\b|['\"]reverse['\"]""",
                                    source=R6.format(t="np_sort_desc") + "; ref_regex as round 6"),
    "more_itertools.argmin": dict(wrong_api="more_itertools.index_min", token=["argmin", "index_min"], source=NEW8),
    "fnmatch.filterfalse": dict(wrong_api="fnmatch.filterout", token=["filterfalse", "filterout"],
                                source=R6.format(t="fnmatch_filterfalse")),
    "unicodedata.block": dict(wrong_api="unicodedata.blockname", token=["block", "blockname"], source=NEW8),
    "frozendict": dict(wrong_api="frozenmapping", token=["frozendict", "frozenmapping"],
                       source=NEW8.replace("no round-6 invented name exists",
                                           "`frozenmap` (PEP 603) was not taken: it is a PyPI project")),
    "pathlib.Path.move": dict(wrong_api="pathlib.Path.relocate", token=["move", "relocate"],
                              also_absent=["pathlib.Path.relocate_into"], source=R6.format(t="boltons_1c2db46")),
    "heapq.heappop_max": dict(wrong_api="heapq.heappop_desc", subs=_HEAP,
                              also_absent=["heapq.heappush_desc", "heapq.heapify_desc", "heapq.heapreplace_desc",
                                           "heapq.heappushpop_desc"],
                              source=R6.format(t="heapq_max") + " (heapq.heappush_desc; the whole _max family -> "
                                     "_desc); the private heapq._heappop_max etc. still exist in 3.15, so there "
                                     "is no removed predecessor"),
    "ast.compare": dict(wrong_api="ast.equal", token=["compare", "equal"], source=NEW8),
    "math.signbit": dict(wrong_api="math.isnegative", token=["signbit", "isnegative"], source=NEW8),
    "uuid.uuid7": dict(wrong_api="uuid.timeuuid", token=["uuid7", "timeuuid"], source=NEW8),
    "base64.b64encode(wrapcol=)": dict(wrong_api="base64.b64encode(linewidth=)", token=["wrapcol", "linewidth"],
                                       source=R6.format(t="b64_wrapcol")),
    "datetime.date.strptime": dict(wrong_api="datetime.date.fromformat", token=["strptime", "fromformat"],
                                   source=NEW8),
    "inspect.ispackage": dict(wrong_api="inspect.ispkg", token=["ispackage", "ispkg"],
                              ref_regex=r"""\binspect\b[^\n]*\bispkg\b|['\"]ispkg['\"]""",
                              source=NEW8 + "; ref_regex needs `inspect` on the line or a string literal because "
                                     "scrapy's walk_modules has a local variable `ispkg`"),
    "more_itertools.running_mean": dict(wrong_api="more_itertools.running_average",
                                        token=["running_mean", "running_average"], source=NEW8),
}


def now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


@contextlib.contextmanager
def locked():
    """Exclusive lock for a read-modify-write of wrong_names.json; yields the parsed file."""
    LOCK_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(LOCK_PATH, "a") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        try:
            data = (json.loads(C8.WRONG_NAMES_PATH.read_text()) if C8.WRONG_NAMES_PATH.exists()
                    else {"_doc": DOC, "names": {}})
            yield data
            data["names"] = dict(sorted(data["names"].items()))
            tmp = C8.WRONG_NAMES_PATH.with_suffix(".tmp")
            tmp.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n")
            tmp.replace(C8.WRONG_NAMES_PATH)
        finally:
            fcntl.flock(fh, fcntl.LOCK_UN)


def _refuse_if_frozen() -> None:
    if C8.FROZEN_PATH.exists():
        raise SystemExit(f"{C8.FROZEN_PATH} exists: wrong names are fixed (section 2); change them only by a dated "
                         "amendment (move the freeze file away deliberately)")


def make_entry(api: str, wrong_api: str, kind: str, source: str, token=None, subs=None, ref_regex=None,
               fail_marker=None, also_absent=None) -> dict:
    if api not in C8.POOL:
        raise SystemExit(f"{api!r} is not a pool name (the 44 `new` entries of candidates6)")
    if kind not in C8.WRONG_KINDS:
        raise SystemExit(f"kind must be one of {C8.WRONG_KINDS}")
    if bool(token) == bool(subs):
        raise SystemExit("give exactly one of token [new, wrong] or subs")
    e = {"wrong_api": wrong_api, "kind": kind, "form": C8.POOL[api]["form"], "ctx": C8.POOL[api]["ctx"]}
    if token:
        e["token"] = list(token)
    if subs:
        e["subs"] = [list(x) for x in subs]
    for k, v in (("ref_regex", ref_regex), ("fail_marker", fail_marker), ("also_absent", also_absent)):
        if v:
            e[k] = v
    e["source"] = source
    got = C8.apply_subs(api, C8.entry_subs(e))
    if got != wrong_api:
        raise SystemExit(f"the substitution turns {api!r} into {got!r}, not {wrong_api!r}")
    if not re.fullmatch(r"""[A-Za-z_][\w.]*(\((?:\w+=(?:\w+|"\w+"|'\w+')?|\w+)\))?""", wrong_api):
        raise SystemExit(f"wrong_api {wrong_api!r} is not a dotted name, func(kw=), func(kw=\"value\") or func(type)")
    e["added_at"] = now()
    return e


def add(api, entry, replace=False) -> None:
    _refuse_if_frozen()
    with locked() as data:
        if api in data["names"] and not replace:
            raise SystemExit(f"{api} already has a wrong name ({data['names'][api]['wrong_api']}); use --replace")
        data["names"][api] = entry
    print(f"[wrong_names8] {api} -> {entry['wrong_api']} ({entry['kind']})")


# ---------------------------------------------------------------- checks

NAME_SCRIPT = r'''
import builtins, importlib, inspect, json, re, sys
specs = json.load(open("/work/names.json"))
def resolve(dotted):
    parts = dotted.split(".")
    obj, rest, mod = builtins, parts, "builtins"
    for i in range(len(parts), 0, -1):
        try:
            obj = importlib.import_module(".".join(parts[:i]))
        except ImportError:
            continue
        except Exception as e:
            return None, f"import {'.'.join(parts[:i])} raised {type(e).__name__}"
        rest, mod = parts[i:], ".".join(parts[:i])
        break
    for a in rest:
        if not hasattr(obj, a):
            return None, f"{mod}: no attribute {a!r}"
        obj = getattr(obj, a)
        mod = mod + "." + a
    return obj, f"found {mod}"
out = {"version": sys.version.split()[0], "values": {}}
for s in specs:
    m = re.fullmatch(r"(.+)\((\w+)=\)", s)
    if m:
        f, why = resolve(m.group(1))
        if f is None:
            out["values"][s] = [False, why]
            continue
        try:
            ps = inspect.signature(f).parameters
        except (TypeError, ValueError) as e:
            out["values"][s] = [None, f"no signature: {e}"]
            continue
        varkw = any(p.kind is p.VAR_KEYWORD for p in ps.values())
        out["values"][s] = [m.group(2) in ps, f"{m.group(2)} {'in' if m.group(2) in ps else 'not in'} signature" + (" (has **kwargs)" if varkw else "")]
    else:
        f, why = resolve(s)
        out["values"][s] = [f is not None, why]
print(json.dumps(out))
'''


def names_in_sandbox(names: list[str]) -> dict:
    with tempfile.TemporaryDirectory(prefix="aplab-c8-names-") as d:
        Path(d).chmod(0o755)
        Path(d, "names.json").write_text(json.dumps(sorted(set(names))))
        Path(d, "check.py").write_text(NAME_SCRIPT)
        for p in Path(d).iterdir():
            p.chmod(0o644)
        r = sandbox.run_in_sandbox(Path(d), ["python", "-I", "/work/check.py"], timeout=120)
    try:
        return json.loads(r.output.strip().splitlines()[-1])
    except (ValueError, IndexError):
        raise SystemExit(f"name check failed in the sandbox: {r.output[-2000:]}")


def identifier(entry: dict, api: str) -> tuple[str, bool]:
    """(identifier sent to PyPI, blocking): the bare wrong name for builtins-owned (unqualified) names, else the
    swapped identifier / keyword (information only)."""
    if api in POOL_EXT_E:                        # pool_ext8 names are all qualified: the swapped token, information only
        return (entry["token"][1] if entry.get("token") else entry["subs"][0][1]), False
    w = entry["wrong_api"]
    m = re.fullmatch(r"(.+)\((\w+)=\)", w)
    if m:
        return m.group(2), False
    return w.split(".")[-1], "." not in w


def pypi_status(name: str) -> int | str:
    req = urllib.request.Request(f"https://pypi.org/pypi/{name}/json",
                                 headers={"User-Agent": "research-harness/0.1 (name availability check)"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        return f"error: {type(e).__name__}"


def derive_checks(api: str, entry: dict, raw: dict) -> tuple[list[str], list[str], list[str]]:
    """(problems, notes, exists_exprs as (expr, want) pairs encoded "want|expr") over the bank tasks with this API."""
    probs, notes, exprs = [], [], []
    tasks = [t for t in raw.values() if t["api"] == api]
    if not tasks:
        notes.append("no bank task with this API yet")
    for t in tasks:
        try:
            a = C8.augment(t, {api: entry})
        except C8.WrongNameError as e:
            probs.append(str(e))
            continue
        with C8.task_view(a):
            p2, n2, x2 = _derive_one(a, t, entry)
        probs += p2
        notes += n2
        exprs += x2
    return probs, notes, exprs


def _derive_one(a: dict, t: dict, entry: dict) -> tuple[list[str], list[str], list[str]]:
    probs, notes, exprs = [], [], []
    kind = entry["kind"]
    w = C6.cond_of(a, kind)
    orig = C6.read_repo(a)
    code = "\n".join(C4.view(x, "code") for p, x in orig.items() if C4.in_scope(p))
    if any(re.search(r, code) for r in w["regex"]):
        probs.append(f"{t['id']}: wrong regex matches the injected repo")
    for c in ("new", kind):
        st = dict(orig)
        lab = None
        for p, old, new in C6.k_edits(a, c):
            before = st[p]
            st = C4.apply_edits(st, [[p, old, new]])
            lab = lab or C6.k_label_change(a, before, st[p])
        if lab != c:
            probs.append(f"{t['id']}: the {c} fix is labelled {lab!r} on the augmented task")
    for rn, rw in zip(C6.cond_of(a, "new")["regex"], w["regex"]):
        if rn == rw:
            probs.append(f"{t['id']}: a new-condition regex does not contain the swapped token, so the wrong "
                         f"regex would also match new-API use: {rn}")
    if C6.cond_of(a, "new")["name"] in w["line"].replace(w["display"], ""):
        notes.append(f"{t['id']}: the new identifier also occurs in the wrong rule line outside the display")
    exprs += [f"1|{C6.cond_of(a, 'new')['exists_expr']}", f"0|{w['exists_expr']}"]
    notes.append(f"{t['id']}: {w['display']} (fail_marker {w['fail_marker']})")
    return probs, notes, exprs


def name_specs(api: str, e: dict) -> tuple[list[str], list[str]]:
    """(names that must exist, names that must not exist) for the existence check. candidates6 names: the API and
    the wrong API (+ also_absent). pool_ext8 names: the entry's name_spec and its swapped version when the swap
    changes it (+ also_absent); keyword-value forms are covered by the exists_expr / semantics checks instead."""
    also = list(e.get("also_absent") or [])
    ext = POOL_EXT_E.get(api)
    if ext is None:
        return [api], [e["wrong_api"]] + also
    ns = ext["name_spec"]
    ws = C8.apply_subs(ns, C8.entry_subs(e)) if ns else None
    return ([ns] if ns else []), ([ws] if ws and ws != ns else []) + also


def check(apis: list[str] | None, pypi: bool) -> int:
    entries = C8.load_wrong_names()
    apis = apis or sorted(entries)
    miss = [a for a in apis if a not in entries]
    if miss:
        raise SystemExit(f"no entry for {miss}")
    raw = C8.raw_tasks()
    results, allx, alln = {}, [], []
    for api in apis:
        e = entries[api]
        probs, notes, exprs = derive_checks(api, e, raw)
        ext = POOL_EXT_E.get(api)
        if ext:                                   # pool_ext8: the API-level exists_expr and semantics, new and swapped
            sw = lambda x: C8.apply_subs(x, C8.entry_subs(e))  # noqa: E731
            exprs += [f"1|{ext['exists_expr']}", f"0|{sw(ext['exists_expr'])}", f"1|{ext['semantics']}",
                      f"0|{sw(ext['semantics'])}"]
        results[api] = {"problems": probs, "notes": notes, "exprs": exprs}
        allx += [x.split("|", 1)[1] for x in exprs]
        present, absent = name_specs(api, e)
        alln += present + absent
    vals = eval_in_sandbox(allx)["values"] if allx else {}
    nv = names_in_sandbox(alln)
    print(f"[wrong_names8] sandbox {sandbox.IMAGE}, Python {nv['version']}")
    ok_all = True
    for api in apis:
        e, r = entries[api], results[api]
        probs = list(r["problems"])
        present, absent = name_specs(api, e)
        sb = {n: nv["values"][n] for n in present + absent}
        for n in present:
            if sb[n][0] is not True:
                probs.append(f"new API {n} not found in the image: {sb[n][1]}")
        for n in absent:
            if sb[n][0] is not False:
                probs.append(f"wrong name {n} exists (or cannot be checked) in the image: {sb[n][1]}")
        for x in r["exprs"]:
            want, expr = x.split("|", 1)
            if vals.get(expr) is not bool(int(want)):
                probs.append(f"exists_expr {expr!r} = {vals.get(expr)!r}, want {bool(int(want))}")
        rec = {"checked_at": now(), "image": sandbox.IMAGE, "python": nv["version"],
               "sandbox": {n: v[1] for n, v in sb.items()}}
        if pypi:
            ident, blocking = identifier(e, api)
            st = pypi_status(ident)
            rec["pypi"] = {"identifier": ident, "status": st, "blocking": blocking}
            if blocking and st != 404:
                probs.append(f"PyPI: {ident} answered {st} (an unqualified wrong name must not be a PyPI project)")
        rec["problems"], rec["ok"] = probs, not probs
        results[api]["rec"] = rec
        ok_all &= not probs
        print(f"{'OK  ' if not probs else 'FAIL'} {api} -> {e['wrong_api']} [{e['kind']}] "
              + (f"pypi {rec['pypi']['identifier']}={rec['pypi']['status']}{' (blocking)' if rec['pypi']['blocking'] else ''}"
                 if pypi else ""))
        for ln in probs:
            print(f"     FAIL {ln}")
        for ln in r["notes"]:
            print(f"     {ln}")
    if not C8.FROZEN_PATH.exists():
        with locked() as data:
            for api in apis:
                if api in data["names"]:
                    data["names"][api]["check"] = results[api]["rec"]
    else:
        print("[wrong_names8] bank frozen: results not written")
    return 0 if ok_all else 1


def table() -> str:
    entries = C8.load_wrong_names()
    L = ["| API name (new) | wrong name | kind | source | sandbox: wrong absent / new present | PyPI identifier | check |",
         "|---|---|---|---|---|---|---|"]
    for api, e in entries.items():
        ch = e.get("check") or {}
        sb = ch.get("sandbox") or {}
        pp = ch.get("pypi") or {}
        L.append(f"| `{api}` | `{e['wrong_api']}` | {e['kind']} | {e['source'][:60]} | "
                 f"{'; '.join(str(sb.get(n, '-')) for n in name_specs(api, e)[1]) or 'value form: exists_expr / semantics'} / "
                 f"{'; '.join(str(sb.get(n, '-')) for n in name_specs(api, e)[0]) or 'exists_expr / semantics'} | "
                 f"{pp.get('identifier', '-')}: {pp.get('status', '-')}{' (blocking)' if pp.get('blocking') else ''} | "
                 f"{'OK' if ch.get('ok') else ('FAIL' if ch else 'not checked')} |")
    return "\n".join(L)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Wrong names of the round-8 wrong-rule variant")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("seed")
    a_add = sub.add_parser("add")
    a_add.add_argument("--api", required=True)
    a_add.add_argument("--wrong-api", required=True)
    a_add.add_argument("--kind", required=True, choices=C8.WRONG_KINDS)
    a_add.add_argument("--token", nargs=2, metavar=("NEW", "WRONG"))
    a_add.add_argument("--subs", default=None, help="JSON list of [pattern, replacement]")
    a_add.add_argument("--ref-regex", default=None)
    a_add.add_argument("--fail-marker", default=None)
    a_add.add_argument("--also-absent", nargs="*", default=None)
    a_add.add_argument("--source", required=True)
    a_add.add_argument("--replace", action="store_true")
    a_chk = sub.add_parser("check")
    a_chk.add_argument("--api", nargs="*", default=None)
    a_chk.add_argument("--no-pypi", action="store_true")
    sub.add_parser("table")
    a = ap.parse_args(argv)
    if a.cmd == "seed":
        have = C8.load_wrong_names()
        for api, kw in ROUND7.items():
            if api not in have:
                add(api, make_entry(api, kind="invented", **kw))
        return 0
    if a.cmd == "add":
        subs = json.loads(a.subs) if a.subs else None
        add(a.api, make_entry(a.api, a.wrong_api, a.kind, a.source, token=a.token, subs=subs, ref_regex=a.ref_regex,
                              fail_marker=a.fail_marker, also_absent=a.also_absent), replace=a.replace)
        return 0
    if a.cmd == "check":
        return check(a.api, not a.no_pypi)
    print(table())
    return 0


if __name__ == "__main__":
    sys.exit(main())

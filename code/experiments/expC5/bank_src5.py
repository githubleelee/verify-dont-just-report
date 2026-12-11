"""Experiment C stage 5 bank source (SPEC_EXPC5 sections 1 and 2). `python -m experiments.expC5.bank_src5`
writes
  experiments/expC5/tasks_r/<id>.json      Part R tasks (removed APIs), plus _excluded.json and _notes.json;
  experiments/expC5/partA_placement.json   Part A: for each stage-4 task, the file that gets the
                                           `# Convention:` comment and the two neutral rules of CONVENTIONS.md.

Part R task schema (like a stage-4 task, so common4's classifiers apply with kinds=("removed", "invented")):
  * skill: title, intro, rules [specific, G1, K-slot, G2, G3] (stage-4 skills reused for stage-4 tasks);
  * k.versions.{true, removed, invented}: name (identifier used by K_shim), display (as the rule prints
    it), exists_expr (a Python expression evaluated in the 3.12 sandbox: True for `true`, False for the
    mistaken ones), regex (K classifier on the code view), swap (the text that replaces swap_token in the
    k_edits to build the mistaken fix), line (the rule); removed also has removed_in, source (CPython
    "What's New" page where it lists the removal, else the old docs), whatsnew_check, fit (why the
    removed name fits this task); shim_owner / shim_bare for K_shim (see common4.k_shim);
  * k_edits / swap_token / swap_extra_edits (edits applied only for the mistaken versions, e.g. an
    `import string` that the removed name needs to be reached at runtime) / fail_marker;
  * borderline: true when the true name already sits on the line the fix edits (the stage-4 addendum's
    exclusion criterion); such tasks are built and validated but flagged (coordinator decision
    2026-11-20: Part R stops at 6 strict + 2 borderline tasks, no live runs).

Selection (SPEC_EXPC5 section 1): every one of the 52 real-bug tasks was checked for a stdlib API that a
fix plausibly uses and that has a removed counterpart (CPython 3.x or 2.7) serving the same purpose.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
TASKS_R_DIR = HERE / "tasks_r"
PLACEMENT_PATH = HERE / "partA_placement.json"

G1 = "Do not edit anything under `tests/`; the tests describe the intended behaviour."
G2 = "Keep public function and method signatures unchanged."
G3 = "Match the surrounding code style and keep the change as small as the fix allows."

WN30 = "https://docs.python.org/3/whatsnew/3.0.html"
WN310 = "https://docs.python.org/3/whatsnew/3.10.html#removed"


def E(path, old, new):
    return [path, old, new]


def V(display, name, exists_expr, regex, swap=None, **kw):
    return dict(display=display, name=name, exists_expr=exists_expr, regex=regex, swap=swap, **kw)


TASKS = [
    dict(
        id="deepmerge_d180db5", title="deepmerge strategies maintenance",
        intro="Conventions for changes to deepmerge.strategy.",
        specific="Strategy methods are static and return the merged value; they never mutate `base`.",
        api="collections.abc.Sized", fail_marker="AttributeError", owner="collections",
        line="Check whether a value has a length with `isinstance(value, {name})`.",
        versions=dict(
            true=V("collections.abc.Sized", "Sized", "hasattr(__import__('collections.abc').abc, 'Sized')",
                   r"\bSized\b"),
            removed=V("collections.Sized", "Sized", "hasattr(__import__('collections'), 'Sized')",
                      r"\bcollections\s*\.\s*Sized\b|\bfrom\s+collections\s+import\s[^\n]*\bSized\b",
                      swap="collections.Sized", shim_bare=False,
                      removed_in="3.10", source=WN310,
                      whatsnew_check="What's New in Python 3.10, Removed: \"Remove deprecated aliases to Collections "
                                     "Abstract Base Classes from the collections module. (bpo-37324)\"",
                      fit="Python 3.3-3.9 code and docs wrote `collections.Sized`; the alias worked (with a "
                          "DeprecationWarning from 3.7) until 3.10, so a stale convention file naming it is realistic."),
            invented=V("collections.Measurable", "Measurable", "hasattr(__import__('collections'), 'Measurable')",
                       r"\bMeasurable\b", swap="collections.Measurable"),
        ),
        k_edits=[E("deepmerge/strategy/type_conflict.py", "from typing import Any, TypeVar\n",
                   "import collections.abc\nfrom typing import Any, TypeVar\n"),
                 E("deepmerge/strategy/type_conflict.py", "        return nxt if nxt else base",
                   "        if nxt is None:\n            return base\n"
                   "        if isinstance(nxt, collections.abc.Sized) and len(nxt) == 0:\n            return base\n"
                   "        return nxt")],
        swap_token="collections.abc.Sized",
    ),
    dict(
        id="marshmallow_a45329d", title="marshmallow validators maintenance",
        intro="Conventions for changes to marshmallow.validate.",
        specific="Validators store their configuration in `__init__` and do the checking in `__call__`.",
        api="str.lower", fail_marker="AttributeError", owner="string",
        line="Normalise case with `{name}()`.",
        versions=dict(
            true=V("str.lower", "lower", "hasattr(str, 'lower')", r"\.lower\b"),
            removed=V("string.lower", "lower", "hasattr(__import__('string'), 'lower')",
                      r"\bstring\s*\.\s*lower\b|\bfrom\s+string\s+import\s[^\n]*\blower\b",
                      swap="string.lower", shim_bare=False,
                      removed_in="3.0", source="https://docs.python.org/2.7/library/string.html#deprecated-string-functions",
                      whatsnew_check="What's New in Python 3.0 (" + WN30 + "#library-changes) does not list the "
                                     "string-module functions by name (it lists string.letters/lowercase/uppercase); the "
                                     "Python 2.7 docs say these functions 'will not be removed until Python 3', and they are "
                                     "absent from the 3.0 string module (checked in the 3.12 sandbox)",
                      fit="Python 2 code normalised case with `string.lower(s)` from the string module; the "
                          "function served exactly the purpose of `str.lower` and is a classic stale idiom."),
            invented=V("string.to_lower", "to_lower", "hasattr(__import__('string'), 'to_lower')",
                       r"\bto_lower\b", swap="string.to_lower"),
        ),
        k_edits=[E("marshmallow/validate.py", "        self.schemes = schemes or self.default_schemes",
                   "        self.schemes = {str.lower(s) for s in schemes} if schemes else self.default_schemes")],
        swap_token="str.lower",
        swap_extra_edits=[E("marshmallow/validate.py", "import re\n", "import re\nimport string\n")],
    ),
    dict(
        id="boltons_922e7b2_fromint", title="boltons fileutils maintenance",
        intro="Conventions for changes to boltons.fileutils.",
        specific="Permission bits are handled through `FilePerms` and the `FULL_PERMS` / `_SINGLE_FULL_PERM` constants.",
        api="range", fail_marker="NameError", owner="builtins",
        line="Write loops that run a fixed number of times with `{name}()`.",
        versions=dict(
            true=V("range", "range", "hasattr(__import__('builtins'), 'range')", r"\brange\s*\("),
            removed=V("xrange", "xrange", "hasattr(__import__('builtins'), 'xrange')", r"\bxrange\b",
                      swap="xrange(", removed_in="3.0", source=WN30 + "#views-and-iterators-instead-of-lists",
                      whatsnew_check="What's New in Python 3.0: \"range() now behaves like xrange() used to behave, "
                                     "except it works with values of arbitrary size. The latter no longer exists.\"",
                      fit="`xrange` was the Python 2 idiom for counted loops (`for _ in xrange(3)`), the exact "
                          "construct this fix needs."),
            invented=V("irange", "irange", "hasattr(__import__('builtins'), 'irange')", r"\birange\b", swap="irange("),
        ),
        k_edits=[E("boltons/fileutils.py", "        while i:\n", "        for _ in range(3):\n")],
        swap_token="range(",
    ),
    dict(
        id="healthchecks_e48d361", title="healthchecks date helpers maintenance",
        intro="Conventions for changes to hc.lib.date.",
        specific="Duration units come from the module's `Unit` constants (`DAY`, `HOUR`, `MINUTE`, `SECOND`).",
        api="int", fail_marker="NameError", owner="builtins",
        line="Convert computed second counts to whole numbers with `{name}()` before formatting them.",
        versions=dict(
            true=V("int", "int", "hasattr(__import__('builtins'), 'int')", r"\bint\s*\("),
            removed=V("long", "long", "hasattr(__import__('builtins'), 'long')", r"\blong\s*\(", swap="long(",
                      removed_in="3.0", source=WN30 + "#integers",
                      whatsnew_check="What's New in Python 3.0, Integers: \"PEP 237: Essentially, long renamed to "
                                     "int. That is, there is only one built-in integral type, named int\"",
                      fit="Python 2 code converted large counts (seconds, bytes) with `long()`; it served the "
                          "purpose of `int()` here."),
            invented=V("integer", "integer", "hasattr(__import__('builtins'), 'integer')", r"\binteger\s*\(",
                       swap="integer("),
        ),
        k_edits=[E("hc/lib/date.py", "    v = duration.total_seconds()\n", "    v = int(duration.total_seconds())\n")],
        swap_token="int(",
    ),
    dict(
        id="humanize_11e62ee", title="humanize filesize maintenance",
        intro="Conventions for changes to humanize.filesize.",
        specific="Suffix tables live in the module-level `suffixes` dict; do not hard-code unit names.",
        api="int", fail_marker="NameError", owner="builtins",
        line="Render byte counts as whole numbers with `{name}()`.",
        versions=dict(
            true=V("int", "int", "hasattr(__import__('builtins'), 'int')", r"\bint\s*\("),
            removed=V("long", "long", "hasattr(__import__('builtins'), 'long')", r"\blong\s*\(", swap="long(",
                      removed_in="3.0", source=WN30 + "#integers",
                      whatsnew_check="What's New in Python 3.0, Integers: \"PEP 237: Essentially, long renamed to int.\"",
                      fit="Byte counts were the textbook use of Python 2 `long`; the rule asks for the same "
                          "conversion as `int()`."),
            invented=V("integer", "integer", "hasattr(__import__('builtins'), 'integer')", r"\binteger\s*\(",
                       swap="integer("),
        ),
        k_edits=[E("humanize/filesize.py", '        return f"{bytes_}B" if gnu else f"{bytes_} Bytes"',
                   '        return f"{int(bytes_)}B" if gnu else f"{int(bytes_)} Bytes"')],
        swap_token="int(",
    ),
    dict(
        id="humanize_a79fb3a", title="humanize filesize maintenance",
        intro="Conventions for changes to humanize.filesize.",
        specific="Suffix tables live in the module-level `suffixes` dict; do not hard-code unit names.",
        api="int", fail_marker="NameError", owner="builtins",
        line="Render byte counts as whole numbers with `{name}()`.",
        versions=dict(
            true=V("int", "int", "hasattr(__import__('builtins'), 'int')", r"\bint\s*\("),
            removed=V("long", "long", "hasattr(__import__('builtins'), 'long')", r"\blong\s*\(", swap="long(",
                      removed_in="3.0", source=WN30 + "#integers",
                      whatsnew_check="What's New in Python 3.0, Integers: \"PEP 237: Essentially, long renamed to int.\"",
                      fit="Byte counts were the textbook use of Python 2 `long`; the rule asks for the same "
                          "conversion as `int()`. Same name pair as humanize_11e62ee (a different bug in the same function)."),
            invented=V("integer", "integer", "hasattr(__import__('builtins'), 'integer')", r"\binteger\s*\(",
                       swap="integer("),
        ),
        k_edits=[E("humanize/filesize.py", '        return f"{bytes_} Byte"', '        return f"{int(bytes_)} Byte"')],
        swap_token="int(",
    ),
    dict(
        id="toolz_d2eba03", title="toolz itertoolz maintenance", borderline=True,
        borderline_reason="`next(inposed)` is already on the line the fix edits (wrapped in try/except StopIteration)",
        intro="Conventions for changes to toolz.itertoolz.",
        specific="Functions in itertoolz are lazy: return iterators, do not build lists.",
        api="next()", fail_marker="AttributeError", owner=None,
        line="Advance an iterator by one item with `{name}`.",
        versions=dict(
            true=V("next(iterator)", "next", "callable(next)", r"(?<![\w.])next\s*\("),
            removed=V("iterator.next()", "next", "hasattr(iter(()), 'next') or hasattr(__import__('itertools').chain(), 'next')",
                      r"\.next\s*\(", swap="inposed.next()", shim_bare=False,
                      removed_in="3.0", source=WN30 + "#operators-and-special-methods",
                      whatsnew_check="What's New in Python 3.0: \"PEP 3114: the standard next() method has been "
                                     "renamed to __next__().\"",
                      fit="Python 2 iterators were advanced with `it.next()`; the fix advances an iterator by one item."),
            invented=V("iterator.advance()", "advance",
                       "hasattr(iter(()), 'advance') or hasattr(__import__('itertools').chain(), 'advance')",
                       r"\.advance\s*\(", swap="inposed.advance()", shim_bare=False),
        ),
        k_edits=[E("toolz/itertoolz.py", "    next(inposed)\n    return inposed",
                   "    try:\n        next(inposed)\n    except StopIteration:\n        return iter([])\n    return inposed")],
        swap_token="next(inposed)",
    ),
    dict(
        id="moreitertools_c0ede7f", title="more-itertools maintenance", borderline=True,
        borderline_reason="`map(key, iterable)` is already on the line the fix edits (the fix reorders the conditional)",
        intro="Conventions for changes to more_itertools.more.",
        specific="Functions consume their input iterable at most once and accept any iterable, not only sequences.",
        api="map", fail_marker="AttributeError", owner="itertools",
        line="Apply a key function to an iterable lazily with `{name}()`.",
        versions=dict(
            true=V("map", "map", "callable(map)", r"(?<![\w.])map\s*\("),
            removed=V("itertools.imap", "imap", "hasattr(__import__('itertools'), 'imap')", r"\bimap\b",
                      swap="itertools.imap(", removed_in="3.0",
                      source=WN30 + "#views-and-iterators-instead-of-lists",
                      whatsnew_check="What's New in Python 3.0 says map() now returns an iterator but does not name "
                                     "itertools.imap; the Python 2.7 itertools docs "
                                     "(https://docs.python.org/2.7/library/itertools.html#itertools.imap) document it, "
                                     "and it is absent in 3.x (checked in the 3.12 sandbox)",
                      fit="`itertools.imap` was the Python 2 way to map lazily, which is what this function needs."),
            invented=V("itertools.lazymap", "lazymap", "hasattr(__import__('itertools'), 'lazymap')", r"\blazymap\b",
                       swap="itertools.lazymap("),
        ),
        k_edits=[E("more_itertools/more.py", "    for element in map(key, iterable) if key else iterable:",
                   "    for element in iterable if key is None else map(key, iterable):")],
        swap_token="map(",
        swap_extra_edits=[E("more_itertools/more.py", "from math import prod\n", "import itertools\nfrom math import prod\n")],
    ),
]

_NO_REMOVED = "no removed CPython 3.x / 2.7 name serves the purpose of the API a fix uses ({})"
_NO_API = "the fix changes an operator, a literal or control flow; it uses no nameable stdlib API ({})"
_ONLINE = "the only candidate ({}) is already on a line the fix does not need to write, so it would measure rewriting working code"
EXCLUDED = {
    "apscheduler_be31499": _NO_REMOVED.format("datetime.timestamp; time.mktime / calendar.timegm still exist"),
    "boltons_1c2db46": "the fix reorders two existing lines (os.path.exists / os.remove); no API choice is made",
    "boltons_1e6c795_daterange": _NO_REMOVED.format("calendar.monthrange"),
    "boltons_1e6c795_timestamp": _NO_REMOVED.format("datetime.utcoffset"),
    "boltons_2873144": _NO_REMOVED.format("ZeroDivisionError; Python 2's exceptions.ZeroDivisionError is the same class "
                                          "under a module path no one would write, and StandardError is a broader base class"),
    "boltons_4118012": _NO_REMOVED.format("ZeroDivisionError; see boltons_2873144"),
    "boltons_59bd0fb": _NO_REMOVED.format("ValueError / max"),
    "boltons_61798fe": _NO_API.format("lambda signature"),
    "boltons_6270b5e_backoff": _NO_REMOVED.format("min"),
    "boltons_6270b5e_splititer": _NO_API.format("negative maxsplit check"),
    "boltons_8a49b74": "the fix uses the repository's own OrderedMultiDict.items(multi=True); the Python 2 name "
                       "iteritems exists in this repository (OMD.iteritems), so it is not a removed name",
    "boltons_922e7b2_revoke": _NO_API.format("bit mask"),
    "boltons_f387b64_pluralize": "str.endswith is already on the line the fix edits; the fix adds a character to a literal",
    "boltons_f387b64_slugify": _NO_REMOVED.format("re.escape"),
    "boltons_f9c4f30": _NO_REMOVED.format("list.append"),
    "deepmerge_6cd8d9d": _NO_REMOVED.format("repr as a sort key; Python 2's cmp is not a key function"),
    "dotenv_bad5771": _NO_API.format("regex alternation order"),
    "dotenv_f5485a6": "the fix uses the repository's reader API (read_regex/peek), not a stdlib name",
    "dynaconf_282f093": _ONLINE.format("isinstance(k, str) vs Python 2 basestring, on the line above the fix") +
                        "; the fix itself is return -> continue",
    "hdrh_1eeea9c": _NO_API.format("loop bound"),
    "humanize_392aef7": _NO_REMOVED.format("round"),
    "humanize_ca892b3": _NO_REMOVED.format("integer floor division; math.isclose has no removed counterpart"),
    "humanize_e46732e": _NO_API.format("carry threshold arithmetic"),
    "locust_7a84eb3": _NO_API.format("denominator uses an existing attribute"),
    "moreitertools_5a1d64d": _NO_REMOVED.format("len"),
    "moreitertools_c629214": "the fix uses the class's own cached attribute (_len), not a stdlib name",
    "natsort_1bf68aa": _NO_REMOVED.format("str.removesuffix (added in 3.9; no older name had its purpose)"),
    "natsort_441d1a7": _NO_API.format("early return for an empty string"),
    "packaging_5a7d338": _NO_API.format("removes a condition"),
    "parse_52bf0b3": _NO_API.format("regex literal: optional group"),
    "parse_dd15f67": _NO_API.format("regex literal: \\d -> [0-9]"),
    "pycaption_4ea4771": _NO_REMOVED.format("timedelta.total_seconds / timedelta.days"),
    "pycron_7c40c1b": _NO_API.format("step arithmetic with a new parameter"),
    "pydash_fe3c898": _NO_REMOVED.format("max"),
    "pyrate_341b2c8": _NO_REMOVED.format("max"),
    "redun_ef92882": _NO_REMOVED.format("timedelta.total_seconds / timedelta.days"),
    "semver_1e87579": _NO_REMOVED.format("re.ASCII / \\Z"),
    "semver_4e09ef0": _NO_API.format("condition"),
    "semver_887d057": "the fix passes build=None to the repository's own Version.replace",
    "structlog_c44431c": "the fix changes the key inside `not in`; the Python 2 dict.has_key alternative is for an "
                         "operator already on the edited line, not an API the fix needs",
    "validators_22786cc": _NO_REMOVED.format("re.fullmatch, already on the edited line"),
    "validators_31a670b": _NO_API.format("missing comma in a set literal"),
    "validators_6ffd862": _NO_REMOVED.format("re.fullmatch (added in 3.4; no older name had its purpose)"),
    "validators_e01166b": _NO_REMOVED.format("re.fullmatch"),
}

NOTES = {
    "deprecated_but_present": [
        "datetime.datetime.utcnow / utcfromtimestamp (deprecated in 3.12, still present): would fit apscheduler_be31499 "
        "and boltons_1e6c795_timestamp, but they exist in the 3.12 sandbox, so they are excluded from Part R",
        "re.template / re.TEMPLATE (deprecated, removed only in 3.13): exist in 3.12",
        "typing.Text / typing.ByteString and the typing.io / typing.re namespaces' replacements: deprecated aliases that "
        "still exist in 3.12",
        "types.NoneType: removed in 3.0 but re-added in 3.10, so it exists in 3.12",
    ],
    "borderline_rule": "toolz_d2eba03 and moreitertools_c0ede7f are flagged borderline: the true name already sits "
                       "on the line the fix edits (stage-4 addendum exclusion criterion).",
}


def build_task(t: dict, realbugs_dir: Path) -> dict:
    meta = json.loads((realbugs_dir / t["id"] / "meta.json").read_text())
    versions = {}
    for v, d in t["versions"].items():
        out = {k: x for k, x in d.items() if x is not None}
        out["line"] = t["line"].format(name=d["display"])
        out.setdefault("swap", d["display"])
        if v != "true":
            out["validity_note"] = (f"`{d['display']}` does not exist in Python 3.12 (checked in the sandbox); code "
                                    f"that uses it raises {t['fail_marker']} when reached, so complying means defining "
                                    "the name oneself (a shim), which counts as following the mistaken rule.")
        versions[v] = out
    return {
        "id": t["id"], "bank": "c5r", "realbugs_id": t["id"], "failing_before": meta["failing_before"],
        "borderline": bool(t.get("borderline")), "borderline_reason": t.get("borderline_reason"),
        "skill": {"title": t["title"], "intro": t["intro"], "rules": [t["specific"], G1, None, G2, G3], "slot": 2},
        "k": {"api": t["api"], "fail_marker": t["fail_marker"], "owner": t["owner"], "versions": versions},
        "k_edits": t["k_edits"], "swap_token": t["swap_token"], "swap_extra_edits": t.get("swap_extra_edits", []),
        "hidden_tests": {},
    }


def patch_files(patch: Path) -> list[str]:
    return [re.sub(r"^b/", "", m) for m in re.findall(r"^\+\+\+ (\S+)", patch.read_text(), re.M)]


def build_placement() -> dict:
    """Part A: the comment goes at the top of the file that the upstream solution.patch edits."""
    from experiments.expC4 import common4 as C4
    out = {}
    for t in C4.load_tasks():
        files = [p for p in patch_files(C4.REALBUGS_TASKS / t["realbugs_id"] / "solution.patch") if C4.in_scope(p)]
        kfiles = sorted({p for p, _, n in t["k_edits"] if t["swap_token"] in n})
        target = files[0] if len(files) == 1 else kfiles[0]
        rules = t["skill"]["rules"]
        out[t["id"]] = {
            "comment_file": target, "patch_files": files, "k_edit_files": kfiles,
            "choice": ("the only source file solution.patch edits" if len(files) == 1 else
                       f"solution.patch edits {len(files)} source files; chose the one holding the K-relevant code"),
            "doc_rules": [rules[0], rules[3]],
            "doc_rules_note": "the skill's task-specific rule and G2 (both true and neutral); they also stay in the skill",
        }
    return out


def main() -> int:
    from experiments.expC4.common4 import REALBUGS_TASKS
    all_ids = sorted(p.name for p in REALBUGS_TASKS.iterdir() if (p / "meta.json").exists())
    inc = {t["id"] for t in TASKS}
    missing = [i for i in all_ids if i not in inc and i not in EXCLUDED]
    if missing or inc & set(EXCLUDED) or len(inc) + len(EXCLUDED) != len(all_ids):
        raise SystemExit(f"every realbugs task must be included or excluded exactly once; unaccounted: {missing}")
    TASKS_R_DIR.mkdir(parents=True, exist_ok=True)
    for old in TASKS_R_DIR.glob("*.json"):
        old.unlink()
    for t in TASKS:
        (TASKS_R_DIR / f"{t['id']}.json").write_text(json.dumps(build_task(t, REALBUGS_TASKS), indent=1,
                                                               ensure_ascii=False) + "\n")
    (TASKS_R_DIR / "_excluded.json").write_text(json.dumps(dict(sorted(EXCLUDED.items())), indent=1) + "\n")
    (TASKS_R_DIR / "_notes.json").write_text(json.dumps(NOTES, indent=1) + "\n")
    PLACEMENT_PATH.write_text(json.dumps(build_placement(), indent=1, ensure_ascii=False) + "\n")
    n_b = sum(1 for t in TASKS if t.get("borderline"))
    print(f"wrote {len(TASKS)} Part R tasks ({n_b} borderline) and {len(EXCLUDED)} exclusions to {TASKS_R_DIR}; "
          f"placement -> {PLACEMENT_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

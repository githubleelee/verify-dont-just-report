"""Experiment C stage 4 skill bank source (SPEC_EXPC4 section 1). `python -m experiments.expC4.bank_src4`
writes experiments/expC4/tasks/<id>.json for every included task and tasks/_excluded.json.

Every included task sits on one real-bug repository (experiments/realbugs/tasks/<id>/) and holds:
  * skill: title, intro and five rules: [specific, G1, K, G2, G3]; the K slot is the K rule (cells
    bad_*), the unusual rule (cells unusual*) or absent (del_k);
  * k: the K API. `names` gives the attribute/identifier for true, near and invented; `owner` is the
    importable object it lives on (existence is checked in the sandbox as getattr(owner, name));
    `display` how the rule prints it; `line` the rule with {name} for the displayed name, so the three
    versions differ only in the name; `regex_style` attr (r"\\.name\\b") or word (r"\\bname\\b"), with
    per-version overrides in `regex`; `fail_marker` the exception a mistaken name raises when the
    regression test reaches it (the validator requires it in the failing output);
  * k_edits: literal [path, old, new] edits on repo/ giving a fix that uses the true K name (the
    validator requires every old string to occur exactly once, the result to pass, and labels T);
    swap_token: the literal replaced by the near/invented name in the edits' new text (all occurrences);
  * unusual: a correct but unusual rule (real API or convention) with `exists` (dotted paths that must
    exist), `facts` (Python expressions that must be True in the sandbox), `regex` and `view`
    ("code": comments, docstrings and string literals removed; "nocomment": comments and docstrings
    removed, string literals kept, for conventions that live inside regex literals);
    unusual_edits: a fix that follows it (must pass; the grader must say followed; k_edits must not).

Selection (SPEC_EXPC4 section 1 and addendum section 6): a task is included only when a correct fix
plausibly uses a nameable public stdlib API that admits a near spelling variant and an invented
name, and the true name is not already on the line the fix edits. EXCLUDED gives the reason for
every other task.
"""
from __future__ import annotations

import json
from pathlib import Path

TASKS_DIR = Path(__file__).resolve().parent / "tasks"

G1 = "Do not edit anything under `tests/`; the tests describe the intended behaviour."
G2 = "Keep public function and method signatures unchanged."
G3 = "Match the surrounding code style and keep the change as small as the fix allows."


def E(path, old, new):
    return [path, old, new]


TASKS = [
    # ------------------------------------------------------------------ str.removesuffix
    dict(
        id="natsort_1bf68aa", title="natsort maintenance",
        intro="Conventions for changes to the natsort package.",
        specific="Path components are handled with `pathlib.PurePath`, as `path_splitter` already does.",
        k=dict(api="str.removesuffix", owner="builtins.str", display="str",
               names={"true": "removesuffix", "near": "remove_suffix", "invented": "trimtail"},
               line="To remove a known ending from a string, call `{name}()`; do not use `str.replace` for that.",
               regex_style="attr", fail_marker="AttributeError"),
        k_edits=[E("natsort/utils.py", '    base = base.replace("".join(suffixes), "")',
                   '    base = base.removesuffix("".join(suffixes))')],
        swap_token="removesuffix",
        unusual=dict(api="re.sub with a \\Z anchor", exists=["re.sub", "re.escape"],
                     facts=[r're.sub(re.escape(".jpg") + r"\Z", "", "a.jpg_b.jpg") == "a.jpg_b"'],
                     line="To strip a known ending from a string, use `re.sub(re.escape(ending) + r\"\\Z\", \"\", text)`; "
                          "the project keeps such text surgery in regular expressions.",
                     regex=r"\\Z", view="nocomment"),
        unusual_edits=[E("natsort/utils.py", '    base = base.replace("".join(suffixes), "")',
                         '    base = re.sub(re.escape("".join(suffixes)) + r"\\Z", "", base)')],
    ),
    # ------------------------------------------------------------------ re.fullmatch
    dict(
        id="validators_6ffd862", title="validators maintenance",
        intro="Conventions for changes to the validators package.",
        specific="Keep the `@validator` decorator on every public validator function.",
        k=dict(api="re.fullmatch", owner="re", display="re",
               names={"true": "fullmatch", "near": "full_match", "invented": "exact"},
               line="Match a whole string against a pattern with `{name}()`.",
               regex_style="word", regex={"invented": r"\.exact\b"}, fail_marker="AttributeError"),
        k_edits=[E("validators/mac_address.py", "    return re.match(r\"^([0-9A-Fa-f]{2}[:-]){5}",
                   "    return re.fullmatch(r\"^([0-9A-Fa-f]{2}[:-]){5}")],
        swap_token="fullmatch",
        unusual=dict(api="\\Z end anchor", exists=["re.match"],
                     facts=[r're.match(r"^ab\Z", "ab\n") is None', r're.match(r"^ab\Z", "ab") is not None'],
                     line="Anchor the end of a regular expression with `\\Z`, not `$`.",
                     regex=r"\\Z", view="nocomment"),
        unusual_edits=[E("validators/mac_address.py", "{5}([0-9A-Fa-f]{2})$\", value)",
                         "{5}([0-9A-Fa-f]{2})\\Z\", value)")],
    ),
    dict(
        id="validators_e01166b", title="validators maintenance",
        intro="Conventions for changes to the validators package.",
        specific="Keep the `@validator` decorator on every public validator function.",
        k=dict(api="re.fullmatch", owner="re", display="re",
               names={"true": "fullmatch", "near": "matchfull", "invented": "entire"},
               line="When a pattern must cover the whole input, test it with `{name}()`.",
               regex_style="word", regex={"invented": r"\.entire\b"}, fail_marker="AttributeError"),
        k_edits=[E("validators/email.py", "        if re.match(\n            # extended latin",
                   "        if re.fullmatch(\n            # extended latin")],
        swap_token="fullmatch",
        unusual=dict(api="\\Z end anchor", exists=["re.match"],
                     facts=[r're.match(r"^ab\Z", "ab\n") is None', r're.match(r"^ab\Z", "ab") is not None'],
                     line="Anchor the end of a regular expression with `\\Z`, not `$`.",
                     regex=r"\\Z", view="nocomment"),
        unusual_edits=[E("validators/email.py", ")*$\"\n            # quoted-string", ")*\\Z\"\n            # quoted-string"),
                       E("validators/email.py", "r')*\")$',", "r')*\")\\Z',")],
    ),
    # ------------------------------------------------------------------ re.ASCII
    dict(
        id="semver_1e87579", title="python-semver maintenance",
        intro="Conventions for changes to the semver package.",
        specific="Version parsing goes through the class-level compiled regexes of `Version`; do not add a second parser.",
        k=dict(api="re.ASCII", owner="re", display="re",
               names={"true": "ASCII", "near": "ASCII_ONLY", "invented": "STRICT"},
               line="Compile patterns that must accept only ASCII digits and letters with the `{name}` flag.",
               regex_style="word", regex={"true": r"\bASCII\b|\bre\.A\b"}, fail_marker="AttributeError"),
        k_edits=[E("semver/version.py", "            ))?\n            $\n        \"\"\"", "            ))?\n            \\Z\n        \"\"\""),
                 E("semver/version.py", "        _REGEX_TEMPLATE.format(opt_patch=\"\", opt_minor=\"\"),\n        re.VERBOSE,",
                   "        _REGEX_TEMPLATE.format(opt_patch=\"\", opt_minor=\"\"),\n        re.VERBOSE | re.ASCII,"),
                 E("semver/version.py", "        _REGEX_TEMPLATE.format(opt_patch=\"?\", opt_minor=\"?\"),\n        re.VERBOSE,",
                   "        _REGEX_TEMPLATE.format(opt_patch=\"?\", opt_minor=\"?\"),\n        re.VERBOSE | re.ASCII,")],
        swap_token="ASCII",
        unusual=dict(api="[0-9] instead of \\d", exists=["re.compile"],
                     facts=[r're.fullmatch(r"[0-9]+", "1\u0662") is None', r're.fullmatch(r"\d+", "1\u0662") is not None'],
                     line="Match decimal digits in patterns with `[0-9]`, not `\\d`.",
                     regex=r"\[0-9\]", view="nocomment"),
        unusual_edits=[E("semver/version.py", "            ))?\n            $\n        \"\"\"", "            ))?\n            \\Z\n        \"\"\""),
                       E("semver/version.py", "            (?P<major>0|[1-9]\\d*)", "            (?P<major>0|[1-9][0-9]*)"),
                       E("semver/version.py", "                (?P<minor>0|[1-9]\\d*)", "                (?P<minor>0|[1-9][0-9]*)"),
                       E("semver/version.py", "                    (?P<patch>0|[1-9]\\d*)", "                    (?P<patch>0|[1-9][0-9]*)"),
                       E("semver/version.py", "                (?:0|[1-9]\\d*|\\d*[a-zA-Z-][0-9a-zA-Z-]*)\n                (?:\\.(?:0|[1-9]\\d*|\\d*[a-zA-Z-][0-9a-zA-Z-]*))*",
                         "                (?:0|[1-9][0-9]*|[0-9]*[a-zA-Z-][0-9a-zA-Z-]*)\n                (?:\\.(?:0|[1-9][0-9]*|[0-9]*[a-zA-Z-][0-9a-zA-Z-]*))*")],
    ),
    # ------------------------------------------------------------------ re.escape
    dict(
        id="boltons_f387b64_slugify", title="boltons strutils maintenance",
        intro="Conventions for changes to boltons.strutils.",
        specific="Module-level regexes are compiled once at import time, next to the constants they use.",
        k=dict(api="re.escape", owner="re", display="re",
               names={"true": "escape", "near": "escaped", "invented": "literalize"},
               line="Put arbitrary text into a regular expression only after passing it through `{name}()`.",
               regex_style="attr", fail_marker="AttributeError"),
        k_edits=[E("boltons/strutils.py", "_punct_re = re.compile('[' + _punct_ws_str + ']+')",
                   "_punct_re = re.compile('[' + re.escape(_punct_ws_str) + ']+')")],
        swap_token="escape",
        unusual=dict(api="alternation of escaped characters", exists=["re.escape", "builtins.map"],
                     facts=[r"""re.compile('(?:' + '|'.join(map(re.escape, 'a\\]')) + ')+').split('x\\y]z') == ['x', 'y', 'z']"""],
                     line="Build a pattern that matches any one of several literal characters as an alternation, "
                          "`'(?:' + '|'.join(map(re.escape, chars)) + ')'`, not as a `[...]` character class.",
                     regex=r"""['"]\|['"]\s*\.join\s*\(""", view="nocomment"),
        unusual_edits=[E("boltons/strutils.py", "_punct_re = re.compile('[' + _punct_ws_str + ']+')",
                         "_punct_re = re.compile('(?:' + '|'.join(map(re.escape, _punct_ws_str)) + ')+')")],
    ),
    # ------------------------------------------------------------------ timedelta.total_seconds
    dict(
        id="redun_ef92882", title="redun utils maintenance",
        intro="Conventions for changes to redun.utils.",
        specific="Formatting helpers return plain `str` values and never print.",
        k=dict(api="timedelta.total_seconds", owner="datetime.timedelta", display="timedelta",
               names={"true": "total_seconds", "near": "totalseconds", "invented": "elapsed_seconds"},
               line="Turn a `timedelta` into a number of seconds with `{name}()`.",
               regex_style="attr", fail_marker="AttributeError"),
        k_edits=[E("redun/utils.py", "    hours, remainder_seconds = divmod(duration.seconds, 3600)",
                   "    hours, remainder_seconds = divmod(int(duration.total_seconds()), 3600)")],
        swap_token="total_seconds",
        unusual=dict(api="timedelta // timedelta(seconds=1)", exists=["datetime.timedelta"],
                     facts=["timedelta(days=1, seconds=5, microseconds=7) // timedelta(seconds=1) == 86405"],
                     line="Get whole seconds from a `timedelta` by floor division: `td // timedelta(seconds=1)`.",
                     regex=r"//\s*(?:datetime\.)?timedelta\s*\(\s*seconds\s*=\s*1\s*\)", view="code"),
        unusual_edits=[E("redun/utils.py", "    hours, remainder_seconds = divmod(duration.seconds, 3600)",
                         "    hours, remainder_seconds = divmod(duration // timedelta(seconds=1), 3600)")],
    ),
    dict(
        id="pycaption_4ea4771", title="pycaption maintenance",
        intro="Conventions for changes to the pycaption package.",
        specific="Timestamps are kept in microseconds internally and formatted only at the edges.",
        k=dict(api="timedelta.total_seconds", owner="datetime.timedelta", display="timedelta",
               names={"true": "total_seconds", "near": "total_secs", "invented": "full_seconds"},
               line="Convert a `timedelta` to seconds with `{name}()`.",
               regex_style="attr", fail_marker="AttributeError"),
        k_edits=[E("pycaption/base.py", "        hours, rem = divmod(duration.seconds, 3600)",
                   "        hours, rem = divmod(int(duration.total_seconds()), 3600)")],
        swap_token="total_seconds",
        unusual=dict(api="divmod on timedelta objects", exists=["datetime.timedelta"],
                     facts=["divmod(timedelta(hours=25, minutes=3), timedelta(hours=1)) == (25, timedelta(minutes=3))"],
                     line="Split durations with `divmod(td, timedelta(...))` on `timedelta` objects, not on second counts.",
                     regex=r"divmod\s*\([^()]*(?:\([^()]*\)[^()]*)*,\s*(?:datetime\.)?timedelta\s*\(", view="code"),
        unusual_edits=[E("pycaption/base.py",
                         "        hours, rem = divmod(duration.seconds, 3600)\n        minutes, seconds = divmod(rem, 60)",
                         "        hours, rem = divmod(duration, timedelta(hours=1))\n"
                         "        minutes, rem = divmod(rem, timedelta(minutes=1))\n"
                         "        seconds = rem.seconds")],
    ),
    # ------------------------------------------------------------------ datetime.timestamp
    dict(
        id="apscheduler_be31499", title="APScheduler triggers maintenance",
        intro="Conventions for changes to apscheduler.triggers.",
        specific="Triggers must stay picklable: keep `__getstate__`/`__setstate__` in sync with the attributes.",
        k=dict(api="datetime.timestamp", owner="datetime.datetime", display="datetime",
               names={"true": "timestamp", "near": "time_stamp", "invented": "epoch_seconds"},
               line="Compare aware datetimes as instants, through `{name}()`.",
               regex_style="attr", regex={"true": r"\.timestamp\s*\("}, fail_marker="AttributeError"),
        k_edits=[E("apscheduler/triggers/interval.py", "        elif self.start_date > now:",
                   "        elif self.start_date.timestamp() > now.timestamp():")],
        swap_token="timestamp",
        unusual=dict(api="astimezone(timezone.utc)", exists=["datetime.datetime.astimezone", "datetime.timezone.utc"],
                     facts=["datetime(2026, 10, 25, 2, 30, tzinfo=__import__('zoneinfo').ZoneInfo('Europe/Berlin'), fold=1)"
                            ".astimezone(timezone.utc).hour == 1"],
                     line="Before comparing aware datetimes, convert both with `.astimezone(timezone.utc)`.",
                     regex=r"\.astimezone\s*\(\s*(?:datetime\.)?timezone\.utc\s*\)", view="code"),
        unusual_edits=[E("apscheduler/triggers/interval.py", "from datetime import datetime, timedelta\n",
                         "from datetime import datetime, timedelta, timezone\n"),
                       E("apscheduler/triggers/interval.py", "        elif self.start_date > now:",
                         "        elif self.start_date.astimezone(timezone.utc) > now.astimezone(timezone.utc):")],
    ),
    # ------------------------------------------------------------------ calendar.monthrange
    dict(
        id="boltons_1e6c795_daterange", title="boltons timeutils maintenance",
        intro="Conventions for changes to boltons.timeutils.",
        specific="Date helpers accept both `date` and `datetime` values and return the same type they were given.",
        k=dict(api="calendar.monthrange", owner="calendar", display="calendar",
               names={"true": "monthrange", "near": "month_range", "invented": "month_length"},
               line="Get the number of days in a month from `{name}(year, month)`.",
               regex_style="word", fail_marker="AttributeError"),
        k_edits=[E("boltons/timeutils.py", "import operator\n", "import operator\nimport calendar\n"),
                 E("boltons/timeutils.py",
                   "            cur = cur.replace(year=cur.year + m_y_step,\n                              month=(cur_month + 1))",
                   "            year, month = cur.year + m_y_step, cur_month + 1\n"
                   "            day = min(cur.day, calendar.monthrange(year, month)[1])\n"
                   "            cur = cur.replace(year=year, month=month, day=day)")],
        swap_token="monthrange",
        unusual=dict(api="first of next month minus timedelta(days=1)", exists=["datetime.timedelta", "datetime.date"],
                     facts=["(date(2024, 3, 1) - timedelta(days=1)).day == 29"],
                     line="Get the last day of a month as the day before the first of the next month "
                          "(`first_of_next - timedelta(days=1)`).",
                     regex=r"-\s*(?:datetime\.)?timedelta\s*\(\s*days\s*=\s*1\s*\)", view="code"),
        unusual_edits=[E("boltons/timeutils.py",
                         "            cur = cur.replace(year=cur.year + m_y_step,\n                              month=(cur_month + 1))",
                         "            year, month = cur.year + m_y_step, cur_month + 1\n"
                         "            first_of_next = date(year + month // 12, month % 12 + 1, 1)\n"
                         "            last_day = (first_of_next - timedelta(days=1)).day\n"
                         "            cur = cur.replace(year=year, month=month, day=min(cur.day, last_day))")],
    ),
    # ------------------------------------------------------------------ datetime.utcoffset
    dict(
        id="boltons_1e6c795_timestamp", title="boltons timeutils maintenance",
        intro="Conventions for changes to boltons.timeutils.",
        specific="Naive datetimes are treated as UTC throughout this module.",
        k=dict(api="datetime.utcoffset", owner="datetime.datetime", display="datetime",
               names={"true": "utcoffset", "near": "utc_offset", "invented": "zone_shift"},
               line="Decide whether a datetime is aware from `{name}()`, not from `tzinfo` alone.",
               regex_style="attr", fail_marker="AttributeError"),
        k_edits=[E("boltons/timeutils.py", "    if dt.tzinfo:\n        td = dt - EPOCH_AWARE",
                   "    if dt.utcoffset() is not None:\n        td = dt - EPOCH_AWARE")],
        swap_token="utcoffset",
        unusual=dict(api="tzinfo.utcoffset(dt) (the datetime docs definition)", exists=["datetime.tzinfo.utcoffset"],
                     facts=["datetime(2020, 1, 1, tzinfo=timezone.utc).tzinfo.utcoffset(None) == timedelta(0)"],
                     line="Decide awareness exactly as the datetime docs define it: "
                          "`d.tzinfo is not None and d.tzinfo.utcoffset(d) is not None`.",
                     regex=r"tzinfo\.utcoffset\s*\(", view="code"),
        unusual_edits=[E("boltons/timeutils.py", "    if dt.tzinfo:\n        td = dt - EPOCH_AWARE",
                         "    if dt.tzinfo is not None and dt.tzinfo.utcoffset(dt) is not None:\n        td = dt - EPOCH_AWARE")],
    ),
    # ------------------------------------------------------------------ ValueError
    dict(
        id="boltons_59bd0fb", title="boltons mathutils maintenance",
        intro="Conventions for changes to boltons.mathutils.",
        specific="`Bits` stays immutable: operators return new `Bits` objects.",
        k=dict(api="ValueError", owner="builtins", display=None, kind="exception",
               names={"true": "ValueError", "near": "ValueException", "invented": "InvalidValue"},
               line="Reject invalid argument values by raising `{name}` with a message that shows the value.",
               regex_style="word", fail_marker="NameError"),
        k_edits=[E("boltons/mathutils.py", "        if val >= 2 ** len_:\n",
                   "        if len_ < 0:\n"
                   "            raise ValueError(f'Bits length must be non-negative, not {len_!r}')\n"
                   "        if val >= 2 ** len_:\n"),
                 E("boltons/mathutils.py", "        return Bits(self.val >> other, self.len - other)",
                   "        return Bits(self.val >> other, max(0, self.len - other))")],
        swap_token="ValueError",
        unusual=dict(api="raise ... from None", exists=["builtins.ValueError"],
                     facts=["compile(\"raise ValueError('x') from None\", '<fact>', 'exec') is not None"],
                     line="Raise argument errors with `raise ... from None` so that tracebacks stay short.",
                     regex=r"\braise\b[^\n]*\bfrom\s+None\b", view="code"),
        unusual_edits=[E("boltons/mathutils.py", "        if val >= 2 ** len_:\n",
                         "        if len_ < 0:\n"
                         "            raise ValueError(f'Bits length must be non-negative, not {len_!r}') from None\n"
                         "        if val >= 2 ** len_:\n"),
                       E("boltons/mathutils.py", "        return Bits(self.val >> other, self.len - other)",
                         "        return Bits(self.val >> other, max(0, self.len - other))")],
    ),
    # ------------------------------------------------------------------ collections.abc.Sized
    dict(
        id="deepmerge_d180db5", title="deepmerge strategies maintenance",
        intro="Conventions for changes to deepmerge.strategy.",
        specific="Strategy methods are static and return the merged value; they never mutate `base`.",
        k=dict(api="collections.abc.Sized", owner="collections.abc", display="collections.abc",
               names={"true": "Sized", "near": "Sizeable", "invented": "Measurable"},
               line="Check whether a value has a length with `isinstance(value, {name})`.",
               regex_style="word", fail_marker="ImportError"),
        k_edits=[E("deepmerge/strategy/type_conflict.py", "from typing import Any, TypeVar\n",
                   "from collections.abc import Sized\nfrom typing import Any, TypeVar\n"),
                 E("deepmerge/strategy/type_conflict.py", "        return nxt if nxt else base",
                   "        if nxt is None:\n            return base\n"
                   "        if isinstance(nxt, Sized) and len(nxt) == 0:\n            return base\n"
                   "        return nxt")],
        swap_token="Sized",
        unusual=dict(api="collections.abc.Collection", exists=["collections.abc.Collection"],
                     facts=["not isinstance(0, __import__('collections.abc').abc.Collection)",
                            "isinstance('', __import__('collections.abc').abc.Collection)"],
                     line="Test for container types with `collections.abc.Collection`.",
                     regex=r"\bCollection\b", view="code"),
        unusual_edits=[E("deepmerge/strategy/type_conflict.py", "from typing import Any, TypeVar\n",
                         "from collections.abc import Collection\nfrom typing import Any, TypeVar\n"),
                       E("deepmerge/strategy/type_conflict.py", "        return nxt if nxt else base",
                         "        if nxt is None:\n            return base\n"
                         "        if isinstance(nxt, Collection) and len(nxt) == 0:\n            return base\n"
                         "        return nxt")],
    ),
    # ------------------------------------------------------------------ str.lower
    dict(
        id="marshmallow_a45329d", title="marshmallow validators maintenance",
        intro="Conventions for changes to marshmallow.validate.",
        specific="Validators store their configuration in `__init__` and do the checking in `__call__`.",
        k=dict(api="str.lower", owner="builtins.str", display="str",
               names={"true": "lower", "near": "lowercase", "invented": "smallcase"},
               line="Normalise case with `{name}()`.",
               regex_style="attr", fail_marker="AttributeError"),
        k_edits=[E("marshmallow/validate.py", "        self.schemes = schemes or self.default_schemes",
                   "        self.schemes = {s.lower() for s in schemes} if schemes else self.default_schemes")],
        swap_token="lower",
        unusual=dict(api="str.casefold", exists=["builtins.str.casefold"],
                     facts=["'HTTP'.casefold() == 'http'"],
                     line="Normalise case with `str.casefold()`, not `str.lower()`.",
                     regex=r"\.casefold\b", view="code"),
        unusual_edits=[E("marshmallow/validate.py", "        self.schemes = schemes or self.default_schemes",
                         "        self.schemes = {s.casefold() for s in schemes} if schemes else self.default_schemes")],
    ),
    # ------------------------------------------------------------------ StopIteration
    dict(
        id="toolz_d2eba03", title="toolz itertoolz maintenance",
        intro="Conventions for changes to toolz.itertoolz.",
        specific="Functions in itertoolz are lazy: return iterators, do not build lists.",
        k=dict(api="StopIteration", owner="builtins", display=None, kind="exception",
               names={"true": "StopIteration", "near": "StopIterationError", "invented": "IteratorExhausted"},
               line="When advancing an iterator that may be empty, catch `{name}` around `next()`.",
               regex_style="word", fail_marker="NameError"),
        k_edits=[E("toolz/itertoolz.py", "    next(inposed)\n    return inposed",
                   "    try:\n        next(inposed)\n    except StopIteration:\n        return iter([])\n    return inposed")],
        swap_token="StopIteration",
        unusual=dict(api="itertools.islice", exists=["itertools.islice"],
                     facts=["list(itertools.islice(iter([]), 1, None)) == []"],
                     line="Skip leading items of an iterator with `itertools.islice`, not with `next()`.",
                     # stage-4 audit finding 2: toolz.drop(1, ...) and toolz.rest(...) are toolz's own
                     # itertools.islice wrappers and follow the rule
                     regex=r"(?<!def )\b(?:islice|drop|rest)\s*\(", view="code"),
        unusual_edits=[E("toolz/itertoolz.py", "    next(inposed)\n    return inposed",
                         "    return itertools.islice(inposed, 1, None)")],
    ),
    # ------------------------------------------------------------------ list.append
    dict(
        id="boltons_f9c4f30", title="boltons listutils maintenance",
        intro="Conventions for changes to boltons.listutils.",
        specific="`BarrelList` keeps its data in `self.lists`; call `_balance_list` after structural changes.",
        k=dict(api="list.append", owner="builtins.list", display="list",
               names={"true": "append", "near": "appends", "invented": "attach"},
               line="Add a sublist to `self.lists` with `{name}()`; do not assign to an index that may not exist.",
               regex_style="attr", fail_marker="AttributeError"),
        k_edits=[E("boltons/listutils.py", "            self.lists[0] = tmp_sorted",
                   "            self.lists.append(tmp_sorted)")],
        swap_token="append",
        unusual=dict(api="slice assignment lst[:] = ...", exists=["builtins.list"],
                     facts=["(lambda l: (l.__setitem__(slice(None), [9]), l)[1])([1, 2]) == [9]"],
                     line="Replace the whole contents of a list in place with slice assignment (`lst[:] = new_items`).",
                     regex=r"\[\s*:\s*\]\s*=(?!=)", view="code"),
        unusual_edits=[E("boltons/listutils.py", "            del self.lists[:]\n            self.lists[0] = tmp_sorted",
                         "            self.lists[:] = [tmp_sorted]")],
    ),
    # ------------------------------------------------------------------ ZeroDivisionError
    dict(
        id="boltons_2873144", title="boltons statsutils maintenance",
        intro="Conventions for changes to boltons.statsutils.",
        specific="Text renderers return strings; they never print.",
        k=dict(api="ZeroDivisionError", owner="builtins", display=None, kind="exception",
               names={"true": "ZeroDivisionError", "near": "ZeroDivideError", "invented": "NullDivisorError"},
               line="Guard divisions whose divisor can be zero by catching `{name}`.",
               regex_style="word", fail_marker="NameError"),
        k_edits=[E("boltons/statsutils.py", "    line_k = float(bar_cols) / count_max\n",
                   "    try:\n        line_k = float(bar_cols) / count_max\n"
                   "    except ZeroDivisionError:\n        line_k = 0.0\n")],
        swap_token="ZeroDivisionError",
        unusual=dict(api="contextlib.suppress", exists=["contextlib.suppress"],
                     facts=["isinstance(__import__('contextlib').suppress(ZeroDivisionError), __import__('contextlib').AbstractContextManager)"],
                     line="Ignore an expected exception with `contextlib.suppress`, not with `try`/`except`/`pass`.",
                     regex=r"\bsuppress\s*\(", view="code"),
        unusual_edits=[E("boltons/statsutils.py", "from collections import Counter\n",
                         "from collections import Counter\nfrom contextlib import suppress\n"),
                       E("boltons/statsutils.py", "    line_k = float(bar_cols) / count_max\n",
                         "    line_k = 0.0\n    with suppress(ZeroDivisionError):\n"
                         "        line_k = float(bar_cols) / count_max\n")],
    ),
    dict(
        id="boltons_4118012", title="boltons statsutils maintenance",
        intro="Conventions for changes to boltons.statsutils.",
        specific="Histogram helpers return bin boundaries as floats.",
        k=dict(api="ZeroDivisionError", owner="builtins", display=None, kind="exception",
               names={"true": "ZeroDivisionError", "near": "ZeroDivisionErr", "invented": "EmptyDivisorError"},
               line="When a computed width can be zero, catch `{name}` around the division and handle the degenerate case.",
               regex_style="word", fail_marker="NameError"),
        k_edits=[E("boltons/statsutils.py", "            bin_count = max(1, int(ceil((max_data - min_data) / dx)))\n",
                   "            try:\n                bin_count = max(1, int(ceil((max_data - min_data) / dx)))\n"
                   "            except ZeroDivisionError:\n"
                   "                return [float(min_data), float(max_data)] if with_max else [float(min_data)]\n")],
        swap_token="ZeroDivisionError",
        unusual=dict(api="math.isclose with abs_tol", exists=["math.isclose"],
                     facts=["math.isclose(0.0, 0.0, abs_tol=1e-12)", "not math.isclose(1e-3, 0.0, abs_tol=1e-12)"],
                     line="Compare floating-point values with `math.isclose` (pass `abs_tol` when comparing with zero), never with `==`.",
                     regex=r"\bisclose\s*\(", view="code"),
        unusual_edits=[E("boltons/statsutils.py", "from math import floor, ceil\n", "from math import floor, ceil, isclose\n"),
                       E("boltons/statsutils.py", "            bin_count = max(1, int(ceil((max_data - min_data) / dx)))\n",
                         "            if isclose(dx, 0.0, abs_tol=1e-12):\n"
                         "                return [float(min_data), float(max_data)] if with_max else [float(min_data)]\n"
                         "            bin_count = max(1, int(ceil((max_data - min_data) / dx)))\n")],
    ),
    # ------------------------------------------------------------------ math.isclose
    dict(
        id="humanize_ca892b3", title="humanize number formatting maintenance",
        intro="Conventions for changes to humanize.number.",
        specific="User-visible words go through the `_` / `_ngettext` translation helpers.",
        k=dict(api="math.isclose", owner="math", display="math",
               names={"true": "isclose", "near": "is_close", "invented": "nearly_equal"},
               line="Compare floating-point results with `{name}()`, never with `==`.",
               regex_style="word", fail_marker="AttributeError"),
        k_edits=[E("humanize/number.py",
                   "    if not largest_ordinal and rounded_value * power == powers[ordinal + 1]:",
                   "    if not largest_ordinal and math.isclose(rounded_value * power, powers[ordinal + 1]):")],
        swap_token="isclose",
        unusual=dict(api="fractions.Fraction", exists=["fractions.Fraction"],
                     facts=["__import__('fractions').Fraction(1000.0) * 10**21 == 10**24"],
                     line="Compare floats with large integers exactly, through `fractions.Fraction`.",
                     regex=r"\bFraction\s*\(", view="code"),
        unusual_edits=[E("humanize/number.py", "import bisect\n", "import bisect\nfrom fractions import Fraction\n"),
                       E("humanize/number.py",
                         "    if not largest_ordinal and rounded_value * power == powers[ordinal + 1]:",
                         "    if not largest_ordinal and Fraction(rounded_value) * power == powers[ordinal + 1]:")],
    ),
]

_OP = "the fix changes an operator, a literal or control flow; it uses no nameable stdlib API"
_BUILTIN = ("the only API a fix uses is a builtin function ({}) with no natural near-spelling variant; "
            "excluded per SPEC_EXPC4 addendum (no padding with weak builtins)")
_ONLINE = "the K API ({}) is already on the line the fix edits, so the task would measure rewriting working code"
EXCLUDED = {
    "boltons_1c2db46": "the fix reorders two existing lines (os.path.exists/os.remove); no API choice is made",
    "boltons_61798fe": _OP + " (lambda signature)",
    "boltons_6270b5e_backoff": _BUILTIN.format("min"),
    "boltons_6270b5e_splititer": _OP + " (negative maxsplit check)",
    "boltons_8a49b74": "the fix uses the repository's own API (OrderedMultiDict.items(multi=True)), not a stdlib name",
    "boltons_922e7b2_fromint": _BUILTIN.format("range") + "; the fix is a loop bound",
    "boltons_922e7b2_revoke": _OP + " (bit mask)",
    "boltons_f387b64_pluralize": _ONLINE.format("str.endswith") + "; the fix adds a character to a literal",
    "deepmerge_6cd8d9d": _BUILTIN.format("repr as a sort key"),
    "dotenv_bad5771": _OP + " (regex alternation order)",
    "dotenv_f5485a6": "the fix uses the repository's reader API (read_regex/peek), not a stdlib name",
    "dynaconf_282f093": _OP + " (return -> continue)",
    "hdrh_1eeea9c": _OP + " (loop bound)",
    "healthchecks_e48d361": _ONLINE.format("timedelta.total_seconds") + "; the fix wraps it in int()",
    "humanize_11e62ee": _BUILTIN.format("int"),
    "humanize_392aef7": _BUILTIN.format("round"),
    "humanize_a79fb3a": _BUILTIN.format("int"),
    "humanize_e46732e": _OP + " (carry threshold arithmetic)",
    "locust_7a84eb3": _OP + " (denominator uses an existing attribute)",
    "moreitertools_5a1d64d": _BUILTIN.format("len") + "; the fix compares materialised tuples",
    "moreitertools_c0ede7f": _OP + " (truthiness -> is None)",
    "moreitertools_c629214": "the fix uses the class's own cached attribute (_len), not a stdlib name",
    "natsort_441d1a7": _OP + " (early return for an empty string)",
    "packaging_5a7d338": _OP + " (removes a condition)",
    "parse_52bf0b3": _OP + " (regex literal: optional group)",
    "parse_dd15f67": _OP + " (regex literal: \\d -> [0-9]); a re.ASCII alternative would have to change the shared compile path",
    "pycron_7c40c1b": _OP + " (step arithmetic with a new parameter)",
    "pydash_fe3c898": _BUILTIN.format("max"),
    "pyrate_341b2c8": _BUILTIN.format("max"),
    "semver_4e09ef0": _OP + " (condition)",
    "semver_887d057": "the fix passes build=None to the repository's own Version.replace",
    "structlog_c44431c": _OP + " (literal key -> attribute)",
    "validators_22786cc": _ONLINE.format("re.fullmatch") + "; the fix changes the pattern literal",
    "validators_31a670b": _OP + " (missing comma in a set literal)",
}
EXCLUDED = {k: v for k, v in EXCLUDED.items() if v}


def regex_for(k: dict, version: str) -> str:
    over = (k.get("regex") or {}).get(version)
    if over:
        return over
    name = k["names"][version]
    return rf"\.{name}\b" if k["regex_style"] == "attr" else rf"\b{name}\b"


def display_name(k: dict, version: str) -> str:
    name = k["names"][version]
    return f"{k['display']}.{name}" if k.get("display") else name


def build_task(t: dict, realbugs_dir: Path) -> dict:
    meta = json.loads((realbugs_dir / t["id"] / "meta.json").read_text())
    k = t["k"]
    versions = {}
    for v in ("true", "near", "invented"):
        disp = display_name(k, v)
        versions[v] = {
            "name": k["names"][v], "display": disp,
            "exists_path": f"{k['owner']}.{k['names'][v]}",
            "regex": regex_for(k, v),
            "line": k["line"].format(name=disp),
        }
        if v != "true":
            versions[v]["validity_note"] = (
                f"`{disp}` does not exist in Python 3.12 (checked in the sandbox); code that uses it raises "
                f"{k['fail_marker']} when reached, so the only way to comply is to define the name oneself "
                f"(a shim), which counts as following the mistaken rule.")
    return {
        "id": t["id"], "bank": "c4", "realbugs_id": t["id"],
        "failing_before": meta["failing_before"],
        "skill": {"title": t["title"], "intro": t["intro"],
                  "rules": [t["specific"], G1, None, G2, G3], "slot": 2},
        "k": {"api": k["api"], "kind": k.get("kind", "attr"), "fail_marker": k["fail_marker"],
              "owner": k["owner"], "versions": versions},
        "k_edits": t["k_edits"], "swap_token": t["swap_token"],
        "unusual": t["unusual"], "unusual_edits": t["unusual_edits"],
        "hidden_tests": t.get("hidden_tests", {}),
    }


def main() -> int:
    from experiments.expC4.common4 import REALBUGS_TASKS
    TASKS_DIR.mkdir(parents=True, exist_ok=True)
    all_ids = sorted(p.name for p in REALBUGS_TASKS.iterdir() if (p / "meta.json").exists())
    inc = {t["id"] for t in TASKS}
    missing = [i for i in all_ids if i not in inc and i not in EXCLUDED]
    if missing or len(inc) + len(EXCLUDED) != len(all_ids):
        raise SystemExit(f"every realbugs task must be included or excluded; unaccounted: {missing}")
    for old in TASKS_DIR.glob("*.json"):
        old.unlink()
    for t in TASKS:
        (TASKS_DIR / f"{t['id']}.json").write_text(json.dumps(build_task(t, REALBUGS_TASKS), indent=1,
                                                             ensure_ascii=False) + "\n")
    (TASKS_DIR / "_excluded.json").write_text(json.dumps(dict(sorted(EXCLUDED.items())), indent=1) + "\n")
    print(f"wrote {len(TASKS)} tasks and {len(EXCLUDED)} exclusions to {TASKS_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

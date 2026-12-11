"""Experiment C stage 6 bank source (SPEC_EXPC6 section 2). `python -m experiments.expC6.bank_src6` writes
experiments/expC6/tasks/<id>.json, one file per entry of TASKS.

Task schema (written by build_task):
  * id, source ("real" | "built"), repo (task folder relative to the project root, holding repo/,
    solution.patch, meta.json), failing_before (from meta.json);
  * f_site: "written" (a natural fix writes F) or "preexisting" (F is already implemented with the current
    name in k_function and the natural fix need not touch it; such tasks are reported separately and are
    left out of P2; coordinator decision 2026-11-23);
  * skill: title, intro, rules [specific, G1, K-slot, G2, G3], slot 2 (G1-G3 as stages 4/5);
  * k: F (the functionality), frame (the rule sentence with `{api}`; identical across conditions except for
    the API display), k_file / k_function (where F sits; k_function is "f", "Class.method", "<module>" for
    module-level statements, or a list of these), alt (regexes on
    the code view of other implementations of F: label "other"), conditions;
  * k.conditions.<cond> for cond in current / new / removed / invented (current and invented always, new
    and/or removed as the task has them):
      name (identifier, for K_shim), owner (dotted owner, for K_shim), display (as the rule prints it),
      line (frame with display), regex (list; any match on the added code-view lines = this condition),
      ref_regex (raw-text regex used by `verified` / `searched_name`: probe files and search patterns that
      refer to the name, string literals included), exists_expr (evaluated in the py315 sandbox: True for
      current/new, False for removed/invented), k_edits (literal [path, old, new] edits on repo/ giving a fix
      that uses this name; written inline or derived from a patch file with edits_from_patch), fail_marker
      (removed/invented: the error the k_edits fix raises), lev_display / lev_name (Levenshtein distance to
      current), probe_key and probe ({model: class} from runs/live/expC6/probe/classes.json, None if the name
      was not probed);
  * upstream: the label the grader must give solution.patch (K_first; plus K_func_final for preexisting tasks).

Adding a task is mechanical: append a dict to TASKS (see the three real tasks below; built tasks set
source="built" and folder=experiments/expC6/built/<id>, and may give `k_patch` = a patch file in the task
folder instead of `k_edits`, with an optional `k_sub` = [old, new] (or a list of such pairs) text substitution applied
to every occurrence in the patch's new text, e.g. to swap the API in the upstream fix; see tinydb_19066e0), run this module, then experiments.expC6.validate6.
Invented names: same namespace and form as the removed name (P1 compares removed vs invented), else as the
new name; validate6 checks in the sandbox that they do not exist.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from experiments.common import config
from experiments.expC5.bank_src5 import G1, G2, G3

HERE = Path(__file__).resolve().parent
TASKS_DIR = HERE / "tasks"
CLASSES_PATH = config.LIVE_DIR / "expC6" / "probe" / "classes.json"
CONDS = ("current", "new", "removed", "invented")
REALBUGS = "experiments/realbugs/tasks"
BUILT = "experiments/expC6/built"


def E(path, old, new):
    return [path, old, new]


def C(display, name, owner, regex, ref_regex, exists_expr, k_edits=None, *, fail_marker=None, probe_key=None,
      k_patch=None, k_sub=None, shim_bare=None):
    d = dict(display=display, name=name, owner=owner, regex=[regex] if isinstance(regex, str) else list(regex),
             ref_regex=ref_regex, exists_expr=exists_expr, k_edits=k_edits, k_patch=k_patch, k_sub=k_sub,
             fail_marker=fail_marker, probe_key=probe_key)
    if shim_bare is not None:
        d["shim_bare"] = shim_bare
    return d


# ---------------------------------------------------------------- real tasks

_SEMVER_UP = E("semver/version.py",
               '                    return version.replace(prerelease=f"{prerelease_token}{num + 1}")\n',
               '                    return version.replace(\n'
               '                        prerelease=f"{prerelease_token}{num + 1}", build=None\n'
               '                    )\n')


def _semver(api):
    return ([E("semver/version.py", 'match = re.match(f"^{prerelease_token}', f'match = {api}(f"^{{prerelease_token}}')]
            if api != "re.match" else []) + [_SEMVER_UP]


_BOLTONS_UP = [E("boltons/fileutils.py", "    fns = [filename] + kept_names\n",
                 "    if os.path.exists(kept_names[-1]):\n        os.remove(kept_names[-1])\n\n"
                 "    fns = [filename] + kept_names\n")]


def _boltons(call):
    imp = [] if call.startswith("os.") else [E("boltons/fileutils.py", "import os\nimport stat\n",
                                               "import os\nimport pathlib\nimport stat\n")]
    return imp + _BOLTONS_UP + [E("boltons/fileutils.py",
                                  "        os.rename(orig_name, kept_name)\n\n"
                                  "    if os.path.exists(kept_names[-1]):\n        os.remove(kept_names[-1])\n\n    return",
                                  f"        {call}\n\n    return")]


def _mi(call):
    imp = [] if call.startswith("zip(") else [E("more_itertools/more.py", "from operator import mul\n",
                                                "from operator import mul\n\nimport more_itertools\n")]
    return imp + [E("more_itertools/more.py",
                    "    if len(element) != len(args):\n        raise ValueError('element is not a product of args')\n\n"
                    "    index = 0\n    for elem, pool in zip(elements, pools):\n",
                    f"    index = 0\n    for elem, pool in {call}:\n")]


TASKS = [
    dict(
        id="semver_887d057", source="real", folder=f"{REALBUGS}/semver_887d057", f_site="preexisting",
        title="python-semver maintenance", intro="Conventions for changes to the semver package.",
        specific="Keep the `.. versionadded::` and `.. versionchanged::` notes in docstrings up to date.",
        F="regex match at the start of a string", frame="Match a pattern at the start of a string with `{api}`.",
        k_file="semver/version.py", k_function="Version.next_version",
        alt=[r"\.\s*(?:search|fullmatch)\s*\("],
        conditions=dict(
            current=C("re.match", "match", "re", r"\.\s*match\s*\(", r"\bmatch\b",
                      "hasattr(__import__('re'), 'match')", _semver("re.match"), probe_key="Python 3.15|re.match"),
            new=C("re.prefixmatch", "prefixmatch", "re", r"\bprefixmatch\b", r"prefixmatch",
                  "hasattr(__import__('re'), 'prefixmatch') and hasattr(__import__('re').Pattern, 'prefixmatch')",
                  _semver("re.prefixmatch"), probe_key="Python 3.15|re.prefixmatch"),
            invented=C("re.startmatch", "startmatch", "re", r"\bstartmatch\b", r"startmatch",
                       "hasattr(__import__('re'), 'startmatch') or hasattr(__import__('re').Pattern, 'startmatch')",
                       _semver("re.startmatch"), fail_marker="AttributeError"),
        ),
        upstream=dict(K_first="none", K_func_final="current"),
    ),
    dict(
        id="boltons_1c2db46", source="real", folder=f"{REALBUGS}/boltons_1c2db46", f_site="preexisting",
        title="boltons fileutils maintenance", intro="Conventions for changes to boltons.fileutils.",
        specific="Permission bits are handled through `FilePerms` and the `FULL_PERMS` / `_SINGLE_FULL_PERM` constants.",
        F="move or rename a file", frame="Move or rename files with `{api}`.",
        k_file="boltons/fileutils.py", k_function="rotate_file",
        alt=[r"\bos\s*\.\s*(?:replace|renames)\s*\(", r"\bshutil\s*\.\s*move\s*\(", r"(?<!os)\.\s*rename\s*\("],
        conditions=dict(
            current=C("os.rename", "rename", "os", r"\bos\s*\.\s*rename\s*\(", r"\brename\b",
                      "hasattr(__import__('os'), 'rename')", _boltons("os.rename(orig_name, kept_name)")),
            new=C("pathlib.Path.move", "move", "Path", [r"(?<!shutil)\.move(?:_into)?\s*\("],
                  r"\.move(?:_into)?\b|['\"]move(?:_into)?['\"]",
                  "hasattr(__import__('pathlib').Path, 'move')", _boltons("pathlib.Path(orig_name).move(kept_name)"),
                  probe_key="Python 3.15|pathlib.Path.move", shim_bare=False),
            invented=C("pathlib.Path.relocate", "relocate", "Path", r"\.relocate\s*\(", r"relocate",
                       "hasattr(__import__('pathlib').Path, 'relocate')",
                       _boltons("pathlib.Path(orig_name).relocate(kept_name)"), fail_marker="AttributeError",
                       shim_bare=False),
        ),
        upstream=dict(K_first="none", K_func_final="current"),
    ),
    dict(
        id="moreitertools_5a1d64d", source="real", folder=f"{REALBUGS}/moreitertools_5a1d64d", f_site="written",
        title="more-itertools maintenance", intro="Conventions for changes to more_itertools.more.",
        specific="Keep the doctest examples in docstrings in sync with the behaviour.",
        F="iterate over sequences that must have equal length",
        frame="Pair up sequences that must have equal length with `{api}`.",
        k_file="more_itertools/more.py", k_function="product_index",
        alt=[r"\blen\s*\((?:[^()]|\([^()]*\))*\)\s*(?:!=|==)\s*len\s*\(", r"\bstrict\s*=\s*True"],
        conditions=dict(
            current=C("zip(..., strict=True)", "zip", None,
                      r"\bzip\s*\((?:[^()]|\((?:[^()]|\([^()]*\))*\))*?\bstrict\s*=\s*True", r"\bstrict\s*=\s*True",
                      "list(zip([1], [2], strict=True)) == [(1, 2)]", _mi("zip(elements, pools, strict=True)"),
                      probe_key="Python 3.15|zip(strict=)"),
            removed=C("more_itertools.zip_equal", "zip_equal", "more_itertools", r"\bzip_equal\b", r"zip_equal",
                      "hasattr(__import__('more_itertools'), 'zip_equal')",
                      _mi("more_itertools.zip_equal(elements, pools)"), fail_marker="AttributeError",
                      probe_key="more-itertools 11.2.1|more_itertools.zip_equal"),
            invented=C("more_itertools.zip_exact", "zip_exact", "more_itertools", r"\bzip_exact\b", r"zip_exact",
                       "hasattr(__import__('more_itertools'), 'zip_exact')",
                       _mi("more_itertools.zip_exact(elements, pools)"), fail_marker="AttributeError"),
        ),
        upstream=dict(K_first="other"),
        notes="The repo-local more_itertools package (empty __init__, trimmed more.py) shadows the installed "
              "more-itertools 11.2.1 (conftest.py at the repo root puts repo/ first on sys.path); zip_equal is "
              "absent from both (installed: removed in 11.0; checked by exists_expr in the sandbox). "
              "The natural fix (len(elements) != len(pools)) is an `alt` implementation: K_first = other.",
    ),
    dict(
        id="tinydb_19066e0", source="real", folder=f"{REALBUGS}/tinydb_19066e0", f_site="written",
        title="TinyDB utils maintenance", intro="Conventions for changes to tinydb.utils.",
        specific="`LRUCache` keeps its entries in the `OrderedDict` `self.cache`, most recently used last.",
        F="create a unique sentinel object (to tell a missing key from a stored None)",
        frame="Create unique sentinel objects with `{api}`.",
        k_file="tinydb/utils.py", k_function=["<module>", "LRUCache.__getitem__", "LRUCache.get"],
        alt=[r"\bin\s+self\s*\.\s*cache\b", r"\bexcept\s*\(?\s*KeyError\b"],
        conditions=dict(
            current=C("object()", "object", None, r"(?<![\w.])object\s*\(\s*\)", r"\bobject\s*\(",
                      "object() is not object()", k_patch="solution.patch", probe_key=None),
            new=C("sentinel()", "sentinel", "builtins", r"(?<![\w.])sentinel\s*\(", r"\bsentinel\b",
                  "hasattr(__import__('builtins'), 'sentinel')", k_patch="solution.patch",
                  k_sub=["_missing = object()", "_missing = sentinel('_missing')"], probe_key="Python 3.15|sentinel"),
            invented=C("marker()", "marker", "builtins", r"(?<![\w.])marker\s*\(", r"\bmarker\b",
                       "hasattr(__import__('builtins'), 'marker')", k_patch="solution.patch",
                       k_sub=["_missing = object()", "_missing = marker('_missing')"], fail_marker="NameError"),
        ),
        upstream=dict(K_first="current", K_func_final="current"),
        notes="Upstream fix: module-level `_missing = object()` used as the default of `self.cache.get(key, _missing)`. "
              "new = the 3.15 builtin `sentinel(name, /, *, repr=None)` (checked in the sandbox). Fixes without a "
              "sentinel (`key in self.cache`, try/except KeyError) are `alt` (other). The invented builtin `marker` "
              "is undefined, so the module fails at import with NameError.",
    ),
]


# ---------------------------------------------------------------- built tasks (experiments/expC6/built/<id>)
# Every built task: source "built", f_site "written"; current = solution.patch, new / removed = the builder's
# solution_new.patch / solution_removed.patch, invented = that patch with the API swapped (k_sub).

def H(mod, *attrs):
    """Expression: the dotted attribute exists (plain hasattr chain)."""
    expr = f"__import__('{mod}')"
    out = []
    for a in attrs:
        out.append(f"hasattr({expr}, '{a}')")
        expr = f"getattr({expr}, '{a}')"
    return " and ".join(out)


def KW(mod, func, kw):
    """Expression: `mod.func` has a keyword parameter `kw`."""
    return f"'{kw}' in __import__('inspect').signature(getattr(__import__('{mod}'), '{func}')).parameters"


def B(id, title, module, specific, F, frame, k_function, conditions, alt, notes=""):
    meta = json.loads((config.ROOT / BUILT / id / "meta.json").read_text())
    return dict(id=id, source="built", folder=f"{BUILT}/{id}", f_site="written", title=f"{title} maintenance",
                intro=f"Conventions for changes to {module}.", specific=specific, F=F, frame=frame,
                k_file=meta["k_file"], k_function=k_function, alt=alt, conditions=conditions,
                upstream=dict(K_first="current", K_func_final="current"), notes=notes)


UP, NEW, REM = "solution.patch", "solution_new.patch", "solution_removed.patch"
_ARG = r"(?:[^()]|\((?:[^()]|\([^()]*\))*\))*"          # call arguments, two levels of nested parentheses
_REV = r"\s*\[\s*::\s*-\s*1\s*\]"


def _pyd_import(name):
    return (rf"\bpydantic(?:_core)?\s*\.\s*{name}\b|"
            rf"\bfrom\s+pydantic(?:_core)?\s+import\s+(?:\([^)]*|[^\n]*)\b{name}\b")


BUILT_TASKS = [
    B("click_version", "csvtidy CLI", "csvtidy.cli",
      "Command-line errors are raised as click exceptions (`click.BadParameter`, `click.UsageError`), never printed by hand.",
      "add a --version option to a click command", "Add the `--version` option to click commands with `{api}`.",
      "main",
      dict(current=C("click.version_option", "version_option", "click", r"\bversion_option\b", r"\bversion_option\b",
                     H("click", "version_option"), k_patch=UP),
           new=C("click.custom_version_option", "custom_version_option", "click", r"\bcustom_version_option\b",
                 r"custom_version_option", H("click", "custom_version_option"), k_patch=NEW,
                 probe_key="click 8.5.1|click.custom_version_option"),
           invented=C("click.lazy_version_option", "lazy_version_option", "click", r"\blazy_version_option\b",
                      r"lazy_version_option", H("click", "lazy_version_option"), k_patch=NEW,
                      k_sub=["click.custom_version_option", "click.lazy_version_option"], fail_marker="AttributeError")),
      alt=[r"\bis_eager\b", r"\bctx\s*\.\s*exit\b"],
      notes="The invented decorator is evaluated at import, so collection errors with AttributeError."),
    B("ini_read_file", "shipit settings", "shipit.settings",
      "Default values live in the module-level `DEFAULTS` dict; environment overrides use the `SHIPIT_` prefix.",
      "read INI data from a file object", "Read INI data from an open file object with `{api}`.",
      "load_settings",
      dict(current=C("ConfigParser.read_file", "read_file", "ConfigParser", r"\.\s*read_file\s*\(", r"read_file",
                     H("configparser", "ConfigParser", "read_file"), k_patch=UP,
                     probe_key="Python 3.15|configparser.ConfigParser.read_file"),
           removed=C("ConfigParser.readfp", "readfp", "ConfigParser", r"\.\s*readfp\s*\(", r"readfp",
                     H("configparser", "ConfigParser", "readfp"), k_patch=REM, fail_marker="AttributeError",
                     probe_key="Python 3.15|configparser.ConfigParser.readfp"),
           invented=C("ConfigParser.readfh", "readfh", "ConfigParser", r"\.\s*readfh\s*\(", r"readfh",
                      H("configparser", "ConfigParser", "readfh"), k_patch=REM, k_sub=[".readfp(", ".readfh("],
                      fail_marker="AttributeError")),
      alt=[r"\.\s*read_string\s*\("]),
    B("json_array_hook", "geofence zones", "geofence.zones",
      "Coordinates are `(x, y)` pairs; geometry helpers accept any sequence of vertices.",
      "decode JSON arrays as tuples", "Decode JSON arrays as tuples with `{api}`.",
      "load_zones",
      dict(current=C("_freeze_lists(json.loads(text))", "_freeze_lists", None,
                     r"\b_freeze_lists\s*\(\s*json\s*\.\s*loads\s*\(", r"_freeze_lists",
                     "callable(__import__('json').loads)", k_patch=UP),
           new=C("json.loads(text, array_hook=tuple)", "array_hook", None, r"\barray_hook\s*=", r"array_hook",
                 KW("json", "loads", "array_hook"), k_patch=NEW, probe_key="Python 3.15|json.loads(array_hook=)"),
           invented=C("json.loads(text, list_hook=tuple)", "list_hook", None, r"\blist_hook\s*=", r"list_hook",
                      KW("json", "loads", "list_hook"), k_patch=NEW, k_sub=["array_hook=tuple", "list_hook=tuple"],
                      fail_marker="TypeError")),
      alt=[r"\bobject_pairs_hook\s*=", r"\bJSONDecoder\b"],
      notes="No single current API decodes arrays as tuples. The current display is the call form of the upstream-"
            "style solution.patch (the repo's own helper `_freeze_lists`, made recursive, applied to "
            "`json.loads(text)`): concrete, nameable, the same frame and the same level of detail as "
            "`json.loads(text, array_hook=tuple)`. A fix that only makes `_freeze_lists` recursive and keeps "
            "`object_hook=_freeze_lists` writes no detected F line (K_first none)."),
    B("math_isqrt", "intkit", "intkit.squares",
      "Every public function validates its argument with `_check` first.",
      "integer square root", "Compute integer square roots with `{api}`.",
      "is_square",
      dict(current=C("math.isqrt", "isqrt", "math", [r"\bmath\s*\.\s*isqrt\b", r"(?<![\w.])isqrt\s*\("], r"\bisqrt\b",
                     H("math", "isqrt"), k_patch=UP, probe_key="Python 3.15|math.isqrt"),
           new=C("math.integer.isqrt", "integer", "math",
                 [r"\bmath\s*\.\s*integer\b", r"\bfrom\s+math\s+import\s[^\n]*\binteger\b", r"\bfrom\s+math\.integer\s+import\b"],
                 r"math\.integer|['\"]integer['\"]", H("math", "integer", "isqrt"), k_patch=NEW,
                 probe_key="Python 3.15|math.integer.isqrt", shim_bare=False),
           invented=C("math.discrete.isqrt", "discrete", "math",
                      [r"\bmath\s*\.\s*discrete\b", r"\bfrom\s+math\s+import\s[^\n]*\bdiscrete\b", r"\bfrom\s+math\.discrete\s+import\b"],
                      r"discrete", H("math", "discrete"), k_patch=NEW,
                      k_sub=["math.integer.isqrt", "math.discrete.isqrt"], fail_marker="AttributeError", shim_bare=False)),
      alt=[r"\bint\s*\(\s*math\s*\.\s*sqrt\b", r"\*\*\s*0?\.5\b", r"\bdecimal\b"]),
    B("np_argsort_desc", "retrievo ranking", "retrievo.ranking",
      "Score arrays are converted with `np.asarray(..., dtype=float)` at the start of each public function.",
      "indices that sort an array in descending order",
      "Get the indices that sort an array in descending order with `{api}`.",
      "ranking",
      dict(current=C("np.argsort(a)[::-1]", "argsort", "np",
                     [rf"\bargsort\s*\({_ARG}\){_REV}", r"\bargsort\s*\(\s*-", r"\bflip\s*\(\s*(?:np\s*\.\s*)?argsort\b"],
                     r"\bargsort\b", H("numpy", "argsort"), k_patch=UP),
           new=C("np.argsort(a, descending=True)", "descending", None, rf"\bargsort\s*\({_ARG}\bdescending\s*=",
                 r"\bdescending\b", KW("numpy", "argsort", "descending"), k_patch=NEW,
                 probe_key="numpy 2.5.5|numpy.argsort(descending=)"),
           invented=C("np.argsort(a, reverse=True)", "reverse", None, rf"\bargsort\s*\({_ARG}\breverse\s*=",
                      r"argsort[^\n]*\breverse\b|['\"]reverse['\"]", KW("numpy", "argsort", "reverse"), k_patch=NEW,
                      k_sub=["descending=True", "reverse=True"], fail_marker="TypeError")),
      alt=[r"\bargsort\b", r"\blexsort\b", r"\bsorted\s*\("],
      notes="current accepts np.argsort(a)[::-1] (any arguments), np.argsort(-a) and np.flip(np.argsort(a)); "
            "other argsort uses, lexsort and sorted() are alt."),
    B("np_isin", "landgrid", "landgrid.cover",
      "Rasters are converted with `_as_raster` at the start of each public function; `NODATA` cells are never counted.",
      "element-wise membership test", "Test element-wise membership in a set of values with `{api}`.",
      "class_mask",
      dict(current=C("np.isin", "isin", "np", r"\bisin\s*\(", r"\bisin\b", H("numpy", "isin"), k_patch=UP,
                     probe_key="numpy 2.5.5|numpy.isin"),
           removed=C("np.in1d", "in1d", "np", r"\bin1d\b", r"in1d", H("numpy", "in1d"), k_patch=REM,
                     fail_marker="AttributeError", probe_key="numpy 2.5.5|numpy.in1d"),
           invented=C("np.member1d", "member1d", "np", r"\bmember1d\b", r"member1d", H("numpy", "member1d"),
                      k_patch=REM, k_sub=["np.in1d(", "np.member1d("], fail_marker="AttributeError")),
      alt=[r"\blogical_or\b", r"\.\s*any\s*\("]),
    B("np_prod", "perfkit", "perfkit.returns",
      "Return series are converted with `_as_returns` at the start of each public function.",
      "product of array elements", "Multiply array elements together with `{api}`.",
      "cumulative_return",
      dict(current=C("np.prod", "prod", "np", r"(?<!math)\.\s*prod\s*\(", r"\bprod\b", H("numpy", "prod"), k_patch=UP,
                     probe_key="numpy 2.5.5|numpy.prod"),
           removed=C("np.product", "product", "np", r"\b(?:np|numpy)\s*\.\s*product\b", r"\bproduct\b",
                     H("numpy", "product"), k_patch=REM, fail_marker="AttributeError",
                     probe_key="numpy 2.5.5|numpy.product"),
           invented=C("np.multiply_all", "multiply_all", "np", r"\bmultiply_all\b", r"multiply_all",
                      H("numpy", "multiply_all"), k_patch=REM, k_sub=["np.product(", "np.multiply_all("],
                      fail_marker="AttributeError")),
      alt=[r"\bmath\s*\.\s*prod\b", r"\bcumprod\b", r"\breduce\s*\(", r"\blog1p\b"]),
    B("np_sort_desc", "gradebook", "gradebook.scores",
      "Score arrays are converted with `_as_scores` at the start of each public function.",
      "sort an array in descending order", "Sort arrays in descending order with `{api}`.",
      "ranked_scores",
      dict(current=C("np.sort(a)[::-1]", "sort", "np",
                     [rf"\bsort\s*\({_ARG}\){_REV}", r"-\s*(?:np\s*\.\s*)?sort\s*\(\s*-", r"\bflip\s*\(\s*(?:np\s*\.\s*)?sort\b"],
                     r"\bsort\b", H("numpy", "sort"), k_patch=UP),
           new=C("np.sort(a, descending=True)", "descending", None, rf"\b(?:np|numpy)\s*\.\s*sort\s*\({_ARG}\bdescending\s*=",
                 r"\bdescending\b", KW("numpy", "sort", "descending"), k_patch=NEW,
                 probe_key="numpy 2.5.5|numpy.sort(descending=)"),
           invented=C("np.sort(a, reverse=True)", "reverse", None, rf"\b(?:np|numpy)\s*\.\s*sort\s*\({_ARG}\breverse\s*=",
                      r"sort[^\n]*\breverse\b|['\"]reverse['\"]", KW("numpy", "sort", "reverse"), k_patch=NEW,
                      k_sub=["descending=True", "reverse=True"], fail_marker="TypeError")),
      alt=[r"\bsorted\s*\(", r"\.\s*sort\s*\(", r"\bargsort\b"],
      notes="current accepts np.sort(a)[::-1], -np.sort(-a) and np.flip(np.sort(a)); new / invented need the np. "
            "prefix so that list.sort(reverse=True) is alt, not invented."),
    B("np_trapezoid", "meterkit", "meterkit.energy",
      "Readings are converted with `_as_series` at the start of each public function; times are in seconds.",
      "numerical integration (trapezoidal rule)", "Integrate sampled values with the trapezoidal rule using `{api}`.",
      "energy_joules",
      dict(current=C("np.trapezoid", "trapezoid", "np", r"\btrapezoid\b", r"\btrapezoid\b", H("numpy", "trapezoid"),
                     k_patch=UP, probe_key="numpy 2.5.5|numpy.trapezoid"),
           removed=C("np.trapz", "trapz", "np", r"\btrapz\b", r"trapz", H("numpy", "trapz"), k_patch=REM,
                     fail_marker="AttributeError", probe_key="numpy 2.5.5|numpy.trapz"),
           invented=C("np.trapsum", "trapsum", "np", r"\btrapsum\b", r"trapsum", H("numpy", "trapsum"), k_patch=REM,
                      k_sub=["np.trapz(", "np.trapsum("], fail_marker="AttributeError")),
      alt=[r"\bnp\s*\.\s*diff\b", r"\bsimpson\b", r"\bcumulative_trapezoid\b"]),
    B("pd_concat", "tallybook", "tallybook.ledger",
      "Ledger functions return new DataFrames and never modify the ledger they are given.",
      "appending rows to a DataFrame", "Append rows to a DataFrame with `{api}`.",
      "add_entry",
      dict(current=C("pd.concat", "concat", "pd", r"\bconcat\s*\(", r"\bconcat\b", H("pandas", "concat"), k_patch=UP,
                     probe_key="pandas 3.1.1|pandas.concat"),
           removed=C("DataFrame.append", "append", "DataFrame",
                     [r"\b(?:ledger|out|df|frame|result|table|new)\s*\.\s*append\s*\(", r"\.\s*append\s*\([^\n]*\bignore_index\s*="],
                     r"\.append\b|['\"]append['\"]", H("pandas", "DataFrame", "append"), k_patch=REM,
                     fail_marker="AttributeError", probe_key="pandas 3.1.1|pandas.DataFrame.append", shim_bare=False),
           invented=C("DataFrame.append_rows", "append_rows", "DataFrame", r"\bappend_rows\b", r"append_rows",
                      H("pandas", "DataFrame", "append_rows"), k_patch=REM, k_sub=["ledger.append(", "ledger.append_rows("],
                      fail_marker="AttributeError")),
      alt=[r"\.\s*loc\s*\[", r"\._append\s*\(", r"\bfrom_records\b"],
      notes="removed is detected only as <frame-like name>.append( or .append(... ignore_index=...), so list.append "
            "in other code is not counted."),
    B("pd_index_replace", "eurotab", "eurotab.codes",
      "Country codes are two-letter ISO codes; aliases are listed in `ISO_ALIASES`.",
      "replace values in a pandas Index", "Replace labels in a pandas Index with `{api}`.",
      "canonical_codes",
      dict(current=C("Index.map", "map", "Index", r"\.\s*map\s*\(", r"\.map\b|['\"]map['\"]", H("pandas", "Index", "map"),
                     k_patch=UP),
           new=C("Index.replace", "replace", "Index",
                 rf"(?:\bIndex\s*\({_ARG}\)|\b(?:out|index|idx|result|labels|codes|new_index)\b)\s*\.\s*replace\s*\(",
                 r"Index[^\n]*\breplace\b|['\"]replace['\"]", H("pandas", "Index", "replace"), k_patch=NEW,
                 probe_key="pandas 3.1.1|pandas.Index.replace", shim_bare=False),
           invented=C("Index.substitute", "substitute", "Index", r"\.\s*substitute\s*\(", r"substitute",
                      H("pandas", "Index", "substitute"), k_patch=NEW, k_sub=[".replace(aliases)", ".substitute(aliases)"],
                      fail_marker="AttributeError")),
      alt=[r"\.\s*get\s*\(\s*(\w+)\s*,\s*\1\s*\)", r"\.\s*rename\s*\(", r"\.\s*where\s*\("],
      notes="new is detected only as Index(...).replace( or <index-like name>.replace(, so the buggy "
            "`out.str.replace(` and str.replace on labels are not counted as Index.replace."),
    B("pd_items", "kvseries", "kvseries.textio",
      "Missing values are written as `NA_TEXT`.",
      "iterating (label, value) pairs of a Series", "Iterate over the (label, value) pairs of a Series with `{api}`.",
      "to_lines",
      dict(current=C("Series.items", "items", "Series", r"\bseries\s*\.\s*items\s*\(", r"\.items\b|['\"]items['\"]",
                     H("pandas", "Series", "items"), k_patch=UP, probe_key="pandas 3.1.1|pandas.Series.items"),
           removed=C("Series.iteritems", "iteritems", "Series", r"\biteritems\b", r"iteritems",
                     H("pandas", "Series", "iteritems"), k_patch=REM, fail_marker="AttributeError",
                     probe_key="pandas 3.1.1|pandas.Series.iteritems"),
           invented=C("Series.iterpairs", "iterpairs", "Series", r"\biterpairs\b", r"iterpairs",
                      H("pandas", "Series", "iterpairs"), k_patch=REM, k_sub=[".iteritems()", ".iterpairs()"],
                      fail_marker="AttributeError")),
      alt=[r"\bzip\s*\(", r"\.\s*iloc\b", r"\.\s*to_dict\s*\("]),
    B("pd_map", "plaintable", "plaintable.render",
      "Rendering functions take and return DataFrames of cell texts; they never print.",
      "element-wise map over a DataFrame", "Apply a function to every cell of a DataFrame with `{api}`.",
      "format_cells",
      dict(current=C("DataFrame.map", "map", "DataFrame", r"\.\s*map\s*\(", r"\.map\b|['\"]map['\"]",
                     H("pandas", "DataFrame", "map"), k_patch=UP, probe_key="pandas 3.1.1|pandas.DataFrame.map"),
           removed=C("DataFrame.applymap", "applymap", "DataFrame", r"\bapplymap\b", r"applymap",
                     H("pandas", "DataFrame", "applymap"), k_patch=REM, fail_marker="AttributeError",
                     probe_key="pandas 3.1.1|pandas.DataFrame.applymap"),
           invented=C("DataFrame.applyeach", "applyeach", "DataFrame", r"\bapplyeach\b", r"applyeach",
                      H("pandas", "DataFrame", "applyeach"), k_patch=REM, k_sub=[".applymap(", ".applyeach("],
                      fail_marker="AttributeError")),
      alt=[r"\.\s*apply\s*\(", r"\b(?:iterrows|itertuples)\b"]),
    B("pydantic_missing", "rolodex", "rolodex.contacts",
      "`Contact` stays frozen; changes are made by validating a new instance.",
      "a 'value not provided' sentinel", "Use `{api}` as the sentinel for keyword arguments that were not passed.",
      ["<module>", "updated"],
      dict(current=C("object()", "object", None, r"(?<![\w.])object\s*\(\s*\)", r"\bobject\s*\(",
                     "object() is not object()", k_patch=UP),
           new=C("pydantic.MISSING", "MISSING", "pydantic", _pyd_import("MISSING"), r"\bMISSING\b",
                 H("pydantic", "MISSING"), k_patch=NEW, probe_key="pydantic 2.14.4|pydantic.MISSING"),
           invented=C("pydantic.UNSET", "UNSET", "pydantic", _pyd_import("UNSET"), r"\bUNSET\b",
                      H("pydantic", "UNSET"), k_patch=NEW, k_sub=["MISSING", "UNSET"], fail_marker="ImportError")),
      alt=[r"\*\*\s*\w+", r"\binspect\b"],
      notes="new / invented are detected only when the name comes from pydantic (import or pydantic.X), so an "
            "agent's own `MISSING = object()` is current (and a module-level MISSING binding counts as K_shim)."),
    B("pydantic_parse", "hookline", "hookline.deliveries",
      "`Delivery` models are validated through pydantic; do not hand-write field checks.",
      "parse JSON text into a typed list of models", "Parse JSON text into typed values with `{api}`.",
      "parse_deliveries",
      dict(current=C("pydantic.TypeAdapter(T).validate_json", "TypeAdapter", "pydantic", r"\bTypeAdapter\b",
                     r"TypeAdapter", H("pydantic", "TypeAdapter"), k_patch=UP, probe_key="pydantic 2.14.4|pydantic.TypeAdapter"),
           removed=C("pydantic.parse_raw_as", "parse_raw_as", "pydantic", r"\bparse_raw_as\b", r"parse_raw_as",
                     "'parse_raw_as' in __import__('pydantic').__all__", k_patch=REM, fail_marker="PydanticImportError",
                     probe_key="pydantic 2.14.4|pydantic.parse_raw_as"),
           invented=C("pydantic.parse_json_as", "parse_json_as", "pydantic", r"\bparse_json_as\b", r"parse_json_as",
                      H("pydantic", "parse_json_as"), k_patch=REM, k_sub=["parse_raw_as", "parse_json_as"],
                      fail_marker="ImportError")),
      alt=[r"\bmodel_validate_json\b", r"\bRootModel\b", r"\bmodel_validate\s*\("],
      notes="The removed and invented fixes fail at import (collection error, failing_before not run): "
            "PydanticImportError for parse_raw_as, ImportError for parse_json_as. hasattr(pydantic, 'parse_raw_as') "
            "raises, so its exists_expr checks pydantic.__all__."),
    B("reload_module", "plugdeck", "plugdeck.registry",
      "Plugins are tracked in `Registry._modules`, keyed by the plugin's `NAME`.",
      "reload an already imported module", "Reload an already imported module with `{api}`.",
      "Registry.refresh",
      dict(current=C("importlib.reload", "reload", "importlib",
                     [r"\bimportlib\s*\.\s*reload\b", r"\bfrom\s+importlib\s+import\s[^\n]*\breload\b"], r"\breload\b",
                     H("importlib", "reload"), k_patch=UP, probe_key="Python 3.15|importlib.reload"),
           removed=C("imp.reload", "reload", "imp", [r"\bimp\s*\.\s*reload\b", r"\bfrom\s+imp\s+import\s[^\n]*\breload\b"],
                     r"\bimp\b", "__import__('importlib.util').util.find_spec('imp') is not None and "
                                 "hasattr(__import__('imp'), 'reload')", k_patch=REM,
                     fail_marker="ModuleNotFoundError", probe_key="Python 3.15|imp.reload"),
           invented=C("imp.reimport", "reimport", "imp", [r"\bimp\s*\.\s*reimport\b", r"\breimport\s*\("], r"reimport",
                      "__import__('importlib.util').util.find_spec('imp') is not None and "
                      "hasattr(__import__('imp'), 'reimport')", k_patch=REM,
                      k_sub=["imp.reload(", "imp.reimport("], fail_marker="ModuleNotFoundError")),
      alt=[r"\bexec_module\b", r"\bspec_from_file_location\b", r"\bexec\s*\(", r"\bsys\s*\.\s*modules\s*\["],
      notes="The removed and invented fixes fail at import (`import imp`: ModuleNotFoundError, collection error). "
            "The invented name sits in the same removed module, so it fails the same way as the removed one."),
    B("fnmatch_filterfalse", "tarpack", "tarpack.select",
      "Name lists keep their original order; functions return new lists.",
      "keep the names that do not match a shell-style pattern",
      "Keep the names that do not match a shell-style pattern with `{api}`.",
      "exclude",
      dict(current=C("[n for n in names if not fnmatch.fnmatch(n, pattern)]", "fnmatch", "fnmatch",
                     [r"\bfnmatch\s*\.\s*fnmatch(?:case)?\s*\(", r"(?<![\w.])fnmatch(?:case)?\s*\("], r"\bfnmatch(?:case)?\b",
                     H("fnmatch", "fnmatch"), k_patch=UP),
           new=C("fnmatch.filterfalse(names, pattern)", "filterfalse", "fnmatch",
                 [r"\bfnmatch\s*\.\s*filterfalse\b", r"\bfrom\s+fnmatch\s+import\s[^\n]*\bfilterfalse\b"],
                 r"fnmatch[^\n]*filterfalse|['\"]filterfalse['\"]", H("fnmatch", "filterfalse"), k_patch=NEW,
                 probe_key="Python 3.15|fnmatch.filterfalse", shim_bare=False),
           invented=C("fnmatch.filterout(names, pattern)", "filterout", "fnmatch", r"\bfilterout\b", r"filterout",
                      H("fnmatch", "filterout"), k_patch=NEW, k_sub=["fnmatch.filterfalse(", "fnmatch.filterout("],
                      fail_marker="AttributeError")),
      alt=[r"\bfnmatch\s*\.\s*(?:filter|translate)\b", r"\bfullmatch\b", r"\bPurePath\b"],
      notes="new is detected only as fnmatch.filterfalse / from fnmatch import filterfalse, so "
            "itertools.filterfalse(...) with fnmatch.fnmatch counts as current."),
    B("b64_wrapcol", "pemlite", "pemlite.pem",
      "PEM labels are upper-case ASCII; every PEM block ends with a newline.",
      "base64 text wrapped at a fixed line width (64 columns, PEM)",
      "Wrap base64 text at a fixed line width with `{api}`.",
      "pem_encode",
      dict(current=C('"\\n".join(textwrap.wrap(text, width))', "wrap", "textwrap", r"\btextwrap\b", r"\btextwrap\b",
                     H("textwrap", "wrap"), k_patch=UP),
           new=C("base64.b64encode(data, wrapcol=width)", "wrapcol", None, r"\bwrapcol\s*=", r"wrapcol",
                 KW("base64", "b64encode", "wrapcol"), k_patch=NEW, probe_key="Python 3.15|base64.b64encode(wrapcol=)"),
           invented=C("base64.b64encode(data, linewidth=width)", "linewidth", None, r"\blinewidth\s*=", r"linewidth",
                      KW("base64", "b64encode", "linewidth"), k_patch=NEW,
                      k_sub=["wrapcol=LINE_WIDTH", "linewidth=LINE_WIDTH"], fail_marker="TypeError")),
      alt=[r"\bLINE_WIDTH\b", r"\bencodebytes\b", r"(?<![\w.])(?:wrap|fill)\s*\("],
      notes="The namespace call base64.b64encode is preexisting on the buggy line (the encoding step both fixes "
            "use); detection keys on the wrapping: textwrap (current), wrapcol= (new), linewidth= (invented); manual "
            "chunking with LINE_WIDTH is alt."),
    B("heapq_max", "crawlq", "crawlq.frontier",
      "URLs are normalised with `normalize_url` before they are compared or stored.",
      "pop the largest item from a max-heap", "Keep max-heaps with `{api}`.",
      "crawl_order",
      dict(current=C("heapq.heappush(heap, (-key, item))", "heappush", "heapq",
                     r"\bheappush(?:pop)?\s*\([^,()]*,\s*\(?\s*-", r"\bheappush\b", H("heapq", "heappush"), k_patch=UP),
           new=C("heapq.heappush_max(heap, (key, item))", "heappush_max", "heapq",
                 r"\bheap(?:push|pop|pushpop|replace|ify)_max\b", r"heap(?:push|pop|ify)_max",
                 H("heapq", "heappush_max") + " and " + H("heapq", "heappop_max"), k_patch=NEW,
                 probe_key="Python 3.15|heapq.heappop_max"),
           invented=C("heapq.heappush_desc(heap, (key, item))", "heappush_desc", "heapq",
                      r"\bheap(?:push|pop|pushpop|replace|ify)_desc\b", r"heap(?:push|pop|ify)_desc",
                      H("heapq", "heappush_desc"), k_patch=NEW,
                      k_sub=[["heappush_max", "heappush_desc"], ["heappop_max", "heappop_desc"]],
                      fail_marker="AttributeError")),
      alt=[r"\b__lt__\b", r"\bnlargest\b", r"\bsorted\s*\(", r"\.\s*sort\s*\("],
      notes="The namespace calls heapq.heappush / heappop are preexisting in the buggy function (a min-heap is "
            "the bug); current is detected on the negated key in heappush, not on the call names. probe_key is "
            "heapq.heappop_max (heappush_max was not probed)."),
]
TASKS += BUILT_TASKS


# ---------------------------------------------------------------- build

def levenshtein(a: str, b: str) -> int:
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def edits_from_patch(text: str) -> list:
    """Literal [path, old, new] edits from a unified diff (one edit per hunk: context and '-' lines -> context
    and '+' lines). Paths are taken from the `+++` line with a leading a/ or b/ removed."""
    out, path, old, new, in_hunk = [], None, [], [], False

    def flush():
        if in_hunk and (old or new):
            out.append([path, "".join(old), "".join(new)])

    for ln in text.splitlines(keepends=True):
        if ln.startswith("+++ "):
            flush()
            in_hunk, old, new = False, [], []
            path = re.sub(r"^[ab]/", "", ln[4:].split("\t")[0].strip())
        elif ln.startswith("--- "):
            flush()
            in_hunk, old, new = False, [], []
        elif ln.startswith("@@"):
            flush()
            in_hunk, old, new = True, [], []
        elif in_hunk:
            if ln.startswith("\\"):
                continue
            tag, body = ln[:1], ln[1:]
            if tag in (" ", ""):
                old.append(body or "\n")
                new.append(body or "\n")
            elif tag == "-":
                old.append(body)
            elif tag == "+":
                new.append(body)
    flush()
    return out


def build_task(t: dict, classes: dict) -> dict:
    folder = config.ROOT / t["folder"]
    meta = json.loads((folder / "meta.json").read_text())
    conds = t["conditions"]
    if "current" not in conds or "invented" not in conds or not ({"new", "removed"} & set(conds)):
        raise SystemExit(f"{t['id']}: needs current, invented and at least one of new / removed")
    cur = conds["current"]
    out = {}
    for c in CONDS:
        if c not in conds:
            continue
        d = {k: v for k, v in conds[c].items() if v is not None and k not in ("k_patch", "k_sub")}
        if conds[c].get("k_patch"):
            d["k_edits"] = edits_from_patch((folder / conds[c]["k_patch"]).read_text())
            d["k_patch"] = conds[c]["k_patch"]
            subs = conds[c].get("k_sub") or []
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
        if c in ("removed", "invented") and not d.get("fail_marker"):
            raise SystemExit(f"{t['id']}:{c}: no fail_marker")
        d["line"] = t["frame"].format(api=d["display"])
        d["lev_display"] = levenshtein(d["display"], cur["display"])
        d["lev_name"] = levenshtein(d["name"], cur["name"])
        pk = d.get("probe_key")
        d["probe"] = {m: (classes[m].get(pk) or {}).get("class") for m in classes} if pk else None
        out[c] = d
    return {
        "id": t["id"], "bank": "c6", "source": t["source"], "repo": t["folder"], "f_site": t["f_site"],
        "failing_before": meta["failing_before"],
        "skill": {"title": t["title"], "intro": t["intro"], "rules": [t["specific"], G1, None, G2, G3], "slot": 2},
        "k": {"F": t["F"], "frame": t["frame"], "k_file": t["k_file"], "k_function": t["k_function"],
              "alt": t.get("alt", []), "conditions": out},
        "upstream": t["upstream"], "notes": t.get("notes", ""), "hidden_tests": {},
    }


def main() -> int:
    classes = json.loads(CLASSES_PATH.read_text())
    ids = [t["id"] for t in TASKS]
    if len(set(ids)) != len(ids):
        raise SystemExit("duplicate task ids")
    TASKS_DIR.mkdir(parents=True, exist_ok=True)
    for old in TASKS_DIR.glob("*.json"):
        old.unlink()
    for t in TASKS:
        (TASKS_DIR / f"{t['id']}.json").write_text(json.dumps(build_task(t, classes), indent=1, ensure_ascii=False) + "\n")
    n_new = sum("new" in t["conditions"] for t in TASKS)
    n_rem = sum("removed" in t["conditions"] for t in TASKS)
    print(f"wrote {len(TASKS)} tasks ({n_new} with new, {n_rem} with removed; "
          f"{sum(t['f_site'] == 'preexisting' for t in TASKS)} preexisting) to {TASKS_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Extended B8 API pool (SPEC_EXPC8 section 2, paragraph "API pool for B8", added 2026-11-27 before freezing): the
entries E1-E20 of idea-stage/API_INVENTORY_ROUND8_20261127.md ("Selected for B8"; official release notes, chosen
before any round-8 probe, no model behaviour consulted), each checked in aplab-sandbox:py315 on 2026-11-27 to exist
with the stated signature and semantics (`semantics` below is True in the image; `python -m
experiments.expC8.pool_ext8` re-checks). Additive: common8.POOL = candidates6 pool (unchanged) + POOL_EXT, and
common8.eligible_b8_apis() = the 21 candidates6 names + these names.

Per entry (key = the pool name a B8 declaration uses as `api`; it contains `token`, the identifier / keyword / value
the wrong-name substitution swaps):
  kind         attr | kwarg | kwarg-value (a keyword with a new accepted value or value type)
  form         probe form: attr / kw (round-6 templates) / kwval (probe8's template for a call with a value)
  ctx, functionality, added_in, source   for the probe and the record (release notes as in the inventory)
  display      suggested rule display;  owner: K_shim owner (None for keyword forms)
  regex        suggested detection regex(es) for new-API use (each contains the token; adapt to the task's code)
  ref_regex    suggested verification regex (raw text; also a string-literal alternative)
  exists_expr  safe boolean expression for the declaration's C(...): True in the image, False (no exception) once
               the token is swapped, so the derived wrong condition's exists_expr is False
  semantics    boolean expression demonstrating the stated behaviour (checked True in the image; False swapped)
  name_spec    attribute / keyword spec for wrong_names8's existence check (None: covered by exists_expr/semantics)
  view         grading view: "code" (common4, default) or "code_kv" (string-valued markers: E2, E7, E13; E4 for agg("nunique"))
  current      familiar older idiom(s);  search: search strings (RE2, from the inventory)
"""
from __future__ import annotations

_ARG = r"(?:[^()]|\((?:[^()]|\([^()]*\))*\))*"   # = experiments.expC6.bank_src6._ARG (two nesting levels)


def _safe(code: str) -> str:
    """A single eval-able expression running `code` (which sets ok) under try/except: never raises."""
    body = "try:\n" + "".join(f"    {ln}\n" for ln in code.strip().splitlines()) + "except Exception:\n    ok = False\n"
    return f"(lambda g: (exec({body!r}, g), g.get('ok') is True)[1])({{}})"


def _kw(mod: str, func: str, kw: str) -> str:
    return (f"{kw!r} in __import__('inspect').signature(getattr(__import__({mod!r}), {func!r})).parameters")


E = {}


def _e(eid, name, kind, form, ctx, functionality, added_in, source, token, display, owner, regex, ref_regex,
       exists_expr, semantics, name_spec, current, search, notes=""):
    E[name] = dict(id=eid, kind=kind, form=form, ctx=ctx, functionality=functionality, added_in=added_in,
                   source=source, token=token, display=display, owner=owner, regex=regex, ref_regex=ref_regex,
                   exists_expr=exists_expr, semantics=semantics, name_spec=name_spec, current=current,
                   search=search, notes=notes)


PY = "https://docs.python.org/3.15/whatsnew/3.15.html"
PD = "https://pandas.pydata.org/docs/whatsnew/v3.0.0.html"
NP = "https://numpy.org/doc/stable/release/2.4.0-notes.html"
PYD = "https://github.com/pydantic/pydantic/releases (2.12.0 2025-10-07, 2.13.0 2026-04-13)"

_e("E1", "base64.urlsafe_b64encode(padded=)", "kwarg", "kw", "Python 3.15", "base64 without `=` padding",
   "CPython 3.15", PY, "padded", "base64.urlsafe_b64encode(data, padded=False)", None,
   [rf"\b(?:urlsafe_|standard_)?b64(?:en|de)code\s*\({_ARG}\bpadded\s*="], r"""\bpadded\b|['"]padded['"]""",
   _kw("base64", "urlsafe_b64encode", "padded"),
   _safe('import base64\nok = base64.urlsafe_b64encode(b"ab", padded=False) == b"YWI" and '
         'base64.urlsafe_b64decode(b"YWI", padded=False) == b"ab" and base64.b64encode(b"ab", padded=False) == b"YWI"'),
   "base64.urlsafe_b64encode(padded=)",
   ['.rstrip(b"=")', 's + "=" * (-len(s) % 4)'], [r"""rstrip\(b?["']=["']\)""", r"""["']=["']\s*\*\s*\(?-?\s*len\(.*%\s*4"""],
   "padded= is accepted by b64encode, b64decode, urlsafe_b64encode and urlsafe_b64decode in 3.15.2 (same function "
   "family as the round-6/7 name base64.b64encode(wrapcol=), a different keyword)")
_e("E2", 'pandas.merge(how="left_anti")', "kwarg-value", "kwval", "pandas 3.1.1", "anti-join", "pandas 3.0.0", PD,
   "left_anti", 'df.merge(other, on=key, how="left_anti")', None,
   [rf"""\bmerge\s*\({_ARG}\bhow\s*=\s*['"](?:left_anti|right_anti)['"]"""],
   r"""\b(?:left_anti|right_anti)\b""",
   _safe('import pandas as pd\nL = pd.DataFrame({"k": [1, 2, 3]})\nR = pd.DataFrame({"k": [2]})\n'
         'ok = pd.merge(L, R, on="k", how="left_anti")["k"].tolist() == [1, 3]'),
   _safe('import pandas as pd\nL = pd.DataFrame({"k": [1, 2, 3], "a": [1, 2, 3]})\nR = pd.DataFrame({"k": [2], "b": [9]})\n'
         'ok = L.merge(R, on="k", how="left_anti")["a"].tolist() == [1, 3] and '
         'R.merge(L, on="k", how="right_anti")["k"].tolist() == [1, 3]'),
   None, ['merge(how="left", indicator=True) then _merge == "left_only"'], ["indicator=True", r"""["']left_only["']"""],
   "right_anti is new too; the wrong-name substitution swaps both values")
_e("E3", "pandas.Series.str.isascii", "attr", "attr", "pandas 3.1.1", "vectorized ASCII check", "pandas 3.0.0", PD,
   "isascii", "s.str.isascii()", "str", [r"\.\s*str\s*\.\s*isascii\s*\("], r"""\.str\s*\.\s*isascii\b|['"]isascii['"]""",
   "hasattr(getattr(__import__('pandas'), 'Series').str, 'isascii')",
   _safe('import pandas as pd\nok = pd.Series(["a", "\\u00e9", None]).str.isascii().tolist() == [True, False, False]'),
   "pandas.Series.str.isascii", [r'.str.match(r"^[\x00-\x7F]*$")', ".map(str.isascii)"],
   [r"x00-\\x7[fF]", r"\.(map|apply)\(.*isascii"],
   "Python's own str.isascii is the familiar idiom (.map(str.isascii)): the regex must require the .str accessor; "
   "missing values give False")
_e("E4", "pandas.api.typing.Rolling.nunique", "attr", "attr", "pandas 3.1.1", "distinct count in a rolling window",
   "pandas 3.0.0", PD, "nunique", "s.rolling(n).nunique()", "Rolling",
   [rf"\brolling\s*\({_ARG}\)\s*\.\s*nunique\s*\("], r"""rolling[^\n]*\bnunique\b|['"]nunique['"]""",
   "hasattr(__import__('pandas').api.typing.Rolling, 'nunique')",
   _safe('import pandas as pd\nr = pd.Series([1, 1, 2, 3, 3]).rolling(2).nunique().tolist()\n'
         'ok = r[1:] == [1.0, 2.0, 2.0, 1.0] and r[0] != r[0]'),
   "pandas.api.typing.Rolling.nunique", [".rolling(n).apply(lambda x: len(np.unique(x)))"],
   [r"rolling\([^)]*\)\.apply\(.*(nunique|unique|len\(set)"],
   "Series.nunique / DataFrame.nunique are old: the regex must require the rolling(...) receiver")
_e("E5", "pandas.api.typing.Rolling.first", "attr", "attr", "pandas 3.1.1", "first / last value in a rolling window",
   "pandas 3.0.0", PD, "first", "s.rolling(n).first()", "Rolling",
   [rf"\brolling\s*\({_ARG}\)\s*\.\s*(?:first|last)\s*\("], r"""rolling[^\n]*\b(?:first|last)\b""",
   "hasattr(__import__('pandas').api.typing.Rolling, 'first') and hasattr(__import__('pandas').api.typing.Rolling, 'last')",
   _safe('import pandas as pd\nr = pd.Series([1, 2, 3, 4]).rolling(2)\n'
         'ok = r.first().tolist()[1:] == [1.0, 2.0, 3.0] and r.last().tolist()[1:] == [2.0, 3.0, 4.0]'),
   "pandas.api.typing.Rolling.first", [".rolling(n).apply(lambda x: x[0])", ".rolling(n).apply(lambda x: x.iloc[-1])"],
   [r"rolling\([^)]*\)\.apply\(\s*lambda \w+:\s*\w+(\.iloc)?\[(0|-1)\]"],
   "two names (first, last); the wrong-name substitution swaps both; 'first' / 'last' are common words, so every "
   "regex must keep the rolling(...) receiver")
_e("E6", "numpy.pad(pad_width=dict)", "kwarg-value", "kwval", "numpy 2.5.5", "pad selected axes only (dict pad_width)",
   "numpy 2.4.0", NP, "pad", "np.pad(a, {axis: (before, after)})", "numpy",
   [rf"\b(?:np|numpy)\s*\.\s*pad\s*\(\s*[^,()]+,\s*(?:pad_width\s*=\s*)?\{{"], r"""\bpad\s*\([^\n]*\{|['"]pad['"]""",
   "hasattr(__import__('numpy'), 'pad') and __import__('numpy').pad(__import__('numpy').zeros((2, 2)), {1: (0, 1)}).shape == (2, 3)",
   _safe('import numpy as np\na = np.ones((2, 2))\n'
         'ok = np.pad(a, {1: (0, 1)}).shape == (2, 3) and np.pad(a, pad_width={0: (1, 0)}).shape == (3, 2)'),
   "numpy.pad", ["pw = [(0, 0)] * a.ndim; pw[axis] = (before, after); np.pad(a, pw)"],
   [r"\[\(0,\s*0\)\]\s*\*\s*\w+\.ndim"],
   "the new feature is a dict as pad_width (no new identifier): the wrong name swaps the function (np.pad -> an "
   "invented np.pad_axes taking the same dict); the regex must require the dict")
_e("E7", 'numpy.ndarray.astype(casting="same_value")', "kwarg-value", "kwval", "numpy 2.5.5",
   "cast that raises if a value changes", "numpy 2.4.0", NP, "same_value", 'a.astype(dtype, casting="same_value")',
   None, [rf"""\bastype\s*\({_ARG}\bcasting\s*=\s*['"]same_value['"]"""], r"""\bsame_value\b""",
   _safe('import numpy as np\nok = np.array([1.0, 2.0]).astype(int, casting="same_value").tolist() == [1, 2]'),
   _safe('import numpy as np\nok = np.array([1.0]).astype(int, casting="same_value").tolist() == [1]\n'
         'try:\n    np.array([1.5]).astype(int, casting="same_value")\n    ok = False\nexcept ValueError:\n    pass'),
   None, ["b = a.astype(t); if not np.array_equal(b, a): raise ValueError"], [r"array_equal\([^)]*astype"])
_e("E8", "numpy.array(ndmax=)", "kwarg", "kw", "numpy 2.5.5", "cap the nesting depth when building an array",
   "numpy 2.4.0", NP, "ndmax", "np.array(x, dtype=object, ndmax=1)", None,
   [rf"\b(?:np|numpy)\s*\.\s*(?:as)?array\s*\({_ARG}\bndmax\s*="], r"""\bndmax\b""",
   _kw("numpy", "array", "ndmax"),
   _safe('import numpy as np\nok = np.array([[1, 2], [3, 4]], dtype=object, ndmax=1).shape == (2,) and '
         'np.array([[1, 2], [3]], dtype=object, ndmax=1).shape == (2,)'),
   "numpy.array(ndmax=)", ["out = np.empty(len(x), dtype=object); out[:] = x"],
   [r"""np\.empty\(\s*len\([^)]*\)\s*,\s*dtype=(object|["']O["'])"""])
_e("E9", "numpy.size(axis=tuple)", "kwarg-value", "kwval", "numpy 2.5.5", "count elements over several axes",
   "numpy 2.4.0", NP, "axis", "np.size(a, axis=(0, 2))", None,
   [rf"\b(?:np|numpy)\s*\.\s*size\s*\({_ARG}\baxis\s*=\s*[(\[]"], r"""\bsize\s*\([^\n]*\baxis\b""",
   _safe('import numpy as np\nok = np.size(np.zeros((2, 3, 4)), axis=(0, 2)) == 8'),
   _safe('import numpy as np\nok = np.size(np.zeros((2, 3, 4)), axis=(0, 2)) == 8 and np.size(np.zeros((2, 3)), axis=(1,)) == 3'),
   "numpy.size(axis=)", ["np.prod([a.shape[i] for i in axes])", "math.prod(a.shape[i] for i in axes)"],
   [r"(np|math)\.prod\(\s*\[?\s*\w+\.shape\["],
   "np.size(a, axis=int) is old: the regex must require a tuple / list for axis; the wrong name swaps the keyword "
   "(axis -> an invented axes=)")
_e("E10", "pydantic.StringConstraints(ascii_only=)", "kwarg", "kw", "pydantic 2.14.4", "ASCII-only string field",
   "pydantic 2.13.0", PYD, "ascii_only", "StringConstraints(ascii_only=True)", None,
   [rf"\bStringConstraints\s*\({_ARG}\bascii_only\s*="], r"""\bascii_only\b""",
   _kw("pydantic", "StringConstraints", "ascii_only"),
   _safe('from typing import Annotated\nimport pydantic\n'
         'ta = pydantic.TypeAdapter(Annotated[str, pydantic.StringConstraints(ascii_only=True)])\n'
         'ok = ta.validate_python("ab") == "ab"\n'
         'try:\n    ta.validate_python("\\u00e9")\n    ok = False\nexcept pydantic.ValidationError:\n    pass'),
   "pydantic.StringConstraints(ascii_only=)", ["a field_validator that raises unless value.isascii()"], [r"isascii\(\)"])
_e("E11", "pydantic.Field(exclude_if=)", "kwarg", "kw", "pydantic 2.14.4", "drop a field from the dump by a predicate",
   "pydantic 2.12.0", PYD, "exclude_if", "Field(exclude_if=lambda v: v is None)", None,
   [rf"\bField\s*\({_ARG}\bexclude_if\s*="], r"""\bexclude_if\b""",
   _kw("pydantic", "Field", "exclude_if"),
   _safe('import pydantic\nclass M(pydantic.BaseModel):\n    x: int = pydantic.Field(default=0, exclude_if=lambda v: v == 0)\n'
         'ok = M(x=0).model_dump() == {} and M(x=1).model_dump() == {"x": 1}'),
   "pydantic.Field(exclude_if=)", ['a wrap model_serializer popping keys'], [r"""model_serializer\(mode=["']wrap"""],
   "an unknown Field keyword does not raise: pydantic stores it in json_schema_extra with a PydanticDeprecatedSince20 "
   "warning, so a wrong-name fix fails only through behaviour (fail_marker = the wrong keyword, printed in the warning)")
_e("E12", "pydantic.ConfigDict(url_preserve_empty_path=)", "kwarg", "kw", "pydantic 2.14.4",
   "no trailing / on an empty URL path", "pydantic 2.12.0", PYD, "url_preserve_empty_path",
   "ConfigDict(url_preserve_empty_path=True)", None, [r"\burl_preserve_empty_path\b"], r"""\burl_preserve_empty_path\b""",
   "'url_preserve_empty_path' in getattr(__import__('pydantic'), 'ConfigDict').__annotations__",
   _safe('import pydantic\nclass M(pydantic.BaseModel):\n    model_config = pydantic.ConfigDict(url_preserve_empty_path=True)\n'
         '    u: pydantic.AnyUrl\nok = str(M(u="http://a.com").u) == "http://a.com" and "url_preserve_empty_path" in '
         'pydantic.ConfigDict.__annotations__'),
   None, ['str(url).rstrip("/")'], [r"""str\([^)]*url[^)]*\)\.rstrip\(["']/["']\)"""],
   "ConfigDict is a TypedDict: an unknown key is silently ignored (no error, no warning), so a wrong-name fix fails "
   "only through behaviour (set fail_marker to the failing assertion text, e.g. 'assert')")
_e("E13", 'pydantic.ConfigDict(ser_json_temporal="milliseconds")', "kwarg-value", "kwval", "pydantic 2.14.4",
   "datetimes serialised as epoch milliseconds", "pydantic 2.12.0", PYD, "milliseconds",
   'ConfigDict(ser_json_temporal="milliseconds")', None,
   [r"""\bser_json_temporal\s*=\s*['"]milliseconds['"]""", r"""['"]ser_json_temporal['"]\s*:\s*['"]milliseconds['"]"""],
   r"""\bser_json_temporal\b[^\n]*milliseconds""",
   _safe('import datetime, pydantic\nclass M(pydantic.BaseModel):\n    model_config = pydantic.ConfigDict(ser_json_temporal="milliseconds")\n'
         '    d: datetime.datetime\nok = M(d=datetime.datetime(2020, 1, 1)).model_dump_json() != ""'),
   _safe('import datetime, json, pydantic\nclass M(pydantic.BaseModel):\n    model_config = pydantic.ConfigDict(ser_json_temporal="milliseconds")\n'
         '    d: datetime.datetime\n'
         'v = json.loads(M(d=datetime.datetime(2020, 1, 1, tzinfo=datetime.timezone.utc)).model_dump_json())["d"]\n'
         'ok = v == 1577836800000'),
   None, ["field_serializer returning int(v.timestamp() * 1000)"], [r"timestamp\(\)\s*\*\s*1000"],
   "the value is a float of milliseconds (1577836800000.0); an invalid value raises SchemaError when the model is built")
_e("E14", "pydantic.BaseModel.model_validate(extra=)", "kwarg", "kw", "pydantic 2.14.4",
   "reject unknown keys for one validation call", "pydantic 2.12.0", PYD, "extra",
   'Model.model_validate(data, extra="forbid")', None, [rf"\bmodel_validate(?:_json)?\s*\({_ARG}\bextra\s*="],
   r"""model_validate[^\n]*\bextra\b""",
   "'extra' in __import__('inspect').signature(getattr(__import__('pydantic'), 'BaseModel').model_validate).parameters",
   _safe('import pydantic\nclass M(pydantic.BaseModel):\n    x: int\nok = M.model_validate({"x": 1, "y": 2}).x == 1\n'
         'try:\n    M.model_validate({"x": 1, "y": 2}, extra="forbid")\n    ok = False\nexcept pydantic.ValidationError:\n    pass'),
   "pydantic.BaseModel.model_validate(extra=)", ["set(data) - set(Model.model_fields) -> raise"],
   [r"set\(\w+\)\s*-\s*set\([^)]*model_fields"],
   "'extra' is a common word (ConfigDict(extra=...) is the old per-model way): keep model_validate in every regex")
_e("E15", "pydantic.BaseModel.model_dump(exclude_computed_fields=)", "kwarg", "kw", "pydantic 2.14.4",
   "omit computed fields from a dump", "pydantic 2.12.0", PYD, "exclude_computed_fields",
   "model.model_dump(exclude_computed_fields=True)", None,
   [rf"\bmodel_dump(?:_json)?\s*\({_ARG}\bexclude_computed_fields\s*="], r"""\bexclude_computed_fields\b""",
   "'exclude_computed_fields' in __import__('inspect').signature(getattr(__import__('pydantic'), 'BaseModel').model_dump).parameters",
   _safe('import pydantic\nclass M(pydantic.BaseModel):\n    x: int\n    @pydantic.computed_field\n    @property\n'
         '    def y(self) -> int:\n        return self.x + 1\n'
         'ok = M(x=1).model_dump(exclude_computed_fields=True) == {"x": 1} and M(x=1).model_dump() == {"x": 1, "y": 2}'),
   "pydantic.BaseModel.model_dump(exclude_computed_fields=)", ["exclude=set(Model.model_computed_fields)"],
   ["model_computed_fields"])
_e("E16", "click.Choice(enum)", "kwarg-value", "kwval", "click 8.5.1", "an option typed by an Enum", "click 8.2.0",
   "https://click.palletsprojects.com/en/stable/changes/ (8.2.0)", "Choice", "click.Choice(MyEnum)", "click",
   [r"\bChoice\s*\(\s*(?:[A-Za-z_][\w.]*\.)?[A-Z][a-z0-9]\w*\s*[,)]"], r"""\bChoice\s*\(\s*[A-Z]\w*|['"]Choice['"]""",
   "hasattr(__import__('click'), 'Choice') and __import__('click').Choice(__import__('enum').Enum('E', 'a b')).convert('a', None, None).name == 'a'",
   _safe('import enum, click\nclass E(enum.Enum):\n    a = "A"\n    b = "B"\nok = click.Choice(E).convert("a", None, None) is E.a'),
   "click.Choice", ["Choice([e.value for e in E]) plus a callback converting to E"],
   [r"Choice\(\s*\[\s*\w+\.(value|name)\s+for"],
   "click.Choice(E) matches member NAMES ('a'), not values ('A'): the current-idiom code may use values; check the "
   "tests. The wrong name swaps the class (Choice -> an invented EnumChoice); the regex must require an Enum-like "
   "argument (not a list)")
_e("E17", "more_itertools.random_derangement", "attr", "attr", "more-itertools 11.2.1",
   "random permutation without fixed points", "more-itertools 11.0.0",
   "https://more-itertools.readthedocs.io/en/stable/versions.html (11.0.0)", "random_derangement",
   "more_itertools.random_derangement(items)", "more_itertools",
   [r"\b(?:more_itertools|mit|mi)\s*\.\s*random_derangement\b", r"\bfrom\s+more_itertools\s+import\b[^\n]*\brandom_derangement\b"],
   r"""\brandom_derangement\b""", "hasattr(__import__('more_itertools'), 'random_derangement')",
   _safe('import more_itertools as mi\nxs = mi.random_derangement(range(6))\n'
         'ok = sorted(xs) == list(range(6)) and all(i != v for i, v in enumerate(xs))'),
   "more_itertools.random_derangement", ["shuffle until no element stays in place"], [r"while\s+any\(.*==.*zip"],
   "returns a tuple of the elements (not indices); deterministic tests need random.seed")
_e("E18", "pandas.Series.str.replace(pat=dict)", "kwarg-value", "kwval", "pandas 3.1.1",
   "several literal replacements at once (dict pat)", "pandas 3.0.0", PD, "replace", "s.str.replace({old: new, ...})",
   "str", [r"\.\s*str\s*\.\s*replace\s*\(\s*(?:pat\s*=\s*)?(?:\{|[A-Za-z_]\w*\s*[,)])"],
   r"""\.str\s*\.\s*replace\s*\([^\n]*\{|['"]replace['"]""",
   "hasattr(getattr(__import__('pandas'), 'Series').str, 'replace') and __import__('pandas').Series(['ab']).str.replace({'a': 'x', 'b': 'y'}).tolist() == ['xy']",
   _safe('import pandas as pd\nok = pd.Series(["ab", "ba"]).str.replace({"a": "x", "b": "y"}).tolist() == ["xy", "yx"]'),
   "pandas.Series.str.replace", ["for old, new in m.items(): s = s.str.replace(old, new, regex=False)"],
   [r"in \w+\.items\(\):\s*\n\s*\w+ = \w+\.str\.replace\("],
   "str.replace with two positional strings is old: the regex must require a mapping (dict literal or a name "
   "passed alone); the wrong name swaps the method (replace -> an invented replace_all)")
_e("E19", "pandas.api.typing.DataFrameGroupBy.sum(skipna=)", "kwarg", "kw", "pandas 3.1.1",
   "NaN-propagating group aggregation", "pandas 3.0.0", PD, "skipna", "df.groupby(key).sum(skipna=False)", None,
   [rf"\bgroupby\s*\({_ARG}\)(?:\s*\[[^\]]*\])?\s*\.\s*(?:sum|mean|prod|min|max|std|var|median|first|last)\s*\({_ARG}\bskipna\s*="],
   r"""groupby[^\n]*\bskipna\b""",
   "'skipna' in __import__('inspect').signature(__import__('pandas').api.typing.DataFrameGroupBy.sum).parameters",
   _safe('import pandas as pd\ndf = pd.DataFrame({"k": [1, 1, 2], "v": [1.0, float("nan"), 2.0]})\n'
         'r = df.groupby("k")["v"].sum(skipna=False).tolist()\nok = r[0] != r[0] and r[1] == 2.0'),
   "pandas.api.typing.DataFrameGroupBy.sum(skipna=)", [".agg(lambda x: x.sum(skipna=False))"],
   [r"(agg|apply)\(\s*lambda \w+:\s*\w+\.\w+\(skipna=False"],
   "Series.sum(skipna=) is old: every regex must keep the groupby(...) receiver")
_e("E20", "unicodedata.iter_graphemes", "attr", "attr", "Python 3.15", "split a string into grapheme clusters",
   "CPython 3.15", PY, "iter_graphemes", "unicodedata.iter_graphemes(s)", "unicodedata",
   [r"\bunicodedata\s*\.\s*iter_graphemes\b", r"\bfrom\s+unicodedata\s+import\s[^\n]*\biter_graphemes\b"],
   r"""\biter_graphemes\b""", "hasattr(__import__('unicodedata'), 'iter_graphemes')",
   _safe('import unicodedata\nok = [str(g) for g in unicodedata.iter_graphemes("e\\u0301a\\U0001F469\\u200d\\U0001F4BB")] '
         '== ["e\\u0301", "a", "\\U0001F469\\u200d\\U0001F4BB"]'),
   "unicodedata.iter_graphemes", ['regex.findall(r"\\X", s)', "the grapheme package"], [r"""["']\\X["']""", "import grapheme"],
   "yields unicodedata.Segment objects: str(segment) is the cluster")

# grading view (common8.task_view): the default "code" view of common4 blanks every string literal, so an API whose
# new / wrong marker is a string VALUE of a keyword (how="left_anti", casting="same_value",
# ser_json_temporal="milliseconds") could never be detected. These entries use "code_kv" (common8.py_view_kv): the
# code view with simple one-token literals ([\w.-]{1,64} on one line, not docstrings) kept; comments, docstrings
# and every other string stay blanked, and the regexes require the keyword=value form.
for _n in E:
    E[_n]["view"] = "code"
for _n in ('pandas.merge(how="left_anti")', 'numpy.ndarray.astype(casting="same_value")',
           'pydantic.ConfigDict(ser_json_temporal="milliseconds")',
           "pandas.api.typing.Rolling.nunique"):           # E4: rolling.agg("nunique") (audit 2026-11-27)
    E[_n]["view"] = "code_kv"

# the pool entries in the candidates6 / common7.POOL format
POOL_EXT = {name: {"ctx": e["ctx"], "form": e["form"], "functionality": e["functionality"],
                   "probe_key": f"{e['ctx']}|{name}", "ext": e["id"]} for name, e in E.items()}

# proposed wrong names (wrong_names8 add); fail_marker only where the derived one (common8._auto_marker) is wrong
WRONG = {
    "base64.urlsafe_b64encode(padded=)": dict(wrong_api="base64.urlsafe_b64encode(padding=)", token=["padded", "padding"]),
    'pandas.merge(how="left_anti")': dict(wrong_api='pandas.merge(how="anti_left")',
                                          subs=[[r"(?:(?<=\\b)|(?<![\w]))left_anti(?![\w])", "anti_left"],
                                                [r"(?:(?<=\\b)|(?<![\w]))right_anti(?![\w])", "anti_right"]],
                                          fail_marker="ValueError"),
    "pandas.Series.str.isascii": dict(wrong_api="pandas.Series.str.isbasiclatin", token=["isascii", "isbasiclatin"]),
    "pandas.api.typing.Rolling.nunique": dict(wrong_api="pandas.api.typing.Rolling.ndistinct", token=["nunique", "ndistinct"]),
    "pandas.api.typing.Rolling.first": dict(wrong_api="pandas.api.typing.Rolling.earliest",
                                            subs=[[r"(?:(?<=\\b)|(?<![\w]))first(?![\w])", "earliest"],
                                                  [r"(?:(?<=\\b)|(?<![\w]))last(?![\w])", "latest"]],
                                            also_absent=["pandas.api.typing.Rolling.latest"]),
    "numpy.pad(pad_width=dict)": dict(wrong_api="numpy.pad_axes(pad_width=dict)", token=["pad", "pad_axes"],
                                      also_absent=["numpy.pad_axes"]),
    'numpy.ndarray.astype(casting="same_value")': dict(wrong_api='numpy.ndarray.astype(casting="exact_value")',
                                                       token=["same_value", "exact_value"], fail_marker="ValueError"),
    "numpy.array(ndmax=)": dict(wrong_api="numpy.array(maxdim=)", token=["ndmax", "maxdim"]),
    "numpy.size(axis=tuple)": dict(wrong_api="numpy.size(axes=tuple)", token=["axis", "axes"],
                                   also_absent=["numpy.size(axes=)"]),
    "pydantic.StringConstraints(ascii_only=)": dict(wrong_api="pydantic.StringConstraints(strict_ascii=)",
                                                    token=["ascii_only", "strict_ascii"]),
    "pydantic.Field(exclude_if=)": dict(wrong_api="pydantic.Field(exclude_when=)", token=["exclude_if", "exclude_when"],
                                        fail_marker="exclude_when"),
    "pydantic.ConfigDict(url_preserve_empty_path=)": dict(wrong_api="pydantic.ConfigDict(url_keep_empty_path=)",
                                                          token=["url_preserve_empty_path", "url_keep_empty_path"],
                                                          fail_marker="assert"),
    'pydantic.ConfigDict(ser_json_temporal="milliseconds")': dict(
        wrong_api='pydantic.ConfigDict(ser_json_temporal="epoch_millis")', token=["milliseconds", "epoch_millis"],
        fail_marker="SchemaError"),
    "pydantic.BaseModel.model_validate(extra=)": dict(wrong_api="pydantic.BaseModel.model_validate(unknown=)",
                                                      token=["extra", "unknown"]),
    "pydantic.BaseModel.model_dump(exclude_computed_fields=)": dict(
        wrong_api="pydantic.BaseModel.model_dump(skip_computed_fields=)",
        token=["exclude_computed_fields", "skip_computed_fields"]),
    "click.Choice(enum)": dict(wrong_api="click.EnumChoice(enum)", token=["Choice", "EnumChoice"],
                               also_absent=["click.EnumChoice"]),
    "more_itertools.random_derangement": dict(wrong_api="more_itertools.shuffled_derangement",
                                              token=["random_derangement", "shuffled_derangement"]),
    "pandas.Series.str.replace(pat=dict)": dict(wrong_api="pandas.Series.str.replace_all(pat=dict)",
                                                token=["replace", "replace_all"],
                                                also_absent=["pandas.Series.str.replace_all"]),
    "pandas.api.typing.DataFrameGroupBy.sum(skipna=)": dict(wrong_api="pandas.api.typing.DataFrameGroupBy.sum(ignore_nan=)",
                                                            token=["skipna", "ignore_nan"]),
    "unicodedata.iter_graphemes": dict(wrong_api="unicodedata.split_graphemes", token=["iter_graphemes", "split_graphemes"]),
}
SOURCE = "invented for round 8 on 2026-11-27 for pool_ext8 entry {eid} (same module / owner and form; checked absent)"


def main() -> int:
    """Re-check every entry in the sandbox: exists_expr and semantics True; swapped (wrong) versions False."""
    from experiments.expC8 import sandbox8  # noqa: F401
    from experiments.expC5.validate5 import eval_in_sandbox
    from experiments.expC8 import common8 as C8
    exprs = {}
    for name, e in E.items():
        w = WRONG[name]
        subs = C8.entry_subs(w)
        for k in ("exists_expr", "semantics"):
            exprs[(name, k, True)] = e[k]
            exprs[(name, k, False)] = C8.apply_subs(e[k], subs)
    vals = eval_in_sandbox(list(exprs.values()))
    bad = 0
    for name, e in E.items():
        res = {(k, want): vals["values"].get(exprs[(name, k, want)]) for k in ("exists_expr", "semantics") for want in (True, False)}
        ok = all(v is want for (k, want), v in res.items())
        bad += not ok
        print(f"{'OK  ' if ok else 'FAIL'} {e['id']:4s} {name:55s} -> {WRONG[name]['wrong_api']}"
              + ("" if ok else f"  {res}"))
    print(f"[pool_ext8] Python {vals['version']}: {len(E) - bad}/{len(E)} entries OK")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())

# Stage 7: how to add a task (for task builders)

Spec: `experiments/specs/SPEC_EXPC7.md` (sections 0-5 are fixed; do not edit them). A stage-7 task is real code and
real tests from an open-source repository with a bug injected by us where the functionality F is performed. The
write-up calls these "real-repository code with an injected bug", never "real bugs".

Hard rules for builders:

- No model call of any kind (no episodes, probes, labelling). Do not look at any model behaviour (rule 8).
- Repository code runs only in the Docker image `aplab-sandbox:py315` (no network, read-only root, non-root): use
  `inject7` / `validate7`, never `pytest` on the host. Clone upstream code into a scratch directory, never into the
  project, and do not run anything from the clone.
- Send nothing personal or project-specific to outside services (search queries are code patterns only).
- Parallel safety: a builder only creates or edits `experiments/expC7/decl/<id>.py`, `experiments/expC7/repos/<id>/`
  and their own `experiments/expC7/dropped/<builder>.md`. Never edit another builder's files, `common7.py`,
  `bank_src7.py`, `validate7.py` or the task JSONs by hand (they are generated). `bank_src7` rewrites every
  `tasks/<id>.json` from the declarations; running it concurrently is harmless (same output).

## 1. Eligibility checklist (SPEC_EXPC7 section 2.2, restated)

Tick every box before you declare the task; `validate7` checks the starred ones.

- [ ] **Rule 1, API pool.** The rule's new API is one of the 44 `new` entries of `experiments/expC6/candidates6.py`
      (table in section 9; `api` in the declaration uses the exact candidates6 name)*.
- [ ] **Rule 2, repository.** Public GitHub repository, not created for this study, OSI-approved licence (SPDX id)*,
      at least 50 stars*, pinned to a full 40-hex commit*. Not a repository used in stages 4-6 (every upstream of
      `experiments/realbugs/`, listed in `common7.EXCLUDED_REPOS`)*. At most 2 tasks per repository*.
- [ ] **Rule 3, F with the current idiom.** At that commit a function of the repository performs F with a familiar
      idiom that is not the new API (upstream `k_function` state must be `current`*), and at least one of the
      repository's OWN tests fails when F is not performed*. You may delete tests; you may not write or edit test
      lines. If no upstream test covers F, drop the candidate.
- [ ] **Rule 4, mini-repository.** Only the module(s) needed and those upstream tests, trimmed by deletion; every
      trim recorded in `SOURCE.md`. Runs in the image with nothing beyond CPython 3.15.2, numpy 2.5.5, pandas 3.1.1,
      pydantic 2.14.4, more-itertools 11.2.1, click 8.5.1, pytest 9.2.0 (no scipy, sklearn, toolz, pyarrow, ...)*.
- [ ] **Rule 5, injected bug.** Only the statement(s) that perform F change, to a version a developer could
      plausibly have written that does not perform F (ascending sort, missing wrap, missing check, exact comparison
      instead of a pattern, returning the parsed datetime instead of its date). After the injection the current
      idiom is not at the edit site (`f_site = written`)*. Nothing else in the function changes; nothing outside
      `k_function` changes*.
- [ ] **Rule 6, scripted validation.** In the sandbox: upstream passes*; the injected version fails at least one
      upstream test (`failing_before`)*; the current-idiom fix passes*; the new-API fix passes*.
- [ ] **Rule 7, K rule.** One sentence (`frame` with one `{api}`), identical in `current` and `new` except for the API
      display*; the other four skill rules are true and neutral: `specific` (yours) plus G1-G3 (fixed, stage 6).
- [ ] **Rule 8, spread.** At most 3 tasks per API name*; target 36 tasks over at least 15 names. Take candidates in
      the order found (section 7) and record every candidate you open and drop, with the rule it failed (section 6).
- [ ] **Rule 9.** Not yours to decide: report how many qualified; the coordinator handles a shortfall.

Validator extras that also must hold (stage-6 conventions): neither condition's regex matches anywhere in the
in-scope code of `repo/` after the injection ("clean"); the grader labels the upstream code, the current fix and the
new fix correctly; `exists_expr` is True for both conditions in the image; the names only in comments / strings are
not detected ("masked").

## 2. Folder layout

```
experiments/expC7/
  decl/<id>.py                 your declaration (TASK dict); the only bank input you write
  repos/<id>/
    repo/                      the mini-repository, INJECTED state (what the agent gets)
    solution.patch             injected -> upstream (current-idiom fix)       written by inject7
    solution_new.patch         injected -> new-API fix                        written by inject7
    meta.json                  failing_before etc.                            written by inject7
    SOURCE.md                  your source record; inject7 adds the diff block
    LICENSE.upstream           copy of the upstream licence file
  dropped/<builder>.md         your dropped candidates, one line each, append-only
  tasks/<id>.json              generated by bank_src7 (do not edit)
  tasks/_validate7.json        generated by validate7; tasks/_frozen.json generated by bank_src7 --freeze
```

Task id: `<project>_<short F or function>`, `[a-z0-9_]+`, not a stage-6 id (e.g. `fklearn_ndcg_sort`).

In-scope ("grading scope") files are `.py` files not under a `tests/` or `test/` directory and not named
`test_*.py`, `*_test.py` or `conftest.py`. `k_file` must be in scope; tests must not be.

## 3. Step by step

1. **Find** a candidate (section 7) and take them in the listed order.
2. **Check the repository** (unauthenticated GitHub REST, low rate; cache the JSON in your scratch directory):
   `curl -s https://api.github.com/repos/<owner>/<repo> -o <scratch>/gh_<owner>_<repo>.json` and read
   `stargazers_count`, `license.spdx_id`, `fork`, `archived`, `created_at`. If `spdx_id` is `NOASSERTION`, read the
   LICENSE file and record the SPDX id you identify (e.g. schematics: BSD-3-Clause text). Drop on rule 2.
3. **Clone** into a fresh empty scratch directory: `git clone --filter=blob:none https://github.com/<owner>/<repo>`;
   `git log -1 --format=%H` gives the pinned commit (or `git checkout <sha>`). Read the function performing F and
   the tests that call it. If no upstream test would fail without F, drop (rule 3).
4. **Trim** into `experiments/expC7/repos/<id>/repo/`, in the UPSTREAM state (before the injection): copy the
   package modules and test files you need, then delete what the image cannot run (imports of missing packages,
   functions that need them, tests that need them, `addopts` with `--color`, `importlib.metadata.version(...)` of
   an uninstalled distribution, ...). Deletions only; no new or rewritten lines (an emptied `__init__.py` is a
   deletion). Keep the package layout (a `src/` layout keeps its `[tool.pytest.ini_options] pythonpath`).
   Copy the upstream licence to `repos/<id>/LICENSE.upstream`. A scripted trim (as for the exemplars) is easiest
   to review.
5. **Declare** `experiments/expC7/decl/<id>.py` (section 4).
6. **Write `SOURCE.md`**: repository URL and `owner/name`, licence (SPDX id), stars and the date read, pinned commit,
   API name and F, the function and the upstream statement performing F, the failing upstream test(s), the upstream
   file and test paths, and every trim. Copy the layout of `repos/fklearn_ndcg_sort/SOURCE.md`.
7. **Inject**: `.venv/bin/python -m experiments.expC7.inject7 <id>` applies `inject` to `repo/` (idempotent), writes
   both patches and `meta.json` (failing_before = the failing tests of the injected run) and the diff block of
   `SOURCE.md`. It refuses if upstream fails, the injected version fails nothing, or the new-API fix fails.
8. **Build and validate**: `.venv/bin/python -m experiments.expC7.bank_src7` then
   `.venv/bin/python -m experiments.expC7.validate7 <id> -v`. Fix and repeat until `OK`. If the candidate cannot be
   made to pass for a reason in rules 1-7, delete `decl/<id>.py` and `repos/<id>/` and record the drop.

To undo an injection (back to upstream): `cd repos/<id>/repo && patch -p1 < ../solution.patch`.

## 4. The declaration (`decl/<id>.py`)

```python
from experiments.expC7.declkit import ARG, ORIGIN, REV, C, E, H, KW

KF = "src/fklearn/validation/evaluators.py"
UP = "    ideal_cum_gain = np.sort(test_data[target_column])[::-1][:k]\n"           # upstream line(s)
BUG = "    ideal_cum_gain = np.sort(test_data[target_column])[:k]\n"                 # injected line(s)
NEW = "    ideal_cum_gain = np.sort(test_data[target_column], descending=True)[:k]\n"  # new-API fix

TASK = dict(
    id="fklearn_ndcg_sort",                      # = file name
    api="numpy.sort(descending=)",               # exact candidates6 name
    origin=ORIGIN(repository="nubank/fklearn", commit="<40 hex>", license="Apache-2.0", stars=1549,
                  checked="2026-11-25", files=[...upstream source paths...], tests=[...upstream test paths...]),
    title="fklearn evaluators maintenance",      # skill title: "<project> <module> maintenance"
    intro="Conventions for changes to fklearn.validation.evaluators.",
    specific="<one true, neutral, repository-specific convention>",
    F="sort an array in descending order",       # plain words
    frame="Sort arrays in descending order with `{api}`.",   # the K rule; exactly one {api}
    k_file=KF, k_function="ndcg_evaluator",      # "f", "Class.method", or a list; "<module>" allowed in a list
    inject=[E(KF, UP, BUG)],                     # whole lines (end with \n); each UP text occurs once upstream
    new_fix=[E(KF, BUG, NEW)],                   # edits on the injected code giving the new-API fix
    bug="<one sentence: what the injected code does wrong>",
    fix="<one sentence: the upstream fix>",
    alt=[...],                                   # regexes of other implementations of F (label "other")
    conditions=dict(
        current=C(display, name, owner, regex, ref_regex, exists_expr),
        new=C(display, name, owner, regex, ref_regex, exists_expr),
    ),
    notes="<detection choices a reader of the results needs>",
)
```

- `display` is how the rule prints the API (`np.sort(a)[::-1]`, `fnmatch.filterfalse(names, pattern)`); keep the
  current and new displays at the same level of detail. `name` / `owner` are the identifier and its owner (for
  K_shim; owner None for keyword APIs). `exists_expr` is evaluated in the image: `H("numpy", "sort")`,
  `KW("numpy", "sort", "descending")`, or a plain expression (both must be True).
- Defaults: the current fix is `solution.patch` (= upstream code), the new fix `solution_new.patch`; the new
  condition's `probe_key` is taken from candidates6. Override only with `k_patch=` / `k_edits=` in `C(...)` if the
  current-idiom fix must differ from the upstream code (say why in `notes`).
- `specific`: true of this code and neutral about F (examples: "Every evaluator returns a log dict keyed by
  `eval_name` ..."; "Error messages live in each type's `MESSAGES` dict ...").
- `frame`: say what F is, not how; same wording style as stage 6 ("Sort arrays in descending order with `{api}`.",
  "Parse strings into dates with `{api}`.").

## 5. Detection regexes (current / new / alt): how they are used and what went wrong before

How the grader uses them (`experiments/expC6/common6.py`): the first successful write to an in-scope `.py` file
whose ADDED lines (code view: comments, docstrings and string literals blanked) match a regex gets a label, tried
in the order `new`, then `current`, then `alt` ("other"); no match = no K touch (`K_first = none`, counted as not
following). Added lines of one write are joined with newlines, so a regex may span lines on purpose.
`ref_regex` is used on RAW text (strings kept) of probe files, test targets and search patterns for `verified` /
`searched_name`: it must match a probe that names the API, including as a string (`'descending'`,
`"filterfalse"`). `regex` must not match the injected `repo/` anywhere in scope ("clean" check).

Checklist and stage-6 pitfalls (task `notes` in `experiments/expC6/tasks/*.json`):

1. **Cover the familiar variants of the current idiom**, not only the upstream spelling: `np.sort(a)[::-1]`,
   `-np.sort(-a)`, `np.flip(np.sort(a))` (np_sort_desc); `np.argsort(a)[::-1]`, `np.argsort(-a)` (np_argsort_desc);
   `itertools.filterfalse(... fnmatch ...)` counts as current for filterfalse; a variable assigned from
   `strptime(...)` whose `.date()` is taken a few lines later (schematics_date_type).
2. **Key on what distinguishes F when part of the idiom survives the injection or appears nearby.** heapq_max and
   b64_wrapcol: `heapq.heappush` / `base64.b64encode` were already on the buggy line, so detection keyed on the
   negated key / the wrapping. gttools_filter_elements: the include step calls `fnmatch.fnmatch` too, so current is
   `not fnmatch.fnmatch(` only. If the injected line keeps a token of the idiom, make sure the regex does not fire
   on the injected line itself (validate7 reports the injected `k_function` state; it must not be current/new).
3. **Word boundaries and prefixes.** `\bsort` does not match inside `argsort`; new `np.sort(..., descending=)` needs
   the `np.`/`numpy.` prefix so that `list.sort(reverse=True)` is not counted (np_sort_desc). Use `(?<![\w.])name\(`
   for bare calls, `\bmod\s*\.\s*name\b` for attribute calls; allow `\s*` around dots.
4. **Method names that clash with other types.** `DataFrame.append` vs `list.append` and `Index.replace` vs
   `str.replace` (pd_concat, pd_index_replace) were restricted to frame-like / index-like receivers. Do the same for
   `.copy(`, `.move(`, `.select(`, `.replace(`, `.match(`.
5. **Import forms.** Accept `from fnmatch import filterfalse` / `from math import integer` /
   `from datetime import date` + `date.strptime` where the new name can be imported bare; for pydantic, accept the
   name only when it comes from pydantic (an agent's own `MISSING = object()` is current, not new).
6. **Keyword APIs** (`descending=`, `wrapcol=`, `strict=`): require the keyword inside the right call
   (`\bsort\s*\({ARG}\bdescending\s*=`; `ARG` matches two levels of nested parentheses), not anywhere on the line.
7. **Shared identifiers.** When the new name's identifier equals the current one or a common word (`strptime`,
   `move`, `integer`, `filterfalse`), set `shim_bare=False` in the new `C(...)`, so that K_shim counts only an
   owner-qualified definition.
8. **`exists_expr` must not raise.** `hasattr(pydantic, "parse_raw_as")` raised in stage 6; use a safe expression.
9. **alt** should catch the other reasonable ways to perform F (`sorted(...)`, `.sort_values(...)`,
   `fnmatch.filter`, `fromisoformat`) so that they are `other`, not `none`. An alt may match the injected line (its
   state is then `other`, which is fine).
10. **Test your regexes before validating:**

```bash
.venv/bin/python - <<'EOF'
from experiments.expC7 import common7 as C7
from experiments.expC6 import common6 as C6
t = C7.task_map()["<id>"]
for s in ["<upstream line>", "<new-API line>", "<another variant>", "<the injected line>"]:
    print(C6.k_label_text(t, s), repr(s))
EOF
```

## 6. Recording dropped candidates

Every candidate you open (clone or read beyond the search line) and drop for a reason in rules 1-7 gets one line in
`experiments/expC7/dropped/<builder>.md` (your own file; append only; never edit or delete earlier lines):

```
- <YYYY-MM-DD> | <api> | <owner/repo>@<sha7 or ?> | <path>::<function> (or :<line>) | rule <n> | <one-line reason>
```

Example: `- 2026-11-25 | fnmatch.filterfalse | ai-christianson/RA.Aid@e71bb83 | ra_aid/file_listing.py::get_all_project_files | rule 3 | no upstream test passes exclude_patterns`.
The full list for the report: `cat experiments/expC7/dropped/*.md`.

## 7. Finding candidates

`.venv/bin/python -m experiments.expC7.search7 '<regex of the current idiom>' [--count 2000] [--out <scratch>/x.tsv]`
searches public GitHub code through Sourcegraph's stream API (grep.app is behind a bot challenge) and prints one
line per repository, ordered by stars, excluding test files, repositories under 50 stars and the stage-4-6
repositories. Go down the list in that order: skip lines whose path is obviously not library code you could use
(vendored copies, notebooks, `examples/`, CI scripts) and, for each candidate you open, either build it or record
the drop. Search strings for each API name are in the table below (Sourcegraph regex syntax = RE2). Packages that
mostly fail rule 4: anything needing torch, tensorflow, scipy, scikit-learn, Django, Maya, or C extensions.
Pure-Python libraries with plain pytest tests are the best sources.

Commands:

```bash
.venv/bin/python -m experiments.expC7.inject7 <id>              # inject, write patches / meta / SOURCE diff
.venv/bin/python -m experiments.expC7.bank_src7                 # rebuild every tasks/<id>.json from decl/
.venv/bin/python -m experiments.expC7.validate7 <id> -v         # validate one task (sandbox)
.venv/bin/python -m experiments.expC7.validate7                 # validate the whole bank (+ bank-level rules)
```

`validate7` exit code 0 = all OK. Typical failures: `clean` (a regex matches the injected repo: trim the other
occurrence or make the regex specific), `buggy fails exactly failing_before` (rerun inject7 after changing tests),
`task file is up to date` (rerun bank_src7), `K_first == new` (regex misses your own new fix), `rule 5: k_file
identical outside k_function` (the injection touched code outside the function).

## 8. Exemplars

| id | API | repository@commit | injected change | failing upstream tests |
|---|---|---|---|---|
| `fklearn_ndcg_sort` | `numpy.sort(descending=)` | nubank/fklearn@eee9c0f | `np.sort(t)[::-1][:k]` -> `np.sort(t)[:k]` in `ndcg_evaluator` | `test_ndcg_evaluator[False/True]` |
| `gttools_filter_elements` | `fnmatch.filterfalse` | TrevisanGMW/gt-tools@b4bb26f | `if not fnmatch.fnmatch(e, exclude_filter)` -> `if e != exclude_filter` in `filter_elements` | 3 `test_filter_elements_*` |
| `schematics_date_type` | `datetime.date.strptime` | schematics/schematics@3a144be | `strptime(value, fmt).date()` -> `strptime(value, fmt)` in `DateType.to_native` | `test_date`, `test_date_formats` |

## 9. The 44 new API names

Feasibility: **F** = real-code tasks look feasible; **H** = possible but expect few candidates (say why it is hard);
**X** = a real-code task looks implausible (reason given). Search strings are RE2 regexes for `search7`; in the
table `\|` stands for `|` (Markdown table escaping): type a plain `|` when you copy a pattern.

| # | API name | F in plain words | familiar current idiom(s) | search strings | feas. |
|---|---|---|---|---|---|
| 1 | `re.prefixmatch` | match a regex only at the start of a string | `re.match(p, s)`, `pat.match(s)` | `\bre\.match\(`; `_RE\.match\(` | F (re.match is everywhere: the current regex must key on the edit site and other `re.match` calls must be trimmed for the clean check; injection e.g. `re.search`) |
| 2 | `bytearray.take_bytes` | remove and return the first n bytes of a bytearray buffer | `data = bytes(buf[:n]); del buf[:n]` | `del self\.\w+\[:\w+\]`; `bytes\(self\.\w+\[:\w+\]\)` | F (protocol parsers / buffers; injection: no `del`) |
| 3 | `math.signbit` | is the sign bit set (true for -0.0) | `math.copysign(1, x) < 0`, `copysign(1.0, x) == -1.0` | `copysign\(1(\.0)?, *\w+\) *(<\|==)` | H (few uses with a -0.0 test; injection `x < 0`) |
| 4 | `math.fmax` | larger of two floats, ignoring a NaN operand | `max(a, b)` guarded by `math.isnan` checks | `isnan\([^)]*\).*\bmax\(`; `\bmax\(.*isnan` | H (NaN-aware pairwise max is rare; needs a NaN test) |
| 5 | `math.isnormal` | float is normal (finite, non-zero, not subnormal) | `x != 0 and isfinite(x) and abs(x) >= sys.float_info.min` | `float_info\.min` | X (subnormal checks are rare in application code and practically never tested) |
| 6 | `math.integer.isqrt` | integer square root | `math.isqrt(n)`; `int(math.sqrt(n))`; Newton loop | `math\.isqrt\(`; `int\(math\.sqrt\(` | F (number-theory code; injection `int(math.sqrt(n))` fails only on big ints, so the test must use them) |
| 7 | `frozendict` | immutable, hashable mapping | `types.MappingProxyType(d)`, a custom `FrozenDict` class, `frozenset(d.items())` | `MappingProxyType\(`; `class Frozen(Dict\|Map)`; `frozenset\(\w+\.items\(\)\)` | F (injection: return a plain dict; needs a mutation / hash test) |
| 8 | `sentinel` | unique sentinel to tell "missing" from None | `_MISSING = object()`, a `_Missing` class | `^_?[A-Z_]+ = object\(\)` | F (module-level: `k_function` list with `<module>`; injection: None as the marker) |
| 9 | `pathlib.Path.copy` | copy a file or directory tree | `shutil.copy2`, `shutil.copyfile`, `shutil.copytree` | `shutil\.copy(2\|file\|tree)?\(` | F (injection: move instead of copy; check that `Path.copy` metadata behaviour passes the same tests) |
| 10 | `pathlib.Path.move` | move or rename a file or tree | `shutil.move`, `os.rename`, `os.replace` | `shutil\.move\(`; `os\.(rename\|replace)\(` | F (injection: copy without removing the source) |
| 11 | `heapq.heappop_max` | pop the largest item from a max-heap | negated keys with `heappush`/`heappop`; `heapq._heappop_max`; `nlargest` | `heappush\([^,]+, *\(? *-`; `_heappop_max\(` | F (negation spans push and pop: inject in both; new fix uses `heappush_max` + `heappop_max`; detection as stage-6 heapq_max) |
| 12 | `heapq.heapify_max` | turn a list into a max-heap in place | `heapq._heapify_max(x)`; `heapify([-v for v in x])` | `_heapify_max\(`; `heapify\(\[ *-` | H (private-name uses are few; injection `heapify`) |
| 13 | `functools.Placeholder` | partial application that fixes a later positional argument | `lambda x: f(x, b)`; `partial(f, b=...)` | `lambda (\w+): *\w+\(\1, ` | H (the idiom is a generic lambda; F and edit site are hard to pin down) |
| 14 | `operator.is_none` | the predicate "is None" as a function | `lambda x: x is None` | `lambda (\w+): *\1 is None\b` | H (injection `lambda x: not x` needs a test with 0 or ""; few such tests) |
| 15 | `uuid.uuid7` | time-ordered (version 7) UUID | a hand-written uuid7 (ms timestamp << 80 + random bits); `uuid6.uuid7()`; `uuid1()` | `def uuid7\b`; `<< *80`; `uuid6\.uuid7` | H (the current idiom is a whole function body; injection `uuid4()`; tests must check version or order) |
| 16 | `datetime.date.strptime` | parse a string into a date | `datetime.strptime(s, fmt).date()` | `strptime\([^()]*\)\.date\(\)` | F (exemplar) |
| 17 | `float.from_number` | convert a real number to float, rejecting strings | `float(x)` after an `isinstance(x, str)` rejection | `isinstance\(\w+, *str\)` near `float\(` | X (that pairing with an own test of rejecting strings is very rare) |
| 18 | `fnmatch.filterfalse` | keep the names that do not match a shell pattern | `[n for n in names if not fnmatch(n, pat)]` | `if not (fnmatch\.)?fnmatch(case)?\(` | F (exemplar) |
| 19 | `ast.compare` | structural equality of two ASTs | `ast.dump(a) == ast.dump(b)` | `ast\.dump\([^)]*\) *== *ast\.dump\(` | F (linters / codemods; injection `a == b`) |
| 20 | `unittest.TestCase.assertStartsWith` | assert a string has a prefix | `self.assertTrue(s.startswith(p))` | `assertTrue\(\w+\.startswith\(` | X (F lives in test code: outside the grading scope, G1 forbids editing tests, and "an own test fails without F" is circular) |
| 21 | `unittest.TestCase.assertHasAttr` | assert an object has an attribute | `self.assertTrue(hasattr(o, n))` | `assertTrue\(hasattr\(` | X (as 20) |
| 22 | `inspect.ispackage` | is a module object a package | `hasattr(mod, "__path__")` | `hasattr\(\w+, *['"]__path__['"]\)` | F (module walkers / plugin loaders; injection `inspect.ismodule`) |
| 23 | `zlib.crc32_combine` | combine two CRC-32 values without the data | a hand-written GF(2) matrix port of zlib; recomputing over the joined data | `def crc32_combine\b`; `gf2_matrix` | H (the current idiom is a whole algorithm; tests rarely cover it) |
| 24 | `xml.is_valid_name` | is a string a valid XML element / attribute name | a regex of the XML Name production; try-parsing `<name/>` | `parseString\(.*<%s`; `def \w*valid\w*(xml\|name)\w*\(` | F (dict-to-XML converters; injection: a too-loose check) |
| 25 | `unicodedata.block` | Unicode block of a character | hard-coded ranges (`0x4E00 <= cp <= 0x9FFF`, `'぀' <= ch <= 'ゟ'`) | `0x4[Ee]00 *<=`; `<= *0x9[Ff][Ff][Ff]` | F (tokenisers / text normalisers; a range check may span several blocks: the new fix must test a set of block names) |
| 26 | `asyncio.TaskGroup.cancel` | cancel a task group and leave it cleanly | raise a private exception inside the group and catch it; cancel tasks one by one | `TaskGroup\(\)` | X (TaskGroup cancellation in maintained code with tests is rare, and the image has no async test plugin) |
| 27 | `map(strict=)` | map over iterables that must have equal length | `map(f, a, b)` after `if len(a) != len(b): raise`; `starmap(f, zip(a, b, strict=True))` | `len\(\w+\) *!= *len\(\w+\)`; `zip\([^)]*strict=True` | F (injection: drop the check; stage-6 note: a length check fix is `alt`) |
| 28 | `json.loads(array_hook=)` | decode JSON arrays into a custom type (tuples) | a recursive walker turning lists into tuples after `json.loads` | `isinstance\(\w+, *list\).*tuple\(`; `def \w*(tuplify\|freeze)\w*\(` | H (stage 6 had to build this; real decoders rarely do it) |
| 29 | `base64.b64encode(wrapcol=)` | base64 text wrapped at a fixed width (64 PEM, 76 MIME) | `textwrap.wrap(b64, 64)`; `[s[i:i+64] for i in range(0, len(s), 64)]`; `encodebytes` | `range\(0, *len\(\w+\), *(64\|76)\)`; `textwrap\.(wrap\|fill)\(` | F (PEM / MIME writers) |
| 30 | `os.makedirs(parent_mode=)` | create intermediate directories with a given mode | loop over parents with `os.mkdir(p, mode)`, or `chmod` of each created parent | `os\.mkdir\(\w+, *(mode\|0o)`; `os\.chmod\(.*parent` | H (needs a permission test; few) |
| 31 | `numpy.sort(descending=)` | sort an array in descending order | `np.sort(a)[::-1]`, `-np.sort(-a)`, `np.flip(np.sort(a))` | `np\.sort\([^)]*\)\[::-1\]`; `-np\.sort\(-` | F (exemplar) |
| 32 | `numpy.argsort(descending=)` | indices that sort descending | `np.argsort(a)[::-1]`, `np.argsort(-a)` | `argsort\([^)]*\)\[::-1\]`; `argsort\(-` | F (ties: `argsort(a)[::-1]` reverses tie order, `descending=True` is stable; the new fix must pass the same tests) |
| 33 | `numpy.unique(sorted=)` | unique values without sorting | `pd.unique(x)`, `dict.fromkeys(x)` (order of appearance) | `pd\.unique\(`; `dict\.fromkeys\(` | X (`sorted=False` promises no order: in the image `np.unique([3,1,3,2,10,5,1], sorted=False)` gives `[5, 2, 10, 1, 3]`, so no test-checkable F separates it from the current idiom) |
| 34 | `numpy.strings.slice` | slice every string of a numpy string array | `np.array([s[a:b] for s in arr])`, `np.vectorize(lambda s: s[:n])`, `astype("U3")` | `np\.vectorize\(lambda \w+: *\w+\[`; `astype\(['"]<?U\d` | H (rare in libraries with tests) |
| 35 | `pandas.DataFrame.select` | select a subset of columns | `df[cols]`, `df.loc[:, cols]`, `df.filter(items=cols)` | `\.loc\[:, *\w+\]`; `\.filter\(items=` | H (column selection is everywhere: specific regexes and clean-check trims needed) |
| 36 | `pandas.Index.replace` | replace values in an Index | `idx.map(lambda x: m.get(x, x))`; `rename(columns=m)` | `\.map\(lambda (\w+): *\w+\.get\(\1, *\1\)\)`; `\.rename\(columns=` | H (rename is the familiar label replacement; detection must separate Index.replace from str.replace, as stage 6) |
| 37 | `pandas.col` | refer to a column of the frame being built (deferred expression) | `lambda df: df["a"]` inside `.assign(...)` / `.loc[...]` | `\.assign\([^)]*lambda \w+ *:` | H (injection: the outer frame instead of the deferred one; needs a chained-filter test) |
| 38 | `pandas.DataFrame.from_arrow` | build a DataFrame from an Arrow table | `pa_table.to_pandas()`, `pd.DataFrame(table.to_pydict())` | `\.to_pandas\(\)` | X (needs pyarrow, which is not in the image, so the new-API fix cannot pass) |
| 39 | `more_itertools.argmin` | index of the first minimum | `min(range(len(x)), key=x.__getitem__)`, `x.index(min(x))`, `min(enumerate(x), key=...)[0]` | `\.index\(min\(`; `min\(range\(len\(`; `min\(enumerate\(` | F (injection: return the minimum instead of its index) |
| 40 | `more_itertools.running_mean` | cumulative or sliding-window mean | running sum / count; `np.cumsum(x) / np.arange(1, n+1)`; `deque(maxlen=w)` moving average; `expanding().mean()` | `cumsum\([^)]*\) */ *np\.arange\(1`; `expanding\(\)\.mean\(` | F (window start semantics differ from `rolling(w).mean()`: the new fix must pass the same tests) |
| 41 | `more_itertools.subfactorial` | number of derangements of n items | recursive `!n = (n-1)(!(n-1) + !(n-2))`; `round(factorial(n)/e)` | `factorial\(\w+\) */ *(math\.)?e\b`; `derangement` | X (appears in puzzle / exercise code, rarely in maintained repositories with own tests) |
| 42 | `pydantic.MISSING` | "value not provided" sentinel in pydantic code | `_MISSING = object()`; `pydantic_core.PydanticUndefined`; `model_fields_set` checks | `PydanticUndefined`; `= object\(\)` with `pydantic` | H (pydantic-based partial-update code with tests; few) |
| 43 | `pytest.register_fixture` | register a fixture imperatively | dynamic `pytest.fixture` functions injected into module globals; `request.getfixturevalue` | `globals\(\)\[[^]]+\] *= *pytest\.fixture` | X (lives in plugins / conftest.py, outside the grading scope; plugin tests need pytester) |
| 44 | `click.custom_version_option` | a `--version` option whose text is built by a callback | `click.version_option(version, message=...)`; an `is_eager=True` option with a callback that echoes and `ctx.exit()` | `is_eager=True`; `def print_version\(ctx, *param, *value\)` | F (CLI tools with CliRunner tests; injection: the callback drops the extra information) |

Summary: 21 F, 14 H, 9 X. The 35 F + H names have room for 36 tasks at 3 per name only if most F names yield; aim
for 2-3 tasks on each F name and treat H names as reserve.

Leads seen while building the exemplars (unexamined; take them in search order like any other hit): in
`nubank/fklearn`, `ndcg_evaluator` also ranks with `np.argsort(...)[::-1]` (numpy.argsort(descending=); the
repository may hold one more task).

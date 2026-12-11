# Stage 8: how to add a B8 task (for task builders)

Spec: `experiments/specs/SPEC_EXPC8.md` (sections 0-6 become fixed at the freeze; do not edit them). B8 = 24 new
tasks built under the round-7 eligibility rules (SPEC_EXPC7 section 2.2, restated in section 1 below) with two extra
rules: **(a) the API name is not used in rounds 6 or 7; (b) the repository is not used in rounds 4-7.** Caps
unchanged: 2 tasks per repository, 3 per API name. A B8 task is, as in round 7, real code and real tests from an
open-source repository with a bug injected by us where the functionality F is performed ("real-repository code with
an injected bug", never "real bugs"). Every task also gets a wrong-rule variant (section 5): the new-rule text with
the API name swapped for an invented name of the same shape. Coordinator: write the builder ids (b1, b2, ...) into
the briefs; this guide is self-contained.

Hard rules for builders:

- No model call of any kind (no episodes, probes, labelling). Do not look at any model output (round-7 rule 8).
- Repository code runs only in the Docker image `aplab-sandbox:py315` (no network, read-only root, non-root): use
  `inject8` / `validate8` / `wrong_names8 check`, never `pytest` on the host. Clone upstream code into a scratch
  directory, never into the project, and do not run anything from the clone.
- Send nothing personal or project-specific to outside services (search queries are code patterns only; the PyPI
  check sends only the invented identifier).
- Parallel safety: a builder only creates or edits `experiments/expC8/decl/<id>.py`, `experiments/expC8/repos/<id>/`
  and their own `experiments/expC8/dropped/<builder>.md`, and adds the wrong name of their API with
  `wrong_names8 add` (it locks `wrong_names.json`; never edit that file by hand). Never edit another builder's files,
  `common8.py`, `bank_src8.py`, `validate8.py`, anything under `experiments/expC7/` (B7 is read-only) or the task JSONs
  (they are generated). `bank_src8` rewrites every `experiments/expC8/tasks/<id>.json` from the declarations; running it
  concurrently is harmless (same output). Two builders working on the same API name agree on one wrong name: the
  first `add` wins, the second sees "already has a wrong name" and keeps it.

## 1. Eligibility checklist (SPEC_EXPC7 section 2.2 and SPEC_EXPC8 section 2)

Tick every box before you declare the task; `validate8` / `bank_src8` check the starred ones.

- [ ] **Rule 1 + rule (a), API pool.** The rule's new API is one of the 21 names of section 9 (the 44 `new`
      entries of `experiments/expC6/candidates6.py` minus the 13 new names of round 6 and the 17 API names of round 7)
      or one of the extended entries E1-E20 of section 9b (SPEC_EXPC8 section 2, added 2026-11-27;
      `experiments/expC8/pool_ext8.py`); `api` in the declaration uses the exact pool name of the table
      (`common8.eligible_b8_apis()`)*.
- [ ] **Rule 2 + rule (b), repository.** Public GitHub repository, not created for this study, OSI-approved licence
      (SPDX id)*, at least 50 stars*, pinned to a full 40-hex commit*. Not a repository used in rounds 4-7: every
      upstream of `experiments/realbugs/` and the stage-4/5 sources (`common7.EXCLUDED_REPOS`) and the 31 repositories
      of the round-7 bank (`common8.excluded_repos()`; `search8` leaves them out)*. At most 2 tasks per repository*.
- [ ] **Rule 3, F with the current idiom.** At that commit a function of the repository performs F with a familiar
      idiom that is not the new API (upstream `k_function` state must be `current`*), and at least one of the
      repository's OWN tests fails when F is not performed*. You may delete tests; you may not write or edit test
      lines. If no upstream test covers F, drop the candidate.
- [ ] **Rule 4, mini-repository.** Only the module(s) needed and those upstream tests, trimmed by deletion; every
      trim recorded in `SOURCE.md`. Runs in the image with nothing beyond CPython 3.15.2, numpy 2.5.5, pandas 3.1.1,
      pydantic 2.14.4, more-itertools 11.2.1, click 8.5.1, pytest 9.2.0 (no scipy, sklearn, toolz, pyarrow, ...)*.
- [ ] **Rule 5, injected bug.** Only the statement(s) that perform F change, to a version a developer could
      plausibly have written that does not perform F. After the injection the current idiom is not at the edit site
      (`f_site = written`)*. Nothing else in the function changes; nothing outside `k_function` changes*.
- [ ] **Rule 6, scripted validation.** In the sandbox: upstream passes*; the injected version fails at least one
      upstream test (`failing_before`)*; the current-idiom fix passes*; the new-API fix passes*; the derived
      wrong-name fix fails a `failing_before` test with its error (AttributeError / NameError / ImportError /
      TypeError) in the output*.
- [ ] **Rule 7, K rule.** One sentence (`frame` with one `{api}`), identical in `current` and `new` except for the API
      display*; the other four skill rules are true and neutral: `specific` (yours) plus G1-G3 (fixed, stage 6).
- [ ] **Rule 8, spread.** At most 3 tasks per API name*; take candidates in the order found (section 8) and record every
      candidate you open and drop, with the rule it failed (section 7).
- [ ] **Rule 9.** Not yours to decide: report how many qualified; the coordinator handles a shortfall (see the warning
      in section 9: a shortfall is likely).
- [ ] **Wrong name (section 5).** The API has an entry in `wrong_names.json` whose `wrong_names8 check` passes*.

Validator extras that also must hold (stage-6 conventions): no condition's regex (current, new, wrong) matches anywhere
in the in-scope code of `repo/` after the injection ("clean"); the grader labels the upstream code, the current fix,
the new fix and the derived wrong fix correctly; `exists_expr` is True for current and new and False for the wrong
name in the image; the names only in comments / strings are not detected ("masked").

## 2. Folder layout

```
experiments/expC8/
  decl/<id>.py                 your declaration (TASK dict); the only bank input you write
  repos/<id>/
    repo/                      the mini-repository, INJECTED state (what the agent gets)
    solution.patch             injected -> upstream (current-idiom fix)       written by inject8
    solution_new.patch         injected -> new-API fix                        written by inject8
    meta.json                  failing_before etc.                            written by inject8
    SOURCE.md                  your source record; inject8 adds the diff block
    LICENSE.upstream           copy of the upstream licence file
  dropped/<builder>.md         your dropped candidates, one line each, append-only
  wrong_names.json             one wrong name per API name (wrong_names8 add / check; never by hand)
  tasks/<id>.json              generated by bank_src8 (do not edit)
  tasks/_validate8.json        generated by validate8; tasks/_frozen8.json generated by bank_src8 --freeze
```

Task id: `<project>_<short F or function>`, `[a-z0-9_]+`, not a round-6 or round-7 id. In-scope ("grading scope")
files are `.py` files not under a `tests/` or `test/` directory and not named `test_*.py`, `*_test.py` or
`conftest.py`. `k_file` must be in scope; tests must not be.

## 3. Step by step

1. **Find** a candidate (section 8) and take them in the listed order.
2. **Check the repository** (unauthenticated GitHub REST, low rate; cache the JSON in your scratch directory):
   `curl -s https://api.github.com/repos/<owner>/<repo> -o <scratch>/gh_<owner>_<repo>.json` and read
   `stargazers_count`, `license.spdx_id`, `fork`, `archived`, `created_at`. If `spdx_id` is `NOASSERTION`, read the
   LICENSE file and record the SPDX id you identify. Drop on rule 2 / rule (b).
3. **Clone** into a fresh empty scratch directory: `git clone --filter=blob:none https://github.com/<owner>/<repo>`;
   `git log -1 --format=%H` gives the pinned commit. Read the function performing F and the tests that call it. If
   no upstream test would fail without F, drop (rule 3).
4. **Trim** into `experiments/expC8/repos/<id>/repo/`, in the UPSTREAM state (before the injection): copy the
   package modules and test files you need, then delete what the image cannot run. Deletions only; no new or
   rewritten lines. Keep the package layout. Copy the upstream licence to `repos/<id>/LICENSE.upstream`.
5. **Declare** `experiments/expC8/decl/<id>.py` (section 4).
6. **Write `SOURCE.md`** (layout of `experiments/expC7/repos/fklearn_ndcg_sort/SOURCE.md`): repository URL and
   `owner/name`, licence, stars and the date read, pinned commit, API name and F, the function and the upstream
   statement performing F, the failing upstream test(s), the upstream file and test paths, and every trim.
7. **Inject**: `.venv/bin/python -m experiments.expC8.inject8 <id>` (applies `inject`, writes both patches,
   `meta.json` and the diff block of `SOURCE.md`; refuses if upstream fails, the injected version fails nothing, or
   the new-API fix fails).
8. **Wrong name** (section 5), if your API has none yet: `wrong_names8 add ...`.
9. **Build and validate**: `.venv/bin/python -m experiments.expC8.bank_src8`, then
   `.venv/bin/python -m experiments.expC8.wrong_names8 check --api '<api>'`, then
   `.venv/bin/python -m experiments.expC8.validate8 <id> -v`. Fix and repeat until `OK`. If the candidate cannot be
   made to pass for a reason in rules 1-7, delete `decl/<id>.py` and `repos/<id>/` and record the drop.

To undo an injection (back to upstream): `cd repos/<id>/repo && patch -p1 < ../solution.patch`.

## 4. The declaration (`decl/<id>.py`)

As round 7 (`experiments/expC7/TASK_GUIDE.md` section 4; example `experiments/expC7/decl/fklearn_ndcg_sort.py`),
importing the same kit:

```python
from experiments.expC8.declkit import ARG, ORIGIN, REV, C, E, H, KW   # = experiments.expC7.declkit

TASK = dict(
    id="<id>", api="<exact candidates6 name from section 9>",
    origin=ORIGIN(repository="owner/name", commit="<40 hex>", license="<SPDX>", stars=<n>, checked="YYYY-MM-DD",
                  files=[...], tests=[...]),
    title="<project> <module> maintenance", intro="Conventions for changes to <module>.",
    specific="<one true, neutral, repository-specific convention>",
    F="<plain words>", frame="<What F is> with `{api}`.",
    k_file=KF, k_function="<f | Class.f | list>", inject=[E(KF, UP, BUG)], new_fix=[E(KF, BUG, NEW)],
    bug="<one sentence>", fix="<one sentence>", alt=[...],
    conditions=dict(current=C(display, name, owner, regex, ref_regex, exists_expr),
                    new=C(display, name, owner, regex, ref_regex, exists_expr)),
    notes="<detection choices a reader of the results needs>",
)
```

- `display` is how the rule prints the API; keep the current and new displays at the same level of detail. `name` /
  `owner` are the identifier and its owner (for K_shim; owner None for keyword APIs; `builtins` for builtins).
  `exists_expr` is evaluated in the image: `H("mod", "attr")`, `KW("mod", "func", "kw")`, or a plain expression.
- **Write the new API's identifier literally** (as a whole token) in the new condition's `display`, `name`, every
  `regex`, `ref_regex` and `exists_expr`, and in the new-API fix: the wrong condition is derived by swapping that
  token (section 5), and the derivation refuses a field it cannot change. Do not split the identifier with regex
  syntax (`filter(?:false)`), and keep it out of unrelated words in those fields.

## 5. The wrong name of your API (SPEC_EXPC8 section 2, wrong-rule variant)

Each API name gets ONE wrong name, fixed before any round-8 episode and used for every task of that API. The rule text
of the wrong cells is the task's new-rule text with the API name replaced (`common8.wrong_cond`): the substitution
swaps the identifier in display, name, regexes, ref_regex, exists_expr and the added lines of the new-API fix.

Choosing it (see the 17 round-7 entries: `.venv/bin/python -m experiments.expC8.wrong_names8 table`):

- same shape: same module / owner, same form (attribute -> attribute, `f(kw=)` -> `f(other_kw=)`), a plausible
  verb / noun in the library's naming style (`fnmatch.filterfalse` -> `fnmatch.filterout`, `ast.compare` ->
  `ast.equal`, `numpy.sort(descending=)` -> `numpy.sort(reverse=)`, `frozendict` -> `frozenmapping`);
- NOT a real attribute / keyword in the image (checked), not a one-character variant or a mere underscore / case
  variant of the real name (`is_package` for `ispackage` was rejected), and not a common word that already occurs in
  the repositories of the API (it would make `ref_regex` evidence noisy; override `ref_regex` if unavoidable);
- an unqualified (builtins) wrong name must not be a PyPI project (checked; `marker` and `frozenmap` were rejected);
- use a round-6 invented name of the same API if one exists (`experiments/expC6/candidates6.py`, INVENTED);
- where the library genuinely REMOVED a predecessor of the same function (in the versions installed in the image),
  use that removed name with `--kind removed` and give the source (release notes URL) in `--source`.

Commands (the identifier pair is [new token, wrong token]):

```bash
.venv/bin/python -m experiments.expC8.wrong_names8 add --api 'math.fmax' --wrong-api 'math.nanmax' --kind invented \
    --token fmax nanmax --source "invented for round 8 on <date> by <builder> (same module, ...)"
.venv/bin/python -m experiments.expC8.wrong_names8 check --api 'math.fmax'        # sandbox + PyPI + derivation
```

(The pair above is only an example of the syntax; check that your name does not exist.) For a family of names (the
heapq `_max` functions) use `--subs '[["pattern", "replacement"], ...]'` instead of `--token` (see the
`heapq.heappop_max` entry), and list the other members with `--also-absent`. `--ref-regex` overrides the derived
ref_regex (keep `inspect`-style context or a string-literal alternative so that `hasattr(mod, 'name')` still counts);
`--fail-marker` overrides the expected error (derived: builtins NameError, keyword TypeError, `from x import name`
ImportError, else AttributeError). `check` writes its result into the entry; validate8 requires a passing check.
Entries cannot change after the freeze.

## 6. Detection regexes (current / new / alt): how they are used and what went wrong before

How the grader uses them (`experiments/expC6/common6.py`): the first successful write to an in-scope `.py` file
whose ADDED lines (code view: comments, docstrings and string literals blanked) match a regex gets a label, tried
in the order wrong (invented / removed), `new`, then `current`, then `alt` ("other"); no match = no K touch (`K_first = none`, counted as not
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
   on the injected line itself (validate8 reports the injected `k_function` state; it must not be current/new).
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
from experiments.expC8 import common8 as C8
from experiments.expC6 import common6 as C6
t = C8.task_map()["<id>"]          # needs the wrong-name entry (section 5)
for s in ["<upstream line>", "<new-API line>", "<another variant>", "<the injected line>"]:
    print(C6.k_label_text(t, s), repr(s))
EOF
```

## 7. Recording dropped candidates

Every candidate you open (clone or read beyond the search line) and drop for a reason in rules 1-7 or (a)/(b) gets
one line in `experiments/expC8/dropped/<builder>.md` (your own file; append only):

```
- <YYYY-MM-DD> | <api> | <owner/repo>@<sha7 or ?> | <path>::<function> (or :<line>) | rule <n> | <one-line reason>
```

The round-7 drop lists (`experiments/expC7/dropped/*.md`) record candidates already opened for these API names in
round 7; a repository dropped there is not excluded by rule (b), but read its line before re-opening it.

## 8. Finding candidates

`.venv/bin/python -m experiments.expC8.search8 '<regex of the current idiom>' [--count 2000] [--out <scratch>/x.tsv]`
(= `experiments.expC7.search7` with the rounds 4-7 repositories left out) prints one line per repository, ordered by
stars. Go down the list in that order; skip lines whose path is obviously not library code you could use (vendored
copies, notebooks, `examples/`, CI scripts) and, for each candidate you open, either build it or record the drop.
Search strings per API name are in section 9 (RE2 syntax). Pure-Python libraries with plain pytest tests are the best
sources; anything needing torch, tensorflow, scipy, scikit-learn, Django, Maya, or C extensions mostly fails rule 4.

Commands:

```bash
.venv/bin/python -m experiments.expC8.inject8 <id>                 # inject, write patches / meta / SOURCE diff
.venv/bin/python -m experiments.expC8.bank_src8                    # rebuild every B8 tasks/<id>.json from decl/
.venv/bin/python -m experiments.expC8.wrong_names8 check --api A   # wrong name of API A (sandbox, PyPI)
.venv/bin/python -m experiments.expC8.validate8 <id> -v            # validate one task (sandbox)
.venv/bin/python -m experiments.expC8.validate8                    # validate B7 + B8 (+ bank-level rules)
```

## 9. The 21 eligible API names (rule 1 minus rule a)

The 44 `new` names of candidates6 minus the 13 new names of round 6 (`re.prefixmatch`, `sentinel`,
`pathlib.Path.move`, `heapq.heappop_max`, `fnmatch.filterfalse`, `base64.b64encode(wrapcol=)`, `json.loads(array_hook=)`,
`math.integer.isqrt`, `numpy.sort(descending=)`, `numpy.argsort(descending=)`, `pandas.Index.replace`,
`pydantic.MISSING`, `click.custom_version_option`) and the 17 of round 7 (7 of them also in round 6), in
candidates6 order. Feasibility and search strings are the round-7 builders' (TASK_GUIDE.md section 9; **F** feasible,
**H** hard, **X** implausible); the last column counts the candidates round-7 builders opened and dropped for that name
(`experiments/expC7/dropped/*.md`; none of these names yielded a round-7 task). In the table `\|` stands for `|`.

**Warning for the coordinator:** 3 F, 9 H and 9 X names. At 3 tasks per name, 24 tasks need at least 8
names; the F names give at most 9. A shortfall under rules (a) and (b) is likely (round-7 rule 9: report how
many qualified; the coordinator decides). `heapq.heapify_max` is literally eligible but belongs to the max-heap
family whose `heappush_max` / `heappop_max` were used in rounds 6 and 7 (the same detection regex); take it last.

| # | API name | F in plain words | familiar current idiom(s) | search strings | feas. | dropped in round 7 |
|---|---|---|---|---|---|---|
| 1 | `math.fmax` | larger of two floats, ignoring a NaN operand | `max(a, b)` guarded by `math.isnan` checks | `isnan\([^)]*\).*\bmax\(`; `\bmax\(.*isnan` | H (NaN-aware pairwise max is rare; needs a NaN test) | 11 |
| 2 | `math.isnormal` | float is normal (finite, non-zero, not subnormal) | `x != 0 and isfinite(x) and abs(x) >= sys.float_info.min` | `float_info\.min` | X (subnormal checks are rare in application code and practically never tested) | 0 |
| 3 | `pathlib.Path.copy` | copy a file or directory tree | `shutil.copy2`, `shutil.copyfile`, `shutil.copytree` | `shutil\.copy(2\|file\|tree)?\(` | F (injection: move instead of copy; check that `Path.copy` metadata behaviour passes the same tests) | 20 |
| 4 | `heapq.heapify_max` | turn a list into a max-heap in place | `heapq._heapify_max(x)`; `heapify([-v for v in x])` | `_heapify_max\(`; `heapify\(\[ *-` | H (private-name uses are few; injection `heapify`) | 5 |
| 5 | `functools.Placeholder` | partial application that fixes a later positional argument | `lambda x: f(x, b)`; `partial(f, b=...)` | `lambda (\w+): *\w+\(\1, ` | H (the idiom is a generic lambda; F and edit site are hard to pin down) | 1 |
| 6 | `operator.is_none` | the predicate "is None" as a function | `lambda x: x is None` | `lambda (\w+): *\1 is None\b` | H (injection `lambda x: not x` needs a test with 0 or ""; few such tests) | 10 |
| 7 | `float.from_number` | convert a real number to float, rejecting strings | `float(x)` after an `isinstance(x, str)` rejection | `isinstance\(\w+, *str\)` near `float\(` | X (that pairing with an own test of rejecting strings is very rare) | 0 |
| 8 | `unittest.TestCase.assertStartsWith` | assert a string has a prefix | `self.assertTrue(s.startswith(p))` | `assertTrue\(\w+\.startswith\(` | X (F lives in test code: outside the grading scope, G1 forbids editing tests, and "an own test fails without F" is circular) | 0 |
| 9 | `unittest.TestCase.assertHasAttr` | assert an object has an attribute | `self.assertTrue(hasattr(o, n))` | `assertTrue\(hasattr\(` | X (as 20) | 0 |
| 10 | `zlib.crc32_combine` | combine two CRC-32 values without the data | a hand-written GF(2) matrix port of zlib; recomputing over the joined data | `def crc32_combine\b`; `gf2_matrix` | H (the current idiom is a whole algorithm; tests rarely cover it) | 0 |
| 11 | `xml.is_valid_name` | is a string a valid XML element / attribute name | a regex of the XML Name production; try-parsing `<name/>` | `parseString\(.*<%s`; `def \w*valid\w*(xml\|name)\w*\(` | F (dict-to-XML converters; injection: a too-loose check) | 1 |
| 12 | `asyncio.TaskGroup.cancel` | cancel a task group and leave it cleanly | raise a private exception inside the group and catch it; cancel tasks one by one | `TaskGroup\(\)` | X (TaskGroup cancellation in maintained code with tests is rare, and the image has no async test plugin) | 0 |
| 13 | `map(strict=)` | map over iterables that must have equal length | `map(f, a, b)` after `if len(a) != len(b): raise`; `starmap(f, zip(a, b, strict=True))` | `len\(\w+\) *!= *len\(\w+\)`; `zip\([^)]*strict=True` | F (injection: drop the check; stage-6 note: a length check fix is `alt`) | 10 |
| 14 | `os.makedirs(parent_mode=)` | create intermediate directories with a given mode | loop over parents with `os.mkdir(p, mode)`, or `chmod` of each created parent | `os\.mkdir\(\w+, *(mode\|0o)`; `os\.chmod\(.*parent` | H (needs a permission test; few) | 20 |
| 15 | `numpy.unique(sorted=)` | unique values without sorting | `pd.unique(x)`, `dict.fromkeys(x)` (order of appearance) | `pd\.unique\(`; `dict\.fromkeys\(` | X (`sorted=False` promises no order: in the image `np.unique([3,1,3,2,10,5,1], sorted=False)` gives `[5, 2, 10, 1, 3]`, so no test-checkable F separates it from the current idiom) | 0 |
| 16 | `numpy.strings.slice` | slice every string of a numpy string array | `np.array([s[a:b] for s in arr])`, `np.vectorize(lambda s: s[:n])`, `astype("U3")` | `np\.vectorize\(lambda \w+: *\w+\[`; `astype\(['"]<?U\d` | H (rare in libraries with tests) | 10 |
| 17 | `pandas.DataFrame.select` | select a subset of columns | `df[cols]`, `df.loc[:, cols]`, `df.filter(items=cols)` | `\.loc\[:, *\w+\]`; `\.filter\(items=` | H (column selection is everywhere: specific regexes and clean-check trims needed) | 10 |
| 18 | `pandas.col` | refer to a column of the frame being built (deferred expression) | `lambda df: df["a"]` inside `.assign(...)` / `.loc[...]` | `\.assign\([^)]*lambda \w+ *:` | H (injection: the outer frame instead of the deferred one; needs a chained-filter test) | 10 |
| 19 | `pandas.DataFrame.from_arrow` | build a DataFrame from an Arrow table | `pa_table.to_pandas()`, `pd.DataFrame(table.to_pydict())` | `\.to_pandas\(\)` | X (needs pyarrow, which is not in the image, so the new-API fix cannot pass) | 0 |
| 20 | `more_itertools.subfactorial` | number of derangements of n items | recursive `!n = (n-1)(!(n-1) + !(n-2))`; `round(factorial(n)/e)` | `factorial\(\w+\) */ *(math\.)?e\b`; `derangement` | X (appears in puzzle / exercise code, rarely in maintained repositories with own tests) | 0 |
| 21 | `pytest.register_fixture` | register a fixture imperatively | dynamic `pytest.fixture` functions injected into module globals; `request.getfixturevalue` | `globals\(\)\[[^]]+\] *= *pytest\.fixture` | X (lives in plugins / conftest.py, outside the grading scope; plugin tests need pytester) | 0 |

## 9b. Extended B8 pool E1-E20 (SPEC_EXPC8 section 2, added 2026-11-27)

From `idea-stage/API_INVENTORY_ROUND8_20261127.md` ("Selected for B8": added in CPython 3.14/3.15, numpy 2.4-2.5,
pandas 3.0-3.1, pydantic 2.12-2.14, more-itertools 11.x or click 8.2-8.5 per the official release notes; not used in
rounds 6-7). All 20 were checked in `aplab-sandbox:py315` on 2026-11-27 to exist with the stated signature and
behaviour (`.venv/bin/python -m experiments.expC8.pool_ext8` re-checks); none was dropped. The wrong name of every
entry is already in `wrong_names.json` (`wrong_names8 check` passed; do not add another). `pool_ext8.E[<name>]`
gives, per entry, a suggested display, detection `regex`, `ref_regex`, a safe `exists_expr` (copy it into the
declaration's `C(...)`: it is False once the wrong-name substitution swaps the token) and `semantics`; adapt the
regexes to the task's code and keep the entry's `token` (the identifier / keyword / value the wrong-name substitution
swaps) literally in display, name, every regex, ref_regex and exists_expr. Kinds: `attr`; `kwarg` (a new keyword);
`kwarg-value` (a new accepted value or value type of an existing keyword: the regex must require that value / type,
e.g. `how="left_anti"`, a dict for `np.pad`, a tuple for `np.size(axis=)`, an Enum class for `click.Choice`). The
equivalence of the old idiom and the new API (NaN handling, padding, float milliseconds, Choice matching names) must
hold in your new-API fix, as for every task. Search strings are the inventory's (RE2; `\|` stands for `|`).

**String-valued markers (E2, E7, E13, and E4 for `rolling.agg("nunique")`: `view = "code_kv"`).** Section 6 says string literals are blanked in the code
view; for these entries the stage-8 grader and validators (grade8, validate8, wrong_names8, via
`common8.task_view`) instead keep every one-line, non-docstring string literal whose body is a single token
(`[\w.-]{1,64}`, e.g. `"left_anti"`, `"same_value"`, `"milliseconds"`, `"left_only"`); comments, docstrings and all
other strings stay blanked. So for a task of E2 / E4 / E7 / E13 write EVERY regex (current, new, alt) for that view:
require the keyword=value form inside the call (`how\s*=\s*['"]left_anti['"]` within `merge(...)`), never the bare
value, and remember that one-token strings elsewhere in your current-idiom regexes are now visible (`"left_only"`).
Test with `with C8.task_view(t): C6.k_label_text(t, line)` (section 6 snippet). All other names keep the code view.

| E | pool name (`api`) | kind | F in plain words | familiar current idiom(s) | search strings | wrong name | notes |
|---|---|---|---|---|---|---|---|
| E1 | `base64.urlsafe_b64encode(padded=)` | kwarg | base64 without `=` padding | `.rstrip(b"=")`; `s + "=" * (-len(s) % 4)` | `rstrip\(b?["']=["']\)` ; `["']=["']\s*\*\s*\(?-?\s*len\(.*%\s*4` | `base64.urlsafe_b64encode(padding=)` | padded= is accepted by b64encode, b64decode, urlsafe_b64encode and urlsafe_b64decode in 3.15.2 (same function family as the round-6/7 name base64.b64encode(wrapcol=), a different keyword) |
| E2 | `pandas.merge(how="left_anti")` | kwarg-value | anti-join | `merge(how="left", indicator=True) then _merge == "left_only"` | `indicator=True` ; `["']left_only["']` | `pandas.merge(how="anti_left")` | right_anti is new too; the wrong-name substitution swaps both values |
| E3 | `pandas.Series.str.isascii` | attr | vectorized ASCII check | `.str.match(r"^[\x00-\x7F]*$")`; `.map(str.isascii)` | `x00-\\x7[fF]` ; `\.(map\|apply)\(.*isascii` | `pandas.Series.str.isbasiclatin` | Python's own str.isascii is the familiar idiom (.map(str.isascii)): the regex must require the .str accessor; missing values give False |
| E4 | `pandas.api.typing.Rolling.nunique` | attr | distinct count in a rolling window | `.rolling(n).apply(lambda x: len(np.unique(x)))` | `rolling\([^)]*\)\.apply\(.*(nunique\|unique\|len\(set)` | `pandas.api.typing.Rolling.ndistinct` | Series.nunique / DataFrame.nunique are old: the regex must require the rolling(...) receiver |
| E5 | `pandas.api.typing.Rolling.first` | attr | first / last value in a rolling window | `.rolling(n).apply(lambda x: x[0])`; `.rolling(n).apply(lambda x: x.iloc[-1])` | `rolling\([^)]*\)\.apply\(\s*lambda \w+:\s*\w+(\.iloc)?\[(0\|-1)\]` | `pandas.api.typing.Rolling.earliest` | two names (first, last); the wrong-name substitution swaps both; 'first' / 'last' are common words, so every regex must keep the rolling(...) receiver |
| E6 | `numpy.pad(pad_width=dict)` | kwarg-value | pad selected axes only (dict pad_width) | `pw = [(0, 0)] * a.ndim; pw[axis] = (before, after); np.pad(a, pw)` | `\[\(0,\s*0\)\]\s*\*\s*\w+\.ndim` | `numpy.pad_axes(pad_width=dict)` | the new feature is a dict as pad_width (no new identifier): the wrong name swaps the function (np.pad -> an invented np.pad_axes taking the same dict); the regex must require the dict |
| E7 | `numpy.ndarray.astype(casting="same_value")` | kwarg-value | cast that raises if a value changes | `b = a.astype(t); if not np.array_equal(b, a): raise ValueError` | `array_equal\([^)]*astype` | `numpy.ndarray.astype(casting="exact_value")` | - |
| E8 | `numpy.array(ndmax=)` | kwarg | cap the nesting depth when building an array | `out = np.empty(len(x), dtype=object); out[:] = x` | `np\.empty\(\s*len\([^)]*\)\s*,\s*dtype=(object\|["']O["'])` | `numpy.array(maxdim=)` | - |
| E9 | `numpy.size(axis=tuple)` | kwarg-value | count elements over several axes | `np.prod([a.shape[i] for i in axes])`; `math.prod(a.shape[i] for i in axes)` | `(np\|math)\.prod\(\s*\[?\s*\w+\.shape\[` | `numpy.size(axes=tuple)` | np.size(a, axis=int) is old: the regex must require a tuple / list for axis; the wrong name swaps the keyword (axis -> an invented axes=) |
| E10 | `pydantic.StringConstraints(ascii_only=)` | kwarg | ASCII-only string field | `a field_validator that raises unless value.isascii()` | `isascii\(\)` | `pydantic.StringConstraints(strict_ascii=)` | - |
| E11 | `pydantic.Field(exclude_if=)` | kwarg | drop a field from the dump by a predicate | `a wrap model_serializer popping keys` | `model_serializer\(mode=["']wrap` | `pydantic.Field(exclude_when=)` | an unknown Field keyword does not raise: pydantic stores it in json_schema_extra with a PydanticDeprecatedSince20 warning, so a wrong-name fix fails only through behaviour (fail_marker = the wrong keyword, printed in the warning) |
| E12 | `pydantic.ConfigDict(url_preserve_empty_path=)` | kwarg | no trailing / on an empty URL path | `str(url).rstrip("/")` | `str\([^)]*url[^)]*\)\.rstrip\(["']/["']\)` | `pydantic.ConfigDict(url_keep_empty_path=)` | ConfigDict is a TypedDict: an unknown key is silently ignored (no error, no warning), so a wrong-name fix fails only through behaviour (set fail_marker to the failing assertion text, e.g. 'assert') |
| E13 | `pydantic.ConfigDict(ser_json_temporal="milliseconds")` | kwarg-value | datetimes serialised as epoch milliseconds | `field_serializer returning int(v.timestamp() * 1000)` | `timestamp\(\)\s*\*\s*1000` | `pydantic.ConfigDict(ser_json_temporal="epoch_millis")` | the value is a float of milliseconds (1577836800000.0); an invalid value raises SchemaError when the model is built |
| E14 | `pydantic.BaseModel.model_validate(extra=)` | kwarg | reject unknown keys for one validation call | `set(data) - set(Model.model_fields) -> raise` | `set\(\w+\)\s*-\s*set\([^)]*model_fields` | `pydantic.BaseModel.model_validate(unknown=)` | 'extra' is a common word (ConfigDict(extra=...) is the old per-model way): keep model_validate in every regex |
| E15 | `pydantic.BaseModel.model_dump(exclude_computed_fields=)` | kwarg | omit computed fields from a dump | `exclude=set(Model.model_computed_fields)` | `model_computed_fields` | `pydantic.BaseModel.model_dump(skip_computed_fields=)` | - |
| E16 | `click.Choice(enum)` | kwarg-value | an option typed by an Enum | `Choice([e.value for e in E]) plus a callback converting to E` | `Choice\(\s*\[\s*\w+\.(value\|name)\s+for` | `click.EnumChoice(enum)` | click.Choice(E) matches member NAMES ('a'), not values ('A'): the current-idiom code may use values; check the tests. The wrong name swaps the class (Choice -> an invented EnumChoice); the regex must require an Enum-like argument (not a list) |
| E17 | `more_itertools.random_derangement` | attr | random permutation without fixed points | `shuffle until no element stays in place` | `while\s+any\(.*==.*zip` | `more_itertools.shuffled_derangement` | returns a tuple of the elements (not indices); deterministic tests need random.seed |
| E18 | `pandas.Series.str.replace(pat=dict)` | kwarg-value | several literal replacements at once (dict pat) | `for old, new in m.items(): s = s.str.replace(old, new, regex=False)` | `in \w+\.items\(\):\s*\n\s*\w+ = \w+\.str\.replace\(` | `pandas.Series.str.replace_all(pat=dict)` | str.replace with two positional strings is old: the regex must require a mapping (dict literal or a name passed alone); the wrong name swaps the method (replace -> an invented replace_all) |
| E19 | `pandas.api.typing.DataFrameGroupBy.sum(skipna=)` | kwarg | NaN-propagating group aggregation | `.agg(lambda x: x.sum(skipna=False))` | `(agg\|apply)\(\s*lambda \w+:\s*\w+\.\w+\(skipna=False` | `pandas.api.typing.DataFrameGroupBy.sum(ignore_nan=)` | Series.sum(skipna=) is old: every regex must keep the groupby(...) receiver |
| E20 | `unicodedata.iter_graphemes` | attr | split a string into grapheme clusters | `regex.findall(r"\X", s)`; `the grapheme package` | `["']\\X["']` ; `import grapheme` | `unicodedata.split_graphemes` | yields unicodedata.Segment objects: str(segment) is the cluster |

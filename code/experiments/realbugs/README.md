# Real-bug tasks

52 small bug fixes from 23 real open-source Python projects, each turned into a standalone task repository. Candidate search and selection: `refine-logs/real_bugs/REAL_BUG_CANDIDATES.md`. Build instructions given to the builders: `BRIEF.md`.

## Layout

- `_src/<commit key>/`: upstream files downloaded unchanged from GitHub. `commit.patch` is the fix; `parent/` is the fix commit's parent (buggy) and `fix/` is the fix commit. Data only; never run.
- `tasks/<id>/repo/`: the buggy mini-repository an agent sees. It contains code from the parent version, kept byte-identical except for the recorded trims, plus the fix commit's regression test. It contains no provenance or license text, and comments in the regression tests that explain the bug are removed.
- `tasks/<id>/solution.patch`: the upstream fix for this bug only, applied with `patch -p1` inside `repo/`.
- `tasks/<id>/meta.json`: upstream, commit, date, license, the failing tests before the fix, and every change made to upstream code (`modifications`, `test_adapted`, `notes`).
- `tasks/<id>/SOURCE.md` and `LICENSE*`: provenance and the upstream license.

Some commits fix several bugs at once (boltons 2026-10-25). Each such fix is its own task; `repo/` is the parent version, so the sibling bugs stay in the code untested.

## Check

`.venv/bin/python -m experiments.realbugs.validate [id ...]` copies each `repo/` to a temporary directory and runs pytest twice. Exactly the tests in `failing_before` must fail before the fix (unittest subTest failures count), and every test must pass after `solution.patch` is applied. Result on 2026-11-19: 52/52 OK.

## Tasks

| id | upstream | commit date | failing tests before the fix | source lines | test adapted |
|---|---|---|---|---|---|
| apscheduler_be31499 | agronholm/apscheduler | 2026-11-18 | 6 | 305 |  |
| boltons_1c2db46 | mahmoud/boltons | 2026-10-25 | 3 | 211 |  |
| boltons_1e6c795_daterange | mahmoud/boltons | 2026-10-25 | 1 | 267 |  |
| boltons_1e6c795_timestamp | mahmoud/boltons | 2026-10-25 | 1 | 267 |  |
| boltons_2873144 | mahmoud/boltons | 2026-10-25 | 1 | 743 |  |
| boltons_4118012 | mahmoud/boltons | 2026-09-05 | 1 | 731 |  |
| boltons_59bd0fb | mahmoud/boltons | 2026-10-25 | 2 | 227 |  |
| boltons_61798fe | mahmoud/boltons | 2018-10-11 | 1 | 143 |  |
| boltons_6270b5e_backoff | mahmoud/boltons | 2026-10-25 | 1 | 317 |  |
| boltons_6270b5e_splititer | mahmoud/boltons | 2026-10-25 | 1 | 317 |  |
| boltons_8a49b74 | mahmoud/boltons | 2026-10-25 | 1 | 585 |  |
| boltons_922e7b2_fromint | mahmoud/boltons | 2026-10-25 | 1 | 210 |  |
| boltons_922e7b2_revoke | mahmoud/boltons | 2026-10-25 | 1 | 210 |  |
| boltons_f387b64_pluralize | mahmoud/boltons | 2026-10-25 | 1 | 319 |  |
| boltons_f387b64_slugify | mahmoud/boltons | 2026-10-25 | 1 | 319 |  |
| boltons_f9c4f30 | mahmoud/boltons | 2025-10-04 | 1 | 320 |  |
| deepmerge_6cd8d9d | toumorokoshi/deepmerge | 2026-10-03 | 1 | 420 |  |
| deepmerge_d180db5 | toumorokoshi/deepmerge | 2026-08-17 | 4 | 35 |  |
| dotenv_bad5771 | theskumar/python-dotenv | 2026-10-28 | 2 | 191 |  |
| dotenv_f5485a6 | theskumar/python-dotenv | 2026-06-17 | 4 | 184 |  |
| dynaconf_282f093 | dynaconf/dynaconf | 2026-08-05 | 1 | 160 |  |
| hdrh_1eeea9c | HdrHistogram/HdrHistogram_py | 2026-10-12 | 6 | 523 |  |
| healthchecks_e48d361 | healthchecks/healthchecks | 2023-09-26 | 1 | 106 | yes |
| humanize_11e62ee | python-humanize/humanize | 2025-02-17 | 2 | 108 |  |
| humanize_392aef7 | python-humanize/humanize | 2026-09-16 | 2 | 366 |  |
| humanize_a79fb3a | python-humanize/humanize | 2025-04-08 | 2 | 108 |  |
| humanize_ca892b3 | python-humanize/humanize | 2026-09-16 | 1 | 273 |  |
| humanize_e46732e | python-humanize/humanize | 2026-09-16 | 5 | 157 |  |
| locust_7a84eb3 | locustio/locust | 2026-07-21 | 1 | 259 |  |
| marshmallow_a45329d | marshmallow-code/marshmallow | 2025-12-03 | 1 | 296 |  |
| moreitertools_5a1d64d | more-itertools/more-itertools | 2025-10-10 | 1 | 214 |  |
| moreitertools_c0ede7f | more-itertools/more-itertools | 2026-10-07 | 1 | 112 |  |
| moreitertools_c629214 | more-itertools/more-itertools | 2026-10-31 | 2 | 272 | yes |
| natsort_1bf68aa | SethMMorton/natsort | 2026-07-15 | 7 | 272 |  |
| natsort_441d1a7 | SethMMorton/natsort | 2026-06-24 | 4 | 127 |  |
| packaging_5a7d338 | pypa/packaging | 2026-11-13 | 4 | 5755 |  |
| parse_52bf0b3 | r1chardj0n3s/parse | 2026-10-27 | 1 | 1109 |  |
| parse_dd15f67 | r1chardj0n3s/parse | 2026-11-16 | 1 | 1128 |  |
| pycaption_4ea4771 | pbs/pycaption | 2026-11-09 | 3 | 264 |  |
| pycron_7c40c1b | kipe/pycron | 2026-09-16 | 2 | 167 |  |
| pydash_fe3c898 | dgilland/pydash | 2026-10-29 | 6 | 286 |  |
| pyrate_341b2c8 | vutran1710/PyrateLimiter | 2026-11-01 | 1 | 179 |  |
| redun_ef92882 | insitro/redun | 2026-11-17 | 1 | 218 |  |
| semver_1e87579 | python-semver/python-semver | 2026-09-12 | 23 | 612 |  |
| semver_4e09ef0 | python-semver/python-semver | 2026-07-15 | 5 | 577 |  |
| semver_887d057 | python-semver/python-semver | 2026-09-26 | 2 | 641 |  |
| structlog_c44431c | hynek/structlog | 2025-09-11 | 1 | 230 |  |
| toolz_d2eba03 | pytoolz/toolz | 2026-09-18 | 1 | 285 |  |
| validators_22786cc | python-validators/validators | 2026-10-18 | 5 | 208 |  |
| validators_31a670b | python-validators/validators | 2026-10-10 | 3 | 463 |  |
| validators_6ffd862 | python-validators/validators | 2026-10-10 | 2 | 144 | yes |
| validators_e01166b | python-validators/validators | 2026-10-11 | 4 | 596 |  |

Summary:
- Commit years: 44 in 2026, 6 in 2025, 1 in 2023 and 1 in 2018.
- Source size: 32 tasks have at most 300 lines, 17 have 301–800, and 3 have more (`parse_52bf0b3`, `parse_dd15f67` and `packaging_5a7d338`, which keep whole modules).
- Three regression tests are adapted (`test_adapted`):
  - `healthchecks_e48d361`: the upstream test was a Django view test;
  - `moreitertools_c629214`: the `subTest` wrapper was removed so pytest reports the failure;
  - `validators_6ffd862`: a shared test was cut down to the mac-address cases.
- Not built:
  - candidates that need third-party packages or data: loguru, croniter, schedule (pytz), babel (CLDR), prettytable, inflect, markdownify;
  - candidates with no regression test in the commit: cachetools, intervaltree, DateTimeRange and others;
  - candidates with time-dependent tests (humanize far-future dates);
  - large rewrites.

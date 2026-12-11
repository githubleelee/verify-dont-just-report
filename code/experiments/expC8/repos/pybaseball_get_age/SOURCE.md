# pybaseball_get_age: source record

Real-repository code with an injected bug (SPEC_EXPC7 section 2.1); not a real bug.

- Repository: https://github.com/jldbc/pybaseball (jldbc/pybaseball)
- Licence: MIT (upstream LICENSE copied to `LICENSE.upstream` in this folder)
- Stars: 1736 (GitHub REST API, read 2026-11-27)
- Pinned commit: e588989359059ba04a510cc12aefa972f0a715d6 (2026-01-04)
- API name (pool): `pandas.col`; F: refer to a column of the intermediate frame inside a method chain (deferred
  column reference)
- Function performing F upstream: `get_age` in `pybaseball/datahelpers/transform.py`
  (`.assign(age=lambda row: (row.yearID - row.birthYear).astype(pd.Int32Dtype()))` on the frame produced by
  `stats_df.merge(...)`)
- Upstream test that fails on the injected version: `tests/pybaseball/datahelpers/test_transform.py::test_get_age`
  (expects the ages 25, 26, 30 of the merged rows)
- Found with `search8 '\.assign\([^)]*lambda \w+ *:'` (line `pybaseball/datahelpers/transform.py:14`).

## Upstream files used

- `pytest.ini`, `pybaseball/__init__.py`, `pybaseball/datahelpers/__init__.py`, `pybaseball/datahelpers/transform.py`
- tests: `tests/__init__.py`, `tests/pybaseball/__init__.py`, `tests/pybaseball/datahelpers/__init__.py`,
  `tests/pybaseball/datahelpers/test_transform.py`

## Trims (deletions only; no line added or rewritten)

- `pybaseball/__init__.py`: emptied (it imports every scraper module, which need requests, bs4, lxml and network
  access).
- `pybaseball/datahelpers/transform.py`: removed the line `from pybaseball.lahman import people` (`pybaseball.lahman`
  imports requests and downloads the Lahman database); `get_age` only calls `people()` when no `people_df` is given,
  which no kept test does.
- `tests/pybaseball/datahelpers/test_transform.py`: removed `test_get_age_default_people` (it patches
  `transform.people`, the removed import); `test_get_age` and `test_get_primary_position` are kept unchanged.
- `tests/conftest.py` and `tests/pybaseball/conftest.py` are left out (they import requests, typing_extensions and
  the pybaseball cache / bref session; no kept test uses their fixtures).
- Every other upstream file and directory is left out.

## Injected change (upstream -> injected)

<!-- BEGIN injected diff (written by inject7; do not edit by hand) -->

```diff
--- a/pybaseball/datahelpers/transform.py
+++ b/pybaseball/datahelpers/transform.py
@@ -10,7 +10,7 @@
         stats_df.merge(
             people_df.filter(["playerID", "birthYear"], axis=1), on="playerID"
         )
-        .assign(age=lambda row: (row.yearID - row.birthYear).astype(pd.Int32Dtype()))
+        .assign(age=(stats_df.yearID - people_df.birthYear).astype(pd.Int32Dtype()))
         .filter(["playerID", "yearID", "age"], axis=1)
     )
 
```

<!-- END injected diff -->

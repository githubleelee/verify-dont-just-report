# dfply_anti_join: source record

Real-repository code with an injected bug (SPEC_EXPC7 section 2.1); not a real bug.

- Repository: https://github.com/kieferk/dfply (kieferk/dfply)
- Licence: GPL-3.0 (upstream LICENSE.md copied to `LICENSE.upstream` in this folder)
- Stars: 891 (GitHub REST API, read 2026-11-27); not a fork, not archived, created 2016-09-20
- Pinned commit: 6a858f066602735a90f8b6b85106bc39ceadc282 (2019-01-18, default branch `master`)
- API name (pool): `pandas.merge(how="left_anti")` (E2); F: keep the rows of the left frame that have no match in
  the right frame (anti-join)
- Function performing F upstream: `anti_join` in `dfply/join.py`
  (`df.merge(other_reduced, how='left', ..., indicator=True).query('_merge=="left_only"')[df.columns.values.tolist()]`)
- Upstream test that fails on the injected version: `test/test_join.py::test_anti_join`

## Upstream files used

- `dfply/__init__.py`, `dfply/base.py`, `dfply/group.py`, `dfply/join.py`, `dfply/reshape.py`, `dfply/select.py`,
  `dfply/set_ops.py`, `dfply/subset.py`, `dfply/summarize.py`, `dfply/summary_functions.py`, `dfply/transform.py`,
  `dfply/vector.py`, `dfply/window_functions.py`
- tests: `test/__init__.py`, `test/test_join.py`

## Trims (deletions only; no line added or rewritten)

- `dfply/__init__.py`: removed `from .data import diamonds` (the package `dfply/data` with its 2.5 MB
  `diamonds.csv` is left out; no kept test uses it).
- `dfply/join.py`: removed `semi_join` (same merge-with-indicator idiom as `anti_join`, filtering on `both`; the
  detection regex of the current idiom must not match the injected repository).
- `dfply/set_ops.py`: removed `set_diff` and its section comment (merge with `indicator=True` and a `'left_only'`
  filter: the same idiom, removed for the same reason).
- `test/test_join.py`: removed `test_semi_join` and `test_set_diff` (their functions are removed) and `test_union`
  (fails upstream under pandas 3: `DataFrame.append` was removed in pandas 2).
- Every other upstream file and directory (`examples/`, `dfply/data/`, the other test modules) is left out.

## Injected change (upstream -> injected)

<!-- BEGIN injected diff (written by inject7; do not edit by hand) -->

```diff
--- a/dfply/join.py
+++ b/dfply/join.py
@@ -208,9 +208,8 @@
     elif not isinstance(right_on, (list, tuple)):
         right_on = [right_on]
     other_reduced = other[right_on].drop_duplicates()
-    joined = df.merge(other_reduced, how='left', left_on=left_on,
-                      right_on=right_on, suffixes=('', '_y'),
-                      indicator=True).query('_merge=="left_only"')[df.columns.values.tolist()]
+    joined = df.merge(other_reduced, how='inner', left_on=left_on,
+                      right_on=right_on, suffixes=('', '_y'))[df.columns.values.tolist()]
     return joined
 
 
```

<!-- END injected diff -->

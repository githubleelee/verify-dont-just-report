# pydqkit_key_reconcile: source record

Real-repository code with an injected bug (SPEC_EXPC7 section 2.1); not a real bug.

- Repository: https://github.com/Niki9001/pydqkit (Niki9001/pydqkit)
- Licence: MIT (upstream LICENSE copied to `LICENSE.upstream` in this folder)
- Stars: 311 (GitHub REST API, read 2026-11-27); not a fork, not archived, created 2026-01-03
- Pinned commit: 91bc03785dc570ebae41fbef89d0a758c4cf1b4d (2026-06-17)
- API name (pool): `pandas.merge(how="left_anti")` (E2); F: keep the key rows of one frame that have no match in
  the other frame (anti-join)
- Function performing F upstream: `_key_based_reconciliation` in `src/pydqkit/etl_validation.py`, twice:
  `missing_keys_df = source_key_df.merge(target_key_df, on=key_columns, how="left", indicator=True)` then
  `missing_keys_df[missing_keys_df["_merge"] == "left_only"].drop(columns=["_merge"])`, and the same for
  `extra_keys_df` with the frames swapped
- Upstream test that fails on the injected version: `tests/compare_test.py::test_missing_and_extra_keys_fail`

## Upstream files used

- `src/pydqkit/__init__.py`, `src/pydqkit/__about__.py`, `src/pydqkit/profiling.py`, `src/pydqkit/viz.py`,
  `src/pydqkit/etl_validation.py`
- tests: `tests/__init__.py`, `tests/compare_test.py`

## Trims (deletions only; no line rewritten)

- **Addition:** `pytest.ini` with `[pytest]` / `pythonpath = src` (src layout; upstream has no pytest path
  configuration and relies on an installed package), as in round-7 `agentscope_local_playout`.
- `tests/compare_test.py`: removed `test_one_side_null_is_mismatch` and `test_exclude_columns_works_with_mixed_mode`,
  which fail upstream under pandas 3.1 (value comparison of a missing string: the status assertions fail).
- Left out: `src/pydqkit/core.py`, `exporters.py`, `regex_shell.py` (not imported by the package `__init__` nor by
  the kept test), the other files of `tests/` (`test_profile.py`, manual demo scripts, HTML / XLSX outputs), and
  every other upstream file.

## Injected change (upstream -> injected)

<!-- BEGIN injected diff (written by inject7; do not edit by hand) -->

```diff
--- a/src/pydqkit/etl_validation.py
+++ b/src/pydqkit/etl_validation.py
@@ -282,17 +282,13 @@
         target_key_df,
         on=key_columns,
         how="left",
-        indicator=True,
-    )
-    missing_keys_df = missing_keys_df[missing_keys_df["_merge"] == "left_only"].drop(columns=["_merge"])
+    )
 
     extra_keys_df = target_key_df.merge(
         source_key_df,
         on=key_columns,
         how="left",
-        indicator=True,
-    )
-    extra_keys_df = extra_keys_df[extra_keys_df["_merge"] == "left_only"].drop(columns=["_merge"])
+    )
 
     merged = source_df.merge(
         target_df,
```

<!-- END injected diff -->

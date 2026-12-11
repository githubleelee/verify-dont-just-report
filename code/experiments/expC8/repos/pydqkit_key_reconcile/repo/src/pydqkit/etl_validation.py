from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence
import hashlib
import pandas as pd


def _get_common_columns(source_df: pd.DataFrame, target_df: pd.DataFrame) -> List[str]:
    return [c for c in source_df.columns if c in target_df.columns]


def _row_hash_dataframe(df: pd.DataFrame, columns: Sequence[str]) -> pd.Series:
    work = df[list(columns)].copy()
    work = work.where(pd.notna(work), "<NULL>")
    work = work.astype(str)

    joined = work.apply(lambda row: "||".join(row.values), axis=1)
    return joined.map(lambda x: hashlib.md5(x.encode("utf-8")).hexdigest())


def _prepare_aligned_dataframes(
    source_df: pd.DataFrame,
    target_df: pd.DataFrame,
    *,
    column_match_mode: str = "name",
    column_mapping: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    allowed_modes = {"name", "mapping", "case_insensitive"}
    column_match_mode = column_match_mode.lower().strip()

    if column_match_mode not in allowed_modes:
        raise ValueError(f"column_match_mode must be one of {sorted(allowed_modes)}")

    aligned_source_df = source_df.copy()
    aligned_target_df = target_df.copy()

    alignment_info: Dict[str, Any] = {
        "column_match_mode": column_match_mode,
        "column_mapping": column_mapping or {},
        "source_original_columns": list(source_df.columns),
        "target_original_columns": list(target_df.columns),
        "target_rename_map": {},
        "source_rename_map": {},
    }

    if column_match_mode == "name":
        return {
            "source_df": aligned_source_df,
            "target_df": aligned_target_df,
            "alignment": alignment_info,
        }

    if column_match_mode == "mapping":
        if not column_mapping:
            raise ValueError("column_mapping is required when column_match_mode='mapping'.")

        for source_col, target_col in column_mapping.items():
            if source_col not in source_df.columns:
                raise ValueError(f"Mapped source column not found in source_df: {source_col}")
            if target_col not in target_df.columns:
                raise ValueError(f"Mapped target column not found in target_df: {target_col}")

        reverse_mapping = {
            target_col: source_col
            for source_col, target_col in column_mapping.items()
        }

        aligned_target_df = aligned_target_df.rename(columns=reverse_mapping)
        alignment_info["target_rename_map"] = reverse_mapping

        return {
            "source_df": aligned_source_df,
            "target_df": aligned_target_df,
            "alignment": alignment_info,
        }

    if column_match_mode == "case_insensitive":
        source_lower_map: Dict[str, str] = {}
        target_lower_map: Dict[str, str] = {}

        for c in source_df.columns:
            lc = str(c).lower()
            if lc in source_lower_map:
                raise ValueError(f"Duplicate source column after lower-case normalization: {lc}")
            source_lower_map[lc] = c

        for c in target_df.columns:
            lc = str(c).lower()
            if lc in target_lower_map:
                raise ValueError(f"Duplicate target column after lower-case normalization: {lc}")
            target_lower_map[lc] = c

        source_rename_map = {original: lower for lower, original in source_lower_map.items()}
        target_rename_map = {original: lower for lower, original in target_lower_map.items()}

        aligned_source_df = aligned_source_df.rename(columns=source_rename_map)
        aligned_target_df = aligned_target_df.rename(columns=target_rename_map)

        alignment_info["source_rename_map"] = source_rename_map
        alignment_info["target_rename_map"] = target_rename_map

        return {
            "source_df": aligned_source_df,
            "target_df": aligned_target_df,
            "alignment": alignment_info,
        }

    raise ValueError(f"Unsupported column_match_mode: {column_match_mode}")


def _normalize_column_list_for_case_insensitive(
    columns: Optional[Sequence[str]],
    *,
    column_match_mode: str,
) -> Optional[List[str]]:
    if columns is None:
        return None

    if column_match_mode.lower().strip() == "case_insensitive":
        return [str(c).lower() for c in columns]

    return list(columns)


def _validate_exclude_columns(
    source_df: pd.DataFrame,
    target_df: pd.DataFrame,
    *,
    exclude_columns: Optional[Sequence[str]],
) -> List[str]:
    exclude_columns_list = list(exclude_columns or [])

    for col in exclude_columns_list:
        if col not in source_df.columns and col not in target_df.columns:
            raise ValueError(f"Exclude column not found in either source_df or target_df: {col}")

    return exclude_columns_list


def _aggregate_reconciliation(
    source_df: pd.DataFrame,
    target_df: pd.DataFrame,
    *,
    aggregate_columns: Sequence[str],
    aggregate_tolerance: float = 0.0,
) -> List[Dict[str, Any]]:
    results: List[Dict[str, Any]] = []

    for col in aggregate_columns:
        if col not in source_df.columns:
            raise ValueError(f"Aggregate column not found in source_df: {col}")
        if col not in target_df.columns:
            raise ValueError(f"Aggregate column not found in target_df: {col}")

        source_values = pd.to_numeric(source_df[col], errors="coerce")
        target_values = pd.to_numeric(target_df[col], errors="coerce")

        source_sum = float(source_values.sum(skipna=True))
        target_sum = float(target_values.sum(skipna=True))
        diff = target_sum - source_sum
        abs_diff = abs(diff)

        results.append(
            {
                "column": col,
                "metric": "sum",
                "source_value": source_sum,
                "target_value": target_sum,
                "difference": diff,
                "absolute_difference": abs_diff,
                "tolerance": aggregate_tolerance,
                "status": "PASS" if abs_diff <= aggregate_tolerance else "FAIL",
            }
        )

    return results


def _hash_set_reconciliation(
    source_df: pd.DataFrame,
    target_df: pd.DataFrame,
    *,
    hash_columns: Sequence[str],
    sample_rows: int = 10,
) -> Dict[str, Any]:
    hash_columns = list(hash_columns)

    if not hash_columns:
        return {
            "enabled": False,
            "mode": "hash_set",
            "status": "SKIPPED",
            "reason": "No hash_columns provided or no common columns available.",
        }

    for col in hash_columns:
        if col not in source_df.columns:
            raise ValueError(f"Hash column not found in source_df: {col}")
        if col not in target_df.columns:
            raise ValueError(f"Hash column not found in target_df: {col}")

    source_hash = _row_hash_dataframe(source_df, hash_columns)
    target_hash = _row_hash_dataframe(target_df, hash_columns)

    source_hash_counts = source_hash.value_counts()
    target_hash_counts = target_hash.value_counts()

    all_hashes = sorted(set(source_hash_counts.index).union(set(target_hash_counts.index)))

    missing_hashes = []
    extra_hashes = []

    for h in all_hashes:
        source_count = int(source_hash_counts.get(h, 0))
        target_count = int(target_hash_counts.get(h, 0))
        diff = target_count - source_count

        if diff < 0:
            missing_hashes.append(
                {
                    "row_hash": h,
                    "source_count": source_count,
                    "target_count": target_count,
                    "difference": diff,
                }
            )
        elif diff > 0:
            extra_hashes.append(
                {
                    "row_hash": h,
                    "source_count": source_count,
                    "target_count": target_count,
                    "difference": diff,
                }
            )

    mismatch_hash_count = len(missing_hashes) + len(extra_hashes)

    return {
        "enabled": True,
        "mode": "hash_set",
        "hash_columns": hash_columns,
        "source_rows": int(len(source_df)),
        "target_rows": int(len(target_df)),
        "source_unique_hashes": int(source_hash.nunique()),
        "target_unique_hashes": int(target_hash.nunique()),
        "missing_hash_count": int(len(missing_hashes)),
        "extra_hash_count": int(len(extra_hashes)),
        "mismatch_hash_count": int(mismatch_hash_count),
        "missing_hash_sample": missing_hashes[:sample_rows],
        "extra_hash_sample": extra_hashes[:sample_rows],
        "status": "PASS" if mismatch_hash_count == 0 else "FAIL",
    }


def _key_based_reconciliation(
    source_df: pd.DataFrame,
    target_df: pd.DataFrame,
    *,
    key_columns: Sequence[str],
    compare_columns: Sequence[str],
    numeric_tolerance: float = 0.0,
    sample_rows: int = 10,
    hash_compare: bool = False,
    hash_columns: Optional[Sequence[str]] = None,
) -> Dict[str, Any]:
    key_columns = list(key_columns)

    for col in key_columns:
        if col not in source_df.columns:
            raise ValueError(f"Key column not found in source_df: {col}")
        if col not in target_df.columns:
            raise ValueError(f"Key column not found in target_df: {col}")

    source_dup_count = int(source_df.duplicated(subset=key_columns).sum())
    target_dup_count = int(target_df.duplicated(subset=key_columns).sum())

    source_key_df = source_df[key_columns].drop_duplicates()
    target_key_df = target_df[key_columns].drop_duplicates()

    missing_keys_df = source_key_df.merge(
        target_key_df,
        on=key_columns,
        how="left",
    )

    extra_keys_df = target_key_df.merge(
        source_key_df,
        on=key_columns,
        how="left",
    )

    merged = source_df.merge(
        target_df,
        on=key_columns,
        how="inner",
        suffixes=("_source", "_target"),
    )

    column_results: List[Dict[str, Any]] = []

    for col in compare_columns:
        s_col = f"{col}_source"
        t_col = f"{col}_target"

        source_values = merged[s_col]
        target_values = merged[t_col]

        both_null = source_values.isna() & target_values.isna()

        if pd.api.types.is_numeric_dtype(source_values) and pd.api.types.is_numeric_dtype(target_values):
            diff = (source_values - target_values).abs()
            matched = both_null | (diff <= numeric_tolerance)
        else:
            matched = both_null | (source_values.astype("string") == target_values.astype("string"))

        mismatch_mask = ~matched
        mismatch_count = int(mismatch_mask.sum())
        compared_count = int(len(merged))

        failed_sample = merged.loc[mismatch_mask, key_columns + [s_col, t_col]].head(sample_rows)

        column_results.append(
            {
                "column": col,
                "compared_count": compared_count,
                "mismatch_count": mismatch_count,
                "mismatch_rate": float(mismatch_count / compared_count) if compared_count else 0.0,
                "sample_mismatches": failed_sample.to_dict(orient="records"),
                "status": "PASS" if mismatch_count == 0 else "FAIL",
            }
        )

    hash_result: Dict[str, Any] = {
        "enabled": False,
        "mode": "key_based_hash",
        "hash_columns": [],
        "compared_rows": 0,
        "matched_hash_rows": 0,
        "mismatch_hash_rows": 0,
        "mismatch_rate": 0.0,
        "sample_mismatches": [],
        "status": "SKIPPED",
    }

    if hash_compare:
        common_columns = _get_common_columns(source_df, target_df)

        if hash_columns is None:
            hash_columns_for_key_hash = [c for c in common_columns if c not in key_columns]
        else:
            hash_columns_for_key_hash = [c for c in hash_columns if c not in key_columns]

        if not hash_columns_for_key_hash:
            hash_result = {
                "enabled": False,
                "mode": "key_based_hash",
                "hash_columns": [],
                "status": "SKIPPED",
                "reason": "No hash columns available after excluding key_columns.",
            }
        else:
            for col in hash_columns_for_key_hash:
                if col not in source_df.columns:
                    raise ValueError(f"Hash column not found in source_df: {col}")
                if col not in target_df.columns:
                    raise ValueError(f"Hash column not found in target_df: {col}")

            source_hash_cols = [f"{col}_source" for col in hash_columns_for_key_hash]
            target_hash_cols = [f"{col}_target" for col in hash_columns_for_key_hash]

            source_for_hash = merged[source_hash_cols].copy()
            target_for_hash = merged[target_hash_cols].copy()

            source_for_hash.columns = list(hash_columns_for_key_hash)
            target_for_hash.columns = list(hash_columns_for_key_hash)

            source_hash = _row_hash_dataframe(source_for_hash, hash_columns_for_key_hash)
            target_hash = _row_hash_dataframe(target_for_hash, hash_columns_for_key_hash)

            mismatch_mask = source_hash != target_hash
            compared_rows = int(len(merged))
            mismatch_rows = int(mismatch_mask.sum())
            matched_rows = compared_rows - mismatch_rows

            sample = merged.loc[mismatch_mask, key_columns].copy()
            sample["source_hash"] = source_hash[mismatch_mask].values
            sample["target_hash"] = target_hash[mismatch_mask].values

            hash_result = {
                "enabled": True,
                "mode": "key_based_hash",
                "hash_columns": list(hash_columns_for_key_hash),
                "compared_rows": compared_rows,
                "matched_hash_rows": matched_rows,
                "mismatch_hash_rows": mismatch_rows,
                "mismatch_rate": float(mismatch_rows / compared_rows) if compared_rows else 0.0,
                "sample_mismatches": sample.head(sample_rows).to_dict(orient="records"),
                "status": "PASS" if mismatch_rows == 0 else "FAIL",
            }

    key_status = "PASS"
    if (
        source_dup_count > 0
        or target_dup_count > 0
        or len(missing_keys_df) > 0
        or len(extra_keys_df) > 0
    ):
        key_status = "FAIL"

    value_status = "PASS" if all(r["status"] == "PASS" for r in column_results) else "FAIL"

    return {
        "status": "PASS" if key_status == "PASS" and value_status == "PASS" and hash_result["status"] in ("PASS", "SKIPPED") else "FAIL",
        "key_reconciliation": {
            "status": key_status,
            "key_columns": key_columns,
            "source_duplicate_keys": source_dup_count,
            "target_duplicate_keys": target_dup_count,
            "missing_keys_in_target_count": int(len(missing_keys_df)),
            "extra_keys_in_target_count": int(len(extra_keys_df)),
            "missing_keys_sample": missing_keys_df.head(sample_rows).to_dict(orient="records"),
            "extra_keys_sample": extra_keys_df.head(sample_rows).to_dict(orient="records"),
        },
        "value_comparison": {
            "status": value_status,
            "compare_columns": list(compare_columns),
            "numeric_tolerance": numeric_tolerance,
            "columns": column_results,
        },
        "key_based_hash_reconciliation": hash_result,
    }


def compare_datasets(
    source_df: pd.DataFrame,
    target_df: pd.DataFrame,
    *,
    compare_mode: str = "mixed",
    key_columns: Optional[Sequence[str]] = None,
    compare_columns: Optional[Sequence[str]] = None,
    exclude_columns: Optional[Sequence[str]] = None,
    numeric_tolerance: float = 0.0,
    sample_rows: int = 10,
    aggregate_columns: Optional[Sequence[str]] = None,
    aggregate_tolerance: float = 0.0,
    hash_compare: bool = False,
    hash_columns: Optional[Sequence[str]] = None,
    column_match_mode: str = "name",
    column_mapping: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    allowed_modes = {"key", "hash", "aggregate", "mixed"}
    compare_mode = compare_mode.lower().strip()
    column_match_mode = column_match_mode.lower().strip()

    if compare_mode not in allowed_modes:
        raise ValueError(f"compare_mode must be one of {sorted(allowed_modes)}")

    prepared = _prepare_aligned_dataframes(
        source_df,
        target_df,
        column_match_mode=column_match_mode,
        column_mapping=column_mapping,
    )

    source_df_aligned = prepared["source_df"]
    target_df_aligned = prepared["target_df"]
    alignment_info = prepared["alignment"]

    key_columns = _normalize_column_list_for_case_insensitive(
        key_columns,
        column_match_mode=column_match_mode,
    )

    compare_columns = _normalize_column_list_for_case_insensitive(
        compare_columns,
        column_match_mode=column_match_mode,
    )

    exclude_columns = _normalize_column_list_for_case_insensitive(
        exclude_columns,
        column_match_mode=column_match_mode,
    )

    aggregate_columns = _normalize_column_list_for_case_insensitive(
        aggregate_columns,
        column_match_mode=column_match_mode,
    )

    hash_columns = _normalize_column_list_for_case_insensitive(
        hash_columns,
        column_match_mode=column_match_mode,
    )

    exclude_columns = _validate_exclude_columns(
        source_df_aligned,
        target_df_aligned,
        exclude_columns=exclude_columns,
    )

    exclude_set = set(exclude_columns or [])

    source_cols = set(source_df_aligned.columns)
    target_cols = set(target_df_aligned.columns)
    common_columns = _get_common_columns(source_df_aligned, target_df_aligned)

    missing_in_target = sorted(list(source_cols - target_cols))
    extra_in_target = sorted(list(target_cols - source_cols))

    if compare_columns is None:
        excluded = set(key_columns or []).union(exclude_set)
        compare_columns = [c for c in common_columns if c not in excluded]
    else:
        compare_columns = [c for c in list(compare_columns) if c not in exclude_set]

    for col in compare_columns:
        if col not in source_df_aligned.columns:
            raise ValueError(f"Compare column not found in source_df: {col}")
        if col not in target_df_aligned.columns:
            raise ValueError(f"Compare column not found in target_df: {col}")

    row_count_status = "PASS" if len(source_df_aligned) == len(target_df_aligned) else "FAIL"
    schema_status = "PASS" if not missing_in_target and not extra_in_target else "FAIL"

    result: Dict[str, Any] = {
        "compare_mode": compare_mode,
        "overall_status": "PASS",
        "alignment": alignment_info,
        "excluded_columns": list(exclude_columns or []),
        "row_count": {
            "status": row_count_status,
            "source_rows": int(len(source_df_aligned)),
            "target_rows": int(len(target_df_aligned)),
            "difference": int(len(target_df_aligned) - len(source_df_aligned)),
        },
        "schema": {
            "status": schema_status,
            "source_columns": list(source_df_aligned.columns),
            "target_columns": list(target_df_aligned.columns),
            "common_columns": common_columns,
            "missing_in_target": missing_in_target,
            "extra_in_target": extra_in_target,
        },
        "key_reconciliation": {
            "status": "SKIPPED",
            "reason": "compare_mode does not require key-based reconciliation",
        },
        "value_comparison": {
            "status": "SKIPPED",
            "reason": "compare_mode does not require value comparison",
        },
        "key_based_hash_reconciliation": {
            "status": "SKIPPED",
            "enabled": False,
            "reason": "compare_mode does not require key-based hash comparison",
        },
        "hash_reconciliation": {
            "status": "SKIPPED",
            "enabled": False,
            "reason": "compare_mode does not require hash-set reconciliation",
        },
        "aggregate_reconciliation": {
            "status": "SKIPPED",
            "aggregate_columns": [],
            "aggregate_tolerance": aggregate_tolerance,
            "overall": [],
        },
    }

    if compare_mode in ("key", "mixed"):
        if not key_columns:
            raise ValueError("key_columns is required when compare_mode='key' or compare_mode='mixed'.")

        key_result = _key_based_reconciliation(
            source_df_aligned,
            target_df_aligned,
            key_columns=key_columns,
            compare_columns=compare_columns,
            numeric_tolerance=numeric_tolerance,
            sample_rows=sample_rows,
            hash_compare=hash_compare,
            hash_columns=hash_columns,
        )

        result["key_reconciliation"] = key_result["key_reconciliation"]
        result["value_comparison"] = key_result["value_comparison"]
        result["key_based_hash_reconciliation"] = key_result["key_based_hash_reconciliation"]

    if compare_mode in ("hash", "mixed"):
        if hash_columns is None:
            hash_columns_for_hash_set = [
                c for c in common_columns
                if c not in exclude_set
            ]
        else:
            hash_columns_for_hash_set = [
                c for c in list(hash_columns)
                if c not in exclude_set
            ]

        hash_result = _hash_set_reconciliation(
            source_df_aligned,
            target_df_aligned,
            hash_columns=hash_columns_for_hash_set,
            sample_rows=sample_rows,
        )

        result["hash_reconciliation"] = hash_result

    if compare_mode in ("aggregate", "mixed"):
        if aggregate_columns:
            aggregate_columns_for_compare = [
                c for c in list(aggregate_columns)
                if c not in exclude_set
            ]

            if aggregate_columns_for_compare:
                aggregate_results = _aggregate_reconciliation(
                    source_df_aligned,
                    target_df_aligned,
                    aggregate_columns=aggregate_columns_for_compare,
                    aggregate_tolerance=aggregate_tolerance,
                )

                aggregate_status = "PASS" if all(r["status"] == "PASS" for r in aggregate_results) else "FAIL"

                result["aggregate_reconciliation"] = {
                    "status": aggregate_status,
                    "aggregate_columns": aggregate_columns_for_compare,
                    "aggregate_tolerance": aggregate_tolerance,
                    "overall": aggregate_results,
                }
            else:
                result["aggregate_reconciliation"] = {
                    "status": "SKIPPED",
                    "aggregate_columns": [],
                    "aggregate_tolerance": aggregate_tolerance,
                    "overall": [],
                    "reason": "All aggregate_columns were excluded by exclude_columns",
                }
        else:
            result["aggregate_reconciliation"] = {
                "status": "SKIPPED",
                "aggregate_columns": [],
                "aggregate_tolerance": aggregate_tolerance,
                "overall": [],
                "reason": "No aggregate_columns provided",
            }

    failed_sections = []
    for section_name in [
        "row_count",
        "schema",
        "key_reconciliation",
        "value_comparison",
        "key_based_hash_reconciliation",
        "hash_reconciliation",
        "aggregate_reconciliation",
    ]:
        section = result.get(section_name, {})
        if section.get("status") == "FAIL":
            failed_sections.append(section_name)

    result["overall_status"] = "FAIL" if failed_sections else "PASS"
    result["failed_sections"] = failed_sections

    return result
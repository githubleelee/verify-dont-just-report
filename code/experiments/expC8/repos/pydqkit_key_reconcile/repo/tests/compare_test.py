import pandas as pd
import pytest

from pydqkit import compare_datasets


# ============================================================
# Helpers
# ============================================================

def base_source():
    return pd.DataFrame({
        "id": [2, 1, 3],
        "name": ["B", "A", "C"],
        "amount": [200.0, 100.0, 300.0],
    })


def base_target():
    return pd.DataFrame({
        "id": [1, 2, 3],
        "name": ["A", "B", "C"],
        "amount": [100.0, 200.0, 300.0],
    })


def mapping_source():
    return pd.DataFrame({
        "src_id": [2, 1, 3],
        "src_name": ["B", "A", "C"],
        "src_amount": [200.0, 100.0, 300.0],
    })


def mapping_target():
    return pd.DataFrame({
        "target_id": [1, 2, 3],
        "target_name": ["A", "B", "C"],
        "target_amount": [100.0, 200.0, 300.0],
    })


def case_source():
    return pd.DataFrame({
        "ID": [2, 1, 3],
        "Name": ["B", "A", "C"],
        "Amount": [200.0, 100.0, 300.0],
    })


def case_target():
    return pd.DataFrame({
        "id": [1, 2, 3],
        "name": ["A", "B", "C"],
        "amount": [100.0, 200.0, 300.0],
    })


MAPPING = {
    "src_id": "target_id",
    "src_name": "target_name",
    "src_amount": "target_amount",
}


# ============================================================
# 1. Full mode matrix: compare_mode x column_match_mode
# ============================================================

@pytest.mark.parametrize(
    "compare_mode, source_func, target_func, kwargs, expected_key_col, expected_amount_col",
    [
        (
            "key",
            base_source,
            base_target,
            {
                "key_columns": ["id"],
                "column_match_mode": "name",
            },
            "id",
            "amount",
        ),
        (
            "key",
            mapping_source,
            mapping_target,
            {
                "key_columns": ["src_id"],
                "column_match_mode": "mapping",
                "column_mapping": MAPPING,
            },
            "src_id",
            "src_amount",
        ),
        (
            "key",
            case_source,
            case_target,
            {
                "key_columns": ["ID"],
                "column_match_mode": "case_insensitive",
            },
            "id",
            "amount",
        ),
        (
            "hash",
            base_source,
            base_target,
            {
                "column_match_mode": "name",
            },
            None,
            None,
        ),
        (
            "hash",
            mapping_source,
            mapping_target,
            {
                "column_match_mode": "mapping",
                "column_mapping": MAPPING,
            },
            None,
            None,
        ),
        (
            "hash",
            case_source,
            case_target,
            {
                "column_match_mode": "case_insensitive",
            },
            None,
            None,
        ),
        (
            "aggregate",
            base_source,
            base_target,
            {
                "aggregate_columns": ["amount"],
                "aggregate_tolerance": 0.01,
                "column_match_mode": "name",
            },
            None,
            "amount",
        ),
        (
            "aggregate",
            mapping_source,
            mapping_target,
            {
                "aggregate_columns": ["src_amount"],
                "aggregate_tolerance": 0.01,
                "column_match_mode": "mapping",
                "column_mapping": MAPPING,
            },
            None,
            "src_amount",
        ),
        (
            "aggregate",
            case_source,
            case_target,
            {
                "aggregate_columns": ["Amount"],
                "aggregate_tolerance": 0.01,
                "column_match_mode": "case_insensitive",
            },
            None,
            "amount",
        ),
        (
            "mixed",
            base_source,
            base_target,
            {
                "key_columns": ["id"],
                "hash_columns": ["id", "name", "amount"],
                "aggregate_columns": ["amount"],
                "aggregate_tolerance": 0.01,
                "hash_compare": True,
                "column_match_mode": "name",
            },
            "id",
            "amount",
        ),
        (
            "mixed",
            mapping_source,
            mapping_target,
            {
                "key_columns": ["src_id"],
                "hash_columns": ["src_id", "src_name", "src_amount"],
                "aggregate_columns": ["src_amount"],
                "aggregate_tolerance": 0.01,
                "hash_compare": True,
                "column_match_mode": "mapping",
                "column_mapping": MAPPING,
            },
            "src_id",
            "src_amount",
        ),
        (
            "mixed",
            case_source,
            case_target,
            {
                "key_columns": ["ID"],
                "hash_columns": ["ID", "Name", "Amount"],
                "aggregate_columns": ["Amount"],
                "aggregate_tolerance": 0.01,
                "hash_compare": True,
                "column_match_mode": "case_insensitive",
            },
            "id",
            "amount",
        ),
    ],
)
def test_all_compare_modes_and_column_match_modes_pass(
    compare_mode,
    source_func,
    target_func,
    kwargs,
    expected_key_col,
    expected_amount_col,
):
    result = compare_datasets(
        source_func(),
        target_func(),
        compare_mode=compare_mode,
        numeric_tolerance=0.01,
        **kwargs,
    )

    assert result["overall_status"] == "PASS"
    assert result["failed_sections"] == []
    assert result["compare_mode"] == compare_mode
    assert result["row_count"]["status"] == "PASS"
    assert result["schema"]["status"] == "PASS"

    if compare_mode in ("key", "mixed"):
        assert result["key_reconciliation"]["status"] == "PASS"
        assert result["value_comparison"]["status"] == "PASS"
        assert result["key_reconciliation"]["key_columns"] == [expected_key_col]

    if compare_mode in ("hash", "mixed"):
        assert result["hash_reconciliation"]["status"] == "PASS"

    if compare_mode in ("aggregate", "mixed"):
        assert result["aggregate_reconciliation"]["status"] == "PASS"
        assert result["aggregate_reconciliation"]["aggregate_columns"] == [expected_amount_col]

    if compare_mode == "mixed":
        assert result["key_based_hash_reconciliation"]["status"] == "PASS"


# ============================================================
# 2. Failure cases
# ============================================================

def test_row_count_fail():
    source = pd.DataFrame({
        "id": [1, 2, 3],
        "amount": [100, 200, 300],
    })

    target = pd.DataFrame({
        "id": [1, 2],
        "amount": [100, 200],
    })

    result = compare_datasets(
        source,
        target,
        compare_mode="key",
        key_columns=["id"],
    )

    assert result["overall_status"] == "FAIL"
    assert "row_count" in result["failed_sections"]
    assert result["row_count"]["source_rows"] == 3
    assert result["row_count"]["target_rows"] == 2
    assert result["row_count"]["difference"] == -1


def test_schema_fail_missing_column_in_target():
    source = pd.DataFrame({
        "id": [1, 2],
        "amount": [100, 200],
        "source_only": ["x", "y"],
    })

    target = pd.DataFrame({
        "id": [1, 2],
        "amount": [100, 200],
    })

    result = compare_datasets(
        source,
        target,
        compare_mode="key",
        key_columns=["id"],
    )

    assert result["overall_status"] == "FAIL"
    assert "schema" in result["failed_sections"]
    assert result["schema"]["missing_in_target"] == ["source_only"]
    assert result["schema"]["extra_in_target"] == []


def test_schema_fail_extra_column_in_target():
    source = pd.DataFrame({
        "id": [1, 2],
        "amount": [100, 200],
    })

    target = pd.DataFrame({
        "id": [1, 2],
        "amount": [100, 200],
        "target_only": ["x", "y"],
    })

    result = compare_datasets(
        source,
        target,
        compare_mode="key",
        key_columns=["id"],
    )

    assert result["overall_status"] == "FAIL"
    assert "schema" in result["failed_sections"]
    assert result["schema"]["missing_in_target"] == []
    assert result["schema"]["extra_in_target"] == ["target_only"]


def test_value_comparison_fail():
    source = pd.DataFrame({
        "id": [1, 2, 3],
        "name": ["A", "B", "C"],
        "amount": [100.0, 200.0, 300.0],
    })

    target = pd.DataFrame({
        "id": [1, 2, 3],
        "name": ["A", "Wrong", "C"],
        "amount": [100.0, 200.0, 300.0],
    })

    result = compare_datasets(
        source,
        target,
        compare_mode="key",
        key_columns=["id"],
    )

    assert result["overall_status"] == "FAIL"
    assert "value_comparison" in result["failed_sections"]

    name_result = next(
        r for r in result["value_comparison"]["columns"]
        if r["column"] == "name"
    )

    assert name_result["status"] == "FAIL"
    assert name_result["mismatch_count"] == 1
    assert name_result["sample_mismatches"][0]["id"] == 2
    assert name_result["sample_mismatches"][0]["name_source"] == "B"
    assert name_result["sample_mismatches"][0]["name_target"] == "Wrong"


def test_missing_and_extra_keys_fail():
    source = pd.DataFrame({
        "id": [1, 2, 3],
        "amount": [100, 200, 300],
    })

    target = pd.DataFrame({
        "id": [1, 2, 4],
        "amount": [100, 200, 400],
    })

    result = compare_datasets(
        source,
        target,
        compare_mode="key",
        key_columns=["id"],
    )

    assert result["overall_status"] == "FAIL"
    assert "key_reconciliation" in result["failed_sections"]
    assert result["key_reconciliation"]["missing_keys_in_target_count"] == 1
    assert result["key_reconciliation"]["extra_keys_in_target_count"] == 1
    assert result["key_reconciliation"]["missing_keys_sample"] == [{"id": 3}]
    assert result["key_reconciliation"]["extra_keys_sample"] == [{"id": 4}]


def test_duplicate_keys_fail():
    source = pd.DataFrame({
        "id": [1, 1, 2],
        "amount": [100, 100, 200],
    })

    target = pd.DataFrame({
        "id": [1, 2, 2],
        "amount": [100, 200, 200],
    })

    result = compare_datasets(
        source,
        target,
        compare_mode="key",
        key_columns=["id"],
    )

    assert result["overall_status"] == "FAIL"
    assert "key_reconciliation" in result["failed_sections"]
    assert result["key_reconciliation"]["source_duplicate_keys"] == 1
    assert result["key_reconciliation"]["target_duplicate_keys"] == 1


def test_hash_mode_fail_when_content_differs():
    source = pd.DataFrame({
        "id": [1, 2],
        "name": ["A", "B"],
    })

    target = pd.DataFrame({
        "id": [1, 2],
        "name": ["A", "Wrong"],
    })

    result = compare_datasets(
        source,
        target,
        compare_mode="hash",
    )

    assert result["overall_status"] == "FAIL"
    assert "hash_reconciliation" in result["failed_sections"]
    assert result["hash_reconciliation"]["status"] == "FAIL"
    assert result["hash_reconciliation"]["mismatch_hash_count"] == 2


def test_key_based_hash_fail_when_row_values_differ():
    source = pd.DataFrame({
        "id": [1, 2],
        "name": ["A", "B"],
        "amount": [100, 200],
    })

    target = pd.DataFrame({
        "id": [1, 2],
        "name": ["A", "Wrong"],
        "amount": [100, 200],
    })

    result = compare_datasets(
        source,
        target,
        compare_mode="mixed",
        key_columns=["id"],
        hash_compare=True,
    )

    assert result["overall_status"] == "FAIL"
    assert "value_comparison" in result["failed_sections"]
    assert "key_based_hash_reconciliation" in result["failed_sections"]
    assert result["key_based_hash_reconciliation"]["mismatch_hash_rows"] == 1


def test_aggregate_fail():
    source = pd.DataFrame({
        "id": [1, 2, 3],
        "amount": [100, 200, 300],
    })

    target = pd.DataFrame({
        "id": [1, 2, 3],
        "amount": [100, 200, 301],
    })

    result = compare_datasets(
        source,
        target,
        compare_mode="aggregate",
        aggregate_columns=["amount"],
        aggregate_tolerance=0.01,
    )

    assert result["overall_status"] == "FAIL"
    assert "aggregate_reconciliation" in result["failed_sections"]
    assert result["aggregate_reconciliation"]["status"] == "FAIL"
    assert result["aggregate_reconciliation"]["overall"][0]["source_value"] == 600.0
    assert result["aggregate_reconciliation"]["overall"][0]["target_value"] == 601.0
    assert result["aggregate_reconciliation"]["overall"][0]["difference"] == 1.0


# ============================================================
# 3. Numeric tolerance
# ============================================================

def test_numeric_tolerance_pass():
    source = pd.DataFrame({
        "id": [1],
        "amount": [100.001],
    })

    target = pd.DataFrame({
        "id": [1],
        "amount": [100.002],
    })

    result = compare_datasets(
        source,
        target,
        compare_mode="key",
        key_columns=["id"],
        numeric_tolerance=0.01,
    )

    assert result["overall_status"] == "PASS"
    assert result["value_comparison"]["status"] == "PASS"


def test_numeric_tolerance_fail():
    source = pd.DataFrame({
        "id": [1],
        "amount": [100.00],
    })

    target = pd.DataFrame({
        "id": [1],
        "amount": [100.02],
    })

    result = compare_datasets(
        source,
        target,
        compare_mode="key",
        key_columns=["id"],
        numeric_tolerance=0.01,
    )

    assert result["overall_status"] == "FAIL"
    assert "value_comparison" in result["failed_sections"]


def test_aggregate_tolerance_pass():
    source = pd.DataFrame({
        "id": [1, 2],
        "amount": [100.00, 200.00],
    })

    target = pd.DataFrame({
        "id": [1, 2],
        "amount": [100.00, 200.005],
    })

    result = compare_datasets(
        source,
        target,
        compare_mode="aggregate",
        aggregate_columns=["amount"],
        aggregate_tolerance=0.01,
    )

    assert result["overall_status"] == "PASS"
    assert result["aggregate_reconciliation"]["status"] == "PASS"


# ============================================================
# 4. compare_columns / hash_columns / aggregate_columns behavior
# ============================================================

def test_compare_columns_override_only_checks_selected_columns():
    source = pd.DataFrame({
        "id": [1, 2],
        "name": ["A", "B"],
        "amount": [100, 200],
    })

    target = pd.DataFrame({
        "id": [1, 2],
        "name": ["A", "B"],
        "amount": [999, 999],
    })

    result = compare_datasets(
        source,
        target,
        compare_mode="key",
        key_columns=["id"],
        compare_columns=["name"],
    )

    assert result["overall_status"] == "PASS"
    assert result["value_comparison"]["compare_columns"] == ["name"]
    assert len(result["value_comparison"]["columns"]) == 1
    assert result["value_comparison"]["columns"][0]["column"] == "name"


def test_compare_columns_override_detects_selected_column_failure():
    source = pd.DataFrame({
        "id": [1, 2],
        "name": ["A", "B"],
        "amount": [100, 200],
    })

    target = pd.DataFrame({
        "id": [1, 2],
        "name": ["Wrong", "B"],
        "amount": [100, 200],
    })

    result = compare_datasets(
        source,
        target,
        compare_mode="key",
        key_columns=["id"],
        compare_columns=["name"],
    )

    assert result["overall_status"] == "FAIL"
    assert "value_comparison" in result["failed_sections"]


def test_hash_columns_subset_pass_ignores_unselected_difference():
    source = pd.DataFrame({
        "id": [1, 2],
        "name": ["A", "B"],
        "amount": [100, 200],
    })

    target = pd.DataFrame({
        "id": [1, 2],
        "name": ["A", "B"],
        "amount": [999, 999],
    })

    result = compare_datasets(
        source,
        target,
        compare_mode="hash",
        hash_columns=["id", "name"],
    )

    assert result["overall_status"] == "PASS"
    assert result["hash_reconciliation"]["status"] == "PASS"


def test_hash_columns_subset_fail_when_selected_column_differs():
    source = pd.DataFrame({
        "id": [1, 2],
        "name": ["A", "B"],
        "amount": [100, 200],
    })

    target = pd.DataFrame({
        "id": [1, 2],
        "name": ["A", "Wrong"],
        "amount": [100, 200],
    })

    result = compare_datasets(
        source,
        target,
        compare_mode="hash",
        hash_columns=["id", "name"],
    )

    assert result["overall_status"] == "FAIL"
    assert "hash_reconciliation" in result["failed_sections"]


def test_key_based_hash_skipped_when_hash_columns_only_contains_key():
    source = pd.DataFrame({
        "id": [1, 2],
        "amount": [100, 200],
    })

    target = pd.DataFrame({
        "id": [1, 2],
        "amount": [100, 200],
    })

    result = compare_datasets(
        source,
        target,
        compare_mode="mixed",
        key_columns=["id"],
        hash_columns=["id"],
        hash_compare=True,
        aggregate_columns=["amount"],
    )

    assert result["overall_status"] == "PASS"
    assert result["key_based_hash_reconciliation"]["status"] == "SKIPPED"


def test_aggregate_skipped_when_no_aggregate_columns_in_mixed_mode():
    result = compare_datasets(
        base_source(),
        base_target(),
        compare_mode="mixed",
        key_columns=["id"],
    )

    assert result["overall_status"] == "PASS"
    assert result["aggregate_reconciliation"]["status"] == "SKIPPED"
    assert result["aggregate_reconciliation"]["reason"] == "No aggregate_columns provided"


# ============================================================
# 5. Null handling
# ============================================================

def test_both_null_values_are_considered_match():
    source = pd.DataFrame({
        "id": [1, 2],
        "name": ["A", None],
    })

    target = pd.DataFrame({
        "id": [1, 2],
        "name": ["A", None],
    })

    result = compare_datasets(
        source,
        target,
        compare_mode="key",
        key_columns=["id"],
    )

    assert result["overall_status"] == "PASS"


# ============================================================
# 6. Invalid input tests
# ============================================================

def test_invalid_compare_mode_raises_error():
    with pytest.raises(ValueError, match="compare_mode must be one of"):
        compare_datasets(
            base_source(),
            base_target(),
            compare_mode="invalid",
        )


def test_invalid_column_match_mode_raises_error():
    with pytest.raises(ValueError, match="column_match_mode must be one of"):
        compare_datasets(
            base_source(),
            base_target(),
            compare_mode="hash",
            column_match_mode="invalid",
        )


def test_key_mode_requires_key_columns():
    with pytest.raises(ValueError, match="key_columns is required"):
        compare_datasets(
            base_source(),
            base_target(),
            compare_mode="key",
        )


def test_mixed_mode_requires_key_columns():
    with pytest.raises(ValueError, match="key_columns is required"):
        compare_datasets(
            base_source(),
            base_target(),
            compare_mode="mixed",
        )


def test_compare_column_not_found_raises_error():
    with pytest.raises(ValueError, match="Compare column not found"):
        compare_datasets(
            base_source(),
            base_target(),
            compare_mode="key",
            key_columns=["id"],
            compare_columns=["missing_column"],
        )


def test_key_column_not_found_raises_error():
    with pytest.raises(ValueError, match="Key column not found"):
        compare_datasets(
            base_source(),
            base_target(),
            compare_mode="key",
            key_columns=["missing_id"],
        )


def test_hash_column_not_found_raises_error():
    with pytest.raises(ValueError, match="Hash column not found"):
        compare_datasets(
            base_source(),
            base_target(),
            compare_mode="hash",
            hash_columns=["missing_column"],
        )


def test_aggregate_column_not_found_raises_error():
    with pytest.raises(ValueError, match="Aggregate column not found"):
        compare_datasets(
            base_source(),
            base_target(),
            compare_mode="aggregate",
            aggregate_columns=["missing_column"],
        )


def test_mapping_mode_requires_column_mapping():
    with pytest.raises(ValueError, match="column_mapping is required"):
        compare_datasets(
            mapping_source(),
            mapping_target(),
            compare_mode="key",
            key_columns=["src_id"],
            column_match_mode="mapping",
        )


def test_mapping_mode_source_column_not_found_raises_error():
    with pytest.raises(ValueError, match="Mapped source column not found"):
        compare_datasets(
            mapping_source(),
            mapping_target(),
            compare_mode="key",
            key_columns=["src_id"],
            column_match_mode="mapping",
            column_mapping={
                "missing_src_id": "target_id",
            },
        )


def test_mapping_mode_target_column_not_found_raises_error():
    with pytest.raises(ValueError, match="Mapped target column not found"):
        compare_datasets(
            mapping_source(),
            mapping_target(),
            compare_mode="key",
            key_columns=["src_id"],
            column_match_mode="mapping",
            column_mapping={
                "src_id": "missing_target_id",
            },
        )


def test_case_insensitive_duplicate_source_column_raises_error():
    source = pd.DataFrame({
        "ID": [1],
        "id": [1],
    })

    target = pd.DataFrame({
        "id": [1],
    })

    with pytest.raises(ValueError, match="Duplicate source column after lower-case normalization"):
        compare_datasets(
            source,
            target,
            compare_mode="hash",
            column_match_mode="case_insensitive",
        )


def test_case_insensitive_duplicate_target_column_raises_error():
    source = pd.DataFrame({
        "id": [1],
    })

    target = pd.DataFrame({
        "ID": [1],
        "id": [1],
    })

    with pytest.raises(ValueError, match="Duplicate target column after lower-case normalization"):
        compare_datasets(
            source,
            target,
            compare_mode="hash",
            column_match_mode="case_insensitive",
        )


# ============================================================
# 7. Alignment metadata tests
# ============================================================

def test_mapping_alignment_metadata():
    result = compare_datasets(
        mapping_source(),
        mapping_target(),
        compare_mode="hash",
        column_match_mode="mapping",
        column_mapping=MAPPING,
    )

    assert result["alignment"]["column_match_mode"] == "mapping"
    assert result["alignment"]["column_mapping"] == MAPPING
    assert result["alignment"]["target_rename_map"] == {
        "target_id": "src_id",
        "target_name": "src_name",
        "target_amount": "src_amount",
    }


def test_case_insensitive_alignment_metadata():
    result = compare_datasets(
        case_source(),
        case_target(),
        compare_mode="hash",
        column_match_mode="case_insensitive",
    )

    assert result["alignment"]["column_match_mode"] == "case_insensitive"
    assert result["alignment"]["source_rename_map"] == {
        "ID": "id",
        "Name": "name",
        "Amount": "amount",
    }
    assert result["alignment"]["target_rename_map"] == {
        "id": "id",
        "name": "name",
        "amount": "amount",
    }

# ============================================================
# 8. exclude_columns behavior
# ============================================================

def test_exclude_columns_ignores_value_difference():
    source = pd.DataFrame({
        "id": [1, 2],
        "name": ["A", "B"],
        "load_time": ["2026-01-01", "2026-01-01"],
    })

    target = pd.DataFrame({
        "id": [1, 2],
        "name": ["A", "B"],
        "load_time": ["2026-01-02", "2026-01-02"],
    })

    result = compare_datasets(
        source,
        target,
        compare_mode="key",
        key_columns=["id"],
        exclude_columns=["load_time"],
    )

    assert result["overall_status"] == "PASS"
    assert result["excluded_columns"] == ["load_time"]
    assert result["value_comparison"]["compare_columns"] == ["name"]


def test_without_exclude_columns_value_difference_fails():
    source = pd.DataFrame({
        "id": [1, 2],
        "name": ["A", "B"],
        "load_time": ["2026-01-01", "2026-01-01"],
    })

    target = pd.DataFrame({
        "id": [1, 2],
        "name": ["A", "B"],
        "load_time": ["2026-01-02", "2026-01-02"],
    })

    result = compare_datasets(
        source,
        target,
        compare_mode="key",
        key_columns=["id"],
    )

    assert result["overall_status"] == "FAIL"
    assert "value_comparison" in result["failed_sections"]


def test_exclude_columns_removes_column_from_explicit_compare_columns():
    source = pd.DataFrame({
        "id": [1, 2],
        "name": ["A", "B"],
        "amount": [100, 200],
    })

    target = pd.DataFrame({
        "id": [1, 2],
        "name": ["A", "B"],
        "amount": [999, 999],
    })

    result = compare_datasets(
        source,
        target,
        compare_mode="key",
        key_columns=["id"],
        compare_columns=["name", "amount"],
        exclude_columns=["amount"],
    )

    assert result["overall_status"] == "PASS"
    assert result["value_comparison"]["compare_columns"] == ["name"]


def test_exclude_columns_works_with_hash_mode():
    source = pd.DataFrame({
        "id": [1, 2],
        "name": ["A", "B"],
        "load_time": ["old", "old"],
    })

    target = pd.DataFrame({
        "id": [1, 2],
        "name": ["A", "B"],
        "load_time": ["new", "new"],
    })

    result = compare_datasets(
        source,
        target,
        compare_mode="hash",
        exclude_columns=["load_time"],
    )

    assert result["overall_status"] == "PASS"
    assert result["hash_reconciliation"]["status"] == "PASS"
    assert result["hash_reconciliation"]["hash_columns"] == ["id", "name"]


def test_exclude_columns_removes_column_from_explicit_hash_columns():
    source = pd.DataFrame({
        "id": [1, 2],
        "name": ["A", "B"],
        "load_time": ["old", "old"],
    })

    target = pd.DataFrame({
        "id": [1, 2],
        "name": ["A", "B"],
        "load_time": ["new", "new"],
    })

    result = compare_datasets(
        source,
        target,
        compare_mode="hash",
        hash_columns=["id", "name", "load_time"],
        exclude_columns=["load_time"],
    )

    assert result["overall_status"] == "PASS"
    assert result["hash_reconciliation"]["hash_columns"] == ["id", "name"]


def test_exclude_columns_works_with_aggregate_mode():
    source = pd.DataFrame({
        "id": [1, 2],
        "amount": [100, 200],
        "audit_amount": [10, 20],
    })

    target = pd.DataFrame({
        "id": [1, 2],
        "amount": [100, 200],
        "audit_amount": [999, 999],
    })

    result = compare_datasets(
        source,
        target,
        compare_mode="aggregate",
        aggregate_columns=["amount", "audit_amount"],
        exclude_columns=["audit_amount"],
    )

    assert result["overall_status"] == "PASS"
    assert result["aggregate_reconciliation"]["aggregate_columns"] == ["amount"]


def test_aggregate_skipped_when_all_aggregate_columns_are_excluded():
    source = pd.DataFrame({
        "id": [1, 2],
        "audit_amount": [10, 20],
    })

    target = pd.DataFrame({
        "id": [1, 2],
        "audit_amount": [999, 999],
    })

    result = compare_datasets(
        source,
        target,
        compare_mode="aggregate",
        aggregate_columns=["audit_amount"],
        exclude_columns=["audit_amount"],
    )

    assert result["overall_status"] == "PASS"
    assert result["aggregate_reconciliation"]["status"] == "SKIPPED"
    assert result["aggregate_reconciliation"]["reason"] == "All aggregate_columns were excluded by exclude_columns"


def test_exclude_columns_works_with_mapping_mode():
    source = pd.DataFrame({
        "src_id": [1, 2],
        "src_name": ["A", "B"],
        "src_load_time": ["old", "old"],
    })

    target = pd.DataFrame({
        "target_id": [1, 2],
        "target_name": ["A", "B"],
        "target_load_time": ["new", "new"],
    })

    result = compare_datasets(
        source,
        target,
        compare_mode="key",
        key_columns=["src_id"],
        exclude_columns=["src_load_time"],
        column_match_mode="mapping",
        column_mapping={
            "src_id": "target_id",
            "src_name": "target_name",
            "src_load_time": "target_load_time",
        },
    )

    assert result["overall_status"] == "PASS"
    assert result["excluded_columns"] == ["src_load_time"]
    assert result["value_comparison"]["compare_columns"] == ["src_name"]


def test_exclude_columns_works_with_case_insensitive_mode():
    source = pd.DataFrame({
        "ID": [1, 2],
        "Name": ["A", "B"],
        "Load_Time": ["old", "old"],
    })

    target = pd.DataFrame({
        "id": [1, 2],
        "name": ["A", "B"],
        "load_time": ["new", "new"],
    })

    result = compare_datasets(
        source,
        target,
        compare_mode="key",
        key_columns=["ID"],
        exclude_columns=["Load_Time"],
        column_match_mode="case_insensitive",
    )

    assert result["overall_status"] == "PASS"
    assert result["excluded_columns"] == ["load_time"]
    assert result["value_comparison"]["compare_columns"] == ["name"]


def test_exclude_column_not_found_raises_error():
    with pytest.raises(ValueError, match="Exclude column not found"):
        compare_datasets(
            base_source(),
            base_target(),
            compare_mode="key",
            key_columns=["id"],
            exclude_columns=["missing_column"],
        )
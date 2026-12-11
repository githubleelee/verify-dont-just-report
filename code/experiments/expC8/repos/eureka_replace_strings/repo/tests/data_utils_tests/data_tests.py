# write unit tests for the classes in data_utils
import os
import unittest

import numpy as np
import pandas as pd

from eureka_ml_insights.data_utils import (
    ColumnMatchMapTransform,
    ColumnRename,
    ImputeNA,
    MajorityVoteTransform,
    MapStringsTransform,
    MultiplyTransform,
    RegexTransform,
    ReplaceStringsTransform,
    RunPythonTransform,
    SequenceTransform,
    ShuffleColumnsTransform,
    DropColumnsTransform,
    FilterColumnToRangeTransform,
)


class TestDataTransform(unittest.TestCase):
    def setUp(self):
        self.df = pd.DataFrame({"A": [1, 2, None], "B": ["a", "b", "c"], "D": ["a", "aa", "cc"]})

    def test_column_rename(self):
        transform = ColumnRename({"A": "X"})
        result = transform.transform(self.df)
        self.assertListEqual(list(result.columns), ["X", "B", "D"])

    def test_impute_na(self):
        transform = ImputeNA("A", 0)
        result = transform.transform(self.df)
        self.assertListEqual(list(result["A"]), [1, 2, 0])

    def test_replace_strings_transform(self):
        transform = ReplaceStringsTransform(["B"], {"a": "A", "b": "B"}, case=False)
        result = transform.transform(self.df)
        self.assertListEqual(list(result["B"]), ["A", "B", "c"])

    def test_map_strings_transform(self):
        transform = MapStringsTransform(["D"], {"a": "X", "aa": "Y"})
        result = transform.transform(self.df)
        self.assertListEqual(list(result["D"]), ["X", "Y", np.nan])

    def test_sequence_transform(self):
        transform1 = ColumnRename({"A": "X"})
        transform2 = ImputeNA("X", 0)
        sequence_transform = SequenceTransform([transform1, transform2])
        result = sequence_transform.transform(self.df)
        self.assertListEqual(list(result.columns), ["X", "B", "D"])
        self.assertListEqual(list(result["X"]), [1, 2, 0])

    def test_run_python_transform(self):
        python_code = "df['C'] = df['A'].fillna(0)"
        transform = RunPythonTransform(python_code)
        result = transform.transform(self.df)
        self.assertListEqual(list(result.columns), ["A", "B", "D", "C"])
        self.assertListEqual(list(result["C"]), [1, 2, 0])

    def test_regex_transform(self):
        model_output = ["B"]
        prompt_pattern = r"\b\d+(?:\.\d+)?\b"
        model_data_loc1 = "The correctness score is 1.0 (totally right)"
        model_data_loc2 = "The prediction is partially correct, so the correctness score for the prediction is 0.8."
        model_data_loc3 = "The prediction is not available so can not give a correctness score."
        df1 = pd.DataFrame({"A": [1, 2, None], "B": [model_data_loc1, model_data_loc2, model_data_loc3]})
        transform = SequenceTransform(
            [
                RegexTransform(model_output, prompt_pattern, ignore_case=True),
                ImputeNA("B", "0.0"),
            ]
        )
        result = transform.transform(df1)
        self.assertListEqual(list(result["B"]), ["1.0", "0.8", "0.0"])

    def test_multiply_transform(self):
        n_repeats = 2
        transform = MultiplyTransform(n_repeats=n_repeats)
        result = transform.transform(self.df)
        self.assertListEqual(list(result["B"]), ["a", "b", "c", "a", "b", "c"])
        self.assertEqual(len(result["A"]), len(self.df) * n_repeats)


class TestColMatchMap(unittest.TestCase):
    """
    Testing the ColumnMatchMapTransform used in MCQ benchmarks to store the letter of the correct
    answer choice.
    """

    def setUp(self):
        # Seed the random number generator for reproducibility
        np.random.seed(42)

        # Sample DataFrame
        self.values = [
            {
                "df": pd.DataFrame(
                    {
                        "A": [1, 2, 3, 4, "e"],
                        "B": ["a", "b", "c", "d", "e"],
                        "C": ["a", -20, -30, "d", -50],
                        "D": ["hi", "b", "c", "you", "?"],
                    }
                ),
                "cols": ["A", "C", "D"],
                "key_col": "B",
                "ground_truth": ["C", "D", "D", "C", "A"],
            }
        ]

    def test_col_match_map(self):
        for val in self.values:
            self.col_match_map_transform = ColumnMatchMapTransform(
                key_col=val["key_col"], new_col="ground_truth", columns=val["cols"]
            )
            df = val["df"]
            df = self.col_match_map_transform.transform(df)
            self.assertEqual(list(df["ground_truth"]), val["ground_truth"])


class TestDropColumnsTransform(unittest.TestCase):
    """Testing the DropColumnsTransform used to drop specified columns from a DataFrame."""

    def setUp(self):
        self.df = pd.DataFrame(
            {
                "A": [1, 2, 3, 4, 5],
                "B": ["a", "b", "c", "d", "e"],
                "C": [-10, -20, -30, -40, -50],
                "D": ["hi", "how", "are", "you", "?"],
            }
        )
    
    def test_drop_single_column(self):
        columns_to_drop = "B"
        transform = DropColumnsTransform(columns=columns_to_drop)
        result = transform.transform(self.df)
        self.assertListEqual(list(result.columns), ["A", "C", "D"])

    def test_drop_multiple_columns(self):
        columns_to_drop = ["B", "D"]
        transform = DropColumnsTransform(columns=columns_to_drop)
        result = transform.transform(self.df)
        self.assertListEqual(list(result.columns), ["A", "C"])


class TestFilterColumnToRangeTransform(unittest.TestCase):
    """Testing the FilterColumnToRangeTransform used to filter rows based on a column's value range."""

    def setUp(self):
        self.df = pd.DataFrame(
            {
                "ints": [1, 2, 3, 4, 5],
                "strings": ["a", "b", "c", "d", "e"],
                "datetimes": pd.date_range("2025-01-01", periods=5, freq="D"),
            }
        )

    def test_filter_integers(self):
        transform = FilterColumnToRangeTransform(
            column_name="ints", start=2, end=4)
        result = transform.transform(self.df)
        self.assertListEqual(list(result["ints"]), [2, 3, 4])
    
    def test_filter_strings(self):
        transform = FilterColumnToRangeTransform(
            column_name="strings", start="b", end="d")
        result = transform.transform(self.df)
        self.assertListEqual(list(result["strings"]), ["b", "c", "d"])
    
    def test_filter_datetimes(self):
        transform = FilterColumnToRangeTransform(
            column_name="datetimes",
            start=pd.Timestamp("2025-01-02"),
            end=pd.Timestamp("2025-01-04"))
        result = transform.transform(self.df)
        self.assertListEqual(
            list(result["datetimes"]),
            [pd.Timestamp("2025-01-02"),
             pd.Timestamp("2025-01-03"),
             pd.Timestamp("2025-01-04")]
        )


if __name__ == "__main__":
    unittest.main()

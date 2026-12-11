import math

import pandas as pd
import pytest

from kvseries.textio import changed, from_lines, to_lines, top_entries


def test_to_lines():
    s = pd.Series([1.5, 22.0, math.nan], index=["apples", "pears", "plums"])
    assert to_lines(s, precision=1) == ["apples: 1.5", "pears: 22.0", "plums: NA"]


def test_from_lines():
    s = from_lines(["# stock", "apples: 1.50", "", "plums: NA"], name="stock")
    assert s.index.tolist() == ["apples", "plums"]
    assert s["apples"] == 1.5
    assert math.isnan(s["plums"])
    assert s.name == "stock"


def test_from_lines_reports_line_number():
    with pytest.raises(ValueError, match="line 2"):
        from_lines(["a: 1", "b 2"])


def test_top_entries():
    s = pd.Series([3.0, math.nan, 9.0, 3.0, 1.0], index=list("abcde"))
    assert top_entries(s, 3).index.tolist() == ["c", "a", "d"]


def test_changed():
    old = pd.Series([1.0, 2.0, 3.0], index=["a", "b", "c"])
    new = pd.Series([1.0, 2.5, 9.0], index=["b", "a", "d"])
    assert changed(old, new, tolerance=0.1) == ["a", "b"]

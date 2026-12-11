import math

import pandas as pd

from plaintable.render import column_widths, format_cells, render, truncate


def test_format_cells_with_number_format():
    df = pd.DataFrame({"revenue": [1234.5, math.nan], "cost": [99.0, 10.25]})
    cells = format_cells(df, "{:,.2f}".format, na_rep="-")
    assert cells.to_dict("list") == {"revenue": ["1,234.50", "-"], "cost": ["99.00", "10.25"]}


def test_column_widths():
    cells = pd.DataFrame({"name": ["ab", "abcdef"], "n": ["1", "22"]})
    assert column_widths(cells) == {"name": 6, "n": 2}
    assert column_widths(cells, header=False) == {"name": 6, "n": 2}


def test_render_alignment():
    cells = pd.DataFrame({"item": ["tea", "coffee"], "qty": ["3", "12"]})
    assert render(cells, align={"qty": "right"}) == (
        "item    qty\n"
        "------  ---\n"
        "tea       3\n"
        "coffee   12"
    )


def test_render_without_header():
    cells = pd.DataFrame({"a": ["x", "yy"], "b": ["1", "2"]})
    assert render(cells, header=False, sep=" | ") == "x  | 1\nyy | 2"


def test_truncate():
    cells = pd.DataFrame({"a": ["short", "much too long"]})
    assert truncate(cells, 6)["a"].tolist() == ["short", "much ~"]

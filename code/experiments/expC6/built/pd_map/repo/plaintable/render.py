"""Plain-text rendering of DataFrames.

Rendering happens in two steps: ``format_cells`` turns every value into a
string, then ``render`` pads the strings into aligned columns.
"""
import pandas as pd

DEFAULT_NA = ""


def format_cells(df, formatter=str, na_rep=DEFAULT_NA):
    """Return a DataFrame of strings with the same shape, index and columns as ``df``.

    ``formatter`` is called with one cell value and returns its text. Missing
    cells are shown as ``na_rep``.
    """
    texts = df.apply(formatter)
    return texts.where(df.notna(), na_rep)


def column_widths(cells, header=True):
    """Width of each column of a string DataFrame, as ``{column: width}``."""
    widths = {}
    for col in cells.columns:
        longest = int(cells[col].str.len().max()) if len(cells) else 0
        widths[col] = max(longest, len(str(col))) if header else longest
    return widths


def _pad(text, width, align):
    if align == "right":
        return text.rjust(width)
    if align == "center":
        return text.center(width)
    return text.ljust(width)


def render(cells, align=None, header=True, sep="  "):
    """Join a string DataFrame into one aligned text block.

    ``align`` maps column names to ``"left"``, ``"right"`` or ``"center"``;
    unlisted columns are left-aligned.
    """
    align = align or {}
    widths = column_widths(cells, header=header)
    lines = []
    if header:
        lines.append(sep.join(_pad(str(c), widths[c], align.get(c, "left")) for c in cells.columns))
        lines.append(sep.join("-" * widths[c] for c in cells.columns))
    for _, row in cells.iterrows():
        lines.append(sep.join(_pad(row[c], widths[c], align.get(c, "left")) for c in cells.columns))
    return "\n".join(line.rstrip() for line in lines)


def truncate(cells, width, marker="~"):
    """Shorten strings longer than ``width`` to ``width`` characters ending in ``marker``."""
    if width <= len(marker):
        raise ValueError("width must be longer than the marker")
    out = cells.copy()
    for col in out.columns:
        text = out[col]
        long = text.str.len() > width
        out[col] = text.where(~long, text.str.slice(0, width - len(marker)) + marker)
    return out

"""``key: value`` text for labelled numeric Series.

Each line holds one entry: the index label, a separator and the value. Values
are written with a fixed number of decimals; missing values are written as
``NA``.
"""
import math

import pandas as pd

NA_TEXT = "NA"


def _format_value(value, precision):
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return NA_TEXT
    return f"{value:.{precision}f}"


def to_lines(series, sep=": ", precision=2):
    """Lines ``"<label><sep><value>"``, one per entry, in the order of the Series."""
    lines = []
    for label in series:
        lines.append(f"{label}{sep}{_format_value(series[label], precision)}")
    return lines


def from_lines(lines, sep=": ", name=None):
    """Parse lines written by ``to_lines`` back into a float Series.

    Blank lines and lines starting with ``#`` are skipped.
    """
    labels, values = [], []
    for number, raw in enumerate(lines, start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        label, found, text = line.partition(sep.strip())
        if not found:
            raise ValueError(f"line {number}: missing separator {sep.strip()!r}")
        text = text.strip()
        labels.append(label.strip())
        values.append(math.nan if text == NA_TEXT else float(text))
    return pd.Series(values, index=pd.Index(labels, dtype=object), dtype=float, name=name)


def top_entries(series, n=3):
    """The ``n`` largest entries, largest first; missing values are left out."""
    return series.dropna().sort_values(ascending=False, kind="stable").head(n)


def changed(old, new, tolerance=0.0):
    """Labels present in both Series whose values differ by more than ``tolerance``."""
    common = old.index.intersection(new.index, sort=False)
    diff = (old[common] - new[common]).abs()
    return diff[diff > tolerance].index.tolist()

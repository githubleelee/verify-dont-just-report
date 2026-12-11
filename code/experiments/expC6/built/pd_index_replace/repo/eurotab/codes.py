"""Country codes in statistics tables.

Tables from different publishers label rows with slightly different
two-letter country codes (Eurostat writes ``EL`` for Greece and ``UK`` for the
United Kingdom, ISO 3166 uses ``GR`` and ``GB``). These helpers bring row
labels to ISO codes so tables can be joined.
"""
import pandas as pd

ISO_ALIASES = {"EL": "GR", "UK": "GB"}

AGGREGATES = {"EU27_2020", "EA20", "EU28", "EEA"}

NAMES = {
    "AT": "Austria",
    "DE": "Germany",
    "FR": "France",
    "GB": "United Kingdom",
    "GR": "Greece",
    "IT": "Italy",
    "UA": "Ukraine",
}


def canonical_codes(index, aliases=ISO_ALIASES):
    """Return a copy of ``index`` in which every label found in ``aliases`` is
    replaced by its target; other labels are kept."""
    out = pd.Index(index)
    for old, new in aliases.items():
        out = out.str.replace(old, new, regex=False)
    return out


def drop_aggregates(df):
    """Rows of ``df`` whose label is not a multi-country aggregate."""
    return df.loc[~df.index.isin(AGGREGATES)]


def harmonise_index(df, aliases=ISO_ALIASES):
    """``df`` without aggregate rows and with ISO codes as row labels."""
    out = drop_aggregates(df).copy()
    out.index = canonical_codes(out.index, aliases)
    return out


def country_names(index):
    """English names for ISO codes; unknown codes are kept as they are."""
    return [NAMES.get(code, code) for code in index]


def missing_countries(index, expected):
    """Codes from ``expected`` that do not occur in ``index``, sorted."""
    present = set(index)
    return sorted(code for code in expected if code not in present)


def duplicated_codes(index):
    """Codes that occur more than once in ``index``, sorted."""
    idx = pd.Index(index)
    return sorted(set(idx[idx.duplicated()]))

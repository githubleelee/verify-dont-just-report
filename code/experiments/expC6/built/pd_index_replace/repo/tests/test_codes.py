import pandas as pd

from eurotab.codes import (
    canonical_codes,
    country_names,
    drop_aggregates,
    duplicated_codes,
    harmonise_index,
    missing_countries,
)


def test_canonical_codes_two_letter_labels():
    idx = pd.Index(["DE", "EL", "UK", "FR"])
    assert canonical_codes(idx).tolist() == ["DE", "GR", "GB", "FR"]


def test_canonical_codes_only_whole_labels():
    idx = pd.Index(["UK", "UKR", "EL", "BEL", "AT"])
    aliases = {"UK": "GB", "EL": "GR"}
    assert canonical_codes(idx, aliases).tolist() == ["GB", "UKR", "GR", "BEL", "AT"]


def test_drop_aggregates():
    df = pd.DataFrame({"pop": [83.1, 449.2, 10.4]}, index=["DE", "EU27_2020", "EL"])
    assert drop_aggregates(df).index.tolist() == ["DE", "EL"]


def test_harmonise_index():
    df = pd.DataFrame({"pop": [83.1, 449.2, 10.4]}, index=["DE", "EU27_2020", "EL"])
    out = harmonise_index(df)
    assert out.index.tolist() == ["DE", "GR"]
    assert out.loc["GR", "pop"] == 10.4
    assert df.index.tolist() == ["DE", "EU27_2020", "EL"]


def test_country_names():
    assert country_names(["GR", "XK"]) == ["Greece", "XK"]


def test_missing_and_duplicated_codes():
    idx = pd.Index(["DE", "FR", "DE", "AT"])
    assert missing_countries(idx, ["AT", "IT", "GR"]) == ["GR", "IT"]
    assert duplicated_codes(idx) == ["DE"]

import sys
from datetime import datetime, timedelta, timezone

import pytest

from redun.utils import (
    add_import_path,
    clear_import_paths,
    format_timedelta,
    format_timestamp,
    get_import_paths,
    merge_dicts,
)


def test_format_timestamp() -> None:
    """
    Ensure format_timestamp converts to local time before formatting.
    """
    timestamp = datetime(2024, 8, 27, 13, 1, 2, tzinfo=timezone.utc)
    assert format_timestamp(timestamp, timezone(timedelta(hours=2))) == "2024-08-27 15:01:02"
    assert format_timestamp(timestamp, timezone(timedelta(hours=-2))) == "2024-08-27 11:01:02"


@pytest.mark.parametrize(
    "dicts,expected",
    [
        # Base cases.
        ([], {}),
        ([{}], {}),
        ([{"a": 1}], {"a": 1}),
        # Combine keys.
        (
            [
                {"a": 1, "b": 2},
                {"b": 3, "c": 4},
            ],
            {"a": 1, "b": 3, "c": 4},
        ),
        (
            [{"a": 1, "b": 2}, {"b": 3, "c": 4}, {"d": 5}],
            {"a": 1, "b": 3, "c": 4, "d": 5},
        ),
        (
            [
                {"a": {"a1": 1}},
                {"a": {"a2": 2}},
            ],
            {"a": {"a1": 1, "a2": 2}},
        ),
        # Mix dict vs non-dict.
        (
            [
                {"a": {"b": 1}},
                {"a": 2},
                {"a": 3},
            ],
            {"a": 3},
        ),
    ],
)
def test_merge_dicts(dicts, expected) -> None:
    """
    Should be able to merge nested dictionaries together.
    """
    assert merge_dicts(dicts) == expected


def test_import_paths() -> None:
    """
    We should be able to prepend new import paths, retrieve them, clear them.
    """
    # New paths should prepend.
    original_paths = list(sys.path)
    add_import_path("mypath")
    add_import_path("mypath2")
    assert sys.path == ["mypath2", "mypath"] + original_paths

    # We should be able to retrieve just the redun paths.
    assert get_import_paths() == ["mypath2", "mypath"]

    # We should be able to clear redun paths.
    clear_import_paths()
    assert get_import_paths() == []


def test_format_timedelta() -> None:
    """
    format_timedelta should count whole days in the hours.
    """
    assert format_timedelta(timedelta(seconds=5, microseconds=120000)) == "0:00:05.12"
    assert format_timedelta(timedelta(hours=1, minutes=2, seconds=3)) == "1:02:03.00"
    assert format_timedelta(timedelta(hours=23, minutes=59, seconds=59)) == "23:59:59.00"
    assert format_timedelta(timedelta(hours=25)) == "25:00:00.00"
    assert format_timedelta(timedelta(days=2, minutes=5)) == "48:05:00.00"
    assert format_timedelta(timedelta(days=5)) == "120:00:00.00"

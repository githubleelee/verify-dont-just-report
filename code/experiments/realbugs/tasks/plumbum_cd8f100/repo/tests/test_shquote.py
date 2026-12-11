from __future__ import annotations

from plumbum.commands import shquote, shquote_list


def test_shquote_str():
    assert shquote("/tmp/file with spaces") == "'/tmp/file with spaces'"
    assert shquote("&&") == "'&&'"


def test_shquote_list_str():
    assert shquote_list(["/tmp/file with spaces", "&&"]) == [
        "'/tmp/file with spaces'",
        "'&&'",
    ]

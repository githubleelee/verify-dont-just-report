"""These test the utils.py functions."""

from __future__ import annotations

import os
import pathlib
from operator import neg as op_neg

import pytest

from natsort import utils


def test_do_decoding_decodes_bytes_string_to_unicode() -> None:
    assert type(utils.do_decoding(b"bytes", "ascii")) is str
    assert utils.do_decoding(b"bytes", "ascii") == "bytes"
    assert utils.do_decoding(b"bytes", "ascii") == b"bytes".decode("ascii")


def test_chain_functions_is_a_no_op_if_no_functions_are_given() -> None:
    x = 2345
    assert utils.chain_functions([])(x) is x


def test_chain_functions_does_one_function_if_one_function_is_given() -> None:
    x = "2345"
    assert utils.chain_functions([len])(x) == 4


def test_chain_functions_combines_functions_in_given_order() -> None:
    x = 2345
    assert utils.chain_functions([str, len, op_neg])(x) == -len(str(x))


def test_groupletters_gives_letters_with_lowercase_letter_transform_example() -> None:
    assert utils.groupletters("HELLO") == "hHeElLlLoO"
    assert utils.groupletters("hello") == "hheelllloo"


def test_sep_inserter_does_nothing_if_no_numbers_example() -> None:
    assert list(utils.sep_inserter(iter(["a", "b", "c"]), "")) == ["a", "b", "c"]
    assert list(utils.sep_inserter(iter(["a"]), "")) == ["a"]


def test_sep_inserter_does_nothing_if_only_one_number_example() -> None:
    assert list(utils.sep_inserter(iter(["a", 5]), "")) == ["a", 5]


def test_sep_inserter_inserts_separator_string_between_two_numbers_example() -> None:
    assert list(utils.sep_inserter(iter([5, 9]), "")) == ["", 5, "", 9]


def test_path_splitter_splits_path_string_by_sep_example() -> None:
    given = "/this/is/a/path"
    expected = (os.sep, "this", "is", "a", "path")
    assert tuple(utils.path_splitter(given)) == tuple(expected)
    assert tuple(utils.path_splitter(pathlib.Path(given))) == tuple(expected)


@pytest.mark.parametrize("given", [".", "./", "./././", ".\\"])
def test_path_splitter_handles_dot_properly(given: str) -> None:
    # https://github.com/SethMMorton/natsort/issues/142
    expected = (os.path.normpath(given),)
    assert tuple(utils.path_splitter(given)) == expected
    assert tuple(utils.path_splitter(pathlib.Path(given))) == expected


@pytest.mark.parametrize(
    ("given", "expected"),
    [
        (
            "/this/is/a/path/file.x1.10.tar.gz",
            (os.sep, "this", "is", "a", "path", "file.x1.10", ".tar", ".gz"),
        ),
        (
            "/this/is/a/path/file.x1.10.tar",
            (os.sep, "this", "is", "a", "path", "file.x1.10", ".tar"),
        ),
        (
            "/this/is/a/path/file.x1.threethousand.tar",
            (os.sep, "this", "is", "a", "path", "file.x1.threethousand", ".tar"),
        ),
    ],
)
def test_path_splitter_splits_path_string_by_sep_and_removes_extension_example(
    given: str,
    expected: tuple[str, ...],
) -> None:
    assert tuple(utils.path_splitter(given)) == tuple(expected)


@pytest.mark.parametrize(
    ("given", "expected"),
    [
        ("img.jpg_backup.jpg", ("img.jpg_backup", ".jpg")),
        ("backup.tar.gz_old.tar.gz", ("backup.tar.gz_old", ".tar", ".gz")),
        ("a.tar_v1.0.tar", ("a.tar_v1.0", ".tar")),
        (".jpg.jpg", (".jpg", ".jpg")),
        ("směs.png_kopie.png", ("směs.png_kopie", ".png")),
        ("dir.jpg/img.jpg_backup.jpg", ("dir.jpg", "img.jpg_backup", ".jpg")),
    ],
)
def test_path_splitter_only_removes_extension_from_end(
    given: str,
    expected: tuple[str, ...],
) -> None:
    # The extension text may also appear earlier in the path - only the
    # trailing occurrence is an extension.
    assert tuple(utils.path_splitter(given)) == expected
    assert tuple(utils.path_splitter(pathlib.Path(given))) == expected


def test_path_splitter_keeps_distinct_names_distinct() -> None:
    with_inner_extension = tuple(utils.path_splitter("img.jpg_backup.jpg"))
    without = tuple(utils.path_splitter("img_backup.jpg"))
    assert with_inner_extension != without


def test_path_splitter_treat_base_false_ignores_repeated_extension() -> None:
    given = "img.jpg_backup.jpg"
    assert tuple(utils.path_splitter(given, treat_base=False)) == (given,)

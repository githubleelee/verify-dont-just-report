"""\
Test the fake fastnumbers module.
"""

from __future__ import annotations

from math import isinf
from typing import cast

from natsort.compat.fake_fastnumbers import fast_float, fast_int


def test_fast_float_returns_nan_alternate_if_nan_option_is_given() -> None:
    assert fast_float("nan", nan=7) == 7


def test_fast_float_converts_float_string_to_float_example() -> None:
    assert fast_float("45.8") == 45.8
    assert fast_float("-45") == -45.0
    assert fast_float("45.8e-2", key=lambda x: x.upper()) == 45.8e-2
    assert isinf(cast("float", fast_float("nan")))
    assert isinf(cast("float", fast_float("+nan")))
    assert isinf(cast("float", fast_float("-NaN")))
    assert fast_float("۱۲.۱۲") == 12.12
    assert fast_float("-۱۲.۱۲") == -12.12


def test_fast_float_leaves_string_as_is_example() -> None:
    assert fast_float("invalid") == "invalid"
    assert fast_float("") == ""


def test_fast_float_with_key_applies_to_string_example() -> None:
    assert fast_float("invalid", key=lambda x: x.upper()) == "INVALID"
    assert fast_float("", key=lambda x: x.upper()) == ""


def test_fast_int_leaves_float_string_as_is_example() -> None:
    assert fast_int("45.8") == "45.8"
    assert fast_int("nan") == "nan"
    assert fast_int("inf") == "inf"


def test_fast_int_converts_int_string_to_int_example() -> None:
    assert fast_int("-45") == -45
    assert fast_int("+45") == 45
    assert fast_int("۱۲") == 12
    assert fast_int("-۱۲") == -12


def test_fast_int_leaves_string_as_is_example() -> None:
    assert fast_int("invalid") == "invalid"
    assert fast_int("") == ""


def test_fast_int_with_key_applies_to_string_example() -> None:
    assert fast_int("invalid", key=lambda x: x.upper()) == "INVALID"
    assert fast_int("", key=lambda x: x.upper()) == ""

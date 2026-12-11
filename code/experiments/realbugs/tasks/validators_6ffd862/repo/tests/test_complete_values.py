"""Validate complete MAC addresses."""

from typing import Callable

import pytest

from validators import ValidationError, mac_address


@pytest.mark.parametrize(
    "validate,value",
    [
        (mac_address, "01:23:45:67:ab:CD"),
        (mac_address, "01-23-45-67-ab-CD"),
    ],
)
@pytest.mark.parametrize("suffix", ["", "\n", "\r\n", " ", "\nextra"])
def test_complete_identifier(validate: Callable[[str], object], value: str, suffix: str):
    """Accept the identifier alone and reject any trailing characters."""
    if suffix:
        assert isinstance(validate(value + suffix), ValidationError)
    else:
        assert validate(value) is True

from __future__ import annotations

__lazy_modules__ = {
    "shlex",
}

import shlex
import typing

if typing.TYPE_CHECKING:
    from collections.abc import Sequence
    from typing import Any

__all__ = (
    "RedirectionError",
    "shquote",
    "shquote_list",
)


def __dir__() -> list[str]:
    return list(__all__)


class RedirectionError(Exception):
    """Raised when an attempt is made to redirect an process' standard handle,
    which was already redirected to/from a file"""


# ===================================================================================================
# Utilities
# ===================================================================================================
def shquote(text: Any) -> str:
    """Quotes the given text with shell escaping (assumes as syntax similar to ``sh``)"""
    text = str(text)
    return shlex.quote(text)


def shquote_list(seq: Sequence[Any]) -> list[str]:
    return [shquote(item) for item in seq]

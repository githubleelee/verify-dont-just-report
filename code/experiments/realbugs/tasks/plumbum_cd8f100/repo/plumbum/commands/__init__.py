from __future__ import annotations

__lazy_modules__ = {
    "plumbum.commands.base",
}

from plumbum.commands.base import (
    shquote,
    shquote_list,
)

__all__ = (
    "shquote",
    "shquote_list",
)


def __dir__() -> list[str]:
    return list(__all__)

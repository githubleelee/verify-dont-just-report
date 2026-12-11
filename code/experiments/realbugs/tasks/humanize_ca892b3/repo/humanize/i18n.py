"""English-only translation stubs."""

from __future__ import annotations


def _gettext(message: str) -> str:
    return message


def _ngettext(message: str, plural: str, num: int) -> str:
    return message if num == 1 else plural


def _gettext_noop(message: str) -> str:
    return message


def _ngettext_noop(singular: str, plural: str) -> tuple[str, str]:
    return singular, plural


def thousands_separator() -> str:
    return ","


def decimal_separator() -> str:
    return "."

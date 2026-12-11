import inspect
import json
import re
import sys
from collections import defaultdict
from collections.abc import Callable, Iterator
from datetime import datetime, timedelta, timezone, tzinfo
from functools import lru_cache, wraps
from typing import (
    Optional,
    TypeVar,
    cast,
)

T = TypeVar("T")

# Additional python import paths added by user.
_redun_import_paths: list[str] = []


def str2bool(text: str) -> bool:
    """
    Parse a string into a bool.
    """
    text = text.lower()
    if text == "true":
        return True
    elif text == "false":
        return False
    else:
        raise ValueError(f"Cannot parse bool: '{text}'")


def add_import_path(path: str) -> None:
    """
    Add a path to the python import paths.
    """
    # Record redun import path.
    _redun_import_paths.insert(0, path)

    safe_path = path if path != "." else ""
    sys.path.insert(0, safe_path)


def get_import_paths() -> list[str]:
    """
    Returns extra import paths that have been added.
    """
    return _redun_import_paths


def clear_import_paths() -> None:
    """
    Clear all extra python import paths.
    """
    _redun_import_paths[:] = []


def trim_string(text: str, max_length: int = 200, ellipsis: str = "...") -> str:
    """
    If text is longer than max_length then return a trimmed string.
    """
    assert max_length >= len(ellipsis)
    if len(text) > max_length:
        return text[: max_length - len(ellipsis)] + ellipsis
    else:
        return text


def merge_dicts(dicts: list[T]) -> T:
    """
    Merge a list of (nested) dicts into a single dict.
    .. code-block:: python
        assert merge_dicts([
            {"a": 1, "b": 2},
            {"b": 3, "c": 4},
        ]) == {"a": 1, "b": 3, "c": 4}
        assert merge_dicts([
            {"a": {"a1": 1}},
            {"a": {"a2": 2}}
        ]) == {"a": {"a1": 1, "a2": 2}}
    """
    if len(dicts) == 1:
        return dicts[0]

    elif any(not isinstance(dct, dict) for dct in dicts):
        # For non-dicts, last value takes precedence.
        return dicts[-1]

    else:
        # Group by keys.
        key2values = defaultdict(list)
        for dct in dicts:
            # At this point, we can safely assume dct has type dict, so use cast.
            for key, value in cast(dict, dct).items():
                key2values[key].append(value)

        # Recursively merge values.
        return cast(T, {key: merge_dicts(values) for key, values in key2values.items()})


def json_cache_key(args: tuple, kwargs: dict) -> str:
    """
    Returns a cache key for arguments that are JSON compatible.
    """
    return json.dumps([args, kwargs], sort_keys=True)


class CacheArgs:
    """
    Arguments for a cached function.
    """

    def __init__(self, cache_key, args, kwargs):
        self.cache_key = cache_key
        self.args = args
        self.kwargs = kwargs

    def __hash__(self):
        """
        The normal @lru_cache will call this to build a cache key, so we
        can inject custom cache key (e.g. json_cache_key) here.
        """
        return hash(self.cache_key(self.args, self.kwargs))


def lru_cache_custom(maxsize: int, cache_key=lambda x: x):
    """
    LRU cache with custom cache key.
    """

    @lru_cache(maxsize=maxsize)
    def call_func(func: Callable[..., T], args: CacheArgs) -> T:
        return func(*args.args, **args.kwargs)

    def deco(func):
        @wraps(func)
        def wrapped(*args, **kwargs):
            return call_func(func, CacheArgs(cache_key, args, kwargs))

        return wrapped

    return deco


def get_func_source(func: Callable) -> str:
    """
    Return the source code for a function.
    """
    source = inspect.getsource(func)

    # Try to trim away the decorators.
    lines = source.split("\n")
    for i, line in enumerate(lines):
        if re.match(r"^ *def ", line):
            return "\n".join(lines[i:])

    return source


def utcnow() -> datetime:
    """
    Returns the current timestamp in UTC timezone.
    """
    return datetime.now(timezone.utc)


def format_timestamp(timestamp: datetime, tz: Optional[tzinfo] = None) -> str:
    """
    Returns a timestamp as a local time string.

    If tz is given, use it as the local timezone, otherwise use system local timezone.
    """
    return timestamp.astimezone(tz).strftime("%Y-%m-%d %H:%M:%S")


def format_timedelta(duration: timedelta) -> str:
    """
    Format timedelta as a string.
    """
    hours, remainder_seconds = divmod(duration.seconds, 3600)
    minutes, seconds = divmod(remainder_seconds, 60)
    centiseconds = int(duration.microseconds / 10000)
    return "{}:{:02}:{:02}.{:02}".format(
        hours,
        minutes,
        seconds,
        centiseconds,
    )


def format_table(table: list[list], justs: str, min_width: int = 0) -> Iterator[str]:
    """
    Format table with justified columns.
    """
    assert len(justs) == len(table[0])

    # Convert to strings.
    table = [[str(cell) for cell in row] for row in table]

    column_widths = [
        max(max(len(table[i][j]) for i in range(len(table))), min_width)
        for j in range(len(table[0]))
    ]

    def justify(text, just, width):
        if just == "l":
            return text.ljust(width)
        elif just == "r":
            return text.rjust(width)
        raise NotImplementedError(just)

    for i, row in enumerate(table):
        if i == 1:
            yield ""
        yield " ".join(
            justify(cell, just, width) for cell, just, width in zip(row, justs, column_widths)
        )

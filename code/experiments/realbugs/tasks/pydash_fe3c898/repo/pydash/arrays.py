"""
Functions that operate on lists.

.. versionadded:: 1.0.0
"""

from __future__ import annotations

import typing as t


__all__ = (
    "chunk",
    "initial",
    "push",
    "reverse",
    "shift",
    "slice_",
    "split_at",
    "tail",
    "unshift",
)

T = t.TypeVar("T")
T2 = t.TypeVar("T2")
SequenceT = t.TypeVar("SequenceT", bound=t.Sequence[t.Any])


def chunk(array: t.Sequence[T], size: int = 1) -> t.List[t.Sequence[T]]:
    """
    Creates a list of elements split into groups the length of `size`. If `array` can't be split
    evenly, the final chunk will be the remaining elements.

    Args:
        array: List to chunk.
        size: Chunk size. Defaults to ``1``.

    Returns:
        New list containing chunks of `array`.

    Example:

        >>> chunk([1, 2, 3, 4, 5], 2)
        [[1, 2], [3, 4], [5]]

    .. versionadded:: 1.1.0
    """
    # Lodash returns [] when size < 1; avoid ZeroDivisionError on size=0.
    if size < 1:
        return []
    chunks = (len(array) + size - 1) // size
    return [array[i * size : (i + 1) * size] for i in range(chunks)]


def initial(array: t.Sequence[T]) -> t.Sequence[T]:
    """
    Return all but the last element of `array`.

    Args:
        array: List to process.

    Returns:
        Initial part of `array`.

    Example:

        >>> initial([1, 2, 3, 4])
        [1, 2, 3]

    .. versionadded:: 1.0.0
    """
    return array[:-1]


def pop(array: t.List[T], index: int = -1) -> T:
    """
    Remove element of array at `index` and return element.

    Args:
        array: List to pop from.
        index: Index to remove element from. Defaults to ``-1``.

    Returns:
        Value at `index`.

    Warning:
        `array` is modified in place.

    Example:

        >>> array = [1, 2, 3, 4]
        >>> item = pop(array)
        >>> item
        4
        >>> array
        [1, 2, 3]
        >>> item = pop(array, index=0)
        >>> item
        1
        >>> array
        [2, 3]

    .. versionadded:: 2.2.0
    """
    return array.pop(index)


def push(array: t.List[T], *items: T2) -> t.List[t.Union[T, T2]]:
    """
    Push items onto the end of `array` and return modified `array`.

    Args:
        array: List to push to.
        items: Items to append.

    Returns:
        Modified `array`.

    Warning:
        `array` is modified in place.

    Example:

        >>> array = [1, 2, 3]
        >>> push(array, 4, 5, [6])
        [1, 2, 3, 4, 5, [6]]

    .. versionadded:: 2.2.0

    .. versionchanged:: 4.0.0
        Removed alias ``append``.
    """
    for item in items:
        array.append(item)  # type: ignore
    return array  # type: ignore


def reverse(array: SequenceT) -> SequenceT:
    """
    Return `array` in reverse order.

    Args:
        array: Object to process.

    Returns:
        Reverse of object.

    Example:

        >>> reverse([1, 2, 3, 4])
        [4, 3, 2, 1]

    .. versionadded:: 2.2.0
    """
    # NOTE: Using this method to reverse object since it works for both lists and strings.
    return array[::-1]  # type: ignore


def shift(array: t.List[T]) -> T:
    """
    Remove the first element of `array` and return it.

    Args:
        array: List to shift.

    Returns:
        First element of `array`.

    Warning:
        `array` is modified in place.

    Example:

        >>> array = [1, 2, 3, 4]
        >>> item = shift(array)
        >>> item
        1
        >>> array
        [2, 3, 4]

    .. versionadded:: 2.2.0
    """
    return pop(array, 0)


def slice_(array: SequenceT, start: int = 0, end: t.Union[int, None] = None) -> SequenceT:
    """
    Slices `array` from the `start` index up to, but not including, the `end` index.

    Args:
        array: Array to slice.
        start: Start index. Defaults to ``0``.
        end: End index. Defaults to selecting the value at ``start`` index.

    Returns:
        Sliced list.

    Example:

        >>> slice_([1, 2, 3, 4])
        [1]
        >>> slice_([1, 2, 3, 4], 1)
        [2]
        >>> slice_([1, 2, 3, 4], 1, 3)
        [2, 3]

    .. versionadded:: 1.1.0
    """
    if end is None:
        end = (start + 1) if start >= 0 else (len(array) + start + 1)

    return array[start:end]  # type: ignore


def split_at(array: t.Sequence[T], index: int) -> t.List[t.Sequence[T]]:
    """
    Returns a list of two lists composed of the split of `array` at `index`.

    Args:
        array: List to split.
        index: Index to split at.

    Returns:
        Split list.

    Example:

        >>> split_at([1, 2, 3, 4], 2)
        [[1, 2], [3, 4]]

    .. versionadded:: 2.0.0
    """
    return [array[:index], array[index:]]


def tail(array: t.Sequence[T]) -> t.Sequence[T]:
    """
    Return all but the first element of `array`.

    Args:
        array: List to process.

    Returns:
        Rest of the list.

    Example:

        >>> tail([1, 2, 3, 4])
        [2, 3, 4]

    .. versionadded:: 1.0.0

    .. versionchanged:: 4.0.0
        Renamed from ``rest`` to ``tail``.
    """
    return array[1:]


def unshift(array: t.List[T], *items: T2) -> t.List[t.Union[T, T2]]:
    """
    Insert the given elements at the beginning of `array` and return the modified list.

    Args:
        array: List to modify.
        items: Items to insert.

    Returns:
        Modified list.

    Warning:
        `array` is modified in place.

    Example:

        >>> array = [1, 2, 3, 4]
        >>> unshift(array, -1, -2)
        [-1, -2, 1, 2, 3, 4]
        >>> array
        [-1, -2, 1, 2, 3, 4]

    .. versionadded:: 2.2.0
    """
    for item in reverse(items):
        array.insert(0, item)  # type: ignore

    return array  # type: ignore

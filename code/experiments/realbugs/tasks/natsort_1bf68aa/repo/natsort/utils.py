"""
Utilities and definitions for natsort.

SOME CONVENTIONS USED IN THIS FILE.

1 - Factory Functions

Most of the logic of natsort revolves around factory functions
that create branchless transformation functions. For example, rather
than making a string transformation function that has an if
statement to determine whether or not to perform .lowercase() at
runtime for each element to transform, there is a string transformation
factory function that will return a function that either calls
.lowercase() or does nothing. In this way, all the branches and
decisions are taken care of once, up front. In addition to a slight
speed improvement, this provides a more extensible infrastructure.

Each of these factory functions will end with the suffix "_factory"
to indicate that they themselves return a function.

2 - Keyword Parameters For Local Scope

Many of the closures that are created by the factory functions
have signatures similar to the following

    >>> def factory(parameter):
    ...     val = "yes" if parameter else "no"
    ...
    ...     def closure(x, _val=val):
    ...         return "{} {}".format(_val, x)
    ...
    ...     return closure

The variable value is passed as the default to a keyword argument.
This is a micro-optimization
that ensures "val" is a local variable instead of global variable
and thus has a slightly improved performance at runtime.

"""

from __future__ import annotations

import re
from collections.abc import Iterable, Iterator
from functools import partial, reduce
from itertools import chain as ichain
from operator import methodcaller
from pathlib import PurePath
from re import Match
from typing import (
    Any,
    Callable,
    Union,
    cast,
    overload,
)

StrOrBytes = Union[str, bytes]

StrToStr = Callable[[str], str]
AnyCall = Callable[[Any], Any]

PathArg = Union[str, PurePath]
MatchFn = Callable[[str], Union[Match[str], None]]


def _no_op(x: Any) -> Any:  # noqa: ANN401
    """Return the input as-is and do nothing else."""
    return x


def sep_inserter(iterator: Iterator[Any], sep: StrOrBytes) -> Iterator[Any]:
    """
    Insert '' between numbers in an iterator.

    Parameters
    ----------
    iterator
        The iterator on which to operate.
    sep : str
        The string character to be inserted between adjacent numeric objects.

    Yields
    ------
    The values of *iterator* in order, with *sep* inserted where adjacent
    elements are numeric. If the first element in the input is numeric
    then *sep* will be the first value yielded.

    """
    try:
        # Get the first element. A StopIteration indicates an empty iterator.
        # Since we are controlling the types of the input, 'type' is used
        # instead of 'isinstance' for the small speed advantage it offers.
        types = (int, float)
        first = next(iterator)
        if type(first) in types:
            yield sep
        yield first

        # Now, check if pair of elements are both numbers. If so, add ''.
        second = next(iterator)
        if type(first) in types and type(second) in types:
            yield sep
        yield second

        # Now repeat in a loop.
        for x in iterator:
            first, second = second, x
            if type(first) in types and type(second) in types:
                yield sep
            yield second
    except StopIteration:
        # Catch StopIteration per deprecation in PEP 479:
        # "Change StopIteration handling inside generators"
        return


lower_function: StrToStr = cast("StrToStr", methodcaller("casefold"))


# noinspection PyIncorrectDocstring
def groupletters(x: str, _low: StrToStr = lower_function) -> str:
    """
    Double all characters, making doubled letters lowercase.

    Parameters
    ----------
    x : str
        The sting to modify.

    Returns
    -------
    str

    Examples
    --------
        >>> groupletters("Apple")
        'aAppppllee'

    """
    return "".join(ichain.from_iterable((_low(y), y) for y in x))


def chain_functions(functions: Iterable[AnyCall]) -> AnyCall:
    """
    Chain a list of single-argument functions together and return.

    The functions are applied in list order, and the output of the
    previous functions is passed to the next function.

    Parameters
    ----------
    functions : list
        A list of single-argument functions to chain together.

    Returns
    -------
    func : callable
        A single argument function.

    Examples
    --------
    Chain several functions together!

        >>> funcs = [lambda x: x * 4, len, lambda x: x + 5]
        >>> func = chain_functions(funcs)
        >>> func("hey")
        17

    """
    functions = list(functions)
    if not functions:
        return _no_op
    if len(functions) == 1:
        return functions[0]
    # See https://stackoverflow.com/a/39123400/1399279
    return partial(reduce, lambda res, f: f(res), functions)


@overload
def do_decoding(s: bytes, encoding: str) -> str: ...


@overload
def do_decoding(s: Any, encoding: str) -> Any: ...  # noqa: ANN401


def do_decoding(s: Any, encoding: str) -> Any:
    """
    Decode a *bytes* object, or return the object as-is.

    Parameters
    ----------
    s : bytes | object
        The object to decode if it is *bytes*.
    encoding : str
        The encoding to use to decode *s*.

    Returns
    -------
    decoded
        *str* if *s* was *bytes* and the decoding was successful.
        *s* if *s* was not *bytes*.

    """
    if isinstance(s, bytes):
        return s.decode(encoding)
    return s


# noinspection PyIncorrectDocstring
def path_splitter(
    s: PathArg,
    *,
    treat_base: bool = True,
    _d_match: MatchFn = re.compile(r"\.\d").match,
) -> Iterator[str]:
    """
    Split a string into its path components.

    Assumes a string is a path or is path-like.

    Parameters
    ----------
    s : str | pathlib.Path
        The path to split.
    treat_base: bool, optional
        If True, treat the base of component of the file path as
        special and split off extensions. If False, do not do this.
        The default is True.

    Returns
    -------
    split : tuple
        The path split by directory components and extensions.

    Examples
    --------
        >>> tuple(path_splitter("this/thing.ext"))
        ('this', 'thing', '.ext')

    """
    if not isinstance(s, PurePath):
        s = PurePath(s)

    # Split the path into parts.
    try:
        *path_parts, base = s.parts
    except ValueError:
        path_parts = []
        base = str(s)

    suffixes = []
    if treat_base:
        # Now, split off the file extensions until
        #  - we reach a decimal number at the beginning of the suffix
        #  - more than two suffixes have been seen
        #  - a suffix is more than five characters (including leading ".")
        #  - there are no more extensions
        suffix_threshold = 5
        for i, suffix in enumerate(reversed(PurePath(base).suffixes)):
            if _d_match(suffix) or i > 1 or len(suffix) > suffix_threshold:
                break
            suffixes.append(suffix)
        suffixes.reverse()

    # Remove the suffixes from the base component
    base = base.replace("".join(suffixes), "")
    base_component = [base] if base else []

    # Join all path comonents in an iterator
    return filter(None, ichain(path_parts, base_component, suffixes))

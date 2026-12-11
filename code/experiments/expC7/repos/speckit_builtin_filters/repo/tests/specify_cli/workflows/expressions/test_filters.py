"""Filter table: arity, registration, evaluation and handler adaptation."""

from __future__ import annotations

import pytest

from specify_cli.workflows.base import StepContext
from specify_cli.workflows.expressions import (
    BUILTIN_FILTERS,
    FILTER_TABLE,
    _REGISTERED_FILTERS,
    format_filter_usage,
    register_custom_filter,
    unregister_custom_filter,
    unregister_custom_filters,
)

pytestmark = pytest.mark.usefixtures("reset_custom_functions")

BUILTIN_NAMES = (
    "default", "join", "map", "contains", "split",
    "from_json", "upper", "lower", "length", "to_json",
)
BUILTIN_LIST = (
    "default or default('x'), join('sep'), map('attr'), contains('s'), "
    "split('sep'), from_json, upper, lower, length, or to_json"
)


def ctx(**inputs):
    return StepContext(inputs=inputs)


def reg(name, function=lambda value: value, minimum=0, maximum=0):
    register_custom_filter(name, function, minimum, maximum)


# -- Arity refactor: built-in behaviour and messages are unchanged -----------


class TestBuiltinFiltersUnchanged:
    def test_builtin_snapshot_and_registered_names(self):
        assert tuple(BUILTIN_FILTERS) == BUILTIN_NAMES
        assert _REGISTERED_FILTERS == BUILTIN_NAMES
        assert {n: (s.min_args, s.max_args) for n, s in BUILTIN_FILTERS.items()} == {
            "default": (0, 1), "join": (1, 1), "map": (1, 1), "contains": (1, 1),
            "split": (1, 1), "from_json": (0, 0), "upper": (0, 0),
            "lower": (0, 0), "length": (0, 0), "to_json": (0, 0),
        }

    def test_builtin_snapshot_is_read_only(self):
        with pytest.raises(TypeError):
            BUILTIN_FILTERS["x"] = BUILTIN_FILTERS["upper"]  # type: ignore[index]


# -- Usage formatter ----------------------------------------------------------


class TestUsageFormatter:
    @pytest.mark.parametrize(
        ("minimum", "maximum", "expected"),
        [
            (0, 0, "f"),
            (0, 1, "f or f('x')"),
            (1, 1, "f('arg1')"),
            (1, 2, "f(arg1, arg2)"),
            (2, 3, "f(arg1, arg2, arg3)"),
            (0, 2, "f or f(arg1, arg2)"),
        ],
    )
    def test_generic_placeholders(self, minimum, maximum, expected):
        assert format_filter_usage("f", minimum, maximum) == expected


    def test_builtin_usage_overrides_stay_hand_written(self):
        assert BUILTIN_FILTERS["map"].usage == "map('attr')"
        assert BUILTIN_FILTERS["default"].usage == "default or default('x')"


# -- Registration API ---------------------------------------------------------


class TestRegistration:
    def test_register_adds_to_live_table_only(self):
        reg("trim")
        assert "trim" in FILTER_TABLE
        assert "trim" not in BUILTIN_FILTERS
        assert "trim" not in _REGISTERED_FILTERS

    @pytest.mark.parametrize("name", BUILTIN_NAMES)
    def test_builtin_name_is_rejected_and_unchanged(self, name):
        before = FILTER_TABLE[name]
        with pytest.raises(KeyError, match="built-in"):
            reg(name)
        assert FILTER_TABLE[name] is before

    def test_duplicate_is_rejected(self):
        reg("trim")
        with pytest.raises(KeyError, match="already registered"):
            reg("trim")

    @pytest.mark.parametrize("name", ["Trim", "a-b", "1x", "", "a b", "a.b", 5, None])
    def test_invalid_names_are_rejected(self, name):
        with pytest.raises(ValueError, match="Invalid custom filter name"):
            reg(name)
        assert name not in FILTER_TABLE

    def test_non_callable_handler_is_rejected(self):
        with pytest.raises(TypeError, match="callable"):
            register_custom_filter("x", "not callable")  # type: ignore[arg-type]

    @pytest.mark.parametrize(
        ("minimum", "maximum"),
        [(2, 1), (-1, 1), (0, -1), (True, 1), (0, True), (0.0, 1), (0, "1")],
    )
    def test_invalid_bounds_are_rejected(self, minimum, maximum):
        with pytest.raises(ValueError, match="argument bounds"):
            reg("x", minimum=minimum, maximum=maximum)
        assert "x" not in FILTER_TABLE

    @pytest.mark.parametrize(("minimum", "maximum"), [(0, 17), (17, 17), (0, 10**9)])
    def test_bounds_above_the_cap_are_rejected_without_building_usage(
        self, minimum, maximum, monkeypatch
    ):
        from specify_cli.workflows.expressions import filters

        def forbidden(*args):
            raise AssertionError("usage text must not be built for rejected bounds")

        monkeypatch.setattr(filters, "format_filter_usage", forbidden)
        with pytest.raises(ValueError, match="argument bounds.*<= 16"):
            reg("x", minimum=minimum, maximum=maximum)
        assert "x" not in FILTER_TABLE

    def test_bounds_at_the_cap_are_accepted(self):
        reg("x", minimum=0, maximum=16)
        spec = FILTER_TABLE["x"]
        assert (spec.min_args, spec.max_args) == (0, 16)
        assert spec.usage.startswith("x or x(arg1, arg2")

    def test_unregister_removes_only_custom_filters(self):
        reg("a")
        reg("b")
        unregister_custom_filter("a")
        unregister_custom_filter("upper")
        assert "a" not in FILTER_TABLE and "b" in FILTER_TABLE
        assert "upper" in FILTER_TABLE
        unregister_custom_filters()
        assert tuple(FILTER_TABLE) == BUILTIN_NAMES


# -- Evaluation ---------------------------------------------------------------


# -- Validation parity (same set of filters as evaluation) -------------------


# -- Handler adapter (D7) ------------------------------------------------------


# -- Return values (D8): no function-specific validation ----------------------



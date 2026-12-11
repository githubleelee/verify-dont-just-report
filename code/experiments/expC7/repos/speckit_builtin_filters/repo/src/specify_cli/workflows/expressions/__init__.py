"""Sandboxed expression evaluator for workflow templates.

Provides a safe Jinja2 subset for evaluating expressions in workflow YAML.
Templates cannot perform file I/O, import modules, or run arbitrary code —
the evaluator only walks the namespace and applies a fixed set of filters.

This package is split by responsibility:

- ``namespace``/``filters``/``operators``/``template`` — shared leaves;
- ``engine`` — the Lark (LALR) expression parser and evaluator;
- ``api`` — the public evaluation entry points;
- ``diagnostics`` — condition validation and remediation.

This ``__init__`` is a logic-free facade that keeps the historical
``specify_cli.workflows.expressions`` surface — including the private names the
tests import — working unchanged.
"""

from __future__ import annotations

from .filters import (
    BUILTIN_FILTERS,
    FILTER_TABLE,
    _REGISTERED_FILTERS,
    format_filter_usage,
    register_custom_filter,
    unregister_custom_filter,
    unregister_custom_filters,
)

__all__ = [
    "_REGISTERED_FILTERS",
    "BUILTIN_FILTERS",
    "FILTER_TABLE",
    "format_filter_usage",
    "register_custom_filter",
    "unregister_custom_filter",
    "unregister_custom_filters",
]

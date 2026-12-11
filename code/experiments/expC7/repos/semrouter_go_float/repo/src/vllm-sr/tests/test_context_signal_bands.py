"""ContextRule schema tests: bounded, exact-match, open-ended, and invalid bands.

These mirror the Router's ContextRule.Bounds contract so a configuration the
CLI accepts also loads in the Router.
"""

import json
import logging
import sys
from pathlib import Path

import pytest
from pydantic import ValidationError

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from cli.context_bands import (  # noqa: E402
    parse_go_float,
    parse_token_count,
    references_environment,
)
from cli.goyaml_scalars import format_go_float, router_scalar_text  # noqa: E402

# The Router's TokenCount test loads the same file, so the CLI and Router
# parsers are pinned to one contract and cannot drift apart silently.
ROUTER_TOKEN_COUNT_CASES = (
    PROJECT_ROOT.parents[1]
    / "src"
    / "semantic-router"
    / "pkg"
    / "config"
    / "testdata"
    / "token_count_cases.json"
)


def router_token_count_cases(section="cases", key="input"):
    if not ROUTER_TOKEN_COUNT_CASES.is_file():
        pytest.fail(f"shared token count contract missing: {ROUTER_TOKEN_COUNT_CASES}")
    cases = json.loads(ROUTER_TOKEN_COUNT_CASES.read_text(encoding="utf-8"))[section]
    return [pytest.param(case, id=repr(case[key])) for case in cases]


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (None, 0),
        ("", 0),
        ("  ", 0),
        ("4096", 4096),
        ("4k", 4000),
        ("1.5K", 1500),
        ("0.5M", 500000),
        (" 64K ", 64000),
        ("9e18", 9_000_000_000_000_000_000),
    ],
)
def test_parse_token_count_matches_router(value, expected):
    assert parse_token_count(value) == expected


@pytest.mark.parametrize("value", ["1e100", "9223372036854775807", "9.3e18"])
def test_parse_token_count_overflow_matches_router(value):
    with pytest.raises(ValueError, match="token count is too large"):
        parse_token_count(value)


@pytest.mark.parametrize("case", router_token_count_cases())
def test_parse_token_count_matches_router_contract(case):
    """Every input the Router accepts or rejects must behave the same in the CLI."""
    assert ("value" in case) != (
        "error" in case
    ), "case must set exactly one of value or error"
    if "error" in case:
        with pytest.raises(ValueError, match=f"^{case['error']}: "):
            parse_token_count(case["input"])
    else:
        assert parse_token_count(case["input"]) == case["value"]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("0x1p10", 1024.0),
        ("0X1.8P3", 12.0),
        ("1_000.5", 1000.5),
        ("1e1_0", 1e10),
        ("0x1p-2", 0.25),
        ("1e400", float("inf")),
        ("0x1p99999", float("inf")),
    ],
)
def test_parse_go_float_accepts_go_syntax(text, expected):
    assert parse_go_float(text) == expected


@pytest.mark.parametrize(
    "text",
    [
        "\uff11\uff12\uff18",
        "0x10",
        "1__0",
        "_1",
        "1_",
        "1_.5",
        "1e_5",
        "inf",
        "nan",
        "1,000",
        "",
    ],
)
def test_parse_go_float_rejects_non_go_syntax(text):
    with pytest.raises(ValueError):
        parse_go_float(text)


# ---------------------------------------------------------------------------
# YAML boundary: the Router loader decodes config.yaml untyped with yaml.v2,
# re-marshals it, and only then decodes the typed config, so TokenCount sees
# yaml.v2's rendering of a plain scalar. cli.config_yaml reproduces that for
# the token-count fields so Pydantic validates the same text.
# ---------------------------------------------------------------------------


def _context_band_document(scalar: str) -> str:
    """The yaml_cases document the Go test loads, under the default profile."""
    return (
        "version: v0.5\n"
        "recipes:\n"
        "  - name: default\n"
        "    signals:\n"
        "      context:\n"
        "        - name: probe\n"
        f"          min_tokens: {scalar}\n"
        "          max_tokens: 100M\n"
    )


@pytest.mark.parametrize(
    ("scalar", "expected"),
    [
        ("1:30", "1:30"),
        ("0o17", "15"),
        ("0X10", "16"),
        ("1_e3", "1000"),
        ("2001-12-14", "2001-12-14"),
        ("y", "true"),
        ("~", None),
        ("\uff11\uff12\uff18", "\uff11\uff12\uff18"),
    ],
)
def test_router_scalar_text_follows_yaml_v2_not_pyyaml(scalar, expected):
    """The forms where PyYAML and yaml.v2 implicit typing disagree."""
    assert router_scalar_text(scalar) == expected


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (0.0, "0"),
        (-0.0, "-0"),
        (5.0, "5"),
        (0.5, "0.5"),
        (1000.5, "1000.5"),
        (123456.0, "123456"),
        (1e6, "1e+06"),
        (1234567.0, "1.234567e+06"),
        (0.0001, "0.0001"),
        (0.00001, "1e-05"),
        (1e20, "1e+20"),
        (1.8446744073709552e19, "1.8446744073709552e+19"),
        (float("inf"), ".inf"),
        (float("-inf"), "-.inf"),
    ],
)
def test_format_go_float_matches_strconv_g(value, expected):
    assert format_go_float(value) == expected


def _minimal_config_with_context_band(min_tokens: str, max_tokens: str) -> str:
    return (
        "version: v0.5\n"
        "listeners:\n"
        "  - {name: http-8899, address: 0.0.0.0, port: 8899}\n"
        "providers:\n"
        "  defaults: {model: demo-model}\n"
        "  models:\n"
        "    - name: demo-model\n"
        "      backend_refs: [{endpoint: 127.0.0.1:8000}]\n"
        "recipes:\n"
        "  - name: default\n"
        "    signals:\n"
        "      context:\n"
        "        - name: probe\n"
        f"          min_tokens: {min_tokens}\n"
        f"          max_tokens: {max_tokens}\n"
        "    decisions:\n"
        "      - name: default-route\n"
        "        description: fallback\n"
        "        priority: 100\n"
        "        rules: {operator: AND, conditions: []}\n"
        "        modelRefs: [{model: demo-model}]\n"
    )


# ---------------------------------------------------------------------------
# Environment references: the Router expands ${NAME} and $NAME in every config
# string before it parses a token count, so the CLI defers such a limit.
# ---------------------------------------------------------------------------

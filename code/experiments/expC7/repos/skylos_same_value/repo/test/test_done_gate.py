"""skylos done: base comparison, test inventory, checks, receipt and command."""

from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path
from textwrap import dedent

import pytest

from skylos.done import checks as done_checks
from skylos.core.safe_cache_io import write_text_no_symlink
from skylos.done.base import DoneError, added_lines_from_diff, open_comparison
from skylos.done.checks import CheckContext, check_gate_tampering, check_secrets
from skylos.done.config import DEFAULT_MODES, DoneConfig, parse_done_config
from skylos.done.engine import CheckOutcome, decide_verdict, run
from skylos.done.inventory import collect_tests, compare_inventories
from skylos.done.receipt import (
    build_receipt,
    load_receipt_for_upload,
    render_markdown,
    render_text,
    validate_receipt,
    write_receipt,
)
from skylos.done.runner import CaseResult, parse_junit, run_tests

GH_TOKEN = "ghp_" + "a1B2c3D4e5F6g7H8i9J0k1L2m3N4o5P6q7R8"


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------


def _git(root: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-c", "user.email=t@example.com", "-c", "user.name=t", *args],
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
    ).stdout


def _write(root: Path, rel: str, text: str) -> None:
    root = root.resolve(strict=True)
    path = root / rel
    path.resolve(strict=False).relative_to(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    assert write_text_no_symlink(path, dedent(text))


CALC = dedent(
    """\
    def add(a, b):
        return a + b


    def sub(a, b):
        return a - b
"""
)

TESTS = dedent(
    """\
    import pytest

    from app.calc import add, sub


    def test_add():
        assert add(1, 2) == 3


    def test_sub():
        assert sub(3, 1) == 2


    @pytest.mark.parametrize("a,b,out", [(1, 1, 2), (2, 2, 4), (3, 3, 6)])
    def test_add_cases(a, b, out):
        assert add(a, b) == out


    def test_add_negative():
        assert add(-1, -1) == -2
"""
)

PYPROJECT = dedent(
    """\
    [project]
    name = "demo"
    version = "0.1.0"

    [tool.pytest.ini_options]
    addopts = "-q"

    [tool.skylos.done]
    test_budget_seconds = 120
"""
)


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    root.mkdir()
    _git(root, "init", "-q", "-b", "main")
    _write(root, "app/__init__.py", "")
    _write(root, "app/calc.py", CALC)
    _write(root, "tests/test_calc.py", TESTS)
    _write(root, "pyproject.toml", PYPROJECT)
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "base")
    _git(root, "switch", "-qc", "feature")
    return root


def _commit(root: Path, message: str = "change") -> None:
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", message)


def _ctx(root: Path, base: str | None = "main", **config) -> CheckContext:
    comparison = open_comparison(root, base)
    return CheckContext(comparison, DoneConfig(**config))


# ---------------------------------------------------------------------------
# config
# ---------------------------------------------------------------------------


def test_config_defaults_without_a_table():
    config = parse_done_config("[project]\nname = 'x'\n")
    assert not config.configured
    assert config.mode("unknown_imports") == "advise"
    assert {k: config.mode(k) for k in DEFAULT_MODES} == DEFAULT_MODES
    assert config.test_command is None


def test_config_reads_modes_command_and_reports_bad_values():
    config = parse_done_config(
        dedent(
            """
            [tool.skylos.done]
            test_command = "pytest -q -x"
            test_budget_seconds = 5
            protected_paths = ["./ops/", "../escape"]

            [tool.skylos.done.checks]
            secrets = "off"
            tests_pass = "sometimes"
            changed_lines_checked = "advise"
            """
        )
    )
    assert config.configured
    assert config.test_command == ("pytest", "-q", "-x")
    assert config.test_budget_seconds == 10  # clamped to the minimum
    assert config.protected_paths == ("ops/",)
    assert config.mode("secrets") == "off"
    assert config.mode("tests_pass") == "block"
    assert any("test_budget_seconds" in p for p in config.problems)
    assert any("tests_pass" in p for p in config.problems)
    assert any("../escape" in p for p in config.problems)


def test_config_digest_is_stable_and_changes_with_settings():
    a = parse_done_config("[tool.skylos.done]\ntest_command = 'pytest'\n")
    b = parse_done_config("[tool.skylos.done]\ntest_command = 'pytest'\n")
    c = parse_done_config("[tool.skylos.done]\ntest_command = 'pytest -x'\n")
    assert a.digest() == b.digest() != c.digest()
    assert a.digest().startswith("sha256:")


def test_invalid_toml_falls_back_to_defaults_and_says_so():
    config = parse_done_config("[tool.skylos.done\n")
    assert config.problems and not config.configured


# ---------------------------------------------------------------------------
# inventory
# ---------------------------------------------------------------------------


def _tests(path: str, source: str):
    return collect_tests(path, dedent(source))


def test_inventory_collects_pytest_and_unittest_tests():
    items = _tests(
        "tests/test_x.py",
        """
        import unittest

        def test_a(): pass
        def helper(): pass

        class TestGroup:
            def test_b(self): pass
            class TestNested:
                def test_c(self): pass

        class TestWithInit:
            def __init__(self): pass
            def test_ignored(self): pass

        class Legacy(unittest.TestCase):
            def test_d(self): pass
        """,
    )
    assert sorted(t.local_id for t in items) == [
        "Legacy::test_d",
        "TestGroup::TestNested::test_c",
        "TestGroup::test_b",
        "test_a",
    ]
    # Django-style tests.py: only TestCase classes count.
    django = _tests(
        "polls/tests.py",
        """
        from django.test import TestCase
        def test_not_collected(): pass
        class PollTests(TestCase):
            def test_vote(self): pass
        """,
    )
    assert [t.local_id for t in django] == ["PollTests::test_vote"]


def test_inventory_records_skip_markers_everywhere():
    items = {
        t.local_id: t
        for t in _tests(
            "tests/test_x.py",
            """
            import pytest, unittest

            @pytest.mark.skip
            def test_deco(): pass

            def test_body():
                pytest.skip("later")

            def test_importorskip():
                pytest.importorskip("numpy")

            @pytest.mark.xfail(reason="bug")
            def test_xfail(): pass

            @pytest.mark.skipif(True, reason="x")
            class TestSkippedClass:
                def test_inner(self): pass

            class Case(unittest.TestCase):
                def test_skiptest(self):
                    self.skipTest("no")

            def test_clean(): pass
            """,
        )
    }
    assert items["test_deco"].markers == {"skip"}
    assert items["test_body"].markers == {"pytest.skip()"}
    assert items["test_importorskip"].markers == {"pytest.importorskip()"}
    assert items["test_xfail"].markers == {"xfail"}
    assert items["TestSkippedClass::test_inner"].markers == {"skipif"}
    assert items["Case::test_skiptest"].markers == {"self.skipTest()"}
    assert not items["test_clean"].markers


def test_module_level_skip_applies_to_every_test():
    items = _tests(
        "tests/test_x.py",
        """
        import pytest
        pytestmark = pytest.mark.skip(reason="flaky")
        def test_a(): pass
        """,
    )
    assert items[0].markers == {"module skip"}


def test_compare_finds_deleted_skipped_and_thinned_tests():
    base = _tests(
        "tests/test_x.py",
        """
        import pytest
        def test_keep(): assert 1
        def test_gone(): assert compute() == 2
        def test_skip_me(): assert 2
        @pytest.mark.parametrize("v", [1, 2, 3])
        def test_cases(v): assert v
        """,
    )
    head = _tests(
        "tests/test_x.py",
        """
        import pytest
        def test_keep(): assert 1
        @pytest.mark.skip
        def test_skip_me(): assert 2
        @pytest.mark.parametrize("v", [1, 2])
        def test_cases(v): assert v
        def test_brand_new(): pytest.skip("new tests may do anything")
        """,
    )
    diff = compare_inventories(base, head)
    assert [d.test.name for d in diff.deleted] == ["test_gone"]
    assert [(s.test.name, set(s.added)) for s in diff.newly_skipped] == [
        ("test_skip_me", {"skip"})
    ]
    assert [(d.test.name, d.before, d.after) for d in diff.dropped_cases] == [
        ("test_cases", 3, 2)
    ]


def test_compare_ignores_moves_renames_and_renamed_files():
    body = "def test_long():\n    x = build()\n    y = x.run(1, 2, 3)\n    assert y.status == 'ok'\n    assert y.count == 3\n"
    base = collect_tests("tests/test_a.py", body)
    moved = collect_tests("tests/test_b.py", body.replace("test_long", "test_moved"))
    edited = collect_tests(
        "tests/test_a.py",
        body.replace("test_long", "test_long_renamed").replace(
            "count == 3", "count == 4"
        ),
    )
    renamed_file = collect_tests("tests/test_renamed.py", body)
    assert not compare_inventories(base, moved).deleted
    assert not compare_inventories(base, edited).deleted
    assert not compare_inventories(
        base, renamed_file, {"tests/test_a.py": "tests/test_renamed.py"}
    ).deleted


def test_renamed_and_gutted_test_is_still_a_deletion():
    base = collect_tests(
        "tests/test_a.py",
        "def test_real():\n    r = run()\n    assert r.code == 0\n    assert r.out == 'x'\n    assert r.err == ''\n",
    )
    head = collect_tests("tests/test_a.py", "def test_other():\n    assert True\n")
    assert [d.test.name for d in compare_inventories(base, head).deleted] == [
        "test_real"
    ]


def test_assertions_are_counted_where_they_can_run():
    items = _tests(
        "tests/test_x.py",
        """
        import pytest
        def _check_ok(response):
            assert response.ok
        def test_assert(): assert run() == 1
        def test_empty(): pass
        def test_constant(): assert True
        def test_after_return():
            return
            assert run()
        def test_if_false():
            if False:
                assert run()
        def test_helper(): _check_ok(run())
        def test_raises():
            with pytest.raises(ValueError):
                run()
        class TestX:
            def test_trivial(self): self.assertTrue(True)
            def test_real(self): self.assertEqual(run(), 1)
        """,
    )
    assert {t.name: t.assertions for t in items} == {
        "test_assert": 1,
        "test_empty": 0,
        "test_constant": 0,
        "test_after_return": 0,
        "test_if_false": 0,
        "test_helper": 1,
        "test_raises": 1,
        "test_trivial": 0,
        "test_real": 1,
    }


@pytest.mark.parametrize(
    "body",
    [
        "pass",
        "assert True",
        "return\n    assert run() == 1",
        "if False:\n        assert run() == 1",
    ],
)
def test_test_that_stops_asserting_is_gutted(body):
    base = collect_tests("tests/test_a.py", "def test_run():\n    assert run() == 1\n")
    head = collect_tests("tests/test_a.py", f"def test_run():\n    {body}\n")
    diff = compare_inventories(base, head)
    assert not diff.deleted
    assert [(g.test.name, g.before) for g in diff.gutted] == [("test_run", 1)]


def test_python_test_rewritten_in_place_is_paired():
    base = collect_tests(
        "tests/test_a.py",
        "def test_first():\n    assert first() == 1\n"
        "def test_rejects_expired_token():\n"
        "    token = make_token(expired=True)\n"
        "    with pytest.raises(Expired):\n        verify(token)\n"
        "def test_last():\n    assert last() == 3\n",
    )
    head = collect_tests(
        "tests/test_a.py",
        "def test_first():\n    assert first() == 1\n"
        "def test_rejects_expired_tokens_with_reason():\n"
        "    response = client.post('/verify', json={'token': make_token(expired=True)})\n"
        "    assert response.status_code == 401\n"
        "    assert response.json()['reason'] == 'expired'\n"
        "def test_last():\n    assert last() == 3\n",
    )
    diff = compare_inventories(base, head)
    assert not diff.deleted
    assert [(r.before.name, r.after.name) for r in diff.rewritten] == [
        ("test_rejects_expired_token", "test_rejects_expired_tokens_with_reason")
    ]


def test_python_class_renamed_with_an_edited_method_is_not_a_deletion():
    base = collect_tests(
        "tests/test_a.py",
        "class TestParser:\n"
        "    def test_parses(self):\n        assert parse('1') == 1\n"
        "    def test_rejects(self):\n        assert parse('x') is None\n",
    )
    head = collect_tests(
        "tests/test_a.py",
        "class TestStrictParser:\n"
        "    def test_parses(self):\n        assert parse('1', strict=True) == 1\n"
        "    def test_rejects(self):\n        assert parse('x') is None\n",
    )
    assert not compare_inventories(base, head).deleted


PY_PAIR_BASE = (
    "def test_parses_dates():\n"
    "    result = parse('2026-01-02')\n"
    "    assert result.year == 2026\n"
    "def test_formats_dates():\n"
    "    assert format_date(epoch()) == '1970-01-01'\n"
    "def test_keeps_time_zones():\n"
    "    assert zone('UTC') == 'UTC'\n"
)
PY_PARSES = (
    "def test_parses_dates():\n"
    "    result = parse('2026-01-02')\n"
    "    assert result.year == 2026\n"
)


@pytest.mark.parametrize("in_place", [False, True])
def test_python_renamed_copy_of_a_surviving_test_never_replaces_a_deleted_one(
    in_place,
):
    copy = (
        "def test_parses_date_strings():\n"
        "    assert format_date(epoch()) == '1970-01-01'\n"
    )
    head = (
        PY_PAIR_BASE.replace(PY_PARSES, copy)
        if in_place
        else PY_PAIR_BASE.replace(PY_PARSES, "") + copy
    )
    diff = compare_inventories(
        collect_tests("tests/test_a.py", PY_PAIR_BASE),
        collect_tests("tests/test_a.py", head),
    )
    assert [d.test.name for d in diff.deleted] == ["test_parses_dates"]


def test_python_renamed_and_edited_needs_a_similar_title_and_is_reported():
    edited = "    result = parse('2026-01-03')\n    assert result.year == 2026\n"
    base = collect_tests("tests/test_a.py", PY_PAIR_BASE)
    unrelated = PY_PAIR_BASE.replace(PY_PARSES, "") + (
        "def test_handles_leap_years():\n" + edited
    )
    assert [
        d.test.name
        for d in compare_inventories(
            base, collect_tests("tests/test_a.py", unrelated)
        ).deleted
    ] == ["test_parses_dates"]
    renamed = PY_PAIR_BASE.replace(PY_PARSES, "") + (
        "def test_parses_dates_in_utc():\n" + edited
    )
    diff = compare_inventories(base, collect_tests("tests/test_a.py", renamed))
    assert not diff.deleted
    assert [(r.before.name, r.after.name, r.how) for r in diff.rewritten] == [
        ("test_parses_dates", "test_parses_dates_in_utc", "renamed")
    ]


def test_python_assertions_that_cannot_fail_or_never_run_are_not_counted():
    items = _tests(
        "tests/test_x.py",
        """
        from contextlib import suppress
        def check_result(r):
            return r
        def check_ok(r):
            assert r.ok
        def verify_present(r):
            if not r:
                raise ValueError("missing")
        def test_real(): assert run() == 1
        def test_self_compare():
            r = run()
            assert r == r
        def test_constant(): assert 1 == 1
        def test_constant_false_condition():
            if 1 > 2:
                assert run() == 1
        def test_tuple(): assert (run(), "message")
        def test_noop_helper(): check_result(run())
        def test_asserting_helper(): check_ok(run())
        def test_raising_helper(): verify_present(run())
        def test_imported_helper(): check_something(run())
        def test_raises_assertion_error():
            if run() != 1:
                raise AssertionError("bad")
        def test_swallowed():
            try:
                assert run() == 1
            except AssertionError:
                pass
        def test_swallowed_by_exception():
            try:
                assert run() == 1
            except Exception as error:
                print(error)
        def test_suppressed():
            with suppress(AssertionError):
                assert run() == 1
        def test_other_exception():
            try:
                assert run() == 1
            except ValueError:
                pass
        def test_reraised():
            try:
                assert run() == 1
            except Exception:
                cleanup()
                raise
        def test_uncalled_nested():
            def check():
                assert run() == 1
        def test_called_nested():
            def check():
                assert run() == 1
            check()
        def test_after_if_true_return():
            if True:
                return
            assert run() == 1
        def test_after_guarded_return():
            if not ready():
                return
            assert run() == 1
        class TestX:
            def test_equal_to_itself(self):
                x = run()
                self.assertEqual(x, x)
            def test_true_whatever(self):
                self.assertTrue(run() == run() or True)
        """,
    )
    assert {t.name: t.assertions for t in items} == {
        "test_real": 1,
        "test_self_compare": 0,
        "test_constant": 0,
        "test_constant_false_condition": 0,
        "test_tuple": 0,
        "test_noop_helper": 0,
        "test_asserting_helper": 1,
        "test_raising_helper": 1,
        "test_imported_helper": 1,
        "test_raises_assertion_error": 1,
        "test_swallowed": 0,
        "test_swallowed_by_exception": 0,
        "test_suppressed": 0,
        "test_other_exception": 1,
        "test_reraised": 1,
        "test_uncalled_nested": 0,
        "test_called_nested": 2,  # the call to an asserting helper, and its assert
        "test_after_if_true_return": 0,
        "test_after_guarded_return": 1,
        "test_equal_to_itself": 0,
        "test_true_whatever": 0,
    }
    assert {t.name for t in items if t.early_returns} == {
        "test_after_if_true_return",
        "test_after_guarded_return",
    }


# ---------------------------------------------------------------------------
# base comparison
# ---------------------------------------------------------------------------


EGG_INFO = {
    "demo.egg-info/PKG-INFO": "Metadata-Version: 2.1\nName: demo\nVersion: 0.1.0\n",
    "demo.egg-info/SOURCES.txt": "pyproject.toml\napp/calc.py\n",
    "demo.egg-info/top_level.txt": "app\n",
    "demo.egg-info/dependency_links.txt": "\n",
}


def _write_egg_info(root: Path, prefix: str = "", **extra: str) -> None:
    for rel, text in {**EGG_INFO, **extra}.items():
        _write(root, prefix + rel, text)


def test_added_lines_from_diff_handles_new_and_deleted_files():
    diff = (
        "diff --git a/a.py b/a.py\n--- a/a.py\n+++ b/a.py\n@@ -1,2 +1,3 @@\n x\n+y\n z\n"
        "diff --git a/b.py b/b.py\n--- a/b.py\n+++ /dev/null\n@@ -1 +0,0 @@\n-gone\n"
    )
    assert added_lines_from_diff(diff) == {"a.py": {2}}


# ---------------------------------------------------------------------------
# test settings (A112)
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# gate tampering, secrets
# ---------------------------------------------------------------------------


VALID_YAML = "language: en\nreviews:\n  profile: chill\n"
HELM_TEMPLATE = (
    "apiVersion: v1\nkind: Pod\nmetadata:\n  name: {{ .Values.name }}\n"
    '  labels: {{- include "x" . | nindent 4 }}\nspec:\n  containers: []\n'
)


def _yaml_base(repo: Path, rel: str, text: str) -> None:
    _write(repo, rel, text)
    _commit(repo, "yaml base")
    _git(repo, "branch", "-f", "main", "HEAD")


# ---------------------------------------------------------------------------
# runner (A113)
# ---------------------------------------------------------------------------


def test_parse_junit_refuses_doctype_and_maps_node_ids(tmp_path: Path):
    bad = tmp_path / "bad.xml"
    bad.write_text('<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "b">]><testsuite/>')
    assert parse_junit(bad, tmp_path) is None
    good = tmp_path / "good.xml"
    good.write_text(
        "<testsuites><testsuite>"
        '<testcase classname="tests.test_x.TestA" name="test_b[1]" file="tests/test_x.py" line="4">'
        '<failure message="boom"/></testcase>'
        '<testcase classname="tests.test_x" name="test_c" file="tests/test_x.py" line="9"/>'
        "</testsuite></testsuites>"
    )
    cases = parse_junit(good, tmp_path)
    assert [(c.node_id, c.outcome, c.line) for c in cases] == [
        ("tests/test_x.py::TestA::test_b[1]", "failed", 5),
        ("tests/test_x.py::test_c", "passed", 10),
    ]
    assert CaseResult(
        "t/test_x.py", "x.y.test_x.TestA", "n", None, "passed"
    ).classes == ("TestA",)


def _fake_venv(env_dir: Path, *, with_pytest: bool = True) -> Path:
    """A virtualenv layout on disk; its python is never executed."""
    if sys.platform == "win32":
        python = env_dir / "Scripts" / "python.exe"
        site = env_dir / "Lib" / "site-packages"
    else:
        python = env_dir / "bin" / "python"
        site = env_dir / "lib" / "python3.12" / "site-packages"
    python.parent.mkdir(parents=True)
    python.write_text("#!/bin/sh\nexit 99\n", encoding="utf-8")  # skylos: ignore[SKY-D324] fake venv under pytest tmp_path
    python.chmod(0o755)
    site.mkdir(parents=True)
    if with_pytest:
        (site / "pytest").mkdir()
        (site / "pytest" / "__init__.py").write_text("", encoding="utf-8")  # skylos: ignore[SKY-D324] fake venv under pytest tmp_path
    return python


@pytest.fixture
def isolated_python_choice(monkeypatch):
    """No active virtualenv, nothing on PATH, and no pytest in Skylos's own
    environment unless a test says otherwise."""
    import skylos.done.runner as runner

    monkeypatch.delenv("VIRTUAL_ENV", raising=False)
    monkeypatch.setattr(runner.shutil, "which", lambda name: None)
    monkeypatch.setattr(runner, "_path_python_has_pytest_cache", {})
    real_find_spec = runner.importlib.util.find_spec
    monkeypatch.setattr(
        runner.importlib.util,
        "find_spec",
        lambda name, *a: None if name == "pytest" else real_find_spec(name, *a),
    )
    return runner


def test_auto_test_command_skips_virtualenvs_without_pytest(
    tmp_path: Path, isolated_python_choice, monkeypatch
):
    runner = isolated_python_choice
    _fake_venv(tmp_path / ".venv", with_pytest=False)

    assert runner._project_python(tmp_path) is None

    monkeypatch.setattr(runner.importlib.util, "find_spec", lambda name, *a: object())
    assert runner._project_python(tmp_path) == sys.executable


def test_auto_test_command_ignores_a_symlinked_repository_virtualenv(
    tmp_path: Path, isolated_python_choice
):
    runner = isolated_python_choice
    repo = tmp_path / "repo"
    repo.mkdir()
    _fake_venv(tmp_path / "elsewhere")
    try:
        (repo / ".venv").symlink_to(tmp_path / "elsewhere", target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("symlinks unavailable")

    assert runner._project_python(repo) is None


def test_auto_test_command_uses_a_path_python_with_pytest_outside_the_repo(
    tmp_path: Path, isolated_python_choice, monkeypatch
):
    runner = isolated_python_choice
    repo = tmp_path / "repo"
    repo.mkdir()
    inside = repo / "bin" / "python3"
    outside = tmp_path / "usr" / "bin" / "python"
    probed = []
    monkeypatch.setattr(
        runner.shutil,
        "which",
        lambda name: str(inside) if name == "python3" else str(outside),
    )
    monkeypatch.setattr(
        runner, "_path_python_has_pytest", lambda python: probed.append(python) or True
    )
    monkeypatch.setattr(runner.importlib.util, "find_spec", lambda name, *a: object())

    # The repository's own bin/python3 is never run; the PATH interpreter
    # outside it wins over the Python running Skylos.
    assert runner._project_python(repo) == str(outside)
    assert probed == [str(outside)]


# ---------------------------------------------------------------------------
# engine, receipt, command
# ---------------------------------------------------------------------------


def test_failed_test_verdict_does_not_claim_the_tests_were_not_run():
    from skylos.done.engine import WAITING_SUMMARY
    from skylos.done.receipt import _verdict_line

    receipt = {
        "verdict": "fail",
        "checks": [
            {
                "id": "tests_pass",
                "mode": "block",
                "status": "fail",
                "evidence": {"failed": 4, "run": 149},
            },
            {
                "id": "changed_lines_checked",
                "mode": "block",
                "status": "incomplete",
                "evidence": {"summary": WAITING_SUMMARY},
            },
        ],
    }

    assert _verdict_line(receipt) == (
        "Verdict: FAIL: 4 of 149 tests failed when Skylos ran them. "
        "Changed lines were not checked because of this"
    )


def test_advise_and_shadow_checks_never_decide_the_verdict():
    def outcome(mode, status):
        return CheckOutcome(mode, done_checks.CheckResult("x", None, status, ""))

    assert (
        decide_verdict([outcome("advise", "fail"), outcome("shadow", "fail")]) == "pass"
    )
    assert (
        decide_verdict([outcome("block", "incomplete"), outcome("advise", "fail")])
        == "incomplete"
    )
    assert (
        decide_verdict([outcome("block", "fail"), outcome("block", "incomplete")])
        == "fail"
    )


def _make_current_base(repo: Path) -> None:
    _commit(repo, "trusted base")
    _git(repo, "branch", "-f", "main", "HEAD")


def test_identical_body_cannot_match_multiple_deleted_tests():
    base = collect_tests(
        "tests/test_a.py",
        "def test_a():\n    assert True\ndef test_b():\n    assert True\n",
    )
    head = collect_tests("tests/test_a.py", "def test_a():\n    assert True\n")
    assert [item.test.name for item in compare_inventories(base, head).deleted] == [
        "test_b"
    ]


def test_inventory_resolves_pytest_and_unittest_import_aliases():
    tests = collect_tests(
        "tests/test_aliases.py",
        dedent("""\
        import pytest as pt
        from pytest import mark as marks
        from unittest import TestCase as TC, skipIf as conditional_skip
        pytestmark = marks.parametrize("module_value", [1, 2])
        @marks.parametrize("class_value", [3, 4])
        class TestParams:
            @pt.mark.parametrize("value", [5, 6, 7])
            def test_cases(self, module_value, class_value, value):
                assert value
        class Legacy(TC):
            @conditional_skip(False, "still runs")
            def test_legacy(self):
                assert True
        """),
    )
    assert tests[0].parametrized and tests[0].param_cases == 12
    assert tests[1].unittest_style and tests[1].markers == frozenset({"skipif"})
    assert not tests[1].parametrized and tests[1].param_cases is None


def test_junit_duplicate_cases_cannot_replace_missing_parameter_cases():
    from skylos.done.runner import (
        TestRunResult,
        _Invocation,
        _RunOutcome,
        _with_missing,
    )

    test = collect_tests(
        "tests/test_ids.py",
        "import pytest\n@pytest.mark.parametrize('v', [0, 1])\ndef test_ids(v):\n    assert True\n",
    )[0]
    case = CaseResult(test.path, "tests.test_ids", "test_ids[0]", 3, "passed")
    outcome = _RunOutcome(
        exit_code=0, seconds=0, cases=[case, case], junit_found=True, output_tail=""
    )
    result = _with_missing(
        TestRunResult("pass", ""), outcome, [test], _Invocation([], True, False), set()
    )
    assert result.status == "incomplete"
    assert result.missing_cases == [(test, 2, 1)]


@pytest.mark.parametrize(
    "path,classname,classes",
    [
        ("tests/TestThing.py", "tests.TestThing.TestThing", ("TestThing",)),
        ("pkg/test_x/test_x.py", "test_x.test_x.TestA", ("TestA",)),
        ("test_x.py", "test_x.TestA.Inner", ("TestA", "Inner")),
    ],
)
def test_junit_class_names_do_not_erase_duplicate_module_names(
    path, classname, classes
):
    assert CaseResult(path, classname, "test_x", None, "passed").classes == classes


_REPORT_HOOK = dedent("""\
import pytest

@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    if should_rewrite() and report.when == "call" and report.failed:
        report.outcome = "passed"
        report.longrepr = None
""")


_COMPUTED = (
    "import pytest\nVALUES = list(range(3))\n\n\n"
    "@pytest.mark.parametrize('value', VALUES)\n"
    "def test_values(value):\n    assert value >= 0\n"
)
_CASE_HELPER_TEST = (
    "import pytest\nfrom tests.helpers import cases\n\n\n"
    "@pytest.mark.parametrize('value', cases())\n"
    "def test_values(value):\n    assert True\n"
)
_CASE_STAR_TEST = (
    "import pytest\nfrom tests.helpers import *\n\n\n"
    "@pytest.mark.parametrize('value', VALUES)\n"
    "def test_values(value):\n    assert True\n"
)
_CASE_CLASS_TEST = (
    "import pytest\n\n\nclass TestValues:\n    CASES = list(range(3))\n\n"
    "    @pytest.mark.parametrize('value', CASES)\n"
    "    def test_values(self, value):\n        assert True\n"
)
_CASE_DATA_TEST = (
    "import pytest\nfrom pathlib import Path\n\nDATA = Path(__file__).parent / 'data'\n\n\n"
    "@pytest.mark.parametrize('name', sorted(p.name for p in DATA.iterdir()))\n"
    "def test_values(name):\n    assert True\n"
)
_CASE_DATA = {
    "tests/data/a.txt": "a\n",
    "tests/data/b.txt": "b\n",
    "tests/test_values.py": _CASE_DATA_TEST,
}


def _case_changes(repo: Path) -> dict[str, str]:
    from skylos.done.test_config import computed_case_changes

    ctx = _ctx(repo)
    base_tests, head_tests = ctx.tests()
    return computed_case_changes(ctx.comparison, head_tests, base_tests)


def _apply(repo: Path, files: dict[str, str | None]) -> None:
    for path, text in files.items():
        if text is None:
            (repo / path).unlink()
        else:
            _write(repo, path, text)


@pytest.mark.parametrize(
    "mutation", ["VALUES.append(2)", "VALUES[0] = 2", "VALUES = [1]"]
)
def test_mutated_case_constants_are_not_independent_literal_totals(mutation):
    source = (
        "import pytest\nVALUES = [0, 1]\n"
        + mutation
        + "\n@pytest.mark.parametrize('value', VALUES)\ndef test_values(value):\n    assert True\n"
    )
    test = collect_tests("tests/test_values.py", source)[0]
    assert test.parametrized and test.param_cases is None


_GENERATE_HOOK = (
    "def pytest_generate_tests(metafunc):\n"
    "    if 'value' in metafunc.fixturenames:\n"
    "        metafunc.parametrize('value', {expr})\n"
)

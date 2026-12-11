from tarpack.select import (
    apply_excludes,
    archive_name,
    exclude,
    group_by_directory,
    is_hidden,
    read_ignore_file,
    top_level,
)

NAMES = ["setup.py", "src/app.py", "src/app.pyc", "notes.txt~", ".git/config", "README"]


def test_apply_default_excludes():
    assert apply_excludes(NAMES) == ["setup.py", "src/app.py", "README"]


def test_exclude_whole_name_only():
    names = ["setup.py", "copy", "build.pyz", "lib/util.py", "pyproject.toml"]
    assert exclude(names, "*.py") == ["copy", "build.pyz", "pyproject.toml"]


def test_exclude_literal_name():
    assert exclude(["README", "README.md"], "README.md") == ["README"]


def test_read_ignore_file():
    lines = ["# build output\n", "dist/*\n", "\n", "  *.egg-info/*  \n"]
    assert read_ignore_file(lines) == ["dist/*", "*.egg-info/*"]


def test_is_hidden():
    assert is_hidden(".git/config")
    assert is_hidden("src/.cache/x")
    assert not is_hidden("./src/app.py")


def test_top_level():
    assert top_level(NAMES) == [".git", "README", "notes.txt~", "setup.py", "src"]


def test_archive_name():
    assert archive_name("my-tool", "1.2") == "my_tool-1.2.tar.gz"


def test_group_by_directory():
    assert group_by_directory(["a.py", "src/b.py", "src/c.py"]) == {"": ["a.py"], "src": ["b.py", "c.py"]}

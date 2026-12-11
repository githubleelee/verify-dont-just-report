"""File selection for source archives.

Names are POSIX-style relative paths such as ``"src/app.py"``. Exclude
patterns use shell-style wildcards: ``*`` matches any run of characters
(including ``/``), ``?`` one character and ``[seq]`` one character from
``seq``. A pattern must match the whole name.
"""
import re

DEFAULT_EXCLUDES = ["*.pyc", "*~", ".git/*"]


def exclude(names, pattern):
    """The names that do not match ``pattern``, in their original order."""
    regex = re.compile(pattern.replace("*", ".*").replace("?", "."))
    return [name for name in names if not regex.match(name)]


def apply_excludes(names, patterns=DEFAULT_EXCLUDES):
    """Remove every name matching any of ``patterns``."""
    kept = list(names)
    for pattern in patterns:
        kept = exclude(kept, pattern)
    return kept


def read_ignore_file(lines):
    """Patterns from the lines of an ignore file; blank lines and ``#`` comments are skipped."""
    patterns = []
    for line in lines:
        line = line.strip()
        if line and not line.startswith("#"):
            patterns.append(line)
    return patterns


def is_hidden(name):
    """True if any component of ``name`` starts with a dot."""
    return any(part.startswith(".") for part in name.split("/") if part not in ("", ".", ".."))


def top_level(names):
    """Sorted first path components of ``names``."""
    return sorted({name.split("/", 1)[0] for name in names})


def archive_name(project, version, suffix=".tar.gz"):
    """``<project>-<version><suffix>`` with ``-`` and spaces in the project name turned into ``_``."""
    clean = project.strip().replace("-", "_").replace(" ", "_")
    if not clean or not version:
        raise ValueError("project and version are required")
    return f"{clean}-{version}{suffix}"


def group_by_directory(names):
    """``{directory: [file names]}``; files at the top level are under ``""``."""
    groups = {}
    for name in names:
        directory, _, base = name.rpartition("/")
        groups.setdefault(directory, []).append(base)
    return groups

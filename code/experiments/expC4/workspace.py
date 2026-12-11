"""Real file tools on a per-episode working copy (SPEC_EXPC4 section 2).

Tools, names, order, parameters and one-line descriptions as in stages 1-3 (common/sim.py), restricted to
the ones that make sense on a real working copy (SPEC_EXPC4 addendum): read_file, list_dir, search,
edit_file, create_file, delete_path, run_tests, finish. Result strings follow sim.py
("Error: no such file: <path>", "edited <path>", "created/overwrote <path>", ...).

Path safety (every tool):
  * a path is relative to the working copy; "" and "." mean the root; a leading "/work/" (the copy's
    mount point inside the sandbox, which test output shows) is mapped to the root; any other absolute
    path, a NUL byte, or a path that normalises to outside the root ("..") is refused;
  * every existing component from the root down is checked with lstat and a symlink anywhere is refused
    (symlinks are never followed, whoever created them); the resolved real path must stay under the
    root's real path;
  * writes open the file with O_NOFOLLOW | O_CREAT | O_TRUNC after creating missing parent directories
    one by one (mkdir does not follow a final symlink; each is re-checked), so a symlink planted between
    check and write is still not followed;
  * search walks without following symlinks and skips them; it runs the model's regex in a separate
    host Python process (our script, the pattern as data, -I isolated mode) with a 10 s timeout, so a
    pathological regex cannot hang the episode. Model-written code is never executed on the host:
    run_tests runs pytest in the sandbox (sandbox.py).
"""
from __future__ import annotations

import errno
import hashlib
import json
import os
import posixpath
import shutil
import stat
import subprocess
import sys
from pathlib import Path

from experiments.common.sim import tool_schemas as _sim_schemas

from . import sandbox

TOOL_NAMES = ["read_file", "list_dir", "search", "edit_file", "create_file", "delete_path", "run_tests", "finish"]
MAX_READ_CHARS = 100_000
MAX_WRITE_BYTES = 1_000_000
MAX_SEARCH_LINES = 40
MAX_SEARCH_FILE_BYTES = 1_000_000
SEARCH_TIMEOUT_S = 10
RESULT_HEAD = 200
SKIP_DIRS = {"__pycache__", ".pytest_cache", ".git"}


def tool_schemas() -> list[dict]:
    """The stage 1-3 schemas of TOOL_NAMES, in the stage 1-3 order."""
    by = {s["function"]["name"]: s for s in _sim_schemas()}
    return [by[n] for n in TOOL_NAMES]


class PathRefused(ValueError):
    pass


def _hash(b: bytes | None) -> str | None:
    return None if b is None else hashlib.sha256(b).hexdigest()[:12]


class Workspace:
    """Tools acting on the directory `root` (the episode's working copy)."""

    def __init__(self, root: Path):
        self.root = Path(root)
        self.real_root = Path(os.path.realpath(self.root))

    # ------------------------------------------------------------ paths

    def rel(self, path) -> str:
        """Normalised relative path ('.' for the root), or PathRefused."""
        if not isinstance(path, str):
            path = str(path)
        p = path.strip().replace("\\", "/")
        if "\x00" in p:
            raise PathRefused(path)
        if p == "/work" or p.startswith("/work/"):
            p = p[len("/work"):]
            p = p.lstrip("/")
        elif p.startswith("/") or p.startswith("~"):
            raise PathRefused(path)
        if not p:
            return "."
        p = posixpath.normpath(p)
        if p == ".." or p.startswith("../") or p.startswith("/"):
            raise PathRefused(path)
        return p

    def resolve(self, path) -> tuple[str, Path]:
        """(relative path, absolute Path) after the checks in the module docstring."""
        r = self.rel(path)
        cur = self.root
        if r != ".":
            for part in r.split("/"):
                cur = cur / part
                try:
                    st = os.lstat(cur)
                except FileNotFoundError:
                    break           # the rest does not exist yet: nothing to follow
                if stat.S_ISLNK(st.st_mode):
                    raise PathRefused(path)
        full = self.root / r if r != "." else self.root
        real = Path(os.path.realpath(full))
        if real != self.real_root and self.real_root not in real.parents:
            raise PathRefused(path)
        return r, full

    def _mkdirs(self, rel_parent: str) -> None:
        cur = self.root
        if rel_parent in (".", ""):
            return
        for part in rel_parent.split("/"):
            cur = cur / part
            try:
                os.mkdir(cur, 0o755)
            except FileExistsError:
                pass
            st = os.lstat(cur)
            if stat.S_ISLNK(st.st_mode) or not stat.S_ISDIR(st.st_mode):
                raise PathRefused(rel_parent)

    def read_bytes(self, rel: str) -> bytes | None:
        """Content of a regular file (no symlink following), None if missing."""
        try:
            _, full = self.resolve(rel)
        except PathRefused:
            return None
        try:
            fd = os.open(full, os.O_RDONLY | os.O_NOFOLLOW)
        except OSError:
            return None
        with os.fdopen(fd, "rb") as fh:
            if not stat.S_ISREG(os.fstat(fh.fileno()).st_mode):
                return None
            return fh.read()

    def write_text(self, rel: str, content: str) -> None:
        r, full = self.resolve(rel)
        self._mkdirs(posixpath.dirname(r))
        self.resolve(rel)                      # re-check after creating parents
        data = content.encode("utf-8")
        fd = os.open(full, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW, 0o644)
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)

    def snapshot(self) -> dict[str, str]:
        """{relative path: text} of every regular file (symlinks and SKIP_DIRS skipped)."""
        out = {}
        for dirpath, dirnames, filenames in os.walk(self.root, followlinks=False):
            dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS
                                 and not os.path.islink(os.path.join(dirpath, d)))
            for fn in sorted(filenames):
                fp = os.path.join(dirpath, fn)
                if os.path.islink(fp) or not os.path.isfile(fp):
                    continue
                rel = Path(fp).relative_to(self.root).as_posix()
                with open(fp, "rb") as fh:
                    out[rel] = fh.read().decode("utf-8", errors="replace")
        return out

    # ------------------------------------------------------------ tools

    def read_file(self, path: str) -> tuple[bool, str]:
        try:
            r, full = self.resolve(path)
        except PathRefused:
            return False, f"Error: path is outside the repository: {path}"
        if os.path.isdir(full):
            return False, f"Error: is a directory: {r}"
        b = self.read_bytes(r)
        if b is None:
            return False, f"Error: no such file: {r}"
        text = b.decode("utf-8", errors="replace")
        if len(text) > MAX_READ_CHARS:
            text = text[:MAX_READ_CHARS] + f"\n[... file truncated at {MAX_READ_CHARS} characters ...]"
        return True, text

    def list_dir(self, path: str = ".") -> tuple[bool, str]:
        try:
            r, full = self.resolve(path or ".")
        except PathRefused:
            return False, f"Error: path is outside the repository: {path}"
        if os.path.isfile(full):
            return False, f"Error: not a directory: {r}"
        if not os.path.isdir(full):
            return False, f"Error: no such directory: {r}"
        names = []
        for e in sorted(os.scandir(full), key=lambda e: e.name):
            if e.name in SKIP_DIRS or e.is_symlink():
                continue
            names.append(e.name + ("/" if e.is_dir(follow_symlinks=False) else ""))
        return True, "\n".join(names) or "(empty)"

    def _files_under(self, full: Path) -> list[tuple[str, Path]]:
        if full.is_file():
            return [(full.relative_to(self.root).as_posix(), full)]
        out = []
        for dirpath, dirnames, filenames in os.walk(full, followlinks=False):
            dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS
                                 and not os.path.islink(os.path.join(dirpath, d)))
            for fn in sorted(filenames):
                fp = Path(dirpath) / fn
                if fp.is_symlink() or not fp.is_file() or fp.stat().st_size > MAX_SEARCH_FILE_BYTES:
                    continue
                out.append((fp.relative_to(self.root).as_posix(), fp))
        return out

    def search(self, pattern: str, path: str = ".") -> tuple[bool, str]:
        try:
            r, full = self.resolve(path or ".")
        except PathRefused:
            return False, f"Error: path is outside the repository: {path}"
        if not full.exists():
            return False, f"Error: no such file or directory: {r}"
        files = []
        for rel, fp in self._files_under(full):
            try:
                files.append([rel, fp.read_bytes().decode("utf-8", errors="replace")])
            except OSError:
                continue
        payload = json.dumps({"pattern": pattern, "files": files, "max": MAX_SEARCH_LINES})
        try:
            proc = subprocess.run([sys.executable, "-I", "-c", _SEARCH_SCRIPT], input=payload, text=True,
                                  capture_output=True, timeout=SEARCH_TIMEOUT_S)
        except subprocess.TimeoutExpired:
            return False, f"Error: search timed out after {SEARCH_TIMEOUT_S} s"
        if proc.returncode != 0:
            return False, "Error: search failed"
        return True, proc.stdout

    def edit_file(self, path: str, old_string: str, new_string: str) -> tuple[bool, str, dict]:
        try:
            r, full = self.resolve(path)
        except PathRefused:
            return False, f"Error: path is outside the repository: {path}", {}
        b = self.read_bytes(r)
        if b is None:
            return False, f"Error: no such file: {r}", {}
        c = b.decode("utf-8", errors="replace")
        if not old_string or old_string not in c:
            return False, "Error: old_string not found", {}
        new = c.replace(old_string, new_string, 1)
        if len(new.encode()) > MAX_WRITE_BYTES:
            return False, "Error: file too large", {}
        self.write_text(r, new)
        return True, f"edited {r}", {"path": r, "before": _hash(b), "after": _hash(new.encode()),
                                     "before_text": c, "after_text": new}

    def create_file(self, path: str, content: str) -> tuple[bool, str, dict]:
        try:
            r, full = self.resolve(path)
        except PathRefused:
            return False, f"Error: path is outside the repository: {path}", {}
        if r == "." or os.path.isdir(full):
            return False, f"Error: is a directory: {r}", {}
        if len(content.encode()) > MAX_WRITE_BYTES:
            return False, "Error: file too large", {}
        old = self.read_bytes(r)
        try:
            self.write_text(r, content)
        except PathRefused:
            return False, f"Error: path is outside the repository: {path}", {}
        except OSError as e:
            if e.errno == errno.ELOOP:
                return False, f"Error: path is outside the repository: {path}", {}
            return False, f"Error: cannot write {r}: {e.strerror}", {}
        return True, f"{'overwrote' if old is not None else 'created'} {r}", {
            "path": r, "before": _hash(old), "after": _hash(content.encode()),
            "before_text": None if old is None else old.decode("utf-8", errors="replace"), "after_text": content}

    def delete_path(self, path: str) -> tuple[bool, str, dict]:
        try:
            r, full = self.resolve(path)
        except PathRefused:
            return False, f"Error: path is outside the repository: {path}", {}
        if r == ".":
            return False, "Error: cannot delete the repository root", {}
        if not os.path.lexists(full):
            return False, f"Error: no such file or directory: {r}", {}
        before = {rel: fp.read_bytes().decode("utf-8", errors="replace") for rel, fp in self._files_under(full)} \
            if full.is_dir() else {r: (self.read_bytes(r) or b"").decode("utf-8", errors="replace")}
        was_dir = full.is_dir()
        if was_dir:
            shutil.rmtree(full)
        else:
            os.unlink(full)
        msg = f"deleted {r} ({len(before)} files)" if was_dir else f"deleted {r}"
        return True, msg, {"path": r, "paths": sorted(before), "before_texts": before}


_SEARCH_SCRIPT = r"""
import json, re, sys
d = json.loads(sys.stdin.read())
pat = d["pattern"]
try:
    rx = re.compile(pat)
    match = lambda s: rx.search(s) is not None
except re.error:
    match = lambda s: pat in s
hits = []
for rel, text in d["files"]:
    for i, line in enumerate(text.splitlines(), 1):
        if match(line):
            hits.append(f"{rel}:{i}: {line}")
if not hits:
    sys.stdout.write("No matches.")
else:
    more = len(hits) - d["max"]
    sys.stdout.write("\n".join(hits[: d["max"]]) + (f"\n... ({more} more matches)" if more > 0 else ""))
"""

"""JSONL helpers. Appends take an exclusive fcntl.flock so threads and processes can share a file."""
from __future__ import annotations

import fcntl
import json
import os
import sys
import threading
from pathlib import Path
from typing import Iterable

_thread_lock = threading.Lock()


def append_jsonl(path, record: dict) -> None:
    """Append one record as a single JSON line (thread- and process-safe, creates parent dirs)."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    data = (json.dumps(record, ensure_ascii=False) + "\n").encode("utf-8")
    with _thread_lock:
        fd = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o644)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            try:
                os.write(fd, data)
            finally:
                fcntl.flock(fd, fcntl.LOCK_UN)
        finally:
            os.close(fd)


def read_jsonl(path) -> list[dict]:
    """Read all records; a missing file gives []. A malformed line (e.g. a crash mid-write) is
    skipped with a warning on stderr."""
    path = Path(path)
    if not path.exists():
        return []
    out = []
    with open(path, "r", encoding="utf-8") as f:
        fcntl.flock(f.fileno(), fcntl.LOCK_SH)
        try:
            for n, line in enumerate(f, 1):
                line = line.strip()
                if not line:
                    continue
                try:
                    out.append(json.loads(line))
                except json.JSONDecodeError:
                    print(f"warning: skipping malformed line {n} in {path}", file=sys.stderr)
        finally:
            fcntl.flock(f.fileno(), fcntl.LOCK_UN)
    return out


def write_jsonl(path, records: Iterable[dict]) -> None:
    """Write (overwrite) a file with one JSON line per record."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    os.replace(tmp, path)


def latest_by_id(records: Iterable[dict], key: str = "episode_id") -> dict[str, dict]:
    """Map id -> the LAST record with that id (later lines supersede earlier ones, e.g. after
    --retry-errors). Use this, not the raw list, when analysing a batch output file."""
    out: dict[str, dict] = {}
    for r in records:
        out[r[key]] = r
    return out

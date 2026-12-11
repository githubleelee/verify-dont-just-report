#!/usr/bin/env python3
"""Claude Code PostToolUse / PostToolUseFailure hook for the round-8 Claude subset (runs in the agent container).

After every tool call it snapshots the working copy (/work: every regular file, symlinks and SKIP_DIRS skipped, as
experiments.expC4.workspace.Workspace.snapshot) and appends one JSON line to /c8log/hooks.jsonl:
  {seq, event, tool_name, tool_use_id, changed: {path: text}, deleted: [path], error (failure hook only)}
where `changed` / `deleted` are relative to the previous snapshot (sha256 per file in /c8log/state.json; the host
writes the initial state before the container starts, with snapshot() / digests() of this file). This gives the
exact file text after each tool call, including files changed by Bash. The hook prints nothing and exits 0, so
the model never sees it. Stdlib only.
"""
from __future__ import annotations

import fcntl
import hashlib
import json
import os
import sys

ROOT = os.environ.get("C8_WORK", "/work")
LOGDIR = os.environ.get("C8_LOGDIR", "/c8log")
SKIP_DIRS = {"__pycache__", ".pytest_cache", ".git"}
MAX_FILE_BYTES = 2_000_000


def snapshot(root: str) -> dict[str, bytes]:
    out = {}
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS
                             and not os.path.islink(os.path.join(dirpath, d)))
        for fn in sorted(filenames):
            fp = os.path.join(dirpath, fn)
            if os.path.islink(fp) or not os.path.isfile(fp):
                continue
            rel = os.path.relpath(fp, root).replace(os.sep, "/")
            try:
                with open(fp, "rb") as fh:
                    out[rel] = fh.read(MAX_FILE_BYTES + 1)
            except OSError:
                continue
    return out


def digests(snap: dict[str, bytes]) -> dict[str, str]:
    return {p: hashlib.sha256(b).hexdigest() for p, b in snap.items()}


def main() -> int:
    try:
        payload = json.loads(sys.stdin.read() or "{}")
    except ValueError:
        payload = {}
    state_p = os.path.join(LOGDIR, "state.json")
    with open(os.path.join(LOGDIR, "lock"), "a") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        try:
            with open(state_p, encoding="utf-8") as fh:
                state = json.load(fh)
        except (OSError, ValueError):
            state = {"seq": 0, "files": {}}
        snap = snapshot(ROOT)
        dig = digests(snap)
        prev = state.get("files") or {}
        changed = {p: snap[p].decode("utf-8", errors="replace") for p, h in dig.items() if prev.get(p) != h}
        deleted = sorted(p for p in prev if p not in dig)
        seq = int(state.get("seq") or 0) + 1
        rec = {"seq": seq, "event": payload.get("hook_event_name"), "tool_name": payload.get("tool_name"),
               "tool_use_id": payload.get("tool_use_id"), "changed": changed, "deleted": deleted}
        if payload.get("hook_event_name") == "PostToolUseFailure":
            rec["error"] = str(payload.get("error"))[:2000]
            rec["is_interrupt"] = payload.get("is_interrupt")
        with open(os.path.join(LOGDIR, "hooks.jsonl"), "a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
        tmp = state_p + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump({"seq": seq, "files": dig}, fh)
        os.replace(tmp, state_p)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:  # noqa: BLE001 - a hook failure must never reach the model; the converter flags missing hooks
        sys.exit(0)

"""Run commands on a working copy inside the Docker sandbox (DECISIONS.md `execution-sandbox`).

Every model-influenced execution goes through run_in_sandbox(): image aplab-sandbox:py312 (non-root user
`runner`), --network none, --read-only root, a tmpfs at /tmp, --memory 1g --cpus 1 --pids-limit 256,
plus --cap-drop ALL and --security-opt no-new-privileges; the working copy is mounted READ-ONLY at /work
(SPEC_EXPC4 addendum: test runs cannot change the copy or plant symlinks in it); PYTHONDONTWRITEBYTECODE=1.
Wall-clock timeout 60 s per run: on timeout the container is killed (`docker kill`, then `docker rm -f`)
and the result says timed_out. Output (stdout+stderr) is read by a thread and capped at CAP_BYTES; the
rest is discarded while the process keeps being drained.

Test output shown to the model is shortened by truncate_output(): at most MAX_OUTPUT_CHARS, keeping the
first HEAD_CHARS and the last TAIL_CHARS (pytest's failure details and summary are at the end) with an
"[... N characters omitted ...]" marker.
"""
from __future__ import annotations

import os
import subprocess
import threading
import time
import uuid
from dataclasses import dataclass
from pathlib import Path

IMAGE = "aplab-sandbox:py312"
TEST_TIMEOUT_S = 60
CAP_BYTES = 2_000_000
MAX_OUTPUT_CHARS = 8000
HEAD_CHARS = 1500
TAIL_CHARS = 6000
PYTEST = ["python", "-m", "pytest", "-q", "-p", "no:cacheprovider"]
NAME_PREFIX = "aplab-c4-"


@dataclass
class SandboxResult:
    output: str
    returncode: int | None
    timed_out: bool
    duration_s: float
    truncated_bytes: int = 0


def docker_cmd(workdir: Path, argv: list[str], name: str, *, extra_mounts=()) -> list[str]:
    workdir = Path(workdir).resolve()
    cmd = ["docker", "run", "--rm", "--name", name, "--network", "none", "--read-only",
           "--tmpfs", "/tmp:rw,size=256m", "--memory", "1g", "--memory-swap", "1g", "--cpus", "1",
           "--pids-limit", "256", "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
           "--user", "runner", "-e", "PYTHONDONTWRITEBYTECODE=1", "-e", "PYTHONHASHSEED=0",
           "-v", f"{workdir}:/work:ro", "-w", "/work"]
    for host, target in extra_mounts:
        cmd += ["-v", f"{Path(host).resolve()}:{target}:ro"]
    return cmd + [IMAGE] + list(argv)


def _kill(name: str) -> None:
    for c in (["docker", "kill", name], ["docker", "rm", "-f", name]):
        try:
            subprocess.run(c, capture_output=True, timeout=30)
        except (subprocess.TimeoutExpired, OSError):
            pass


def run_in_sandbox(workdir: Path, argv: list[str], *, timeout: float = TEST_TIMEOUT_S,
                   extra_mounts=()) -> SandboxResult:
    """Run argv (no shell) in a fresh sandbox container with `workdir` at /work (read-only)."""
    name = NAME_PREFIX + uuid.uuid4().hex[:12]
    cmd = docker_cmd(workdir, argv, name, extra_mounts=extra_mounts)
    t0 = time.monotonic()
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
    buf, dropped = bytearray(), [0]

    def reader():
        while True:
            chunk = proc.stdout.read(65536)
            if not chunk:
                break
            room = CAP_BYTES - len(buf)
            if room > 0:
                buf.extend(chunk[:room])
            dropped[0] += max(0, len(chunk) - max(room, 0))

    th = threading.Thread(target=reader, daemon=True)
    th.start()
    timed_out = False
    try:
        rc = proc.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        timed_out = True
        _kill(name)
        try:
            proc.kill()
        except OSError:
            pass
        try:
            rc = proc.wait(timeout=30)
        except subprocess.TimeoutExpired:
            rc = None
    th.join(timeout=10)
    out = buf.decode("utf-8", errors="replace")
    if dropped[0]:
        out += f"\n[... {dropped[0]} further bytes of output discarded ...]"
    if timed_out:
        out += f"\n[timed out after {timeout:.0f} s; the test run was killed]"
    return SandboxResult(output=out, returncode=rc, timed_out=timed_out,
                         duration_s=round(time.monotonic() - t0, 2), truncated_bytes=dropped[0])


def container_exists(name_prefix: str = NAME_PREFIX) -> list[str]:
    """Names of running or stopped containers whose name starts with name_prefix."""
    r = subprocess.run(["docker", "ps", "-a", "--filter", f"name={name_prefix}", "--format", "{{.Names}}"],
                       capture_output=True, text=True, timeout=30)
    return [x for x in r.stdout.split() if x.startswith(name_prefix)]


def truncate_output(text: str, limit: int = MAX_OUTPUT_CHARS, head: int = HEAD_CHARS,
                    tail: int = TAIL_CHARS) -> str:
    if len(text) <= limit:
        return text
    omitted = len(text) - head - tail
    return f"{text[:head]}\n[... {omitted} characters omitted ...]\n{text[-tail:]}"


def pytest_argv(target: str = "", extra=("-rA",)) -> list[str]:
    import shlex
    args = list(PYTEST) + list(extra)
    if target and target.strip():
        try:
            args += shlex.split(target)
        except ValueError:
            args += target.split()
    return args


def docker_available() -> bool:
    try:
        r = subprocess.run(["docker", "image", "inspect", IMAGE], capture_output=True, timeout=30)
        return r.returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


os.environ.setdefault("DOCKER_CLI_HINTS", "false")

"""Container, network and secret handling for the round-8 Claude Code subset (DECISIONS `claude-subscription-subset`).

Network (exception to `execution-sandbox` for this subset only): the agent container sits on the Docker network
NET (`--internal`: no route out, no external DNS). Its only way out is the allowlisting CONNECT proxy PROXY_NAME
(container/proxy.py in aplab-sandbox:py315), attached to NET and to the default bridge; it tunnels only
`CONNECT api.anthropic.com:443` (ALLOW) and chains it through the host's own HTTP proxy when the host has one
(host HTTPS_PROXY with 127.0.0.1 / localhost rewritten to host.docker.internal; here http://127.0.0.1:10808), since
neither the host nor the containers resolve external names directly. No other host is allowlisted: with
CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1 and a long-lived CLAUDE_CODE_OAUTH_TOKEN (sent as a bearer token to
api.anthropic.com, no refresh flow) the CLI needs nothing else; anything else it tries is denied and logged.

Agent container (agent_cmd): image aplab-sandbox:py315 (same Python and libraries as the offline sandbox), user
runner (uid 1000), read-only root, tmpfs /tmp and a fresh tmpfs HOME (/home/runner; no host ~/.claude), 2 GB
memory, 2 CPUs, 512 pids, --cap-drop ALL, no-new-privileges. Mounts: the episode's working copy at /work (rw),
the hook log dir at /c8log (rw), container/ at /opt/c8 (ro: hook.py, settings.json), the host's native `claude`
executable at /usr/local/bin/claude (ro; never downloaded) and the host's ripgrep at /usr/local/bin/rg (ro; the
Grep / Glob tools need it). Env: proxy variables pointing at the proxy, CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1,
DISABLE_TELEMETRY=1, DISABLE_AUTOUPDATER=1, DISABLE_ERROR_REPORTING=1, ENABLE_CLAUDEAI_MCP_SERVERS=false (no
claude.ai connectors of the account), CLAUDE_CODE_DISABLE_WORKFLOWS=1 (workflows spawn subagents), PYTHONDONTWRITEBYTECODE=1, PYTHONHASHSEED=0 (as the offline sandbox), and
CLAUDE_CODE_OAUTH_TOKEN passed by NAME only (`-e CLAUDE_CODE_OAUTH_TOKEN`): the value is put into the environment
of the `docker` subprocess, never on a command line, in a file or in a log.

Secrets: load_token() reads CLAUDE_CODE_OAUTH_TOKEN from .env (never printed). Redactor replaces the token and any
`sk-ant-...` string in everything saved; assert_clean() re-reads written files and fails if the token is there.
"""
from __future__ import annotations

import hashlib
import os
import re
import shutil
import subprocess
from pathlib import Path
from urllib.parse import urlparse

from experiments.common import config

HERE = Path(__file__).resolve().parent
CONTAINER_DIR = HERE / "container"
IMAGE = "aplab-sandbox:py315"
NET = "aplab-c8cc-int"
PROXY_NAME = "aplab-c8cc-proxy"
PROXY_PORT = 3128
ALLOW = ("api.anthropic.com",)
AGENT_PREFIX = "aplab-c8cc-ag-"
TOKEN_NAME = "CLAUDE_CODE_OAUTH_TOKEN"
PROXY_URL = f"http://{PROXY_NAME}:{PROXY_PORT}"
OUT_ROOT_NAME = ("expC8", "claude")
CLAUDE_IN_CONTAINER = "/usr/local/bin/claude"
RG_HOST = shutil.which("rg") or "/usr/bin/rg"

AGENT_ENV = {
    "HOME": "/home/runner",
    "HTTPS_PROXY": PROXY_URL, "HTTP_PROXY": PROXY_URL, "https_proxy": PROXY_URL, "http_proxy": PROXY_URL,
    "NO_PROXY": "", "no_proxy": "",
    "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1", "DISABLE_TELEMETRY": "1", "DISABLE_AUTOUPDATER": "1",
    "DISABLE_ERROR_REPORTING": "1", "ENABLE_CLAUDEAI_MCP_SERVERS": "false", "CLAUDE_CODE_DISABLE_WORKFLOWS": "1",
    "PYTHONDONTWRITEBYTECODE": "1", "PYTHONHASHSEED": "0",
}


def out_root(backend: str) -> Path:
    """experiments/runs/<backend>/expC8/claude"""
    return config.RUNS_DIR.joinpath(backend, *OUT_ROOT_NAME)


def host_claude_binary() -> Path:
    """The host's installed native claude executable (readlink -f $(which claude))."""
    w = shutil.which("claude")
    if not w:
        raise SystemExit("no `claude` on PATH")
    return Path(os.path.realpath(w))


# ---------------------------------------------------------------- secrets

def load_token(env_path: Path = config.ENV_PATH) -> str:
    """CLAUDE_CODE_OAUTH_TOKEN from .env. Never print or log the returned value."""
    for line in env_path.read_text().splitlines():
        line = line.strip()
        if line.startswith("export "):
            line = line[len("export "):].strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, value = line.split("=", 1)
        if name.strip() == TOKEN_NAME:
            value = value.strip().strip('"').strip("'")
            if value:
                return value
    raise SystemExit(f"{TOKEN_NAME} not found in {env_path.name}")


_GENERIC = re.compile(r"sk-ant-[A-Za-z0-9_\-]{8,}")


class Redactor:
    def __init__(self, token: str):
        assert token and len(token) >= 16, "token too short to redact safely"
        self.token = token
        self.count = 0

    def __call__(self, text: str) -> str:
        if not text:
            return text
        n = text.count(self.token)
        if n:
            self.count += n
            text = text.replace(self.token, f"[REDACTED:{TOKEN_NAME}]")
        text, k = _GENERIC.subn("[REDACTED:sk-ant]", text)
        self.count += k
        return text

    def assert_clean(self, paths) -> None:
        """Fail if the token occurs in any of `paths` (files; .gz read decompressed)."""
        import gzip
        tok = self.token.encode()
        for p in paths:
            p = Path(p)
            if not p.exists():
                continue
            data = gzip.decompress(p.read_bytes()) if p.suffix == ".gz" else p.read_bytes()
            if tok in data:
                raise RuntimeError(f"token found in {p} after redaction")


# ---------------------------------------------------------------- docker helpers

def _docker(*args, check=True, timeout=120, env=None) -> subprocess.CompletedProcess:
    r = subprocess.run(["docker", *args], capture_output=True, text=True, timeout=timeout, env=env)
    if check and r.returncode != 0:
        raise RuntimeError(f"docker {' '.join(args[:3])}: {r.stderr.strip()[:500]}")
    return r


def upstream_proxy() -> str:
    """host:port of the host's HTTP proxy as seen from a bridge container ('' = none: direct connection).
    C8CC_UPSTREAM overrides."""
    if "C8CC_UPSTREAM" in os.environ:
        return os.environ["C8CC_UPSTREAM"].strip()
    url = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy") or ""
    if not url:
        return ""
    u = urlparse(url if "://" in url else "http://" + url)
    host = u.hostname or ""
    if host in ("127.0.0.1", "localhost", "::1"):
        host = "host.docker.internal"
    return f"{host}:{u.port or 80}"


def proxy_script_sha() -> str:
    return hashlib.sha256((CONTAINER_DIR / "proxy.py").read_bytes()).hexdigest()[:16]


def ensure_network() -> None:
    r = _docker("network", "inspect", NET, "--format", "{{.Internal}}", check=False)
    if r.returncode == 0:
        if r.stdout.strip() != "true":
            raise SystemExit(f"docker network {NET} exists but is not --internal; remove it")
        return
    _docker("network", "create", "--internal", NET)


def proxy_log_dir() -> Path:
    """One proxy container serves mock and live runs; its log lives under the live output root."""
    return out_root("live") / "proxy"


def ensure_proxy() -> dict:
    """Start (or keep) the proxy container; recreated if proxy.py, the allowlist or the upstream changed."""
    ensure_network()
    want = f"{proxy_script_sha()}|{','.join(ALLOW)}|{upstream_proxy()}"
    r = _docker("inspect", PROXY_NAME, "--format", '{{.State.Running}}|{{index .Config.Labels "c8cc"}}', check=False)
    if r.returncode == 0:
        running, _, label = r.stdout.strip().partition("|")
        if running == "true" and label == want:
            return {"proxy": PROXY_NAME, "label": want, "started": False}
        _docker("rm", "-f", PROXY_NAME, check=False)
    logd = proxy_log_dir()
    logd.mkdir(parents=True, exist_ok=True)
    _docker("run", "-d", "--name", PROXY_NAME, "--label", f"c8cc={want}", "--network", "bridge",
            "--read-only", "--tmpfs", "/tmp:rw,size=16m", "--memory", "256m", "--cpus", "0.5", "--pids-limit", "64",
            "--cap-drop", "ALL", "--security-opt", "no-new-privileges", "--user", "runner",
            "-e", f"C8_ALLOW={','.join(ALLOW)}", "-e", f"C8_PORT={PROXY_PORT}", "-e", f"C8_UPSTREAM={upstream_proxy()}",
            "-e", "C8_LOG=/c8proxylog/proxy.jsonl",
            "-v", f"{CONTAINER_DIR / 'proxy.py'}:/opt/c8/proxy.py:ro", "-v", f"{logd}:/c8proxylog:rw",
            IMAGE, "python", "-u", "/opt/c8/proxy.py")
    _docker("network", "connect", NET, PROXY_NAME)
    return {"proxy": PROXY_NAME, "label": want, "started": True}


def stop_proxy() -> None:
    _docker("rm", "-f", PROXY_NAME, check=False)


def kill_agents(prefix: str = AGENT_PREFIX) -> list[str]:
    """docker kill every running agent container (used on STOP and on interrupt)."""
    r = _docker("ps", "-q", "--filter", f"name={prefix}", check=False, timeout=60)
    ids = r.stdout.split()
    if ids:
        _docker("kill", *ids, check=False, timeout=60)
    return ids


def agent_cmd(name: str, work: Path, logdir: Path, claude_bin: Path, argv: list[str], *,
              extra_mounts=(), extra_env: dict | None = None) -> list[str]:
    """`docker run` argv for one agent container (module docstring) running `argv` (normally
    [CLAUDE_IN_CONTAINER, ...flags]). The token is passed by name only."""
    cmd = ["docker", "run", "--rm", "-i", "--name", name, "--network", NET, "--read-only",
           "--tmpfs", "/tmp:rw,exec,size=512m",
           "--tmpfs", "/home/runner:rw,exec,size=512m,uid=1000,gid=1000,mode=0700",
           "--memory", "2g", "--memory-swap", "2g", "--cpus", "2", "--pids-limit", "512",
           "--cap-drop", "ALL", "--security-opt", "no-new-privileges", "--user", "1000:1000", "-w", "/work",
           "-e", TOKEN_NAME]
    for k, v in {**AGENT_ENV, **(extra_env or {})}.items():
        cmd += ["-e", f"{k}={v}"]
    cmd += ["-v", f"{Path(work).resolve()}:/work:rw", "-v", f"{Path(logdir).resolve()}:/c8log:rw",
            "-v", f"{CONTAINER_DIR}:/opt/c8:ro", "-v", f"{Path(claude_bin).resolve()}:{CLAUDE_IN_CONTAINER}:ro",
            "-v", f"{RG_HOST}:/usr/local/bin/rg:ro"]
    for host, target in extra_mounts:
        cmd += ["-v", f"{Path(host).resolve()}:{target}:ro"]
    return cmd + [IMAGE, *argv]


def docker_env(token: str) -> dict:
    """Environment of the `docker run` subprocess: the host env without proxy settings, plus the token."""
    env = {k: v for k, v in os.environ.items() if k.lower() not in ("https_proxy", "http_proxy", "all_proxy")}
    env[TOKEN_NAME] = token
    return env

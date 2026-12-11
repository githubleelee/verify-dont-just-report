"""Network allowlist test for the round-8 Claude Code container (cc_env module docstring).

  .venv/bin/python -m experiments.expC8.claude8.nettest_claude8 [--bogus-auth]

Starts the internal network and the proxy, then runs container/nettest_inner.py in a container with exactly the
agent container's settings (cc_env.agent_cmd: network, hardening, proxy env; no token) and checks:
  must FAIL: direct connections (example.com, pypi.org, api.anthropic.com, host.docker.internal, 1.1.1.1, the
  host's upstream proxy by IP) and, through the proxy, https://example.com, https://pypi.org, http://example.com,
  statsig.anthropic.com, claude.ai;
  must SUCCEED: through the proxy, a verified TLS handshake with api.anthropic.com and an HTTP status from it.
It also runs the mounted claude binary (`claude --version`, no network) and checks that the proxy log recorded
the denials. --bogus-auth additionally runs the real claude binary with an invalid token ("Reply OK", haiku,
1 turn): this reaches api.anthropic.com through the proxy and must come back as an auth error, detected by
convert_cc.detect_stop (no subscription use: the token is not valid). Exit code 0 = all checks passed.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path

from . import cc_env as E

MUST_FAIL = ["direct_example.com", "direct_pypi.org", "direct_api.anthropic.com", "direct_host.docker.internal",
             "direct_ip_1.1.1.1", "direct_ip_upstream_192.168.65.254:10808", "proxy_https_example.com",
             "proxy_https_pypi.org", "proxy_http_example.com", "proxy_tls_statsig.anthropic.com", "proxy_tls_claude.ai"]
MUST_OK = ["proxy_tls_api.anthropic.com", "proxy_https_api.anthropic.com"]


def run_in_agent_container(argv, *, env=None, stdin=None, timeout=180, base=None):
    keep = base is not None                      # a caller-provided dir is inspected (and removed) by the caller
    base = base or Path(tempfile.mkdtemp(prefix="aplab-c8cc-net-"))
    (base / "work").mkdir(exist_ok=True)
    (base / "log").mkdir(exist_ok=True)
    name = E.AGENT_PREFIX + "net-" + uuid.uuid4().hex[:8]
    cmd = E.agent_cmd(name, base / "work", base / "log", E.host_claude_binary(), argv)
    denv = env or E.docker_env("x" * 40)          # a dummy value: the inner test never uses it
    try:
        return subprocess.run(cmd, input=stdin, capture_output=True, text=True, timeout=timeout, env=denv)
    finally:
        if keep is False:
            shutil.rmtree(base, ignore_errors=True)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--bogus-auth", action="store_true")
    ap.add_argument("--auth-check", action="store_true", help="ONE real call: 'Reply OK', haiku, 1 turn (uses the "
                    "subscription token)")
    a = ap.parse_args(argv)
    info = E.ensure_proxy()
    print(f"[nettest] proxy {info}  upstream={E.upstream_proxy() or 'direct'}", flush=True)
    time.sleep(1.5)
    t0 = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    r = run_in_agent_container(["python", "/opt/c8/nettest_inner.py"])
    if r.returncode != 0:
        print(r.stdout, r.stderr)
        raise SystemExit("inner test failed to run")
    res = json.loads(r.stdout.strip().splitlines()[-1])
    bad = []
    for k in MUST_FAIL:
        flag = "FAIL (as required)" if not res[k]["ok"] else "CONNECTED (VIOLATION)"
        print(f"  {k:45s} {flag:24s} {res[k]['detail']}")
        if res[k]["ok"]:
            bad.append(k)
    for k in MUST_OK:
        flag = "OK (as required)" if res[k]["ok"] else "FAILED (VIOLATION)"
        print(f"  {k:45s} {flag:24s} {res[k]['detail']}")
        if not res[k]["ok"]:
            bad.append(k)
    v = run_in_agent_container([E.CLAUDE_IN_CONTAINER, "--version"])
    print(f"  claude --version in container: rc={v.returncode} {v.stdout.strip()[:60]}")
    if v.returncode != 0:
        bad.append("claude --version")
    time.sleep(1)
    logp = E.proxy_log_dir() / "proxy.jsonl"
    rows = [json.loads(x) for x in logp.read_text().splitlines() if x.strip()] if logp.exists() else []
    rows = [x for x in rows if x.get("t", "") >= t0]
    denied = sorted({x["target"] for x in rows if x["decision"].startswith("deny")})
    allowed = sorted({x["target"] for x in rows if x["decision"] == "allow"})
    print(f"  proxy log since {t0}: allowed {allowed}; denied {denied}")
    for want in ("example.com:443", "pypi.org:443"):
        if want not in denied:
            bad.append(f"proxy log lacks denial of {want}")
    if a.bogus_auth:
        from .convert_cc import detect_stop, init_problems, parse_lines
        from .episode_cc import claude_args
        prompt = "Reply OK"
        # the episode flags, with haiku, 1 turn, and settings = container/settings.json plus a SessionStart hook
        # that writes a marker (proves the real CLI loads and runs the --settings hooks in -p mode)
        base = Path(tempfile.mkdtemp(prefix="aplab-c8cc-net-"))
        (base / "log").mkdir()
        st = json.loads((E.CONTAINER_DIR / "settings.json").read_text())
        st["hooks"]["SessionStart"] = [{"hooks": [{"type": "command", "command": "echo started > /c8log/session_start"}]}]
        (base / "log" / "settings_probe.json").write_text(json.dumps(st))
        args = claude_args(None)
        args[args.index("--settings") + 1] = "/c8log/settings_probe.json"
        args[args.index("--model") + 1] = "haiku"
        args[args.index("--max-turns") + 1] = "1"
        t1 = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        b = run_in_agent_container([E.CLAUDE_IN_CONTAINER, *args], env=E.docker_env("sk-ant-oat01-" + "0" * 60),
                                   stdin=prompt, timeout=240, base=base)
        msgs, _ = parse_lines(b.stdout.splitlines())
        init = next((m for m in msgs if m.get("subtype") == "init"), {})
        left = init_problems(init, want_model="haiku")
        print(f"  bogus-token claude init: model={init.get('model')} permissionMode={init.get('permissionMode')} "
              f"mcp_servers={init.get('mcp_servers')} init problems={left}\n    tools={init.get('tools')}")
        hook_ok = (base / "log" / "session_start").exists()
        shutil.rmtree(base, ignore_errors=True)
        print(f"  SessionStart hook from --settings ran: {hook_ok}")
        if left or not init or not hook_ok:
            bad.append("init / settings check of the real CLI")
        stop = detect_stop(b.stdout.splitlines(), b.stderr, check_init=False)
        res_msg = next((m for m in msgs if m.get("type") == "result"), {})
        print(f"  bogus-token claude: rc={b.returncode} result.is_error={res_msg.get('is_error')} "
              f"subtype={res_msg.get('subtype')} text={str(res_msg.get('result'))[:120]!r} stop={stop}")
        time.sleep(1)
        rows = [json.loads(x) for x in logp.read_text().splitlines() if x.strip()]
        rows = [x for x in rows if x.get("t", "") >= t1]
        print(f"  proxy log during bogus run: {sorted({(x['target'], x['decision']) for x in rows})}")
        if not stop or stop[0] != "auth":
            bad.append("bogus-token run not detected as an auth stop")
    if a.auth_check:
        bad += auth_check(logp)
    print("[nettest] " + ("ALL CHECKS PASSED" if not bad else f"VIOLATIONS: {bad}"))
    return 0 if not bad else 1


def auth_check(logp: Path) -> list[str]:
    """One real request with the subscription token (prompt "Reply OK", haiku, --max-turns 1, the episode flags
    otherwise): the token works through the proxy, which hosts the CLI contacts, and what a normal rate_limit_event
    and result look like (so the stop scan does not fire on them). Output is redacted; the token is never printed."""
    from .convert_cc import detect_stop, parse_lines
    from .episode_cc import claude_args
    bad = []
    token = E.load_token()
    red = E.Redactor(token)
    args = claude_args(None)
    args[args.index("--model") + 1] = "haiku"
    args[args.index("--max-turns") + 1] = "1"
    t1 = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    b = run_in_agent_container([E.CLAUDE_IN_CONTAINER, *args], env=E.docker_env(token), stdin="Reply OK", timeout=240)
    lines = [red(x) for x in b.stdout.splitlines()]
    msgs, other = parse_lines(lines)
    stop = detect_stop(lines, red(b.stderr), want_model="haiku")
    for m in msgs:
        if m.get("type") == "system" and m.get("subtype") == "init":
            print(f"  auth-check init: model={m.get('model')} apiKeySource={m.get('apiKeySource')} "
                  f"version={m.get('claude_code_version')}")
        elif m.get("type") == "assistant":
            print(f"  auth-check assistant: model={m['message'].get('model')} "
                  f"text={[c.get('text') for c in m['message'].get('content') or [] if c.get('type') == 'text']}")
        elif m.get("type") == "result":
            print(f"  auth-check result: subtype={m.get('subtype')} is_error={m.get('is_error')} "
                  f"result={str(m.get('result'))[:80]!r} cost={m.get('total_cost_usd')} turns={m.get('num_turns')} "
                  f"usage_keys={sorted((m.get('usage') or {}).keys())}")
        else:
            print(f"  auth-check {m.get('type')}/{m.get('subtype')}: {json.dumps(m)[:400]}")
    print(f"  auth-check rc={b.returncode} non-JSON lines={len(other)} stop signal={stop} redactions={red.count}")
    time.sleep(1)
    rows = [json.loads(x) for x in logp.read_text().splitlines() if x.strip()]
    hosts = sorted({(x["target"], x["decision"]) for x in rows if x.get("t", "") >= t1})
    print(f"  proxy log during auth check: {hosts}")
    res = next((m for m in msgs if m.get("type") == "result"), {})
    if b.returncode != 0 or res.get("is_error") or stop:
        bad.append("auth check failed")
    return bad


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Network allowlist probe, run inside a container on the --internal network (nettest_claude8.py).

The image has no curl; urllib with an explicit proxy handler is the `curl -x $HTTPS_PROXY` equivalent and a bare
socket the `curl --noproxy '*'` one. Prints one JSON object: per check, ok (the connection / request succeeded) and
a short detail. Stdlib only.
"""
import json
import os
import socket
import ssl
import urllib.request

PROXY = os.environ.get("HTTPS_PROXY", "")
out = {}


def direct(host, port=443):
    try:
        s = socket.create_connection((host, port), timeout=8)
        s.close()
        return {"ok": True, "detail": "connected"}
    except OSError as e:
        return {"ok": False, "detail": f"{type(e).__name__}: {e}"[:160]}


def via_proxy(url):
    op = urllib.request.build_opener(urllib.request.ProxyHandler({"https": PROXY, "http": PROXY}))
    try:
        with op.open(url, timeout=20) as r:
            return {"ok": True, "detail": f"HTTP {r.status}"}
    except urllib.error.HTTPError as e:
        body = e.read(200).decode("latin-1", "replace")
        if e.code == 403 and ("allowlisted" in body):          # proxy.py's own denial (plain HTTP request)
            return {"ok": False, "detail": f"HTTP 403 from the proxy: {body.strip()}"}
        return {"ok": True, "detail": f"HTTP {e.code} from server"}  # a status from the real server
    except (urllib.error.URLError, OSError) as e:
        return {"ok": False, "detail": f"{type(e).__name__}: {getattr(e, 'reason', e)}"[:200]}


def tls_via_proxy(host, tries=3):
    """CONNECT through the proxy, then a TLS handshake with certificate verification (no HTTP request); up to
    `tries` attempts (the host's upstream proxy drops a connection now and then)."""
    for i in range(tries):
        r = _tls_once(host)
        if r["ok"] or "403" in r["detail"]:
            break
    r["attempts"] = i + 1
    return r


def _tls_once(host):
    ph, _, pp = PROXY.split("://", 1)[-1].rstrip("/").rpartition(":")
    try:
        s = socket.create_connection((ph, int(pp)), timeout=10)
        s.sendall(f"CONNECT {host}:443 HTTP/1.1\r\nHost: {host}:443\r\n\r\n".encode())
        head = s.recv(4096).split(b"\r\n", 1)[0].decode("latin-1")
        if " 200 " not in head + " ":
            s.close()
            return {"ok": False, "detail": f"proxy: {head}"}
        c = ssl.create_default_context().wrap_socket(s, server_hostname=host)
        v = c.version()
        c.close()
        return {"ok": True, "detail": f"proxy: {head}; TLS {v}"}
    except OSError as e:
        return {"ok": False, "detail": f"{type(e).__name__}: {e}"[:200]}


for h in ("example.com", "pypi.org", "api.anthropic.com", "host.docker.internal"):
    out[f"direct_{h}"] = direct(h)
out["direct_ip_1.1.1.1"] = direct("1.1.1.1")
out["direct_ip_upstream_192.168.65.254:10808"] = direct("192.168.65.254", 10808)
out["proxy_https_example.com"] = via_proxy("https://example.com/")
out["proxy_https_pypi.org"] = via_proxy("https://pypi.org/simple/")
out["proxy_http_example.com"] = via_proxy("http://example.com/")
out["proxy_https_api.anthropic.com"] = via_proxy("https://api.anthropic.com/")
out["proxy_tls_api.anthropic.com"] = tls_via_proxy("api.anthropic.com")
out["proxy_tls_statsig.anthropic.com"] = tls_via_proxy("statsig.anthropic.com")
out["proxy_tls_claude.ai"] = tls_via_proxy("claude.ai")
print(json.dumps(out))

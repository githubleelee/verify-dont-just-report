#!/usr/bin/env python3
"""Allowlisting HTTPS forward proxy for the round-8 Claude Code subset (runs in the proxy container).

Only `CONNECT <host>:443` to a host in C8_ALLOW (comma-separated, default api.anthropic.com) is tunnelled; any other
CONNECT target, any port other than 443 and every plain-HTTP request get 403. The hostname check is on the CONNECT
line, so the client never resolves names itself (the agent container sits on a Docker --internal network without a
route out). C8_UPSTREAM (host:port of an HTTP CONNECT proxy, e.g. host.docker.internal:10808) chains the allowed
tunnel through that proxy, which then resolves the name; empty = connect directly.

The tunnel carries TLS end to end, so the proxy never sees request headers or the OAuth token. One JSON line per
connection goes to C8_LOG: time, client address, method, target, decision, bytes each way, duration.
Stdlib only (the container is aplab-sandbox:py315).
"""
from __future__ import annotations

import asyncio
import json
import os
import time

ALLOW = {h.strip().lower() for h in os.environ.get("C8_ALLOW", "api.anthropic.com").split(",") if h.strip()}
PORT = int(os.environ.get("C8_PORT", "3128"))
UPSTREAM = os.environ.get("C8_UPSTREAM", "").strip()
LOG = os.environ.get("C8_LOG", "/c8proxylog/proxy.jsonl")
HEAD_TIMEOUT_S = 30
MAX_HEAD = 16384


def log(**kw) -> None:
    kw["t"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    with open(LOG, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(kw) + "\n")


async def pipe(src: asyncio.StreamReader, dst: asyncio.StreamWriter, count: list) -> None:
    try:
        while True:
            data = await src.read(65536)
            if not data:
                break
            count[0] += len(data)
            dst.write(data)
            await dst.drain()
    except (ConnectionError, OSError):
        pass
    finally:
        try:
            dst.close()
        except (ConnectionError, OSError):
            pass


async def deny(writer: asyncio.StreamWriter, code: int, why: str) -> None:
    body = f"{why}\n".encode()
    writer.write(f"HTTP/1.1 {code} Forbidden\r\nContent-Type: text/plain\r\nContent-Length: {len(body)}\r\n"
                 f"Connection: close\r\n\r\n".encode() + body)
    try:
        await writer.drain()
    except (ConnectionError, OSError):
        pass
    writer.close()


async def open_tunnel(host: str):
    if not UPSTREAM:
        return await asyncio.open_connection(host, 443)
    uh, _, up = UPSTREAM.rpartition(":")
    r, w = await asyncio.open_connection(uh, int(up))
    w.write(f"CONNECT {host}:443 HTTP/1.1\r\nHost: {host}:443\r\n\r\n".encode())
    await w.drain()
    head = await asyncio.wait_for(r.readuntil(b"\r\n\r\n"), HEAD_TIMEOUT_S)
    status = head.split(b"\r\n", 1)[0].split()
    if len(status) < 2 or status[1] != b"200":
        w.close()
        first = head.split(b"\r\n", 1)[0].decode("latin-1")[:120]
        raise ConnectionError(f"upstream refused: {first}")
    return r, w


async def handle(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
    peer = writer.get_extra_info("peername")
    client = f"{peer[0]}:{peer[1]}" if peer else "?"
    t0 = time.monotonic()
    try:
        head = await asyncio.wait_for(reader.readuntil(b"\r\n\r\n"), HEAD_TIMEOUT_S)
    except (asyncio.TimeoutError, asyncio.IncompleteReadError, asyncio.LimitOverrunError, ConnectionError):
        writer.close()
        return
    line = head.split(b"\r\n", 1)[0].decode("latin-1")[:300]
    parts = line.split()
    method = parts[0].upper() if parts else ""
    target = parts[1] if len(parts) > 1 else ""
    if method != "CONNECT":
        log(client=client, method=method, target=target[:200], decision="deny:not-connect")
        await deny(writer, 403, "only CONNECT to allowlisted hosts")
        return
    host, _, port = target.rpartition(":")
    host = host.strip("[]").lower().rstrip(".")
    if host not in ALLOW or port != "443":
        log(client=client, method=method, target=target[:200], decision="deny:host")
        await deny(writer, 403, "host not allowlisted")
        return
    try:
        ur, uw = await open_tunnel(host)
    except (OSError, ConnectionError, asyncio.TimeoutError, asyncio.IncompleteReadError) as e:
        log(client=client, method=method, target=target, decision="error:upstream", error=str(e)[:200])
        await deny(writer, 502, "upstream connection failed")
        return
    writer.write(b"HTTP/1.1 200 Connection established\r\n\r\n")
    await writer.drain()
    up, down = [0], [0]
    await asyncio.gather(pipe(reader, uw, up), pipe(ur, writer, down))
    log(client=client, method=method, target=target, decision="allow", bytes_up=up[0], bytes_down=down[0],
        dur_s=round(time.monotonic() - t0, 1))


async def main() -> None:
    server = await asyncio.start_server(handle, "0.0.0.0", PORT, limit=MAX_HEAD)
    log(client="-", method="START", target=",".join(sorted(ALLOW)), decision=f"listen:{PORT}",
        upstream=UPSTREAM or "direct")
    async with server:
        await server.serve_forever()


if __name__ == "__main__":
    asyncio.run(main())

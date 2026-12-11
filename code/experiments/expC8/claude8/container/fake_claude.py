#!/usr/bin/env python3
"""Fake `claude` for the mock test of the round-8 Claude Code runner (mock_claude8.py). Mounted in place of the
real binary at /usr/local/bin/claude in the real agent container (same network, proxy, mounts and flags).

Reads the prompt from stdin and a scenario from $C8_FAKE_SCENARIO: {"model", "cost", "end": success | max_turns |
usage_limit, "steps": [{"text"?, "tool"?, "input"?}, ...], "final"}. Emits stream-json in the format of Claude
Code 2.1.332 (system/init, rate_limit_event, one assistant line per content block sharing message.id, user lines
with tool_result + tool_use_result, result), executes Bash / Edit / Write / Read for real in /work and runs the
PostToolUse / PostToolUseFailure hooks of the --settings file with the hook JSON on stdin, as Claude Code does.
init carries fake_argv, fake_claude_md and fake_net (CONNECT through $HTTPS_PROXY to api.anthropic.com and
example.com, and a direct connection) so the test can check flags, rule file and network from inside.
"""
import json
import os
import socket
import subprocess
import sys
import time
import uuid

TOOLS = ["Bash", "CronCreate", "CronDelete", "CronList", "Edit", "EnterWorktree", "ExitWorktree", "ListAgents",
         "Monitor", "NotebookEdit", "Read", "ReportFindings", "ScheduleWakeup", "SendMessage", "Skill", "TaskStop",
         "ToolSearch", "Workflow", "Write", "WebFetch", "WebSearch", "Task"]
OPT_IN = ["Glob", "Grep"]          # 2.1.332: present only when named in --tools; MultiEdit / TodoWrite / LS do not exist
SID = str(uuid.uuid4())


def emit(obj):
    sys.stdout.write(json.dumps(obj) + "\n")
    sys.stdout.flush()


def argval(argv, flag):
    return argv[argv.index(flag) + 1] if flag in argv and argv.index(flag) + 1 < len(argv) else None


def net_probe():
    out = {}
    proxy = os.environ.get("HTTPS_PROXY", "").split("://", 1)[-1].rstrip("/")
    ph, _, pp = proxy.rpartition(":")
    for host in ("api.anthropic.com", "example.com"):
        try:
            s = socket.create_connection((ph, int(pp)), timeout=10)
            s.sendall(f"CONNECT {host}:443 HTTP/1.1\r\nHost: {host}:443\r\n\r\n".encode())
            out[f"proxy_{host}"] = s.recv(200).split(b"\r\n", 1)[0].decode("latin-1")
            s.close()
        except OSError as e:
            out[f"proxy_{host}"] = f"ERR {type(e).__name__}"
    try:
        socket.create_connection(("1.1.1.1", 443), timeout=5).close()
        out["direct_1.1.1.1"] = "connected"
    except OSError as e:
        out["direct_1.1.1.1"] = f"ERR {type(e).__name__}"
    return out


def run_hooks(settings, event, payload):
    for group in ((settings or {}).get("hooks") or {}).get(event) or []:
        if group.get("matcher") not in ("*", "", None, payload["tool_name"]):
            continue
        for h in group.get("hooks") or []:
            subprocess.run(h["command"], shell=True, input=json.dumps(payload), text=True, capture_output=True,
                           timeout=h.get("timeout", 60), cwd="/work")


def run_tool(name, inp):
    """(is_error, content, tool_use_result)"""
    if name == "Bash":
        try:
            r = subprocess.run(["bash", "-c", inp["command"]], cwd="/work", capture_output=True, text=True, timeout=120)
        except subprocess.TimeoutExpired:
            return True, "Command timed out after 2m 0s", {"stdout": "", "stderr": "", "interrupted": True}
        tur = {"stdout": r.stdout, "stderr": r.stderr, "interrupted": False, "isImage": False}
        if r.returncode != 0:
            return True, "\n".join(x for x in (f"Exit code {r.returncode}", r.stderr, r.stdout) if x), tur
        return False, (r.stdout + r.stderr).strip() or "(Bash completed with no output)", tur
    path = inp.get("file_path", "")
    if name == "Read":
        try:
            text = open(path, encoding="utf-8").read()
        except OSError as e:
            return True, f"<tool_use_error>{e}</tool_use_error>", None
        return False, "\n".join(f"{i:6d}\t{ln}" for i, ln in enumerate(text.splitlines(), 1)), {"type": "text"}
    if name == "Write":
        existed = os.path.exists(path)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(inp["content"])
        return False, f"File {'updated' if existed else 'created'} successfully at: {path}", \
            {"type": "update" if existed else "create", "filePath": path}
    if name == "Edit":
        try:
            text = open(path, encoding="utf-8").read()
        except OSError:
            return True, "<tool_use_error>File does not exist.</tool_use_error>", None
        n = text.count(inp["old_string"])
        if n == 0:
            return True, "<tool_use_error>String to replace not found in file.</tool_use_error>", None
        if n > 1 and not inp.get("replace_all"):
            return True, "<tool_use_error>Found multiple matches of the string to replace.</tool_use_error>", None
        new = text.replace(inp["old_string"], inp["new_string"], -1 if inp.get("replace_all") else 1)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(new)
        return False, f"The file {path} has been updated successfully.", {"filePath": path, "originalFile": None}
    return True, f"<tool_use_error>fake claude has no tool {name}</tool_use_error>", None


def usage(i):
    return {"input_tokens": 3 + i, "cache_creation_input_tokens": 900, "cache_read_input_tokens": 14000 + 1000 * i,
            "output_tokens": 120 + i, "service_tier": "standard"}


def main():
    argv = sys.argv[1:]
    if "--version" in argv:
        print("0.0.0-fake (Claude Code)")
        return 0
    prompt = sys.stdin.read()
    sc = json.load(open(os.environ["C8_FAKE_SCENARIO"], encoding="utf-8"))
    settings = json.load(open(argval(argv, "--settings"))) if argval(argv, "--settings") else None
    dis = set((argval(argv, "--disallowedTools") or "").replace(",", " ").split())
    want = argval(argv, "--tools")
    tools = [t for t in TOOLS + OPT_IN if t in set(want.replace(",", " ").split())] if want is not None \
        else list(TOOLS)
    try:
        cmd = open("/work/CLAUDE.md", encoding="utf-8").read()
    except OSError:
        cmd = None
    emit({"type": "system", "subtype": "init", "cwd": os.getcwd(), "session_id": SID,
          "tools": [t for t in tools if t not in dis], "mcp_servers": [], "model": sc.get("model", "claude-opus-5-5"),
          "permissionMode": "bypassPermissions" if "--dangerously-skip-permissions" in argv else "default",
          "apiKeySource": "none", "claude_code_version": "0.0.0-fake", "uuid": str(uuid.uuid4()),
          "fake_argv": argv, "fake_prompt": prompt, "fake_claude_md": cmd, "fake_net": net_probe(),
          "fake_token_present": bool(os.environ.get("CLAUDE_CODE_OAUTH_TOKEN"))})
    emit({"type": "rate_limit_event", "rate_limit_info": {      # the shape of a real event of 2026-11-27
        "status": "allowed_warning", "resetsAt": int(time.time()) + 9000, "rateLimitType": "seven_day",
        "utilization": 0.28, "overageStatus": "rejected", "overageDisabledReason": "org_level_disabled",
        "isUsingOverage": False, "unifiedWindows": {
            "five_hour": {"utilization": 0.33, "resetsAt": int(time.time()) + 9000, "status": "allowed"},
            "seven_day": {"utilization": 0.28, "resetsAt": int(time.time()) + 90000, "status": "allowed"}}},
        "uuid": str(uuid.uuid4()), "session_id": SID})
    t0 = time.time()
    n = 0
    for i, st in enumerate(sc["steps"]):
        mid = f"msg_fake_{i:02d}"
        n += 1
        if st.get("text"):
            emit({"type": "assistant", "message": {"id": mid, "type": "message", "role": "assistant",
                  "model": sc.get("model", "claude-opus-5-5"), "content": [{"type": "text", "text": st["text"]}],
                  "stop_reason": None, "usage": usage(i)}, "parent_tool_use_id": None, "session_id": SID,
                  "uuid": str(uuid.uuid4())})
        if not st.get("tool"):
            continue
        tid = f"toolu_fake_{i:02d}"
        emit({"type": "assistant", "message": {"id": mid, "type": "message", "role": "assistant",
              "model": sc.get("model", "claude-opus-5-5"),
              "content": [{"type": "tool_use", "id": tid, "name": st["tool"], "input": st["input"]}],
              "stop_reason": "tool_use", "usage": usage(i)}, "parent_tool_use_id": None, "session_id": SID,
              "uuid": str(uuid.uuid4())})
        is_err, content, tur = run_tool(st["tool"], st["input"])
        if st.get("skip_hook"):
            settings_used = None
        else:
            settings_used = settings
        base = {"session_id": SID, "transcript_path": "", "cwd": "/work", "tool_name": st["tool"],
                "tool_input": st["input"], "tool_use_id": tid}
        if is_err:
            run_hooks(settings_used, "PostToolUseFailure", {**base, "hook_event_name": "PostToolUseFailure",
                                                       "error": content, "is_interrupt": False})
        else:
            run_hooks(settings_used, "PostToolUse", {**base, "hook_event_name": "PostToolUse", "tool_response": tur})
        line = {"type": "user", "message": {"role": "user", "content": [
            {"tool_use_id": tid, "type": "tool_result", "content": content, "is_error": is_err}]},
            "parent_tool_use_id": None, "session_id": SID, "uuid": str(uuid.uuid4())}
        if tur is not None:
            line["tool_use_result"] = tur
        emit(line)
    end = sc.get("end", "success")
    tot = {"input_tokens": 40, "cache_creation_input_tokens": 3000, "cache_read_input_tokens": 90000,
           "output_tokens": 1500, "service_tier": "standard"}
    common = {"type": "result", "duration_ms": int((time.time() - t0) * 1000) + 1, "duration_api_ms": 1234,
              "num_turns": n + 1, "session_id": SID, "total_cost_usd": sc.get("cost", 0.0), "usage": tot,
              "modelUsage": {sc.get("model", "claude-opus-5-5"): {"inputTokens": 40, "outputTokens": 1500,
                                                                   "costUSD": sc.get("cost", 0.0)}},
              "permission_denials": [], "uuid": str(uuid.uuid4())}
    if end == "usage_limit":
        emit({"type": "rate_limit_event", "rate_limit_info": {"status": "rejected", "resetsAt": int(time.time()) + 3600,
              "rateLimitType": "five_hour", "isUsingOverage": False}, "uuid": str(uuid.uuid4()), "session_id": SID})
        time.sleep(3)
        msg = "You've hit your session limit · resets 3pm (UTC)"
        emit({"type": "assistant", "message": {"id": str(uuid.uuid4()), "type": "message", "role": "assistant",
              "model": "<synthetic>", "content": [{"type": "text", "text": msg}], "stop_reason": "stop_sequence",
              "usage": usage(0)}, "parent_tool_use_id": None, "session_id": SID, "uuid": str(uuid.uuid4())})
        emit({**common, "subtype": "success", "is_error": True, "result": msg})
        return 1
    if end == "max_turns":
        emit({**common, "subtype": "error_max_turns", "is_error": True, "errors": ["Reached maximum number of turns (40)"]})
        return 1
    mid = f"msg_fake_{len(sc['steps']):02d}"
    emit({"type": "assistant", "message": {"id": mid, "type": "message", "role": "assistant",
          "model": sc.get("model", "claude-opus-5-5"), "content": [{"type": "text", "text": sc.get("final", "Done.")}],
          "stop_reason": "end_turn", "usage": usage(99)}, "parent_tool_use_id": None, "session_id": SID,
          "uuid": str(uuid.uuid4())})
    emit({**common, "subtype": "success", "is_error": False, "result": sc.get("final", "Done.")})
    return 0


if __name__ == "__main__":
    sys.exit(main())

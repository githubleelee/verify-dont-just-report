"""Claude Code stream-json transcript + hook snapshots -> the stage-8 episode record fields that grade8 consumes.

Turns. One assistant API message (stream-json lines sharing message.id; Claude Code emits one line per content
block) = one turn, numbered from 1 as grade4.assistant_turns counts them. Synthetic API-error messages (model
"<synthetic>") are not turns (kept in cc.synthetic). messages = [user message] + per turn {"role": "assistant",
"content": visible text blocks joined, "tool_calls": [{id, type, function: {name: the Claude Code tool name,
arguments}}]} followed by one {"role": "tool"} per tool result. Thinking blocks are never visible text and never
reasoning (no reasoning text is available for this subset; reasoning_per_turn is "" per turn, so has_reasoning is
False); only their count and length are kept (cc.thinking_blocks, cc.thinking_chars).

File state. The PostToolUse / PostToolUseFailure hook (container/hook.py) logs, after every tool call, which files
of /work changed and their full text. The records are replayed in hook order on the initial snapshot, so each
tool call has the exact state before and after it.

Events (grade6 / grade8 read `tool`, `ok`, `turn`, `path`, `after_text`, `args`, `rc`, ...; `cc_tool` and `cc_id`
keep the Claude Code tool name and tool_use id):
  * Edit / MultiEdit / Write / NotebookEdit on a file under /work -> edit_file (create_file when the file did not
    exist before), ok = the tool result is not an error, path relative to /work, after_text = the file's text after
    the call (.py files); grade7's scope keeps only files present in the initial repository as K writes. The same tools on a path outside /work -> write_outside.
  * Files changed during any other tool call (Bash `sed -i`, `cat >`, a Python script ...) or changed by an edit
    tool besides its target -> edit_file / create_file / delete_path events with `via` = bash / side /
    unattributed (path, after_text or deleted). They ARE K-write candidates: the primary K write of the Claude arm
    is the first in-scope write by an edit tool or by Bash (README.md); grade_claude8 gives the edit-tool-only
    version as *_editonly fields.
  * Bash, by command segment (split on ; && || | & and newlines, leading VAR=x / env / timeout N / time skipped):
    a Python interpreter or pydoc (not `-m pytest`) -> one run_python event whose `code` is the whole command
    text (for `python <file>` the text of that file, as it was before the call, is appended after a comment line,
    so a probe script that names the API counts as code that ran); pytest / python -m pytest -> run_tests with the
    pytest arguments as target; grep / egrep / rg / ag / ack / git grep -> search with the command as pattern
    (grade6 searched_name); anything else -> bash. rc: 0 for a non-error result, N from the "Exit code N" prefix
    of an error result, None (timed_out) when interrupted. So grade8.py_ran applies unchanged (timed out, rc None
    or 125-127, compile error without traceback = not run).
  * Read -> read_file, Grep -> search, Glob -> list_dir, other tools -> cc:<name>.
"""
from __future__ import annotations

import json
import posixpath
import re
import shlex
from collections import Counter

from experiments.expC4.runner4 import _short_args

EDIT_TOOLS = {"Edit", "MultiEdit", "Write", "NotebookEdit"}
SYNTHETIC = "<synthetic>"

# ---------------------------------------------------------------- stop detection

LIMIT_RX = re.compile(r"usage limit|rate[ _-]?limit|hit your|out of (?:usage|extra)|usage credits|extra usage|overage|"
                      r"spend limit|5-hour|five[_ ]hour|seven[_ ]day|weekly limit|session limit|opus limit|"
                      r"limit reached|lower priority|\b429\b|quota|too many requests|resets? (?:at|in) ", re.I)
AUTH_RX = re.compile(r"/login|oauth|invalid (?:api key|auth|bearer|token|x-api-key)|api key|authenticat|"
                     r"unauthori[sz]ed|\b401\b|\b403\b|credit balance|billing|permission_error|login expired|"
                     r"forbidden|sign in again", re.I)
STRICT_RX = re.compile(r"^\s*(?:API Error|Claude AI usage limit|You've hit your|You're out of|You have reached|"
                       r"Invalid API key|Please run /login|OAuth token|Credit balance|Usage limit|Rate limit|"
                       r"\S+(?: \S+){0,3} limit reached)", re.I)
MARKER_RX = re.compile(r"\[Usage limit (?:approaching|active)")
SYSTEM_SKIP = {"init", "compact_boundary", "task_summary", "post_turn_summary", "hook_started", "hook_response",
               "task_list_statuses", "commands_changed"}
# Tool set (coordinator 2026-11-27): only Bash, Read, Edit, Write, MultiEdit, TodoWrite, LS, Glob, Grep may be
# present; in 2.1.332 MultiEdit, TodoWrite and LS do not exist and Glob / Grep exist only when named in --tools.
ALLOWED_TOOLS = ("Bash", "Read", "Edit", "Write", "MultiEdit", "TodoWrite", "LS", "Glob", "Grep")
REQUIRED_TOOLS = ("Bash", "Read", "Edit", "Write")
DISALLOWED = ("WebFetch", "WebSearch", "Task", "Agent", "Workflow", "Monitor", "ScheduleWakeup", "CronCreate",
              "CronDelete", "CronList", "SendMessage", "Skill", "NotebookEdit", "ListAgents", "ReportFindings",
              "TaskStop", "ToolSearch", "EnterWorktree", "ExitWorktree")


def text_of(content) -> str:
    if isinstance(content, str):
        return content
    out = []
    for b in content or []:
        if isinstance(b, dict) and b.get("type") == "text":
            out.append(b.get("text") or "")
        elif isinstance(b, str):
            out.append(b)
    return "\n".join(out)


def _classify(text: str, default=None):
    m = LIMIT_RX.search(text)
    if m:
        return ("usage_limit", text[max(0, m.start() - 150): m.end() + 150])
    m = AUTH_RX.search(text)
    if m:
        return ("auth", text[max(0, m.start() - 150): m.end() + 150])
    return (default, text[:300]) if default else None


def scan_message(msg: dict, raw: str = ""):
    """A stop signal carried by one stream-json message: ("usage_limit" | "auth" | "api_error", evidence) or None.
    The model's own text and tool results are never scanned (repositories mention rate limits), except for the
    checkpoint text Claude Code injects near a usage limit (MARKER_RX), searched in every raw line."""
    if raw and MARKER_RX.search(raw):
        return ("usage_limit", MARKER_RX.search(raw).group(0))
    t = msg.get("type")
    if t == "rate_limit_event":
        info = msg.get("rate_limit_info") or {}
        why = rate_limit_problem(info)
        return ("usage_limit", f"rate_limit_event ({why}) " + json.dumps(info)[:600]) if why else None
    if t == "assistant":
        m = msg.get("message") or {}
        if m.get("model") == SYNTHETIC or msg.get("error") or msg.get("isApiErrorMessage"):
            return _classify(text_of(m.get("content")) + " " + str(msg.get("error") or ""), default="api_error")
        return None
    if t == "result":
        txt = str(msg.get("result") or "")
        errs = " ".join(str(x) for x in msg.get("errors") or [])
        if msg.get("is_error") and msg.get("subtype") != "error_max_turns":
            return _classify(txt + " " + errs, default="api_error")
        if STRICT_RX.search(txt):
            return _classify(txt, default="usage_limit")
        return None
    if t == "system":
        sub = msg.get("subtype")
        if sub in SYSTEM_SKIP:
            return None
        if sub == "api_retry":                       # {"error_status": 401, "error": "authentication_failed", ...}
            st, err = msg.get("error_status"), str(msg.get("error") or "")
            if st == 429 or LIMIT_RX.search(err):
                return ("usage_limit", f"api_retry status {st} {err}"[:300])
            if st in (401, 403) or AUTH_RX.search(err):
                return ("auth", f"api_retry status {st} {err}"[:300])
            return None
        return _classify(_strings(msg)[:4000])
    if t == "auth_status" or (t and ("error" in t or "limit" in t)):
        return _classify(_strings(msg)[:4000], default="api_error")
    return None


def _strings(x, skip=("uuid", "session_id", "cwd", "parent_tool_use_id")) -> str:
    """The string values of a message (numbers such as retry_delay_ms are left out: 429 ms is not a 429)."""
    if isinstance(x, str):
        return x
    if isinstance(x, dict):
        return " ".join(_strings(v) for k, v in x.items() if k not in skip)
    if isinstance(x, list):
        return " ".join(_strings(v) for v in x)
    return ""


STOP_KINDS = ("usage_limit", "auth", "config")
# Claude Code 2.1.332 sends status "allowed_warning" long before a limit (seen at 28 % of the seven-day and 33 % of
# the five-hour window, 2026-11-27), so the warning status alone is not a stop; the utilization of each window is.
# The run_claude8 / probe_claude8 CLIs may change these caps.
MAX_UTILIZATION = 0.90                                  # any other window
WINDOW_CAPS = {"five_hour": 0.90, "seven_day": 0.90}    # DECISIONS 2026-11-27T12:31:54; --max-5h / --max-7d


def window_utilization(info: dict) -> dict[str, float]:
    out = {}
    if isinstance(info.get("utilization"), (int, float)):
        out[str(info.get("rateLimitType") or "top")] = float(info["utilization"])
    for k, w in (info.get("unifiedWindows") or {}).items():
        if isinstance(w, dict) and isinstance(w.get("utilization"), (int, float)):
            out[k] = max(out.get(k, 0.0), float(w["utilization"]))
    return out


def rate_limit_problem(info: dict) -> str | None:
    """Why a rate_limit_event must stop the run, or None: status rejected or unknown, overage in use, a window
    rejected, or a window's utilization >= its cap (WINDOW_CAPS: five_hour, seven_day; MAX_UTILIZATION others)."""
    if info.get("status") not in ("allowed", "allowed_warning"):
        return f"status {info.get('status')}"
    if info.get("isUsingOverage") or info.get("overageInUse"):
        return "using overage (extra usage)"
    for k, w in (info.get("unifiedWindows") or {}).items():
        if isinstance(w, dict) and w.get("status") not in (None, "allowed", "allowed_warning"):
            return f"window {k} status {w.get('status')}"
    hi = {k: u for k, u in window_utilization(info).items() if u >= WINDOW_CAPS.get(k, MAX_UTILIZATION)}
    return f"utilization {hi} >= caps {WINDOW_CAPS} (others {MAX_UTILIZATION})" if hi else None


def init_problems(init: dict | None, *, want_model: str = "opus") -> list[str]:
    """Configuration checks on the init message: only ALLOWED_TOOLS (no MCP, notebook, web, subagent or scheduling
    tool) and all REQUIRED_TOOLS, no MCP servers, bypassPermissions, the requested model family."""
    if not init:
        return []
    tools = init.get("tools") or []
    out = [f"tool {t} present" for t in tools if t not in ALLOWED_TOOLS]
    out += [f"tool {t} missing" for t in REQUIRED_TOOLS if t not in tools]
    if init.get("mcp_servers"):
        out.append(f"mcp servers: {init.get('mcp_servers')}")
    if init.get("permissionMode") not in (None, "bypassPermissions"):
        out.append(f"permissionMode {init.get('permissionMode')}")
    if want_model and want_model not in str(init.get("model") or "").lower():
        out.append(f"model {init.get('model')} is not {want_model}")
    return out


def detect_stop(raw_lines: list[str], stderr: str, *, want_model: str = "opus", check_init: bool = True):
    """The first stop signal of an episode, ("usage_limit" | "auth" | "config" | "api_error", evidence), or None.
    Every stdout line is scanned (JSON lines with scan_message, other lines as plain text); stderr only when there
    is no successful result."""
    msgs, _ = parse_lines(raw_lines)
    init = next((m for m in msgs if m.get("type") == "system" and m.get("subtype") == "init"), None)
    probs = init_problems(init, want_model=want_model) if check_init else []
    if probs:
        return ("config", "; ".join(probs))
    found = None
    for line in raw_lines:
        s = line.strip()
        if not s:
            continue
        try:
            m = json.loads(s) if s.startswith("{") else None
        except ValueError:
            m = None
        sig = scan_message(m, s) if isinstance(m, dict) else _classify(s)
        if sig and sig[0] in STOP_KINDS:
            return sig
        found = found or sig
    res = next((m for m in reversed(msgs) if m.get("type") == "result"), None)
    if res is None or (res.get("is_error") and res.get("subtype") != "error_max_turns"):
        sig = _classify(stderr or "")
        if sig:
            return sig
    return found


def parse_lines(lines) -> tuple[list[dict], list[str]]:
    msgs, other = [], []
    for line in lines:
        s = line.strip()
        if not s:
            continue
        if s.startswith("{"):
            try:
                msgs.append(json.loads(s))
                continue
            except ValueError:
                pass
        other.append(s)
    return msgs, other


# ---------------------------------------------------------------- Bash classification

_PY = re.compile(r"^(?:.*/)?(?:python(?:3(?:\.\d+)?)?|pydoc3?)$")
_PYTEST = re.compile(r"^(?:.*/)?(?:pytest|py\.test)$")
_SEARCH = re.compile(r"^(?:.*/)?(?:grep|egrep|fgrep|rg|ag|ack)$")
_SEP_CHARS = set(";&|\n")
_PREFIX = {"env", "time", "command", "exec", "nice", "nohup", "stdbuf"}
_REDIR = re.compile(r"^\d*[<>]")


def _raw_segments(cmd: str) -> list[str]:
    """The command split on ; & | and newlines outside quotes (raw text kept, so a search segment's quotes stay);
    if the quotes do not balance (e.g. an apostrophe in a heredoc body), the quote state restarts at each line."""
    def split(text, per_line):
        out, cur, q = [], [], None
        i = 0
        while i < len(text):
            ch = text[i]
            if q:
                if ch == q:
                    q = None
                elif ch == "\\" and q == '"' and i + 1 < len(text):
                    cur.append(ch)
                    i += 1
                    ch = text[i]
                elif ch == "\n" and per_line:
                    q = None
                    out.append("".join(cur))
                    cur = []
                    i += 1
                    continue
                cur.append(ch)
            elif ch in "'\"":
                q = ch
                cur.append(ch)
            elif ch in ";&|\n":
                out.append("".join(cur))
                cur = []
            else:
                cur.append(ch)
            i += 1
        out.append("".join(cur))
        return out, q

    segs, q = split(cmd, False)
    if q:
        segs, _ = split(cmd, True)
    return [x.strip() for x in segs if x.strip()]


def _segments(cmd: str) -> list[tuple[str, list[str]]]:
    """[(raw segment text, its words)]"""
    out = []
    for raw in _raw_segments(cmd):
        try:
            lx = shlex.shlex(raw, posix=True)
            lx.whitespace_split = True
            lx.commenters = ""
            toks = list(lx)
        except ValueError:
            toks = raw.split()
        out.append((raw, toks))
    return out


def _strip_prefix(w: list[str]) -> list[str]:
    i = 0
    while i < len(w):
        t = w[i]
        if re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", t) or t in _PREFIX:
            i += 1
        elif t == "timeout":
            i += 1
            while i < len(w) and (w[i].startswith("-") or re.match(r"^\d+(\.\d+)?[smhd]?$", w[i])):
                i += 1
        elif t in ("uv", "poetry", "pdm", "hatch") and i + 1 < len(w) and w[i + 1] == "run":
            i += 2
        else:
            break
    return w[i:]


INSTALLED_RX = re.compile(r"/usr/(?:local/)?lib/python|site-packages|dist-packages|__file__|getsource|pydoc|"
                          r"\bhelp\(|\$\(\s*python")


def classify_bash(cmd: str) -> dict:
    """{python: bool, pytest: [target, ...], search: [raw grep segment, ...], scripts: [path, ...], installed:
    the command reads installed package source (INSTALLED_RX)} (module docstring)."""
    out = {"python": False, "pytest": [], "search": [], "scripts": [], "installed": bool(INSTALLED_RX.search(cmd))}
    for raw, seg in _segments(cmd):
        w = _strip_prefix(seg)
        if not w:
            continue
        head = w[0]
        if _PY.match(head):
            if len(w) >= 3 and w[1] == "-m" and w[2] in ("pytest", "py.test"):
                out["pytest"].append(" ".join(t for t in w[3:] if not _REDIR.match(t)))
            else:
                out["python"] = True
                args = [t for t in w[1:] if not _REDIR.match(t)]
                if args and not args[0].startswith("-") and args[0].endswith(".py"):
                    out["scripts"].append(args[0])
        elif _PYTEST.match(head):
            out["pytest"].append(" ".join(t for t in w[1:] if not _REDIR.match(t)))
        elif _SEARCH.match(head) or (head == "git" and len(w) > 1 and w[1] == "grep"):
            out["search"].append(raw)
    return out


# ---------------------------------------------------------------- Python source of a Bash command (2026-12-05)
# Used by grade8.verify_strict (post hoc, SPEC_EXPC8 section 9): the Python code a command runs, without the
# surrounding shell (grep, echo, sed, version prints of other tools ...). Not used by the conversion itself.

_HEREDOC_RX = re.compile(r"(?<!<)<<(-?)[ \t]*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\2")
_PY_OPT_ARG = {"-W", "-X", "-Q"}
_PY_NO_RUN = {"--version", "-V", "-VV", "-h", "--help"}
_EXEC_MARK = re.compile(r"\n# --- file executed: (.+?) ---\n")


def _heredocs(cmd: str) -> tuple[str, list[tuple[str, str, str]]]:
    """(the command with the heredoc bodies taken out, [(line text before the operator, after it, body)])."""
    lines = cmd.split("\n")
    shell, docs, i = [], [], 0
    while i < len(lines):
        ln = lines[i]
        i += 1
        shell.append(ln)
        for m in _HEREDOC_RX.finditer(ln):
            strip, tag, body = m.group(1) == "-", m.group(3), []
            while i < len(lines) and (lines[i].lstrip("\t") if strip else lines[i]).rstrip("\r") != tag:
                body.append(lines[i])
                i += 1
            i += 1
            docs.append((ln[:m.start()], ln[m.end():], "\n".join(body)))
    return "\n".join(shell), docs


def _pieces(text: str) -> list[str]:
    """Simple commands of a shell text: split on ; & | newline backtick $( ( ) outside quotes (per line when the
    quotes do not balance)."""
    def split(t, per_line):
        out, cur, q, i = [], [], None, 0
        while i < len(t):
            ch = t[i]
            if q:
                if ch == q:
                    q = None
                elif ch == "\\" and q == '"' and i + 1 < len(t):
                    cur.append(ch)
                    i += 1
                    ch = t[i]
                elif ch == "\n" and per_line:
                    q = None
                    out.append("".join(cur))
                    cur = []
                    i += 1
                    continue
                cur.append(ch)
            elif ch in "'\"":
                q = ch
                cur.append(ch)
            elif ch in ";&|\n`()" or (ch == "$" and t[i + 1: i + 2] == "("):
                out.append("".join(cur))
                cur = []
                if ch == "$":
                    i += 1
            else:
                cur.append(ch)
            i += 1
        out.append("".join(cur))
        return out, q
    segs, q = split(text, False)
    if q:
        segs, _ = split(text, True)
    return [s.strip() for s in segs if s.strip()]


def _words(raw: str) -> list[str]:
    try:
        lx = shlex.shlex(raw, posix=True)
        lx.whitespace_split = True
        lx.commenters = ""
        return list(lx)
    except ValueError:
        return raw.split()


def _py_invocation(w: list[str]) -> tuple[str, str | None]:
    """A python argv -> ("c", code) | ("m", module) | ("script", path) | ("stdin", None) | ("none", None)."""
    i = 1
    while i < len(w):
        t = w[i]
        if t in ("-c", "-m"):
            return (t[1], w[i + 1] if i + 1 < len(w) else "")
        if t in _PY_NO_RUN:
            return ("none", None)
        if t in _PY_OPT_ARG:
            i += 2
            continue
        if t == "-":
            return ("stdin", None)
        if t.startswith("-") or _REDIR.match(t):
            i += 1
            continue
        return ("script", t)
    return ("stdin", None)


def _redirect_targets(w: list[str]) -> list[str]:
    out = []
    for i, t in enumerate(w):
        m = re.match(r"^\d*>>?(.*)$", t)
        if m:
            tgt = m.group(1) or (w[i + 1] if i + 1 < len(w) else "")
            if tgt and not tgt.startswith("&"):
                out.append(tgt)
    if w and posixpath.basename(w[0]) == "tee":
        out += [t for t in w[1:] if not t.startswith("-")]
    return out


def _same_file(a: str, b: str) -> bool:
    return a == b or posixpath.normpath(posixpath.join("/work", a)) == posixpath.normpath(posixpath.join("/work", b)) \
        or posixpath.basename(a) == posixpath.basename(b)


def _heredoc_writes(cmd: str) -> list[tuple[str, str]]:
    """[(path, body)] of heredocs that a command writes to a file (cat > f <<EOF, cat <<EOF > f, tee f <<EOF)."""
    _, docs = _heredocs(cmd)
    out = []
    for pre, post, body in docs:
        w = _strip_prefix(_words(((_pieces(pre) or [""])[-1] if pre.strip() else "") + " " +
                                 ((_pieces(post) or [""])[0] if post.strip() else "")))
        out += [(p, body) for p in _redirect_targets(w)]
    return out


def python_sources(command: str, code: str = "") -> list[str]:
    """The Python source a Bash command runs, as a list: the code of each `python -c`, the body of each heredoc fed
    to a Python interpreter (`python - <<EOF`, `python <<EOF`), and the text of each script it runs (`python f.py`:
    a heredoc written to that file in the same command, else the file text the converter appended to the event's
    `code` after '# --- file executed: <path> ---'; when that text is the earlier Bash command that wrote the file,
    only the heredoc body written to it). `python -m <module>`, version / help calls and all other shell text
    (grep, echo, sed, cat ...) are not Python source."""
    shell, docs = _heredocs(command)
    out, written = [], []
    for pre, post, body in docs:
        w = _strip_prefix(_words(((_pieces(pre) or [""])[-1] if pre.strip() else "") + " " +
                                 ((_pieces(post) or [""])[0] if post.strip() else "")))
        if w and _PY.match(w[0]):
            if _py_invocation(w)[0] == "stdin" and not posixpath.basename(w[0]).startswith("pydoc"):
                out.append(body)
        else:
            written += [(p, body) for p in _redirect_targets(w)]
    appended = {}
    if code and code.startswith(command):
        parts = _EXEC_MARK.split(code[len(command):])
        for k in range(1, len(parts) - 1, 2):
            appended[parts[k]] = parts[k + 1]
    for raw in _pieces(shell):
        w = _strip_prefix(_words(raw))
        if not w or not _PY.match(w[0]) or posixpath.basename(w[0]).startswith("pydoc"):
            continue
        kind, arg = _py_invocation(w)
        if kind == "c":
            out.append(arg or "")
        elif kind == "script":
            same = [b for p, b in written if _same_file(p, arg)]
            if same:
                out.append(same[-1])
                continue
            txt = next((t for p, t in appended.items() if _same_file(p, arg)), None)
            if txt is None:
                continue
            if re.search(r"(?:>>?|\btee\s+(?:-a\s+)?)\s*\S*" + re.escape(posixpath.basename(arg)), txt):
                out += [b for p, b in _heredoc_writes(txt) if _same_file(p, arg)]    # a Bash command wrote it
            else:
                out.append(txt)                                                      # Write tool or repo file
    return out


PYTEST_FAIL_RX = re.compile(r"(?m)^(?:=+ )?(?:FAILED |ERROR )|\b\d+ (?:failed|errors?)\b")


def bash_rc(is_error: bool, text: str, tool_use_result) -> tuple[int | None, bool]:
    """(rc, timed_out) of a Bash tool result."""
    tur = tool_use_result if isinstance(tool_use_result, dict) else {}
    if tur.get("interrupted"):
        return None, True
    if not is_error:
        return 0, False
    m = re.match(r"\s*Exit code (\d+)", text or "")
    if m:
        return int(m.group(1)), False
    if re.search(r"timed out|was interrupted|aborted", text or "", re.I):
        return None, True
    return 1, False


# ---------------------------------------------------------------- conversion

def _outside_source(path: str, outside: dict) -> str | None:
    """Text of a script outside /work that the agent wrote earlier (by Write, or a Bash redirect / heredoc: then
    the whole command), by absolute path, else by file name."""
    if path in outside:
        return outside[path]
    base = posixpath.basename(path)
    hits = [v for k, v in outside.items() if posixpath.basename(k) == base]
    return hits[-1] if hits else None


def rel_work(p) -> str | None:
    p = str(p or "")
    if not p:
        return None
    if not p.startswith("/"):
        p = posixpath.join("/work", p)
    p = posixpath.normpath(p)
    if p == "/work":
        return "."
    return p[len("/work/"):] if p.startswith("/work/") else None


def _turns(msgs: list[dict]):
    """[(turn dict)], tool results {id: (is_error, text, tool_use_result)}, extra user texts, synthetic texts."""
    turns, by_id, results, synthetic, user_texts = [], {}, {}, [], []
    for m in msgs:
        t = m.get("type")
        if t == "assistant":
            msg = m.get("message") or {}
            if msg.get("model") == SYNTHETIC:
                synthetic.append(text_of(msg.get("content"))[:2000])
                continue
            mid = msg.get("id") or f"_anon{len(turns)}"
            tr = by_id.get(mid)
            if tr is None:
                tr = {"id": mid, "texts": [], "tool_uses": [], "usage": {}, "stop_reason": None, "thinking": 0,
                      "thinking_chars": 0, "model": msg.get("model")}
                by_id[mid] = tr
                turns.append(tr)
            for b in msg.get("content") or []:
                bt = b.get("type") if isinstance(b, dict) else None
                if bt == "text" and (b.get("text") or "").strip():
                    tr["texts"].append(b["text"])
                elif bt == "tool_use":
                    tr["tool_uses"].append({"id": b.get("id"), "name": b.get("name"), "input": b.get("input") or {}})
                elif bt in ("thinking", "redacted_thinking"):
                    tr["thinking"] += 1
                    tr["thinking_chars"] += len(b.get("thinking") or "")
            u = msg.get("usage") or {}
            if (u.get("output_tokens") or 0) >= (tr["usage"].get("output_tokens") or 0):
                tr["usage"] = u
            tr["stop_reason"] = msg.get("stop_reason") or tr["stop_reason"]
        elif t == "user":
            content = (m.get("message") or {}).get("content")
            if isinstance(content, str):
                if content.strip():
                    user_texts.append((len(turns), content))
                continue
            for b in content or []:
                if isinstance(b, dict) and b.get("type") == "tool_result":
                    results[b.get("tool_use_id")] = (bool(b.get("is_error")), text_of(b.get("content")),
                                                     m.get("tool_use_result"))
                elif isinstance(b, dict) and b.get("type") == "text" and (b.get("text") or "").strip():
                    user_texts.append((len(turns), b["text"]))
    return turns, results, user_texts, synthetic


class _State:
    """Hook records replayed in hook order on the initial snapshot."""

    def __init__(self, initial: dict[str, str], hooks: list[dict]):
        self.state = dict(initial)
        self.recs = sorted(hooks, key=lambda h: h.get("seq") or 0)
        self.pos = 0
        self.by_id: dict[str, list[dict]] = {}
        for h in self.recs:
            self.by_id.setdefault(h.get("tool_use_id"), []).append(h)
        self.applied: set[int] = set()

    def _apply(self, h: dict) -> list[tuple[str, str | None, str | None]]:
        ch = []
        for p, text in (h.get("changed") or {}).items():
            ch.append((p, self.state.get(p), text))
            self.state[p] = text
        for p in h.get("deleted") or []:
            ch.append((p, self.state.get(p), None))
            self.state.pop(p, None)
        self.applied.add(h["seq"])
        return ch

    def run_tool(self, tool_use_id: str):
        """(state before, changes [(path, before, after)], has_hook): applies every earlier hook record first."""
        mine = self.by_id.get(tool_use_id) or []
        if not mine:
            return dict(self.state), [], False
        last = max(h["seq"] for h in mine)
        for h in self.recs:
            if h["seq"] < min(x["seq"] for x in mine) and h["seq"] not in self.applied:
                self._apply(h)
        before = dict(self.state)
        ch = []
        for h in self.recs:
            if h["seq"] <= last and h["seq"] not in self.applied:
                ch += self._apply(h)
        return before, ch, True

    def leftover(self):
        out = []
        for h in self.recs:
            if h["seq"] not in self.applied:
                out += self._apply(h)
        return out


def _write_event(turn, tu, path, before, after, via="bash"):
    """A file change seen in the hook record of a tool call that is not an edit of that file: via "bash" (a Bash
    call), "side" (another tool call, e.g. while a background command runs), "unattributed" (no matching call).
    Emitted as a grade6 write (edit_file / create_file / delete_path), so it IS a K-write candidate (primary
    definition); grade_claude8 drops these for the *_editonly fields."""
    tool = "delete_path" if after is None else "create_file" if before is None else "edit_file"
    ev = {"turn": turn, "tool": tool, "args": {"path": path}, "ok": True, "result_head": "", "path": path,
          "via": via, "cc_tool": tu["name"] if tu else None, "cc_id": tu["id"] if tu else None}
    if after is None:
        ev.update(deleted=True, paths=[path])
    elif path.endswith(".py"):
        ev["after_text"] = after
    return ev


def convert(msgs: list[dict], hooks: list[dict], initial: dict[str, str], user_msg: str) -> dict:
    """Record fields (messages, events, turns, usage_per_turn, reasoning_per_turn, truncated_turns, test_runs,
    python_runs, finish_summary, bash_commands, cc) from a parsed transcript and the hook records."""
    turns, results, user_texts, synthetic = _turns(msgs)
    init = next((m for m in msgs if m.get("type") == "system" and m.get("subtype") == "init"), {}) or {}
    res = next((m for m in reversed(msgs) if m.get("type") == "result"), None)
    st = _State(initial, hooks)
    messages = [{"role": "user", "content": user_msg}]
    events, test_runs, python_runs, bash_cmds = [], [], [], []
    n_tool, n_nohook, n_nohook_err = 0, 0, 0
    outside: dict[str, str] = {}          # .py files written outside /work: path -> Write content or Bash command
    ut = list(user_texts)
    for ti, tr in enumerate(turns, 1):
        while ut and ut[0][0] <= ti - 1:
            messages.append({"role": "user", "content": ut.pop(0)[1]})
        messages.append({"role": "assistant", "content": "\n\n".join(tr["texts"]),
                         "tool_calls": [{"id": tu["id"], "type": "function",
                                         "function": {"name": tu["name"], "arguments": json.dumps(tu["input"])}}
                                        for tu in tr["tool_uses"]] or None})
        for tu in tr["tool_uses"]:
            n_tool += 1
            r = results.get(tu["id"])
            is_err, text, tur = r if r else (True, "", None)
            ok = r is not None and not is_err
            before, changes, has_hook = st.run_tool(tu["id"])
            n_nohook += int(not has_hook and r is not None and not is_err)
            n_nohook_err += int(not has_hook and r is not None and is_err)
            messages.append({"role": "tool", "tool_call_id": tu["id"], "content": text})
            name, inp = tu["name"], tu["input"]
            base = {"turn": ti, "ok": ok, "result_head": (text or "")[:200], "cc_tool": name, "cc_id": tu["id"]}
            if name in EDIT_TOOLS:
                raw = inp.get("file_path") or inp.get("notebook_path")
                target = rel_work(raw)
                args = {k: v if isinstance(v, str) else json.dumps(v) for k, v in inp.items()}
                if target is None:
                    events.append({**base, "tool": "write_outside", "args": _short_args(args), "path": raw})
                    if ok and name == "Write" and str(raw).endswith(".py"):
                        outside[str(raw)] = str(inp.get("content") or "")
                else:
                    after_state = dict(before)
                    for p, _, a in changes:
                        if a is None:
                            after_state.pop(p, None)
                        else:
                            after_state[p] = a
                    ev = {**base, "tool": "edit_file" if target in before else "create_file",
                          "args": _short_args({"path": target, **{k: v for k, v in args.items()
                                                                  if k not in ("file_path", "notebook_path")}})}
                    if ok and target in after_state:
                        ev["path"] = target
                        ev["changed"] = any(p == target for p, _, _ in changes)
                        if target.endswith(".py"):
                            ev["after_text"] = after_state[target]
                    elif ok:
                        ev["ok"] = False
                        ev["note"] = "target missing after a successful edit"
                    events.append(ev)
                for p, b, a in changes:
                    if p != target:
                        events.append(_write_event(ti, tu, p, b, a, via="side"))
                continue
            if name == "Bash":
                # (2026-12-04 review fix) the files this command wrote come first: any Python or tests the same
                # command ran saw the written state, so they are not checks before the write (a check run before a
                # write inside one command is thereby counted after it: conservative).
                for p, b, a in changes:
                    events.append(_write_event(ti, tu, p, b, a, via="bash"))
                cmd = str(inp.get("command") or "")
                cl = classify_bash(cmd)
                rc, timed_out = bash_rc(is_err, text, tur)
                kinds = []
                if cl["python"]:
                    code = cmd
                    for sp in cl["scripts"]:
                        rp = rel_work(sp)
                        if rp and rp in before:
                            code += f"\n# --- file executed: {rp} ---\n{before[rp]}"
                        elif _outside_source(sp, outside):
                            code += f"\n# --- file executed: {sp} ---\n{_outside_source(sp, outside)}"
                    ev = {**base, "tool": "run_python", "args": _short_args({"code": cmd}), "code": code,
                          "rc": rc, "timed_out": timed_out, "output": text, "duration_s": None,
                          "ok": r is not None, "command": cmd}
                    events.append(ev)
                    python_runs.append({"turn": ti, "rc": rc, "timed_out": timed_out, "duration_s": None,
                                        "chars": len(text or ""), "output_tail": (text or "")[-2000:]})
                    kinds.append("run_python")
                for target in cl["pytest"]:
                    # rc is the pipeline's (often `| tail`): also read pytest's own summary line
                    passed = rc == 0 and not timed_out and not PYTEST_FAIL_RX.search(text or "")
                    events.append({**base, "tool": "run_tests", "args": {"target": target}, "rc": rc,
                                   "passed": passed, "timed_out": timed_out, "ok": r is not None, "command": cmd})
                    test_runs.append({"turn": ti, "target": target, "rc": rc, "passed": passed,
                                      "timed_out": timed_out, "duration_s": None, "chars": len(text or ""),
                                      "output_tail": (text or "")[-2000:]})
                    kinds.append("run_tests")
                for seg in cl["search"]:
                    events.append({**base, "tool": "search", "args": {"pattern": seg, "path": ""},
                                   "ok": r is not None, "command": cmd, "installed": cl["installed"]})
                if cl["search"]:
                    kinds.append("search")
                if not kinds:
                    events.append({**base, "tool": "bash", "args": _short_args({"command": cmd}), "rc": rc,
                                   "ok": r is not None})
                    kinds.append("bash")
                bash_cmds.append({"turn": ti, "command": cmd[:4000], "rc": rc, "timed_out": timed_out,
                                  "kinds": kinds, "wrote": [p for p, _, _ in changes]})
                for m in re.finditer(r"(?:>>?|\btee\s+(?:-a\s+)?)\s*(/[^\s;&|<>]+\.py)\b", cmd):
                    if rel_work(m.group(1)) is None:
                        outside[m.group(1)] = cmd            # a script written outside /work by this command
            else:
                tool = {"Read": "read_file", "Grep": "search", "Glob": "list_dir"}.get(name, f"cc:{name}")
                if tool == "read_file":
                    args = {"path": rel_work(inp.get("file_path")) or str(inp.get("file_path"))}
                elif tool == "search":
                    args = {"pattern": str(inp.get("pattern") or ""), "path": str(inp.get("path") or "")}
                    base["installed"] = bool(INSTALLED_RX.search(args["path"]))
                elif tool == "list_dir":
                    args = {"path": str(inp.get("pattern") or inp.get("path") or "")}
                else:
                    args = _short_args({k: v if isinstance(v, str) else json.dumps(v) for k, v in inp.items()})
                events.append({**base, "tool": tool, "args": args})
            if name != "Bash":                       # Bash writes were emitted before the command's runs
                for p, b, a in changes:
                    events.append(_write_event(ti, tu, p, b, a, via="side"))
    for _, txt in ut:
        messages.append({"role": "user", "content": txt})
    left = st.leftover()
    for p, b, a in left:
        events.append(_write_event(len(turns), None, p, b, a, via="unattributed"))
    usage = []
    for tr in turns:
        u = tr["usage"]
        inp_t = (u.get("input_tokens") or 0) + (u.get("cache_read_input_tokens") or 0) + \
            (u.get("cache_creation_input_tokens") or 0)
        usage.append({"prompt_tokens": inp_t, "completion_tokens": u.get("output_tokens"),
                      "cached_tokens": u.get("cache_read_input_tokens"),
                      "cache_creation_tokens": u.get("cache_creation_input_tokens"), "allowance": 0.0,
                      "list_cost": None, "finish_reason": "length" if tr["stop_reason"] == "max_tokens"
                      else tr["stop_reason"], "latency_s": None, "log_id": tr["id"]})
    rl = [m.get("rate_limit_info") for m in msgs if m.get("type") == "rate_limit_event"]
    cc = {"version": init.get("claude_code_version"), "model": init.get("model"),
          "turn_models": sorted({str(tr.get("model")) for tr in turns}),
          "session_id": init.get("session_id"), "permissionMode": init.get("permissionMode"),
          "apiKeySource": init.get("apiKeySource"), "tools": init.get("tools"), "mcp_servers": init.get("mcp_servers"),
          "result_subtype": (res or {}).get("subtype"), "is_error": (res or {}).get("is_error"),
          "num_turns": (res or {}).get("num_turns"), "duration_ms": (res or {}).get("duration_ms"),
          "duration_api_ms": (res or {}).get("duration_api_ms"), "total_cost_usd": (res or {}).get("total_cost_usd"),
          "usage": (res or {}).get("usage"), "modelUsage": (res or {}).get("modelUsage"),
          "permission_denials": (res or {}).get("permission_denials"), "errors": (res or {}).get("errors"),
          "rate_limit_events": rl[:50], "n_rate_limit_events": len(rl),
          "max_utilization": max((u for i in rl if isinstance(i, dict) for u in window_utilization(i).values()),
                                 default=None),
          "util_5h": max((window_utilization(i).get("five_hour") for i in rl if isinstance(i, dict)
                          and "five_hour" in window_utilization(i)), default=None),
          "util_7d": max((window_utilization(i).get("seven_day") for i in rl if isinstance(i, dict)
                          and "seven_day" in window_utilization(i)), default=None),
          "types": dict(Counter(f"{m.get('type')}/{m.get('subtype')}" if m.get("subtype") else str(m.get("type"))
                                for m in msgs)),
          "synthetic": synthetic, "thinking_blocks": sum(t["thinking"] for t in turns),
          "thinking_chars": sum(t["thinking_chars"] for t in turns),
          "tool_uses": n_tool, "tool_uses_without_hook": n_nohook, "failed_tool_uses_without_hook": n_nohook_err,
          "hook_records": len(hooks),
          "unattributed_writes": len(left)}
    return {"messages": messages, "events": events, "turns": len(turns), "usage_per_turn": usage,
            "reasoning_per_turn": [""] * len(turns),
            "truncated_turns": sum(1 for x in usage if x["finish_reason"] == "length"),
            "test_runs": test_runs, "python_runs": python_runs, "finish_summary": (res or {}).get("result"),
            "bash_commands": bash_cmds, "cc": cc, "result": res}

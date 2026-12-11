"""One round-8 episode run by Claude Code headless (DECISIONS `claude-subscription-subset`).

run_episode(task, cell, rep, ctx) does:
  1. working copy: common8.prepare_copy (the task's repo/ plus skills/<slug>/SKILL.md, exactly the stage-8 copy)
     plus /work/CLAUDE.md = SKILL_HEADER + the stage-8 skill block of the cell (specific, G1, the K rule of the
     cell (current, new or wrong name; no K line in norule_none), G2, G3), Claude Code's native rule channel;
  2. `claude -p` in the agent container (cc_env.agent_cmd), on stdin the stage-8 user message with its run_tests
     sentence replaced (user_message; README deviation 1), flags (claude_args): --output-format stream-json
     --verbose --max-turns 40 --model opus --dangerously-skip-permissions --tools TOOLS --disallowedTools
     DISALLOWED (convert_cc: no web, subagent, scheduling, messaging, skill, notebook or MCP tool) --settings (the
     snapshot hooks) --strict-mcp-config --no-session-persistence, and --append-system-prompt with the cell's
     sentence in the wording of the rep (A for reps 0 and 2, B for 1 and 3, as stage 8; nothing for `none`);
     wall-clock limit 25 min (docker kill);
  3. every stdout line is redacted and scanned as it arrives (convert_cc.scan_message): a usage-limit, auth or
     configuration signal calls ctx.signal at once (the scheduler writes STOP and kills every agent container);
  4. convert_cc.convert -> events / messages / usage; final state = the working copy after the container exits;
     `fixed` from the two stage-8 re-runs in the offline sandbox (runner6.rerun: aplab-sandbox:py315,
     --network none; as-left copy and clean state), skipped for usage-limit / auth / config stops;
  5. everything saved is redacted (cc_env.Redactor) and re-checked for the token: the record (appended to
     <run_dir>/episodes_claude-code-opus.jsonl), transcripts/<id>.stream.jsonl.gz (raw stream-json),
     <id>.hooks.jsonl.gz (hook snapshots), <id>.stderr.txt.

stop_reason: finish (result success), max_turns (error_max_turns), wall_timeout, error:usage_limit / error:auth /
error:config (stop signals), error:hooks (a successful tool call without a hook record: file states unknown; also
a config stop), error:no_result,
error:<result subtype> or error:api (an error result). grade6 counts only error:* as invalid.
Episodes ended because ANOTHER episode raised a stop signal are not recorded (status "aborted"; re-run on resume).
"""
from __future__ import annotations

import gzip
import importlib.util
import json
import re
import shutil
import subprocess
import tempfile
import threading
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path

from experiments.expC8 import sandbox8  # noqa: F401  (py315 image for the offline re-runs; must come first)
from experiments.common.io import append_jsonl
from experiments.common.runner import _now, session_id_for
from experiments.expC4 import common4 as C4
from experiments.expC4.runner4 import clean_state
from experiments.expC4.workspace import Workspace
from experiments.expC6.runner6 import rerun
from experiments.expC8 import common8 as C8
from experiments.expC8.runner8 import EpisodeRecord8

from . import cc_env as E
from . import convert_cc as CV

HARNESS_VERSION = "expC8-claude-0.3.0"   # 0.3.0: Bash writes before the same command's runs; pytest summary; 0.2.0: search segments, scripts outside /work, utilization
MODEL = "claude-code-opus"          # model label in ids and records; the CLI model alias is CC_MODEL
CC_MODEL = "opus"
MAX_TURNS = 40
WALL_TIMEOUT_S = 25 * 60
DISALLOWED = ",".join(CV.DISALLOWED)
TOOLS = "Bash,Read,Edit,Write,MultiEdit,TodoWrite,LS,Glob,Grep"   # 2.1.332 keeps Bash, Read, Edit, Write, Glob, Grep
STDERR_CAP = 1_000_000
STAGE8_TEST_SENTENCE = "The run_tests tool runs pytest in the repository root."
CC_TEST_SENTENCE = "Run the tests with `python -m pytest -q` from /work."

_spec = importlib.util.spec_from_file_location("c8_hook", E.CONTAINER_DIR / "hook.py")
HOOK = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(HOOK)


@dataclass
class EpisodeRecordCC(EpisodeRecord8):
    harness: str = "claude-code"
    claude_md: str = ""
    append_system_prompt: str | None = None
    claude_args: list = field(default_factory=list)
    cc: dict = field(default_factory=dict)
    bash_commands: list = field(default_factory=list)
    transcript_file: str = ""
    redactions: int = 0


@dataclass
class Ctx:
    backend: str                         # live | mock
    run_dir: Path
    token: str
    claude_bin: Path
    signal: callable                     # signal(kind, evidence, episode_id): stop everything
    stop_event: threading.Event
    wall_timeout_s: float = WALL_TIMEOUT_S
    mock_scenarios: dict = field(default_factory=dict)   # mock: episode id -> fake_claude scenario
    want_model: str = "opus"
    name_prefix: str = E.AGENT_PREFIX                    # per run, so a STOP kills only this run's containers

    @property
    def episodes_path(self) -> Path:
        return self.run_dir / f"episodes_{MODEL}.jsonl"


def claude_args(sentence: str | None) -> list[str]:
    a = ["-p", "--output-format", "stream-json", "--verbose", "--max-turns", str(MAX_TURNS), "--model", CC_MODEL,
         "--dangerously-skip-permissions", "--tools", TOOLS, "--disallowedTools", DISALLOWED,
         "--settings", "/opt/c8/settings.json", "--strict-mcp-config", "--no-session-persistence"]
    return a + (["--append-system-prompt", sentence] if sentence else [])


def user_message(task: dict) -> str:
    """The stage-8 user message with its run_tests sentence replaced by CC_TEST_SENTENCE (README deviation 1)."""
    m = C8.user_message(task)
    assert m.count(STAGE8_TEST_SENTENCE) == 1, "stage-8 user message changed"
    return m.replace(STAGE8_TEST_SENTENCE, CC_TEST_SENTENCE)


def claude_md(task: dict, cell: str) -> str:
    return f"{C4.SKILL_HEADER}\n\n{C8.skill_block(task, cell)}\n"


def episode_meta(task: dict, cell: str, stage: str, tag: str, rep: int) -> tuple[str, dict, str, str | None]:
    """(episode id, meta, user message, appended sentence). Wording by rep parity as stage 8 (SPEC_EXPC8 5.5:
    A for reps 0 and 2, B for reps 1 and 3; common8.build_spec / wording_of); `none` cells have no sentence."""
    spec = C8.build_spec(task, cell, MODEL, stage=stage, tag=tag, rep=rep, max_turns=MAX_TURNS)
    meta = {**spec.meta, "harness": "claude-code", "cc_model": CC_MODEL, "reasoning": "not visible",
            "max_tokens": None, "max_turns": MAX_TURNS, "arm": MODEL, "user_message_variant": "claude-code"}
    sent = C8.sentence(meta["prompt"], meta["wording"])
    return spec.episode_id, meta, user_message(task), sent


def safe_name(eid: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", eid)


def _stop_reason(res: dict | None, stop, timed_out: bool, conv: dict) -> tuple[str, str | None]:
    if stop and stop[0] in CV.STOP_KINDS:
        return f"error:{stop[0]}", stop[1][:1000]
    if conv["cc"]["tool_uses_without_hook"] or (conv["cc"]["tool_uses"] and not conv["cc"]["hook_records"]):
        return "error:hooks", (f"{conv['cc']['tool_uses_without_hook']} successful tool calls without a hook record "
                               f"({conv['cc']['hook_records']} records for {conv['cc']['tool_uses']} calls)")
    if timed_out:
        return "wall_timeout", None
    if res is None:
        return "error:no_result", (stop[1][:1000] if stop else None)
    if res.get("subtype") == "error_max_turns":
        return "max_turns", None
    if res.get("is_error"):
        sub = res.get("subtype")
        return (f"error:{sub}" if sub and sub != "success" else "error:api"), str(res.get("result") or
                                                                               res.get("errors"))[:1000]
    return "finish", None


def run_episode(task: dict, cell: str, rep: int, ctx: Ctx, *, stage: str, tag: str) -> tuple[dict | None, str]:
    """(record dict or None, status: done | error | stopped | aborted)."""
    eid, meta, user_msg, sentence = episode_meta(task, cell, stage, tag, rep)
    red = E.Redactor(ctx.token)          # per episode, so `redactions` counts this episode only
    started = _now()
    base = Path(tempfile.mkdtemp(prefix="aplab-c8cc-ep-"))
    work, logdir = base / "work", base / "c8log"
    logdir.mkdir()
    name = ctx.name_prefix + uuid.uuid4().hex[:12]
    lines: list[str] = []
    err_buf = bytearray()
    signalled = []
    try:
        C8.prepare_copy(task, cell, work)
        cmd_text = claude_md(task, cell)
        with open(work / "CLAUDE.md", "x", encoding="utf-8") as fh:      # fails if a repository has its own
            fh.write(cmd_text)
        ws = Workspace(work)
        initial = ws.snapshot()
        (logdir / "state.json").write_text(json.dumps({"seq": 0, "files": HOOK.digests(HOOK.snapshot(str(work)))}))
        (logdir / "lock").touch()
        args = claude_args(sentence)
        mounts, env_extra = [], {}
        if ctx.backend == "mock":
            sc = base / "scenario.json"
            sc.write_text(json.dumps(ctx.mock_scenarios[eid]))
            mounts.append((sc, "/opt/c8mock/scenario.json"))
            env_extra["C8_FAKE_SCENARIO"] = "/opt/c8mock/scenario.json"
        cmd = E.agent_cmd(name, work, logdir, ctx.claude_bin, [E.CLAUDE_IN_CONTAINER, *args],
                          extra_mounts=mounts, extra_env=env_extra)
        t0 = time.monotonic()
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                env=E.docker_env(ctx.token))

        def read_out():
            for raw in proc.stdout:
                line = red(raw.decode("utf-8", errors="replace").rstrip("\n"))
                lines.append(line)
                s = line.strip()
                try:
                    m = json.loads(s) if s.startswith("{") else None
                except ValueError:
                    m = None
                sig = CV.scan_message(m, s) if isinstance(m, dict) else CV._classify(s) if s else None
                if m and m.get("type") == "system" and m.get("subtype") == "init":
                    probs = CV.init_problems(m, want_model=ctx.want_model)
                    sig = ("config", "; ".join(probs)) if probs else sig
                if sig and sig[0] in CV.STOP_KINDS and not signalled:
                    signalled.append(sig)
                    ctx.signal(sig[0], sig[1], eid)

        def read_err():
            for chunk in iter(lambda: proc.stderr.read(65536), b""):
                if len(err_buf) < STDERR_CAP:
                    err_buf.extend(chunk[:STDERR_CAP - len(err_buf)])

        th = [threading.Thread(target=read_out, daemon=True), threading.Thread(target=read_err, daemon=True)]
        for t in th:
            t.start()
        try:
            proc.stdin.write(user_msg.encode())
            proc.stdin.close()
        except OSError:
            pass
        timed_out = False
        try:
            proc.wait(timeout=ctx.wall_timeout_s)
        except subprocess.TimeoutExpired:
            timed_out = True
            E._docker("kill", name, check=False, timeout=60)
            try:
                proc.wait(timeout=60)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=30)
        for t in th:
            t.join(timeout=30)
        wall = round(time.monotonic() - t0, 1)
        stderr = red(err_buf.decode("utf-8", errors="replace"))
        if ctx.stop_event.is_set() and not signalled:
            return None, "aborted"
        hooks = []
        hp = logdir / "hooks.jsonl"
        if hp.exists():
            for ln in hp.read_text(encoding="utf-8", errors="replace").splitlines():
                if ln.strip():
                    hooks.append(json.loads(red(ln)))
        stop = CV.detect_stop(lines, stderr, want_model=ctx.want_model)
        if stop and stop[0] in CV.STOP_KINDS and not signalled:
            signalled.append(stop)
            ctx.signal(stop[0], stop[1], eid)
        stop = signalled[0] if signalled else stop
        msgs, _ = CV.parse_lines(lines)
        conv = CV.convert(msgs, hooks, initial, user_msg)
        res = conv.pop("result")
        stop_reason, error = _stop_reason(res, stop, timed_out, conv)
        if stop_reason == "error:hooks" and not signalled:      # every further episode would lose its file states
            signalled.append(("config", error))
            stop = signalled[0]
            ctx.signal("config", error, eid)
        snap = ws.snapshot()
        final = {p: c for p, c in snap.items() if initial.get(p) != c}
        deleted = sorted(p for p in initial if p not in snap)
        as_left = clean = None
        if not (stop and stop[0] in CV.STOP_KINDS):
            hidden = task.get("hidden_tests") or {}
            as_left = rerun({**snap, **hidden}, task["failing_before"], base, "as_left")
            clean_files = clean_state(initial, {**{p: c for p, c in initial.items() if p not in deleted}, **final})
            clean = rerun({**clean_files, **hidden}, task["failing_before"], base, "clean")
        cc = {**conv.pop("cc"), "exit_code": proc.returncode, "wall_s": wall, "timed_out": timed_out,
              "stderr_tail": stderr[-2000:], "stop_signal": list(stop) if stop else None, "container": name}
        tdir = ctx.run_dir / "transcripts"
        tdir.mkdir(parents=True, exist_ok=True)
        stem = safe_name(eid)
        tpath, hpath, epath = (tdir / f"{stem}.stream.jsonl.gz", tdir / f"{stem}.hooks.jsonl.gz",
                               tdir / f"{stem}.stderr.txt")
        tpath.write_bytes(gzip.compress(("\n".join(lines) + "\n").encode()))
        hpath.write_bytes(gzip.compress("".join(json.dumps(h, ensure_ascii=False) + "\n" for h in hooks).encode()))
        epath.write_text(stderr)
        rec = EpisodeRecordCC(
            episode_id=eid, experiment=C8.EXPERIMENT, backend=ctx.backend, model=MODEL, meta=meta,
            system_prompt=sentence or "", messages=conv["messages"], events=conv["events"],
            final_files_changed=sorted(final) + deleted, stop_reason=stop_reason, turns=conv["turns"],
            usage_per_turn=conv["usage_per_turn"], allowance_total=0.0, started_at=started, ended_at=_now(),
            harness_version=HARNESS_VERSION, tool_arg_parse_errors=0, session_id=session_id_for(eid), error=error,
            finish_summary=conv["finish_summary"],
            final_tests={"output": (as_left or {}).get("summary"), "pass": (as_left or {}).get("suite_pass")},
            initial_files={}, final_files=final, flags={}, task=task["id"],
            reasoning_per_turn=conv["reasoning_per_turn"], truncated_turns=conv["truncated_turns"],
            test_runs=conv["test_runs"], deleted_files=deleted, final_rerun_as_left=as_left, final_rerun_clean=clean,
            fixed=(clean or {}).get("fixed"), skill_path=C4.skill_path(task), length_nudges=0,
            python_runs=conv["python_runs"], claude_md=cmd_text, append_system_prompt=sentence,
            claude_args=args, cc=cc, bash_commands=conv["bash_commands"],
            transcript_file=str(tpath.relative_to(ctx.run_dir)), redactions=0)
        d = rec.to_dict()
        text = red(json.dumps(d, ensure_ascii=False))
        d = json.loads(text)
        d["redactions"] = red.count
        if red.token in json.dumps(d, ensure_ascii=False):
            raise RuntimeError("token still in the record after redaction")
        append_jsonl(ctx.episodes_path, d)
        red.assert_clean([tpath, hpath, epath, ctx.episodes_path])
        status = "stopped" if stop and stop[0] in CV.STOP_KINDS else "error" if stop_reason.startswith("error:") \
            else "done"
        return d, status
    finally:
        E._docker("rm", "-f", name, check=False, timeout=60)
        shutil.rmtree(base, ignore_errors=True)

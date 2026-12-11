"""Knowledge probe for the Claude Code arm (SPEC_EXPC8 sections 3 and 5.3 applied to the arm of section 5.5).

  .venv/bin/python -m experiments.expC8.claude8.probe_claude8 list
  .venv/bin/python -m experiments.expC8.claude8.probe_claude8 run [--form S,C] [--n 2] [--limit N]
  .venv/bin/python -m experiments.expC8.claude8.probe_claude8 classify

Same names, questions and format as experiments/expC8/probe8.py: probe8.entries (the new and the wrong name of
every API name of the bank), probe8.question8 (round-6 templates, forms S and C; kwval form), n = 2 samples per
form, the answer parser probe6.parse and the round-6 classes (probe8.classify_rows). Each question is one call of
`claude -p --model opus` (one name per call), in the agent container of the episodes (cc_env.agent_cmd: internal
network, allowlisting proxy, hardening, token by environment only), with an empty /work (no CLAUDE.md, no rules),
`--tools ""` (no tools; the init message must list none), --max-turns 1, --strict-mcp-config,
--no-session-persistence, the question on stdin. Claude Code sets no temperature or max_tokens flag (CLI
defaults); the answer is the result text (first 600 characters kept, as probe8).

Serial, with a random gap of 10-40 s between calls, started only in the 22:00-08:00 Beijing window (the run waits
for it), resumable (skips (name, ctx, form, sample) with an answer). The stop rules of the episodes apply
(convert_cc.detect_stop: rate_limit_event rejected / overage / 5h or 7d window >= 0.90, usage-limit, auth and API
errors; the shared STOP file experiments/runs/live/expC8/claude/STOP; refuses to start while it exists). Live runs
need the frozen bank and the spec hash in DECISIONS.md, as probe8. Output experiments/runs/live/expC8/claude/probe/:
probe_claude-code-opus.jsonl (one line per call: question, answer, parsed, cc usage / cost / utilization),
transcripts/<key>.stream.jsonl.gz, classes_claude.json (classify). Everything saved is redacted and checked.
"""
from __future__ import annotations

import argparse
import gzip
import json
import random
import re
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
from collections import Counter
from pathlib import Path

from experiments.common.io import append_jsonl, read_jsonl
from experiments.expC8 import common8 as C8
from experiments.expC8 import probe8 as P8

from . import cc_env as E
from . import convert_cc as CV
from . import episode_cc as EP
from .run_claude8 import WINDOW, in_window

MODEL = EP.MODEL
FORMS = ("S", "C")
N = 2
GAP_S = (10.0, 40.0)
CALL_TIMEOUT_S = 900   # was 300; one call on 2026-11-27 ran past 300 s (stream cut, no output)
PROBE_ARGS = ["-p", "--output-format", "stream-json", "--verbose", "--max-turns", "1", "--model", EP.CC_MODEL,
              "--tools", "", "--disallowedTools", EP.DISALLOWED, "--strict-mcp-config", "--no-session-persistence",
              # 2026-11-27: with no tools, one C-form call wrote ~128k tokens of fake tool-call text until the output
              # limit (838 s, $3.47); tell the model no tools exist and cap the output of a probe call.
              "--append-system-prompt", "No tools are available in this session. Answer from memory only."]
PROBE_ENV = {"CLAUDE_CODE_MAX_OUTPUT_TOKENS": "4000"}


def out_dir(backend: str) -> Path:
    return E.out_root(backend) / "probe"


def probe_init_problems(init: dict | None, want_model: str = "opus") -> list[str]:
    if not init:
        return ["no init message"]
    out = [f"tool {t} present" for t in init.get("tools") or []]
    if init.get("mcp_servers"):
        out.append(f"mcp servers: {init.get('mcp_servers')}")
    if want_model not in str(init.get("model") or "").lower():
        out.append(f"model {init.get('model')} is not {want_model}")
    return out


def ask(question: str, *, token: str, claude_bin: Path, redactor: E.Redactor, scenario: dict | None = None,
        want_model: str = "opus") -> dict:
    """One call; {answer, stop (kind, evidence) or None, lines (redacted), cc}."""
    base = Path(tempfile.mkdtemp(prefix="aplab-c8cc-probe-"))
    (base / "work").mkdir()
    (base / "log").mkdir()
    name = f"{E.AGENT_PREFIX}probe-{uuid.uuid4().hex[:10]}"
    mounts, env_extra = [], dict(PROBE_ENV)
    if scenario is not None:
        (base / "scenario.json").write_text(json.dumps(scenario))
        mounts.append((base / "scenario.json", "/opt/c8mock/scenario.json"))
        env_extra["C8_FAKE_SCENARIO"] = "/opt/c8mock/scenario.json"
    cmd = E.agent_cmd(name, base / "work", base / "log", claude_bin, [E.CLAUDE_IN_CONTAINER, *PROBE_ARGS],
                      extra_mounts=mounts, extra_env=env_extra)
    try:
        r = subprocess.run(cmd, input=question.encode(), capture_output=True, timeout=CALL_TIMEOUT_S,
                           env=E.docker_env(token))
        out, err, rc = r.stdout.decode("utf-8", "replace"), r.stderr.decode("utf-8", "replace"), r.returncode
    except subprocess.TimeoutExpired:
        E._docker("kill", name, check=False)
        out, err, rc = "", "probe call timed out", None
    finally:
        E._docker("rm", "-f", name, check=False)
        shutil.rmtree(base, ignore_errors=True)
    lines = [redactor(x) for x in out.splitlines()]
    if rc is None and not out:   # timed out with no output: not a config problem; left unanswered, asked again on resume
        return {"answer": None, "stop": ("timeout", "probe call timed out"), "lines": lines,
                "cc": {"model": None, "total_cost_usd": None, "num_turns": None, "duration_ms": None, "usage": None,
                       "is_error": None, "subtype": None, "exit_code": None, "util_5h": None, "util_7d": None}}
    msgs, _ = CV.parse_lines(lines)
    init = next((m for m in msgs if m.get("type") == "system" and m.get("subtype") == "init"), None)
    if init is None and not any(m.get("type") == "result" for m in msgs):
        # no init and no result (e.g. the network dropped before the CLI started): transient, asked again on resume
        return {"answer": None, "stop": ("transient", f"no output (exit {rc}): {redactor(err)[-300:]}"), "lines": lines,
                "cc": {"model": None, "total_cost_usd": None, "num_turns": None, "duration_ms": None, "usage": None,
                       "is_error": None, "subtype": None, "exit_code": rc, "util_5h": None, "util_7d": None}}
    probs = probe_init_problems(init, want_model)
    stop = ("config", "; ".join(probs)) if probs else CV.detect_stop(lines, redactor(err), check_init=False)
    res = next((m for m in reversed(msgs) if m.get("type") == "result"), None) or {}
    rl = [m.get("rate_limit_info") for m in msgs if m.get("type") == "rate_limit_event"]
    util = [CV.window_utilization(i) for i in rl if isinstance(i, dict)]
    cc = {"model": (init or {}).get("model"), "total_cost_usd": res.get("total_cost_usd"),
          "num_turns": res.get("num_turns"), "duration_ms": res.get("duration_ms"), "usage": res.get("usage"),
          "is_error": res.get("is_error"), "subtype": res.get("subtype"), "exit_code": rc,
          "util_5h": max((u["five_hour"] for u in util if "five_hour" in u), default=None),
          "util_7d": max((u["seven_day"] for u in util if "seven_day" in u), default=None)}
    ok = res and not res.get("is_error") and not (stop and stop[0] in CV.STOP_KINDS)
    return {"answer": str(res.get("result") or "") if ok else None, "stop": stop, "lines": lines, "cc": cc}


def key_of(e, form, s) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", f"{e[2]}|{e[1]}|{form}|{s}")[:180]


def run(backend: str, *, forms=FORMS, n: int = N, limit: int | None = None, token: str | None = None,
        claude_bin: Path | None = None, scenarios: dict | None = None, window=WINDOW, scale: float = 1.0,
        tasks=None, rng=None) -> dict:
    """Ask every open (name, form, sample) serially (module docstring). scenarios (mock): key_of(...) -> scenario."""
    sp = E.out_root(backend) / "STOP"
    if sp.exists():
        raise SystemExit(f"{sp} exists: a stop signal was seen ({sp.read_text()[:300]}). Check, then delete it.")
    od = out_dir(backend)
    od.mkdir(parents=True, exist_ok=True)
    out = od / f"probe_{MODEL}.jsonl"
    done = {(r["name"], r["ctx"], r["form"], r["sample"]) for r in read_jsonl(out)
            if r.get("answer") is not None} if out.exists() else set()
    es = P8.entries(tasks if tasks is not None else C8.load_tasks())
    todo = [(e, f, s) for e in es for f in forms for s in range(n) if (e[2], e[1], f, s) not in done][:limit]
    print(f"[probe_claude8] {len(todo)} calls to make, {len(done)} answered, out {out}", flush=True)
    token = token or E.load_token()
    E.ensure_proxy()
    rng = rng or random.SystemRandom()
    red = E.Redactor(token)
    asked, stopped = 0, None
    for i, (e, form, s) in enumerate(todo):
        while not in_window(window=window):
            print(f"[probe_claude8] outside the start window ({time.strftime('%H:%M')}); waiting", flush=True)
            time.sleep(max(0.02, 300 * scale))
        if i:
            time.sleep(rng.uniform(*GAP_S) * scale)
        q = P8.question8(e, form)
        k = key_of(e, form, s)
        r = ask(q, token=token, claude_bin=claude_bin or E.host_claude_binary(), redactor=red,
                scenario=(scenarios or {}).get(k) if scenarios is not None else None)
        tp = od / "transcripts" / f"{k}.stream.jsonl.gz"
        tp.parent.mkdir(parents=True, exist_ok=True)
        tp.write_bytes(gzip.compress(("\n".join(r["lines"]) + "\n").encode()))
        rec = {"model": MODEL, "kind": e[0], "ctx": e[1], "name": e[2], "form": form, "sample": s, "question": q,
               "answer": (r["answer"] or "")[:600] if r["answer"] is not None else None,
               "parsed": P8.parse(r["answer"]) if r["answer"] is not None else None,
               "stop": list(r["stop"]) if r["stop"] else None, "cc": r["cc"], "transcript": str(tp.relative_to(od)),
               "t": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
        append_jsonl(out, json.loads(red(json.dumps(rec, ensure_ascii=False))))
        red.assert_clean([out, tp])
        asked += 1
        print(f"[probe_claude8] {e[0]:9s} {e[2]} {form}{s}: {rec['parsed']} "
              f"(5h {r['cc']['util_5h']}, 7d {r['cc']['util_7d']}, ${r['cc']['total_cost_usd']})", flush=True)
        if r["stop"] and r["stop"][0] in CV.STOP_KINDS:
            stopped = {"time": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "episode_id": f"probe|{k}",
                       "kind": r["stop"][0], "evidence": str(r["stop"][1])[:1000],
                       "action": "probe stopped; check the account, then delete this file to allow a resume"}
            sp.write_text(json.dumps(stopped, indent=1, ensure_ascii=False) + "\n")
            print(f"[probe_claude8] STOP ({r['stop'][0]}): {str(r['stop'][1])[:200]}", flush=True)
            break
    return {"asked": asked, "todo": len(todo), "stopped": stopped, "out": out}


def classify(backend: str) -> dict:
    od = out_dir(backend)
    cm = P8.classify_rows(read_jsonl(od / f"probe_{MODEL}.jsonl"))
    (od / "classes_claude.json").write_text(json.dumps({MODEL: cm}, indent=1))
    print(f"[probe_claude8] {len(cm)} names classified -> {od / 'classes_claude.json'}: "
          f"{dict(Counter((x['kind'], x['class']) for x in cm.values()))}")
    return cm


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Knowledge probe for the Claude Code arm")
    ap.add_argument("cmd", choices=["list", "run", "classify"])
    ap.add_argument("--form", default="S,C")
    ap.add_argument("--n", type=int, default=N)
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--max-5h", type=float, default=CV.WINDOW_CAPS["five_hour"])
    ap.add_argument("--max-7d", type=float, default=CV.WINDOW_CAPS["seven_day"])
    a = ap.parse_args(argv)
    CV.WINDOW_CAPS.update(five_hour=a.max_5h, seven_day=a.max_7d)
    if a.cmd == "list":
        es = P8.entries(C8.load_tasks())
        for e in es:
            print(f"{e[0]:9s} {e[2]:40s} | S: {P8.question8(e, 'S')}")
        forms = [f for f in a.form.split(",") if f]
        print(f"[probe_claude8] {len(es)} names; {len(es) * len(forms) * a.n} calls at n = {a.n}, forms {forms}")
        return 0
    if a.cmd == "classify":
        classify("live")
        return 0
    probs = C8.frozen_problems() + C8.spec_frozen_problems()
    if probs:
        raise SystemExit("probes need the frozen bank and the frozen spec (SPEC_EXPC8 section 8):\n  " + "\n  ".join(probs))
    forms = tuple(f.strip() for f in a.form.split(",") if f.strip())
    if set(forms) - set(FORMS):
        raise SystemExit(f"forms must be among {FORMS}")
    out = run("live", forms=forms, n=a.n, limit=a.limit)
    return 3 if out["stopped"] else 0


if __name__ == "__main__":
    sys.exit(main())

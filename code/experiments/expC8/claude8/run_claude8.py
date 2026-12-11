"""Scheduler for the round-8 Claude Code arm (DECISIONS `claude-subscription-subset` of 2026-11-27T12:31:54;
SPEC_EXPC8 section 5.5: its own Holm family of 4, not pooled with the OpenCode models).

  .venv/bin/python -m experiments.expC8.claude8.run_claude8 --backend live            # the full design, main
  .venv/bin/python -m experiments.expC8.claude8.run_claude8 --backend live --pilot    # (done 2026-11-27)
      [--tasks id,id,...] [--cells ...] [--reps 0-3] [--retry-errors] [--max-new N] [--dry-run]
      [--max-5h 0.9] [--max-7d 0.9]

Design: all 8 stage-8 cells (norule_none, current_none, new_none/report/verify, wrong_none/report/verify) on every
task of the frozen bank, r = 4 (reps 0-3), sentences in wording A for reps 0 and 2 and B for reps 1 and 3 (as stage
8). --tasks / --cells / --reps select a subset of that design. Model: Claude Code `--model opus` (label
claude-code-opus). One episode = episode_cc.run_episode. Order rep-major (rep, task, cells of the task in a random
order: seed 8 + task id + rep), so an early stop leaves whole reps and tasks.

Pacing: episodes START only between 22:00 and 08:00 Asia/Shanghai (WINDOW); outside it no episode starts (target
0), episodes in flight finish, and the run waits for the next night by itself. Inside it, every 5-15 min (uniform)
a new target number of episodes in flight is drawn from {0, 1, 2, 3} (0 = pause); a new episode starts only while
fewer than the target are in flight and at least a gap of 20-120 s (uniform, re-drawn after every start) has
passed since the previous start. --pilot: PILOT (2 B7 tasks x new_none / wrong_verify), one at a time.
Every episode checks the real hooks: a successful tool call without a hook record is error:hooks and a stop.

Stop: any usage-limit / rate-limit / auth / configuration signal from Claude Code (convert_cc.scan_message and
detect_stop: rate_limit_event rejected, using overage, the five-hour or seven-day window at >= 0.90 (--max-5h,
--max-7d; any other window likewise, --max-utilization; the "allowed_warning" status alone is not a stop, it
appears at 28 % utilization; the event comes once per episode, at its start), synthetic API-error messages, error
results, api_retry 401/403/429, the injected "[Usage limit approaching" text, stderr; init with a tool outside the
allowed set or without the required model; a successful tool call without a hook record) writes <out>/STOP (JSON:
time, episode, kind, evidence), kills every agent container of the run at once and ends the run. A run refuses to
start while STOP exists (remove it after checking). Ctrl-C / SIGTERM kill the containers too.

Resume: re-running the same command skips episode ids whose latest record is not an error; usage-limit, auth and
config errors and aborted episodes are always re-run, other errors only with --retry-errors. Live main runs need
the frozen bank and the spec hash in DECISIONS.md (common8.frozen_problems / spec_frozen_problems, SPEC_EXPC8
section 8); the pilot does not.

Output: experiments/runs/<backend>/expC8/claude/<tag>/episodes_claude-code-opus.jsonl, transcripts/, scheduler.jsonl;
experiments/runs/<backend>/expC8/claude/STOP. Grade with grade_claude8 (or grade8 --stage claude/<tag>).
"""
from __future__ import annotations

import argparse
import os
import json
import random
import signal
import sys
import threading
import time
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

from experiments.common.io import append_jsonl, latest_by_id, read_jsonl
from experiments.expC8 import common8 as C8

from . import cc_env as E
from . import convert_cc as CV
from . import episode_cc as EP

CELLS = C8.CELLS                                     # all 8 (SPEC_EXPC8 5.5)
REPS = (0, 1, 2, 3)
PILOT = [("fklearn_ndcg_sort", "new_none"), ("fklearn_ndcg_sort", "wrong_verify"),
         ("gttools_filter_elements", "new_none"), ("gttools_filter_elements", "wrong_verify")]
SHANGHAI = timezone(timedelta(hours=8))              # Asia/Shanghai (no daylight saving)
WINDOW = (22, 8)                                     # start episodes only from 22:00 to 08:00 Beijing time
if os.environ.get("APLAB_CLAUDE_WINDOW") == "always":   # user on 2026-11-27: start the Claude arm now
    WINDOW = None
TARGETS = (0, 2, 3, 4, 5, 6)   # 2026-11-27 22:1x: user asked for more parallelism (was 0-3)
TARGET_PERIOD_S = (300.0, 900.0)
GAP_S = (10.0, 60.0)   # was (20, 120)
RETRY_ALWAYS = ("error:usage_limit", "error:auth", "error:config")
STAGE = "claude"


def run_dir(backend: str, tag: str) -> Path:
    return E.out_root(backend) / tag


def stop_path(backend: str) -> Path:
    return E.out_root(backend) / "STOP"


def plan(tasks: list[dict], cells, reps, seed: int = 8) -> list[tuple[dict, str, int]]:
    out = []
    for k in reps:
        for t in tasks:
            cs = [c for c in CELLS if c in cells]
            random.Random(f"{seed}|{t['id']}|{k}").shuffle(cs)
            out += [(t, c, k) for c in cs]
    return out


def parse_reps(arg: str) -> list[int]:
    out = set()
    for part in arg.split(","):
        part = part.strip()
        if "-" in part:
            lo, hi = part.split("-", 1)
            out |= set(range(int(lo), int(hi) + 1))
        elif part:
            out.add(int(part))
    return sorted(out)


def in_window(now: datetime | None = None, window=WINDOW) -> bool:
    """True from window[0]:00 to window[1]:00 Beijing time (window None: always)."""
    if window is None:
        return True
    h = (now or datetime.now(SHANGHAI)).astimezone(SHANGHAI).hour
    a, b = window
    return (h >= a or h < b) if a > b else (a <= h < b)


def latest_records(backend: str) -> dict[str, dict]:
    rows = []
    for p in sorted(E.out_root(backend).glob(f"*/episodes_{EP.MODEL}.jsonl")):
        rows += read_jsonl(p)
    return latest_by_id(rows)


def todo(items, tag: str, backend: str, retry_errors: bool):
    done = latest_records(backend)
    out = []
    for t, c, k in items:
        eid = EP.episode_meta(t, c, STAGE, tag, k)[0]
        r = done.get(eid)
        sr = (r or {}).get("stop_reason") or ""
        if r is None or sr in RETRY_ALWAYS or (retry_errors and sr.startswith("error:")):
            out.append((t, c, k, eid))
    return out, done


class Scheduler:
    """Random in-flight target and start gaps (module docstring). episode_fn(item) -> status; on_stop is called by
    signal() once. `scale` shrinks every time constant (mock tests only)."""

    def __init__(self, items, episode_fn, *, serial: bool, log_path: Path, rng=None, scale: float = 1.0,
                 kill=None, stop_file: Path | None = None, window=WINDOW, clock=None):
        self.items = list(items)
        self.episode_fn = episode_fn
        self.serial = serial
        self.log_path = log_path
        self.rng = rng or random.SystemRandom()
        self.scale = scale
        self.kill = kill or E.kill_agents
        self.stop_file = stop_file
        self.stop_event = threading.Event()
        self.abort = threading.Event()
        self.lock = threading.Lock()
        self.inflight: dict[str, threading.Thread] = {}
        self.results: dict[str, str] = {}
        self.stop_info = None
        self.max_seen = 0
        self.starts: list[dict] = []
        self.window = window
        self.clock = clock or (lambda: datetime.now(SHANGHAI))

    def log(self, **kw):
        kw["t"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
        append_jsonl(self.log_path, kw)

    def signal(self, kind, evidence, eid):
        with self.lock:
            if self.stop_event.is_set():
                return
            self.stop_event.set()
            self.stop_info = {"time": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "episode_id": eid, "kind": kind,
                              "evidence": str(evidence)[:1000],
                              "action": "all agent containers were killed; check the account, then delete this "
                                        "file to allow a resume"}
            if self.stop_file:
                self.stop_file.parent.mkdir(parents=True, exist_ok=True)
                self.stop_file.write_text(json.dumps(self.stop_info, indent=1, ensure_ascii=False) + "\n")
        self.log(event="STOP", **self.stop_info)
        print(f"[claude8] STOP ({kind}) from {eid}: {str(evidence)[:200]}", flush=True)
        self.kill()

    def _run_one(self, item, eid):
        try:
            st = self.episode_fn(item)
        except Exception as e:  # noqa: BLE001 - a harness failure ends this episode, not the run
            st = f"harness_error:{type(e).__name__}: {str(e)[:300]}"
        with self.lock:
            self.results[eid] = st
            self.inflight.pop(eid, None)
        self.log(event="end", episode_id=eid, status=st)
        print(f"[claude8] end {eid}: {st}", flush=True)

    def run(self) -> dict:
        pending = list(self.items)
        now = time.monotonic()
        target = 1 if self.serial else self.rng.choice(TARGETS)
        next_change = now + self.rng.uniform(*TARGET_PERIOD_S) * self.scale
        next_start = now
        self.log(event="target", target=target, serial=self.serial)
        was_open = None
        while (pending or self.inflight) and not self.abort.is_set():
            now = time.monotonic()
            if self.stop_event.is_set():
                break
            is_open = in_window(self.clock(), self.window)
            if is_open != was_open:
                self.log(event="window_open" if is_open else "window_closed", pending=len(pending),
                         inflight=len(self.inflight))
                print(f"[claude8] start window {'open' if is_open else 'closed'} "
                      f"({self.clock().strftime('%Y-%m-%d %H:%M %z')}); pending {len(pending)}", flush=True)
                was_open = is_open
            if not is_open:                          # no starts; in-flight episodes finish
                time.sleep(min(30.0, max(0.02, 30 * self.scale)))
                continue
            if not self.serial and now >= next_change:
                target = self.rng.choice(TARGETS)
                next_change = now + self.rng.uniform(*TARGET_PERIOD_S) * self.scale
                self.log(event="target", target=target, inflight=len(self.inflight))
            with self.lock:
                n = len(self.inflight)
            if pending and n < target and now >= next_start:
                item, eid = pending.pop(0)
                th = threading.Thread(target=self._run_one, args=(item, eid), daemon=True)
                with self.lock:
                    self.inflight[eid] = th
                    self.max_seen = max(self.max_seen, len(self.inflight))
                    self.starts.append({"eid": eid, "inflight": len(self.inflight), "target": target, "t": now})
                th.start()
                gap = self.rng.uniform(*GAP_S) * self.scale
                next_start = now + gap
                self.log(event="start", episode_id=eid, inflight=len(self.inflight), target=target, gap_s=round(gap, 1))
                print(f"[claude8] start {eid} (in flight {len(self.inflight)}, target {target})", flush=True)
            time.sleep(min(1.0, max(0.02, self.scale)))
        if self.stop_event.is_set() or self.abort.is_set():
            self.kill()
        for th in list(self.inflight.values()):
            th.join(timeout=600)
        return {"results": self.results, "stopped": self.stop_info, "not_started": [e for _, e in pending],
                "max_inflight": self.max_seen}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Run the round-8 Claude Code subset")
    ap.add_argument("--backend", required=True, choices=["live", "mock"])
    ap.add_argument("--pilot", action="store_true")
    ap.add_argument("--tag", default=None)
    ap.add_argument("--tasks", default=None, help="comma-separated task ids (default: the whole frozen bank)")
    ap.add_argument("--cells", default=",".join(CELLS))
    ap.add_argument("--reps", default="0-3", help="e.g. 0-3 or 0,2")
    ap.add_argument("--retry-errors", action="store_true")
    ap.add_argument("--max-new", type=int, default=None, help="start at most N episodes in this run")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--wall-timeout-min", type=float, default=EP.WALL_TIMEOUT_S / 60)
    ap.add_argument("--max-5h", type=float, default=CV.WINDOW_CAPS["five_hour"],
                    help="stop when the five-hour window reports at least this utilization (0-1)")
    ap.add_argument("--max-7d", type=float, default=CV.WINDOW_CAPS["seven_day"],
                    help="stop when the seven-day window reports at least this utilization (0-1)")
    ap.add_argument("--max-utilization", type=float, default=CV.MAX_UTILIZATION,
                    help="the same for any other rate-limit window")
    a = ap.parse_args(argv)
    CV.WINDOW_CAPS.update(five_hour=a.max_5h, seven_day=a.max_7d)
    CV.MAX_UTILIZATION = a.max_utilization
    if a.backend != "live":
        raise SystemExit("this CLI runs the live backend; the mock test is mock_claude8.py")
    tag = a.tag or ("pilot" if a.pilot else "main")
    if a.pilot:
        tmap = {t["id"]: t for t in C8.load_tasks(sorted({t for t, _ in PILOT}))}
        assert all(t["task_set"] == "B7" for t in tmap.values()) and len(tmap) == 2
        items = [(tmap[t], c, 0) for t, c in PILOT]
    else:
        probs = C8.frozen_problems() + C8.spec_frozen_problems()
        if probs:
            raise SystemExit("live main runs need the frozen bank and spec (SPEC_EXPC8 section 8):\n  " + "\n  ".join(probs))
        ids = [x.strip() for x in a.tasks.split(",") if x.strip()] if a.tasks else None
        cells = [c.strip() for c in a.cells.split(",") if c.strip()]
        if set(cells) - set(CELLS):
            raise SystemExit(f"cells must be among {CELLS}")
        reps = parse_reps(a.reps)
        if set(reps) - set(REPS):
            raise SystemExit(f"reps must be among {REPS}")
        items = plan(C8.load_tasks(ids), cells, reps)
    return execute(a.backend, tag, items, serial=a.pilot, retry_errors=a.retry_errors, max_new=a.max_new,
                   wall_timeout_s=a.wall_timeout_min * 60, dry_run=a.dry_run)["exit_code"]


def execute(backend: str, tag: str, items, *, serial: bool, retry_errors: bool = False, max_new: int | None = None,
            wall_timeout_s: float = EP.WALL_TIMEOUT_S, dry_run: bool = False, token: str | None = None,
            claude_bin: Path | None = None, mock_scenarios: dict | None = None, scale: float = 1.0,
            install_signals: bool = True, window=WINDOW) -> dict:
    """Resume filter, design check, STOP file, proxy, scheduler (module docstring). The mock test passes token (a
    dummy), claude_bin (container/fake_claude.py), mock_scenarios, a small scale and window=None."""
    rdir = run_dir(backend, tag)
    todo_items, done = todo(items, tag, backend, retry_errors)
    if max_new is not None:
        todo_items = todo_items[:max_new]
    bad = [(t["id"], c, k) for t, c, k in items if c not in CELLS or k not in REPS]
    if bad or len({EP.episode_meta(t, c, STAGE, tag, k)[0] for t, c, k in items}) != len(items):
        raise SystemExit(f"items outside the design or repeated: {bad[:5]}")
    print(f"[claude8] backend={backend} tag={tag} planned={len(items)} to_run={len(todo_items)} "
          f"recorded_ids={len(done)} out={rdir}", flush=True)
    if dry_run:
        for t, c, k, eid in todo_items:
            print("  ", eid)
        if todo_items:
            t, c, k, eid = todo_items[0]
            _, _, um, sent = EP.episode_meta(t, c, STAGE, tag, k)
            print(f"--- CLAUDE.md of {eid}:\n{EP.claude_md(t, c)}--- user message:\n{um}\n--- claude args:\n"
                  f"{EP.claude_args(sent)}")
        return {"exit_code": 0, "todo": [eid for *_, eid in todo_items]}
    sp = stop_path(backend)
    if sp.exists():
        raise SystemExit(f"{sp} exists: a stop signal was seen ({sp.read_text()[:300]}). Check, then delete it.")
    if not todo_items:
        return {"exit_code": 0, "results": {}, "stopped": None, "not_started": [], "max_inflight": 0}
    token = token or E.load_token()
    E.ensure_proxy()
    prefix = f"{E.AGENT_PREFIX}{backend[0]}{uuid.uuid4().hex[:6]}-"
    holder = {}
    ctx = EP.Ctx(backend=backend, run_dir=rdir, token=token, claude_bin=claude_bin or E.host_claude_binary(),
                 signal=lambda kind, ev, eid: holder["s"].signal(kind, ev, eid), stop_event=threading.Event(),
                 wall_timeout_s=wall_timeout_s, mock_scenarios=mock_scenarios or {}, name_prefix=prefix)

    def episode_fn(item):
        t, c, k = item
        rec, st = EP.run_episode(t, c, k, ctx, stage=STAGE, tag=tag)
        if rec:
            cc = rec.get("cc") or {}
            st = f"{st} stop={rec['stop_reason']} turns={rec['turns']} fixed={rec['fixed']} " \
                 f"cost=${cc.get('total_cost_usd')} wall={cc.get('wall_s')}s util_5h={cc.get('util_5h')} " \
                 f"util_7d={cc.get('util_7d')} hooks={cc.get('hook_records')}/{cc.get('tool_uses')}"
        return st

    s = Scheduler([((t, c, k), eid) for t, c, k, eid in todo_items], episode_fn, serial=serial,
                  log_path=rdir / "scheduler.jsonl", stop_file=sp, scale=scale, kill=lambda: E.kill_agents(prefix),
                  window=window)
    ctx.stop_event = s.stop_event
    holder["s"] = s
    if install_signals:
        def on_sig(signum, frame):
            print(f"[claude8] signal {signum}: killing agent containers", flush=True)
            s.abort.set()
            E.kill_agents(prefix)

        signal.signal(signal.SIGINT, on_sig)
        signal.signal(signal.SIGTERM, on_sig)
    out = s.run()
    print(f"[claude8] finished: {len(out['results'])} ended, not started {len(out['not_started'])}, "
          f"stop={out['stopped']}", flush=True)
    out["exit_code"] = 3 if out["stopped"] else 130 if s.abort.is_set() else 0
    return out


if __name__ == "__main__":
    sys.exit(main())

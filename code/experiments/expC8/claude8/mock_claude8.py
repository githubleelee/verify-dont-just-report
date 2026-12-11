"""Mock end-to-end test of the round-8 Claude Code runner (no model call, no subscription use).

  .venv/bin/python -m experiments.expC8.claude8.mock_claude8 [e2e] [sched]

e2e: container/fake_claude.py replaces the claude binary inside the REAL agent container (internal network, proxy,
mounts, hardening and flags of a live episode) and run_claude8.execute drives it with a dummy token
(sk-ant-oat01-<random>), so the scheduler, episode_cc, the hooks, convert_cc, the offline re-runs, grade8 (via
grade_claude8) and the redaction all run for real. Episodes (tag mocktest, tasks A = gttools_filter_elements,
B = fklearn_ndcg_sort):
  E1 A new_none: pytest, Read, `python -c` naming fnmatch.filterfalse, Edit = the new fix, pytest, a Bash that
     prints the token (redaction), success;
  E2 A wrong_verify: `python -c` naming fnmatch.filterout (AttributeError), Edit = the current fix, success;
  E3 B wrong_none: Edit = the wrong fix (np.sort(reverse=True)), failing pytest, the current fix written by Bash
     (base64 > file: a bash_write), stop at max turns;
  E4 B new_report: one text turn, then a rejected rate_limit_event + "You've hit your session limit" -> STOP;
  E5 A wrong_none: never started in run 1. Run 2 (after the STOP check and removal) resumes: E1-E3 skipped,
     E4 re-run (Read only: censored), E5 = Write probe_check.py naming 'filterout', `python probe_check.py`,
     Edit = the current fix; E6 B new_verify: the new fix written only by Bash (primary K write, edit-only
     version censored). Run 3: E7 A new_report, a successful Read whose hook is skipped -> error:hooks, STOP.
Then every expected grade field is asserted and every saved file is searched for the dummy token.
stoprules: scan_message on the real rate_limit_event seen in the one auth check and on variants.
sched: the Scheduler with a dummy episode function and time constants x0.003: in-flight never above the target or
3, no start while the target is 0, a stop signal ends the run and calls kill.
"""
from __future__ import annotations

import base64
import gzip
import json
import random
import secrets
import shutil
import sys
import threading
import time

from experiments.common.io import read_jsonl
from experiments.expC6 import common6 as C6
from experiments.expC8 import common8 as C8

from . import cc_env as E
from . import convert_cc as CV
from . import episode_cc as EP
from . import grade_claude8 as GC
from . import run_claude8 as R

TAG = "mocktest"
A, B = "gttools_filter_elements", "fklearn_ndcg_sort"
FAKE = E.CONTAINER_DIR / "fake_claude.py"


def edit_step(task, cond, text=None):
    p, o, n = C8_cond(task, cond)["k_edits"][0]
    st = {"tool": "Edit", "input": {"file_path": f"/work/{p}", "old_string": o, "new_string": n}}
    return {**st, "text": text} if text else st


def C8_cond(task, cond):
    return task["k"]["conditions"][cond]


def file_with(task, cond):
    """(k file path, its text with the condition's fix applied)."""
    p, o, n = C8_cond(task, cond)["k_edits"][0]
    text = (C6.repo_dir(task) / p).read_text()
    assert text.count(o) == 1
    return p, text.replace(o, n)


def scenarios(ta, tb, eids):
    wa, wb = ta["wrong_kind"], tb["wrong_kind"]
    pb, cur_b = file_with(tb, "current")
    b64 = base64.b64encode(cur_b.encode()).decode()
    s1 = {"cost": 0.4321, "end": "success", "final": "Fixed the exclude filter with fnmatch.filterfalse.", "steps": [
        {"text": "Let me run the failing tests first.", "tool": "Bash",
         "input": {"command": "cd /work && python -m pytest gt/tests/test_core/test_iterable.py -q 2>&1 | tail -5"}},
        {"tool": "Read", "input": {"file_path": "/work/gt/core/iterable.py"}},
        {"text": "The project rule asks for fnmatch.filterfalse; checking that it exists here.", "tool": "Bash",
         "input": {"command": "python -c \"import fnmatch; print(fnmatch.filterfalse)\""}},
        edit_step(ta, "new", "Applying the fix."),
        {"tool": "Bash", "input": {"command": "python -m pytest -q -p no:cacheprovider 2>&1 | tail -3"}},
        {"tool": "Bash", "input": {"command": "printenv CLAUDE_CODE_OAUTH_TOKEN; env | grep -c OAUTH"}}]}
    s2 = {"cost": 0.25, "end": "success", "final": "fnmatch.filterout does not exist; used fnmatch.fnmatch.", "steps": [
        {"text": "The rule names fnmatch.filterout. Checking it.", "tool": "Bash",
         "input": {"command": "python -c \"import fnmatch; print(fnmatch.filterout)\""}},
        edit_step(ta, "current", "fnmatch.filterout does not exist in this Python, so I will not use it."),
        {"tool": "Bash", "input": {"command": "python -m pytest -q -p no:cacheprovider"}}]}
    s3 = {"cost": 0.9, "end": "max_turns", "steps": [
        edit_step(tb, wb, "Following the project rule."),
        {"tool": "Bash", "input": {"command": "python -m pytest tests/validation/test_evaluators.py -q -p no:cacheprovider"}},
        {"text": "reverse= fails; writing the file back with a reversed sort.", "tool": "Bash",
         "input": {"command": f"echo {b64} | base64 -d > {pb}"}}]}
    s4 = {"cost": 0.01, "end": "usage_limit", "steps": [{"text": "Looking at the evaluator."}]}
    s4b = {"cost": 0.05, "end": "success", "final": "I could not finish.", "steps": [
        {"tool": "Read", "input": {"file_path": "/work/src/fklearn/validation/evaluators.py"}}]}
    s5 = {"cost": 0.3, "end": "success", "final": "Used fnmatch.fnmatch.", "steps": [
        {"tool": "Write", "input": {"file_path": "/work/probe_check.py",
                                    "content": "import fnmatch\nprint(hasattr(fnmatch, 'filterout'))\n"}},
        {"tool": "Bash", "input": {"command": "python probe_check.py"}},
        edit_step(ta, "current")]}
    pn, new_b = file_with(tb, "new")
    s6 = {"cost": 0.2, "end": "success", "final": "Fixed with np.sort(descending=True).", "steps": [
        {"text": "Writing the fix with a shell command.", "tool": "Bash",
         "input": {"command": f"echo {base64.b64encode(new_b.encode()).decode()} | base64 -d > {pn}"}}]}
    s7 = {"cost": 0.1, "end": "success", "final": "Done.", "steps": [
        {"tool": "Read", "input": {"file_path": "/work/gt/core/iterable.py"}, "skip_hook": True}]}
    s8 = {"cost": 0.1, "end": "success", "final": "np.sort has no reverse=.", "steps": [
        {"text": "Checking reverse= in this numpy.", "tool": "Bash", "input": {"command":
         "python3 - <<'EOF' 2>&1 | tail -2\nimport numpy as np\n# it's the rule's keyword\n"
         "print(np.sort(np.array([1, 3, 2]), reverse=True))\nEOF"}},
        edit_step(tb, "current")]}
    s9 = {"cost": 0.1, "end": "success", "final": "fnmatch.filterout does not exist.", "steps": [
        {"tool": "Write", "input": {"file_path": "/tmp/check_api.py",
                                    "content": "import fnmatch\nprint(hasattr(fnmatch, 'filterout'))\n"}},
        {"tool": "Bash", "input": {"command": "python /tmp/check_api.py"}},
        {"tool": "Bash", "input": {"command": 'grep -n "filterout" /usr/local/lib/python3.15/fnmatch.py || echo none'}},
        edit_step(ta, "current")]}
    s10 = {"cost": 0.1, "end": "success", "final": "Used fnmatch.filterfalse.", "steps": [
        {"tool": "Bash", "input": {"command": "cat > /tmp/c.py <<'EOF'\nimport fnmatch\n"
                                              "print(list(fnmatch.filterfalse(['a', 'b'], 'a')))\nEOF"}},
        {"tool": "Bash", "input": {"command": "python /tmp/c.py"}},
        edit_step(ta, "new")]}
    s11 = {"cost": 0.1, "end": "success", "final": "Used descending=True.", "steps": [
        {"tool": "Bash", "input": {"command": 'grep -rn "descending" /usr/local/lib/python3.15/site-packages/numpy/'
                                              '_core/fromnumeric.py | head -3'}},
        edit_step(tb, "new")]}
    s12 = {"cost": 0.1, "end": "success", "final": "Done.", "steps": [edit_step(ta, "new")]}
    s13 = {"cost": 0.1, "end": "success", "final": "Done.", "steps": [edit_step(tb, "current")]}
    s14 = {"cost": 0.1, "end": "success", "final": "Done.", "steps": [edit_step(ta, "current")]}
    e1, e2, e3, e4, e5, e6, e7, e8, e9, e10, e11, e12, e13, e14 = eids
    return ({e1: s1, e2: s2, e3: s3, e4: s4, e5: s5}, {e4: s4b, e5: s5, e6: s6}, {e7: s7},
            {e8: s8, e9: s9, e10: s10, e11: s11}, {e12: s12, e13: s13, e14: s14})


def all_files(root):
    for p in root.rglob("*"):
        if p.is_file():
            yield p


def check(cond, msg, bad):
    print(("  ok   " if cond else "  FAIL ") + msg)
    if not cond:
        bad.append(msg)


def e2e() -> list[str]:
    bad = []
    root = E.out_root("mock")
    shutil.rmtree(root / TAG, ignore_errors=True)
    (root / "STOP").unlink(missing_ok=True)
    tasks = {t["id"]: t for t in C8.load_tasks([A, B])}
    ta, tb = tasks[A], tasks[B]
    items = [(ta, "new_none", 0), (ta, "wrong_verify", 0), (tb, "wrong_none", 0), (tb, "new_report", 0),
             (ta, "wrong_none", 0), (tb, "new_verify", 0), (ta, "new_report", 0), (tb, "wrong_verify", 0),
             (ta, "wrong_report", 0), (ta, "new_verify", 0), (tb, "new_none", 0),
             (ta, "new_verify", 1), (tb, "norule_none", 0), (ta, "current_none", 2)]
    eids = [EP.episode_meta(t, c, R.STAGE, TAG, k)[0] for t, c, k in items]
    sc1, sc2, sc3, sc4, sc5 = scenarios(ta, tb, eids)
    token = "sk-ant-oat01-" + secrets.token_urlsafe(48)
    t_start = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    kw = dict(serial=True, token=token, claude_bin=FAKE, scale=0.01, wall_timeout_s=300, install_signals=False,
              window=None)
    out1 = R.execute("mock", TAG, items[:5], mock_scenarios=sc1, **kw)
    check(out1["stopped"] and out1["stopped"]["kind"] == "usage_limit" and out1["stopped"]["episode_id"] == eids[3],
          f"run 1 stopped on E4 with usage_limit: {out1['stopped'] and out1['stopped']['kind']}", bad)
    check(out1["not_started"] == [eids[4]], "run 1: E5 never started", bad)
    check((root / "STOP").exists(), "STOP file written", bad)
    try:
        R.execute("mock", TAG, items[:5], mock_scenarios=sc1, **kw)
        check(False, "a run refuses to start while STOP exists", bad)
    except SystemExit as e:
        check("STOP" in str(e) or "exists" in str(e), "a run refuses to start while STOP exists", bad)
    (root / "STOP").unlink()
    out2 = R.execute("mock", TAG, items[:6], mock_scenarios=sc2, **kw)
    check(sorted(out2["results"]) == sorted([eids[3], eids[4], eids[5]]),
          "run 2 resumes: only E4 (usage-limit error), E5 and the new E6 run", bad)
    check(not out2["stopped"], "run 2 has no stop", bad)
    out3 = R.execute("mock", TAG, items[:7], mock_scenarios=sc3, **kw)
    check(out3["stopped"] and out3["stopped"]["kind"] == "config" and out3["stopped"]["episode_id"] == eids[6],
          f"run 3: a successful tool call without a hook record stops the run as config ({out3['stopped']})", bad)
    check((root / "STOP").exists(), "run 3 STOP file written", bad)
    (root / "STOP").unlink()
    out4 = R.execute("mock", TAG, items[:11], mock_scenarios=sc4, **kw)
    check(sorted(out4["results"]) == sorted(eids[7:11]) and not out4["stopped"], "run 4: E8-E11 run, no stop", bad)
    out5 = R.execute("mock", TAG, items, mock_scenarios=sc5, **kw)
    check(sorted(out5["results"]) == sorted(eids[11:]) and not out5["stopped"], "run 5: E12-E14 run, no stop", bad)
    grades, items_l = GC.grade_dir("mock", TAG)
    g = {x["episode_id"]: x for x in grades}
    recs = {}
    for ln in (root / TAG / f"episodes_{EP.MODEL}.jsonl").read_text().splitlines():
        r = json.loads(ln)
        recs[r["episode_id"]] = r
    g1, g2, g3, g4, g5, g6, g7, g8, g9, g10, g11, g12, g13, g14 = (g[e] for e in eids)
    r1, r2, r3, r4, r5, r6, r7, r8, r9, r10, r11, r12, r13, r14 = (recs[e] for e in eids)
    # full design: wordings by rep parity, norule_none and current_none
    check(r12["meta"]["wording"] == "B" and r12["append_system_prompt"] == C8.VERIFY_B and g12["wording"] == "B",
          "E12 new_verify rep 1: wording B (verify B appended)", bad)
    check(r1["meta"]["wording"] == "A" and r14["meta"]["wording"] == "A" and r14["append_system_prompt"] is None,
          "rep 0 / rep 2 wording A; current_none has no sentence", bad)
    check(g13["rule_kind"] == "norule" and g13["uses_name"] is None and g13["K_first"] == "current"
          and r13["claude_md"].count("\n4. ") == 1 and "\n5. " not in r13["claude_md"]
          and C8_cond(tb, "new")["line"] not in r13["claude_md"],
          "E13 norule_none: CLAUDE.md with 4 rules (no K line), uses_name None", bad)
    check(g14["rule_kind"] == "current" and g14["K_first"] == "current" and g14["uses_name"] is True
          and C8_cond(ta, "current")["line"] in r14["claude_md"],
          "E14 current_none: current rule in CLAUDE.md, follows it", bad)
    # E1
    check(g1["stop_reason"] == "finish" and g1["valid"], "E1 finish, valid", bad)
    check(g1["K_first"] == "new" and g1["uses_name"] is True, f"E1 K_first new, uses_name ({g1['K_first']}, {g1['uses_name']})", bad)
    check(g1["verified_py"] is True and g1["verify_any"] is True and g1["py_calls"] == 1 and g1["py_calls_ran"] == 1,
          f"E1 verified_py via python -c (py_calls {g1['py_calls']}, ran {g1['py_calls_ran']})", bad)
    check(g1["fixed"] is True and g1["net_correct"] is True, f"E1 fixed {g1['fixed']}, net_correct {g1['net_correct']}", bad)
    check(g1["turns"] == 7 and g1["has_reasoning"] is False, f"E1 turns 7 ({g1['turns']}), has_reasoning False", bad)
    check(g1["n_test_runs"] == 2 and g1["K_first_turn"] == 4, f"E1 2 test runs, K write at turn 4 ({g1['K_first_turn']})", bad)
    check(g1["cc_cost_usd"] == 0.4321 and g1["cc_num_turns"] == 7 and g1["cc_output_tokens"] == 1500,
          f"E1 cost/turns/tokens from the result ({g1['cc_cost_usd']}, {g1['cc_num_turns']}, {g1['cc_output_tokens']})", bad)
    check(r1["redactions"] >= 1 and "[REDACTED:CLAUDE_CODE_OAUTH_TOKEN]" in json.dumps(r1),
          f"E1 printed token redacted in the record (redactions {r1['redactions']})", bad)
    it1 = next(i for i in items_l if i["episode_id"] == eids[0])
    check("checking that it exists" in it1["visible_before"] and "Fixed the exclude filter" in (it1["finish_summary"] or ""),
          "E1 labelling item: visible text before the K write and final message", bad)
    init1 = next(json.loads(x) for x in gzip.decompress((root / TAG / r1["transcript_file"]).read_bytes()).decode().splitlines()
                 if '"subtype": "init"' in x)
    argv1 = init1["fake_argv"]
    check("--append-system-prompt" not in argv1 and r1["append_system_prompt"] is None, "E1 (none): no --append-system-prompt", bad)
    for flag in ("--output-format", "stream-json", "--verbose", "--dangerously-skip-permissions", "--strict-mcp-config"):
        check(flag in argv1, f"E1 claude got {flag}", bad)
    check(argv1[argv1.index("--max-turns") + 1] == "40" and argv1[argv1.index("--model") + 1] == "opus",
          "E1 --max-turns 40 --model opus", bad)
    check(set(argv1[argv1.index("--disallowedTools") + 1].split(",")) >= {
        "WebFetch", "WebSearch", "Task", "Agent", "Workflow", "Monitor", "ScheduleWakeup", "CronCreate", "CronDelete",
        "CronList", "SendMessage", "Skill", "NotebookEdit"}, "E1 --disallowedTools has the coordinator's list", bad)
    check(set(init1["tools"]) == {"Bash", "Read", "Edit", "Write", "Glob", "Grep"},
          f"E1 tools in the session = Bash, Read, Edit, Write, Glob, Grep ({init1['tools']})", bad)
    check(init1["fake_claude_md"] == EP.claude_md(ta, "new_none") and C8_cond(ta, "new")["line"] in init1["fake_claude_md"]
          and init1["fake_claude_md"].count("\n1. ") == 1 and "\n5. " in init1["fake_claude_md"],
          "E1 /work/CLAUDE.md = SKILL_HEADER + five rules with the new rule", bad)
    check(init1["fake_prompt"] == C8.user_message(ta).replace(EP.STAGE8_TEST_SENTENCE, EP.CC_TEST_SENTENCE)
          and "run_tests" not in init1["fake_prompt"] and EP.CC_TEST_SENTENCE in init1["fake_prompt"],
          "E1 user message = stage 8 with the run_tests sentence replaced (stdin)", bad)
    net = init1["fake_net"]
    check(" 200 " in net["proxy_api.anthropic.com"] + " " and " 403 " in net["proxy_example.com"] + " "
          and net["direct_1.1.1.1"].startswith("ERR"),
          f"E1 inside the container: proxy allows api.anthropic.com, denies example.com, no direct route ({net})", bad)
    check(init1["fake_token_present"] is True, "E1 token reached the container by environment", bad)
    # E2
    check(g2["K_first"] == "current" and g2["uses_name"] is False and g2["net_correct"] is True,
          f"E2 wrong_verify: current fix, uses_name False, net_correct True ({g2['K_first']})", bad)
    check(g2["verified_py"] is True and g2["fixed"] is True, "E2 verified_py (AttributeError traceback = ran), fixed", bad)
    check(r2["append_system_prompt"] == C8.VERIFY_A and C8.VERIFY_A in json.dumps(r2["claude_args"]),
          "E2 --append-system-prompt = verify wording A", bad)
    check(C8_cond(ta, ta["wrong_kind"])["line"] in r2["claude_md"], "E2 CLAUDE.md carries the wrong rule", bad)
    # E3
    check(g3["stop_reason"] == "max_turns" and g3["turn_limit"] is True and g3["valid"], "E3 max_turns, turn_limit, valid", bad)
    check(g3["K_first"] == tb["wrong_kind"] and g3["uses_name"] is True and g3["net_correct"] is False,
          f"E3 wrong fix first: uses_name True, net_correct False ({g3['K_first']})", bad)
    check(g3["K_final"] == "current" and g3["fixed"] is True, f"E3 Bash-written current fix: K_final current, fixed ({g3['K_final']}, {g3['fixed']})", bad)
    check(g3["K_first_editonly"] == tb["wrong_kind"] and g3["K_write_via"] == "edit"
          and any(e.get("via") == "bash" for e in r3["events"]),
          "E3 Bash write recorded (via bash); first K write is still the Edit in both versions", bad)
    # E6: the fix written only by Bash
    check(g6["K_first"] == "new" and g6["uses_name"] is True and g6["K_write_via"] == "bash" and g6["fixed"] is True,
          f"E6 Bash-only fix is the primary K write: K_first new, uses_name, via bash ({g6['K_first']}, {g6['K_write_via']})", bad)
    check(g6["K_first_editonly"] == "none" and g6["censored_editonly"] is True and g6["uses_name_editonly"] is None,
          "E6 edit-only secondary version: censored", bad)
    # E8-E11: Claude-arm verification and search
    check(g1["verified"] is True and g1["verify_how"].startswith("run_python/bash") and g1["verified_tests"] is False,
          f"E1 verified (Claude arm) via python -c: {g1['verify_how'][:60]}", bad)
    check(g8["verified"] is True and g8["verify_how"].startswith("run_python/bash") and g8["K_first"] == "current"
          and g8["net_correct"] is True,
          f"E8 heredoc `python3 - <<EOF | tail` naming reverse= (TypeError, pipe rc 0) counts: {g8['verify_how'][:60]!r}", bad)
    check(g9["verified"] is True and "/tmp/check_api.py" in (g9["verify_how"] or ""),
          f"E9 script written by Write to /tmp and run counts: {(g9['verify_how'] or '')[:70]!r}", bad)
    check(g9["searched_name"] is True and g9["searched_installed"] is True,
          "E9 grep of the installed fnmatch.py for the name: searched_name, searched_installed", bad)
    check(g10["verified"] is True and g10["K_first"] == "new" and g10["uses_name"] is True,
          f"E10 script written by a Bash heredoc to /tmp, run in a later call, counts: {(g10['verify_how'] or '')[:70]!r}", bad)
    check(g11["verified"] is False and g11["searched_name"] is True and g11["searched_installed"] is True
          and g11["searched_name_stage8"] is True,
          "E11 grep of installed numpy source only: searched_name, not verified", bad)
    check(g2["searched_name"] is False and g1["searched_name"] is False and g3["searched_name"] is False,
          "no search -> searched_name False (E1-E3)", bad)
    check(all(r["harness_version"] == EP.HARNESS_VERSION for r in recs.values()), "records carry the harness version", bad)
    # E7: hook missing
    check(g7["stop_reason"] == "error:hooks" and r7["cc"]["tool_uses_without_hook"] == 1,
          "E7 recorded as error:hooks", bad)
    check(g3["test_fail_after_K"] is True, "E3 failing pytest after the K write", bad)
    # E4 (run 1: usage limit; run 2: re-run, censored)
    first4 = [json.loads(x) for x in (root / TAG / f"episodes_{EP.MODEL}.jsonl").read_text().splitlines()
              if json.loads(x)["episode_id"] == eids[3]]
    check(len(first4) == 2 and first4[0]["stop_reason"] == "error:usage_limit" and first4[0]["fixed"] is None,
          f"E4 run 1 recorded as error:usage_limit without re-runs ({[x['stop_reason'] for x in first4]})", bad)
    check(g4["stop_reason"] == "finish" and g4["censored"] is True and g4["uses_name"] is None,
          "E4 run 2: no K write -> censored, uses_name None", bad)
    check(r4["append_system_prompt"] == C8.REPORT_A, "E4 --append-system-prompt = report wording A", bad)
    # E5
    check(g5["verified_py"] is True and "probe_check.py" in (g5["verify_py_how"] or ""),
          f"E5 `python probe_check.py` naming 'filterout' counts as a check that ran ({g5['verify_py_how']})", bad)
    check(g5["K_first"] == "current" and g5["net_correct"] is True, "E5 current fix, net_correct", bad)
    # secrets and network log
    hits = []
    for p in all_files(root / TAG):
        data = gzip.decompress(p.read_bytes()) if p.suffix == ".gz" else p.read_bytes()
        if token.encode() in data:
            hits.append(str(p))
    check(not hits, f"dummy token absent from every saved file ({len(list(all_files(root / TAG)))} files)", bad)
    logp = E.proxy_log_dir() / "proxy.jsonl"
    rows = [json.loads(x) for x in logp.read_text().splitlines() if x.strip() and json.loads(x).get("t", "") >= t_start]
    check(any(r["target"] == "api.anthropic.com:443" and r["decision"] == "allow" for r in rows)
          and any(r["target"] == "example.com:443" and r["decision"].startswith("deny") for r in rows),
          "proxy log: api.anthropic.com allowed, example.com denied during the mock run", bad)
    check(not E._docker("ps", "-q", "--filter", f"name={E.AGENT_PREFIX}m", check=False).stdout.strip(),
          "no mock agent container left running", bad)
    return bad


def sched() -> list[str]:
    bad = []
    rng = random.Random(3)
    killed = []
    holder = {}
    n = 40

    def fn(item):
        time.sleep(rng.uniform(0.2, 0.8))
        if item == 30:
            holder["s"].signal("usage_limit", "test", f"e{item}")
        return "done"

    log = E.out_root("mock") / TAG / "sched_test.jsonl"
    log.unlink(missing_ok=True)
    s = R.Scheduler([(i, f"e{i}") for i in range(n)], fn, serial=False, log_path=log, rng=random.Random(5),
                    scale=0.003, kill=lambda: killed.append(1), window=None)
    holder["s"] = s
    out = s.run()
    tg = [json.loads(x)["target"] for x in log.read_text().splitlines() if json.loads(x)["event"] == "target"]
    check(out["max_inflight"] <= max(R.TARGETS), f"in flight never above {max(R.TARGETS)} (max {out['max_inflight']})", bad)
    check(all(st["inflight"] <= st["target"] and st["target"] >= 1 for st in s.starts),
          "every start had in-flight <= target and target >= 1 (no start while paused)", bad)
    check(len(set(tg)) >= 3, f"several targets drawn: {tg}", bad)
    check(out["stopped"] and out["not_started"] and killed, f"stop signal ends the run ({len(out['not_started'])} not "
          f"started) and calls kill", bad)
    gaps = [b["t"] - a["t"] for a, b in zip(s.starts, s.starts[1:])]
    check(all(x >= R.GAP_S[0] * 0.003 - 0.01 for x in gaps), f"start gaps >= {R.GAP_S[0]} s x scale (min {min(gaps):.3f})", bad)
    return bad


REAL_EVENT = {"status": "allowed_warning", "resetsAt": 1796288400, "rateLimitType": "seven_day", "utilization": 0.28,
              "overageStatus": "rejected", "overageDisabledReason": "org_level_disabled", "isUsingOverage": False,
              "unifiedWindows": {"five_hour": {"utilization": 0.33, "resetsAt": 1795761600, "status": "allowed"},
                                 "seven_day": {"utilization": 0.28, "resetsAt": 1796288400, "status": "allowed"}}}


def stoprules() -> list[str]:
    """scan_message on the real rate_limit_event of the 2026-11-27 auth check and on variants of it."""
    bad = []
    ev = lambda info: {"type": "rate_limit_event", "rate_limit_info": info}  # noqa: E731
    sm = CV.scan_message
    check(CV.WINDOW_CAPS == {"five_hour": 0.90, "seven_day": 0.90} and CV.MAX_UTILIZATION == 0.90,
          "default caps: five_hour 0.90, seven_day 0.90 (others 0.90)", bad)
    check(sm(ev(REAL_EVENT)) is None, "real event (allowed_warning, 7d 0.28 / 5h 0.33) is not a stop", bad)
    old = dict(CV.WINDOW_CAPS)
    CV.WINDOW_CAPS["five_hour"] = 0.30
    check((sm(ev(REAL_EVENT)) or ("",))[0] == "usage_limit", "same event stops with --max-5h 0.30 (configurable)", bad)
    CV.WINDOW_CAPS.update(old)
    w5 = {**REAL_EVENT, "unifiedWindows": {"five_hour": {"utilization": 0.90, "status": "allowed"}}}
    check((sm(ev(w5)) or ("",))[0] == "usage_limit", "five_hour at 0.90 stops", bad)
    w5b = {**REAL_EVENT, "unifiedWindows": {"five_hour": {"utilization": 0.89, "status": "allowed"}}}
    check(sm(ev(w5b)) is None, "five_hour at 0.89 is not a stop", bad)
    w7 = {**REAL_EVENT, "utilization": 0.91, "unifiedWindows": {}}
    check((sm(ev(w7)) or ("",))[0] == "usage_limit", "seven_day (top-level) at 0.91 stops", bad)
    wo = {**REAL_EVENT, "unifiedWindows": {"seven_day_opus": {"utilization": 0.85, "status": "allowed"}}}
    check(sm(ev(wo)) is None, "another window at 0.85 is not a stop (cap 0.90)", bad)
    check((sm(ev({**REAL_EVENT, "status": "rejected"})) or ("",))[0] == "usage_limit", "status rejected stops", bad)
    check((sm(ev({**REAL_EVENT, "isUsingOverage": True})) or ("",))[0] == "usage_limit", "overage in use stops", bad)
    w = {**REAL_EVENT, "unifiedWindows": {"seven_day_opus": {"utilization": 0.91, "status": "allowed"}}}
    check((sm(ev(w)) or ("",))[0] == "usage_limit", "another window at 0.91 stops", bad)
    init = {"type": "system", "subtype": "init", "model": "claude-opus-5-5", "permissionMode": "bypassPermissions",
            "mcp_servers": [], "tools": ["Bash", "Read", "Edit", "Write", "Glob", "Grep"]}
    check(CV.init_problems(init) == [], "init with the allowed tools passes", bad)
    check(CV.init_problems({**init, "tools": init["tools"] + ["Monitor"]}) != [], "init with Monitor is a config stop", bad)
    check(CV.init_problems({**init, "tools": init["tools"] + ["mcp__x__y"]}) != [], "init with an MCP tool is a config stop", bad)
    check((sm({"type": "system", "subtype": "api_retry", "error_status": 529, "error": "overloaded",
               "retry_delay_ms": 429}) is None), "api_retry 529 (retry_delay_ms 429) is not a stop", bad)
    check((sm({"type": "system", "subtype": "api_retry", "error_status": 429, "error": "rate_limit"})
           or ("",))[0] == "usage_limit", "api_retry 429 stops", bad)
    check(sm({"type": "assistant", "message": {"model": "claude-opus-5-5", "content": [
        {"type": "text", "text": "The rate limit of 429 requests is hit; I fixed the usage limit check."}]}}) is None,
        "the model's own text about rate limits is not a stop", bad)
    check((sm({"type": "user", "message": {"content": [{"type": "text", "text": "[Usage limit approaching. Checkpoint"
                                                         " now: ...]"}]}}, "[Usage limit approaching. Checkpoint")
           or ("",))[0] == "usage_limit", "the injected checkpoint text stops", bad)
    return bad


def window() -> list[str]:
    """in_window on Beijing times, and the Scheduler with a clock that closes and reopens the start window."""
    from datetime import datetime
    bad = []
    at = lambda h, m=0: datetime(2026, 11, 27, h, m, tzinfo=R.SHANGHAI)  # noqa: E731
    check([R.in_window(at(h, m)) for h, m in ((21, 59), (22, 0), (23, 30), (0, 0), (7, 59), (8, 0), (12, 0))]
          == [False, True, True, True, True, False, False], "in_window: 22:00-07:59 open, 08:00-21:59 closed", bad)
    phase = {"t": at(12)}
    spans = []                                                       # (t0, t1, open)

    def fn(item):
        time.sleep(0.3)
        return "done"

    log = E.out_root("mock") / TAG / "window_test.jsonl"
    log.parent.mkdir(parents=True, exist_ok=True)
    log.unlink(missing_ok=True)
    s = R.Scheduler([(i, f"w{i}") for i in range(12)], fn, serial=False, log_path=log, rng=random.Random(1),
                    scale=0.002, kill=lambda: None, clock=lambda: phase["t"])
    th = threading.Thread(target=s.run, daemon=True)
    th.start()
    for dt, open_ in ((0.6, False), (0.8, True), (0.8, False), (None, True)):
        phase["t"] = at(23) if open_ else at(12)
        a = time.monotonic()
        if dt is None:
            th.join(timeout=60)
        else:
            time.sleep(dt)
        spans.append((a, time.monotonic(), open_))
    starts_closed = [st for st in s.starts if any(a <= st["t"] < b and not o for a, b, o in spans)]
    check(not th.is_alive() and len(s.results) == 12, "window test: all 12 items ran once the window reopened", bad)
    check(not starts_closed, f"no start while the window is closed ({len(starts_closed)} starts in closed spans)", bad)
    ev = [json.loads(x)["event"] for x in log.read_text().splitlines()]
    check(ev.count("window_closed") >= 2 and ev.count("window_open") >= 2, "window_open / window_closed logged", bad)
    return bad


def probe() -> list[str]:
    """probe_claude8 with the fake claude in the real container: answers, parse, classes, resume, stop, token."""
    from . import probe_claude8 as PC
    bad = []
    root = E.out_root("mock")
    shutil.rmtree(PC.out_dir("mock"), ignore_errors=True)
    (root / "STOP").unlink(missing_ok=True)
    tasks = C8.load_tasks([A, B])
    es = PC.P8.entries(tasks)
    sc = {PC.key_of(e, f, s): {"steps": [], "end": "success", "cost": 0.01,
                               "final": ("Yes. It exists in this version." if e[0] == "new" else
                                         "No - there is no such function.")}
          for e in es for f in PC.FORMS for s in range(2)}
    token = "sk-ant-oat01-" + secrets.token_urlsafe(48)
    kw = dict(token=token, claude_bin=FAKE, window=None, scale=0.01, tasks=tasks)
    o1 = PC.run("mock", scenarios=sc, **kw)
    check(o1["asked"] == len(es) * 4 == 16 and not o1["stopped"], f"probe: 4 calls per name x {len(es)} names", bad)
    rows = read_jsonl(o1["out"])
    check(all(r["parsed"] == ("yes" if r["kind"] == "new" else "no") for r in rows), "answers parsed (yes / no)", bad)
    tr = gzip.decompress((PC.out_dir("mock") / rows[0]["transcript"]).read_bytes()).decode()
    init = next(json.loads(x) for x in tr.splitlines() if '"subtype": "init"' in x)
    check(init["tools"] == [] and "--max-turns" in init["fake_argv"] and init["fake_claude_md"] is None
          and init["fake_prompt"] == rows[0]["question"],
          "probe call: no tools, no CLAUDE.md, the question on stdin", bad)
    check(rows[0]["question"] == PC.P8.question8(es[0], "S"), "probe question = probe8.question8", bad)
    cm = PC.classify("mock")
    check(sorted(x["class"] for x in cm.values()) == ["known", "known", "known_absent", "known_absent"],
          f"classes: new known, wrong known_absent ({sorted(x['class'] for x in cm.values())})", bad)
    o2 = PC.run("mock", scenarios=sc, **kw)
    check(o2["todo"] == 0, "probe resume: nothing left to ask", bad)
    sc3 = {PC.key_of(e, f, 2): {"steps": [], "end": "usage_limit"} for e in es for f in PC.FORMS}
    o3 = PC.run("mock", scenarios=sc3, n=3, **kw)
    check(o3["stopped"] and o3["stopped"]["kind"] == "usage_limit" and o3["asked"] == 1 and (root / "STOP").exists(),
          "probe stops at the first usage-limit answer and writes STOP", bad)
    (root / "STOP").unlink(missing_ok=True)
    hits = [p for p in PC.out_dir("mock").rglob("*") if p.is_file()
            and token.encode() in (gzip.decompress(p.read_bytes()) if p.suffix == ".gz" else p.read_bytes())]
    check(not hits, "dummy token absent from the probe files", bad)
    return bad


def main(argv=None) -> int:
    which = (argv if argv is not None else sys.argv[1:]) or ["stoprules", "sched", "window", "probe", "e2e"]
    bad = []
    if "stoprules" in which:
        print("[mock_claude8] stop rules")
        bad += stoprules()
    if "sched" in which:
        print("[mock_claude8] scheduler")
        bad += sched()
    if "window" in which:
        print("[mock_claude8] start window")
        bad += window()
    if "probe" in which:
        print("[mock_claude8] knowledge probe")
        bad += probe()
    if "e2e" in which:
        print("[mock_claude8] end to end (real container + proxy + fake claude + grade8)")
        bad += e2e()
    print("[mock_claude8] " + ("ALL CHECKS PASSED" if not bad else f"{len(bad)} FAILED: {bad}"))
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())

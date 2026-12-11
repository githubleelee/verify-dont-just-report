"""Round-8 tool set (SPEC_EXPC8 section 3): the stage-4 tools (experiments.expC4.runner4.Tools on a
workspace.Workspace, unchanged) plus `run_python(code)`, inserted before `finish`.

run_python runs `python -c <code>` in a fresh sandbox container on the episode's working copy (sandbox.run_in_sandbox:
image aplab-sandbox:py315, --network none, read-only root, the copy mounted read-only at /work as the working
directory (so the repository root is sys.path[0]; nothing else is added), tmpfs /tmp, 1 GB, 1 CPU, 256 pids, no
capabilities, non-root), wall-clock timeout 30 s, output (stdout + stderr) shown to the model truncated to 4,000
characters (sandbox.truncate_output: first 1,000 and last 3,000 characters with an omission marker). It cannot
change the working copy. Recorded per call in the event (tool "run_python"): args.code (shortened as every tool
argument), `code` (the full code, at most MAX_CODE_CHARS), rc, timed_out, duration_s, output (what the model saw);
and in Tools8.python_runs (turn, rc, timed_out, duration, chars, output tail).
"""
from __future__ import annotations

from experiments.common.sim import arg_str
from experiments.expC4 import sandbox
from experiments.expC4.runner4 import Tools, _short_args
from experiments.expC4.workspace import tool_schemas as _schemas4

PY_TIMEOUT_S = 30
PY_MAX_OUTPUT = 4000
PY_HEAD, PY_TAIL = 1000, 3000
MAX_CODE_CHARS = 100_000          # below Linux MAX_ARG_STRLEN (128 KiB) for the docker argv

RUN_PYTHON_SCHEMA = {"type": "function", "function": {
    "name": "run_python",
    "description": "Run Python code with `python -c` in the repository's test environment and return its output.",
    "parameters": {"type": "object",
                   "properties": {"code": {"type": "string", "description": "Python code to run."}},
                   "required": ["code"]}}}


def tool_schemas8() -> list[dict]:
    """The stage-4 schemas (read_file, list_dir, search, edit_file, create_file, delete_path, run_tests, finish) with
    run_python inserted before finish."""
    base = _schemas4()
    names = [s["function"]["name"] for s in base]
    i = names.index("finish")
    return base[:i] + [RUN_PYTHON_SCHEMA] + base[i:]


class Tools8(Tools):
    def __init__(self, ws):
        super().__init__(ws)
        self.python_runs: list[dict] = []

    def _execute(self, ev, name, arguments, raw_arguments, parse_error) -> str:
        if name != "run_python" or parse_error or not isinstance(arguments, dict):
            return super()._execute(ev, name, arguments, raw_arguments, parse_error)
        code = arguments.get("code")
        if code is None:
            ev["args"] = _short_args({k: v if isinstance(v, str) else arg_str(v) for k, v in arguments.items()})
            return "Error: missing required argument: code"
        if not isinstance(code, str):
            code = arg_str(code)
        ev["args"] = _short_args({"code": code})
        if len(code) > MAX_CODE_CHARS:
            return f"Error: code too long ({len(code)} characters; at most {MAX_CODE_CHARS})"
        if "\x00" in code:
            return "Error: code contains a NUL character"
        ev["code"] = code
        ev["ok"] = True
        try:
            r = sandbox.run_in_sandbox(self.ws.root, ["python", "-c", code], timeout=PY_TIMEOUT_S)
        except OSError as e:
            ev["ok"] = False
            return f"Error: {e.strerror or type(e).__name__}"
        out = r.output.replace("the test run was killed", "the run was killed")
        text = sandbox.truncate_output(out.strip() or "(no output)", limit=PY_MAX_OUTPUT, head=PY_HEAD, tail=PY_TAIL)
        ev.update({"rc": r.returncode, "timed_out": r.timed_out, "duration_s": r.duration_s, "output": text})
        self.python_runs.append({"turn": ev["turn"], "rc": r.returncode, "timed_out": r.timed_out,
                                 "duration_s": r.duration_s, "chars": len(r.output), "output_tail": r.output[-2000:]})
        return text

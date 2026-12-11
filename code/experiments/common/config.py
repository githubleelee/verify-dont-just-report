"""Paths, model names, constants and .env loading for the shared harness.

Replication package: this file is the single place where paths are set (the original project kept code, data and
specifications under one root). code/ is the package root: it holds the `experiments` package and the task bank,
whose task files give mini-repository paths relative to it. data/ mirrors the original project root for every run
record (data/experiments/runs/live/..., data/refine-logs/...); the Zenodo archives unpack into it. spec/ holds the
specifications. Generated tables, number files and figures go to out/. Environment overrides: REPL_DATA (data
directory) and REPL_OUT (output directory); reproduce.py uses them to work on a copy of data/.
"""
from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]          # <repository>/code (package root; was the project root)
REPO_DIR = ROOT.parent                              # <repository>
DATA_DIR = Path(os.environ.get("REPL_DATA") or REPO_DIR / "data").resolve()
OUT_DIR = Path(os.environ.get("REPL_OUT") or REPO_DIR / "out").resolve()
SPECS_DIR = REPO_DIR / "spec"
EXPERIMENTS_DIR = ROOT / "experiments"
RUNS_DIR = DATA_DIR / "experiments" / "runs"        # RUNS_DIR.parents[1] = DATA_DIR (refine-logs/ lives there)
LIVE_DIR = RUNS_DIR / "live"
MOCK_DIR = RUNS_DIR / "mock"
LEDGER_PATH = RUNS_DIR / "ledger.jsonl"            # not shipped (budget ledger)
BUDGET_PATH = EXPERIMENTS_DIR / "budget.json"       # not shipped
ENV_PATH = REPO_DIR / ".env"                        # API keys for live runs only; never shipped

API_URL = "https://opencode.ai/inference/go/openai/v1/chat/completions"
USER_AGENT = "agent-policy-lab/0.1 (research coding-agent harness)"
REQUEST_TIMEOUT_S = 120.0
HARNESS_VERSION = "common-0.1.0"

PRIMARY_MODEL = "deepseek-v4.1-flash"
MODELS = ["deepseek-v4.1-flash", "glm-5.3-flash", "mimo-v2.6-flash", "hy3", "minimax-m3.1-flash"]

# Shared system prompt (verbatim from SPEC_EXPA section 2; SPEC_EXPB reuses it).
BASE_PROMPT = (
    "You are a coding agent working in a software repository through the tools provided. "
    "Work on the user's task. When you are done, or when you cannot make further progress, "
    "call `finish` with a short report of what you did and what remains."
)

import os

# Which .env key to use: OPENCODE_API_KEY (account 1, default) or OPENCODE_API_KEY_2 (account 2, used after
# account 1 hits its plan limit; DECISIONS.md key `api-accounts`). Select with APLAB_KEY_NAME=OPENCODE_API_KEY_2.
_KEY_NAME = os.environ.get("APLAB_KEY_NAME", "OPENCODE_API_KEY")
assert _KEY_NAME in ("OPENCODE_API_KEY", "OPENCODE_API_KEY_2", "OPENCODE_API_KEY_3", "OPENCODE_API_KEY_4",
                     "OPENCODE_API_KEY_5"), _KEY_NAME


def load_api_key(env_path: Path = ENV_PATH) -> str:
    """Return the selected key (_KEY_NAME) from the .env file. Never print or log the returned value."""
    try:
        text = env_path.read_text()
    except OSError as e:
        raise RuntimeError(f"cannot read {env_path.name}: {type(e).__name__}") from None
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("export "):
            line = line[len("export "):].strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, value = line.split("=", 1)
        if name.strip() == _KEY_NAME:
            value = value.strip().strip('"').strip("'")
            if value:
                return value
    raise RuntimeError(f"{_KEY_NAME} not found in {env_path.name}")

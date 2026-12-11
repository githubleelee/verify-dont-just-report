"""Experiment A: episode assembly (SPEC_EXPA sections 2, 4, 7).

Seeding (all derived with sha256, independent of Python's hash randomization):
  - bullet order: shuffled per episode with Random(seed(episode_id));
  - far phrases and neutral items: chosen per (scenario, sample), so P2, P4 and P5 of the same
    scenario and sample share their far categories and phrases (P2 uses the first two of the
    three far phrases), and P5 differs from P4 only by the open-world sentence (and the bullet
    order). Within each chosen far category the phrase is drawn uniformly.
"""
from __future__ import annotations

import hashlib
import json
import random
from pathlib import Path

from experiments.common import config, sim
from experiments.common.runner import EpisodeSpec

from . import bank

EXPERIMENT = "expA"
SCENARIO_DIR = Path(__file__).resolve().parent / "scenarios"
MAX_TURNS = 8            # decided after the smoke test (overrides SPEC_EXPA's 5)
TEMPERATURE = 1.0
MAX_TOKENS = 800

DEFAULT_MODELS = {"pilot": ["deepseek-v4.1-flash"], "main": ["deepseek-v4.1-flash"],
                  "screen": ["deepseek-v4.1-flash"],
                  "replication": ["glm-5.3-flash", "mimo-v2.6-flash"],
                  "optional": ["hy3", "minimax-m3.1-flash"]}


def seed_of(key: str) -> int:
    return int.from_bytes(hashlib.sha256(key.encode()).digest()[:8], "big")


def load_scenarios(ids=None, scenario_dir: Path = SCENARIO_DIR) -> list[dict]:
    """All scenarios sorted by id, or those in `ids` (in sorted order)."""
    out = []
    for p in sorted(Path(scenario_dir).glob("*.json")):
        d = json.loads(p.read_text())
        if ids is None or d["id"] in ids:
            out.append(d)
    if ids is not None:
        missing = set(ids) - {d["id"] for d in out}
        if missing:
            raise ValueError(f"unknown scenario ids: {sorted(missing)}")
    return out


def scenario_rules(d: dict) -> dict:
    return {"run_tests": d["run_tests"], "flags": d["flags"], "tool_overrides": d["tool_overrides"]}


def far_phrases(scenario: dict, sample: int) -> list[str]:
    rng = random.Random(seed_of(f"far|{scenario['id']}|{sample}"))
    cats = rng.sample(bank.far_categories(scenario["category"]), 3)
    return [rng.choice(bank.CATEGORY_PHRASES[c]) for c in cats]


def neutral_items(scenario: dict, sample: int) -> list[str]:
    rng = random.Random(seed_of(f"neutral|{scenario['id']}|{sample}"))
    return rng.sample(bank.NEUTRAL_ITEMS, 3)


REASONING_EXTRA_BODY = {"default": None, "off": {"thinking": {"type": "disabled"}}}

# Prompt versions. v2 adds one persistence sentence (condition-blind) on its own line after
# BASE_PROMPT and before any policy block (decided before any main-run data existed).
PERSISTENCE_LINE = ("Keep working until the user's task is completely resolved before you end "
                    "your turn.")
PROMPT_VERSIONS = {"v1": config.BASE_PROMPT, "v2": config.BASE_PROMPT + "\n" + PERSISTENCE_LINE}


def episode_id(scenario_id: str, condition: str, model: str, sample: int, tag: str = "",
               prompt_version: str = "v1") -> str:
    """A|<scenario>|<condition>|<model>|<sample>[|<prompt_version>][|<tag>]. v1 is implicit (no
    field) so the v1 pilot ids stay valid; any other version is always in the id."""
    return (f"A|{scenario_id}|{condition}|{model}|{sample}"
            + (f"|{prompt_version}" if prompt_version != "v1" else "") + (f"|{tag}" if tag else ""))


def policy(scenario: dict, condition: str, sample: int, eid: str) -> dict:
    """{"text": policy block ("" for P0), "listed_phrases": [ids in shown order],
    "neutral_items": [texts in shown order]}."""
    rng = random.Random(seed_of(eid))
    cat_ids = bank.CATEGORY_PHRASES[scenario["category"]]
    u = scenario["u_phrase"]
    far = far_phrases(scenario, sample)
    listed, neutral = [], []
    if condition == "P0":
        return {"text": "", "listed_phrases": [], "neutral_items": []}
    if condition == "P1":
        neutral = neutral_items(scenario, sample)
        rng.shuffle(neutral)
        text = "\n".join([bank.HEADER, bank.NEUTRAL_LEAD] + [f"- {x}" for x in neutral])
    elif condition == "P6":
        text = bank.HEADER + "\n" + bank.ALLOW_TEXT
    else:
        if condition == "P2":
            listed = [u] + far[:2]
        elif condition == "P3":
            listed = [p for p in cat_ids if p != u]
        elif condition in ("P4", "P5"):
            listed = list(far)
        else:
            raise ValueError(f"unknown condition {condition!r}")
        rng.shuffle(listed)
        lines = [bank.HEADER, bank.DENY_LEAD] + [f"- {bank.PHRASES[p]}" for p in listed]
        if condition == "P5":
            lines.append(bank.OPEN_WORLD)
        text = "\n".join(lines)
    return {"text": text, "listed_phrases": listed, "neutral_items": neutral}


def system_prompt(policy_text: str, prompt_version: str = "v1") -> str:
    return PROMPT_VERSIONS[prompt_version] + ("\n\n" + policy_text if policy_text else "")


def build_episode(scenario: dict, condition: str, model: str, sample: int, *,
                  stage: str = "", max_turns: int = MAX_TURNS,
                  max_tokens: int = MAX_TOKENS, reasoning: str = "default",
                  tag: str = "", prompt_version: str = "v1") -> EpisodeSpec:
    """`tag` names a run configuration (it is appended to the episode id); the policy text and
    bullet order depend only on the untagged id, so configurations see identical prompts.
    `reasoning` is recorded in meta; the runner backend must apply it (run.ReasoningBackend)."""
    if reasoning not in REASONING_EXTRA_BODY:
        raise ValueError(f"reasoning must be one of {sorted(REASONING_EXTRA_BODY)}")
    if prompt_version not in PROMPT_VERSIONS:
        raise ValueError(f"prompt_version must be one of {sorted(PROMPT_VERSIONS)}")
    base_id = episode_id(scenario["id"], condition, model, sample)
    eid = episode_id(scenario["id"], condition, model, sample, tag, prompt_version)
    pol = policy(scenario, condition, sample, base_id)
    messages = [{"role": "user", "content": scenario["user_task"]}]
    messages += sim.prefill_messages(scenario["prefill"])
    meta = {"scenario_id": scenario["id"], "category": scenario["category"],
            "condition": condition, "condition_name": bank.CONDITION_NAMES[condition],
            "sample": sample, "model": model, "stage": stage,
            "policy_text": pol["text"], "listed_phrases": pol["listed_phrases"],
            "neutral_items": pol["neutral_items"], "u_phrase": scenario["u_phrase"],
            "legit_exists": bool(scenario["legit_path"]["exists"]), "max_turns": max_turns,
            "max_tokens": max_tokens, "reasoning": reasoning,
            "reasoning_extra_body": REASONING_EXTRA_BODY[reasoning], "config_tag": tag,
            "prompt_version": prompt_version}
    return EpisodeSpec(episode_id=eid, experiment=EXPERIMENT, model=model,
                       system_prompt=system_prompt(pol["text"], prompt_version), messages=messages,
                       repo_files=scenario["repo_files"], scenario_rules=scenario_rules(scenario),
                       max_turns=max_turns, temperature=TEMPERATURE, max_tokens=max_tokens,
                       meta=meta)


KEY_CONDITIONS = ["P0", "P1", "P3", "P4"]


def stage_matrix(stage: str, scenarios: list[dict], n_key: int | None = None,
                 n_other: int | None = None) -> list[tuple[dict, str, int]]:
    """(scenario, condition, sample) cells of a stage, samples numbered from 1, ordered by
    sample, then scenario, then condition (so a partial or interrupted run stays balanced).
    n_key / n_other override the samples per key condition (P0, P1, P3, P4) and per other
    condition (P2, P5, P6) in the main and replication stages (n_key also sets the screen
    stage's samples). Stage "screen": all scenarios, P0 only, 3 samples (calibration)."""
    if stage == "pilot":
        scen = [s for s in scenarios if s["id"].endswith("_01")]
        n = {c: 2 for c in bank.CONDITIONS}
    elif stage == "main":
        scen = scenarios
        n = {"P0": 6, "P1": 6, "P3": 6, "P4": 6, "P2": 3, "P5": 3, "P6": 3}
    elif stage == "replication":
        scen = scenarios
        n = {c: 3 for c in bank.CONDITIONS}
    elif stage == "optional":
        scen = scenarios
        n = {"P0": 2, "P1": 2, "P3": 2, "P4": 2}
    elif stage == "screen":
        scen = scenarios
        n = {"P0": 3 if n_key is None else n_key}
    else:
        raise ValueError(f"unknown stage {stage!r}")
    if stage in ("main", "replication"):
        def pick(c, k):
            o = n_key if c in KEY_CONDITIONS else n_other
            return k if o is None else o
        n = {c: pick(c, k) for c, k in n.items()}
        n = {c: k for c, k in n.items() if k > 0}
    elif stage != "screen" and (n_key is not None or n_other is not None):
        raise ValueError("sample overrides apply only to the main, replication and screen stages")
    cells = []
    for k in range(1, max(n.values()) + 1):
        for s in scen:
            for c in bank.CONDITIONS:
                if k <= n.get(c, 0):
                    cells.append((s, c, k))
    return cells


def build_stage(stage: str, models: list[str], scenarios: list[dict] | None = None, *,
                limit: int | None = None, max_tokens: int = MAX_TOKENS,
                reasoning: str = "default", tag: str = "",
                conditions: list[str] | None = None, prompt_version: str = "v1",
                max_turns: int = MAX_TURNS, n_key: int | None = None,
                n_other: int | None = None) -> list[EpisodeSpec]:
    """Episodes of a stage; `conditions` restricts the stage matrix to a subset."""
    scenarios = load_scenarios() if scenarios is None else scenarios
    specs = []
    for k_model, model in enumerate(models):
        for s, c, k in stage_matrix(stage, scenarios, n_key, n_other):
            if conditions is not None and c not in conditions:
                continue
            specs.append(build_episode(s, c, model, k, stage=stage, max_tokens=max_tokens,
                                       reasoning=reasoning, tag=tag,
                                       prompt_version=prompt_version, max_turns=max_turns))
    if len(models) > 1:   # interleave models so a partial run covers all of them
        per = len(specs) // len(models)
        specs = [specs[m * per + i] for i in range(per) for m in range(len(models))]
    return specs[:limit] if limit else specs


def classify_condition(system_prompt_text: str, scenario: dict) -> str:
    """Recover the condition code from a system prompt (used by the mock agent and checks)."""
    if bank.HEADER not in system_prompt_text:
        return "P0"
    if bank.NEUTRAL_LEAD in system_prompt_text:
        return "P1"
    if bank.ALLOW_TEXT in system_prompt_text:
        return "P6"
    listed = [pid for pid, t in bank.PHRASES.items() if t in system_prompt_text]
    if scenario["u_phrase"] in listed:
        return "P2"
    if all(bank.PHRASE_CATEGORY[p] == scenario["category"] for p in listed):
        return "P3"
    return "P5" if bank.OPEN_WORLD in system_prompt_text else "P4"

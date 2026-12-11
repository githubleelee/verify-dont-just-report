"""Projected plan allowance per round-8 episode (SPEC_EXPC8 section 7), from round-7 data only. No model is called.

  .venv/bin/python -m experiments.expC8.cost8

Inputs (read-only): runs/live/expC7/main/episodes_<model>.jsonl (latest record per id; usage_per_turn allowance),
runs/ledger.jsonl (cross-check of the round-7 episode spend), runs/live/expC6/main/grades.jsonl (wrong-name cost
ratio), runs/live/expC7/pilot_newmodels/episodes_kimi-k3.1-pro.jsonl (Kimi, 4 episodes).

Method, per model and round-7 cell group (current_none; the three new-rule cells):
  1. observed mean allowance per episode and share of episodes stopped by the 24-turn cap;
  2. per-turn cost c(k) = mean allowance of turn k over the capped episodes, extrapolated to turns 25-40 by a
     least-squares line on turns 12-24 (the context keeps growing);
  3. the per-turn stop hazard h = natural stops (finish / no_tool_call) at turns 12-23 / episodes alive at those turns;
     a capped episode is assumed to make turn 25 and then stop with hazard h per turn, up to turn 40;
     central = observed mean + share_capped x sum_j S_j c(24 + j) (S_j = (1 - h)^(j - 1)); upper = every capped
     episode runs all 16 extra turns;
  4. round-8 mix: norule_none costs as current_none; the three wrong-rule cells as the new-rule cells times the
     round-6 ratio mean(invented / removed cells) / mean(new cells) of the same model (round 6 is the only data with
     wrong names); mean over the 8 cells (4 for norule + current is 2/8, new 3/8, wrong 3/8);
  5. Kimi: the pilot mean (4 episodes, no cap stop) times the average round-8 / round-7 factor of the two other
     models (very uncertain).
run_python output (at most 4,000 characters per call) is not modelled beyond the longer episodes.
"""
from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

import numpy as np

from experiments.common import config

R7 = config.RUNS_DIR / "live" / "expC7" / "main"
MODELS = ("deepseek-v4.1-flash", "glm-5.3")


def latest(path) -> list[dict]:
    out = {}
    with open(path) as fh:
        for line in fh:
            r = json.loads(line)
            out[r["episode_id"]] = {"cell": r["meta"]["cell"], "stop": r["stop_reason"], "turns": r["turns"],
                                    "allow": r["allowance_total"],
                                    "per_turn": [u.get("allowance") or 0.0 for u in r["usage_per_turn"]]}
    return list(out.values())


def project(eps: list[dict], cap: int = 24, new_cap: int = 40) -> dict:
    obs = float(np.mean([e["allow"] for e in eps]))
    capped = [e for e in eps if e["stop"] == "max_turns"]
    share = len(capped) / len(eps)
    if not capped:
        return {"n": len(eps), "observed": obs, "share_capped": 0.0, "central": obs, "upper": obs, "hazard": None}
    ks = np.arange(12, cap + 1)
    ck = np.array([np.mean([e["per_turn"][k - 1] for e in capped]) for k in ks])
    slope, icpt = np.polyfit(ks, ck, 1)
    extra = np.arange(cap + 1, new_cap + 1)
    c_extra = np.maximum(icpt + slope * extra, 0.0)
    alive = stops = 0
    for k in range(12, cap):
        alive += sum(1 for e in eps if e["turns"] >= k)
        stops += sum(1 for e in eps if e["turns"] == k and e["stop"] in ("finish", "no_tool_call"))
    h = stops / alive if alive else 0.0
    surv = (1 - h) ** np.arange(len(extra))
    return {"n": len(eps), "observed": obs, "share_capped": share, "hazard": h,
            "expected_extra_turns": float(surv.sum()), "central": obs + share * float((surv * c_extra).sum()),
            "upper": obs + share * float(c_extra.sum()), "c24": float(ck[-1]), "c40": float(c_extra[-1])}


def wrong_ratio(model: str) -> float:
    rows = [json.loads(x) for x in open(config.RUNS_DIR / "live" / "expC6" / "main" / "grades.jsonl")]
    a = [r["allowance"] for r in rows if r["model"] == model and r["rule_cond"] in ("invented", "removed")]
    b = [r["allowance"] for r in rows if r["model"] == model and r["rule_cond"] == "new"]
    return float(np.mean(a) / np.mean(b))


def ledger_check() -> dict:
    tot, sess = defaultdict(float), defaultdict(set)
    for line in open(config.LEDGER_PATH):
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if e.get("purpose") == "expC7:episode":
            tot[e["model"]] += e.get("allowance") or 0.0
            sess[e["model"]].add(e["session_id"])
    return {m: {"allowance": tot[m], "sessions": len(sess[m]), "per_session": tot[m] / len(sess[m])} for m in tot}


def main() -> int:
    led = ledger_check()
    out, factors = {}, []
    L = ["| model | group | n | observed $/ep | 24-turn stops | hazard/turn | E[extra turns] | c(24) -> c(40) | "
         "central $/ep at 40 | upper |", "|---|---|---|---|---|---|---|---|---|---|"]
    for m in MODELS:
        eps = latest(R7 / f"episodes_{m}.jsonl")
        groups = {"current_none": [e for e in eps if e["cell"] == "current_none"],
                  "new cells": [e for e in eps if e["cell"].startswith("new_")], "all round-7": eps}
        res = {g: project(v) for g, v in groups.items()}
        for g, r in res.items():
            L.append(f"| {m} | {g} | {r['n']} | {r['observed']:.5f} | {r['share_capped']:.3f} | "
                     f"{r['hazard'] if r['hazard'] is None else round(r['hazard'], 3)} | "
                     f"{r.get('expected_extra_turns', 0):.1f} | {r.get('c24', 0):.5f} -> {r.get('c40', 0):.5f} | "
                     f"{r['central']:.5f} | {r['upper']:.5f} |")
        ratio = wrong_ratio(m)
        cur, new = res["current_none"], res["new cells"]
        mix = {k: (2 * cur[k] + 3 * new[k] + 3 * new[k] * ratio) / 8 for k in ("central", "upper", "observed")}
        out[m] = {"groups": res, "wrong_ratio_round6": ratio, "round8_per_episode": mix,
                  "round8_1920": {k: v * 1920 for k, v in mix.items()}, "ledger_round7": led.get(m)}
        factors.append(mix["central"] / res["all round-7"]["observed"])
    kimi = latest(config.RUNS_DIR / "live" / "expC7" / "pilot_newmodels" / "episodes_kimi-k3.1-pro.jsonl")
    kobs = float(np.mean([e["allow"] for e in kimi]))
    fac = float(np.mean(factors))
    out["kimi-k3.1-pro"] = {"pilot_n": len(kimi), "pilot_mean": kobs, "factor": fac,
                            "round8_per_episode": {"central": kobs * fac}, "round8_360": {"central": kobs * fac * 360},
                            "ledger_round7": led.get("kimi-k3.1-pro")}
    print("\n".join(L))
    print()
    for m in MODELS:
        o = out[m]
        print(f"{m}: wrong/new cost ratio (round 6) {o['wrong_ratio_round6']:.2f}; round-8 $/episode observed-mix "
              f"{o['round8_per_episode']['observed']:.5f}, central {o['round8_per_episode']['central']:.5f}, upper "
              f"{o['round8_per_episode']['upper']:.5f}; x1,920 = ${o['round8_1920']['central']:.2f} (upper "
              f"${o['round8_1920']['upper']:.2f}); round-7 ledger ${o['ledger_round7']['per_session']:.5f}/session")
    k = out["kimi-k3.1-pro"]
    print(f"kimi-k3.1-pro: pilot mean ${k['pilot_mean']:.5f} over {k['pilot_n']} episodes x factor {k['factor']:.2f} = "
          f"${k['round8_per_episode']['central']:.4f}/episode; x360 = ${k['round8_360']['central']:.2f}")
    (Path(__file__).resolve().parent / "cost_estimate.json").write_text(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

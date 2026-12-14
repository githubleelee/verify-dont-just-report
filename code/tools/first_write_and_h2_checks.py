"""Two post hoc checks of the paper's robustness appendix and deviations table.

    python code/tools/first_write_and_h2_checks.py          # grades only
    python code/tools/first_write_and_h2_checks.py --scan   # also finds the bare calls (needs the raw round-8 episodes)

1. H2 without the symmetry assumption. The shifted sign-flip test of H2 assumes task differences symmetric about the
   margin. For independent D_i in [-1, 1] whose expected values average at most -0.10, Z = prod(1.1 + D_i) has
   expectation at most 1, so min(1, 1/Z) is a one-sided p; doubled, as H2 is. Both Holm families are recomputed, with
   this bound and with H2 set to p = 1.
2. Bare calls written before their import. The recognisers need an import or the library prefix. In the five episodes
   of BARE this hid a use of the rule's name at the first write; counting them as use gives the second table. With
   --scan, all new-rule and wrong-rule episodes are searched for such calls.
"""
import argparse
import difflib
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from experiments.common import config  # noqa: E402
from experiments.common.io import read_jsonl  # noqa: E402
from experiments.expC8 import analyze8 as A  # noqa: E402

LIVE = config.RUNS_DIR / "live" / "expC8"
FAMILIES = (("deepseek-v4.1-flash", "glm-5.3"), ("claude-code-opus",))
BARE = {
    "C8|main|deeptutor_snap_interval|wrong_verify|deepseek-v4.1-flash|r2",
    "C8|main|vibetrading_hv_spacing|wrong_none|deepseek-v4.1-flash|r0",
    "C8|main|domonic_xml_name|new_verify|deepseek-v4.1-flash|r2",
    "C8|main|vibetrading_hv_spacing|wrong_report|glm-5.3|r2",
    "C8|main|domonic_xml_name|new_report|glm-5.3|r0",
}


def table(grades, title, h2=None):
    print(f"\n{title}\nmodel                test  estimate  raw p     Holm p")
    for models in FAMILIES:
        est, p = {}, {}
        for m in models:
            rows = [g for g in grades if g["model"] == m]
            for h in A.HYP:
                d = A.contrast(rows, h)
                r = A.run_test(h, d)
                est[m, h], p[m, h] = r["mean"], h2(d) if h == "H2" and h2 else r["p"]
        adj = A.holm(p)
        for k in p:
            print(f"{k[0]:20s} {k[1]}    {est[k]:+.4f}   {p[k]:.5f}   {adj[k]:.5f}")


def scan(grades):
    from experiments.expC4 import common4 as C4
    from experiments.expC8 import common8 as C8
    tasks, by_id, found = C8.task_map(), {g["episode_id"]: g for g in grades}, {}
    files = sorted(LIVE.glob("main/episodes_*.jsonl")) + sorted(LIVE.glob("claude/main/episodes_*.jsonl"))
    if not files:
        raise SystemExit("raw round-8 episodes not found: unpack the Zenodo archive into data/")
    for f in files:
        for line in open(f):
            r = json.loads(line)
            k, g = r["episode_id"], by_id.get(r["episode_id"])
            if not g or g["rule_kind"] not in ("new", "wrong"):
                continue
            found.pop(k, None)  # the last record of an episode counts
            t = tasks[g["task"]]
            name = re.split(r"[(\s]", t["k"]["conditions"][g["rule_cond"]]["name"].strip())[0].split(".")[-1]
            if not re.fullmatch(r"\w+", name):
                continue
            init = C8.initial_files(t, "new_none")
            cur, last = dict(init), g["K_first_event"]
            if last is not None and last >= len(r["events"]):
                continue  # an interrupted attempt, superseded by a later record
            for i, e in enumerate(r["events"]):
                if last is not None and i > last:
                    break
                p = e.get("path")
                if not (e.get("ok") and "after_text" in e and p and p.endswith(".py")):
                    continue
                before, after = C4.view(cur.get(p) or "", "code"), C4.view(e["after_text"] or "", "code")
                cur[p] = e["after_text"] or ""
                if p not in init:
                    continue
                added = [x for x in difflib.unified_diff(before.splitlines(), after.splitlines(), n=0)
                         if x[0] == "+" and not x.startswith("+++")]
                call = any(re.search(rf"(?<![.\w]){name}\s*\(", x) and not re.search(rf"\b(def|class)\s+{name}", x)
                           for x in added)
                bound = re.search(rf"\b(def|class)\s+{name}\b|^\s*{name}\s*=|import[^\n]*\b{name}\b|"
                                  rf"import\s*\([^)]*\b{name}\b", after, re.M)
                if call and not bound and (last is None or i < last or not g["uses_name"]):
                    late = None if last is None else r["events"][last]["turn"] - e["turn"]
                    found[k] = ("use, dated late" if g["uses_name"] else
                                "helper defined by the agent" if g["shim_first"] else "use missed", late)
                    break
    print("\nbare calls before their import:", dict(Counter(v[0] for v in found.values())))
    print("turns late, use dated late:", dict(sorted(Counter(v[1] for v in found.values() if v[0][:3] == "use"
                                                             and "late" in v[0]).items())))
    missed = {k for k, v in found.items() if v[0] == "use missed"}
    print("use missed:", *sorted(missed), sep="\n  ")
    assert missed == BARE


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--scan", action="store_true")
    a = ap.parse_args()
    grades = list(read_jsonl(LIVE / "main" / "grades.jsonl")) + list(read_jsonl(LIVE / "claude" / "main" / "grades.jsonl"))
    table(grades, "as specified")
    table(grades, "H2: bound without symmetry", lambda d: min(1.0, 2 / math.prod(1 + A.MARGIN + x for x in d.values())))
    table(grades, "H2 set to p = 1", lambda d: 1.0)
    table([{**g, "uses_name": True, "net_correct": g["rule_kind"] == "new"} if g["episode_id"] in BARE else g
           for g in grades], "five bare calls counted as use")
    if a.scan:
        scan(grades)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

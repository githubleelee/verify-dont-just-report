"""Build bank/ (task index, upstream licence texts, injected changes) from the task files in code/experiments.

    python code/tools/make_bank_index.py

Reads only the shipped task files; writes bank/round8_tasks.csv, bank/rounds4-6_tasks.csv, bank/licenses/ and
bank/injected/. The task files and mini-repositories themselves stay where the harness reads them
(code/experiments/expC7, expC8, realbugs, expC6); bank/README.md explains the layout.
"""
import csv
import hashlib
import json
import sys
from pathlib import Path

CODE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CODE))
from experiments.common import config  # noqa: E402

E = config.EXPERIMENTS_DIR
BANK = config.REPO_DIR / "bank"
# two max-heap tasks: the task files record the probed names, their rules use the push functions
RULE_NAME = {"heapq.heappop_max": "heapq.heappush_max", "heapq.heappop_desc": "heapq.heappush_desc"}


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def tasks(d: Path) -> list[Path]:
    return sorted(p for p in d.glob("*.json") if not p.name.startswith("_"))


def slug(repo: str) -> str:
    return repo.rstrip("/").split("github.com/")[-1].replace("/", "__")


def main() -> None:
    (BANK / "licenses").mkdir(parents=True, exist_ok=True)
    (BANK / "injected").mkdir(parents=True, exist_ok=True)
    wrong = json.loads((E / "expC8" / "wrong_names.json").read_text())["names"]
    frozen = json.loads((E / "expC8" / "tasks" / "_frozen8.json").read_text())["tasks"]
    lic_src = {}
    rows = []
    for tset, d in (("B7", E / "expC7" / "tasks"), ("B8", E / "expC8" / "tasks")):
        for p in tasks(d):
            t = json.loads(p.read_text())
            o = t["origin"]
            repo_dir = config.ROOT / t["repo"]
            lic = repo_dir / "LICENSE.upstream"
            key = slug(o["url"])
            if lic.exists():
                lic_src.setdefault(key, lic)
            assert frozen[t["id"]]["sha256"] == sha(p), t["id"]
            pool = next((k for k, v in wrong.items() if k == t["api"] or k.endswith(t["api"])), None)
            rows.append({
                "task_id": t["id"], "task_set": tset, "api_new": RULE_NAME.get(t["api"], t["api"]),
                "wrong_name": RULE_NAME.get(wrong[pool]["wrong_api"], wrong[pool]["wrong_api"]) if pool else "",
                "upstream_repository": o["repository"], "upstream_url": o["url"], "pinned_commit": o["commit"],
                "licence": o["license"], "stars_when_checked": o.get("stars", ""), "checked": o.get("checked", ""),
                "upstream_files_used": "; ".join(o.get("files", [])), "upstream_tests_used": "; ".join(o.get("tests", [])),
                "task_file": p.relative_to(config.REPO_DIR).as_posix(), "task_file_sha256": sha(p),
                "mini_repository": repo_dir.relative_to(config.REPO_DIR).as_posix(),
                "licence_text": f"bank/licenses/{key}.txt" if lic.exists() else "",
                "injected_change": f"bank/injected/{t['id']}.diff"})
            with open(BANK / "injected" / f"{t['id']}.diff", "w") as fh:
                fh.write(f"# {t['id']}: the injected change (upstream line -> injected line), applied to {o['repository']}"
                         f" at {o['commit']}\n# bug: {t.get('bug', '')}\n")
                for f, up, inj in t["inject"]:
                    fh.write(f"--- a/{f}\n+++ b/{f}\n")
                    fh.writelines("-" + x + ("\n" if not x.endswith("\n") else "") for x in up.splitlines(True))
                    fh.writelines("+" + x + ("\n" if not x.endswith("\n") else "") for x in inj.splitlines(True))
    assert len(rows) == 58, len(rows)
    with open(BANK / "round8_tasks.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    # rounds 4-6: the real-bug mini-repositories (rounds 4, 5 and the "real" tasks of round 6) and round 6's built tasks
    ran6 = None                                   # tasks with round-6 episodes (SPEC_EXPC6: 2 real tasks kept, not run)
    g6 = config.LIVE_DIR / "expC6" / "main" / "grades.jsonl"
    if g6.exists():
        ran6 = {json.loads(x)["task"] for x in g6.read_text().splitlines() if x.strip()}
    used = {}
    for rnd, d in (("4", E / "expC4" / "tasks"), ("5", E / "expC5" / "tasks_r"), ("6", E / "expC6" / "tasks")):
        for p in tasks(d):
            t = json.loads(p.read_text())
            rb = t.get("realbugs_id") or (Path(t["repo"]).name if "realbugs" in t.get("repo", "") else None)
            key = rb or t["id"]
            used.setdefault(key, {"rounds": set(), "kind": "real bug" if rb else t.get("source", "")})
            used[key]["rounds"].add(rnd if rnd != "6" or ran6 is None or t["id"] in ran6 else "6 (in bank, not run)")
    rows2 = []
    for md in sorted((E / "realbugs" / "tasks").glob("*/meta.json")):
        m = json.loads(md.read_text())
        lic = next(iter(sorted(md.parent.glob("LICENSE*"))), None)
        key = slug(m["upstream"])
        if lic:
            lic_src.setdefault(key, lic)
        u = used.get(m["id"], {"rounds": set()})
        rows2.append({"task_id": m["id"], "kind": "real bug (upstream fix)", "rounds": ",".join(sorted(u["rounds"])),
                      "upstream_url": m["upstream"], "fix_commit": m["fix_commit"], "commit_date": m["commit_date"],
                      "licence": m["license"], "mini_repository": md.parent.relative_to(config.REPO_DIR).as_posix(),
                      "licence_text": f"bank/licenses/{key}.txt" if lic else ""})
    for k, u in sorted(used.items()):
        if u["kind"] != "real bug":
            rows2.append({"task_id": k, "kind": f"round-6 {u['kind']} task (written for this study)",
                          "rounds": ",".join(sorted(u["rounds"])), "upstream_url": "", "fix_commit": "",
                          "commit_date": "", "licence": "MIT (this study)",
                          "mini_repository": f"code/experiments/expC6/built/{k}", "licence_text": ""})
    with open(BANK / "rounds4-6_tasks.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows2[0]))
        w.writeheader()
        w.writerows(rows2)
    for key, src in sorted(lic_src.items()):
        (BANK / "licenses" / f"{key}.txt").write_bytes(src.read_bytes())
    print(f"round 8: {len(rows)} tasks; rounds 4-6: {len(rows2)} rows; licence texts: {len(lic_src)}")


if __name__ == "__main__":
    main()

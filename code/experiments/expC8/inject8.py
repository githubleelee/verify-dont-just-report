"""Make a B8 task folder from a trimmed upstream mini-repository (round-7 rules 4-6; SPEC_EXPC8 section 2).

  .venv/bin/python -m experiments.expC8.inject8 <id> [<id> ...]

experiments/expC7/inject7 for experiments/expC8/decl/<id>.py and experiments/expC8/repos/<id>/ (same steps: apply
TASK["inject"] idempotently, write solution.patch / solution_new.patch, run the suite in aplab-sandbox:py315 on the
injected, upstream and new-API versions, write meta.json with failing_before, write the diff block of SOURCE.md).
make() is inject7.make with the B8 folder (kept in step with it). No model is called; repository code runs only in
the sandbox.
"""
from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path

from experiments.expC8 import sandbox8  # noqa: F401  (selects the py315 image; must come first)
from experiments.expC4 import common4 as C4
from experiments.expC6.validate6 import materialize, run_tests
from experiments.expC7.inject7 import read_tree, states, udiff, write_source_block

from . import common8 as C8
from .bank_src8 import folder, load_decls


def make(t: dict) -> bool:
    fd = folder(t)
    repo = fd / "repo"
    if not repo.is_dir():
        raise SystemExit(f"{t['id']}: {repo} missing (put the trimmed upstream code there)")
    files = read_tree(repo)
    up, inj = states(t, files)
    if not t.get("new_fix"):
        raise SystemExit(f"{t['id']}: TASK['new_fix'] (edits on the injected code giving the new-API fix) missing")
    new = C4.apply_edits(inj, t.get("new_fix") or [])
    sol, sol_new = udiff(inj, up), udiff(inj, new)
    with tempfile.TemporaryDirectory(prefix=f"aplab-c8-inj-{t['id']}-") as tmp:
        r_inj, p_inj = run_tests(materialize(inj, Path(tmp) / "inj"))
        r_up, p_up = run_tests(materialize(up, Path(tmp) / "up"))
        r_new, p_new = run_tests(materialize(new, Path(tmp) / "new"))
    ok = True
    print(f"[inject8] {t['id']}: upstream {p_up['summary']} | injected {p_inj['summary']} | new-API fix {p_new['summary']}")
    if r_up.returncode != 0:
        print(f"  FAIL upstream suite does not pass: {p_up['failed'][:10]}\n{r_up.output[-2500:]}")
        ok = False
    if not p_inj["failed"]:
        print("  FAIL the injected version fails no upstream test (rule 3/6: drop the candidate or change the injection)")
        ok = False
    if r_new.returncode != 0:
        print(f"  FAIL new-API fix does not pass: {p_new['failed'][:10]}\n{r_new.output[-2500:]}")
        ok = False
    if not ok:
        return False
    for p, text in inj.items():
        if files.get(p) != text:
            (repo / p).write_text(text, encoding="utf-8")
    (fd / "solution.patch").write_text(sol)
    (fd / "solution_new.patch").write_text(sol_new)
    c = t["conditions"]
    meta = {"id": t["id"], "kind": "new", "api": t["api"], "F": t["F"], "current_api": c["current"]["display"],
            "new_api": c["new"]["display"], "k_file": t["k_file"], "k_function": t["k_function"],
            "test_command": "python -m pytest -q", "failing_before": sorted(p_inj["failed"]), "passing_after": "all",
            "n_passed_upstream": len(p_up["passed"]), "source_lines": inj[t["k_file"]].count("\n"),
            "bug_summary": t["bug"], "fix_summary": t["fix"],
            "alt_fixes": [{"api": c["new"]["display"], "patch_file": "solution_new.patch"}], "origin": t["origin"]}
    (fd / "meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n")
    write_source_block(fd / "SOURCE.md", udiff(up, inj))
    print(f"  wrote solution.patch, solution_new.patch, meta.json (failing_before {len(meta['failing_before'])}), "
          f"SOURCE.md diff block")
    return True


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Inject the declared bug and write the B8 task folder files")
    ap.add_argument("ids", nargs="+")
    a = ap.parse_args(argv)
    errs: list[str] = []
    decls = {t["id"]: t for t in load_decls(errors=errs)}
    miss = [i for i in a.ids if i not in decls]
    if miss:
        raise SystemExit(f"no loadable declaration for {miss} in {C8.DECL_DIR}: " + "; ".join(errs))
    res = [make(decls[i]) for i in a.ids]
    return 0 if all(res) else 1


if __name__ == "__main__":
    sys.exit(main())

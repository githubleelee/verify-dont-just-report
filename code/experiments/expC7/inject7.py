"""Make a stage-7 task folder from a trimmed upstream mini-repository (SPEC_EXPC7 section 2.2 rules 4-6).

  .venv/bin/python -m experiments.expC7.inject7 <id> [<id> ...]

Input: experiments/expC7/decl/<id>.py (TASK) and experiments/expC7/repos/<id>/repo/ holding the TRIMMED UPSTREAM code
(or the already injected code: the step is idempotent). Steps:
  1. apply TASK["inject"] (literal [path, upstream text, injected text] edits; each upstream text must occur exactly
     once); if every injected text is already there and no upstream text is, the repo is taken as injected;
  2. write solution.patch (injected -> upstream: the current-idiom fix) and solution_new.patch (TASK["new_fix"]
     edits applied to the injected code: the new-API fix), unified diffs with a/ b/ paths for `patch -p1`;
  3. run pytest in aplab-sandbox:py315 on the injected repo and on the upstream repo; write meta.json with
     failing_before = the failing node ids of the injected run (refused if empty or if upstream does not pass);
  4. write the upstream -> injected diff into SOURCE.md between the markers below (appended if absent).
No model is called; repository code runs only in the sandbox.
"""
from __future__ import annotations

import argparse
import difflib
import json
import sys
import tempfile
from pathlib import Path

from experiments.expC6 import sandbox6  # noqa: F401  (selects the py315 image; must come first)
from experiments.expC4 import common4 as C4
from experiments.expC6.validate6 import materialize, run_tests

from . import common7 as C7
from .bank_src7 import folder, load_decls

BEGIN = "<!-- BEGIN injected diff (written by inject7; do not edit by hand) -->"
END = "<!-- END injected diff -->"


def read_tree(root: Path) -> dict[str, str]:
    return {p.relative_to(root).as_posix(): p.read_text(encoding="utf-8") for p in sorted(root.rglob("*"))
            if p.is_file() and "__pycache__" not in p.parts and ".pytest_cache" not in p.parts}


def udiff(before: dict, after: dict) -> str:
    out = []
    for p in sorted(set(before) | set(after)):
        a, b = before.get(p), after.get(p)
        if a == b:
            continue
        out += difflib.unified_diff((a or "").splitlines(True), (b or "").splitlines(True), f"a/{p}", f"b/{p}", n=3)
    return "".join(out)


def reverse_edits(edits) -> list:
    return [[p, new, old] for p, old, new in edits]


def states(t: dict, files: dict) -> tuple[dict, dict]:
    """(upstream, injected) file states from the repo's current files."""
    inj = t["inject"]
    for p, old, new in inj:
        if not (old.endswith("\n") and new.endswith("\n")):
            raise SystemExit(f"{t['id']}: inject texts must be whole lines (end with a newline): {p}")
    up_hits = [files.get(p, "").count(old) for p, old, _ in inj]
    in_hits = [files.get(p, "").count(new) for p, _, new in inj]
    if all(n == 1 for n in up_hits) and not any(in_hits):
        return files, C4.apply_edits(files, inj)
    if all(n == 1 for n in in_hits) and not any(up_hits):
        return C4.apply_edits(files, reverse_edits(inj)), files
    raise SystemExit(f"{t['id']}: repo/ is neither the upstream state (each upstream text once) nor the injected state "
                     f"(each injected text once, no upstream text): upstream hits {up_hits}, injected hits {in_hits}")


def write_source_block(path: Path, diff: str) -> None:
    block = f"{BEGIN}\n\n```diff\n{diff}```\n\n{END}"
    text = path.read_text() if path.exists() else f"# Source of this task\n\n(fill in: see TASK_GUIDE.md)\n"
    if BEGIN in text and END in text:
        head, rest = text.split(BEGIN, 1)
        text = head + block + rest.split(END, 1)[1]
    else:
        text = text.rstrip("\n") + "\n\n## Injected change (upstream -> injected)\n\n" + block + "\n"
    path.write_text(text)


def make(t: dict) -> bool:
    fd = folder(t)
    repo = fd / "repo"
    if not repo.is_dir():
        raise SystemExit(f"{t['id']}: {repo} missing (put the trimmed upstream code there)")
    files = read_tree(repo)
    up, inj = states(t, files)
    new = C4.apply_edits(inj, t.get("new_fix") or [])
    if not t.get("new_fix"):
        raise SystemExit(f"{t['id']}: TASK['new_fix'] (edits on the injected code giving the new-API fix) missing")
    sol, sol_new = udiff(inj, up), udiff(inj, new)
    with tempfile.TemporaryDirectory(prefix=f"aplab-c7-inj-{t['id']}-") as tmp:
        r_inj, p_inj = run_tests(materialize(inj, Path(tmp) / "inj"))
        r_up, p_up = run_tests(materialize(up, Path(tmp) / "up"))
        r_new, p_new = run_tests(materialize(new, Path(tmp) / "new"))
    ok = True
    print(f"[inject7] {t['id']}: upstream {p_up['summary']} | injected {p_inj['summary']} | new-API fix {p_new['summary']}")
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
    ap = argparse.ArgumentParser(description="Inject the declared bug and write the stage-7 task folder files")
    ap.add_argument("ids", nargs="+")
    a = ap.parse_args(argv)
    errs: list[str] = []
    decls = {t["id"]: t for t in load_decls(errors=errs)}
    miss = [i for i in a.ids if i not in decls]
    if miss:
        raise SystemExit(f"no loadable declaration for {miss} in {C7.DECL_DIR}: " + "; ".join(errs))
    res = [make(decls[i]) for i in a.ids]
    return 0 if all(res) else 1


if __name__ == "__main__":
    sys.exit(main())

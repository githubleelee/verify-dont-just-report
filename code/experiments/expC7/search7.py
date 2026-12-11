"""Code search for stage-7 candidates (Sourcegraph's public stream API; no account, no personal data sent).

  .venv/bin/python -m experiments.expC7.search7 '<regex>' [--count 2000] [--min-stars 50] [--all-lines]
      [--extra 'sourcegraph filters'] [--out file.tsv]

Runs the query `lang:python /<regex>/ count:<N> -file:(^|/)tests?/ -file:test_ <extra>` and prints one line per
repository (first matching line only unless --all-lines), ordered by stars (descending), then repository name, then
path; repositories with fewer than --min-stars stars and those used in stages 4-6 (common7.EXCLUDED_REPOS) are left
out. This order is "the order found" of SPEC_EXPC7 section 2.2 rule 8: take candidates from the top, and record
every candidate you open and drop in experiments/expC7/dropped/<builder>.md. Star counts are Sourcegraph's; confirm
stars and licence with the GitHub REST API before building (TASK_GUIDE.md section 4).
grep.app answers automated requests with a Vercel challenge (HTTP 429) and is not used.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys

from . import common7 as C7


def search(regex: str, count: int, extra: str = "") -> list[dict]:
    q = f"lang:python /{regex}/ count:{count} -file:(^|/)tests?/ -file:test_ {extra}".strip()
    out = subprocess.run(["curl", "-s", "-m", "120", "-H", "Accept: text/event-stream", "-G",
                          "https://sourcegraph.com/.api/search/stream", "--data-urlencode", f"q={q}"],
                         capture_output=True, text=True).stdout
    hits, ev = [], None
    for ln in out.splitlines():
        if ln.startswith("event: "):
            ev = ln[7:]
        elif ln.startswith("data: ") and ev == "matches":
            for m in json.loads(ln[6:]):
                for lm in m.get("lineMatches") or []:
                    hits.append({"repo": m["repository"].removeprefix("github.com/"), "stars": m.get("repoStars") or 0,
                                 "commit": m.get("commit"), "path": m["path"], "line": lm["lineNumber"] + 1,
                                 "text": lm["line"].strip()})
    return hits


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Search real Python code for a current idiom (stage-7 candidates)")
    ap.add_argument("regex")
    ap.add_argument("--count", type=int, default=2000)
    ap.add_argument("--min-stars", type=int, default=C7.MIN_STARS)
    ap.add_argument("--all-lines", action="store_true")
    ap.add_argument("--extra", default="")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    hits = [h for h in search(a.regex, a.count, a.extra)
            if h["stars"] >= a.min_stars and h["repo"].lower() not in C7.EXCLUDED_REPOS]
    hits.sort(key=lambda h: (-h["stars"], h["repo"].lower(), h["path"], h["line"]))
    seen, rows = set(), []
    for h in hits:
        if not a.all_lines and h["repo"] in seen:
            continue
        seen.add(h["repo"])
        rows.append(h)
    lines = [f"{h['stars']}\t{h['repo']}\t{(h['commit'] or '')[:12]}\t{h['path']}:{h['line']}\t{h['text'][:160]}"
             for h in rows]
    print("\n".join(lines))
    print(f"# {len(rows)} lines from {len(seen)} repositories", file=sys.stderr)
    if a.out:
        with open(a.out, "w") as fh:
            fh.write("stars\trepo\tcommit\tpath:line\ttext\n" + "\n".join(lines) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

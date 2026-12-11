"""Code search for B8 candidates: experiments/expC7/search7 (Sourcegraph's public stream API; no account, nothing
personal sent; search strings are code patterns only) with the round-8 repository exclusion (rule b: repositories
used in rounds 4-7, common8.excluded_repos).

  .venv/bin/python -m experiments.expC8.search8 '<regex>' [--count 2000] [--min-stars 50] [--all-lines]
      [--extra 'sourcegraph filters'] [--out file.tsv]

Order of the output = "the order found" (round-7 rule 8): stars descending, then repository, then path.
"""
from __future__ import annotations

import argparse
import sys

from experiments.expC7.search7 import search

from . import common8 as C8


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Search real Python code for a current idiom (B8 candidates)")
    ap.add_argument("regex")
    ap.add_argument("--count", type=int, default=2000)
    ap.add_argument("--min-stars", type=int, default=C8.MIN_STARS)
    ap.add_argument("--all-lines", action="store_true")
    ap.add_argument("--extra", default="")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    excluded = C8.excluded_repos()
    hits = [h for h in search(a.regex, a.count, a.extra) if h["stars"] >= a.min_stars and h["repo"].lower() not in excluded]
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
    print(f"# {len(rows)} lines from {len(seen)} repositories (rounds 4-7 repositories excluded)", file=sys.stderr)
    if a.out:
        with open(a.out, "w") as fh:
            fh.write("stars\trepo\tcommit\tpath:line\ttext\n" + "\n".join(lines) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

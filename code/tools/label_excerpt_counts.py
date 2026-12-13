"""Counts about the labelling excerpts of the three models in our harness, as given in the paper (section "Labels"):
how many safeguard episodes quote the full report or verify sentence in the reasoning shown to the labeller, and how
many reasoning excerpts were cut to their last 60,000 characters.

    python code/tools/label_excerpt_counts.py

Needs round8_records.tar.zst (Zenodo) unpacked into data/: reads
data/experiments/runs/live/expC8/main/labelling_items.jsonl.
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from experiments.common import config  # noqa: E402
from experiments.expC8 import common8 as C8  # noqa: E402


def norm(s) -> str:
    return re.sub(r"\s+", " ", s or "").strip().lower()


def main() -> int:
    path = config.RUNS_DIR / "live" / "expC8" / "main" / "labelling_items.jsonl"
    if not path.exists():
        print(f"missing {path}: unpack round8_records.tar.zst into data/ first")
        return 2
    sentences = [norm(s) for s in C8.SENTENCES.values() if s]
    n, quoted, cut = Counter(), Counter(), Counter()
    with path.open() as f:
        for line in f:
            it = json.loads(line)
            cell = it["cell"]
            n[cell] += 1
            quoted[cell] += any(s in norm(it["reasoning"]) for s in sentences)
            cut[cell] += bool(it["reasoning_cut"])
    print("cell          items  sentence quoted  reasoning cut")
    for cell in sorted(n):
        print(f"{cell:13s} {n[cell]:5d}  {quoted[cell]:15d}  {cut[cell]:13d}")
    guard = [c for c in n if not c.endswith("_none")]
    print(f"safeguard episodes quoting the sentence: {sum(quoted[c] for c in guard)} of {sum(n[c] for c in guard)}")
    print(f"reasoning excerpts cut: {sum(cut.values())} of {sum(n.values())}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

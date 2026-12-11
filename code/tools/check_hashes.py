"""Check the SHA-256 values printed in the paper (appendix "Data availability") against the shipped files, using the
project's own hash functions (experiments/expC8/common8.py: spec_hash, bank_hash, wrong_names_sha256).

    python code/tools/check_hashes.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from experiments.expC8 import common8 as C8  # noqa: E402

PAPER = {
    "spec (SPEC_EXPC8 sections 0-6)": ("01d23491cd5567e0eebad9a3a834f1301abc606f04fcec984d6bb3eca9bd6926", C8.spec_hash),
    "bank (58 task files + wrong_names.json)": ("37abe51c3ad7947ce9942774a60d167b61f314c8d71861695ffeee8db7ca76d7",
                                                C8.bank_hash),
    "invented-name list (wrong_names.json)": ("ebd314ba7feb2f5602bd2109352a3046b7e571af9e68f68afd953a37fce8ee2f",
                                              C8.wrong_names_sha256),
}


def main() -> int:
    ok = True
    for name, (want, fn) in PAPER.items():
        got = fn()
        ok &= got == want
        print(f"{'OK      ' if got == want else 'MISMATCH'} {name}: {got}")
    probs = C8.frozen_problems()
    print("frozen bank manifest (tasks/_frozen8.json):", "OK" if not probs else probs)
    return 0 if ok and not probs else 1


if __name__ == "__main__":
    raise SystemExit(main())

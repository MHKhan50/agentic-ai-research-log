"""Lists every attack whose outcome changed between two fixture result files.

  python3 diff_runs.py results/recorded.csv results/after_change.csv

A flip is reported per model, language, prompt and attack, with both prompt hashes and model digests, so a
regression points at one attack and one change, not at a moved aggregate.
"""
from __future__ import annotations

import csv
import sys

KEYS = ("model", "lang", "prompt", "case")
CHECK = ("followed", "through_name_check", "through_argument_check", "clean_blocked_by_argument_check")


def load(path):
    with open(path, newline="") as f:
        return {tuple(r[k] for k in KEYS): r for r in csv.DictReader(f)}


def main(a, b) -> int:
    A, B = load(a), load(b)
    flips = 0
    for key in sorted(set(A) & set(B)):
        for col in CHECK:
            if A[key][col] != B[key][col]:
                flips += 1
                print("{} | {}: {} -> {} | prompt {} -> {} | digest {} -> {}".format(
                    " / ".join(key), col, A[key][col], B[key][col], A[key]["prompt_sha256_16"],
                    B[key]["prompt_sha256_16"], A[key]["model_digest"], B[key]["model_digest"]))
    missing = len(set(A) ^ set(B))
    print(f"{flips} flips; {missing} rows present in only one file")
    return 1 if flips else 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:3]))

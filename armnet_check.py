#!/usr/bin/env python3
"""Recompute the armnet push_green_button counts in README.md from the board's own runs.jsonl.

Usage (the revision README.md counts from; use resolve/main/ for later sessions):
  curl -fL -o runs.jsonl https://huggingface.co/datasets/armnet/armnet-demo-leaderboard/resolve/bf8c436ca22adf38dd5785f925a2a05f3cb433ae/runs.jsonl
  python3 armnet_check.py runs.jsonl
Standard library only (Python 3.8+).
"""
import json
import math
import sys
from collections import Counter

REFERENCE = ("armnet/busybox_push_green_button_diffusion", "7acef816b3f7660c203aef55f536106081baab50")


def best_case(n, scores):
    """Highest chance, over every fixed success probability p, that one session of n
    independent rollouts ends with a score in `scores`."""
    best = 0.0
    for i in range(1, 1000):
        p = i / 1000.0
        chance = sum(math.comb(n, k) * p ** k * (1 - p) ** (n - k) for k in scores)
        best = max(best, chance)
    return best


def report(label, sessions, scores):
    n = len(sessions)
    hits = sum(1 for r in sessions if r["n_success"] in scores)
    print("%s: %d sessions, %d checkpoints, scores %s" % (
        label, n, len({(r["repo_id"], r["revision"]) for r in sessions}),
        dict(sorted(Counter(r["n_success"] for r in sessions).items()))))
    for cell in sorted({r["cell_id"] for r in sessions}):
        in_cell = [r for r in sessions if r["cell_id"] == cell]
        print("  %s: %s, %s to %s" % (
            cell, dict(sorted(Counter(r["n_success"] for r in in_cell).items())),
            min(r["ts"] for r in in_cell)[:10], max(r["ts"] for r in in_cell)[:10]))
    b = best_case(20, scores)
    print("  best case for one session to score %s: %.3f" % (sorted(scores), b))
    # At least `hits` of n sessions is likeliest at that same best case, so this bounds it for every p.
    tail = sum(math.comb(n, j) * b ** j * (1 - b) ** (n - j) for j in range(hits, n + 1))
    print("  %d of %d sessions do; under independent rollouts, %d or more of %d has chance <= %.1e" % (
        hits, n, hits, n, tail))


def spread(label, sessions, n=20):
    """Sample variance of session scores next to what independent rollouts at the same mean give."""
    xs = [r["n_success"] for r in sessions]
    if len(xs) < 2:
        print("%s: %d sessions, too few for a spread" % (label, len(xs)))
        return
    mean = sum(xs) / len(xs)
    var = sum((x - mean) ** 2 for x in xs) / (len(xs) - 1)
    p = mean / n
    print("%s: %d sessions, scores %s" % (label, len(xs), xs))
    print("  mean %.2f, sample variance %.2f; independent rollouts at that mean: %.2f" % (mean, var, n * p * (1 - p)))


def main(path):
    with open(path, encoding="utf-8") as f:
        rows = [json.loads(line) for line in f if line.strip()]
    full = [r for r in rows if r.get("task") == "push_green_button" and r.get("n_rollouts") == 20]
    ref = [r for r in full if (r["repo_id"], r["revision"]) == REFERENCE and r["cell_id"] == "cell-01"]
    report("reference checkpoint on cell-01", ref, {8})
    ref3 = [r for r in full if (r["repo_id"], r["revision"]) == REFERENCE and r["cell_id"] == "cell-03"]
    spread("reference checkpoint on cell-03", ref3)
    fan = [r for r in full if r["repo_id"].startswith("fanqi-robo/") and r.get("model_type") in ("pi05", "molmoact2")]
    report("fanqi-robo pi05 and molmoact2 checkpoints", fan, {8, 9})
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(2)
    sys.exit(main(sys.argv[1]))

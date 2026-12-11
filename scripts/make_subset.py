"""
Pick a label-stratified subset of data/dataset.csv and save the row indices.

    python scripts/make_subset.py --n 120 --seed 42
    python scripts/make_subset.py --n 100 --seed 43 --exclude experiments/subsets/stratified_120.json \
        --out experiments/subsets/stratified_ext100.json

The indices are stored in random order, so a run that stops half way has still covered all
labels roughly in proportion.
"""

import argparse
import csv
import json
import random
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def allocate(counts: dict, n: int) -> dict:
    """Largest-remainder allocation of n over the labels."""
    total = sum(counts.values())
    exact = {k: n * v / total for k, v in counts.items()}
    share = {k: int(x) for k, x in exact.items()}
    for k in sorted(exact, key=lambda k: (share[k] - exact[k], k))[: n - sum(share.values())]:
        share[k] += 1
    return share


def make_subset(rows: list[dict], n: int, seed: int, exclude=()) -> list[int]:
    """Label shares follow the whole dataset; rows in `exclude` are never picked."""
    rng = random.Random(seed)
    per_label = allocate(Counter(r["label"] for r in rows), n)
    picked = []
    for label in sorted(per_label):
        picked += rng.sample([i for i, r in enumerate(rows)
                              if r["label"] == label and i not in exclude], per_label[label])
    rng.shuffle(picked)
    return picked


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=120)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--dataset", default=str(REPO / "data" / "dataset.csv"))
    ap.add_argument("--exclude", nargs="+", default=[], help="Subset files whose rows are skipped")
    ap.add_argument("--out", default=None, help="default experiments/subsets/stratified_<n>.json")
    args = ap.parse_args()

    with open(args.dataset, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    exclude = set()
    for path in args.exclude:
        with open(path, encoding="utf-8") as f:
            exclude |= set(json.load(f)["idx"])
    idx = make_subset(rows, args.n, args.seed, exclude)
    labels = Counter(rows[i]["label"] for i in idx)
    with_url = Counter(rows[i]["label"] for i in idx if rows[i]["if_URL"].startswith("1"))

    out = Path(args.out or REPO / "experiments" / "subsets" / f"stratified_{args.n}.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"n": len(idx), "seed": args.seed, "labels": dict(labels),
                               "excluded": [Path(p).name for p in args.exclude],
                               "with_url": dict(with_url), "idx": idx}) + "\n", encoding="utf-8")
    print(f"{len(idx)} rows -> {out}")
    for label in sorted(labels):
        print(f"  {label:11s} {labels[label]:4d}  with URL: {with_url[label]}")
    print(f"  total with URL: {sum(with_url.values())}, without: {len(idx) - sum(with_url.values())}")


if __name__ == "__main__":
    main()

"""
Subset report on top of evaluate.py: confusion matrix, Wilson 95% intervals, counts of
errors and evidence_missing, and comparison of models on the same rows.

    python experiments/report.py experiments/results/gemini.jsonl --idx-file experiments/subsets/stratified_120.json
    python experiments/report.py gemma3_12b.jsonl qwen.jsonl --match experiments/results/gemini.jsonl

Positive class = smishing or spam.
"""

import argparse
import glob
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from evaluate import load, to_bool  # noqa: E402


def wilson(k: int, n: int, z: float = 1.959964) -> tuple[float, float]:
    """Wilson score interval for k successes out of n."""
    if not n:
        return (0.0, 0.0)
    p = k / n
    centre = p + z * z / (2 * n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return ((centre - half) / (1 + z * z / n), (centre + half) / (1 + z * z / n))


def summarize(recs, wanted=None):
    """recs: {idx: record}. wanted: set of rows to score (None = all in the file)."""
    # evidence_missing và lỗi API được đếm riêng, không vào TP/FP/TN/FN: đó không phải dự đoán
    ids = set(recs) if wanted is None else set(wanted)
    counts = dict(tp=0, fp=0, tn=0, fn=0, errors=0, evidence_missing=0, not_run=0)
    for i in ids:
        rec = recs.get(i)
        if rec is None:
            counts["not_run"] += 1
        elif rec.get("evidence_missing"):
            counts["evidence_missing"] += 1
        elif rec.get("error") or to_bool(rec.get("category")) is None:
            counts["errors"] += 1
        else:
            actual, predicted = rec["label"] != "legitimate", to_bool(rec["category"])
            counts[("t" if actual == predicted else "f") + ("p" if predicted else "n")] += 1
    counts["n"] = counts["tp"] + counts["fp"] + counts["tn"] + counts["fn"]
    return counts


def show(model, summary):
    tp, fp, tn, fn, n = summary["tp"], summary["fp"], summary["tn"], summary["fn"], summary["n"]
    print(f"\n== {model}")
    print(f"scored n={n}  errors={summary['errors']}  evidence_missing={summary['evidence_missing']}  "
          f"not run={summary['not_run']}")
    if not n:
        return
    for name, k, d in (("accuracy", tp + tn, n), ("precision", tp, tp + fp), ("recall", tp, tp + fn)):
        if d:
            lo, hi = wilson(k, d)
            print(f"{name:9s} {k / d:.4f}  [95% CI {lo:.4f}, {hi:.4f}]  ({k}/{d})")
        else:
            print(f"{name:9s} n/a")
    f1 = 2 * tp / (2 * tp + fp + fn) if tp + fp + fn else None
    print(f"f1        {f1:.4f}" if f1 is not None else "f1        n/a")
    print("                 pred legit   pred phishing/spam")
    print(f"true legit       {tn:10d}   {fp:10d}")
    print(f"true phish/spam  {fn:10d}   {tp:10d}")


def read(patterns: list[str]) -> dict:
    """Load result files (glob patterns allowed) as {model: {idx: record}}."""
    paths = [p for pat in patterns for p in (sorted(glob.glob(pat)) or [pat])]
    return load(paths)


def wanted_rows(args):
    """Rows to score from --idx-file and --match (None = every row in the files)."""
    wanted = None
    if args.idx_file:
        with open(args.idx_file, encoding="utf-8") as f:
            wanted = set(json.load(f)["idx"])
    if args.match:
        scored = {i for recs in read(args.match).values() for i, r in recs.items()
                  if not r.get("error") and not r.get("evidence_missing")
                  and to_bool(r.get("category")) is not None}
        wanted = scored if wanted is None else wanted & scored
        print(f"matched rows: {len(wanted)}")
    return wanted


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--idx-file", default=None, help="Score only these rows")
    ap.add_argument("--match", nargs="+", default=None,
                    help="Score only rows that were scored successfully in these result files")
    args = ap.parse_args(argv)

    wanted = wanted_rows(args)
    for model, recs in read(args.files).items():
        show(model, summarize(recs, wanted))


if __name__ == "__main__":
    main()

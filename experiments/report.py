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


def wilson(k, n, z=1.959964):
    if not n:
        return (0.0, 0.0)
    p = k / n
    centre = p + z * z / (2 * n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return ((centre - half) / (1 + z * z / n), (centre + half) / (1 + z * z / n))


def summarize(recs, wanted=None):
    """recs: {idx: record}. wanted: set of rows to score (None = all in the file)."""
    ids = set(recs) if wanted is None else set(wanted)
    s = dict(tp=0, fp=0, tn=0, fn=0, errors=0, evidence_missing=0, not_run=0)
    for i in ids:
        r = recs.get(i)
        if r is None:
            s["not_run"] += 1
        elif r.get("evidence_missing"):
            s["evidence_missing"] += 1
        elif r.get("error") or to_bool(r.get("category")) is None:
            s["errors"] += 1
        else:
            y, p = r["label"] != "legitimate", to_bool(r["category"])
            s[("t" if y == p else "f") + ("p" if p else "n")] += 1
    s["n"] = s["tp"] + s["fp"] + s["tn"] + s["fn"]
    return s


def show(model, s):
    tp, fp, tn, fn, n = s["tp"], s["fp"], s["tn"], s["fn"], s["n"]
    print(f"\n== {model}")
    print(f"scored n={n}  errors={s['errors']}  evidence_missing={s['evidence_missing']}  "
          f"not run={s['not_run']}")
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


def read(patterns):
    paths = [p for pat in patterns for p in (sorted(glob.glob(pat)) or [pat])]
    return load(paths)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--idx-file", default=None, help="Score only these rows")
    ap.add_argument("--match", nargs="+", default=None,
                    help="Score only rows that were scored successfully in these result files")
    args = ap.parse_args(argv)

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
    for model, recs in read(args.files).items():
        show(model, summarize(recs, wanted))


if __name__ == "__main__":
    main()

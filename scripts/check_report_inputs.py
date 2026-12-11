"""
Check the result files teammates fill in for the Lab 03 report, and print the metrics they imply.

    python scripts/check_report_inputs.py docs/report_inputs/data

Recognised files (see docs/report_inputs/README.md):
  <D1|D2>__<model>__<condition>.jsonl|csv   per-SMS predictions (run_benchmark.py format)
  D2_dataset.csv                            Vietnamese dataset with labels
  explanation_audit.csv, user_study_tasks.csv, user_study_sus.csv, stage_latency.csv

Rows whose first field starts with EXAMPLE are template examples: they are reported and skipped.
Exit code 1 if any error was found. Standard library only.
"""

import csv
import json
import re
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

LABELS = {"D1": {"legitimate", "spam", "smishing"}, "D2": {"safe", "advertisement", "scam"}}
D1_SIZE = 1200
PRED_COLS = ["idx", "label", "model", "category", "error", "seconds"]  # detection_failed: optional (absent on error rows)
RUN_NAME = re.compile(r"^(D1|D2)__([^_][^/]*?)__([A-Za-z0-9_\-]+)\.(jsonl|csv)$")

errors = 0
warnings = 0


def err(msg):
    global errors
    errors += 1
    print(f"  ERROR: {msg}")


def warn(msg):
    global warnings
    warnings += 1
    print(f"  warn:  {msg}")


def to_bool(v):
    if isinstance(v, bool):
        return v
    if v is None:
        return None
    s = str(v).strip().lower()
    if s in ("true", "1", "yes"):
        return True
    if s in ("false", "0", "no"):
        return False
    return None


def to_float(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def is_example(row):
    first = next(iter(row.values()), "") if row else ""
    return str(first).startswith("EXAMPLE")


def read_rows(path):
    """Return (rows, columns). Example rows are dropped with a warning."""
    if path.suffix == ".jsonl":
        rows = []
        with open(path, encoding="utf-8") as f:
            for n, line in enumerate(f, 1):
                if not line.strip():
                    continue
                try:
                    rows.append(json.loads(line))
                except json.JSONDecodeError as e:
                    err(f"line {n} is not valid JSON ({e})")
        cols = sorted({k for r in rows for k in r})
    else:
        with open(path, encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            rows = list(reader)
            cols = reader.fieldnames or []
    examples = [r for r in rows if is_example(r)]
    if examples:
        warn(f"{len(examples)} EXAMPLE row(s) still in the file (skipped); delete them before sending")
    return [r for r in rows if not is_example(r)], cols


def need_cols(cols, wanted):
    missing = [c for c in wanted if c not in cols]
    if missing:
        err(f"missing column(s): {', '.join(missing)}")
    return not missing


def pct(x):
    return f"{100 * x:.2f}"


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / d
    return (c - h, c + h)


def binary_metrics(pairs):
    """pairs: list of (y_true_bool, y_pred_bool)."""
    tp = sum(1 for y, p in pairs if y and p)
    fp = sum(1 for y, p in pairs if not y and p)
    tn = sum(1 for y, p in pairs if not y and not p)
    fn = sum(1 for y, p in pairs if y and not p)
    n = tp + fp + tn + fn
    prec = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    acc = (tp + tn) / n if n else 0.0
    lo, hi = wilson(tp + tn, n)
    print(f"    n={n}  acc {pct(acc)} [95% CI {pct(lo)}–{pct(hi)}]  P {pct(prec)}  R {pct(rec)}  F1 {pct(f1)}"
          f"  | TP {tp} FP {fp} TN {tn} FN {fn}")


def check_predictions(path, dataset, d2_labels):
    rows, cols = read_rows(path)
    if not need_cols(cols, PRED_COLS):
        return
    # D2 runs from run_benchmark.py carry the dataset's own id next to the row number
    key = (lambda r: str(r.get("id") or r["idx"])) if dataset == "D2" else (lambda r: str(r["idx"]))
    ids = Counter(key(r) for r in rows)
    dups = [i for i, c in ids.items() if c > 1]
    if dups:
        err(f"duplicate idx: {dups[:10]}")
    models = {r["model"] for r in rows}
    if len(models) > 1:
        err(f"more than one model in one run file: {models}")

    scored, failed, fallbacks, secs = [], 0, 0, []
    for r in rows:
        lab = r["label"]
        if lab not in LABELS[dataset]:
            err(f"idx {r['idx']}: label '{lab}' not in {sorted(LABELS[dataset])}")
            continue
        if dataset == "D2" and d2_labels is not None:
            truth = d2_labels.get(key(r))
            if truth is None:
                err(f"id {key(r)} not found in D2_dataset.csv")
            elif truth != lab:
                err(f"id {key(r)}: label '{lab}' differs from D2_dataset.csv ('{truth}')")
        p = to_bool(r.get("category"))
        has_err = bool(str(r.get("error") or "").strip())
        if has_err or p is None:
            failed += 1
            if p is not None and has_err:
                warn(f"idx {r['idx']}: has both an error and a category; counted as failed")
            continue
        if to_bool(r.get("detection_failed")):
            fallbacks += 1
        scored.append((lab, p))
        s = to_float(r.get("seconds"))
        if s is not None:
            secs.append(s)

    print(f"  model {', '.join(sorted(models))}: rows {len(rows)}, scored {len(scored)}, "
          f"failed/unparsed {failed}, detection fallbacks {fallbacks}")
    if dataset == "D1":
        if len(rows) != D1_SIZE:
            warn(f"D1 run has {len(rows)} rows, expected {D1_SIZE} (partial run: say so in the run card)")
        bad = [i for i in ids if not str(i).isdigit() or not 0 <= int(i) < D1_SIZE]
        if bad:
            err(f"D1 idx outside 0..{D1_SIZE - 1}: {bad[:10]}")
    elif d2_labels is not None and len(rows) != len(d2_labels):
        warn(f"D2 run covers {len(rows)} of {len(d2_labels)} SMS in D2_dataset.csv")

    if not scored:
        return
    flagged = defaultdict(lambda: [0, 0])
    for lab, p in scored:
        flagged[lab][0] += p
        flagged[lab][1] += 1
    print("    flagged as malicious, per true label: " +
          ", ".join(f"{lab} {k}/{n} ({pct(k / n)}%)" for lab, (k, n) in sorted(flagged.items())))
    if dataset == "D1":
        print("    binary, positive = spam ∪ smishing (as in the paper):")
        binary_metrics([(lab != "legitimate", p) for lab, p in scored])
    else:
        print("    binary A, positive = scam ∪ advertisement:")
        binary_metrics([(lab != "safe", p) for lab, p in scored])
        print("    binary B, positive = scam only (advertisement counted as not malicious):")
        binary_metrics([(lab == "scam", p) for lab, p in scored])
    if secs:
        secs.sort()
        p95 = secs[min(len(secs) - 1, int(round(0.95 * (len(secs) - 1))))]
        print(f"    seconds/SMS: median {statistics.median(secs):.1f}  p95 {p95:.1f}  max {secs[-1]:.1f}")
    else:
        warn("no 'seconds' values: latency cannot be reported")


def kappa(a, b):
    n = len(a)
    if n == 0:
        return None
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    pe = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / (n * n)
    return (po - pe) / (1 - pe) if pe < 1 else 1.0


def check_d2_dataset(path):
    rows, cols = read_rows(path)
    if not need_cols(cols, ["id", "SMS", "label", "if_URL", "if_phone", "source"]):
        return None
    labels = {}
    for r in rows:
        if r["label"] not in LABELS["D2"]:
            err(f"id {r['id']}: label '{r['label']}' not in {sorted(LABELS['D2'])}")
        if r["id"] in labels:
            err(f"duplicate id {r['id']}")
        labels[r["id"]] = r["label"]
    texts = Counter(" ".join(r["SMS"].lower().split()) for r in rows)
    dup_text = sum(c - 1 for c in texts.values() if c > 1)
    if dup_text:
        warn(f"{dup_text} exact duplicate SMS text(s)")
    leaks = [r["id"] for r in rows if re.search(r"(\+?84|0)\d{9,10}", r["SMS"])]
    if leaks:
        warn(f"possible unmasked phone numbers in ids {leaks[:10]} (mask as [PHONE])")
    c = Counter(r["label"] for r in rows)
    print(f"  {len(rows)} SMS: " + ", ".join(f"{k} {c[k]}" for k in sorted(LABELS["D2"])) +
          f"; with URL {sum(r['if_URL'] == '1' for r in rows)}, with phone {sum(r['if_phone'] == '1' for r in rows)}")
    if "annotator_1" in cols and "annotator_2" in cols:
        both = [(r["annotator_1"], r["annotator_2"]) for r in rows if r["annotator_1"] and r["annotator_2"]]
        if both:
            k = kappa([a for a, _ in both], [b for _, b in both])
            agree = sum(a == b for a, b in both) / len(both)
            print(f"  annotator agreement on {len(both)} SMS: {pct(agree)}%  Cohen's kappa {k:.3f}")
        else:
            warn("annotator_1/annotator_2 are empty: no agreement figure")
    return labels


def check_explanations(path):
    rows, cols = read_rows(path)
    if not need_cols(cols, ["run", "idx", "rater", "completeness", "factual_consistency"]):
        return
    comp = [to_float(r["completeness"]) for r in rows]
    fact = [to_float(r["factual_consistency"]) for r in rows]
    if any(v is None or not 0 <= v <= 3 for v in comp):
        err("completeness must be 0..3")
    if any(v is None or v not in (0, 1) for v in fact):
        err("factual_consistency must be 0 or 1")
    for r in rows:
        parts = [to_float(r.get(k)) for k in ("has_decision", "has_explanation", "has_advice")]
        if all(p is not None for p in parts) and sum(parts) != to_float(r["completeness"]):
            warn(f"{r['run']} idx {r['idx']} {r['rater']}: completeness != sum of has_* columns")
    items = {(r["run"], r["idx"]) for r in rows}
    raters = {r["rater"] for r in rows}
    print(f"  {len(items)} explanations, {len(raters)} rater(s)")
    if comp and None not in comp and None not in fact:
        print(f"  mean completeness {statistics.mean(comp):.2f}/3, mean factual consistency {statistics.mean(fact):.2f}/1")
    by_item = defaultdict(dict)
    for r in rows:
        by_item[(r["run"], r["idx"])][r["rater"]] = (r["completeness"], r["factual_consistency"])
    pairs = [v for v in by_item.values() if len(v) >= 2]
    if pairs:
        same = sum(len(set(v.values())) == 1 for v in pairs)
        print(f"  raters gave identical scores on {same}/{len(pairs)} doubly-rated items ({pct(same / len(pairs))}%)")
    elif len(raters) < 2:
        warn("only one rater: inter-rater agreement cannot be reported")


def check_user_tasks(path):
    rows, cols = read_rows(path)
    if not need_cols(cols, ["participant_id", "condition", "condition_order", "task_id", "true_label",
                            "user_answer", "correct", "decision_time_s"]):
        return
    by = defaultdict(lambda: {"c": [], "t": []})
    for r in rows:
        ok = to_bool(r["correct"])
        if ok is None:
            err(f"{r['participant_id']} task {r['task_id']}: correct must be 0/1")
            continue
        if (r["user_answer"] == r["true_label"]) != ok:
            warn(f"{r['participant_id']} task {r['task_id']}: 'correct' disagrees with user_answer vs true_label")
        by[r["condition"]]["c"].append(ok)
        t = to_float(r["decision_time_s"])
        if t is not None:
            by[r["condition"]]["t"].append(t)
    people = {r["participant_id"] for r in rows}
    print(f"  {len(people)} participant(s), {len(rows)} answers")
    for cond, v in sorted(by.items()):
        n = len(v["c"])
        med = f"{statistics.median(v['t']):.1f}s" if v["t"] else "n/a"
        print(f"  {cond}: accuracy {sum(v['c'])}/{n} ({pct(sum(v['c']) / n)}%), median decision time {med}")
    orders = Counter((r["participant_id"], r["condition"], r["condition_order"]) for r in rows)
    first = Counter(c for (p, c, o) in orders if o == "1")
    if len(by) == 2 and len(first) < 2:
        warn("every participant did the same condition first: order effects are not counterbalanced")


def check_sus(path):
    rows, cols = read_rows(path)
    q = [f"q{i}" for i in range(1, 11)]
    if not need_cols(cols, ["participant_id", "condition"] + q):
        return
    scores = defaultdict(list)
    for r in rows:
        vals = [to_float(r[k]) for k in q]
        if any(v is None or not 1 <= v <= 5 for v in vals):
            err(f"{r['participant_id']}: q1..q10 must be 1..5")
            continue
        s = sum((v - 1) if i % 2 == 0 else (5 - v) for i, v in enumerate(vals)) * 2.5
        scores[r["condition"]].append(s)
    for cond, s in sorted(scores.items()):
        print(f"  SUS {cond}: mean {statistics.mean(s):.1f} (n={len(s)})")


def check_stages(path):
    rows, cols = read_rows(path)
    if not need_cols(cols, ["run", "idx", "stage", "seconds"]):
        return
    by = defaultdict(list)
    for r in rows:
        s = to_float(r["seconds"])
        if s is None:
            err(f"{r['run']} idx {r['idx']} {r['stage']}: seconds is not a number")
            continue
        by[(r["run"], r["stage"])].append(s)
    for (run, stage), s in sorted(by.items()):
        print(f"  {run} / {stage}: median {statistics.median(s):.1f}s (n={len(s)})")


def main():
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(2)
    root = Path(sys.argv[1])
    files = sorted(p for p in root.rglob("*") if p.is_file() and p.suffix in (".csv", ".jsonl"))
    if not files:
        print(f"no .csv/.jsonl files under {root}")
        sys.exit(1)

    d2_labels = None
    d2 = [p for p in files if p.name == "D2_dataset.csv"]
    if d2:
        print(f"\n== {d2[0].relative_to(root)}  (D2 dataset)")
        d2_labels = check_d2_dataset(d2[0])

    handlers = {
        "explanation_audit.csv": check_explanations,
        "user_study_tasks.csv": check_user_tasks,
        "user_study_sus.csv": check_sus,
        "stage_latency.csv": check_stages,
    }
    for p in files:
        if p.name == "D2_dataset.csv":
            continue
        m = RUN_NAME.match(p.name)
        if m:
            print(f"\n== {p.relative_to(root)}  (run: dataset {m.group(1)}, model {m.group(2)}, condition {m.group(3)})")
            check_predictions(p, m.group(1), d2_labels)
        elif p.name in handlers:
            print(f"\n== {p.relative_to(root)}")
            handlers[p.name](p)
        else:
            print(f"\n== {p.relative_to(root)}")
            warn("file name not recognised: rename it as in docs/report_inputs/README.md")

    if any(RUN_NAME.match(p.name) and p.name.startswith("D2") for p in files) and d2_labels is None:
        warn("D2 predictions found but no D2_dataset.csv")
    print(f"\n{errors} error(s), {warnings} warning(s)")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()

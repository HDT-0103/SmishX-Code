"""Dataset audit and deterministic group-stratified evaluation manifests."""
import csv
import json
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

from smishx.utils import atomic_json, file_hash, fingerprint

D1_LABELS = {"legitimate": "legitimate", "spam": "spam", "smishing": "phishing"}
D2_LABELS = {"Safe": "legitimate", "Advertisement": "spam", "Scam": "phishing"}


def normalize(text):
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def load_dataset(path, dataset_id="D1", approval=None):
    if dataset_id=='D2':
        rights=approval or json.loads(Path(path).with_name('provenance.json').read_text(encoding='utf-8'))
        if not all(rights.get(k) is True for k in ('rights_confirmed','privacy_reviewed','labels_reviewed','genuinely_independent','approved_for_lab')):
            raise ValueError('BLOCKED_DATA: D2 provenance approval missing')
        if file_hash(path) not in (rights.get('source_sha256'),rights.get('dataset_sha256')):
            raise ValueError('BLOCKED_DATA: D2 provenance fingerprint mismatch')
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        raise ValueError("BLOCKED_DATA: dataset has no approved records")
    converted = []
    for i, row in enumerate(rows):
        if dataset_id == "D1":
            text, label = row["SMS"], D1_LABELS[row["label"]]
            sample_id = f"D1-{i:04d}"
        else:
            text, label = row["text"], D2_LABELS[row["label"]]
            sample_id = row["sample_id"]
            if row.get("approved") != "true" or row.get("is_synthetic") != "false" or row.get("privacy_reviewed") != "true":
                raise ValueError("BLOCKED_DATA: D2 needs approved genuine privacy-reviewed samples")
            if not row.get('source_id') or not row.get('license') or row.get('is_translated')=='true':
                raise ValueError('BLOCKED_DATA: source/license missing or translated substitute')
        if not text.strip():
            raise ValueError("empty SMS")
        converted.append({"sample_id": sample_id, "text": text, "label": label,
                          "original_label": row["label"], "normalized_sha256": fingerprint(normalize(text))})
    if len({r["sample_id"] for r in converted}) != len(converted):
        raise ValueError("duplicate sample_id")
    return converted


def duplicate_groups(rows, threshold=0.85):
    """Union exact normalized duplicates and token-set Jaccard >= threshold.

    Conservative template grouping also masks URLs/numbers. This is a documented
    grouping heuristic, not a guarantee that all paraphrases are detected.
    """
    parent = list(range(len(rows)))
    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    def union(a, b):
        a, b = find(a), find(b)
        parent[max(a, b)] = min(a, b)
    exact, templates, tokens = {}, {}, []
    for i, row in enumerate(rows):
        norm = normalize(row["text"])
        template = re.sub(r"https?://\S+|www\.\S+", "<url>", norm)
        template = re.sub(r"\d+", "<n>", template)
        for key, table in [(norm, exact), (template, templates)]:
            if key in table:
                union(i, table[key])
            else:
                table[key] = i
        tokens.append(set(re.findall(r"\w+", norm)))
    for i, a in enumerate(tokens):
        if not a:
            continue
        for j in range(i):
            b = tokens[j]
            if not b or min(len(a), len(b)) / max(len(a), len(b)) < threshold:
                continue
            if len(a & b) / len(a | b) >= threshold:
                union(i, j)
    return [f"group-{find(i):04d}" for i in range(len(rows))]


def audit_and_manifest(path, dataset_id="D1", seed=42):
    rows = load_dataset(path, dataset_id)
    groups = duplicate_groups(rows)
    raw_counts = Counter(r["text"] for r in rows)
    normalized_counts = Counter(r["normalized_sha256"] for r in rows)
    by_group = defaultdict(list)
    for row, group in zip(rows, groups):
        by_group[group].append(row)
    group_labels = {g: "|".join(sorted({r["label"] for r in rr})) for g, rr in by_group.items()}
    strata = defaultdict(list)
    for group, label in group_labels.items():
        strata[label].append(group)
    development = set()
    for label, gg in strata.items():
        ordered = sorted(gg, key=lambda g: fingerprint([seed, label, g]))
        count = max(1, round(len(ordered) * .2)) if len(ordered) > 1 else 0
        development.update(ordered[:count])
    entries = [{"sample_id": row["sample_id"], "label": row["label"], "group_id": group,
                "normalized_sha256": row["normalized_sha256"],
                "split": "dev" if group in development else "test"} for row, group in zip(rows, groups)]
    invalid = []
    if dataset_id == "D1":
        with Path(path).open(encoding="utf-8-sig", newline="") as f:
            for i, row in enumerate(csv.DictReader(f)):
                bad = {c: row[c] for c in ("if_URL", "if_phone", "if_email") if row[c] not in ("0", "1")}
                if bad:
                    invalid.append({"sample_id": f"D1-{i:04d}", "invalid_fields": bad})
    audit = {"dataset_id": dataset_id, "dataset_sha256": file_hash(path), "n": len(rows),
             "labels_original": dict(Counter(r["original_label"] for r in rows)),
             "labels_adapted": dict(Counter(r["label"] for r in rows)),
             "exact_duplicate_excess": sum(n-1 for n in raw_counts.values()),
             "normalized_duplicate_excess": sum(n-1 for n in normalized_counts.values()),
             "near_template_groups": len(by_group), "invalid_metadata": invalid,
             "raw_modified": False, "normalization": "NFKC + casefold + whitespace",
             "near_duplicate_method": "token Jaccard >= 0.85 OR URL/number-masked template equality",
             "conflicting_group_labels": sum(len({r['label'] for r in rr}) > 1 for rr in by_group.values())}
    manifest = {"schema_version": "1", "dataset_id": dataset_id, "dataset_sha256": file_hash(path),
                "seed": seed, "split_method": "deterministic group-stratification ~20% dev; remainder frozen test",
                "entries": entries}
    manifest["manifest_sha256"] = fingerprint(manifest)
    return audit, manifest


def select_samples(rows, manifest, split="test", limit=None, seed=42):
    if manifest["dataset_sha256"] is None:
        raise ValueError("manifest fingerprint missing")
    allowed = {r["sample_id"] for r in manifest["entries"] if split == "all" or r["split"] == split}
    exposures=Path(__file__).resolve().parents[1]/'data/manifests/runtime_exposures.json'
    if split=='test' and manifest.get('dataset_id')=='D1' and exposures.exists():
        observed=json.loads(exposures.read_text(encoding='utf-8'))
        if observed['dataset_sha256']!=manifest['dataset_sha256']:
            raise ValueError('runtime exposure list belongs to another dataset')
        exposed=set(observed['sample_ids'])
        groups={r['group_id'] for r in manifest['entries'] if r['sample_id'] in exposed}
        allowed-={r['sample_id'] for r in manifest['entries'] if r['group_id'] in groups}
    strata = defaultdict(list)
    for r in rows:
        if r["sample_id"] in allowed:
            strata[r["label"]].append(r)
    for label in strata:
        strata[label].sort(key=lambda r: fingerprint([seed, r["sample_id"]]))
    selected = []
    # Proportional deterministic sample; same IDs for every provider/condition.
    target = min(limit or len(allowed), len(allowed))
    total = sum(map(len, strata.values()))
    taken = Counter()
    while len(selected) < target:
        label = max((k for k in strata if taken[k] < len(strata[k])),
                    key=lambda k: (len(strata[k]) / total * (len(selected)+1) - taken[k], k))
        selected.append(strata[label][taken[label]])
        taken[label] += 1
    return selected

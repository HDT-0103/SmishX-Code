#!/usr/bin/env bash
# D2 (independent Vietnamese dataset) end to end: check -> evidence -> Kaggle -> results.
#
#   bash scripts/d2_pipeline.sh check <D2_dataset.csv>   # copy into data/ and validate
#   bash scripts/d2_pipeline.sh evidence                 # collect web evidence ON THIS MACHINE (opens the URLs)
#   bash scripts/d2_pipeline.sh upload                   # code + D2 + evidence -> private Kaggle datasets
#   bash scripts/d2_pipeline.sh push                     # start qwen3-vl:8b and gemma3:12b notebooks on Kaggle
#   bash scripts/d2_pipeline.sh status                   # notebook status
#   bash scripts/d2_pipeline.sh fetch                    # download, merge shards, validate, print metrics
#   bash scripts/d2_pipeline.sh share                    # zip D2 + evidence for the teammates
#
# Kaggle account: whatever token ~/.kaggle/access_token holds (KAGGLE_USER below must match).
# Kaggle notebooks never open the D2 URLs: run_benchmark.py --evidence-dir blocks all
# non-localhost connections. Only `evidence` opens them, and only on this machine.
set -euo pipefail
cd "$(dirname "$0")/.."

KAGGLE_USER="${KAGGLE_USER:-manhhodinh}"
PY="${PY:-venv/bin/python}"
D2="${D2:-data/D2_dataset.csv}"
EVID=evidence_d2
EVID_DS="$KAGGLE_USER/smishx-d2-evidence"
OUT=docs/report_inputs/data
# model tag | notebook slug | file-name model id
MODELS=(
  "qwen3-vl:8b-instruct|smishx-d2-qwen3-vl-8b|qwen3-vl-8b-instruct"
  "gemma3:12b|smishx-d2-gemma3-12b|gemma3-12b"
)

need_d2() { [ -f "$D2" ] || { echo "no $D2: run 'check <file>' first"; exit 1; }; }

wait_dataset() {  # Kaggle must finish processing a dataset before a notebook can mount it
  for _ in $(seq 1 60); do
    s=$(kaggle datasets status "$1" 2>&1 | tail -1)
    [ "$s" = "ready" ] && { echo "$1 ready"; return; }
    echo "$1: $s ... waiting"; sleep 20
  done
  echo "$1 still not ready; check it on kaggle.com before 'push'"; exit 1
}

case "${1:-}" in
check)
  src="${2:?path to D2_dataset.csv}"
  [ -f "$D2" ] && cmp -s "$src" "$D2" || cp "$src" "$D2"
  tmp=$(mktemp -d); cp "$D2" "$tmp/D2_dataset.csv"
  "$PY" scripts/check_report_inputs.py "$tmp"
  "$PY" - "$D2" <<'EOF'
import csv, sys
sys.path.insert(0, "scripts")
from collect_evidence import extract_urls
rows = list(csv.DictReader(open(sys.argv[1], encoding="utf-8-sig")))
found = sum(1 for r in rows if extract_urls(r["SMS"]))
flag = sum(1 for r in rows if r["if_URL"].strip() == "1")
print(f"URL check: if_URL=1 in {flag} SMS; the evidence collector finds URLs in {found} SMS")
miss = [r["id"] for r in rows if r["if_URL"].strip() == "1" and not extract_urls(r["SMS"])]
if miss:
    print("  if_URL=1 but no URL found by the collector (no evidence for these):", ", ".join(miss[:20]))
EOF
  ;;

evidence)
  need_d2
  echo "This opens every URL in $D2 from this machine (headless, sandboxed Chrome)."
  "$PY" scripts/collect_evidence.py --dataset "$D2" --out "$EVID" 2>&1 | tee evidence_d2_collect.log
  "$PY" - "$EVID" <<'EOF'
import json, sys, pathlib
d = pathlib.Path(sys.argv[1])
recs = [json.loads(p.read_text()) for p in (d / "urls").glob("*.json")]
print(f"evidence: {len(recs)} URLs, {len(list((d / 'screens').glob('*.png')))} screenshots, "
      f"{sum(1 for r in recs if r.get('final_url'))} resolved")
EOF
  ;;

upload)
  need_d2; [ -f "$EVID/index.json" ] || { echo "no $EVID/index.json: run 'evidence' first"; exit 1; }
  bash kaggle/build_dataset.sh "$KAGGLE_USER" update
  B=kaggle/build/smishx-d2-evidence
  rm -rf "$B" && mkdir -p "$B" && cp -R "$EVID"/. "$B"/
  printf '{ "title": "smishx-d2-evidence", "id": "%s", "licenses": [{ "name": "other" }] }\n' "$EVID_DS" > "$B/dataset-metadata.json"
  if kaggle datasets status "$EVID_DS" >/dev/null 2>&1; then
    kaggle datasets version -p "$B" -m "D2 evidence" --dir-mode zip
  else
    kaggle datasets create -p "$B" --dir-mode zip
  fi
  wait_dataset "$KAGGLE_USER/smishx-code"
  wait_dataset "$EVID_DS"
  ;;

push)
  for m in "${MODELS[@]}"; do
    IFS='|' read -r tag slug _ <<<"$m"
    "$PY" kaggle/make_offline_notebook.py --user "$KAGGLE_USER" --model "$tag" --slug "$slug" \
      --dataset "$D2" --evidence-dataset "$EVID_DS"
    kaggle kernels push -p "kaggle/build/$slug"
  done
  echo "Pushed. Kaggle runs at most 2 GPU notebooks at once; ~300 SMS take about 1 h per model."
  ;;

status)
  for m in "${MODELS[@]}"; do IFS='|' read -r _ slug _ <<<"$m"; kaggle kernels status "$KAGGLE_USER/$slug"; done
  ;;

fetch)
  need_d2; mkdir -p "$OUT"; cp "$D2" "$OUT/D2_dataset.csv"
  for m in "${MODELS[@]}"; do
    IFS='|' read -r tag slug fid <<<"$m"
    dir="experiments/results/d2/$slug"; mkdir -p "$dir"
    kaggle kernels output "$KAGGLE_USER/$slug" -p "$dir" -o
    shards=$(find "$dir" -name '*.shard*.jsonl')
    [ -n "$shards" ] || { echo "no results yet for $slug"; continue; }
    cat $shards > "$OUT/D2__${fid}__full.jsonl"
    echo "$tag: $(wc -l < "$OUT/D2__${fid}__full.jsonl") SMS -> $OUT/D2__${fid}__full.jsonl"
  done
  "$PY" scripts/check_report_inputs.py "$OUT" || true
  ;;

share)
  need_d2; mkdir -p dist
  rm -f dist/D2_share.zip
  zip -qr dist/D2_share.zip "$D2" "$EVID" -x '*.DS_Store'
  echo "dist/D2_share.zip: give it to the teammates. They unzip it at the repo root and run"
  echo "  python experiments/run_benchmark.py --model <model> --dataset data/D2_dataset.csv --evidence-dir evidence_d2 --out D2__<model>__full.jsonl"
  ;;

*)
  sed -n 2,16p "$0"; exit 1
  ;;
esac

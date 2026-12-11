#!/usr/bin/env bash
# Package the code + dataset as a private Kaggle dataset (<user>/smishx-code).
#   bash kaggle/build_dataset.sh <kaggle-username>          # first time: create
#   bash kaggle/build_dataset.sh <kaggle-username> update   # later: new version
set -euo pipefail
USER_NAME="${1:?kaggle username}"
cd "$(dirname "$0")/.."
B=kaggle/build/smishx-code
rm -rf "$B" && mkdir -p "$B"/{data,experiments,scripts}
# No crawler: model runs on Kaggle use pre-collected evidence and never open URLs
cp main.py config.py requirements.txt "$B"/
cp data/dataset.csv "$B"/data/
[ -f data/D2_dataset.csv ] && cp data/D2_dataset.csv "$B"/data/   # independent dataset (Lab 03 D2)
cp experiments/run_benchmark.py experiments/evaluate.py experiments/llm_guard.py "$B"/experiments/
cp scripts/collect_evidence.py "$B"/scripts/  # URL pattern used by run_benchmark
cat > "$B"/dataset-metadata.json <<EOF
{ "title": "smishx-code", "id": "${USER_NAME}/smishx-code", "licenses": [{ "name": "other" }] }
EOF
if [ "${2:-}" = "update" ]; then
  kaggle datasets version -p "$B" -m "update code" --dir-mode zip
else
  kaggle datasets create -p "$B" --dir-mode zip
fi

"""Recompute classification/coverage/latency from SMS-free published CSV; no model or key needed."""
import argparse
import csv
import json
from pathlib import Path
from .metrics import score
from .data import load_dataset
from smishx.utils import atomic_json,file_hash


def recompute(directory):
    directory=Path(directory)
    manifest=json.loads((directory/'manifest.json').read_text(encoding='utf-8'))
    if manifest.get('source')!='MEASURED' or manifest['original_manifest']['execution_kind']!='real_inference':
        raise ValueError('genuine measured export required')
    path=directory/'predictions.csv'
    if file_hash(path)!=manifest.get('public_predictions_sha256'):
        raise ValueError('public prediction checksum mismatch')
    with path.open(encoding='utf-8',newline='') as f:rows=list(csv.DictReader(f))
    records=[]
    for row in rows:
        row['prediction_binary']=row['prediction_binary'] or None
        row['prediction_subtype']=row['prediction_subtype'] or None
        row['latency_ms']=float(row['latency_ms']) if row.get('latency_ms') else None
        row['execution_kind']='real_inference'  # bound to measured manifest and exported checksum above
        records.append(row)
    original=manifest['original_manifest']
    if original['protocol']['config']['dataset_id']=='D1':
        root=Path(__file__).resolve().parents[1]
        dataset=root/'data/dataset.csv'
        if file_hash(dataset)!=original['protocol']['dataset_sha256']:raise ValueError('D1 fingerprint mismatch')
        truth={r['sample_id']:r['label'] for r in load_dataset(dataset)}
        if any(r['ground_truth']!=truth.get(r['sample_id']) for r in records):raise ValueError('public ground truth mismatch')
    measured=score(records)
    keys=('attempted_n','success_n','failed_n','abstain_n','scored_n','coverage','failure_rate','positive_class',
          'binary','three_class','latency_ms','context_status_counts')
    return {'source':'MEASURED_RECOMPUTED_FROM_PUBLIC_TABLE','run_id':original['run_id'],
            **{k:measured[k] for k in keys},
            'not_recomputed':'Token/call counters, private explanations and inference traces are not inferred from CSV.'}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('directory');p.add_argument('--out',required=True);a=p.parse_args()
    result=recompute(a.directory);atomic_json(a.out,result)
    print(f"Recomputed real table: attempted={result['attempted_n']} scored={result['scored_n']}")


if __name__=='__main__':main()

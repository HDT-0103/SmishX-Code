"""Export recomputed model metrics and SMS-free prediction tables."""
import argparse
import csv
import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from experiments.run import read_predictions,export_metrics
from smishx.utils import atomic_json,file_hash,utc_now


def check_output_owner(out,run_id):
    out=Path(out)
    if not out.exists():return
    manifest=out/'manifest.json'
    if manifest.exists():
        previous=json.loads(manifest.read_text(encoding='utf-8'))
        if previous.get('original_manifest',{}).get('run_id')!=run_id:
            raise ValueError('output belongs to another run; choose a separate output directory')
    elif any(out.iterdir()):
        raise ValueError('non-empty output without provenance; choose a separate output directory')


def export_run(run,out):
    run,out=Path(run),Path(out)
    manifest=json.loads((run/'manifest.json').read_text(encoding='utf-8'))
    if manifest.get('execution_kind')!='real_inference':raise ValueError('mock run cannot be exported as evidence')
    records=read_predictions(run/'predictions.jsonl',manifest['run_id'])
    if not records:raise ValueError('NOT_RUN: no inference records')
    check_output_owner(out,manifest['run_id'])
    out.mkdir(parents=True,exist_ok=True)
    metrics=export_metrics(out,records)
    source_map=Path('experiments/source_commits.json')
    source_commits=json.loads(source_map.read_text(encoding='utf-8')) if source_map.exists() else {}
    atomic_json(out/'manifest.json',{'source':'MEASURED','original_manifest':manifest,
                                    'resolved_execution_source_commit':source_commits.get(manifest['protocol']['source_sha256']),
                                    'private_predictions_sha256':file_hash(run/'predictions.jsonl'),
                                    'exported_utc':utc_now(),'privacy':'No raw SMS or snapshot bodies exported.'})
    fields=['sample_id','ground_truth','status','prediction_binary','prediction_subtype','context_status','provider','model_id',
            'latency_ms','error_type','run_id']
    with (out/'predictions.csv').open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
        for r in records:w.writerow({k:r.get(k) for k in fields})
    public_manifest=json.loads((out/'manifest.json').read_text(encoding='utf-8'))
    public_manifest['public_predictions_sha256']=file_hash(out/'predictions.csv')
    atomic_json(out/'manifest.json',public_manifest)
    failures=[]
    for r in records:
        tag=None
        if r['status']=='error':tag=r.get('error_type') or 'pipeline_error'
        elif r['status']=='abstain':tag='abstain'
        elif r['ground_truth']!=r['prediction_subtype']:
            tag='missed_phishing' if r['ground_truth']=='phishing' and r['prediction_subtype']=='legitimate' else (
                'false_positive_legitimate' if r['ground_truth']=='legitimate' else 'spam_confusion')
        if tag:failures.append({'sample_id':r['sample_id'],'taxonomy':tag,'status':r['status'],
                                'ground_truth':r['ground_truth'],'prediction':r['prediction_subtype'],
                                'review_status':'PENDING_HUMAN_REVIEW'})
    with (out/'failure_cases.csv').open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['sample_id','taxonomy','status','ground_truth','prediction','review_status'])
        w.writeheader();w.writerows(failures[:10])
    return metrics


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',required=True)
    p.add_argument('--out',default='experiments/results/lab03')
    a=p.parse_args()
    try:
        m=export_run(a.run,a.out);print(f"MEASURED attempted={m['attempted_n']} scored={m['scored_n']} -> {a.out}")
        return 0
    except (ValueError,OSError,KeyError):
        print('NOT_EXPORTED: invalid, missing, or mock inference evidence.',file=sys.stderr);return 2


if __name__=='__main__':raise SystemExit(main())

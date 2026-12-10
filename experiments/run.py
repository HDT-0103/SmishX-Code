"""Safe Lab03 runner: python -m experiments.run --config experiments/configs/Q1.json."""
import argparse
import csv
import json
import os
import platform
import subprocess
import sys
import time
from contextlib import contextmanager
from importlib.metadata import version
from pathlib import Path
from typing import Literal

from pydantic import Field

from llm.providers import LLMAdapter, ProviderConfig, ProviderError
from smishx.detection import Detector
from smishx.evidence import EvidenceError, EvidenceProvider
from smishx.prompts import PROMPT_VERSION, prompt_hash
from smishx.schemas import StrictModel
from smishx.resources import process_resources
from smishx.utils import atomic_json, canonical, file_hash, fingerprint, utc_now
from .data import load_dataset, select_samples
from .metrics import score

ROOT = Path(__file__).resolve().parents[1]


class ExperimentConfig(StrictModel):
    id: str = Field(pattern=r"^[A-Z][A-Z0-9_-]{1,24}$")
    provider: Literal["ollama", "groq"]
    model: str
    evidence_mode: Literal["none", "frozen_snapshot"]
    spam_prompt: bool
    dataset_id: Literal["D1", "D2"]
    dataset_path: str
    manifest_path: str
    snapshot_path: str | None = None
    split: Literal["dev", "test", "all"] = "test"
    seed: int = 42
    planned_n: int = Field(default=100, ge=1, le=100000)


def code_identity():
    def git(*args):
        try:
            return subprocess.run(["git",*args],cwd=ROOT,capture_output=True,text=True,timeout=5).stdout.strip()
        except (OSError, subprocess.SubprocessError):
            return "unknown"
    paths = sorted(p for d in ("llm","smishx","experiments") for p in (ROOT/d).rglob("*")
                   if p.suffix in (".py",".txt") and "__pycache__" not in p.parts)
    return {"git_sha":git("rev-parse","HEAD"),"git_dirty":bool(git("status","--porcelain")),
            "source_sha256":fingerprint({str(p.relative_to(ROOT)).replace('\\','/'):file_hash(p) for p in paths})}


@contextmanager
def run_lock(path):
    path = Path(path)
    try:
        f = path.open("x",encoding="ascii")
    except FileExistsError:
        raise ValueError("run is locked; inspect the owning process before removing a stale run.lock") from None
    try:
        with f:
            f.write(str(os.getpid()))
        yield
    finally:
        path.unlink(missing_ok=True)


def read_predictions(path, run_id=None):
    path = Path(path)
    if not path.exists():
        return []
    values = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    if len({r['sample_id'] for r in values}) != len(values):
        raise ValueError("duplicate sample IDs in checkpoint")
    if run_id and any(r.get('run_id') != run_id for r in values):
        raise ValueError("checkpoint belongs to another run")
    return values


def write_predictions(path, records):
    path=Path(path)
    temp=path.with_name(path.name+'.tmp')
    with temp.open('w',encoding='utf-8',newline='\n') as f:
        for record in records:
            f.write(canonical(record)+'\n')
        f.flush();os.fsync(f.fileno())
    os.replace(temp,path)


def export_metrics(directory, records, *, allow_mock=False):
    directory=Path(directory)
    metrics=score(records,allow_mock=allow_mock)
    atomic_json(directory/'metrics.json',metrics)
    flat={k:v for k,v in metrics.items() if not isinstance(v,(dict,list))}
    for prefix in ('binary','latency_ms'):
        for k,v in (metrics[prefix] or {}).items():
            if not isinstance(v,(dict,list)):flat[f'{prefix}_{k}']=v
    with (directory/'metrics.csv').open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(flat));w.writeheader();w.writerow(flat)
    cm=(metrics.get('three_class') or {}).get('confusion_matrix')
    if cm:
        with (directory/'confusion_matrix.csv').open('w',encoding='utf-8',newline='') as f:
            w=csv.writer(f);w.writerow(['actual/predicted','legitimate','spam','phishing'])
            for label,row in zip(['legitimate','spam','phishing'],cm):w.writerow([label,*row])
        try:
            import matplotlib
            matplotlib.use('Agg')
            import matplotlib.pyplot as plt
            fig,ax=plt.subplots(figsize=(5,4))
            ax.imshow(cm,cmap='Blues')
            ax.set(xticks=range(3),yticks=range(3),xticklabels=['legitimate','spam','phishing'],
                   yticklabels=['legitimate','spam','phishing'],xlabel='Predicted',ylabel='Actual',
                   title=f"{metrics['source']}: scored N={metrics['scored_n']}")
            for i in range(3):
                for j in range(3):ax.text(j,i,str(cm[i][j]),ha='center',va='center',
                    color='white' if cm[i][j]>max(map(max,cm))/2 else 'black')
            fig.tight_layout();fig.savefig(directory/'confusion_matrix.png',dpi=150);plt.close(fig)
        except ImportError:
            pass  # CSV always exists; plotting dependency is optional and documented
    return metrics


def execute(config, *, limit=None, out_root=None, max_calls=None, max_total_tokens=None,
            retry_errors=False, run_tag="pilot", adapter_factory=LLMAdapter, execution_kind="real_inference"):
    model_env='MODEL_GROQ' if config.provider=='groq' else 'MODEL_OLLAMA'
    if os.getenv(model_env):config=config.model_copy(update={'model':os.environ[model_env]})
    dataset_path=ROOT/config.dataset_path
    data_manifest=json.loads((ROOT/config.manifest_path).read_text(encoding='utf-8'))
    dataset_hash=file_hash(dataset_path)
    if dataset_hash != data_manifest['dataset_sha256']:
        raise ValueError('dataset fingerprint changed; regenerate and review split manifest')
    expected_manifest_hash=data_manifest['manifest_sha256']
    if fingerprint({k:v for k,v in data_manifest.items() if k!='manifest_sha256'}) != expected_manifest_hash:
        raise ValueError('split manifest checksum mismatch')
    rows=load_dataset(dataset_path,config.dataset_id)
    planned=select_samples(rows,data_manifest,config.split,limit or config.planned_n,config.seed)
    pconfig=ProviderConfig.from_env(config.provider,model=config.model,seed=config.seed)
    if max_calls is not None:pconfig.max_calls=max_calls
    if max_total_tokens is not None:pconfig.max_total_tokens=max_total_tokens
    pconfig.__post_init__()
    snapshot=ROOT/config.snapshot_path if config.snapshot_path else None
    snapshot_hash=file_hash(snapshot) if snapshot and snapshot.is_file() else 'MISSING' if config.evidence_mode!='none' else 'none'
    identity=code_identity()
    protocol={'config':config.model_dump(),'provider':pconfig.public(),'dataset_sha256':dataset_hash,
              'split_manifest_sha256':expected_manifest_hash,'evidence_sha256':snapshot_hash,
              'prompt_sha256':prompt_hash(config.spam_prompt),'source_sha256':identity['source_sha256'],
              'selected_sample_ids':[r['sample_id'] for r in planned], 'run_tag':run_tag,
              'execution_kind':execution_kind}
    exposures=ROOT/'data/manifests/runtime_exposures.json'
    protocol['runtime_exposure_list_sha256']=file_hash(exposures) if exposures.exists() else None
    digest=fingerprint(protocol)
    run_id=f'{config.id}-{digest[:16]}'
    output=Path(out_root or ROOT/'experiments/runs')/run_id
    output.mkdir(parents=True,exist_ok=True)
    manifest_path=output/'manifest.json'
    meta={'run_id':run_id,'protocol_sha256':digest,'protocol':protocol,'code':identity,
          'created_utc':utc_now(),'prompt_version':PROMPT_VERSION,'status':'NOT_RUN',
          'hardware':{'platform':platform.platform(),'machine':platform.machine(),'processor':platform.processor(),
                      'cpu_count':os.cpu_count()},
          'runtime':{'python':sys.version.split()[0],**{p:version(p) for p in ('httpx','pydantic','fastapi')}},
          'planned_n':len(planned),'execution_kind':execution_kind,'cold_start_policy':'first item may include model load; report separately'}
    with run_lock(output/'run.lock'):
        prior=None
        if manifest_path.exists():
            prior=json.loads(manifest_path.read_text(encoding='utf-8'))
            if prior['protocol_sha256'] != digest:raise ValueError('manifest/run identity mismatch')
            meta['created_utc']=prior['created_utc']
            for key in ('code','hardware','runtime'):
                if key in prior:meta[key]=prior[key]
        else:
            atomic_json(manifest_path,meta)
        try:
            evidence=EvidenceProvider(config.evidence_mode,snapshot)
        except EvidenceError:
            meta.update(status='BLOCKED_CONTEXT',updated_utc=utc_now());atomic_json(manifest_path,meta)
            return output,meta
        records=read_predictions(output/'predictions.jsonl',run_id)
        if any(r['sample_id'] not in protocol['selected_sample_ids'] for r in records):
            raise ValueError('checkpoint contains unplanned samples')
        if prior and len(records)==len(planned) and not (retry_errors and any(r['status']=='error' for r in records)):
            return output,prior  # completed checkpoints are read-only; no provider calls or provenance rewrite
        adapter=adapter_factory(pconfig)
        adapter.calls=sum(r['metadata']['llm_calls']+sum(h['llm_calls'] for h in r.get('attempt_history',[])) for r in records)
        adapter.tokens=sum(r['metadata'].get('reserved_tokens',0)+sum(h.get('reserved_tokens',0) for h in r.get('attempt_history',[])) for r in records)
        ledger_path=output/'budget_ledger.json'
        if ledger_path.exists():
            ledger=json.loads(ledger_path.read_text(encoding='utf-8'))
            if ledger['protocol_sha256']!=digest:raise ValueError('budget ledger protocol mismatch')
            adapter.calls=max(adapter.calls,ledger['reserved_calls'])
            adapter.tokens=max(adapter.tokens,ledger['reserved_tokens'])
        def persist_budget(calls,tokens):
            atomic_json(ledger_path,{'protocol_sha256':digest,'reserved_calls':calls,'reserved_tokens':tokens,'updated_utc':utc_now()})
        adapter.on_reserve=persist_budget
        try:
            try:
                meta['provider_runtime']=adapter.health()
            except ProviderError as exc:
                meta.update(status='BLOCKED_MODEL',error_type=exc.code,updated_utc=utc_now())
                atomic_json(manifest_path,meta)
                return output,meta
            if prior and prior.get('provider_runtime'):
                old_runtime=prior['provider_runtime']
                changed=any(old_runtime.get(k) is not None and adapter.runtime.get(k) is not None and
                            old_runtime[k]!=adapter.runtime[k] for k in
                            ('model_digest','ollama_version','model_record','effective_context_length_observed'))
                if changed:
                    meta.update(status='BLOCKED_RUNTIME_CHANGE',provider_runtime=old_runtime,
                                error_type='MODEL_OR_RUNTIME_CHANGED_USE_NEW_RUN_TAG',updated_utc=utc_now())
                    atomic_json(manifest_path,meta)
                    return output,meta
            detector=Detector(adapter,evidence,config.spam_prompt)
            by_id={r['sample_id']:r for r in records}
            t0=time.perf_counter()
            meta.update(status='RUNNING',attempted_n=len(records),cumulative_calls=adapter.calls)
            atomic_json(manifest_path,meta)
            for sample in planned:
                old=by_id.get(sample['sample_id'])
                if old and not (retry_errors and old['status']=='error'):
                    continue
                if adapter.calls >= pconfig.max_calls:
                    meta['stop_reason']='BUDGET_EXHAUSTED';break
                before_tokens=adapter.tokens
                result=detector.analyze(sample['text'],sample['sample_id']).model_dump()
                # No SMS/snapshot bodies in persisted traces; IDs resolve to the controlled input.
                for ev in result['evidence']:
                    ev['claim_sha256']=fingerprint(ev['claim'])
                    ev['claim']='[content omitted from trace; resolve controlled dataset/snapshot by ID]'
                result.update(run_id=run_id,ground_truth=sample['label'],execution_kind=execution_kind,
                              timestamp_utc=utc_now(),attempt_history=[])
                result['metadata'].update(dataset_sha256=dataset_hash,selection_sha256=fingerprint(protocol['selected_sample_ids']),
                                          protocol_sha256=digest,execution_kind=execution_kind,
                                          reserved_tokens=adapter.tokens-before_tokens)
                if old:
                    result['attempt_history']=old.get('attempt_history',[])+[
                        {'status':old['status'],'error_type':old['error_type'],'timestamp_utc':old['timestamp_utc'],
                         'llm_calls':old['metadata']['llm_calls'],'reserved_tokens':old['metadata'].get('reserved_tokens',0)}]
                by_id[sample['sample_id']]=result
                records=[by_id[s['sample_id']] for s in planned if s['sample_id'] in by_id]
                write_predictions(output/'predictions.jsonl',records)
                meta.update(attempted_n=len(records),cumulative_calls=adapter.calls,updated_utc=utc_now())
                atomic_json(manifest_path,meta)
                print(f"{config.id} attempted={len(records)}/{len(planned)} status={result['status']} calls={adapter.calls}",flush=True)
                if result['error_type']=='BUDGET_EXHAUSTED':
                    meta['stop_reason']='BUDGET_EXHAUSTED';break
            metrics=export_metrics(output,records,allow_mock=execution_kind=='mock')
            meta.update(status='COMPLETE' if len(records)==len(planned) else 'PARTIAL',
                        provider_runtime=adapter.runtime,updated_utc=utc_now(),attempted_n=len(records),
                        success_n=metrics['success_n'],cumulative_calls=adapter.calls,
                        cumulative_reserved_tokens=adapter.tokens,invocation_wall_seconds=round(time.perf_counter()-t0,3),
                        resource_usage=process_resources())
            checkpointed_calls=sum(r['metadata']['llm_calls']+sum(h['llm_calls'] for h in r.get('attempt_history',[])) for r in records)
            meta['uncheckpointed_reserved_calls']=max(0,adapter.calls-checkpointed_calls)
            atomic_json(manifest_path,meta)
            return output,meta
        except KeyboardInterrupt:
            meta.update(status='INTERRUPTED',cumulative_calls=adapter.calls,updated_utc=utc_now())
            atomic_json(manifest_path,meta)
            raise
        finally:
            adapter.close()


def main():
    from dotenv import load_dotenv
    load_dotenv()
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config',required=True)
    p.add_argument('--limit',type=int)
    p.add_argument('--out-root')
    p.add_argument('--max-calls',type=int)
    p.add_argument('--max-total-tokens',type=int)
    p.add_argument('--retry-errors',action='store_true')
    p.add_argument('--run-tag',default='pilot')
    p.add_argument('--split',choices=['dev','test','all'],help='Recorded protocol override; use dev for runtime/pilot work')
    a=p.parse_args()
    if a.limit is not None and a.limit < 1:p.error('--limit must be positive')
    try:
        config=ExperimentConfig.model_validate(json.loads(Path(a.config).read_text(encoding='utf-8')))
        if a.split:config=config.model_copy(update={'split':a.split})
        output,meta=execute(config,limit=a.limit,out_root=a.out_root,max_calls=a.max_calls,
                            max_total_tokens=a.max_total_tokens,retry_errors=a.retry_errors,run_tag=a.run_tag)
        print(f"{meta['status']}: {output}")
        return 0 if meta['status']=='COMPLETE' else 2
    except (ValueError, OSError, KeyError):
        if 'config' in locals():
            status='BLOCKED_DATA' if config.dataset_id=='D2' else 'BLOCKED_INPUT'
            atomic_json(ROOT/'experiments/blocked'/f'{config.id}.json',
                        {'id':config.id,'status':status,'checked_utc':utc_now(),'no_predictions_created':True})
        print('BLOCKED_INPUT: invalid/missing config, data, manifest, or locked checkpoint. See preflight.',file=sys.stderr)
        return 2


if __name__=='__main__':
    raise SystemExit(main())

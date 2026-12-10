"""Safe environment check. --probe checks trusted providers, never SMS URLs."""
import argparse
import importlib.util
import json
import os
import platform
import shutil
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))

from dotenv import load_dotenv
from llm.providers import LLMAdapter,ProviderConfig,ProviderError
from smishx.utils import atomic_json,file_hash,utc_now


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--probe',action='store_true')
    p.add_argument('--out',default='experiments/runtime_preflight.json')
    p.add_argument('--require-all',action='store_true')
    a=p.parse_args();load_dotenv()
    result={'checked_utc':utc_now(),'python':platform.python_version(),
            'groq_key_present':bool(os.getenv('GROQ_API_KEY')),
            'tools':{x:bool(shutil.which(x)) for x in ('ollama',)},
            'dependencies':{m:importlib.util.find_spec(m) is not None for m in ('httpx','pydantic','fastapi','pytest')},
            'dataset_sha256':file_hash('data/dataset.csv'),'live_retrieval':False,
            'D2':'READY_LOCAL' if Path('data/independent/private/dataset.csv').exists() else 'BLOCKED_DATA',
            'context':'PRESENT_NEEDS_VALIDATION' if Path('data/snapshots/approved.json').exists() else 'BLOCKED_CONTEXT',
            'providers':{}}
    if a.probe:
        for provider in ('ollama','groq'):
            adapter=LLMAdapter(ProviderConfig.from_env(provider,timeout=10))
            try:result['providers'][provider]={'status':'AVAILABLE','runtime':adapter.health()}
            except ProviderError as e:result['providers'][provider]={'status':'BLOCKED_MODEL','error_type':e.code}
            finally:adapter.close()
    atomic_json(a.out,result)
    print(json.dumps(result,indent=2))
    blocked=not all(result['dependencies'].values()) or result['D2']=='BLOCKED_DATA' or result['context']=='BLOCKED_CONTEXT'
    blocked=blocked or any(v['status']!='AVAILABLE' for v in result['providers'].values())
    return 2 if blocked and a.require_all else 0


if __name__=='__main__':raise SystemExit(main())

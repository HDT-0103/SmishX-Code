"""Compare only paired successful IDs with matching protocol evidence."""
import argparse
import json
from pathlib import Path
from .run import read_predictions
from .metrics import paired_comparison
from smishx.utils import atomic_json
from smishx.utils import fingerprint


def load_arm(path):
    path=Path(path)
    manifest=json.loads((path.parent/'manifest.json').read_text(encoding='utf-8'))
    records=read_predictions(path,manifest['run_id'])
    cfg=manifest['protocol']['provider']
    shared={k:cfg[k] for k in ('temperature','top_p','presence_penalty','seed','max_output_tokens',
                               'max_retries','json_mode','decoding_version','context_length')}
    for record in records:
        if record['metadata']['protocol_sha256']!=manifest['protocol_sha256']:
            raise ValueError('prediction protocol does not match its manifest')
        record['metadata']['shared_settings_sha256']=fingerprint(shared)
    return records


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('a');p.add_argument('b');p.add_argument('--out',required=True)
    p.add_argument('--kind',choices=['models','context','spam'],default='models')
    a=p.parse_args()
    result=paired_comparison(load_arm(a.a),load_arm(a.b),comparison_kind=a.kind)
    atomic_json(a.out,result)
    print(f"{result['status']}: paired_success_n={result['paired_success_n']}")


if __name__=='__main__':main()

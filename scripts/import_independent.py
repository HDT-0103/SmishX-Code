"""Validate an operator-approved genuine D2 CSV; never infer permission or labels."""
import argparse
import csv
import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))

from experiments.data import audit_and_manifest,load_dataset
from smishx.utils import atomic_json,file_hash


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input',required=True,help='Canonical D2 CSV matching data/independent/schema.csv')
    p.add_argument('--rights',required=True,help='JSON provenance/permission attestation, never an API credential')
    p.add_argument('--out',default='data/independent/private/dataset.csv')
    a=p.parse_args()
    try:
        rights=json.loads(Path(a.rights).read_text(encoding='utf-8'))
        required=('rights_confirmed','privacy_reviewed','labels_reviewed','genuinely_independent','approved_for_lab')
        if not all(rights.get(k) is True for k in required):raise ValueError('approval incomplete')
        if not rights.get('source_url') or not rights.get('license_evidence'):raise ValueError('source/license evidence required')
        if rights.get('source_sha256')!=file_hash(a.input):raise ValueError('input checksum does not match approval')
        rows=load_dataset(a.input,'D2',approval=rights)
        original={r['normalized_sha256'] for r in load_dataset('data/dataset.csv')}
        if any(r['normalized_sha256'] in original for r in rows):raise ValueError('D1 overlap; not independent')
        out=Path(a.out)
        # Force local private destination; prevent accidentally overwriting D1 or a public file.
        private=Path('data/independent/private').resolve()
        if not out.resolve().is_relative_to(private):raise ValueError('output must stay under data/independent/private')
        out.parent.mkdir(parents=True,exist_ok=True)
        if out.exists() and file_hash(out)!=file_hash(a.input):raise ValueError('existing D2 differs; version it explicitly')
        out.write_bytes(Path(a.input).read_bytes())
        rights.update(dataset_sha256=file_hash(out),status='APPROVED_LOCAL_ONLY')
        atomic_json(out.parent/'provenance.json',rights)
        audit,manifest=audit_and_manifest(out,'D2')
        atomic_json('data/manifests/D2.json',manifest)
        atomic_json('experiments/data_audit_D2.json',audit)
        print(f'Imported {len(rows)} approved genuine records locally; no upload performed.')
        return 0
    except (ValueError,OSError,KeyError):
        print('BLOCKED_DATA: missing/invalid rights, verified labels, privacy review, source hash, or independent input.',file=sys.stderr)
        return 2


if __name__=='__main__':raise SystemExit(main())

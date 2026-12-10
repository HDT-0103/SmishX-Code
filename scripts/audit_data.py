"""No network, no raw SMS in output."""
import argparse
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from experiments.data import audit_and_manifest
from smishx.utils import atomic_json


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dataset", default="data/dataset.csv")
    p.add_argument("--dataset-id", choices=["D1", "D2"], default="D1")
    p.add_argument("--out", default="experiments/data_audit.json")
    p.add_argument("--manifest", default="data/manifests/D1.json")
    a = p.parse_args()
    audit, manifest = audit_and_manifest(a.dataset, a.dataset_id)
    atomic_json(a.out, audit)
    atomic_json(a.manifest, manifest)
    print(f"Audited {audit['n']} records; raw unchanged. Outputs: {a.out}, {a.manifest}")


if __name__ == "__main__":
    main()

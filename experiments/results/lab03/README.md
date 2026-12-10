# Historical measured model exports

`dev_pilot/` contains 100 attempted / 97 scored genuine Q1 development cases.
`test/` contains 50 attempted / 49 scored genuine bounded frozen-test cases.
Do not pool these cohorts or interpret their difference as improvement.

These immutable exports predate this model-only branch. Manifests retain hashes
and original local integration commit references; those commits are not published
on this branch. New runs use this branch's own source fingerprint and run IDs.
Private source traces remain on the execution host; CSVs omit SMS/context bodies.

```text
python -m experiments.recompute_public experiments/results/lab03/dev_pilot --out .local/dev-recomputed.json
python -m experiments.recompute_public experiments/results/lab03/test --out .local/test-recomputed.json
```

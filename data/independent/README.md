# D2 â€” BLOCKED_DATA

No synthetic fixture can satisfy the new-dataset requirement. No private SMS has
been copied here. The local ViGuard `messages_approved.manifest.json` reported
**0 approved records**, with 1350 candidates still marked Needs Review, when
inspected on 2026-12-10. Permission and verified labels are not inferred from a
filename or a code repository license. Do not use proposed labels as ground truth.

Use `schema.csv` (header only, NOT a dataset). Each genuine anonymized record
requires `approved=true,is_synthetic=false,privacy_reviewed=true`; `label` is
exactly `Safe`, `Advertisement`, or `Scam`. Canonical mapping:

| Original label | Adapted subtype | Binary assessment |
|---|---|---|
| Safe | legitimate | legitimate |
| Advertisement | spam | malicious/unwanted, **not automatically phishing** |
| Scam | phishing | malicious |

The binary convention follows D1 for comparability; a separate three-class matrix
must be reported because treating advertising and fraud identically is a product
limitation. Users see the distinct subtype.

Prepare a rights JSON **after actual review**, containing booleans
`rights_confirmed`, `privacy_reviewed`, `labels_reviewed`, `genuinely_independent`,
`approved_for_lab`, plus `source_url`, `license_evidence`, `source_sha256` of the CSV.
No pre-approved template is provided. Then:

```text
python scripts/import_independent.py --input /path/to/reviewed.csv --rights /path/to/rights.json
python -m experiments.run --config experiments/configs/Q4.json
```

Data are stored only in ignored `private/`; verify source licensing separately
before publishing. The source must differ from D1, not translated D1 or fabricated
SMS. Import checks normalized D1 overlap; manual source and near-duplicate review
is still required.

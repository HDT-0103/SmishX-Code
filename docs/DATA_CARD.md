# Dataset cards

## D1: original author-supplied SMS

Source: https://github.com/yizhu-joy/SmishX at 116a8c8, `data/dataset.csv`.
SHA-256: `8d65e373b17477c34e8f1c619e6f59d249e8fca21276cabdd03a55d11a469285`.
The authors describe manually relabelling public-source SMS. Repository LICENSE
is MIT; preserve author attribution and verify any downstream source-specific data
requirements before redistributing beyond this provided research artifact.

1200 rows: 622 legitimate, 319 spam, 259 smishing. Binary convention groups spam
and phishing as malicious; three-class evaluation remains separately reported.
No raw correction or deletion performed. Metadata flags for D1-1059 and D1-1060
contain repeated values; code does not use those flags as labels or truth.

13 raw exact duplicate excess rows; 93 normalized duplicate excess rows under NFKC,
casefold and whitespace. Near/template grouping yields 963 groups with one
mixed-label group. The split is by group: 267 dev rows (126 legitimate / 77 spam /
64 phishing) and 933 test rows (496 / 242 / 195). This is an adaptation to improve
protocol discipline, not a claim to reproduce the paper's original sampling split.

Group normalization is for leakage auditing, not replacement of original model
input. Public URL decay, unknown pretraining contamination, repeated templates,
source language/distribution and historical label judgment limit validity. The
model receives original SMS bytes decoded as UTF-8; stripped whitespace is used
only for empty-input validation and normalized hashes.

## D2: independent Vietnamese SMS

Status BLOCKED_DATA. The local ViGuard curated manifest has 0 approved records;
candidate labels and unrelated review/toxic-comment corpora are not adopted as
SMS truth. `data/independent/` documents canonical schema, rights/privacy/label
approval, original-label mapping and importer. No independent result is claimed.

## Sensitive content and retention

Never use personal SMS, OTPs, account tokens or raw participant responses in public
logs or screenshots. New private inference traces live in ignored experiments/runs;
public exports omit text/context bodies. The legacy dataset and historical study
materials are retained for attribution; do not browse their URLs by default.

Early runtime probing exposed D1-0122. Its identified group is now explicitly excluded from pristine test eligibility by data/manifests/runtime_exposures.json; 932 test rows remain eligible. This does not alter raw data or dev pilot IDs.

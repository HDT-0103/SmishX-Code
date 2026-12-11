# D2 — Vietnamese SMS evaluation for SmishX

## 1. Provenance
- Upstream: Quality-Assured Vietnamese SMS Phishing Dataset (Official Release), https://huggingface.co/datasets/trannguyenthaituan/vietnamese_sms_phishing_dataset
- License reported by the local dataset card: CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/). Adaptation: ViGuard three-class annotations, D2 sampling and additional privacy masking.
- Authors: Trần Nguyễn Thái Tuấn, Lê Hoàng Khang, Nguyễn Minh Tài, Nguyễn Văn Thắng; scientific advisor Mai Hoàng Đỉnh. The card reports real Vietnamese SMS voluntarily contributed with consent, not AI-generated or translated. These are upstream claims, not independently verified.
- Local upstream snapshot: `data/raw/01_vietnamese_sms_dataset/full_dataset.csv`, 2,991 rows (2,193 legitimate, 798 spam/scam). Upstream dates in selected records: 2026-05-28 to 2026-07-30; the exact meaning of the date field is not independently documented, so it is carried forward as the source date. Upstream revision unknown.
- Sampling population: all 1,350 ViGuard candidates in `data/interim/sms_candidates_1350.csv` with existing label_verified values, matched to upstream SMS via SHA-1 of NFC, lowercased, whitespace-collapsed message text. The remaining 1,641 upstream rows lack these three-class labels and are outside the population; the upstream binary labels alone cannot distinguish advertisement from scam reliably. Other repository datasets are not used: they are auxiliary, non-SMS, non-Vietnamese, or lack compatible verified labels.

## 2. Label mapping
| ViGuard existing label_verified | Count before filters | D2 |
|---|---:|---|
| 0 (Safe) | 460 | safe |
| 1 (Advertisement) | 439 | advertisement |
| 2 (Scam) | 451 | scam |

Upstream 0 = legitimate; upstream 1 = spam/scam. Neither is directly converted to a three-class label: the existing ViGuard verified label is used instead. No new model labeling, no fallback to proposed labels.

## 3. Annotation limitations
The v3 verified split documentation states that all 1,350 records have valid verified labels, but zero are formally Approved. The current candidate table has 1,349 Needs Review and one A status. These labels are provisional for evaluation, not adjudicated gold ground truth. The repository describes manual verification, but individual annotator identities, independent second labels and agreement for these particular records are not established. annotator_1 contains the existing final recorded verified label (not an independently recovered individual vote); annotator_2 is empty throughout. The earlier proposed labels were rule/LLM-generated and are not used here.

## 4. Filtering and sampling
| Step | Removed |
|---|---:|
| Invalid/unclear verified label or excluded flag | 0 |
| Empty or fewer than five alphanumeric/word characters | 1 |
| Non-Vietnamese / translated by source metadata | 0 |
| Exact duplicates | 0 |
| Template duplicates | 14 |
| Remaining | 1,335 |

Language filtering uses native Vietnamese provenance and translation flags; no independent language classifier is applied (unaccented Vietnamese is retained). Template normalization lowercases, collapses whitespace, replaces URLs with URL and digit runs with 0; privacy placeholders PHONE, OTP, ACCOUNT normalize to 0 as well. This is exact normalized matching, not exhaustive semantic near-duplicate detection. Name-only variants are not guaranteed to be caught.

Sampling uses Python random.Random(42), sorted stable candidate IDs, independently shuffled URL/no-URL buckets within each label, 50 per bucket, followed by a final shuffle and sequential IDs. No train/test preference. The notes field contains the ViGuard v3 split (236 train / 64 test), upstream split metadata (train for all candidates), upstream row ID, ViGuard ID, and original binary source label. D2 is not independent of ViGuard training and should not be used to claim unseen-data performance for a model trained on ViGuard.

## 5. Final distribution
| Label | URL | No URL | Total | Phone flag |
|---|---:|---:|---:|---:|
| safe | 50 | 50 | 100 | 48 |
| advertisement | 50 | 50 | 100 | 81 |
| scam | 50 | 50 | 100 | 38 |
| Total | 150 | 150 | 300 | 167 |

URL flag detects protocol URLs and common bare domains via offline regex. Phone flag uses visible phone/hotline tokens or existing source phone metadata (including already-masked numbers); short standalone service codes are not comprehensively recognized. No URL was visited.

## 6. Privacy
Text is the original available upstream snapshot, not the ViGuard text_anonymized column (which masks URLs). Some upstream values were already irreversibly masked, including [MONEY], [DATE], [TIME], [NUMBER], [PHONE]; the original real-world values cannot be recovered. The exporter preserves other text and URLs, adds contextual phone, email, OTP, account and account-holder name masks, and converts [BANK_ACC] to [ACCOUNT]. Business hotline prefixes 1800/1900 and short service codes are retained. 17 selected messages were changed by this additional pass. Regex masking is best effort; personal names and atypical PII cannot be guaranteed fully removed. Original source anonymization is not independent proof that every message has no PII. No URLs were opened. Treat the CSV as research data containing potentially harmful URLs; do not click them.

## 7. Reproduce
From the ViGuard repository root (Python 3):
```sh
python d2_export/make_d2.py --input data/interim/sms_candidates_1350.csv --raw data/raw/01_vietnamese_sms_dataset/full_dataset.csv --splits data/processed/splits/sms_candidates_1350_v3__verified --out d2_export/D2_dataset.csv
```
The script uses only Python standard library. The same three input snapshots are required.

Validation: 300 logical CSV records plus header; exact 10 columns; unique sequential IDs; labels 100/100/100; all flags binary; 150 URL flags; 300 unique normalized templates; no unmasked phone regex matches outside URL spans; pandas.read_csv returned (300, 10); repeated export byte-identical.
SHA-256: `a158bf508d2cf0db44af17c749c5908999ea936126a0258f0ff8a8012395c7a5`.

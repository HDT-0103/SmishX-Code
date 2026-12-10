# SmishX model reproduction

This branch contains model providers, inference, data preparation, controlled
evaluation, measured benchmark exports and offline tests. It starts from
`live-worker@1261e6a`. The full integration remains on the separate local branch
`feat/lab03-qwen-groq-reproduction`; its commits are not ancestors of this branch.

The pipeline adapts [SmishX](https://github.com/yizhu-joy/SmishX) by Wang et al.
Original attribution and legacy files remain in Git. Supported entry points use
`llm/`, `smishx/` and `experiments/`; existing legacy entry points are historical.

**This is pretrained-model inference and evaluation. No weight training,
fine-tuning or training checkpoints have been implemented or claimed.**

## Setup

Python 3.11+; local verification uses Python 3.14.5 on Windows.

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
Copy-Item .env.example .env
ollama pull qwen3.5:4b
.\.venv\Scripts\python.exe scripts/preflight.py --probe --out .local/runtime_preflight.json
.\.venv\Scripts\python.exe -m pytest tests -q
```

If needed, start `ollama serve` separately. On Linux/macOS use `python3 -m venv
.venv`, activate it and run the same Python commands. Real Groq runs additionally
require an authorized `GROQ_API_KEY` in local environment or `.env` and verified
account quota. No model or provider is silently substituted.

## Model experiments

| Condition | Ollama `qwen3.5:4b` | Groq `openai/gpt-oss-20b` |
|---|---|---|
| D1 SMS-only, spam rules on | Q1 | G1 |
| D1 approved frozen context, spam rules on | Q2 | G2 |
| D1 same frozen context, spam rules off | Q3 | G3 |
| Independent Vietnamese D2, SMS-only | Q4 | G4 |

```powershell
.\.venv\Scripts\python.exe -m experiments.run --help
.\.venv\Scripts\python.exe -m experiments.run --config experiments/configs/Q1.json --split dev --limit 10 --max-calls 30 --max-total-tokens 300000 --run-tag model-smoke
```

Use the same split, limit, seed and decoding settings for paired Qwen/Groq runs.
Private traces stay under ignored `experiments/runs/`. Run manifests bind the
actual source, dataset, prompts, selected IDs, model digest and settings. Completed
resume is read-only; partial resume rejects a changed known runtime/model digest.
Budgets are persisted before each HTTP request, including interrupted requests.

Export a genuine run without writing outside its chosen results directory:

```text
python scripts/export_results.py --run experiments/runs/<run-id> --out experiments/results/<run-id>
python -m experiments.compare experiments/runs/<Q-run>/predictions.jsonl experiments/runs/<G-run>/predictions.jsonl --out experiments/results/paired.json
```

## Data and measured results

D1 raw bytes remain unchanged: 1,200 SMS, with 622 legitimate, 319 spam and
259 smishing. [The audit](experiments/data_audit.json) discloses duplicates,
one mixed-label group and two malformed metadata rows. Grouped dev/test manifests
and the early-runtime-exposure exclusion prevent identified overlap. Keep test
labels out of prompt tuning. See [data card](docs/DATA_CARD.md) and
[protocol](docs/REPRODUCTION_PROTOCOL.md).

Historical genuine Q1 exports are preserved without pooling cohorts:

| Cohort | Attempted / scored | Coverage | Binary accuracy | Binary F1 | 3-class macro-F1 |
|---|---:|---:|---:|---:|---:|
| [Dev pilot](experiments/results/lab03/dev_pilot/metrics.json) | 100 / 97 | 97% | 93.81% | 94.23% | 73.12% |
| [Bounded frozen test](experiments/results/lab03/test/metrics.json) | 50 / 49 | 98% | 95.92% | 95.83% | 82.09% |

These exports were produced on the earlier local integration source, not by this
new branch. Their original immutable manifests preserve execution hashes and
local source commit references; those source commits are not published here.
Future runs fingerprint this branch and must use their own run IDs. The original
private JSONL traces remain on the execution host. Public CSVs contain no raw SMS
or snapshot bodies and can be checked without a model or key:

```text
python -m experiments.recompute_public experiments/results/lab03/test --out .local/test-recomputed.json
```

Errors/abstentions have no prediction and are excluded from confusion matrices;
always show coverage beside conditional accuracy/F1. Spam and phishing remain
separate in three-class metrics. These are bounded single-model results, not a
paired improvement or full original-paper replication.

## Remaining model work

- **Groq:** provide credentials and verify actual model/schema support, then run
  the same cohort and settings for a fair comparison.
- **Frozen evidence:** supply reviewed SMS-bound snapshots with checksums before
  Q2/Q3/G2/G3. The supported pipeline does not fetch SMS URLs.
- **D2:** the inspected local curated source has zero approved rows. Follow
  [independent-data approval and import](data/independent/README.md); synthetic
  fixtures cannot replace independent evaluation.
- **Data quality:** review conflicting duplicate-group labels and malformed
  metadata in a versioned derived artifact while preserving raw D1.
- **Training:** any future fine-tuning needs an approved training dataset and a
  separate training implementation with frozen validation/test protocols.

Offline fixtures are labelled `MOCK TEST`, never scientific results. Security
rules are documented in [SECURITY.md](docs/SECURITY.md). No private traces, keys,
downloaded model weights or unapproved D2 data are published.

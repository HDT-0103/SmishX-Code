# Model-only branch verification

Executed on Windows, Python 3.14.5, using the existing clean pinned environment.
The branch excludes the integration branch's new report, submission, application
and human-study files and does not descend from its three local commits.

| Check | Result |
|---|---|
| `python -B -m pytest tests -q -p no:cacheprovider --tb=short` | 128 passed, 0 failed, 0 skipped; 12.10 s |
| `python scripts/preflight.py --out .local/runtime_preflight.json` | Exit 0; diagnostic only; D2/context blocked, Groq key absent |
| `python -m experiments.recompute_public experiments/results/lab03/test --out .local/test-recomputed.json` | Exit 0; 50 attempted / 49 scored |
| Equivalent dev public recomputation | Exit 0; 100 attempted / 97 scored |
| Export original genuine bounded-test private trace into `.local/export-check` | Exit 0; classification, coverage and latency exactly match historical export |
| Export output boundaries | No `report/` directory created; exporter writes model artifacts only |

Offline fixtures are MOCK TEST, not model performance. Historical real results
retain their original source manifests and are not claimed as new executions of
this branch. No additional LLM inference, training or paid API request was run
during this branch split. CI is configured for Python 3.11 and 3.14 on Ubuntu;
local Windows verification alone does not establish hosted CI success.

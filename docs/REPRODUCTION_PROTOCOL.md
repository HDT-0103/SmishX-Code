# Reproduction protocol

## Learning problem and fixed choices

Classify SMS text as legitimate / spam / phishing using pretrained language-model
inference. The corresponding binary positive class is **malicious = spam + phishing**;
this historical evaluation convention does not make every advertisement phishing.
No weights are trained or optimized here. There is no invented training loss.

RQs: (1) Can the adapted SMS-only pipeline produce useful predictions on D1?
(2) How do frozen context and spam-specific rules change paired outcomes?
(3) How well does it generalize to genuine independent Vietnamese D2?

## Dataset and splitting

Keep D1 raw bytes unchanged. Audit 1200 rows: 622 legitimate, 319 spam, 259 smishing.
13 exact duplicate excess rows, 93 NFKC/casefold/whitespace duplicate excess rows,
and invalid metadata in D1-1059/D1-1060 are disclosed, not silently removed.
Near/template grouping joins token Jaccard >=.85 or URL/number-masked templates.
This heuristic yields mixed-label groups too; manual review is required, not label
changes based on predictions. It cannot guarantee all paraphrases are caught.

Group-level deterministic stratification (~20% dev) prevents an identified group
from crossing dev/test. `data/manifests/D1.json` binds sample IDs, hashes, groups,
splits and seed. Raw duplicate rows remain present within one split; report their
potential effect on independence and effective sample size. The D1 test role is
not an independent dataset, and unknown pretraining contamination remains possible.

Use dev for format/runtime compatibility and exploratory pilot runs. Freeze prompt,
schema, decoding settings, model IDs/digests and evidence before final test. Initial
one-sample test diagnostics encountered runtime errors before this rule was made
explicit; those runs are separate and must be disclosed/excluded from a pristine
test claim. They were not used to inspect target-label accuracy or tune rules.
The actual exposed ID is recorded in `data/manifests/runtime_exposures.json`; the
selector excludes its entire identified duplicate group from future pristine test
eligibility. The unchanged manifest remains the source split, and the exclusion
file hash and final selected IDs are bound into new run protocols. Dev pilot IDs
are unchanged by this test-only exclusion.

D2 must be genuine, source-authorized, anonymized and independently reviewed. Do
not substitute candidate labels, translated D1, existing synthetic demo cases or
fixtures. The importer rejects missing rights/privacy/label attestation, checksum
mismatches and normalized D1 overlap. It does not replace human source review.

## Stages and fair comparison

1. Offline fixtures: twelve labelled MOCK TEST cases, no performance claims.
2. Runtime smoke on dev: actual model, saved failures and outputs; not held-out accuracy.
3. Paired pilot: identical 100â€“200 real D1 dev IDs for Qwen/Groq, same prompts,
   sampling, context and text evidence. No model-specific classification tuning.
4. Frozen test/full or explicitly bounded evaluation: identical IDs in paired arms;
   all-D1 runs are descriptive comparable evaluations, not an independent test.

Q1/G1 = no evidence + spam rules; Q2/G2 = approved frozen context + spam rules;
Q3/G3 = same frozen context without author rules 1/4; Q4/G4 = genuine D2 SMS-only.
Do not compare Qwen 1200 against Groq 200 as a paired experiment. `compare.py`
uses only shared successful IDs, checks protocol provenance, and reports both
attempted denominators. Conditional success and group dependence limit inference.

## Provider and decoding policy

Default IDs: Ollama `qwen3.5:4b`, Groq `openai/gpt-oss-20b`. `/models` is verified;
no automatic substitution for installed `qwen3:4b`. Actual digest/runtime is logged.
Shared sampling-v2: temperature=.7, top_p=.8, presence_penalty=1.5, seed=42,
max output=1024; bounded retries=1. JSON schemas and prompts are identical between
arms. Strict output is also validated locally. Schema support is NOT_RUN for Groq
until an actual authorized request succeeds; HTTP 400 is never silently bypassed.

Qwen reasoning is disabled via `reasoning_effort=none`; Groq GPT-OSS cannot disable
reasoning, uses `reasoning_effort=low,include_reasoning=false`. This is a documented
capability difference. Client context budget is 8192; the local server's effective
context was observed as 4096 and is recorded separately. Do not claim the client
field changes the server's actual context. Keep input under observed limits or
configure/restart the server deliberately and version the experiment.

Default hard budget: MAX_CALLS=24, MAX_TOTAL_TOKENS=60000. Token reservation uses
UTF-8 input bytes plus maximum output, a conservative client cap, not provider
billing. Failed attempts reserve budget too; resume restores prior consumption.
For cloud runs the operator must verify current account/free-tier limits first.
No local cap can certify an account's billing plan; no resources are provisioned.

## Metrics and artifacts

Report attempted, success, failed, abstain, scored, coverage/failure rate; never
score error/abstain as malicious. Binary accuracy/precision/recall/F1 and 3-class
macro-F1/per-class recall use only valid predictions, with denominators disclosed.
Missing classes have F1=0 in the fixed three-class macro average. Record p50/p95,
first-call and subsequent-call latency, calls/retries/tokens. First-call latency
may include load; subsequent-call latency is not guaranteed cache-free or warm.
Host engineering activity (tests, installation and browser checks) overlapped this
development pilot. Latency is exploratory, not a controlled speed comparison.

Every run binds dataset/evidence/prompt/schema/source/selection fingerprints and
model/settings. Locked atomic JSONL checkpoints do not scan other model files.
Changing a condition, model, seed, selection or budget yields a different run ID.
To extend a bounded run, create a new protocol; do not silently reuse prior IDs.
To retry errors under the same total budget, pass `--retry-errors`; history is kept.

Export genuine aggregates and SMS-free prediction CSV with `scripts/export_results.py`.
Mock exports are rejected. Preserve private prediction traces locally for review.
Published paper values are not included in measured model outputs.

Completed-run resume is read-only. Partial resume checks actual model digest, runtime/model record and observed context before adding predictions; changed runtime requires a deliberate new run tag. A pre-request atomic budget ledger retains potential billed calls after interruption. Unknown reserved calls are reported separately instead of silently resetting the budget.

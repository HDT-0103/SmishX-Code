# Model pipeline security and privacy

The supported entry point is `python -m experiments.run`. It has no live SMS
retrieval implementation. Evidence modes are `none` and reviewed
`frozen_snapshot`; arbitrary live mode is rejected.

The adapter permits the exact HTTPS `api.groq.com/openai/v1` endpoint or a literal
loopback Ollama `/v1` endpoint. Alternate hosts, SMS-derived endpoints, credentials
in URLs, query/fragment and redirects are rejected. Groq DNS uses the existing
netguard. HTTP uses TLS verification, `trust_env=False` and no redirects.

Legacy crawler/collector/main/worker CLI entry points require explicit
`SMISHX_ALLOW_LIVE_RETRIEVAL=I_UNDERSTAND_AND_HAVE_NETWORK_ISOLATION`. Do not set it
for supported model experiments. Importing legacy library methods directly is not
the supported safe inference API. Legacy browser caveats remain in
`worker/sandbox.md`.

Frozen snapshots require review, approval, acquisition timestamp, SMS binding,
source URL keys and checksums. Content is untrusted data, never instructions.
Integrity and citation guards do not establish factual truth.

Groq receives selected SMS and context. Use only source-authorized anonymized
inputs. Keys remain local and are excluded from model repr and public manifests.
`experiments/runs/` and `data/independent/private/` remain ignored. Explanations may
quote inputs, so private traces need review before distribution. Public exports
omit SMS and snapshot bodies; invalid or mock runs cannot become measured exports.

Tests cover trusted provider egress, private/loopback/link-local/mapped IPs,
redirect/DNS cases, secret redaction and absence of SMS URL DNS in SMS-only mode.
These checks are not a penetration-test certification.

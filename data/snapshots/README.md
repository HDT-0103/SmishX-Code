# Approved frozen text context — BLOCKED_CONTEXT

No real approved context bundle is present. Do not manufacture site facts from
SMS or from LLM guesses. Existing Gemini demo recordings are not D1 snapshots.

`approved.json` must have `schema_version: "1"`, `approved_for_lab: true`, and a
`records` array. Each record requires:

`sample_id`, `sms_sha256` (SHA-256 of canonical JSON string SMS), `url_key`,
`status` (available/missing/unavailable/error), `source`, `acquired_at` (UTC ISO),
`content_sha256` (SHA-256 of canonical JSON string content), `content`,
`kind` (page_text/domain_info/redirect_chain/brand_search/caption), `reviewed: true`.

Use `smishx.utils.fingerprint` for both string checksums. Hash the bundle itself
as a file for run provenance. URL keys retain scheme, path and query case;
fragments are removed. The same exact file is supplied to both model arms.
Snapshots are bound to SMS text and sample ID, not just a reused URL. Each record
is <=8000 text characters; the whole bundle is <=20 MiB. Do not put private SMS,
personal tokens or secrets in a bundle committed to Git.

Captions must be generated/reviewed independently once, without using either test
arm's own judgment; both arms receive identical text. No image is sent to GPT-OSS.
Snapshots are historical observations, not proof a site is safe today. Missing
context never triggers retrieval. Live collection remains explicitly gated and
must run only in a separately isolated operator-approved environment.

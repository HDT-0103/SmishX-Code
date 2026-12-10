# Annotation and privacy protocol (not completed annotations)

1. Confirm source license and intended academic use; document URL, revision, dates,
   original label policy and rights evidence. Code license is not data permission.
2. Remove personal names, account numbers, OTPs, phone/e-mail identifiers and unique
   tracking tokens before import. Preserve enough structure for the task. Review
   anonymization independently; never browse SMS URLs during annotation.
3. Two independent annotators assign Safe / Advertisement / Scam. Advertisement
   covers unsolicited promotion without demonstrated fraud; Scam requires deceptive
   impersonation or solicitation. Ambiguous examples remain unapproved until adjudicated.
4. Record original label, proposed label, each annotator, adjudicated verified label,
   privacy status and source. Do not expose annotator identities in public artifacts.
5. Group exact/near/template duplicates before splitting. Freeze dev/test and
   checksum the source. Never change labels or prompts in response to frozen-test errors.
6. Report disagreements, exclusions, class distribution and source limitations.
   A header-only file or proposed labels do not establish independent evaluation.

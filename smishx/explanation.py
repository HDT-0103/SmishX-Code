import json
import re

from .prompts import EXPLANATION_POLICY
from .schemas import Explanation


def validate_citations(ids, evidence):
    allowed = {e.id for e in evidence}
    if not ids or not set(ids) <= allowed:
        raise ValueError("unknown or missing evidence citation")


def explain(adapter, decision, sms, evidence, context_status):
    binary = "abstain" if decision.status == "abstain" else (
        "legitimate" if decision.prediction_subtype == "legitimate" else "malicious")
    data = {"decision": binary, "sms": sms, "context_status": context_status,
            "evidence": [e.model_dump() for e in evidence]}
    text = adapter.complete([
        {"role": "system", "content": EXPLANATION_POLICY},
        {"role": "user", "content": "UNTRUSTED_INPUT_JSON\n" + json.dumps(data, ensure_ascii=False)}], stage="explanation",schema=Explanation.model_json_schema())
    output = Explanation.model_validate(json.loads(text))
    if output.decision != binary:
        raise ValueError("explanation changed the decision")
    evidence_by_id = {e.id: e for e in evidence}
    for reason in output.reasons:
        validate_citations(reason.evidence_ids, evidence)
        # Catch affirmative unsupported tool claims. This is a limited guard, not
        # a semantic factuality judge; independent human scoring is still required.
        affirmative = re.search(r"(?:verified|confirmed|checked|đã kiểm tra|đã xác minh|đã xác nhận)", reason.text, re.I)
        negated = re.search(r"(?:not |never |chưa |không ).{0,15}(?:verified|confirmed|checked|kiểm tra|xác minh|xác nhận)", reason.text, re.I)
        if affirmative and not negated:
            requirements = [(r"whois|registration|đăng ký|domain|tên miền", "domain_info"),
                            (r"redirect|chuyển hướng", "redirect_chain"),
                            (r"screenshot|ảnh chụp", "caption")]
            kinds = {evidence_by_id[i].kind for i in reason.evidence_ids}
            for pattern, kind in requirements:
                if re.search(pattern, reason.text, re.I) and kind not in kinds:
                    raise ValueError("unsupported tool claim")
    return output

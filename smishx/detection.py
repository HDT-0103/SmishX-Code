"""Adapted SmishX: extraction -> frozen evidence -> decision -> same-provider explanation."""
import json
import time

from llm.providers import ProviderError
from .evidence import EvidenceProvider
from .explanation import explain, validate_citations
from .extraction import extract
from .prompts import PROMPT_VERSION, detection_messages, prompt_hash
from .schemas import Decision, Result


class Detector:
    def __init__(self, adapter, evidence=None, spam_prompt=True):
        self.adapter = adapter
        self.evidence = evidence or EvidenceProvider()
        self.spam_prompt = spam_prompt

    def analyze(self, sms, sample_id):
        start = time.perf_counter()
        before = len(self.adapter.events)
        result = Result(sample_id=sample_id, status="error", provider=self.adapter.config.provider,
                        model_id=self.adapter.config.model)
        try:
            if not isinstance(sms, str) or not sms.strip() or len(sms) > 5000:
                raise ValueError("invalid SMS")
            extraction = extract(sms)
            ev, context_status = self.evidence.for_sample(sample_id, sms, extraction["urls"])
            result.evidence, result.context_status = ev, context_status
            messages = detection_messages(sms, extraction, ev, context_status, self.spam_prompt)
            decision = Decision.model_validate(json.loads(self.adapter.complete(messages, stage="decision",schema=Decision.model_json_schema())))
            validate_citations(decision.evidence_ids, ev)
            explanation = explain(self.adapter, decision, sms, ev, context_status)
            result.explanation = explanation
            if decision.status == "abstain":
                result.status = "abstain"
            else:
                result.status = "ok"
                result.prediction_subtype = decision.prediction_subtype
                result.prediction_binary = "legitimate" if decision.prediction_subtype == "legitimate" else "malicious"
        except ProviderError as exc:
            result.error_type = exc.code
        except (ValueError, TypeError, KeyError):
            result.error_type = "INVALID_OUTPUT_OR_INPUT"
        except Exception:
            result.error_type = "PIPELINE_ERROR"  # never expose exception text or SMS/credentials
        result.latency_ms = round((time.perf_counter() - start) * 1000, 3)
        events = self.adapter.events[before:]
        result.metadata = {"prompt_version": PROMPT_VERSION, "prompt_sha256": prompt_hash(self.spam_prompt),
                           "evidence_sha256": self.evidence.digest, "evidence_mode": self.evidence.mode,
                           "spam_prompt": self.spam_prompt, "llm_calls": len(events), "calls": events,
                           "inference_latency_ms": sum(e["latency_ms"] for e in events),
                           "execution_kind": getattr(self.adapter, "execution_kind", "real_inference"), "confidence": None}
        return Result.model_validate(result.model_dump())

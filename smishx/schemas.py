from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Evidence(StrictModel):
    id: str
    source: Literal["sms_text", "snapshot"]
    kind: str
    claim: str = Field(max_length=10000)
    verified: bool = False


class Decision(StrictModel):
    status: Literal["ok", "abstain"]
    prediction_subtype: Literal["phishing", "spam", "legitimate"] | None
    evidence_ids: list[str] = Field(min_length=1, max_length=12)

    @model_validator(mode="after")
    def consistent(self):
        if (self.status == "ok") != (self.prediction_subtype is not None):
            raise ValueError("status/decision mismatch")
        return self


class Reason(StrictModel):
    text: str = Field(min_length=1, max_length=500)
    evidence_ids: list[str] = Field(min_length=1, max_length=12)


class Explanation(StrictModel):
    decision: Literal["malicious", "legitimate", "abstain"]
    reasons: list[Reason] = Field(min_length=1, max_length=4)
    advice: str = Field(min_length=1, max_length=600)


class Result(StrictModel):
    sample_id: str
    status: Literal["ok", "error", "abstain"]
    prediction_binary: Literal["malicious", "legitimate"] | None = None
    prediction_subtype: Literal["phishing", "spam", "legitimate"] | None = None
    evidence: list[Evidence] = Field(default_factory=list)
    explanation: Explanation | None = None
    context_status: Literal["none", "available", "partial", "missing", "error"] = "none"
    provider: str
    model_id: str
    latency_ms: float | None = None
    error_type: str | None = None
    metadata: dict = Field(default_factory=dict)

    @model_validator(mode="after")
    def valid_prediction(self):
        if self.status != "ok" and (self.prediction_binary is not None or self.prediction_subtype is not None):
            raise ValueError("error/abstain cannot be a prediction")
        if self.status == "ok":
            expected = "legitimate" if self.prediction_subtype == "legitimate" else "malicious"
            if self.prediction_subtype is None or self.prediction_binary != expected or self.explanation is None:
                raise ValueError("incomplete successful result")
        return self

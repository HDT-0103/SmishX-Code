"""Read-only, reviewed text snapshots. Missing evidence never triggers retrieval."""
import json
from datetime import datetime
from pathlib import Path

from .extraction import url_key
from .schemas import Evidence
from .utils import fingerprint, file_hash


class EvidenceError(ValueError):
    pass


class EvidenceProvider:
    def __init__(self, mode="none", path=None):
        if mode not in ("none", "frozen_snapshot"):
            raise EvidenceError("live retrieval is not implemented in the adapted pipeline")
        self.mode, self.path, self.records = mode, path, []
        self.digest = "none"
        if mode == "frozen_snapshot":
            if path is None or not Path(path).is_file():
                raise EvidenceError("BLOCKED_CONTEXT: approved snapshot file is missing")
            if Path(path).stat().st_size > 20 * 1024 * 1024:
                raise EvidenceError("snapshot bundle exceeds size limit")
            doc = json.loads(Path(path).read_text(encoding="utf-8"))
            if doc.get("schema_version") != "1" or doc.get("approved_for_lab") is not True:
                raise EvidenceError("snapshot approval/schema missing")
            self.records = doc["records"]
            seen = set()
            for rec in self.records:
                required = {"sample_id", "sms_sha256", "url_key", "status", "source", "acquired_at", "content_sha256", "content", "kind", "reviewed"}
                if not required <= rec.keys() or rec["reviewed"] is not True:
                    raise EvidenceError("unreviewed or incomplete snapshot")
                if rec["status"] not in ("available", "missing", "unavailable", "error"):
                    raise EvidenceError("invalid snapshot status")
                if rec["kind"] not in ("page_text", "domain_info", "redirect_chain", "brand_search", "caption"):
                    raise EvidenceError("unsupported snapshot kind")
                key = (rec["sample_id"], rec["url_key"], rec["kind"])
                if key in seen:
                    raise EvidenceError("duplicate snapshot record")
                seen.add(key)
                if rec["content_sha256"] != fingerprint(rec["content"]):
                    raise EvidenceError("snapshot content checksum mismatch")
                if not isinstance(rec["content"], str) or len(rec["content"]) > 8000:
                    raise EvidenceError("snapshot content exceeds text limit")
                if rec["url_key"]:
                    url_key(rec["url_key"])
                try:
                    stamp=datetime.fromisoformat(rec['acquired_at'].replace('Z','+00:00'))
                    if stamp.tzinfo is None:raise ValueError('timezone missing')
                except (ValueError,TypeError):
                    raise EvidenceError('snapshot acquisition timestamp must include timezone') from None
                if not rec['source'] or len(rec['sms_sha256'])!=64:
                    raise EvidenceError('snapshot source/SMS fingerprint missing')
            self.digest = file_hash(path)

    def for_sample(self, sample_id, sms, urls):
        evidence = [Evidence(id="E1", source="sms_text", kind="sms", claim=sms, verified=False)]
        if self.mode == "none":
            return evidence, "none"
        wanted = {url_key(u) for u in urls}
        records = [r for r in self.records if r["sample_id"] == sample_id and r['sms_sha256'] == fingerprint(sms) and
                   (not r["url_key"] or url_key(r["url_key"]) in wanted)]
        available = [r for r in records if r["status"] == "available"]
        for r in available:
            evidence.append(Evidence(id=f"E{len(evidence)+1}", source="snapshot", kind=r["kind"],
                                     claim=r["content"], verified=False))
        covered = {url_key(r["url_key"]) for r in available if r["url_key"]}
        if not available:
            return evidence, "error" if any(r['status']=='error' for r in records) else "missing"
        complete = wanted <= covered and all(r["status"] == "available" for r in records)
        return evidence, "available" if complete else "partial"

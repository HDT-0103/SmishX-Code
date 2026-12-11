"""
Chạy 3 tin mẫu (idx 2, 600, 601) qua pipeline gốc, không sửa main.py / prompt.

- Chỉ cho phép kết nối tới host của LLM_BASE_URL.
- Mọi lỗi API dừng chương trình (không để main.py biến thành category=True).
- Ghi lại từng LLM call (prompt, output) vào llm_calls.json.

    .venv/Scripts/python walkthrough/run_samples.py [idx ...]
"""

import csv
import datetime
import json
import socket
import subprocess
import sys
import time
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import urlparse

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
import config  # noqa: E402  (đọc .env)
from main import SMSPhishingDetector  # noqa: E402

LLM_HOST = urlparse(config.llm_base_url or "https://api.openai.com/v1").hostname
EVIDENCE = ROOT / "evidence"
if not (EVIDENCE / "index.json").exists():
    EVIDENCE = HERE / "fixture_evidence"
PAUSE_S = 8  # giãn cách giữa các call cho free tier


class LLMStop(BaseException):
    """BaseException để các `except Exception` trong main.py không nuốt được."""


def allow_only_llm_host():
    """Block every connection except to the LLM host, and block the crawler."""
    allowed_ips = set()
    real_getaddrinfo, real_connect = socket.getaddrinfo, socket.socket.connect

    def getaddrinfo(host, *a, **k):
        name = host.decode() if isinstance(host, bytes) else host
        if name != LLM_HOST:
            raise OSError(f"blocked DNS lookup of {name}")
        res = real_getaddrinfo(host, *a, **k)
        allowed_ips.update(r[4][0] for r in res)
        return res

    def connect(sock, address):
        if address[0] not in allowed_ips:
            raise OSError(f"blocked connection to {address[0]}")
        return real_connect(sock, address)

    def no_subprocess(*a, **k):
        raise OSError("crawler blocked")

    socket.getaddrinfo, socket.socket.connect = getaddrinfo, connect
    subprocess.run = no_subprocess


def record_calls(detector, log: list):
    """Wrap the detector's client so each LLM call is appended to `log`; any error stops the run."""
    real = detector.openai_client.chat.completions.create

    def create(**kwargs):
        content = kwargs["messages"][0]["content"]
        has_image = isinstance(content, list)
        entry = {
            "caller": sys._getframe(1).f_code.co_name,
            "has_image": has_image,
            "params": {k: v for k, v in kwargs.items() if k not in ("messages", "model")},
            "prompt": content[0]["text"] if has_image else content,
        }
        log.append(entry)
        time.sleep(PAUSE_S)
        try:
            resp = real(**kwargs)
        except Exception as e:
            entry["error"] = f"{type(e).__name__}: {e}"[:600]
            raise LLMStop(entry["error"]) from None
        choice = resp.choices[0]
        entry["output"] = choice.message.content
        entry["finish_reason"] = choice.finish_reason
        entry["usage"] = resp.usage.model_dump(exclude_none=True) if resp.usage else None
        if not choice.message.content:
            raise LLMStop(f"empty LLM answer (finish_reason={choice.finish_reason})")
        return resp

    detector.openai_client = SimpleNamespace(
        chat=SimpleNamespace(completions=SimpleNamespace(create=create)))


def main():
    idxs = [int(a) for a in sys.argv[1:]] or [2, 600, 601]
    with open(ROOT / "data" / "dataset.csv", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    allow_only_llm_host()

    for i in idxs:
        out = HERE / "output" / f"idx_{i}"
        out.mkdir(parents=True, exist_ok=True)
        # main.py dùng lại screenshot cũ nếu có -> xoá để luôn lấy từ evidence
        for old in out.glob("screenshot_*.png"):
            old.unlink()
        log = []
        det = SMSPhishingDetector(config.llm_api_key, "", "", "", model=config.llm_model,
                                  base_url=config.llm_base_url, evidence_dir=str(EVIDENCE))
        record_calls(det, log)
        try:
            det.detect_sms_phishing(rows[i]["SMS"], output_dir=str(out), enable_brand_search=False)
            result = json.loads((out / "analysis_output.json").read_text(encoding="utf-8"))
            if result["detect_result"].get("brief_reason") == "Analysis failed":
                (out / "analysis_output.json").unlink()
                raise LLMStop("detection failed to return valid JSON")
        except LLMStop as e:
            print(f"STOP idx={i}: {e}")
            sys.exit(1)
        finally:
            (out / "llm_calls.json").write_text(
                json.dumps(log, indent=1, ensure_ascii=False), encoding="utf-8")

        urls = result["URLs"]
        missing = [u["URL"] for u in urls.values() if not det._cached(det._normalize_url(u["URL"]))] \
            if isinstance(urls, dict) else []
        (out / "run_config.json").write_text(json.dumps({
            "idx": i,
            "label": rows[i]["label"],
            "model": config.llm_model,
            "base_url": config.llm_base_url,
            "params": "như main.py: không đặt temperature; response_format JSON; max_tokens=300 cho ảnh",
            "pause_seconds_between_calls": PAUSE_S,
            "brand_search": False,
            "evidence": EVIDENCE.name,
            "urls_missing_from_evidence": missing,
            "llm_calls": len(log),
            "commit": commit,
            "date": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
            "note": "Không so sánh trực tiếp với paper.",
        }, indent=1, ensure_ascii=False), encoding="utf-8")
        d = result["detect_result"]
        print(f"idx={i} label={rows[i]['label']} calls={len(log)} category={d.get('category')!r} "
              f"missing_evidence={missing}\n  {d.get('brief_reason')}")


if __name__ == "__main__":
    main()

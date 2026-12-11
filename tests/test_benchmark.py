"""
Mock tests for experiments/run_benchmark.py. No network, no real LLM, no real key.
"""

import csv
import json
import socket
import sys
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

import pytest

REPO = Path(__file__).resolve().parent.parent
for p in (REPO, REPO / "experiments", REPO / "scripts"):
    sys.path.insert(0, str(p))

openai = pytest.importorskip("openai")
pytest.importorskip("whois")

try:  # openai>=3 builds its errors on httpx2
    import httpx2 as httpx  # noqa: E402
except ImportError:
    import httpx  # noqa: E402

import config  # noqa: E402
import llm_guard  # noqa: E402
import main  # noqa: E402
import report  # noqa: E402
import run_benchmark  # noqa: E402
from make_subset import make_subset  # noqa: E402

DATASET = REPO / "data" / "dataset.csv"
BASE_URL = "https://llm.example.test/v1"


def rate_limit(daily=False, delay="2s"):
    """A Gemini-style 429 (per-day or per-minute quota)."""
    quota = "GenerateRequestsPerDayPerProjectPerModel" if daily else "GenerateRequestsPerMinute"
    body = [{"error": {"code": 429, "details": [{"quotaId": quota}, {"retryDelay": delay}]}}]
    request = httpx.Request("POST", BASE_URL + "/chat/completions")
    return openai.RateLimitError("rate limited", response=httpx.Response(429, request=request), body=body)


class FakeLLM:
    """Stands in for openai.OpenAI. `fail(stage)` may return an exception to raise."""

    def __init__(self):
        self.fail = lambda stage: None
        self.stages = []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create))

    def __call__(self, **_):
        return self

    def with_options(self, **_):
        return self

    def create(self, messages, model, **kwargs):
        content = messages[0]["content"]
        if isinstance(content, list):
            stage, text = "vision", "a page"
        elif content.startswith("Extract any URLs"):
            stage, text = "extraction", json.dumps(
                {"is_URL": False, "URLs": "non", "is_brand": False, "brands": "non"})
        elif content.startswith("I want you to act as a spam detector"):
            stage, text = "detection", json.dumps({"category": False, "brief_reason": "ok"})
        else:
            stage, text = "explanation", "fine"
        self.stages.append(stage)
        error = self.fail(stage)
        if error:
            raise error
        choice = SimpleNamespace(message=SimpleNamespace(content=text), finish_reason="stop")
        return SimpleNamespace(choices=[choice])


@pytest.fixture
def llm(monkeypatch):
    fake = FakeLLM()
    monkeypatch.setattr(main, "OpenAI", fake)
    monkeypatch.setattr(config, "llm_api_key", "test-key")
    monkeypatch.setattr(llm_guard.random, "uniform", lambda a, b: 0.0)
    real_init = llm_guard.GuardedLLM.__init__

    def init(self, *a, **k):
        k["sleep"] = lambda s: None
        real_init(self, *a, **k)

    monkeypatch.setattr(llm_guard.GuardedLLM, "__init__", init)
    return fake


@pytest.fixture
def subset(tmp_path):
    with open(DATASET, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    path = tmp_path / "subset.json"
    path.write_text(json.dumps({"idx": make_subset(rows, 120, 42)}), encoding="utf-8")
    return path


def run(tmp_path, *extra, model="model-a", out=None):
    """Run the benchmark offline on no-URL rows; returns (exit code, output path)."""
    out = out or tmp_path / f"{model}.jsonl"
    code = run_benchmark.main([
        "--model", model, "--base-url", BASE_URL, "--only-no-url",
        "--out", str(out), "--workdir", str(tmp_path / f"{model}_work"), *extra])
    return code, out


def records(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def test_subset_is_stratified():
    with open(DATASET, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    idx = make_subset(rows, 120, 42)
    assert len(set(idx)) == 120
    assert Counter(rows[i]["label"] for i in idx) == {"legitimate": 62, "spam": 32, "smishing": 26}
    assert idx == make_subset(rows, 120, 42)


@pytest.mark.parametrize("stage", ["detection", "explanation", "extraction"])
def test_api_error_is_not_a_prediction_and_is_rerun(llm, tmp_path, stage):
    request = httpx.Request("POST", BASE_URL)
    llm.fail = lambda s: openai.BadRequestError(
        "bad", response=httpx.Response(400, request=request), body=None) if s == stage else None
    code, out = run(tmp_path, "--limit", "2")
    assert code == 0
    assert [r["category"] for r in records(out)] == [None, None]
    assert all(r["error"] for r in records(out))

    llm.fail = lambda s: None
    run(tmp_path, "--limit", "2")
    assert [r["category"] for r in records(out)[2:]] == [False, False]


def test_429_is_retried(llm, tmp_path):
    pending = [rate_limit(), rate_limit()]
    llm.fail = lambda s: pending.pop() if s == "detection" and pending else None
    code, out = run(tmp_path, "--limit", "1")
    assert code == 0
    assert records(out)[0]["category"] is False and records(out)[0]["error"] is None


@pytest.mark.parametrize("daily", [True, False])
def test_quota_exit_75_then_resume(llm, tmp_path, capsys, daily):
    llm.fail = lambda s: rate_limit(daily=daily) if s == "detection" else None
    code, out = run(tmp_path, "--limit", "3", "--max-retries", "2")
    assert code == 75
    assert "quota hết, chạy lại sau" in capsys.readouterr().out
    assert len(records(out)) == 1 and records(out)[0]["category"] is None
    assert llm.stages.count("detection") == (1 if daily else 3)

    llm.fail = lambda s: None
    code, _ = run(tmp_path, "--limit", "3")
    assert code == 0
    assert report.summarize({r["idx"]: r for r in records(out)})["n"] == 3


def test_models_do_not_share_results(llm, tmp_path):
    shared = tmp_path / "all.jsonl"
    run(tmp_path, "--limit", "2", model="gemini-flash-lite", out=shared)
    run(tmp_path, "--limit", "2", model="gemini-flash", out=shared)
    assert Counter(r["model"] for r in records(shared)) == {"gemini-flash-lite": 2, "gemini-flash": 2}


def test_missing_evidence_is_not_run(llm, tmp_path):
    with open(DATASET, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    evidence = tmp_path / "evidence"
    evidence.mkdir()
    (evidence / "index.json").write_text("{}", encoding="utf-8")
    first_url = next(i for i, r in enumerate(rows) if r["if_URL"] == "1")
    idx_file = tmp_path / "one.json"
    idx_file.write_text(json.dumps({"idx": [first_url]}), encoding="utf-8")
    out = tmp_path / "m.jsonl"
    argv = ["--model", "m", "--base-url", BASE_URL, "--evidence-dir", str(evidence),
            "--idx-file", str(idx_file), "--out", str(out), "--workdir", str(tmp_path / "w")]
    run_benchmark.main(argv)
    run_benchmark.main(argv)  # same evidence: not appended twice
    assert llm.stages == []
    assert len(records(out)) == 1 and records(out)[0]["evidence_missing"]
    assert report.summarize({first_url: records(out)[0]})["evidence_missing"] == 1


def test_idx_file_needs_an_offline_mode(tmp_path, subset):
    with pytest.raises(SystemExit):
        run_benchmark.main(["--idx-file", str(subset), "--out", str(tmp_path / "x.jsonl")])


def test_offline_block_allows_only_llm_host(monkeypatch):
    monkeypatch.setattr(socket, "getaddrinfo", lambda host, *a, **k: [(0, 0, 0, "", ("203.0.113.7", 443))])
    connected = []
    monkeypatch.setattr(socket.socket, "connect", lambda self, address: connected.append(address))
    restore = run_benchmark.block_external_network(BASE_URL)
    try:
        socket.getaddrinfo("llm.example.test", 443)
        with socket.socket() as s:
            s.connect(("203.0.113.7", 443))
            with pytest.raises(OSError):
                s.connect(("203.0.113.8", 443))
        with pytest.raises(OSError):
            socket.getaddrinfo("phishing.example.test", 80)
    finally:
        restore()
    assert connected == [("203.0.113.7", 443)]


def test_token_bucket():
    now = [0.0]
    bucket = llm_guard.TokenBucket(6, clock=lambda: now[0],
                                   sleep=lambda s: now.__setitem__(0, now[0] + s))
    for _ in range(3):
        bucket.acquire()
    assert now[0] == pytest.approx(20.0)


def test_retry_delay_and_daily_quota():
    assert llm_guard.retry_delay(rate_limit(delay="37s")) == 37.0
    assert llm_guard.is_daily_quota(rate_limit(daily=True))
    assert not llm_guard.is_daily_quota(rate_limit())


def test_full_subset_run_with_quota_stop_and_resume(llm, tmp_path, subset):
    seen = []

    def fail(stage):
        seen.append(stage)
        return rate_limit(daily=True) if stage == "detection" and seen.count("detection") == 20 else None

    llm.fail = fail
    code, out = run(tmp_path, "--idx-file", str(subset))
    assert code == 75
    llm.fail = lambda s: None
    code, _ = run(tmp_path, "--idx-file", str(subset))
    assert code == 0
    with open(DATASET, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    wanted = [i for i in json.loads(subset.read_text())["idx"] if rows[i]["if_URL"] == "0"]
    s = report.summarize({r["idx"]: r for r in records(out)}, wanted)
    assert s["not_run"] == 0 and s["errors"] == 0
    assert s["n"] + s["evidence_missing"] == len(wanted)
    cfg = json.loads((tmp_path / "model-a.run_config.json").read_text(encoding="utf-8"))
    assert cfg["comparable_to_paper"] is False and len(cfg["sessions"]) >= 1
    assert "test-key" not in json.dumps(cfg)


def test_dataset_with_ids_is_keyed_by_id(llm, tmp_path):
    """D2: utf-8 BOM, idx-file by id, resume by id even if the row order changes."""
    data, ids = tmp_path / "d2.csv", tmp_path / "ids.json"

    def write(rows):
        with open(data, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f)
            w.writerow(["id", "SMS", "label", "if_URL"])
            w.writerows(rows)

    rows = [["VN001", "xin chao", "safe", "0"], ["VN002", "khuyen mai", "advertisement", "0"]]
    ids.write_text(json.dumps({"ids": ["VN002"]}), encoding="utf-8")
    out = tmp_path / "out.jsonl"
    argv = ["--model", "model-a", "--base-url", BASE_URL, "--dataset", str(data), "--out", str(out),
            "--workdir", str(tmp_path / "work"), "--only-no-url", "--idx-file", str(ids)]
    write(rows)
    assert run_benchmark.main(argv) == 0
    write(rows[::-1])
    assert run_benchmark.main(argv) == 0
    assert [(r["id"], r["label"]) for r in records(out)] == [("VN002", "advertisement")]

"""
Run the SmishX pipeline over data/dataset.csv with a chosen LLM and save one
JSON line per message. Safe to stop and re-run: messages already scored for this model
are skipped; messages that ended in an error are run again.

Exit codes: 0 done, 1 too many errors in a row, 2 bad key / model, 75 quota used up
(run the same command again later). Gemini usage: docs/RUN_GEMINI.md

Example (local Ollama):
    LLM_BASE_URL=http://localhost:11434/v1 LLM_API_KEY=ollama \
    python experiments/run_benchmark.py --model gemma3:4b --limit 5
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import urlparse

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "scripts"))
sys.path.insert(0, str(REPO_ROOT / "experiments"))

import config  # noqa: E402
from main import SMSPhishingDetector  # noqa: E402
from collect_evidence import extract_urls  # noqa: E402
from evaluate import to_bool  # noqa: E402
from llm_guard import (DEFAULT_MAX_RETRIES, DEFAULT_RPM, FatalLLMError, GuardedLLM,  # noqa: E402
                       LLMError, QuotaExhausted)

EXIT_ERRORS, EXIT_FATAL, EXIT_QUOTA = 1, 2, 75
MAX_CONSECUTIVE_ERRORS = 5


def is_set(value):
    return bool(value) and not str(value).startswith("your_")


def row_key(rec: dict, idx: int):
    """Datasets with their own `id` column (D2) are keyed by it, others by row number."""
    return rec.get("id") or idx


# Resume theo (model, idx/id): một file có thể chứa nhiều model, và model này chạy xong tin nào
# không có nghĩa model khác đã chạy tin đó. D2 dùng cột `id` nên đổi thứ tự dòng vẫn resume đúng.
def load_done(path, model, evidence_sha=None):
    """Keys (id or index) that need no further run for this model. Errors are not done. A message
    marked evidence_missing stays skipped only while the evidence index is unchanged."""
    done = set()
    if path.exists():
        with open(path, encoding="utf-8") as f:
            for line in f:
                try:
                    rec = json.loads(line)
                    if rec["model"] != model:
                        continue
                    if rec.get("evidence_missing"):
                        if rec.get("evidence_sha") == evidence_sha:
                            done.add(row_key(rec, rec["idx"]))
                    elif not rec.get("error") and to_bool(rec.get("category")) is not None:
                        done.add(row_key(rec, rec["idx"]))
                except (ValueError, KeyError):
                    pass
    return done


def block_external_network(llm_base_url=None):
    """Hard guarantee for offline runs: only localhost and the LLM host may be contacted,
    and the screenshot crawler cannot be started. Any other attempt raises an error.
    Returns a function that removes the block."""
    import socket

    allowed = {"localhost", "127.0.0.1", "::1"}
    llm_host = urlparse(llm_base_url).hostname if llm_base_url else None
    llm_ips = set()  # filled when the LLM host is resolved; connect() only sees addresses
    real_connect = socket.socket.connect
    real_getaddrinfo = socket.getaddrinfo
    real_run = subprocess.run

    def connect(sock, address):
        host = address[0] if isinstance(address, tuple) else address
        if host not in allowed and host not in llm_ips:
            raise OSError(f"offline mode: blocked connection to {host}")
        return real_connect(sock, address)

    def getaddrinfo(host, *a, **k):
        name = host.decode() if isinstance(host, bytes) else host
        if name not in allowed and name != llm_host:
            raise OSError(f"offline mode: blocked DNS lookup of {name}")
        result = real_getaddrinfo(host, *a, **k)
        if name == llm_host:
            llm_ips.update(r[4][0] for r in result)
        return result

    def run(cmd, *a, **k):
        if cmd and str(cmd[0]).endswith("node"):
            raise OSError("offline mode: crawler blocked")
        return real_run(cmd, *a, **k)

    socket.socket.connect, socket.getaddrinfo, subprocess.run = connect, getaddrinfo, run

    def restore():
        socket.socket.connect, socket.getaddrinfo, subprocess.run = (
            real_connect, real_getaddrinfo, real_run)

    return restore


def has_url(row):
    return str(row.get("if_URL", "")).startswith("1")


# Tin thiếu evidence bị loại (không gọi LLM, không tính điểm): nếu vẫn chấm thì model đoán khi
# không có nội dung trang / WHOIS, kết quả không so được với các tin đủ evidence.
def missing_evidence(detector, row):
    """URLs of a message that have no cached evidence."""
    urls = extract_urls(row["SMS"])
    if has_url(row) and not urls:
        return ["(if_URL=1 but no URL found by the collector's pattern)"]
    return [u for u in urls if detector.url_key(u) not in detector.evidence]


def sha256(path) -> str | None:
    path = Path(path)
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None


def git_commit():
    try:
        def git(*a):
            return subprocess.check_output(["git", *a], cwd=REPO_ROOT, text=True,
                                           stderr=subprocess.DEVNULL).strip()
        dirty = "-dirty" if git("status", "--porcelain", "--untracked-files=no") else ""
        return git("rev-parse", "HEAD") + dirty
    except (OSError, subprocess.SubprocessError):
        return "unknown"


def public_url(url):
    """base_url without credentials or query string."""
    if not url:
        return None
    u = urlparse(url)
    host = (u.hostname or "") + (f":{u.port}" if u.port else "")
    return f"{u.scheme}://{host}{u.path}"


def write_run_config(path, session):
    """Latest settings at the top, one entry per session underneath."""
    try:
        sessions = json.loads(path.read_text(encoding="utf-8"))["sessions"]
    except (OSError, ValueError, KeyError):
        sessions = []
    sessions.append(session)
    changed = sorted(k for k in ("model", "git_commit", "dataset_sha256", "evidence_index_sha256",
                                 "evidence_mode", "base_url")
                     if len({s.get(k) for s in sessions}) > 1)
    path.write_text(json.dumps({**session, "changed_between_sessions": changed, "sessions": sessions},
                               indent=1, ensure_ascii=False), encoding="utf-8")


def select_rows(args: argparse.Namespace, rows: list[dict]) -> list[int]:
    """Row numbers to run: --idx-file (or all rows), then --only-no-url, then --start/--limit."""
    if args.idx_file:
        with open(args.idx_file, encoding="utf-8") as f:
            subset = json.load(f)
        if "ids" in subset:  # subsets of datasets with an `id` column (D2)
            position = {r["id"]: i for i, r in enumerate(rows)}
            selected = [position[x] for x in subset["ids"]]
        else:
            selected = subset["idx"]
    else:
        selected = list(range(len(rows)))
    if args.only_no_url:
        selected = [i for i in selected if not has_url(rows[i])]
    end = None if args.limit is None else args.start + args.limit
    return selected[args.start:end]


def build_session(args: argparse.Namespace, offline: bool, brand_search: bool,
                  evidence_sha: str | None) -> dict:
    """Settings of this run, as written to run_config.json."""
    return {
        "started": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "model": args.model,
        "base_url": public_url(args.base_url),
        "params": {"temperature": "not set (provider default)",
                   "max_tokens": {"screenshot_description": 300, "other_calls": "not set"},
                   "response_format": "json_object as in main.py"},
        "git_commit": git_commit(),
        "dataset_sha256": sha256(args.dataset),
        "evidence_index_sha256": evidence_sha,
        "evidence_mode": "cache" if args.evidence_dir else "no_url_only" if offline else "live",
        "subset_file": Path(args.idx_file).name if args.idx_file else None,
        "subset_sha256": sha256(args.idx_file) if args.idx_file else None,
        "rpm": args.rpm,
        "max_retries": args.max_retries,
        "screenshot": not args.no_screenshot,
        "brand_search": brand_search,
        "comparable_to_paper": False,
    }


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):  # Vietnamese messages on a Windows console
            stream.reconfigure(encoding="utf-8", errors="replace")

    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default=config.llm_model)
    ap.add_argument("--base-url", default=config.llm_base_url)
    ap.add_argument("--dataset", default=str(REPO_ROOT / "data" / "dataset.csv"))
    ap.add_argument("--out", default=None, help="JSONL output (default experiments/results/<model>.jsonl)")
    ap.add_argument("--workdir", default=None, help="Per-message analysis folders")
    ap.add_argument("--start", type=int, default=0)
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--time-budget-hours", type=float, default=None,
                    help="Stop cleanly after this many hours (e.g. 11 on Kaggle)")
    ap.add_argument("--shard", type=int, default=0, help="This worker's shard index")
    ap.add_argument("--num-shards", type=int, default=1, help="Split messages across N workers")
    ap.add_argument("--evidence-dir", default=None,
                    help="Use web evidence from scripts/collect_evidence.py; no URL is contacted")
    ap.add_argument("--no-screenshot", action="store_true")
    ap.add_argument("--no-brand-search", action="store_true")
    ap.add_argument("--rpm", type=float, default=DEFAULT_RPM, help="Max LLM requests per minute (0 = no limit)")
    ap.add_argument("--max-retries", type=int, default=DEFAULT_MAX_RETRIES, help="Retries for 429 / server errors")
    ap.add_argument("--idx-file", default=None,
                    help="Run only these rows (scripts/make_subset.py); --start/--limit slice this list")
    ap.add_argument("--only-no-url", action="store_true",
                    help="Run only rows with if_URL=0; needs no evidence, no URL is contacted")
    args = ap.parse_args(argv)
    if args.idx_file and not (args.evidence_dir or args.only_no_url):
        ap.error("--idx-file needs --evidence-dir or --only-no-url (it never fetches URLs live)")

    # D1 và D2 phải dùng --out/--workdir riêng: tên mặc định chỉ theo model, report/evaluate gộp
    # theo idx và thư mục phân tích cũng đặt theo idx, nên chạy chung thì hai tập đè lên nhau.
    safe = re.sub(r"[^A-Za-z0-9._-]+", "_", args.model)
    out = Path(args.out or REPO_ROOT / "experiments" / "results" / f"{safe}.jsonl")
    workdir = Path(args.workdir or REPO_ROOT / "experiments" / "results" / f"{safe}_analysis")
    out.parent.mkdir(parents=True, exist_ok=True)

    offline = bool(args.evidence_dir or args.only_no_url)
    brand_search = not args.no_brand_search and not offline  # Google results are not cached
    if brand_search and not (is_set(config.google_cloud_API_key) and is_set(config.search_engine_ID)):
        print("[warn] Google Custom Search keys not set -> brand search disabled")
        brand_search = False

    detector = SMSPhishingDetector(
        openai_api_key=config.llm_api_key,
        jina_api_key=config.jina_api_key,
        google_cloud_API_key=config.google_cloud_API_key,
        search_engine_id=config.search_engine_ID,
        model=args.model,
        base_url=args.base_url,
        evidence_dir=args.evidence_dir,
    )
    if offline and detector.evidence is None:
        detector.evidence = {}  # nothing cached; the pipeline must still not go to the web
    guard = GuardedLLM(rpm=args.rpm, max_retries=args.max_retries)
    guard.attach(detector)

    with open(args.dataset, encoding="utf-8-sig") as f:  # -sig: tolerate a BOM (Excel exports)
        rows = list(csv.DictReader(f))
    selected = select_rows(args, rows)

    evidence_sha = sha256(Path(args.evidence_dir) / "index.json") if args.evidence_dir else None
    # Results of this model: the output file, plus the default and shard files next to it
    done = set()
    for f in {out, out.parent / f"{safe}.jsonl", *out.parent.glob(f"{safe}.shard*.jsonl")}:
        done |= load_done(f, args.model, evidence_sha)
    todo = [i for i in selected if row_key(rows[i], i) not in done and i % args.num_shards == args.shard]

    session = build_session(args, offline, brand_search, evidence_sha)
    config_path = out.with_name(out.stem + ".run_config.json")

    restore = None
    if offline:
        restore = block_external_network(args.base_url)
        print(f"[info] Offline mode ({session['evidence_mode']}): only the LLM host is reachable")
    elif not is_set(config.jina_api_key):
        print("[info] No Jina key -> using keyless r.jina.ai (rate-limited)")
    print(f"shard={args.shard}/{args.num_shards} model={args.model} base_url={public_url(args.base_url)} "
          f"selected={len(selected)} todo={len(todo)} already_done={len(done & {row_key(rows[i], i) for i in selected})} "
          f"screenshot={not args.no_screenshot} brand_search={brand_search}", flush=True)

    def save(rec):
        with open(out, "a", encoding="utf-8") as of:
            of.write(json.dumps(rec, ensure_ascii=False) + "\n")

    counts = {"scored": 0, "error": 0, "evidence_missing": 0}
    exit_code, outcome, streak = 0, "finished", 0
    t_start = time.time()
    try:
        for n, i in enumerate(todo, 1):
            if args.time_budget_hours and time.time() - t_start > args.time_budget_hours * 3600:
                print("[stop] time budget reached; re-run to resume", flush=True)
                outcome = "time budget"
                break
            row = rows[i]
            rec = {"idx": i, "label": row["label"], "model": args.model, "SMS": row["SMS"]}
            if row.get("id"):
                rec["id"] = row["id"]

            def mark_missing(urls):
                rec.update({"category": None, "error": None, "evidence_missing": True,
                            "missing_urls": urls, "evidence_sha": evidence_sha})
                counts["evidence_missing"] += 1
                print(f"[{n}/{len(todo)}] idx={i} evidence_missing {urls}", flush=True)

            if offline:
                missing = missing_evidence(detector, row)
                if missing:
                    mark_missing(missing)
                    save(rec)
                    continue

            print(f"start idx={i}", flush=True)
            msg_dir = workdir / str(i)
            if offline:  # main.py reuses an existing screenshot file
                for old in msg_dir.glob("screenshot_*.png"):
                    old.unlink()
            t0 = time.time()
            stop = None
            before = dict(guard.stats)
            try:
                detector.detect_sms_phishing(
                    row["SMS"], output_dir=str(msg_dir),
                    enable_screenshot=not args.no_screenshot,
                    enable_brand_search=brand_search,
                )
                with open(msg_dir / "analysis_output.json", encoding="utf-8") as af:
                    analysis = json.load(af)
                det = analysis.get("detect_result", {})
                # main.py's fallback for unreadable answers is category=True; not a prediction
                failed = det.get("brief_reason") == "Analysis failed"
                category = None if failed else det.get("category")
                rec.update({
                    "category": category,
                    "brief_reason": det.get("brief_reason"),
                    "detection_failed": failed,
                    "user_friendly_output": analysis.get("user_friendly_output"),
                    "error": None if to_bool(category) is not None
                    else "detection returned no usable category",
                })
                # The LLM may extract a URL that the pre-check pattern did not see
                urls = analysis.get("URLs")
                if offline and isinstance(urls, dict):
                    missing = [u["URL"] for u in urls.values()
                               if detector.url_key(u["URL"]) not in detector.evidence]
                    if missing:
                        mark_missing(missing)
            except QuotaExhausted as e:
                rec.update({"category": None, "error": str(e)})
                stop = (EXIT_QUOTA, "quota", f"quota hết, chạy lại sau ({e})")
            except FatalLLMError as e:
                rec.update({"category": None, "error": str(e)})
                stop = (EXIT_FATAL, "fatal", f"[stop] sai key/model: {e}")
            except (LLMError, Exception) as e:  # keep going; record the failure
                rec.update({"category": None, "error": f"{type(e).__name__}: {e}"[:500]})
            rec["seconds"] = round(time.time() - t0, 1)
            rec["llm"] = {k: v - before[k] for k, v in guard.stats.items()}
            save(rec)
            if stop:
                counts["error"] += 1
                exit_code, outcome, message = stop
                print(message, flush=True)
                break
            if not rec.get("evidence_missing"):
                counts["error" if rec["error"] else "scored"] += 1
                streak = streak + 1 if rec["error"] else 0
                print(f"[{n}/{len(todo)}] idx={i} label={row['label']} category={rec['category']} "
                      f"{rec['seconds']}s{' ERROR ' + rec['error'] if rec['error'] else ''}", flush=True)
            if streak >= MAX_CONSECUTIVE_ERRORS:
                print(f"[stop] {streak} lỗi liên tiếp; kiểm tra rồi chạy lại", flush=True)
                exit_code, outcome = EXIT_ERRORS, "too many errors"
                break
    except KeyboardInterrupt:
        outcome = "interrupted"
        raise
    finally:
        if restore:
            restore()
        session.update({"outcome": outcome, "counts": counts, "llm_stats": guard.stats})
        if guard.stats["vision_truncated"]:
            session["vision_max_tokens_note"] = (
                f"{guard.stats['vision_truncated']}/{guard.stats['vision_calls']} screenshot "
                "descriptions hit max_tokens=300; suggestion: 1024 (not applied)")
        write_run_config(config_path, session)
    print(f"[summary] {counts} llm={guard.stats}", flush=True)
    return exit_code


if __name__ == "__main__":
    sys.exit(main())

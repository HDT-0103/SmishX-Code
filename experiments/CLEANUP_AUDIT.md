# Audit file của Sơn trước khi tạo `son-final` (2026-12-11)

Chỉ xét phần của Sơn. File ngoài git (log, `*.pid`, `_analysis`, raw theo phần) không nằm trong nhánh và được giữ nguyên trên máy.

## KEEP
| File | Lý do |
|---|---|
| `experiments/run_benchmark.py`, `llm_guard.py`, `report.py` | code chạy benchmark và metric D1 |
| `scripts/make_subset.py`, `scripts/check_report_inputs.py` | tạo subset; metric D2 |
| `tests/test_benchmark.py` | test của phần trên |
| `docs/RUN_GEMINI.md`, `walkthrough/**` | hướng dẫn chạy |
| `experiments/RESULTS_gemini.md`, `RESULTS_D2.md` | báo cáo kết quả |
| `results/KET_QUA_THUC_NGHIEM_final.csv` | bảng nộp |
| `results/gemini-3.5-flash-lite.jsonl`, `.run_config.json` | raw D1 |
| `results/gemini-3.5-flash-lite_D1_full_subset215_clean.jsonl` | D1 dùng để tính số |
| `results/d2/..._D2_all.jsonl`, `_all.run_config.json`, `_all285_clean.jsonl` | raw gộp và D2 dùng để tính số |
| `subsets/stratified_120`, `stratified_ext100`, `pilot_10`, `flash_pilot_12`, `d2_balanced_30`, `d2_balanced_120`, `d2_rest_partA/B`, `d2_last_partD/E` | được run_config ghi là `subset_file` |
| `subsets/d2_batch2_50`, `d2_rest_partC` | định nghĩa batch seed 44 và 54 tin chạy lại ở D/E |

## REMOVE
| File | Lý do |
|---|---|
| `subsets/d2_partC_pending.json` | ghi "CHƯA chạy" nhưng đã chạy xong; không file nào tham chiếu |
| `experiments/D2_BATCH2_HANDOFF.md` | hướng dẫn dùng một lần cho các phiên song song |
| `results/d2/..._D2_all230_clean.jsonl` | mọi id đã có trong `all285`; không còn tham chiếu |
| `results/d2/..._D2_balanced119_clean.jsonl` | như trên |
| `results/..._D1_full_subset118_clean.jsonl` | mọi idx đã có trong `subset215`; không còn tham chiếu |

File đã xóa vẫn lấy lại được từ lịch sử git (nhánh `d2-gemini`).

## MERGE
Không có.

## UNSURE (giữ nguyên)
| File | Lý do |
|---|---|
| `results/d2/..._D2_balanced30_clean.jsonl` | có id không nằm trong `all285` |
| `results/gemini-3.5-flash_D1_full_subset4_clean.jsonl`, `gemini-3.5-flash.run_config.json` | thử nghiệm model flash, không rõ có cần nộp |
| `d2_repl1.json`, `d2_smoke_2.json` | run_config nhắc tới nhưng chưa từng được commit |

## Code
Không thấy import thừa hay code chết (đã dọn ở nhánh `cleanup`).

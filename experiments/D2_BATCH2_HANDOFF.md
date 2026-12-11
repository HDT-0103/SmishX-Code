# D2 batch2 (50 tin, seed 44): bàn giao cho phiên chạy phụ

Nhánh `d2-gemini`. Model `gemini-3.5-flash-lite`, 5 RPM, prompt và tham số giữ nguyên.

## Trạng thái (2026-12-11)

| Phần | Số tin | File idx | Ai chạy | Output |
|---|---:|---|---|---|
| Đã chạy | 5 (VN109, VN224, VN219, VN208, VN222) | (nằm trong `d2_batch2_50.json`) | phiên chính, xong | `gemini-3.5-flash-lite_D2.jsonl` |
| A | 15 | `experiments/subsets/d2_batch2_partA.json` | phiên chính, **đã khởi chạy** (key 1). KHÔNG chạy lại | `gemini-3.5-flash-lite_D2.jsonl` |
| B | 15 | `experiments/subsets/d2_batch2_partB.json` | **CHƯA chạy**, phiên phụ 1 (key 2) | `gemini-3.5-flash-lite_D2_partB.jsonl` |
| C | 15 | `experiments/subsets/d2_batch2_partC.json` | **CHƯA chạy**, phiên phụ 2 (key 3) | `gemini-3.5-flash-lite_D2_partC.jsonl` |

Các file output nằm trong `experiments/results/d2/`.

## Chạy phần B hoặc C (PowerShell, tại gốc repo)

Lệnh dưới là cho phần B. Với phần C: đổi cả 3 chỗ `partB` thành `partC` và dùng key 3.

Cần có `evidence_d2/` (không nằm trong git). Đặt key của phần đó vào biến môi trường của phiên đó; biến này được ưu tiên hơn `.env`. Không in và không commit key.

```powershell
$env:LLM_API_KEY = '<key 2>'
.\.venv\Scripts\python.exe experiments/run_benchmark.py --model gemini-3.5-flash-lite --dataset data/D2_dataset.csv --evidence-dir evidence_d2 --rpm 5 --idx-file experiments/subsets/d2_batch2_partB.json --out experiments/results/d2/gemini-3.5-flash-lite_D2_partB.jsonl --workdir experiments/results/d2/_analysis_partB
```

`.env` vẫn phải có `LLM_BASE_URL` như phiên chính. Exit 75 là hết quota: chạy lại đúng lệnh trên để tiếp tục.

## Quy tắc cho phiên phụ

- Chỉ chạy đúng một phần được giao (B hoặc C). Không ghi vào `gemini-3.5-flash-lite_D2.jsonl` trong lúc phần A đang chạy.
- Không thay thế tin lỗi hoặc `evidence_missing`.
- Không dừng tiến trình không do mình khởi chạy.
- Chạy xong: `git pull --rebase`, rồi commit/push file `_D2_part<B|C>.jsonl` (quét key trước, không stage `evidence_d2/`, `.env`, log, `_analysis*`).

## Gộp và tính metric (sau khi cả A, B và C xong)

Nối `_D2_partB.jsonl`, `_D2_partC.jsonl` với `_D2.jsonl`, lấy mỗi id một dòng chấm được thành `gemini-3.5-flash-lite_D2_cumulativeN_clean.jsonl`, rồi tính bằng `scripts/check_report_inputs.py` và cập nhật `experiments/RESULTS_D2.md`, ghi rõ "gồm batch2 (50 tin, seed 44) thêm vào mẫu cân bằng ban đầu; không còn cân bằng chính xác".

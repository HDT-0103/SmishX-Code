# D2: chạy nốt toàn bộ tin còn lại, chia 3 phần

Nhánh `d2-gemini`. Model `gemini-3.5-flash-lite`, 5 RPM, prompt và tham số giữ nguyên.

## Cập nhật cuối (2026-12-11)

Đã chạy xong A, B, D, E (55 tin cuối gồm phần C và VN243). Không còn tin chờ; n=285, xem `RESULTS_D2.md`. Bảng dưới là lúc chia.

## Trạng thái lúc chia

D2 có 300 tin. Đã có kết quả cho 133 tin trước khi chia (gồm VN152 lỗi, 7 tin `evidence_missing` và 6 tin batch2). Bỏ VN062, VN167, VN201 (thiếu evidence). Còn **164 tin**:

| Phần | Số tin | File idx | Ai chạy | Output |
|---|---:|---|---|---|
| A | 55 | `experiments/subsets/d2_rest_partA.json` | phiên chính, **đã khởi chạy** (key 1). KHÔNG chạy lại | `gemini-3.5-flash-lite_D2.jsonl` |
| B | 55 | `experiments/subsets/d2_rest_partB.json` | **CHƯA chạy**, phiên phụ 1 (key 2) | `gemini-3.5-flash-lite_D2_partB.jsonl` |
| C | 54 | `experiments/subsets/d2_rest_partC.json` | **CHƯA chạy**, phiên phụ 2 (key 3) | `gemini-3.5-flash-lite_D2_partC.jsonl` |

Các file output nằm trong `experiments/results/d2/`. Mỗi phần chạy các tin thuộc batch2 (50 tin, `d2_batch2_50.json`) trước, rồi đến phần còn lại. Mọi bản chia cũ `d2_batch2_part*.json` đã bỏ.

## Chạy phần B hoặc C (PowerShell, tại gốc repo)

Máy khác thì `git pull` trước. Lệnh dưới là cho phần B. Với phần C: đổi cả 3 chỗ `partB` thành `partC` và dùng key 3.

Cần có `evidence_d2/` (không nằm trong git). Key 2 và 3 nằm trong `.env` (`LLM_API_KEY_2`, `LLM_API_KEY_3`); lệnh dưới nạp vào biến môi trường mà không in ra; biến này được ưu tiên hơn `.env`. Không in và không commit key.

```powershell
$env:LLM_API_KEY = & .\.venv\Scripts\python.exe -c "from dotenv import dotenv_values; print(dotenv_values('.env')['LLM_API_KEY_2'])"   # phần C: LLM_API_KEY_3
.\.venv\Scripts\python.exe experiments/run_benchmark.py --model gemini-3.5-flash-lite --dataset data/D2_dataset.csv --evidence-dir evidence_d2 --rpm 5 --idx-file experiments/subsets/d2_rest_partB.json --out experiments/results/d2/gemini-3.5-flash-lite_D2_partB.jsonl --workdir experiments/results/d2/_analysis_partB
```

`.env` vẫn phải có `LLM_BASE_URL` như phiên chính. Exit 75 là hết quota: chạy lại đúng lệnh trên để tiếp tục.

## Quy tắc cho phiên phụ

- Chỉ chạy đúng một phần được giao (B hoặc C). Không ghi vào `gemini-3.5-flash-lite_D2.jsonl` trong lúc phần A đang chạy.
- Không thay thế tin lỗi hoặc `evidence_missing`.
- Không dừng tiến trình không do mình khởi chạy.
- Nếu chung thư mục repo với phiên chính (3 terminal trên một máy): **không chạy lệnh git nào** (không pull, switch, commit, push); phiên chính commit giúp. Nếu ở máy khác: `git pull --rebase` rồi commit/push file `_D2_part<B|C>.jsonl` (quét key trước, không stage `evidence_d2/`, `.env`, log, `_analysis*`).

## Gộp và tính metric (sau khi cả A, B và C xong)

Nối `_D2_partB.jsonl`, `_D2_partC.jsonl` với `_D2.jsonl`, lấy mỗi id một dòng chấm được thành `gemini-3.5-flash-lite_D2_cumulativeN_clean.jsonl` (N = số tin chấm thật), rồi tính bằng `scripts/check_report_inputs.py` và cập nhật `experiments/RESULTS_D2.md`, ghi rõ n thật, "gồm batch2 (50 tin, seed 44) và phần còn lại thêm vào mẫu cân bằng ban đầu; không còn cân bằng chính xác".

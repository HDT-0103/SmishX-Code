# Chạy SmishX bằng Gemini (free tier)

Kết quả **không so sánh trực tiếp với paper** (khác model, subset nhỏ). Lệnh chạy trong Git Bash, ở gốc repo.

`.env` (không commit): `LLM_API_KEY`, `LLM_MODEL=gemini-3.5-flash-lite`, `LLM_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai/`.

```bash
PY=.venv/Scripts/python
SUB=experiments/subsets/stratified_120.json    # tạo lại: $PY scripts/make_subset.py --n 120 --seed 42
OUT=experiments/results/gemini-3.5-flash-lite.jsonl
```

Subset 120 tin: legit 62, spam 32, smishing 26; 66 tin có URL.

## 1. Chọn chế độ

| Chế độ | Cờ | Chạy được | Ghi chú |
|---|---|---|---|
| Đủ pipeline | `--evidence-dir evidence` | 120 tin, trừ tin thiếu evidence | cần `evidence/` thật; **không** dùng fixture của walkthrough |
| Chưa có evidence | `--only-no-url` | 54 tin: **53 legit, 1 smishing, 0 spam** | chỉ cho biết tỷ lệ báo nhầm trên tin legit; precision/recall/F1 vô nghĩa |

Cả hai chế độ chỉ cho kết nối tới host LLM. `--idx-file` bắt buộc đi với một trong hai.

## 2. Pilot 10 tin
```bash
$PY experiments/run_benchmark.py --evidence-dir evidence --idx-file $SUB --limit 10 --rpm 10
```
(Chưa có evidence: thay `--evidence-dir evidence` bằng `--only-no-url`.) Kiểm tra `$OUT` và `*.run_config.json` trước khi chạy tiếp.

## 3. Chạy subset theo ngày
```bash
$PY experiments/run_benchmark.py --evidence-dir evidence --idx-file $SUB --rpm 10
```
Chạy lại đúng lệnh này mỗi ngày. Tin đã chấm được bỏ qua, tin lỗi chạy lại.

| Exit code | Nghĩa |
|---|---|
| 0 | hết danh sách (vẫn có thể còn tin lỗi, chạy lại một lần) |
| 75 | quota hết, chạy lại sau |
| 2 | sai key hoặc tên model |
| 1 | 5 lỗi liên tiếp |

`--rpm 10` là giá trị đề xuất, hãy xem quota thật trong Google AI Studio. Ước lượng: 3 call cho tin không URL, thêm 2 call mỗi URL; cả subset khoảng 500 call, `--only-no-url` khoảng 160.

## 4. Evaluate
```bash
$PY experiments/report.py $OUT --idx-file $SUB    # n, lỗi, evidence_missing, confusion matrix, Wilson 95% CI
$PY experiments/evaluate.py $OUT                  # script gốc, mọi dòng trong file
```
Positive = spam + smishing. Tin lỗi và `evidence_missing` bị loại khỏi metric.

## 5. So với Gemma/Qwen trên cùng idx
```bash
$PY experiments/report.py ~/Downloads/gemma3_12b.jsonl ~/Downloads/qwen3-vl_8b-instruct.jsonl --match $OUT
```
`--match` chỉ chấm những idx mà Gemini đã chấm được. Chỉ so nội bộ: chưa rõ Gemma/Qwen chạy bằng evidence nào, nên tin có URL có thể không cùng đầu vào.

## Mô tả ảnh (`max_tokens=300`)
Kiểm trên 3 call ảnh của walkthrough (`gemini-3.5-flash-lite`, ảnh placeholder đơn giản): đều `finish_reason=stop`, 99–147 token, không rỗng. **Chưa đề xuất đổi.** Ảnh chụp thật nhiều chữ hơn: xem `llm_stats.vision_truncated` trong run_config; nếu > 0, file sẽ ghi đề xuất 1024 (không tự đổi). Câu trả lời rỗng được tính là lỗi.

## D1 và D2: dùng `--out` và `--workdir` riêng

Tên mặc định của file kết quả và thư mục phân tích chỉ theo model. `report.py`/`evaluate.py` gộp theo `idx`,
thư mục phân tích cũng đặt theo `idx`, nên chạy D2 mà không đặt riêng sẽ đè lên D1.

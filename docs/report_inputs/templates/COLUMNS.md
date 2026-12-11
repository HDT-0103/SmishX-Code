# Ý nghĩa các cột

## predictions.csv (giống hệt jsonl của `experiments/run_benchmark.py`)
| Cột | Giá trị |
|---|---|
| idx | D1: số dòng trong `data/dataset.csv` (0–1199). D2: `id` trong `D2_dataset.csv` |
| label | nhãn thật. D1: `legitimate` / `spam` / `smishing`. D2: `safe` / `advertisement` / `scam` |
| model | tag model chính xác |
| SMS | nội dung SMS (có thể để trống nếu file dataset đã có) |
| category | output của model: `true` = phishing/spam (malicious), `false` = legitimate. **Để trống nếu lỗi** |
| brief_reason | lý do ngắn model đưa ra |
| detection_failed | `true` nếu code phải dùng fallback (không parse được JSON lần cuối) |
| user_friendly_output | câu giải thích cho người dùng |
| error | thông báo lỗi/timeout; trống nếu chạy ổn |
| seconds | tổng thời gian xử lý SMS đó (giây) |

Nếu có thêm output 3 lớp (prompt chỉnh cho D2) thì thêm cột `pred_label` (`safe`/`advertisement`/`scam`).

## d2_dataset.csv
`label` = nhãn cuối sau khi thống nhất; `annotator_1/2` = nhãn từng người gán độc lập; `if_URL`, `if_phone` = 0/1; `source` = nguồn (ghi ngắn, chi tiết ở form mục D).

## explanation_audit.csv
Mỗi dòng = 1 người chấm × 1 SMS. `has_*` = 0/1; `completeness` = tổng 3 cột `has_*` (0–3); `factual_consistency` = 1 nếu mọi khẳng định đều đúng với SMS + evidence; `unsupported_claim` = chép khẳng định bịa (nếu có).

## user_study_tasks.csv
Mỗi dòng = 1 người × 1 SMS. `condition` = `label_only` / `explanation`; `condition_order` = điều kiện này làm thứ mấy (1/2); `correct` = 0/1; `confidence_1_5` = mức tự tin.

## user_study_sus.csv
10 câu SUS chuẩn, thang 1–5 (script tự tính điểm SUS 0–100).

## stage_latency.csv
`stage` ∈ `extract`, `evidence`, `detect`, `explain` (hoặc tên bước khác, ghi rõ trong form).

# Kết quả SmishX với Gemini (113/120 tin đã chấm)

**Gemini gemini-3.5-flash-lite, cached evidence của Trí, n=113, KHÔNG so sánh trực tiếp với paper** (paper: GPT-4o, live tools, 1.200 tin).

Chạy 10/12/2026, `--rpm 5`, `stratified_120`, evidence thu thập 27/11/2026. Dừng vì hết quota (exit 75). Đã ghi 116/120: 113 chấm được, 1 lỗi (idx 94, 429), 2 `evidence_missing` (idx 25, 1091), 4 chưa chạy.

## Metric trên cùng 113 idx (positive = spam + smishing)

| Model | accuracy [Wilson 95% CI] | precision [CI] | recall [CI] | F1 |
|---|---|---|---|---|
| **gemini-3.5-flash-lite** | 0.965 [0.913, 0.986] | 0.964 [0.877, 0.990] | 0.964 [0.877, 0.990] | 0.964 |
| gemma3:12b | 0.858 [0.782, 0.911] | 0.791 [0.679, 0.871] | 0.964 [0.877, 0.990] | 0.869 |
| qwen3-vl:8b-instruct | 0.894 [0.824, 0.938] | 0.864 [0.755, 0.930] | 0.927 [0.827, 0.971] | 0.895 |

| Confusion matrix | TN | FP | FN | TP |
|---|---|---|---|---|
| Gemini | 56 | 2 | 2 | 53 |
| Gemma | 44 | 14 | 2 | 53 |
| Qwen | 50 | 8 | 4 | 51 |

| Lỗi theo nhãn | Gemini | Gemma | Qwen |
|---|---|---|---|
| legitimate (58): FP | 2 | 14 | 8 |
| spam (32): FN | 2 | 2 | 3 |
| smishing (23): FN | 0 | 0 | 1 |

Exact McNemar (cùng idx): Gemini đúng riêng / model kia đúng riêng là 13/1 với Gemma (p=0.002), 10/2 với Qwen (p=0.039; không đạt ngưỡng 0.025 nếu hiệu chỉnh cho 2 phép so). Khác biệt chủ yếu ở FP trên tin legit. Chưa xác nhận Gemma/Qwen dùng cùng evidence, nên chưa quy được khác biệt cho model.

## Ca Gemini sai (cả 4 ca)

| idx, label → dự đoán | SMS (rút gọn) | `brief_reason` | Evidence | Gemma / Qwen |
|---|---|---|---|---|
| 725, legit → True | "Delivered: Hi Sk, your package with Nestle Lactogro... lybr.at/2790a93b8" | "inconsistent brand reference with a non-functional URL" | trang 502 Bad Gateway, ảnh là trang lỗi | True / True |
| 352, legit → True | "Juz go google n search 4 qet..." | "search for an unknown term on Google... unsolicited spam" | không có URL | True / False |
| 889, spam → False | "This is CJ with POR... survey about politics in San Diego: surveymonkey.com/r/..." | "legitimate survey invitation... trusted survey platform" | survey đã đóng | False / False |
| 1030, spam → False | "Your Discounted Conveyancing Index Quotes Can Be Viewed... tx.vc/r/2ZcpW/" | "legitimate service notification... providing requested quotes" | lỗi Jina: không resolve được `tx.vc`; không có ảnh | True / True |

## Hạn chế
- Chỉ **174/505** URL có screenshot.
- **306** URL có `jina_content` là JSON lỗi của Jina (domain không resolve 283, `tinyurl.com` bị Jina chặn 14, timeout 9). Pipeline đưa nguyên lỗi này vào bước tóm tắt.
- **61** URL có WHOIS rỗng.
- idx 25 bị loại vì URL Gemini trích khác cache (dự đoán trước khi loại là True trên tin legit, tức sẽ là 1 FP). idx 1091 bị loại cùng lý do (`wap. mobsi.com`).
- Subset 113 tin, một model, một lần chạy, temperature mặc định.

## Chi phí
465 request (gồm 6 retry) cho 113 tin; 288.718 prompt token, 43.620 completion token (khoảng 2.900 token mỗi tin). 24 call ảnh, 0 bị cắt ở `max_tokens=300`.

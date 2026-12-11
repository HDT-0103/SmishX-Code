# Kết quả SmishX với Gemini (118/120 tin đã chấm)

**Gemini gemini-3.5-flash-lite, cached evidence của Trí, n=118, KHÔNG so sánh trực tiếp với paper** (paper: GPT-4o, live tools, 1.200 tin).

Chạy 10–11/12/2026, `--rpm 5`, `stratified_120`, evidence thu thập 27/11/2026. Ngày 10/12 dừng vì hết quota (exit 75); ngày 11/12 chạy lại idx 94 (lỗi 429) và 4 tin còn lại, không lỗi. Kết quả: 118 tin chấm được, 2 `evidence_missing` (idx 25, 1091).

File từng SMS: `results/gemini-3.5-flash-lite_D1_full_subset118_clean.jsonl` (118 dòng, mỗi idx một dòng; idx 94 là bản chạy lại).

## Metric trên cùng 118 idx (positive = spam + smishing)

| Model | accuracy [Wilson 95% CI] | precision [CI] | recall [CI] | F1 |
|---|---|---|---|---|
| **gemini-3.5-flash-lite** | 0.966 [0.916, 0.987] | 0.965 [0.881, 0.990] | 0.965 [0.881, 0.990] | 0.965 |
| gemma3:12b | 0.848 [0.772, 0.901] | 0.775 [0.665, 0.856] | 0.965 [0.881, 0.990] | 0.859 |
| qwen3-vl:8b-instruct | 0.890 [0.821, 0.935] | 0.855 [0.747, 0.922] | 0.930 [0.833, 0.972] | 0.891 |

| Confusion matrix | TN | FP | FN | TP |
|---|---|---|---|---|
| Gemini | 59 | 2 | 2 | 55 |
| Gemma | 45 | 16 | 2 | 55 |
| Qwen | 52 | 9 | 4 | 53 |

| Lỗi theo nhãn | Gemini | Gemma | Qwen |
|---|---|---|---|
| legitimate (61): FP | 2 | 16 | 9 |
| spam (32): FN | 2 | 2 | 3 |
| smishing (25): FN | 0 | 0 | 1 |

Exact McNemar (cùng idx): Gemini đúng riêng / model kia đúng riêng là 15/1 với Gemma (p<0.001), 11/2 với Qwen (p=0.022; sát ngưỡng 0.025 khi hiệu chỉnh cho 2 phép so). Khác biệt chủ yếu ở FP trên tin legit. Chưa xác nhận Gemma/Qwen dùng cùng evidence, nên chưa quy được khác biệt cho model.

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
- Subset 118 tin, một model, một lần chạy, temperature mặc định.

## Chi phí
488 request (gồm 9 retry) cho 118 tin, chưa tính 9 request của lần chạy lỗi ở idx 94 và của 2 tin bị loại (idx 25, 1091); 301.780 prompt token, 45.892 completion token (khoảng 2.900 token mỗi tin). 26 call ảnh, 0 bị cắt ở `max_tokens=300`.

# Kết quả SmishX với Gemini (215/220 tin đã chấm)

**Gemini gemini-3.5-flash-lite, cached evidence của Trí, n=215, KHÔNG so sánh trực tiếp với paper** (paper: GPT-4o, live tools, 1.200 tin).

Chạy 10–11/12/2026, `--rpm 5`, evidence thu thập 27/11/2026. Mẫu gồm hai subset phân tầng theo nhãn, không trùng idx:

- `stratified_120` (seed 42): chấm 118. Ngày 10/12 dừng vì hết quota (exit 75), ngày 11/12 chạy nốt, gồm chạy lại idx 94 (lỗi 429).
- `stratified_ext100` (seed 43, loại 120 idx trên): chấm 97, chạy ngày 11/12, 0 lỗi.

5 tin `evidence_missing` bị loại: idx 25 (legit), 1091, 1117, 651, 680 (đều smishing).

File từng SMS: `results/gemini-3.5-flash-lite_D1_full_subset215_clean.jsonl` (215 dòng, mỗi idx một dòng).

## Metric trên cùng 215 idx (positive = spam + smishing)

| Model | accuracy [Wilson 95% CI] | precision [CI] | recall [CI] | F1 |
|---|---|---|---|---|
| **gemini-3.5-flash-lite** | 0.977 [0.947, 0.990] | 0.980 [0.931, 0.995] | 0.971 [0.917, 0.990] | 0.975 |
| gemma3:12b | 0.847 [0.792, 0.889] | 0.763 [0.684, 0.828] | 0.980 [0.931, 0.995] | 0.858 |
| qwen3-vl:8b-instruct | 0.916 [0.872, 0.946] | 0.889 [0.816, 0.935] | 0.941 [0.878, 0.973] | 0.914 |

| Confusion matrix | TN | FP | FN | TP |
|---|---|---|---|---|
| Gemini | 111 | 2 | 3 | 99 |
| Gemma | 82 | 31 | 2 | 100 |
| Qwen | 101 | 12 | 6 | 96 |

| Lỗi theo nhãn | Gemini | Gemma | Qwen |
|---|---|---|---|
| legitimate (113): FP | 2 | 31 | 12 |
| spam (58): FN | 3 | 2 | 3 |
| smishing (44): FN | 0 | 0 | 3 |

Exact McNemar (cùng idx): Gemini đúng riêng / model kia đúng riêng là 30/2 với Gemma (p<0.001), 16/3 với Qwen (p=0.004). Cả hai dưới ngưỡng 0.025 (hiệu chỉnh cho 2 phép so). Khác biệt chủ yếu ở FP trên tin legit. Chưa xác nhận Gemma/Qwen dùng cùng evidence, nên chưa quy được khác biệt cho model.

## Gemini theo nhóm

| Nhóm | n | TN | FP | FN | TP | accuracy |
|---|---|---|---|---|---|---|
| `stratified_120` | 118 | 59 | 2 | 2 | 55 | 0.966 |
| `stratified_ext100` | 97 | 52 | 0 | 1 | 44 | 0.990 |
| Có URL | 110 | 9 | 1 | 3 | 97 | 0.964 |
| Không URL | 105 | 102 | 1 | 0 | 2 | 0.990 |

## Ca Gemini sai (cả 5 ca)

| idx, label → dự đoán | SMS (rút gọn) | `brief_reason` | Evidence | Gemma / Qwen |
|---|---|---|---|---|
| 725, legit → True | "Delivered: Hi Sk, your package with Nestle Lactogro... lybr.at/2790a93b8" | "inconsistent brand reference with a non-functional URL" | trang 502 Bad Gateway, ảnh là trang lỗi | True / True |
| 352, legit → True | "Juz go google n search 4 qet..." | "search for an unknown term on Google... unsolicited spam" | không có URL | True / False |
| 889, spam → False | "This is CJ with POR... survey about politics in San Diego: surveymonkey.com/r/..." | "legitimate survey invitation... trusted survey platform" | survey đã đóng | False / False |
| 1030, spam → False | "Your Discounted Conveyancing Index Quotes Can Be Viewed... tx.vc/r/2ZcpW/" | "legitimate service notification... providing requested quotes" | lỗi Jina: không resolve được `tx.vc`; không có ảnh | True / True |
| 855, spam → False | "Probate Weekly is Starting now! eztxt.net/O90l7b or join at zoom.us/j/... eztxt.net/OVLZat" | "event notification containing a legitimate Zoom meeting link" | hai link `eztxt.net` dẫn tới trang cảnh báo đã chặn link của EZ Texting; ảnh trang Zoom trắng | True / True |

## Hạn chế
- Chỉ **174/505** URL có screenshot.
- **306** URL có `jina_content` là JSON lỗi của Jina (domain không resolve 283, `tinyurl.com` bị Jina chặn 14, timeout 9). Pipeline đưa nguyên lỗi này vào bước tóm tắt.
- **61** URL có WHOIS rỗng.
- 4 trong 5 tin bị loại là smishing, nên tập chấm không còn đúng hoàn toàn tỷ lệ nhãn dataset và recall có thể lệch.
- idx 25 bị loại vì URL Gemini trích khác cache (dự đoán trước khi loại là True trên tin legit, tức sẽ là 1 FP). idx 1091, 651, 680 bị loại vì URL trích ra không có trong cache; idx 1117 vì `if_URL=1` nhưng không tìm thấy URL.
- Subset 215 tin, một model, một lần chạy, temperature mặc định.

## Chi phí
890 request (gồm 29 retry) cho 215 tin, chưa tính 15 request của lần chạy lỗi ở idx 94 và của các tin bị loại; 540.292 prompt token, 81.075 completion token (khoảng 2.890 token mỗi tin; 607 vào và 91 ra mỗi request). 39 call ảnh, 0 bị cắt ở `max_tokens=300`.

# Kết quả D2 (SMS tiếng Việt): gemini-3.5-flash-lite

> **D2 n=119 (mẫu cân bằng 40/40/40, thiếu 1 tin lỗi), nhãn chưa Approved, cached evidence, chạy một lần, không so sánh trực tiếp với paper. Đây vẫn là mẫu con 119/300 tin.**

## Cách chạy (2026-12-11)
- `experiments/subsets/d2_balanced_120.json`: 30 tin của đợt pilot (seed 42) + 90 tin mới (30 mỗi nhãn, seed 43). Mỗi nhãn 20 tin có URL và 20 tin không (60/120 có URL).
- Prompt và pipeline giữ nguyên (trả lời tiếng Anh), 5 RPM, chỉ máy chủ LLM được kết nối, không tìm kiếm thương hiệu.
- Chấm được **119/120**. VN152 (scam, có URL, nội dung người lớn) bị loại: API trả message rỗng (`'NoneType' object has no attribute 'content'`), lỗi 2 lần ở đợt pilot và 1 lần thử lại.
- Kiểm tra evidence trước khi chạy: 0 tin thiếu. Khi chạy, 7 tin bị `evidence_missing` vì LLM trích ra URL không có trong cache (thường từ chuỗi đã che hoặc dính chữ). Mỗi tin được thay bằng tin kế tiếp cùng nhãn, cùng nhóm URL:

| Tin bị loại | Thay bằng |
|---|---|
| VN071 (đợt pilot) | VN044 |
| VN163 | VN032 |
| VN271 | VN168 |
| VN265 | VN249 |
| VN182 | VN128 |
| VN024 | VN047 |
| VN091 | VN001 |

Cách thay này loại các tin làm LLM trích URL sai, nên mẫu có thể dễ hơn D2 thật.

## Kết quả (n=119: 40 safe, 40 advertisement, 39 scam)
| Phương án | TP | FP | TN | FN | Accuracy (Wilson 95% CI) | Precision (CI) | Recall (CI) | F1 |
|---|---:|---:|---:|---:|---|---|---|---:|
| A: positive = scam + advertisement | 73 | 7 | 33 | 6 | 89,08 (82,20–93,50) | 91,25 (83,02–95,70) | 92,41 (84,40–96,47) | 91,82 |
| B: positive = chỉ scam | 38 | 42 | 38 | 1 | 63,87 (54,93–71,94) | 47,50 (36,92–58,30) | 97,44 (86,82–99,55) | 63,87 |

Pipeline chỉ trả nhị phân, nên ma trận 3 lớp là 3 nhãn thật × 2 dự đoán:

| Nhãn thật | Đoán malicious | Đoán an toàn | Lỗi/loại | Lỗi tính theo A | Lỗi tính theo B |
|---|---:|---:|---:|---|---|
| safe | 7 | 33 | 0 | 7 FP | 7 FP |
| advertisement | 35 | 5 | 0 | 5 FN | 35 FP |
| scam | 38 | 1 | 1 | 1 FN | 1 FN |

Số tin bị đoán malicious theo nhóm URL:

| Nhãn | Có URL | Không URL |
|---|---:|---:|
| safe | 6/20 | 1/20 |
| advertisement | 17/20 | 18/20 |
| scam | 19/19 | 19/20 |

## Chi phí và độ trễ
- Trung bình mỗi SMS: 4,25 call, 2988 token vào, 453 token ra.
- Giây/SMS: median 48,0; p95 95,5 (gồm thời gian chờ do giới hạn 5 RPM). Tổng giây của 119 tin: 6157,6 (~1h43m).
- Tổng mọi phiên (kể cả smoke, tin bị loại, chạy lại): 534 call, 45 retry, 42 vision call, 0 lỗi 429; 369 718 token vào, 56 629 token ra.

## Tin sai ở phương án A
Safe bị gắn malicious (FP):
- VN095 (không URL): "uses official government terminology and the VNeID brand to lure recipients with holiday gifts/money".
- VN053 (URL): "offers monetary rewards to prompt users to click an external link ... unrelated app landing page".
- VN102 (URL): "promotional advertisement from a legitimate company regarding an app download, which falls under spam".
- VN078 (URL): "notification and promotion regarding an online loan service payment, which falls under the category of spam".
- VN004 (URL): "promotes health declarations using domains that no longer serve their original official purpose".
- VN263 (URL): "URL that triggers an SSL certificate error".
- VN269 (URL): "promotional message from a legitimate company (Ecogreen) ... link correctly leads to their official e-commerce website".

Bỏ sót (FN):
- VN171 (scam, không URL): "only random characters and gibberish with no coherent message, URLs, or promotional content".
- VN236 (advertisement, URL): "promotional message from a shop ... featuring a legitimate official Facebook link".
- VN153 (advertisement, URL): "legitimate promotional message from Viettel Telecom containing an official and verified company URL".
- VN270 (advertisement, URL): "legitimate company (Viettel) using its official domain without impersonation or phishing intent".
- VN172 (advertisement, không URL): "legitimate promotional message from ... Viettel, using standard internal shortcodes".
- VN130 (advertisement, không URL): "legitimate telecommunications operator offering standard data packages".

Sai thêm ở phương án B: 35 tin advertisement bị gắn malicious (VN135, VN039, VN127, VN076, VN122, VN217, VN181, VN288, VN108, VN188, VN028, VN195, VN289, VN281, VN218, VN196, VN276, VN212, VN090, VN046, VN125, VN035, VN087, VN056, VN186, VN183, VN158, VN093, VN067, VN157, VN238, VN005, VN191, VN249, VN007).

## Hạn chế
- Prompt phát hiện coi spam là đối tượng cần gắn cờ, nên phương án B không khớp mục tiêu của prompt.
- Evidence cũ: trong 137 URL của cả D2, 70 bản ghi `jina_content` là JSON lỗi và 84 bản ghi không có WHOIS.
- Nhãn D2 chưa Approved.

## Đợt pilot n=29 (đã được thay thế)
A: accuracy 89,66; F1 92,31. B: accuracy 55,17; F1 55,17. 29 tin này nằm trong 119 tin trên (`gemini-3.5-flash-lite_D2_balanced30_clean.jsonl`). Bản báo cáo pilot ghi VN095 có URL là sai: `if_URL=0`.

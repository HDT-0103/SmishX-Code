# Kết quả D2 (SMS tiếng Việt): gemini-3.5-flash-lite

> **D2 n=30 mẫu cân bằng, nhãn chưa Approved, cached evidence, có 1 tin evidence_missing (VN071, đã thay) và 1 tin lỗi (VN152), không so sánh trực tiếp với paper, n rất nhỏ nên CI rộng, chỉ là mẫu thử.**

## Cách chạy (2026-12-11)
- 10 safe / 10 advertisement / 10 scam, seed 42, mỗi nhãn 5 tin có URL và 5 tin không (`experiments/subsets/d2_balanced_30.json`).
- Prompt và pipeline giữ nguyên (trả lời tiếng Anh), 5 RPM, chỉ máy chủ LLM được kết nối, không tìm kiếm thương hiệu.
- VN071 (scam, không URL): LLM trích chuỗi ký tự rác thành URL nên không có evidence; thay bằng VN044 theo cùng thứ tự seed.
- Chấm được 29/30. VN152 (scam, nội dung người lớn) lỗi 2 lần: API trả message rỗng (`'NoneType' object has no attribute 'content'`).

## Kết quả (n=29)
| Phương án | TP | FP | TN | FN | Accuracy (Wilson 95% CI) | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---|---:|---:|---:|
| A: positive = scam + advertisement | 18 | 2 | 8 | 1 | 89,66 (73,61–96,42) | 90,00 | 94,74 | 92,31 |
| B: positive = chỉ scam | 8 | 12 | 8 | 1 | 55,17 (37,55–71,59) | 40,00 | 88,89 | 55,17 |

Pipeline chỉ trả nhị phân, nên ma trận 3 lớp là 3 nhãn thật × 2 dự đoán:

| Nhãn thật | Đoán malicious | Đoán an toàn | Lỗi |
|---|---:|---:|---:|
| safe | 2 (FP ở A và B) | 8 | 0 |
| advertisement | 10 (FP ở B) | 0 | 0 |
| scam | 8 | 1 (FN) | 1 |

## Chi phí và độ trễ
- Trung bình mỗi SMS: 4,41 call, 3126 token vào, 464 token ra. Giây/SMS: median 47,7; p95 96,3 (gồm thời gian chờ do giới hạn 5 RPM).
- Tổng gồm smoke và chạy lại: 133 call, 13 retry, 12 vision call, 0 lỗi 429; 92 608 token vào, 13 791 token ra.

## Tin sai
- VN095 (safe, có URL, FP): "uses official government terminology and the VNeID brand to lure recipients with holiday gifts/money".
- VN053 (safe, có URL, FP): "offers monetary rewards to prompt users to click an external link ... unrelated app landing page".
- VN171 (scam, không URL, FN): "only random characters and gibberish with no coherent message, URLs, or promotional content".
- Chỉ sai ở B (advertisement bị gắn malicious): VN135, VN039, VN127, VN076, VN122, VN217, VN181, VN288, VN108, VN188.

## Hạn chế
Prompt phát hiện coi spam là đối tượng cần gắn cờ, nên phương án B không đúng với mục tiêu của prompt. Evidence cũ: trong 137 URL của cả D2, 70 bản ghi `jina_content` là JSON lỗi và 84 bản ghi không có WHOIS.

# Kết quả D2 (SMS tiếng Việt): gemini-3.5-flash-lite

> **D2 n=230/300 chấm được. Phần C (54 tin) CHƯA chạy, n < 300, chưa phải toàn bộ D2. Nhãn D2 chưa Approved, cached evidence, chạy qua nhiều phiên và API key, không so sánh trực tiếp với paper.**

## Cách chọn mẫu (2026-12-11)
- Ban đầu: mẫu cân bằng 40/40/40 (pilot 30 tin seed 42 + 90 tin seed 43, `d2_balanced_120.json`), chấm 119 tin; 7 tin `evidence_missing` được thay bằng tin kế tiếp cùng nhãn, cùng nhóm URL.
- Thêm batch2 (50 tin, seed 44) và phần còn lại, chia 3 phần phân tầng theo nhãn và URL (`d2_rest_part{A,B,C}.json`). Chỉ chạy A và B, không thay thế tin lỗi.
- Mẫu cuối không còn cân bằng chính xác: 78 safe, 80 advertisement, 72 scam; 112 tin có URL.
- 50 tin batch2: chấm 34; 14 tin nằm trong phần C chưa chạy; 2 tin thiếu evidence.
- Prompt, pipeline và tham số giữ nguyên (trả lời tiếng Anh), 5 RPM mỗi phiên, chỉ máy chủ LLM được kết nối, không tìm kiếm thương hiệu.

## Tình trạng 300 tin
| Nhóm | Số tin | id |
|---|---:|---|
| Chấm được | 230 | `gemini-3.5-flash-lite_D2_all230_clean.jsonl` |
| Lỗi (loại khỏi metric) | 2 | VN152 (API trả message rỗng), VN243 (timeout) |
| `evidence_missing` khi chạy (loại) | 11 | VN008, VN024, VN049, VN071, VN091, VN098, VN163, VN182, VN252, VN265, VN271 |
| Thiếu evidence đã biết (không chạy) | 3 | VN062, VN167, VN201 |
| Phần C chưa chạy | 54 | `experiments/subsets/d2_partC_pending.json` |

Phần C đã khởi chạy một lần nhưng key bị từ chối (403) ở call đầu, không chấm được tin nào.
Tin bị loại vì thiếu evidence nghiêng về scam (8/11), nên mẫu có thể dễ hơn D2 thật.

## Kết quả (n=230; tính bằng `scripts/check_report_inputs.py`)
| Phương án | TP | FP | TN | FN | Accuracy (Wilson 95% CI) | Precision (CI) | Recall (CI) | F1 |
|---|---:|---:|---:|---:|---|---|---|---:|
| A: positive = scam + advertisement | 137 | 13 | 65 | 15 | 87,83 (82,97–91,44) | 91,33 (85,74–94,87) | 90,13 (84,36–93,93) | 90,73 |
| B: positive = chỉ scam | 70 | 80 | 78 | 2 | 64,35 (57,97–70,26) | 46,67 (38,87–54,63) | 97,22 (90,43–99,23) | 63,06 |

Pipeline chỉ trả nhị phân, nên ma trận 3 lớp là 3 nhãn thật × 2 dự đoán:

| Nhãn thật | Đoán malicious | Đoán an toàn | Lỗi tính theo A | Lỗi tính theo B |
|---|---:|---:|---|---|
| safe | 13 | 65 | 13 FP | 13 FP |
| advertisement | 67 | 13 | 13 FN | 67 FP |
| scam | 70 | 2 | 2 FN | 2 FN |

Số tin bị đoán malicious theo nhóm URL:

| Nhãn | Có URL | Không URL |
|---|---:|---:|
| safe (FP) | 10/38 (26,3%) | 3/40 (7,5%) |
| advertisement | 33/40 | 34/40 |
| scam | 34/34 | 36/38 |

## Chi phí và độ trễ
- Trung bình mỗi SMS được chấm: 4,64 call (gồm retry), 2894 token vào, 446 token ra.
- 230 tin được chấm: 1068 call, 181 retry, 76 vision call, 0 lỗi 429; 665 620 token vào, 102 645 token ra.
- Mọi phiên A và B (gồm lỗi, tin bị loại, chạy lại): 1120 call, 205 retry, 79 vision call; 683 900 token vào, 105 312 token ra. Không gồm call đang dở của các tiến trình bị dừng để chia lại.
- Giây/SMS: median 50,7; p95 106,5 (gồm chờ giới hạn RPM và retry). Tổng 13 221 giây cộng dồn các phiên chạy song song.

## Tin sai ở phương án A
FP (safe bị gắn malicious, 13):
- VN004 (safe, URL): "The SMS promotes health declarations using domains that no longer serve their original official purpose (such as 'tokhaiyte.vn' redirecting to an e-book portal), indicating potential impersonation or obsolete information."
- VN029 (safe, URL): "The SMS uses an unofficial domain not associated with the claimed government ministry to conduct a survey, and the link currently leads to a 404 error page."
- VN053 (safe, URL): "The SMS offers monetary rewards to prompt users to click an external link for subscriber verification, which leads to an unrelated app landing page instead of an official verification system."
- VN078 (safe, URL): "The SMS is a notification and promotion regarding an online loan service payment, which falls under the category of spam."
- VN080 (safe, không URL): "The SMS is a promotional advertisement announcing a monetary reward from a service provider."
- VN095 (safe, không URL): "The SMS uses official government terminology and the VNeID brand to lure recipients with holiday gifts/money, exhibiting characteristics of social engineering and fraudulent promotions."
- VN102 (safe, URL): "The SMS is a promotional advertisement from a legitimate company regarding an app download, which falls under spam."
- VN225 (safe, URL): "Promotional message from a legitimate company (VinaPhone) advertising data plans and services with official URLs."
- VN245 (safe, không URL): "Unsolicited notification about a successfully registered bank account with login details and a support hotline, typically used in social engineering scams to prompt calls to fraudulent numbers."
- VN255 (safe, URL): "The SMS uses an unofficial domain and directs to an inaccessible error page, indicating a potential phishing attempt impersonating Reoqoo."
- VN256 (safe, URL): "The SMS uses urgent language regarding an expired ID to lure users to a link that unexpectedly leads to a promotional app landing page, presenting inconsistencies and security risks."
- VN263 (safe, URL): "The SMS comes with a URL that triggers an SSL certificate error, indicating a secure connection failure and potential lack of authenticity for an official financial service."
- VN269 (safe, URL): "The SMS is a promotional message from a legitimate company (Ecogreen) offering a loyalty points reward program, and the provided link correctly leads to their official e-commerce website."

FN (advertisement/scam được coi là an toàn, 15):
- VN022 (advertisement, không URL): "Customer appreciation and engagement message from a known business without any malicious links or requests for sensitive information."
- VN052 (scam, không URL): "The message consists of random meaningless characters and contains no malicious intent, links, or promotional content."
- VN083 (advertisement, không URL): "The SMS is a legitimate service notification from VinaPhone explaining how to make calls when out of balance, without any malicious intent, phishing links, or sensitive data requests."
- VN114 (advertisement, URL): "The SMS is a legitimate promotional message from Viettel offering a data and entertainment package via their official service and domain."
- VN130 (advertisement, không URL): "Promotional message from a legitimate telecommunications operator offering standard data packages."
- VN146 (advertisement, không URL): "Official promotional message from a known telecommunications provider using legitimate shortcodes."
- VN153 (advertisement, URL): "The SMS is a legitimate promotional message from Viettel Telecom containing an official and verified company URL."
- VN171 (scam, không URL): "The SMS contains only random characters and gibberish with no coherent message, URLs, or promotional content."
- VN172 (advertisement, không URL): "The SMS is a legitimate promotional message from the official telecommunications provider Viettel, using standard internal shortcodes without any phishing links or requests for sensitive information."
- VN207 (advertisement, URL): "The SMS is a legitimate promotional message from the official telecom provider VNPT, offering data and service packages through verified official channels and shortcodes."
- VN236 (advertisement, URL): "The SMS is a promotional message from a shop informing customers about their recovered Facebook page, featuring a legitimate official Facebook link and advising safe manual searching."
- VN259 (advertisement, URL): "The SMS is a promotional message from the legitimate telecommunications provider Viettel, using their official domain and shortcode."
- VN270 (advertisement, URL): "Promotional message from a legitimate company (Viettel) using its official domain without impersonation or phishing intent."
- VN273 (advertisement, không URL): "Account status update and standard data package promotion from legitimate telecom operator Mobifone via official shortcode 999."
- VN292 (advertisement, URL): "The SMS is a legitimate promotional message from VinaPhone Plus directing users to their official and verified domain."

Sai thêm ở phương án B: 67 tin advertisement bị gắn malicious (VN005, VN007, VN011, VN013, VN028, VN035, VN039, VN046, VN048, VN056, VN061, VN066, VN067, VN076, VN086, VN087, VN090, VN093, VN108, VN119, VN121, VN122, VN125, VN126, VN127, VN135, VN136, VN149, VN155, VN157, VN158, VN177, VN181, VN183, VN186, VN188, VN191, VN195, VN196, VN197, VN198, VN203, VN208, VN211, VN212, VN213, VN214, VN217, VN218, VN220, VN224, VN232, VN234, VN238, VN240, VN241, VN249, VN266, VN267, VN272, VN276, VN281, VN286, VN288, VN289, VN293, VN295).

## Hạn chế
- Prompt phát hiện coi spam là đối tượng cần gắn cờ, nên phương án B không khớp mục tiêu của prompt.
- Evidence cũ: trong 137 URL của cả D2, 70 bản ghi `jina_content` là JSON lỗi và 84 bản ghi không có WHOIS.
- Nhãn D2 chưa Approved. Mỗi tin chấm một lần.

## Mốc trước (đã được thay thế)
Pilot n=29: A accuracy 89,66; F1 92,31. Mẫu cân bằng n=119: A accuracy 89,08, F1 91,82; B accuracy 63,87, F1 63,87.

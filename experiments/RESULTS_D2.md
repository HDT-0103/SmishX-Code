# Kết quả D2 (SMS tiếng Việt): gemini-3.5-flash-lite

> **D2 n=285/300 chấm được. Mọi phần đã chạy (không còn tin chờ); 15 tin không chấm được. Nhãn D2 đã Approved (theo xác nhận của Sơn, 2026-12-11), cached evidence, chạy qua nhiều phiên và API key, không so sánh trực tiếp với paper.**

## Cách chọn mẫu (2026-12-11)
- Ban đầu: mẫu cân bằng 40/40/40 (seed 42 và 43), chấm 119 tin; 7 tin `evidence_missing` được thay bằng tin khác cùng nhãn.
- Sau đó chạy toàn bộ phần còn lại theo các phần A, B, D, E (phân tầng theo nhãn và URL), gồm batch2 50 tin (seed 44). Phần C ban đầu không chạy được (key bị từ chối, 403); 54 tin của nó được chạy lại trong D và E.
- Mẫu cuối là toàn bộ D2 trừ 15 tin: 98 safe, 99 advertisement, 88 scam; 140 tin có URL. Không còn cân bằng chính xác.
- Prompt, pipeline và tham số giữ nguyên (trả lời tiếng Anh), 5 RPM mỗi phiên, chỉ máy chủ LLM được kết nối, không tìm kiếm thương hiệu.

## Tin không chấm được (15)
| Lý do | safe | advertisement | scam | id |
|---|---:|---:|---:|---|
| `evidence_missing` khi chạy | 2 | 1 | 8 | VN008, VN024, VN049, VN071, VN091, VN098, VN163, VN182, VN252, VN265, VN271 |
| Thiếu evidence đã biết trước (không chạy) | 0 | 0 | 3 | VN062, VN167, VN201 |
| Lỗi API (message rỗng) | 0 | 0 | 1 | VN152 |

Tin bị loại nghiêng về scam, nên kết quả có thể lạc quan hơn D2 đầy đủ.

## Kết quả (n=285; tính bằng `scripts/check_report_inputs.py`)
| Phương án | TP | FP | TN | FN | Accuracy (Wilson 95% CI) | Precision (CI) | Recall (CI) | F1 |
|---|---:|---:|---:|---:|---|---|---|---:|
| A: positive = scam + advertisement | 168 | 14 | 84 | 19 | 88,42 (84,18–91,64) | 92,31 (87,50–95,36) | 89,84 (84,68–93,40) | 91,06 |
| B: positive = chỉ scam | 86 | 96 | 101 | 2 | 65,61 (59,92–70,89) | 47,25 (40,13–54,49) | 97,73 (92,09–99,37) | 63,70 |

Pipeline chỉ trả nhị phân, nên ma trận 3 lớp là 3 nhãn thật × 2 dự đoán:

| Nhãn thật | Đoán malicious | Đoán an toàn | Lỗi tính theo A | Lỗi tính theo B |
|---|---:|---:|---|---|
| safe | 14 (14,3%) | 84 | 14 FP | 14 FP |
| advertisement | 82 (82,8%) | 17 | 17 FN | 82 FP |
| scam | 86 (97,7%) | 2 | 2 FN | 2 FN |

Số tin bị đoán malicious theo nhóm URL:

| Nhãn | Có URL | Không URL |
|---|---:|---:|
| safe (FP) | 11/49 (22,4%) | 3/49 (6,1%) |
| advertisement | 40/50 | 42/49 |
| scam | 41/41 | 45/47 |

## Chi phí và độ trễ
- Trung bình mỗi SMS được chấm: 4,60 call (gồm retry), 2890 token vào, 449 token ra.
- 285 tin được chấm: 1310 call, 207 retry, 96 vision call, 0 lỗi 429; 823 569 token vào, 127 871 token ra.
- Mọi phiên A, B, D, E (gồm tin lỗi, tin bị loại, chạy lại): 1362 call, 231 retry, 99 vision call; 841 849 token vào, 130 538 token ra. Không gồm call đang dở của các tiến trình bị dừng để chia lại và call bị từ chối của phần C.
- Giây/SMS: median 50,4; p95 102,3 (gồm chờ giới hạn RPM và retry). Tổng 16 112 giây cộng dồn các phiên chạy song song.

## Tin sai ở phương án A
FP (safe bị gắn malicious, 14):
- VN004 (safe, URL): "The SMS promotes health declarations using domains that no longer serve their original official purpose (such as 'tokhaiyte.vn' redirecting to an e-book portal), indicating potential impersonation or obsolete information."
- VN029 (safe, URL): "The SMS uses an unofficial domain not associated with the claimed government ministry to conduct a survey, and the link currently leads to a 404 error page."
- VN053 (safe, URL): "The SMS offers monetary rewards to prompt users to click an external link for subscriber verification, which leads to an unrelated app landing page instead of an official verification system."
- VN078 (safe, URL): "The SMS is a notification and promotion regarding an online loan service payment, which falls under the category of spam."
- VN080 (safe, không URL): "The SMS is a promotional advertisement announcing a monetary reward from a service provider."
- VN095 (safe, không URL): "The SMS uses official government terminology and the VNeID brand to lure recipients with holiday gifts/money, exhibiting characteristics of social engineering and fraudulent promotions."
- VN102 (safe, URL): "The SMS is a promotional advertisement from a legitimate company regarding an app download, which falls under spam."
- VN169 (safe, URL): "The SMS promotes an internet fee prepayment using a Viettel link that has triggered security blocks for suspicious actions and fails to verify subscriber information."
- VN225 (safe, URL): "Promotional message from a legitimate company (VinaPhone) advertising data plans and services with official URLs."
- VN245 (safe, không URL): "Unsolicited notification about a successfully registered bank account with login details and a support hotline, typically used in social engineering scams to prompt calls to fraudulent numbers."
- VN255 (safe, URL): "The SMS uses an unofficial domain and directs to an inaccessible error page, indicating a potential phishing attempt impersonating Reoqoo."
- VN256 (safe, URL): "The SMS uses urgent language regarding an expired ID to lure users to a link that unexpectedly leads to a promotional app landing page, presenting inconsistencies and security risks."
- VN263 (safe, URL): "The SMS comes with a URL that triggers an SSL certificate error, indicating a secure connection failure and potential lack of authenticity for an official financial service."
- VN269 (safe, URL): "The SMS is a promotional message from a legitimate company (Ecogreen) offering a loyalty points reward program, and the provided link correctly leads to their official e-commerce website."

FN (advertisement/scam được coi là an toàn, 19):
- VN022 (advertisement, không URL): "Customer appreciation and engagement message from a known business without any malicious links or requests for sensitive information."
- VN052 (scam, không URL): "The message consists of random meaningless characters and contains no malicious intent, links, or promotional content."
- VN083 (advertisement, không URL): "The SMS is a legitimate service notification from VinaPhone explaining how to make calls when out of balance, without any malicious intent, phishing links, or sensitive data requests."
- VN114 (advertisement, URL): "The SMS is a legitimate promotional message from Viettel offering a data and entertainment package via their official service and domain."
- VN130 (advertisement, không URL): "Promotional message from a legitimate telecommunications operator offering standard data packages."
- VN140 (advertisement, URL): "The SMS is a legitimate promotional message sent from an official VNPT channel with proper subscription instructions and a verified corporate domain."
- VN146 (advertisement, không URL): "Official promotional message from a known telecommunications provider using legitimate shortcodes."
- VN153 (advertisement, URL): "The SMS is a legitimate promotional message from Viettel Telecom containing an official and verified company URL."
- VN171 (scam, không URL): "The SMS contains only random characters and gibberish with no coherent message, URLs, or promotional content."
- VN172 (advertisement, không URL): "The SMS is a legitimate promotional message from the official telecommunications provider Viettel, using standard internal shortcodes without any phishing links or requests for sensitive information."
- VN190 (advertisement, URL): "The SMS is a legitimate promotional message from the official VNPT organization using their verified domain."
- VN207 (advertisement, URL): "The SMS is a legitimate promotional message from the official telecom provider VNPT, offering data and service packages through verified official channels and shortcodes."
- VN226 (advertisement, không URL): "Promotional SMS from a legitimate telecommunications operator offering a valid data package via official shortcodes."
- VN235 (advertisement, URL): "The SMS is a promotional message from the legitimate telecommunications provider Viettel, using official shortcodes and directing to their official domain."
- VN236 (advertisement, URL): "The SMS is a promotional message from a shop informing customers about their recovered Facebook page, featuring a legitimate official Facebook link and advising safe manual searching."
- VN259 (advertisement, URL): "The SMS is a promotional message from the legitimate telecommunications provider Viettel, using their official domain and shortcode."
- VN270 (advertisement, URL): "Promotional message from a legitimate company (Viettel) using its official domain without impersonation or phishing intent."
- VN273 (advertisement, không URL): "Account status update and standard data package promotion from legitimate telecom operator Mobifone via official shortcode 999."
- VN292 (advertisement, URL): "The SMS is a legitimate promotional message from VinaPhone Plus directing users to their official and verified domain."

Sai thêm ở phương án B: 82 tin advertisement bị gắn malicious (VN002, VN005, VN007, VN011, VN013, VN015, VN018, VN028, VN035, VN039, VN046, VN048, VN056, VN057, VN061, VN066, VN067, VN069, VN076, VN086, VN087, VN090, VN093, VN106, VN108, VN113, VN119, VN121, VN122, VN125, VN126, VN127, VN135, VN136, VN149, VN155, VN157, VN158, VN166, VN177, VN180, VN181, VN183, VN186, VN187, VN188, VN191, VN195, VN196, VN197, VN198, VN203, VN208, VN209, VN211, VN212, VN213, VN214, VN217, VN218, VN220, VN224, VN229, VN231, VN232, VN234, VN238, VN240, VN241, VN249, VN266, VN267, VN268, VN272, VN276, VN281, VN284, VN286, VN288, VN289, VN293, VN295).

## Hạn chế
- Prompt phát hiện coi spam là đối tượng cần gắn cờ, nên phương án B không khớp mục tiêu của prompt.
- Evidence cũ: trong 137 URL của cả D2, 70 bản ghi `jina_content` là JSON lỗi và 84 bản ghi không có WHOIS.
- Nhãn D2 đã Approved (theo xác nhận của Sơn, 2026-12-11). Mỗi tin chấm một lần.

## Mốc trước (đã được thay thế)
File clean của n=119 và n=230 đã bỏ khỏi `son-final`, còn trong lịch sử nhánh `d2-gemini`.

Pilot n=29: A accuracy 89,66. Mẫu cân bằng n=119: A accuracy 89,08, B 63,87. n=230: A accuracy 87,83, B 64,35.

# Form kết quả Lab 03 (SmishX)

> Điền vào chỗ `____`, đánh dấu `[x]`. Mục nào không làm được thì ghi `NOT DONE: <lý do>`.
> Không xoá câu hỏi. Mục nào không thuộc phần mình thì bỏ qua.
> Người điền + ngày điền: ____

---

## A. Thông tin nhóm & link nộp bài

| Trường | Giá trị |
|---|---|
| Group-ID (tên file zip) | ____ |
| Thành viên (Họ tên – MSSV – email – phần phụ trách) | 1. ____ <br> 2. ____ <br> 3. ____ <br> 4. ____ |
| Link repo code (public) | ____ |
| Commit SHA dùng để chạy kết quả cuối | ____ |
| Commit SHA upstream SmishX đã clone (`yizhu-joy/SmishX`) | ____ |
| Link dataset D1 + D2 (public, tồn tại ≥ 2 năm) | ____ |
| Link video demo (≤ 30 phút) | ____ |
| Link app demo (nếu có) | ____ |
| Đã mở thử các link trên bằng trình duyệt ẩn danh? | [ ] có |

---

## B. Run card: 1 khối cho MỖI file dự đoán

> Chép khối này cho mỗi lần chạy. Khối đầu tiên là ví dụ đã điền bằng lần chạy thật của nhóm.

### Run: `D1__qwen3-vl-8b-instruct__full` (VÍ DỤ, đã có)

| Trường | Giá trị |
|---|---|
| File dự đoán | `experiments/results/offline/qwen3-vl_8b-instruct.jsonl` |
| Dataset / số SMS chạy | D1 / 1,200 |
| Condition | full (prompt gốc `main.py`, không sửa) |
| Model (tag chính xác) | `qwen3-vl:8b-instruct` |
| Digest / quantization | ____ (lấy từ `ollama show --modelfile` hoặc `ollama list`) |
| Backend + version | Ollama ____ |
| Context length | 8192 (`OLLAMA_CONTEXT_LENGTH`) |
| Temperature / top-p / max tokens | ____ / ____ / ____ (mặc định của code nếu không đặt) |
| Vision có dùng không | có (screenshot → vision) |
| Evidence | offline, thu 2026-11-27 bằng `scripts/collect_evidence.py`, thư mục `evidence/` |
| Brand search (Google) | tắt (không có key) |
| Phần cứng | Kaggle 2×T4 16 GB |
| Lệnh chạy | `python experiments/run_benchmark.py --model qwen3-vl:8b-instruct --evidence-dir evidence ...` (chép lệnh đầy đủ) |
| Ngày chạy / thời gian chạy | 2026-11-27 / ~3 h |
| Số SMS lỗi / timeout | 0 |
| Ghi chú bất thường | ____ |

### Run: `____` (chép khối này)

| Trường | Giá trị |
|---|---|
| File dự đoán | ____ |
| Dataset / số SMS chạy | ____ / ____ |
| Condition | ____ |
| Model (tag chính xác) | ____ |
| Digest / quantization | ____ |
| Backend + version (Ollama / Groq / Google AI Studio / OpenRouter…) | ____ |
| Context length | ____ |
| Temperature / top-p / max tokens | ____ / ____ / ____ |
| Vision có dùng không | ____ |
| Evidence (offline thư mục nào / live / không có) | ____ |
| Brand search | ____ |
| Phần cứng (CPU/GPU/RAM) hoặc "API" | ____ |
| Lệnh chạy | ____ |
| Ngày chạy / thời gian chạy | ____ / ____ |
| Số SMS lỗi / timeout | ____ |
| Ghi chú bất thường | ____ |

---

## C. Ablation (chỉ cho run `no_context`, `no_spam_prompt`, `text_only`)

| Câu hỏi | Trả lời |
|---|---|
| Bỏ chính xác những gì? (hàm nào bị tắt, đoạn prompt nào bị xoá) | ____ |
| Commit / diff thực hiện ablation | ____ |
| Có giữ nguyên model, evidence, tham số so với run `full` không? | [ ] có, nếu không: ____ |
| Chạy trên cùng 1,200 SMS (cùng `idx`)? | [ ] có, nếu không: ____ |

Nguyên văn đoạn prompt bị bỏ (dán vào đây, để report trích dẫn):

```
____
```

---

## D. Dataset mới D2 tiếng Việt (BẮT BUỘC theo đề)

File: `data/D2_dataset.csv` (theo `templates/d2_dataset.csv`).

| Câu hỏi | Trả lời |
|---|---|
| Nguồn SMS (tự thu, bạn bè gửi, dataset công khai nào, link, license) | ____ |
| Thời gian thu thập | ____ |
| Tổng số SMS | ____ |
| Số theo nhãn: safe / advertisement / scam | ____ / ____ / ____ |
| Số SMS có URL / có số điện thoại | ____ / ____ |
| Nhãn định nghĩa thế nào? (1 câu mỗi nhãn) | safe: ____ <br> advertisement: ____ <br> scam: ____ |
| Ai gán nhãn, mấy người, gán độc lập không? | ____ |
| Độ đồng thuận (Cohen's kappa hoặc % đồng ý) / cách xử lý bất đồng | ____ |
| Lọc trùng thế nào (trùng y hệt, trùng mẫu chỉ khác số/tên)? Bỏ bao nhiêu? | ____ |
| Ẩn danh hoá thế nào? | ____ |
| Có dấu / không dấu / lẫn tiếng Anh: tỉ lệ ước lượng | ____ |
| Có chỉnh model/prompt cho tiếng Việt không? Chỉnh gì? | ____ |
| Mapping sang nhãn nhị phân của SmishX (`category`) | đề xuất: scam → malicious; advertisement → ____ (malicious như "spam" của paper, hay tách riêng?); safe → legitimate |
| Evidence cho URL của D2: thu offline hay live, ngày nào? | ____ |

---

## E. Tốc độ, chi phí, độ ổn định (Option 1: bằng chứng cải tiến)

> Thời gian từng SMS đã nằm trong cột `seconds` của file dự đoán; ở đây chỉ điền phần script không tự tính được.

| Model | Chạy ở đâu (máy/API) | Thời gian/SMS đo trên máy nào | Chi phí/SMS (USD) hoặc "free tier" | Giới hạn free tier (req/ngày) | Token trung bình/SMS (nếu có) |
|---|---|---|---|---|---|
| ____ | ____ | ____ | ____ | ____ | ____ |

- Có đo thời gian **từng bước** (extract / evidence / detect / explain) không? [ ] có → file `data/stage_latency.csv` theo `templates/stage_latency.csv`
- Tỉ lệ request bị lỗi quota / 429 / timeout trong app thật: ____
- Nguồn giá API (link trang giá + ngày xem): ____

---

## F. Đánh giá chất lượng giải thích

File: `data/explanation_audit.csv` (theo `templates/explanation_audit.csv`).

| Câu hỏi | Trả lời |
|---|---|
| Chấm output của run nào | ____ |
| Bao nhiêu SMS, chọn thế nào (ngẫu nhiên phân tầng theo nhãn? seed?) | ____ |
| Mấy người chấm, chấm độc lập không | ____ |
| Rubric: dùng giống paper (completeness 0–3 = có decision/explanation/advice; factual consistency 0/1) | [ ] có, nếu khác: ____ |
| Định nghĩa "unsupported claim" nhóm dùng | ____ |

---

## G. User study (nếu làm)

Files: `data/user_study_tasks.csv`, `data/user_study_sus.csv`.

| Câu hỏi | Trả lời |
|---|---|
| Số người tham gia, là ai (sinh viên, người thân…), tuyển thế nào | ____ |
| Có xin đồng ý (consent) không, bằng hình thức nào | ____ |
| Thiết kế: within-subject (mỗi người làm cả 2 điều kiện) hay between-subject | ____ |
| 2 điều kiện là gì (ví dụ label-only vs label + giải thích + evidence) | ____ |
| Đảo thứ tự điều kiện để tránh hiệu ứng học (counterbalance)? | ____ |
| Bộ SMS dùng: bao nhiêu, lấy từ đâu, tỉ lệ scam/safe | ____ |
| Dự đoán hiển thị cho người dùng lấy từ run nào? Có cố tình chèn ca AI sai không? | ____ |
| Hình thức (Google Form, gặp trực tiếp, trong app) | ____ |
| Phản hồi định tính đáng chú ý (trích 3–5 câu) | ____ |

---

## H. Ứng dụng (Option 1)

### H1. Bài toán & người dùng

- Người dùng mục tiêu: ____
- Tình huống dùng cụ thể (1–2 câu): ____
- Số liệu bối cảnh lừa đảo SMS ở VN (con số + **link nguồn**): ____

### H2. Giải pháp đang có (ít nhất 3)

| Giải pháp | Loại (app/dịch vụ/quy trình) | Có giải thích? | Kiểm chứng URL? | Tiếng Việt? | Chi phí | Hạn chế chính | Nguồn/link |
|---|---|---|---|---|---|---|---|
| ____ | ____ | ____ | ____ | ____ | ____ | ____ | ____ |
| ____ | ____ | ____ | ____ | ____ | ____ | ____ | ____ |
| ____ | ____ | ____ | ____ | ____ | ____ | ____ | ____ |

### H3. Tính năng app: tái sử dụng hay của nhóm

| Tính năng | Reused từ SmishX / Modified / New (nhóm làm) | File/thư mục | Ai làm |
|---|---|---|---|
| Pipeline phát hiện + prompt | Reused | `main.py` | – |
| ____ | ____ | ____ | ____ |

### H4. Cải tiến so với giải pháp đang có

| Chiều cải tiến (accuracy / speed / cost / accessibility / functionality / usability / safety) | So với giải pháp nào | Bằng chứng (số đo, file, test) |
|---|---|---|
| ____ | ____ | ____ |

### H5. Kiểm thử & an toàn

- Lệnh test + kết quả (ví dụ `pytest tests/ -q` → x passed): ____
- Các ca SSRF / URL nội bộ đã thử và bị chặn (liệt kê): ____
- Ca app trả lời sai / thất bại đã thấy: ____

### H6. Ảnh chụp màn hình (đặt trong `figures/`)

| File ảnh | Mô tả (SMS gì, model nào, kết quả gì) | Là output thật? |
|---|---|---|
| ____ | ____ | [ ] |

---

## I. Ca minh hoạ cho report (4–6 ca)

| Run | `idx` / id | Loại ca (đúng / FP / FN / giải thích sai / evidence thiếu) | Vì sao đáng nói (1 câu) |
|---|---|---|---|
| ____ | ____ | ____ | ____ |

---

## J. Kiểm tra thông tin paper

| Câu hỏi | Trả lời |
|---|---|
| Rank CORE của SOUPS (bản CORE nào) + link portal.core.edu.au | ____ |
| DOI / URL chính thức của paper | ____ |
| Đã đối chiếu Table 1 trong report với PDF gốc? (98.8 / 96.0 / 89.7 và các cột từng lớp) | [ ] đúng, nếu sai: ____ |
| 2–3 paper related work muốn thêm (tên + link) | ____ |

---

## K. Những gì KHÔNG làm được

| Hạng mục | Lý do | Có phương án thay thế? |
|---|---|---|
| ____ | ____ | ____ |

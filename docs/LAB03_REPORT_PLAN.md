# Kế hoạch hoàn thiện report Lab 03 (mục tiêu: điểm xuất sắc)

> File này là "nguồn sự thật" để viết lại report khi có số liệu. Khi bắt đầu, Claude đọc file này,
> làm theo **Mục 8 – Quy trình khi có số liệu**, và cập nhật cột Trạng thái ở Mục 2.
> Viết ngày 2026-12-11. Report hiện tại: repo `https://github.com/NartHnad/lab03-smishx-report`
> (IEEEtran, 2 commit, lần cuối 2026-11-25, vẫn là template).

---

## 0. Bối cảnh nhanh

| Thứ | Ở đâu |
|---|---|
| Đề bài | `~/Downloads/Lab 03 - Deep learning Research.pdf` (7 trang) |
| Report LaTeX | repo `NartHnad/lab03-smishx-report` → `main.tex`, `sections/00..07_*.tex`, `references.bib`, `figures/pipeline.tex` |
| Code reproduce | repo này (SmishX-Paper): `main.py` (class `SMSPhishingDetector`), `config.py`, `crawler.js` |
| Chạy benchmark | `experiments/run_benchmark.py` (`--model --evidence-dir --no-screenshot --no-brand-search --start --limit --num-shards`) |
| Tính metric | `experiments/evaluate.py` → `experiments/benchmark_summary.json` |
| Kết quả D1 đã có | `experiments/results/offline/{gemma3_12b,qwen3-vl_8b-instruct}.jsonl`, `combined_results.jsonl`, `experimental_results.html` |
| Evidence offline | `evidence/` (505 URL: 158 resolved, 503 Jina, 444 WHOIS, 174 screenshot; thu ngày 2026-11-27 bằng `scripts/collect_evidence.py`) |
| Ứng dụng (Option 1) | `worker/` (FastAPI, `api_v1.py`, `jobs.py`, `netguard.py` SSRF guard, `crawler_safe.js` sandbox, `models.yaml`), `deploy/`, frontend của Sơn (Vite SPA, viguard-intelligence.onrender.com) |
| Ca minh hoạ thật | `recorded_runs/`, `recorded_runs_gemini-3.5-flash/` (SMS tổng hợp, đã review) |
| Tài liệu sẵn | `docs/methodology.md`, `docs/paper-summary.md`, `docs/architecture.md`, `docs/api-contract.md`, `docs/reproduction-plan.md` |

**Số liệu D1 đã đo (1,200/1,200 SMS, 0 lỗi, Kaggle 2×T4, Ollama, ctx 8192, evidence offline):**

| Model | Acc | P | R | F1 | TP | FP | TN | FN |
|---|---|---|---|---|---|---|---|---|
| qwen3-vl:8b-instruct | 90.75 | 89.38 | 91.70 | 90.52 | 530 | 63 | 559 | 48 |
| gemma3:12b | 83.75 | 75.50 | 98.10 | 85.33 | 567 | 184 | 438 | 11 |
| GPT-4o (paper) | 98.8 | – | – | – | – | – | – | – |

Positive = phishing ∪ spam ("malicious"), giống Table 1 của paper.

**Sai khác so với paper (phải ghi rõ trong report, mục "Deviations"):** đổi GPT-4o → model mở;
evidence thu offline 1 lần (2026-11-27) thay vì live lúc paper chạy; brand search (Google CSE) **tắt**
vì không có key; Jina dùng không key; screenshot chỉ có 174/505 URL; nhiều URL năm 2023 đã chết
→ evidence khác paper. Prompt `main.py` **giữ nguyên**.

---

## 1. Yêu cầu của đề → điểm số

Rubric: **Research Paper Understanding 40** · **Implementation & Evaluation 20** ·
**Experimental Analysis & Discussion 40** · **Bonus Model Improvement +10**.

Ghi chú bắt buộc của đề (vi phạm = mất điểm lớn):
- **Đánh giá trên dataset mới là BẮT BUỘC** (3.3.4 + Important Notes).
- Phân tích thực nghiệm phải có **số định lượng + giải thích rõ**.
- "Chạy code có sẵn mà không hiểu" không đủ điểm tối đa → phần Code Understanding phải sâu.
- Link dataset/source không truy cập được → **trừ 50%**.
- Chọn **đúng một** hướng 3.4. Nhóm đã chọn **Option 1 – Practical Application**.
- Đóng góp riêng của nhóm phải **nhận diện được rõ** (bảng reused / changed / new).
- Report theo IEEE Conference template, đủ: Abstract, Introduction, Related Work, Proposed
  Model/Method, Experimental Setup, Results and Discussion/Application, Conclusion, References.

---

## 2. Ma trận yêu cầu → việc cần làm

Trạng thái: ⬜ chưa làm · 🟨 đang chờ số liệu · ✅ xong

### 3.1 Chọn đề tài & paper (thuộc 40đ Paper Understanding)

| # | Yêu cầu | Việc cần làm trong report | Nguồn | TT |
|---|---|---|---|---|
| 3.1.1 | Bài toán ML, vì sao dùng ML, learning setting | Intro: SMS → {legitimate, malicious} (binary; gốc 3 lớp). Learning setting: **zero-shot inference với LLM pretrained + công cụ (agentic, tool-augmented)**, không fine-tune; nói rõ "training objective" chỉ là pretraining/instruction-tuning của LLM (nêu ngắn next-token CE), không train gì thêm. Vì sao ML: luật/blacklist không bắt được biến thể, cần hiểu ngữ nghĩa + ngữ cảnh. | paper, main.py | ⬜ |
| 3.1.2–3 | Paper peer-reviewed, venue xếp hạng CORE | SOUPS 2025 (USENIX). **Tra rank trên portal.core.edu.au (CORE2023)**, ghi rank + link; nếu SOUPS không có rank thì phải đổi lập luận (ví dụ: proceedings USENIX, hỏi GV). Xoá `\fillme` ở intro. | web | ⬜ |
| 3.1.4 | Title, authors, year, venue, DOI/URL, lý do chọn | Đã có trong bib; thêm DOI nếu có; 3–4 lý do chọn (code + data public, có ablation, có user study, gắn với bài toán thật ở VN). | bib | ⬜ |

### 3.2 Phân tích paper (40đ Paper Understanding)

| # | Yêu cầu | Việc cần làm | TT |
|---|---|---|---|
| 3.2.1 | Bài toán + ý chính + khác gì cách cũ | 1 đoạn: SmishX = LLM agent + 5 nguồn evidence (redirect, HTML/Jina, WHOIS, screenshot + vision, brand search) + giải thích 3 phần (decision / explanation / advice). Khác: classifier truyền thống không có ngữ cảnh ngoài & không giải thích; LLM text-only không kiểm chứng URL. | ⬜ |
| 3.2.2 | Related work + baseline paper dùng | Thêm **2–3 paper gốc** từ danh sách tham khảo của SmishX (ví dụ các bài smishing dataset/ML, phishing URL detection, LLM phishing detection). Mỗi bài: setting, data, kết quả, hạn chế. Giữ bảng so sánh. **Kiểm tra mọi reference bằng công cụ verify (OpenAlex/arXiv)**, thêm DOI. | ⬜ |
| 3.2.3 | Model, kiến trúc, lý thuyết, objective, I/O | Viết lại Method theo **pipeline thật**: (1) `_extract_urls_and_brands` (LLM, JSON), (2) `_analyze_urls` → redirect chain, `_analyze_html_content` + `_summarize_html_content`, `_get_domain_info` (WHOIS), `_analyze_screenshot` → `_analyze_screenshot_with_gpt` (vision), `_search_brand_domains`; (3) `_build_detection_prompt` (7 sub-task + spam instruction) → `_perform_final_detection` (JSON, retry); (4) `_generate_user_friendly_output`. Có công thức hình thức: ŷ = f_θ(x, e(x), p), e(x) = ⊕ tool outputs; JSON output schema thật. **Bỏ** schema tự chế `(s, ŷ, R, A, E, t)` và baseline TF-IDF nếu không chạy. Hình pipeline vẽ lại khớp code (thêm nhánh vision, brand). | ⬜ |
| 3.2.4 | Metrics: định nghĩa, ý nghĩa, vì sao phù hợp | Giữ Acc/P/R/F1; thêm **per-class accuracy** (vì paper Table 1 báo theo lớp), FPR trên legitimate, macro-F1 cho D2. Giải thích: recall quan trọng (bỏ sót scam = thiệt hại), nhưng FP cao làm người dùng mất tin → cân bằng. Metric giải thích: completeness 0–3, factual consistency 0–1 (theo paper). | ⬜ |
| 3.2.5 | Dataset, preprocess, protocol, hyperparam, môi trường **của paper** | D1: 1,200 SMS (259 phishing / 319 spam / 622 legit, 636 có URL), nguồn, relabel thủ công. Protocol: không có train/val/test vì zero-shot → **toàn bộ là test**; nói rõ điều này với LO3. Hyperparam GPT-4o (temperature… theo code). | ⬜ |
| 3.2.6 | Kết quả paper, so sánh baseline, điểm mạnh/yếu, vấn đề mở | Bảng Table 1 paper (đã có, **đối chiếu lại PDF gốc**), user study 0.712→0.928, SUS 82.6, explanation 2.98/0.99. Thêm phần **critical**: phụ thuộc API đóng (chi phí, privacy), evidence thay đổi theo thời gian (URL chết → không tái lập), dataset tiếng Anh, nhãn spam vs phishing gộp, rủi ro truy cập URL độc (SSRF, bị khoá tài khoản – kinh nghiệm thật của nhóm với Kaggle). | ⬜ |

### 3.3 Code, cài đặt, đánh giá (20đ Implementation & Evaluation)

| # | Yêu cầu | Việc cần làm | TT |
|---|---|---|---|
| 3.3.1 | Implement/reproduce | Mô tả: tái sử dụng code gốc (cite), thay client OpenAI → endpoint OpenAI-compatible (Ollama), thêm `--evidence-dir` chạy offline, sharding, retry JSON. **Bảng Reused / Modified / New** theo file + hàm. | ⬜ |
| 3.3.2 | Hiểu code: flow, module, I/O, tham số, inference, output trung gian | Call graph (`detect_sms_phishing` → …), bảng hàm → vai trò → input → output. **Ví dụ trace 1 SMS thật** (từ `recorded_runs/`): JSON extract → evidence → prompt → JSON detect → câu giải thích. Tham số chính: model, temperature, max_tokens (300 cho vision), context length 8192, timeout, retry. Ghi SHA upstream + SHA nhóm. | ⬜ |
| 3.3.3 | Protocol đánh giá: split, leakage, cách tính metric, so nhãn | Viết rõ: zero-shot → không tune prompt trên D1 (prompt gốc giữ nguyên = không leakage); evidence snapshot cố định cho mọi model (so sánh công bằng). Mapping nhãn: `category: True/False` ↔ {phishing,spam}/{legitimate}. Lỗi/timeout xử lý thế nào (0 lỗi ở D1). Dẫn `evaluate.py`. | ⬜ |
| 3.3.3 | Kết quả định lượng + ví dụ + phân tích lỗi | Bảng D1 (đã có số), **confusion matrix 2 model**, per-class acc, **phân tích lỗi**: gemma FP 184 (đánh legit có URL/OTP/khuyến mãi là malicious?) – kiểm chứng bằng cách đếm FP theo `if_URL`, theo nhóm (OTP, giao hàng, ngân hàng). 4–6 ca minh hoạ (đúng, FP, FN, giải thích sai). | 🟨 |
| 3.3.4 | Reproduce ≥1 kết quả chính | **Đề xuất chạy ablation** trên qwen3-vl (model tốt nhất): (a) no external context, (b) no spam prompt → so với Table 1 paper (96.0 / 89.7). Nếu không kịp: viết rõ "comparable evaluation" = full pipeline với model mở, và giải thích vì sao không bằng 98.8. | 🟨 |
| 3.3.4 | **Dataset mới (BẮT BUỘC)** | D2 tiếng Việt: nguồn, cách thu, ẩn danh hoá, codebook nhãn, số lượng/phân bố lớp, ai gán nhãn, agreement. Adaptation: prompt tiếng Anh giữ nguyên hay thêm câu "message may be in Vietnamese"? → ghi rõ. Mapping nhãn D2 → binary. **Câu bắt buộc:** "results on D1 and D2 are not directly comparable". | 🟨 |
| 3.3.5 | Reproducibility | Bảng config đầy đủ (model tag + digest, Ollama version, quantization, ctx 8192, temperature, max_tokens, GPU 2×T4, Python version, ngày thu evidence, seed nếu có). Appendix: lệnh chạy thật copy từ README đã test. | ⬜ |

### 3.4 Option 1 – Practical Application (nằm trong 40đ Analysis & Discussion)

| # | Yêu cầu | Việc cần làm | TT |
|---|---|---|---|
| O1.1 | Bài toán thật, người dùng, lợi ích | Người dùng VN nhận SMS lừa đảo (giả ngân hàng, giao hàng, OTP); số liệu bối cảnh lừa đảo SMS ở VN (cần nguồn có thật). | ⬜ |
| O1.2 | Giải pháp hiện có & hạn chế | Khảo sát 3–4: bộ lọc spam của nhà mạng/OS (chỉ chặn, không giải thích), tra cứu số/URL thủ công (VirusTotal, Google Safe Browsing), app chống lừa đảo VN (ví dụ nTrust, cổng canhbao), chatbot LLM chung (không kiểm chứng URL). Bảng: input / giải thích / kiểm chứng URL / tiếng Việt / chi phí. | ⬜ |
| O1.3 | App chạy được, input thật, output thật | Mô tả kiến trúc web: SPA → `/api/v1/analyze` → job async → worker (SmishX pipeline) → JSON 3 phần decision/explanation/advice + evidence. Screenshot **output thật** (từ recorded runs). Chọn model; so sánh 2 engine (ViGuard vs SmishX) qua `/compare`. | ⬜ |
| O1.4 | Cải tiến có ý nghĩa so với giải pháp hiện có, tách rõ cái mới | Ứng viên dimension (chọn 1–2, phải đo được): **(a) chi phí** – chạy được model mở/free tier, 0 đồng/SMS vs GPT-4o; **(b) an toàn vận hành** – SSRF guard + sandbox crawler + evidence offline (cái mới của nhóm, paper không có); **(c) accessibility/usability** – giải thích cho người dùng VN; **(d) latency** – p50/p95 mỗi model. Bảng Reused (pipeline, prompt) / New (API async, SSRF guard, sandbox, multi-model registry, quota, UI, compare engine). | ⬜ |
| O1.5 | Bằng chứng cho cải tiến | Tối thiểu 2 trong: latency đo thật p50/p95 + tỉ lệ thành công; chi phí/SMS ước tính theo token; **user study nhỏ** (label-only vs có giải thích, ≥8–10 người, cùng bộ SMS, đo accuracy + thời gian + SUS/feedback); test bảo mật (`tests/test_worker.py`, SSRF cases bị chặn). | 🟨 |
| O1.6 | Thảo luận: hữu ích, giới hạn, khi nào fail, future work | Fail khi: URL chết/không có URL, SMS chỉ có số điện thoại, tiếng Việt không dấu, model nhỏ chậm (Qwen3.5 4B ~80–230 s/SMS trên CPU), free-tier quota. | ⬜ |

### Bonus +10 (Model Improvement) – tuỳ chọn, chỉ làm nếu có thời gian

Đề cho bonus riêng cho "meaningful improvement + fair comparison". Nhóm đi Option 1 nên **không bắt buộc**.
Nếu muốn thử, ứng viên rẻ nhất và đo được trên cùng D1/evidence:
- **Giảm FP của gemma3** (184 FP): thêm hướng dẫn "evidence không khả dụng ≠ đáng ngờ" / few-shot legit có URL → chạy lại full D1, so sánh FP/accuracy, McNemar test.
- **Prompt hỗ trợ tiếng Việt** cho D2 → so sánh trên D2.

Chỉ viết vào report khi có thí nghiệm công bằng (cùng data, cùng evidence, cùng metric). Kết quả âm vẫn
viết được nếu phân tích kỹ; nhưng không ghi là "bonus" nếu không có cải thiện đo được.

---

## 3. Số liệu cần nhận từ các bạn (checklist)

**Template để các bạn điền:** `docs/report_inputs/` (`README.md` hướng dẫn, `RESULTS_FORM.md` form,
`templates/*.csv` + `templates/COLUMNS.md`). Các bạn đặt file đã điền vào `docs/report_inputs/data/`.
Kiểm tra + tính metric: `python scripts/check_report_inputs.py docs/report_inputs/data`.
Ánh xạ: S1–S3, S5 → file dự đoán + Run card (form B, C) · S4 → `D2_dataset.csv` + form D ·
S6 → cột `seconds` + `stage_latency.csv` + form E · S7 → `explanation_audit.csv` + form F ·
S8 → `user_study_*.csv` + form G · S9 → form H · S10 → form A · S11 → form J.

| ID | Số liệu | Dùng ở | Định dạng mong muốn | Đã có? |
|---|---|---|---|---|
| S1 | D1 full pipeline qwen3-vl & gemma3 | RQ1 | jsonl + summary | ✅ |
| S2 | D1 per-class + confusion matrix | RQ1 | tính lại từ jsonl bằng `evaluate.py` | ⬜ tự tính được |
| S3 | Ablation no-context / no-spam-prompt | RQ2 / 3.3.4 | jsonl, cùng evidence | ⬜ |
| S4 | **D2 tiếng Việt**: file data + nhãn + predictions | RQ3 (bắt buộc) | csv/jsonl, có id | ⬜ |
| S5 | Model khác: qwen3.5-4b, gpt-oss-20b (Groq), gemini-3.5-flash | so sánh model / app | jsonl hoặc bảng metric, ghi rõ trên tập nào | ⬜ |
| S6 | Latency từng model (p50/p95, per-stage) | O1.5, Efficiency | log worker hoặc jsonl có thời gian | ⬜ |
| S7 | Explanation audit (n mẫu, 2 người chấm, completeness, factual) | Explanation quality | bảng chấm | ⬜ |
| S8 | User study (nếu làm) | O1.5 / RQ4 | bảng theo người tham gia | ⬜ |
| S9 | Screenshot app + link demo + video | O1.3, nộp bài | png | ⬜ |
| S10 | Tên thành viên, MSSV, email, Group-ID | title, zip | text | ⬜ |
| S11 | Rank CORE của SOUPS + link | 3.1.3 | link | ⬜ |

Nếu một số liệu **không thể có**: ghi "Not evaluated" + lý do trong report, **không để TBD/--**.

---

## 4. Viết lại từng file LaTeX

| File | Việc |
|---|---|
| `main.tex` | Tên tác giả/MSSV/email thật; xoá macro `\fillme` khi xong; xoá comment "DRAFT/TEMPLATE". |
| `00_abstract.tex` | 150–250 từ, **có số thật**: Acc qwen3-vl 90.75 vs paper 98.8, kết quả D2, ablation, app + bằng chứng chính. |
| `01_introduction.tex` | Chuyển "planned contributions" → contributions đã làm (4 ý, mỗi ý có số/bằng chứng). RQ1–RQ4 sửa theo thí nghiệm thực sự có. Thêm CORE rank. |
| `02_related_work.tex` | Thêm 2–3 bài gốc, bảng so sánh, bỏ dòng "Reporting requirement". |
| `03_method.tex` | Viết lại theo pipeline thật (Mục 2, 3.2.3); bảng mapping paper → code (tên hàm thật); bảng Reused/Modified/New; bỏ TF-IDF nếu không chạy; bỏ "Qwen3 proposed" → model thật. |
| `figures/pipeline.tex` | Vẽ lại: extract → 5 tool song song (redirect, Jina+summarize, WHOIS, screenshot+vision, brand) → detection → user-friendly output; thêm hộp "evidence cache (offline)" và "web app/worker". |
| `04_experimental_setup.tex` | D1/D2 bảng số thật; protocol zero-shot; bảng config đầy đủ; bỏ bảng "pre-registered matrix" → thay bằng bảng thí nghiệm **đã chạy**; Deviations từ paper. |
| `05_results_discussion.tex` | Bảng paper (giữ) + bảng D1 thật + per-class + confusion fig + ablation + D2 + latency + explanation + app/user study + ca minh hoạ + threats to validity + trả lời RQ. Viết ở thì quá khứ. |
| `06_conclusion.tex` | 3–5 câu kết quả thật + hạn chế + future work. |
| `07_appendix.tex` | Thay checklist bằng nội dung: lệnh chạy, SHA, prompt excerpt, schema JSON, link repo/data. |
| `references.bib` | Verify toàn bộ, thêm DOI, thêm bài related work mới, cite Gemma 3 / Qwen3-VL tech report, Ollama, Jina. |

**Hình/bảng nên có (để đạt mức xuất sắc):**
1. Pipeline (TikZ, đã có – vẽ lại).
2. Bảng paper Table 1 (giữ).
3. Bảng D1 thật: model × {Phish, Spam, Legit, All, P, R, F1}.
4. Hình confusion matrix D1 (2 model) – sinh bằng matplotlib từ jsonl, lưu `figures/*.pdf`.
5. Bảng ablation (paper vs nhóm).
6. Bảng D2 + confusion matrix D2.
7. Bảng latency/chi phí theo model.
8. Bảng so sánh giải pháp hiện có vs app (O1.2/O1.4).
9. Hình screenshot app (output thật).
10. Bảng phân tích lỗi / ca minh hoạ.
11. Bảng Reused/Modified/New.

---

## 5. Tiêu chí "xuất sắc" cần đạt (tự kiểm trước khi nộp)

- [ ] Mọi con số trong report truy được về 1 file kết quả + script (ghi trong appendix).
- [ ] Số paper và số nhóm **luôn tách biệt** (caption "Paper-reported" / "Our measurement").
- [ ] Có câu nói rõ D1 vs D2, GPT-4o vs model mở **không tương đương trực tiếp**.
- [ ] Có phân tích *vì sao* (không chỉ bảng): ví dụ vì sao gemma recall cao nhưng FP cao; evidence thiếu ảnh hưởng thế nào (so accuracy nhóm có URL vs không URL).
- [ ] Có ít nhất 1 kiểm định/khoảng tin cậy (ví dụ Wilson CI cho accuracy, McNemar giữa 2 model).
- [ ] Code Understanding có call graph + trace 1 SMS thật.
- [ ] Đóng góp riêng của nhóm có bảng rõ ràng.
- [ ] Option 1 có bằng chứng đo được (không chỉ "có giao diện").
- [ ] Không còn `TO FILL`, `TBD`, `--`, `Member One`, `example.com`, "planned", "must", "should" kiểu kế hoạch.
- [ ] Build PDF sạch (pdflatex + bibtex), không warning reference/citation undefined, ≤ giới hạn trang nếu GV có quy định.
- [ ] Tiếng Anh học thuật, nhất quán thuật ngữ (smishing / malicious / legitimate).

---

## 6. Gói nộp `[Group-ID].zip`

- [ ] Thư mục source **hoặc** link GitHub; README.md có hướng dẫn cài + chạy rõ (kiểm tra README hiện tại của repo code).
- [ ] Repo/link **public**, mở thử bằng tài khoản khác / trình duyệt ẩn danh (sai = −50%).
- [ ] Dataset (D1 + D2) có link public tồn tại ≥ 2 năm (GitHub hoặc Drive public).
- [ ] Video ≤ 30 phút: demo app, các chức năng, cải tiến so với giải pháp hiện có (Option 1).
- [ ] Report PDF theo IEEE Conference.
- [ ] Không đưa key/token, SMS có thông tin cá nhân thật, URL độc còn sống dạng clickable.

---

## 7. Rủi ro & lưu ý

- **D2 là bắt buộc** – nếu các bạn không gửi kịp, phải có phương án dự phòng (tự gom 150–300 SMS VN, hoặc dùng dataset VN công khai có trích nguồn) và chạy bằng 1 model API.
- Không chạy fetch URL lừa đảo live trên Kaggle (tài khoản cũ đã bị khoá). Dùng evidence offline / sandbox.
- Chỉ đưa số benchmark cho **đúng cấu hình đã đo** (nguyên tắc đã thống nhất cho buổi bảo vệ).
- Số liệu paper trong report đối chiếu lại PDF gốc 1 lần (Table 1: 98.8 / 96.0 / 89.7; per-class 100/99.1/98.2…).

---

## 8. Quy trình khi có số liệu (cho Claude)

1. Clone lại report repo vào thư mục bền (không phải scratchpad), tạo branch `report-final`.
2. Đọc file này + `docs/report_inputs/RESULTS_FORM.md` đã điền; chạy
   `python scripts/check_report_inputs.py docs/report_inputs/data`, sửa/hỏi lại nếu có ERROR; điền Mục 3 (✅/⬜).
3. Tính lại toàn bộ metric từ file thô bằng script (mở rộng `experiments/evaluate.py`: per-class, confusion matrix, Wilson CI, McNemar, latency), xuất bảng LaTeX + hình PDF tự động → không gõ tay số.
4. Viết lại các section theo Mục 4, theo thứ tự: Setup → Results → Method → Related → Intro → Abstract → Conclusion → Appendix.
5. Verify references (công cụ reference-lookup).
6. Build PDF bằng pdflatex + bibtex; soát Mục 5.
7. Cập nhật cột Trạng thái ở Mục 2; báo user những gì còn "Not evaluated".

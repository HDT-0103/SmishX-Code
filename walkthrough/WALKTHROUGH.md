# SmishX walkthrough: 3 tin mẫu

**Model:** `gemini-3.5-flash-lite` qua endpoint OpenAI-compatible, ngày 10/12/2026, `main.py` giữ nguyên. **Không so sánh trực tiếp với paper.**
**Quan trọng:** idx 600 và 601 dùng **FIXTURE, không phải dữ liệu thật** (`fixture_evidence/`, nội dung do `make_fixture.py` tự bịa). `category` của hai tin này chỉ cho thấy luồng chạy, không nói gì về độ chính xác.

## Sơ đồ

```
SMS ─► [LLM] extraction ─► có URL? ──không──────────────────────────┐
                              │ có (lặp cho từng URL)              │
                              ├─ redirect chain  (cache)           │
                              ├─ Jina text (cache) ─► [LLM] tóm tắt│
                              ├─ WHOIS           (cache)           │
                              ├─ screenshot (cache) ─► [LLM] mô tả │
                              └─ brand search    (TẮT)             │
                                                  ▼                ▼
                                          ghép detection prompt ─► [LLM] detection
                                                                   ─► [LLM] explanation
```

| idx | label | URL | LLM call thực tế | Token | `category` |
|---|---|---|---|---|---|
| 2 | legitimate | 0 | **3** | 1.646 | False |
| 600 | spam | 2 | **8** (7 + 1 retry) | 5.871 | True |
| 601 | smishing | 1 | **5** | 3.633 | True |

Công thức: `3 + 2 × số URL`, cộng retry. Điều phối: `detect_sms_phishing` (`main.py:42-110`). Prompt và output đầy đủ: `output/idx_*/llm_calls.json`.

## 1. Extraction: `_extract_urls_and_brands` (`main.py:112-136`, prompt `:582`)
- **Input:** SMS thô.
- **Prompt:** "Extract any URLs, and brand names from the following SMS message... is_URL, URLs, is_brand, brands"
- **Output idx 2:** `{"is_URL": false, "URLs": "non", "is_brand": true, "brands": ["Swiggy"]}`
- **Output idx 600:** URLs `lottogo.co/emaq`, `https://tx.vc/o/b1a7b`; brands `EuroMillions`, `20 Bets`, `LottoGo`.
- **Quan sát:** lần đầu của idx 600, model bọc object trong mảng `[ {...} ]`. Code không tìm thấy key nên gọi lại. Nếu cả 3 lần đều ra mảng, bước sau sẽ lỗi.
- **Vì sao có:** quyết định tool nào được chạy. Đây là phần "agent" của paper.

## 2. Tool evidence: `_analyze_urls` (`main.py:138-186`)
- **Input:** từng URL. Ở chế độ `evidence_dir`, mọi dữ liệu đọc từ cache theo `url_key` (`:189-208`), không mở URL.
- **Hàm:** `_expand_url` (`:230`), `_get_redirect_chain` (`:241`), `_get_domain_info` (`:316`), `_take_screenshot` (`:345`). Bước này không dùng prompt.
- **Output (fixture) idx 601:** final_url `http://www.textcomp.com`, redirect một chặng status 200, WHOIS tạo ngày 2012-01-20.
- **Vì sao có:** SMS quá ngắn để kết luận. Theo paper, redirect lộ đích của link rút gọn, WHOIS lộ tên miền mới, brand search so với tên miền thật.
- **Lưu ý:** URL không có trong cache bị bỏ qua êm. Lần chạy này không thiếu URL nào (`urls_missing_from_evidence: []`). Brand search tắt vì nó không có cache.

## 3a. Tóm tắt trang: `_summarize_html_content` (`main.py:293-314`)
- **Input:** text Jina (tối đa 10.000 ký tự), không phải HTML thô.
- **Prompt:** "Please summarize the content in English and determine whether the website has a block wall or not."
- **Output idx 601:** "The website promotes a weekly GBP 250 prize draw by TextComp, instructing users to text ENTER to 88877..."
- **Quan sát:** model có trả `block_wall`, nhưng code chỉ lấy `summary`.
- **Vì sao có:** nén nội dung trang để prompt detection không quá dài.

## 3b. Mô tả ảnh: `_analyze_screenshot_with_gpt` (`main.py:394-425`)
- **Input:** ảnh base64, thu nhỏ bởi `_fit_image` (`:368`); `max_tokens=300`. Ảnh fixture 768×768 tốn khoảng 1.223 prompt token kể cả chữ.
- **Prompt:** "You are a website screenshot analysis assistant... Identify any logos, brands, or key visual elements..."
- **Output idx 600:** "The screenshot displays a simple webpage for an online lottery platform named LottoGo..."
- **Vì sao có:** bắt được logo, giao diện giả và trang CAPTCHA mà text không thể hiện.

## 4. Detection: `_build_detection_prompt` (`:458-500`) → `_perform_final_detection` (`:502-531`)
- **Input:** template + SMS + với mỗi URL: redirect chain, tóm tắt, WHOIS, mô tả ảnh. Idx 2 chỉ thêm "- No URL in the SMS."
- **Độ dài:** 4.462 ký tự (idx 2), 6.738 (idx 600).
- **8 mục trong template** (`:591-621`), tất cả trong **một** call:
  1. Cờ bạc, xổ số, crypto, nội dung người lớn: spam hoặc phishing.
  2. Tổ chức đã biết (OTP, giao hàng): legitimate.
  3. Trò chuyện cá nhân: legitimate.
  4. Quảng cáo không giả mạo: spam.
  5. Dấu hiệu phishing.
  6. Link rút gọn và CAPTCHA không tự chứng tỏ là xấu.
  7. Cách dùng thông tin bên ngoài.
  8. Viết rationale trước, rồi trả JSON.
- **Output:**

| idx | `brief_reason` |
|---|---|
| 2 | legitimate OTP verification message cho Swiggy (`category: false`) |
| 600 | "commercial promotion for online lottery and gambling, which qualifies it as spam" (mục 1) |
| 601 | "advertisement promoting a weekly cash prize competition" (mục 4) |

- **Vì sao có:** đây là CoT của paper. `category` gộp spam và phishing thành True, nên không phân biệt được hai loại. Bản phân tích paper ghi "CoT 7 bước", code có 8 mục.
- **Cẩn thận:** code gốc đổi lỗi API thành `category: True` (`:529-531`). `run_samples.py` chặn việc đó: lỗi là dừng.

## 5. Explanation: `_generate_user_friendly_output` (`main.py:533-546`, prompt `:623`)
- **Input:** SMS + dict kết quả detection. Bước này không thấy lại evidence.
- **Prompt:** "...create a simple and easy-to-understand response... Explain your conclusion in 3 sentences..."
- **Output idx 2:** "This message is safe and legitimate... just a standard security code sent to help you log into your Swiggy account..."
- **Output idx 600:** "...promotional spam message rather than a dangerous phishing attempt. It is safe in the sense that... you should still avoid clicking the links inside..."
- **Output idx 601:** "This message is safe and is not a phishing attempt... a chance to win money by visiting a simple website link."
- **Lỗi thấy được:** ở idx 601, tin yêu cầu **nhắn ENTER tới 88877**, không phải "visiting a link", và gọi spam là "safe" dễ gây hiểu nhầm. Idx 600 cũng nói "safe" rồi khuyên đừng bấm link.
- **Vì sao có:** đóng góp chính của paper là giải thích dễ hiểu cho người dùng.

## So với Gemma/Qwen (trích từ jsonl trong `Downloads`)

| idx | Gemini (lần này) | gemma3:12b | qwen3-vl:8b-instruct |
|---|---|---|---|
| 2 | False | False: "Legitimate OTP for Swiggy account login." | **True**: "attempts to impersonate Swiggy to request OTP credentials..." |
| 600 | True (fixture) | True: "Promotional lottery offer with shortened, unreachable URL." | True: "...uses unverified redirects... indicators of phishing." |
| 601 | True (fixture) | True: "...domain brokerage site and protected by a security verification wall." | True: "...fake competition offer and a domain registered for sale..." |

Với idx 600 và 601, Gemma/Qwen đã thấy evidence khác (URL chết, domain đang rao bán), nên không cùng đầu vào. Chỉ idx 2 là cùng đầu vào.

## Chạy lại
```bash
.venv/Scripts/python walkthrough/make_fixture.py
.venv/Scripts/python walkthrough/run_samples.py 2 600 601   # gọi LLM thật, ghi đè output
```
Nếu có `evidence/` ở gốc repo, runner tự dùng nó thay fixture.

# Gửi kết quả cho report Lab 03

Thư mục này là **mẫu để các bạn điền kết quả**. Điền đủ thì người viết report có đủ dữ liệu, không phải hỏi lại.

## Bắt đầu từ đây: file CSV chung

Cả nhóm điền chung **[`KET_QUA_THUC_NGHIEM.csv`](KET_QUA_THUC_NGHIEM.csv)**: mỗi dòng = 1 model × 1 dataset,
đã có sẵn dòng cho 6 model (D1 và D2). Dòng `GIAI_THICH` giải thích từng cột; 2 dòng Qwen3-VL / Gemma D1 là mẫu đã điền.
Ghi chú gì thì để ở cột `nhan_xet`. Gửi kèm file kết quả từng SMS (cột `file_ket_qua_tung_sms`).
Số TP/FP/TN/FN, accuracy, tỉ lệ gắn cờ từng lớp, thời gian median/p95 lấy từ output của script kiểm tra bên dưới.

(`submissions/*.md` là bản cũ, không cần điền nữa.)

## Cần gửi gì

| Bạn làm phần nào | Điền gì |
|---|---|
| Ai cũng phải điền | `RESULTS_FORM.md` → mục **A** (thông tin nhóm) + mục của phần mình làm |
| Chạy model / ablation / D2 | 1 file dự đoán cho **mỗi lần chạy** (xem "File dự đoán" bên dưới) + 1 khối **Run card** trong `RESULTS_FORM.md` |
| Làm dataset tiếng Việt (D2) | `templates/d2_dataset.csv` + mục **D** trong form |
| Chấm chất lượng giải thích | `templates/explanation_audit.csv` + mục **F** |
| Làm user study | `templates/user_study_tasks.csv`, `templates/user_study_sus.csv` + mục **G** |
| Làm app / demo | mục **H** + ảnh chụp màn hình vào `figures/` |

Chép thư mục `templates/` ra, điền, rồi đặt file đã điền vào `data/` (tạo thư mục nếu chưa có).
**Đừng sửa tên cột**, chỉ thêm dòng. Xoá các dòng ví dụ (dòng có `EXAMPLE`).

## File dự đoán (quan trọng nhất)

Mỗi lần chạy = 1 file, đặt tên:

```
data/<dataset>__<model>__<condition>.<jsonl|csv>
```

- `dataset`: `D1` (1,200 SMS của SmishX) hoặc `D2` (tiếng Việt)
- `model`: tag thật, thay `:` và `/` bằng `-`. Ví dụ `qwen3-vl-8b-instruct`, `gemma3-12b`, `qwen3.5-4b`, `gpt-oss-20b`, `gemini-3.5-flash`
- `condition`: một trong
  - `full`: pipeline đầy đủ, prompt gốc
  - `no_context`: bỏ toàn bộ external context (ablation như paper)
  - `no_spam_prompt`: bỏ hướng dẫn về spam trong prompt (ablation như paper)
  - `text_only`: chỉ SMS, không tool (nếu khác `no_context` thì giải thích trong Run card)
  - `vi_prompt`: có chỉnh prompt cho tiếng Việt (ghi rõ chỉnh gì)
  - khác: tự đặt tên ngắn, giải thích trong Run card

Ví dụ: `data/D1__qwen3-vl-8b-instruct__no_context.jsonl`, `data/D2__gemini-3.5-flash__full.csv`

**Nếu chạy bằng `experiments/run_benchmark.py`:** gửi nguyên file `.jsonl` nó sinh ra là đủ, không cần đổi.
**Nếu chạy bằng cách khác (worker, notebook riêng…):** xuất CSV đúng cột của `templates/predictions.csv`.

## Kiểm tra trước khi gửi

```bash
python scripts/check_report_inputs.py docs/report_inputs/data
```

Script kiểm tra cột, nhãn, id trùng, số dòng, rồi in Accuracy/P/R/F1 từng file. Nếu báo lỗi thì sửa trước khi gửi.

## Quy tắc

1. **Chỉ gửi số đo thật.** Không ước lượng, không làm tròn tay. Chưa làm được thì ghi `NOT DONE` + lý do.
2. **Gửi dữ liệu thô** (từng SMS), không chỉ gửi accuracy. Người viết report tự tính metric bằng script.
3. **Mỗi dòng giữ nguyên lỗi:** SMS nào lỗi/timeout thì `error` ghi lỗi, **không** tự gán nhãn.
4. **Không đổi prompt/model giữa chừng một lần chạy.** Đổi thì là một `condition` mới.
5. **Riêng tư:** SMS tiếng Việt thật phải che số điện thoại, tên, số tài khoản (`[PHONE]`, `[NAME]`, `[ACCOUNT]`). Link độc thì giữ nguyên trong CSV nhưng không đưa dạng bấm được vào report. Không commit API key.

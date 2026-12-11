# Chạy D2

Chạy trên nhánh `run_D2`, ở thư mục gốc repo `SmishX-Paper`. Kaggle dùng token trong `~/.kaggle/access_token`
(tài khoản `manhhodinh`; đổi tài khoản thì chạy với `KAGGLE_USER=<tên> bash …`).

## Trạng thái D2 (kiểm tra 2026-12-11)

| File                    | Nội dung                                                                       |
| ----------------------- | ------------------------------------------------------------------------------- |
| `data/D2_dataset.csv` | 300 SMS tiếng Việt, SHA-256 `a158bf50…c7a5` (khớp `D2_README.md`)       |
| `data/D2_README.md`   | datasheet: nguồn, nhãn, lọc, lấy mẫu (dùng cho phần Dataset của report) |
| `data/make_d2.py`     | script tạo lại D2 (chạy ở repo ViGuard, không chạy ở đây)              |

- **Bước check: 0 error, sẵn sàng chạy.**
- Phân bố: safe / advertisement / scam = 100 / 100 / 100; mỗi nhãn 50 tin có URL, 50 tin không.
- Nguồn: HuggingFace `trannguyenthaituan/vietnamese_sms_phishing_dataset` (CC BY 4.0), nhãn 3 lớp lấy từ ViGuard (`label_verified`).
- Warning đã xem, **không cần sửa**:
  - `VN129` bị báo là số điện thoại chưa che: thật ra là mã giao dịch ViettelPay.
  - `annotator_2` trống: data chỉ có 1 nhãn đã kiểm, không có người gán thứ hai → report ghi là hạn chế.
- Có 3 tin `scam` mà link đã bị **nguồn gốc che một phần** (`VN062`, `VN201` có `[NUMBER]` trong tên miền; `VN167` có `[MONEY]` dính vào tên miền) → không thu được evidence cho 3 tin này, model chỉ dựa vào nội dung SMS. Ghi trong report.
- Ngược lại, bộ thu evidence tìm thêm link trong `VN036`, `VN244`, `VN285` (tên miền `.de` viết lẫn hoa thường, `if_URL=0` trong file) → 150 tin có evidence.
- Hạn chế cần ghi trong report (theo `D2_README.md`): nhãn là nhãn ViGuard đã kiểm nhưng chưa "Approved"; 236/300 tin thuộc tập train của ViGuard → **không dùng D2 để đánh giá model ViGuard**, chỉ dùng cho SmishX (zero-shot, không train).

## Các bước còn lại

| Bước                                                                          | Lệnh                                                          | Mất bao lâu                    |
| ------------------------------------------------------------------------------- | -------------------------------------------------------------- | -------------------------------- |
| ~~1. Kiểm tra + chép vào `data/`~~                                        | ~~`bash scripts/d2_pipeline.sh check data/D2_dataset.csv`~~ | đã xong                        |
| 2. Thu evidence **trên máy này** (mở các link trong D2)<br />-> Done | `bash scripts/d2_pipeline.sh evidence`                       | ~10–30 phút                    |
| 3. Đẩy code + D2 + evidence lên Kaggle                                       | `bash scripts/d2_pipeline.sh upload`                         | ~5 phút                         |
| 4. Chạy Qwen3-VL 8B + Gemma 3 12B trên Kaggle                                 | `bash scripts/d2_pipeline.sh push`                           | ~1 h mỗi model, chạy song song |
| 5. Xem tiến độ                                                               | `bash scripts/d2_pipeline.sh status`                         |                                  |
| 6. Lấy kết quả + tính metric                                                | `bash scripts/d2_pipeline.sh fetch`                          | ~1 phút                         |
| 7. Gửi D2 + evidence cho 2 bạn                                                | `bash scripts/d2_pipeline.sh share` → `dist/D2_share.zip` | vài giây                       |

- Bước 2 nên chạy **ngay**: link lừa đảo chết rất nhanh. Chỉ bước này mở link; notebook Kaggle chặn mọi kết nối ra ngoài (`--evidence-dir`), nên không lặp lại chuyện bị khoá tài khoản. Bước 2 cần `crawler_proj/node_modules` (đã có từ lần thu evidence D1) để chụp screenshot.
- Bước 4: Kaggle chỉ cho 2 notebook GPU cùng lúc, đừng chạy notebook GPU khác trong lúc này.
- Bước 6 ghi kết quả vào `docs/report_inputs/data/D2__qwen3-vl-8b-instruct__full.jsonl` và `D2__gemma3-12b__full.jsonl`, rồi in metric theo 2 cách quy về nhị phân (advertisement tính là malicious hoặc không). Dữ liệu thô của Kaggle nằm ở `experiments/results/d2/`.

## 2 bạn còn lại chạy D2

Cần code của nhánh `run_D2` (`run_benchmark.py` giữ cột `id` của D2) → **push nhánh `run_D2`** rồi bảo các bạn pull.
Giải nén `D2_share.zip` ở thư mục gốc repo, rồi chạy cho từng model:

```bash
python experiments/run_benchmark.py --model <model> --dataset data/D2_dataset.csv \
  --evidence-dir evidence_d2 --out D2__<model>__full.jsonl
```

Gửi lại file `D2__<model>__full.jsonl`, đặt vào `docs/report_inputs/data/`, rồi chạy
`python scripts/check_report_inputs.py docs/report_inputs/data` để có metric của cả 6 model.

# Chạy D2 khi có file `D2_dataset.csv`

Mọi lệnh chạy ở thư mục gốc repo `SmishX-Paper`. Kaggle dùng token trong `~/.kaggle/access_token`
(tài khoản `manhhodinh`; đổi tài khoản thì chạy với `KAGGLE_USER=<tên> bash …`).

| Bước | Lệnh | Mất bao lâu |
|---|---|---|
| 1. Kiểm tra + chép vào `data/` | `bash scripts/d2_pipeline.sh check ~/Downloads/d2_export/D2_dataset.csv` | vài giây |
| 2. Thu evidence **trên máy này** (mở các link trong D2) | `bash scripts/d2_pipeline.sh evidence` | ~10–30 phút |
| 3. Đẩy code + D2 + evidence lên Kaggle | `bash scripts/d2_pipeline.sh upload` | ~5 phút |
| 4. Chạy Qwen3-VL 8B + Gemma 3 12B trên Kaggle | `bash scripts/d2_pipeline.sh push` | ~1 h mỗi model, chạy song song |
| 5. Xem tiến độ | `bash scripts/d2_pipeline.sh status` | |
| 6. Lấy kết quả + tính metric | `bash scripts/d2_pipeline.sh fetch` | ~1 phút |
| 7. Gửi D2 + evidence cho 2 bạn | `bash scripts/d2_pipeline.sh share` → `dist/D2_share.zip` | vài giây |

- Bước 1 báo **ERROR** thì gửi lại cho AI bên kia sửa; chỉ **warn** thì đọc rồi quyết định.
- Bước 2 nên chạy **ngay khi có data**: link lừa đảo chết rất nhanh. Chỉ bước này mở link; notebook Kaggle chặn mọi kết nối ra ngoài (`--evidence-dir`), nên không lặp lại chuyện bị khoá tài khoản.
- Bước 4: Kaggle chỉ cho 2 notebook GPU cùng lúc, nên đừng chạy notebook GPU khác trong lúc này.
- Bước 6 ghi kết quả vào `docs/report_inputs/data/D2__qwen3-vl-8b-instruct__full.jsonl`, `D2__gemma3-12b__full.jsonl` và in metric (2 cách quy về nhị phân). Dữ liệu thô của Kaggle nằm ở `experiments/results/d2/`.

## 2 bạn còn lại chạy D2

Cần code mới (`run_benchmark.py` giữ cột `id` của D2) → **commit + push trước** rồi bảo các bạn pull.
Giải nén `D2_share.zip` ở thư mục gốc repo, rồi:

```bash
python experiments/run_benchmark.py --model <model> --dataset data/D2_dataset.csv \
  --evidence-dir evidence_d2 --out D2__<model>__full.jsonl
```

Gửi lại file `D2__<model>__full.jsonl`, đặt vào `docs/report_inputs/data/`, rồi chạy
`python scripts/check_report_inputs.py docs/report_inputs/data` để có metric của cả 6 model.

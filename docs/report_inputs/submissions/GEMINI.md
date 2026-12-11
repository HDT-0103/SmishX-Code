# Kết quả: Gemini 3.5 Flash + Gemini 3.5 Flash-Lite

Người chạy: ____ · Ngày: ____

Điền chỗ `____`. Chỗ điền sẵn thì sửa nếu khác. Không có thì ghi `không có`.

**Gửi kèm:** file kết quả từng SMS của mỗi lần chạy (jsonl của `run_benchmark.py`, hoặc csv đúng cột `templates/predictions.csv`), đặt tên `D1__gemini-3.5-flash__full.jsonl`, `D2__gemini-3.5-flash-lite__full.jsonl`…

## Chung

| | |
|---|---|
| Chạy bằng (`run_benchmark.py` / backend / khác) | ____ |
| Commit SHA | ____ |
| Có sửa prompt/code không? Sửa gì | ____ |
| Gói API (free / trả phí), giới hạn lúc chạy (RPM/RPD) | ____ |

## Từng model

| | Gemini 3.5 Flash | Gemini 3.5 Flash-Lite |
|---|---|---|
| Model id gửi lên API | `gemini-3.5-flash` | `gemini-3.5-flash-lite` |
| JSON mode | true | true |
| temperature / max tokens / thinking | ____ | ____ |
| Timeout mỗi SMS | 300 s | 300 s |
| Số SMS chạy xong D1 / D2 | ____ / ____ | ____ / ____ |
| Nếu không chạy hết: chọn SMS thế nào | ____ | ____ |
| Ngày chạy, tổng thời gian | ____ | ____ |
| Số SMS lỗi (429 / timeout / JSON) | ____ | ____ |
| Token vào/ra trung bình mỗi SMS | ____ | ____ |
| Giá / 1M token (link) | ____ | ____ |

Lệnh chạy (bỏ key):

```
____
```

## Kết quả

Dán output của `python scripts/check_report_inputs.py docs/report_inputs/data`:

```
____
```

## Nhận xét ngắn

- Flash hay sai kiểu gì (kèm 2–3 `idx`): ____
- Flash-Lite hay sai kiểu gì (kèm 2–3 `idx`): ____
- Vấn đề lúc chạy (quota, bị chặn safety…): ____
- Trên web app: model mặc định, thời gian phản hồi thực tế, ảnh chụp màn hình (tên file): ____

# Kết quả: Qwen3.5 4B (Ollama) + GPT-OSS 20B (Groq)

Người chạy: ____ · Ngày: ____

Điền chỗ `____`. Chỗ điền sẵn thì sửa nếu khác. Không có thì ghi `không có`.

**Gửi kèm:** file kết quả từng SMS của mỗi lần chạy (jsonl của `run_benchmark.py`, hoặc csv đúng cột `templates/predictions.csv`), đặt tên `D1__qwen3.5-4b__full.jsonl`, `D1__gpt-oss-20b__full.jsonl`, `D2__…`

## Chung

| | |
|---|---|
| Chạy bằng (`run_benchmark.py` / backend / khác) | ____ |
| Commit SHA | ____ |
| Có sửa prompt/code không? Sửa gì | ____ |

## Từng model

| | Qwen3.5 4B | GPT-OSS 20B |
|---|---|---|
| Model id | `qwen3.5:4b` (Ollama) | `openai/gpt-oss-20b` (Groq) |
| Digest + quantization (`ollama list`, `ollama show`) | ____ | – |
| Máy chạy (CPU/GPU/RAM) + Ollama version | ____ | API |
| Context length | ____ | ____ |
| Đọc ảnh screenshot | có | **không** (bỏ bước vision) |
| JSON mode | false | false |
| Thinking / reasoning | `reasoning_effort: none` | `reasoning_effort: medium` |
| temperature / max tokens | ____ | ____ |
| Timeout mỗi SMS | 900 s | 300 s |
| Gói + giới hạn lúc chạy (RPM/RPD/TPM) | – | ____ |
| Số SMS chạy xong D1 / D2 | ____ / ____ | ____ / ____ |
| Nếu không chạy hết: chọn SMS thế nào | ____ | ____ |
| Ngày chạy, tổng thời gian | ____ | ____ |
| Số SMS lỗi (timeout / JSON / 429 / khác) | ____ | ____ |
| Token vào/ra trung bình mỗi SMS | ____ | ____ |
| Giá / 1M token (link) | 0 (local) | ____ |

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

- Qwen3.5 4B hay sai kiểu gì (kèm 2–3 `idx`), có hay bỏ sót URL không: ____
- GPT-OSS 20B hay sai kiểu gì (kèm 2–3 `idx`), thiếu screenshot có làm sai ca nào: ____
- Vấn đề lúc chạy: ____

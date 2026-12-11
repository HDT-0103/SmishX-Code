# Yêu cầu: xuất bộ D2 (300 SMS tiếng Việt) cho Lab 03 SmishX

> Copy toàn bộ phần dưới đường kẻ, dán cho AI bên đồ án có data.

---

Mình cần lấy từ data SMS của project này một **bộ đánh giá 300 SMS tiếng Việt** để dùng cho một project khác (đánh giá hệ thống phát hiện SMS lừa đảo SmishX bằng LLM, zero-shot, không train gì). File xuất ra phải **dùng được ngay, không phải chỉnh tay**. Làm đúng các yêu cầu sau.

## 1. Đầu ra (3 file, cùng một thư mục `d2_export/`)

1. `D2_dataset.csv`: data
2. `D2_README.md`: mô tả data (datasheet)
3. `make_d2.py`: script tạo ra `D2_dataset.csv` từ data gốc, chạy lại ra **đúng y hệt** file đó

## 2. Format `D2_dataset.csv` (bắt buộc đúng 100%)

- Encoding UTF-8, phân cách bằng dấu phẩy, có dòng header, quote theo chuẩn CSV (SMS có dấu phẩy hoặc xuống dòng phải được quote). Ghi bằng module `csv` của Python hoặc `pandas.to_csv(index=False)`.
- Đúng **10 cột, đúng thứ tự, đúng tên**:

```
id,SMS,label,if_URL,if_phone,source,collected_date,annotator_1,annotator_2,notes
```

| Cột | Quy định |
|---|---|
| `id` | `VN001` … `VN300`, duy nhất, không đổi giữa các lần chạy script |
| `SMS` | nội dung tin **gốc**, chỉ được che thông tin cá nhân (mục 4). Giữ nguyên dấu, lỗi chính tả, viết hoa, ký tự lạ, emoji, xuống dòng |
| `label` | **chỉ** một trong 3 giá trị viết thường: `safe`, `advertisement`, `scam` |
| `if_URL` | `1` nếu tin có link (kể cả link không có `http`, như `abc.vn/xyz`, `bit.ly/...`), ngược lại `0` |
| `if_phone` | `1` nếu tin có số điện thoại (kể cả số đã che thành `[PHONE]`), ngược lại `0` |
| `source` | tên ngắn của nguồn data gốc (ví dụ tên dataset công khai, hoặc `self_collected`) |
| `collected_date` | ngày/tháng thu thập nếu biết (`YYYY-MM-DD` hoặc `YYYY-MM`), không biết thì để trống |
| `annotator_1` | nhãn của người gán thứ nhất, **đã quy về** `safe`/`advertisement`/`scam`. Nếu data chỉ có 1 nhãn thì cột này = `label` |
| `annotator_2` | nhãn của người gán thứ hai nếu data thật sự có. **Không có thì để trống, không được tự bịa** |
| `notes` | ghi chú ngắn nếu cần (ví dụ "nhãn gốc: lừa đảo ngân hàng"), không thì để trống |

## 3. Cách chọn 300 SMS

1. **Quy nhãn gốc** về 3 nhãn trên, theo định nghĩa:
   - `scam`: lừa đảo, giả mạo (ngân hàng, giao hàng, cơ quan nhà nước, trúng thưởng, việc làm…), dụ bấm link, đòi OTP, mật khẩu hay chuyển tiền.
   - `advertisement`: quảng cáo hoặc khuyến mãi không lừa đảo (nhà mạng, cửa hàng, dịch vụ), kể cả spam quảng cáo.
   - `safe`: tin bình thường, giao dịch, OTP thật, thông báo thật, tin cá nhân.
   - Nhãn gốc nào không quy được rõ ràng thì **bỏ** khỏi tập chọn, và ghi vào README.
2. **Lọc trước khi lấy mẫu:**
   - Bỏ tin rỗng, tin chỉ có vài ký tự, tin không phải tiếng Việt (tin lẫn tiếng Anh vẫn giữ).
   - Bỏ trùng lặp: trùng y hệt, và trùng mẫu (cùng nội dung, chỉ khác số, link, tên). Nhận ra bằng cách chuẩn hoá: chữ thường, gộp khoảng trắng, thay mọi chuỗi số bằng `0`, thay mọi URL bằng `URL`. Mỗi nhóm trùng chỉ giữ 1 tin.
   - Đếm số tin bị bỏ ở từng bước để ghi vào README.
3. **Lấy mẫu phân tầng**, `random_state = 42`:
   - Mục tiêu **100 tin mỗi nhãn**. Lớp nào không đủ 100 thì lấy hết lớp đó, phần thiếu bù từ các lớp còn lại sao cho tổng vẫn là 300. Mỗi lớp tối thiểu 60 tin.
   - Trong mỗi nhãn, cố gắng để **khoảng 50% tin có URL** (nếu lớp đó có đủ tin có URL). Không đủ thì lấy hết tin có URL rồi bù bằng tin không có URL.
4. **Xáo trộn** thứ tự 300 tin (seed 42) rồi mới đánh `id` `VN001`…`VN300`, để các nhãn không nằm thành cụm.

## 4. Che thông tin cá nhân (chỉ khi đó là thông tin của người thật)

| Thông tin | Thay bằng |
|---|---|
| Số điện thoại cá nhân (`0xxxxxxxxx`, `+84…`, có dấu cách hay dấu chấm) | `[PHONE]` |
| Họ tên người nhận thật | `[NAME]` |
| Số tài khoản, số thẻ | `[ACCOUNT]` |
| Mã OTP / mã xác thực | `[OTP]` |
| Email cá nhân | `[EMAIL]` |

- **KHÔNG che URL, tên miền, tên thương hiệu, đầu số ngắn (ví dụ 9029, 1900xxxx), số hotline của doanh nghiệp.** Hệ thống cần các thông tin này để kiểm tra link và thương hiệu.
- **Không được sửa** bất kỳ phần nào khác của tin nhắn.

## 5. Không được làm

- Không mở, truy cập hay kiểm tra bất kỳ URL nào trong data (link lừa đảo có thể độc hại).
- Không dịch, không sửa chính tả, không thêm dấu.
- Không tự gán lại nhãn bằng model. Nhãn phải lấy từ data gốc (chỉ được quy đổi tên nhãn).
- Không lấy tin từ tập test hay tập train theo kiểu ưu tiên. Lấy từ toàn bộ data sau khi lọc. Nếu project gốc có chia train/test thì ghi vào README mỗi tin thuộc phần nào, bằng cách ghi vào cột `notes` (`split=train` / `split=test`).

## 6. Nội dung `D2_README.md`

1. Nguồn data gốc: tên, link nếu là dataset công khai, license, ai thu thập, thời gian thu thập.
2. Data gốc có bao nhiêu tin, những nhãn gì; **bảng quy đổi** nhãn gốc → `safe`/`advertisement`/`scam`.
3. Cách gán nhãn gốc: mấy người, có gán độc lập không, có số đo đồng thuận không (nếu biết).
4. Số tin bị bỏ ở từng bước lọc (rỗng, không phải tiếng Việt, trùng y hệt, trùng mẫu, nhãn không rõ).
5. Kết quả cuối: bảng số tin theo nhãn × có/không URL, và số tin có số điện thoại.
6. Quy tắc che thông tin đã áp dụng, và số tin đã bị che.
7. Lệnh chạy lại: `python make_d2.py --input <đường dẫn data gốc> --out D2_dataset.csv`.

## 7. Tự kiểm tra trước khi giao (in kết quả ra)

- [ ] Đúng 300 dòng data + 1 header, đúng 10 cột theo thứ tự ở mục 2
- [ ] `id` duy nhất, từ `VN001` đến `VN300`
- [ ] `label` chỉ có 3 giá trị; in số lượng từng nhãn
- [ ] `if_URL`, `if_phone` chỉ có `0`/`1`; in số tin có URL theo từng nhãn
- [ ] Không còn tin trùng (sau chuẩn hoá ở mục 3.2)
- [ ] Không còn số điện thoại 10–11 chữ số chưa che (regex `(\+?84|0)\d{9,10}`), trừ hotline doanh nghiệp. Nếu còn thì liệt kê `id` và lý do giữ
- [ ] Đọc lại file bằng `pandas.read_csv` thì ra đúng 300 dòng, không lỗi
- [ ] Chạy `make_d2.py` lần thứ hai ra file giống hệt (so hash)

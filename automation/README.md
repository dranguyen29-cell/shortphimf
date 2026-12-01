# Bộ Automation Test Game Minigame (Cocos Creator)

Bộ công cụ kiểm thử tự động (Automation Testing) dành cho game Minigame:
- **Web Game URL**: http://13.250.13.115:8088
- **Backend API**: http://13.250.13.115:5509
- **Google Sheet mẫu**: [Xem tại đây](https://docs.google.com/spreadsheets/d/1AB1PI1E85uD2zmDVXPxranagL5HxCh9gAlpUQH45DfE/edit?usp=sharing)

---

## 1. Cấu trúc thư mục

```
automation/
├── minigame_tester.py   # Script Python automation chính (hoặc nohu_tester.py)
├── run_test.bat         # File click đúp chuột chạy test tức thì
├── tokens.json          # Lưu trữ token các tài khoản test đã tạo
├── bao_cao_ket_qua.csv  # Báo cáo kết quả định dạng CSV
├── bao_cao_ket_qua.xlsx # Báo cáo kết quả định dạng Excel chuyên nghiệp
└── README.md            # Tài liệu hướng dẫn sử dụng
```

---

## 2. Tính năng chính

1. **Tự động đồng bộ số thứ tự (STT) từ Google Sheet**:
   - Tự động kết nối đọc Google Sheet của anh để xác định STT tiếp theo (dòng tiếp theo sau testr6 là STT 10).
2. **Tự động tạo tài khoản MỚI cho mỗi lần chạy**:
   - Bắt đầu tạo mới từ `testr9` trở đi. Mỗi lần mở tool chạy sẽ tự động tạo một tài khoản mới toanh (nhận đủ 10.000 điểm ban đầu), không dùng lại tài khoản cũ.
   - Các lần chạy tiếp theo tự động tăng số thứ tự (`testr10`, `testr11`, `testr12`,...) mà không cần nhập tay.
   - Nếu nick nào đã bị tạo trước trên server thì script tự động nhảy số tiếp theo để tạo thành công.
3. **Cơ chế quay chuẩn xác theo game**:
   - Mức cược `x1` (`bet=1`, 20 lines = 20 điểm/lượt quay).
   - Kiểm soát khoảng thời gian chờ (`SPIN_GAP` ~380ms) chuẩn xác theo engine Cocos, tránh lỗi Rate Limit `HTTP 429`.
   - 500 lượt quay hoàn tất nhanh chóng trong vòng **~3 phút**.
4. **Thu thập dữ liệu đầy đủ**:
   - Tiền ban đầu (ví dụ: `10.000` điểm).
   - Tiền lúc sau (số dư cuối cùng).
   - Tỉ lệ thắng/thua (% số ván có trúng thưởng).
   - Ghi nhận chi tiết: Nổ hũ (Jackpot), Vòng quay miễn phí (Free Spins).
5. **Xuất báo cáo 2 định dạng**:
   - Xuất file **Excel (.xlsx)** có định dạng màu sắc, căn lề và font chữ Arial theo chuẩn (Sheet name: *Báo Cáo Test Minigame*).
   - Xuất file **CSV (UTF-8 có BOM)** giúp mở bằng Excel tiếng Việt không bị lỗi font (chống mojibake), dễ dàng copy/paste vào Google Sheet.

---

## 3. Hướng dẫn sử dụng

### Cách 1: Chạy nhanh bằng 1 cú nhấp chuột (Khuyên dùng)
- Nhấp đúp vào file `run_test.bat`.
- Hệ thống sẽ tự động chạy 500 lượt quay với mức cược `x1` và in báo cáo ngay trên màn hình.

### Cách 2: Chạy qua dòng lệnh (Command Line)

```powershell
# Chạy mặc định: cược x1, quay 500 lần, tự động tìm tài khoản từ testr7 trở đi
python minigame_tester.py

# Tùy chỉnh số lượt quay (ví dụ: 100 lần)
python minigame_tester.py --spins 100

# Tùy chỉnh mức cược (ví dụ: x5 hoặc x10)
python minigame_tester.py --bet 5 --spins 200

# Chạy với user cụ thể (nếu đã có token)
python minigame_tester.py --user testr7 --token <token_cua_testr7>

# Chạy tự động nhiều user liên tiếp (ví dụ 3 user)
python minigame_tester.py --count 3 --bet 1

# Chạy combo 3 user với 3 mức cược x1, x5, x10
python minigame_tester.py --bets 1,5,10 --spins 500
```

---

## 4. Tự động ghi (note) kết quả vào Google Sheet

Để tool tự động note kết quả trực tiếp lên Google Sheet mỗi khi chạy xong:
1. Mở file [google_apps_script.js](file:///c:/Users/Admin/OneDrive/Desktop/Freelance/automation/google_apps_script.js).
2. Mở link Google Sheet: `https://docs.google.com/spreadsheets/d/1AB1PI1E85uD2zmDVXPxranagL5HxCh9gAlpUQH45DfE/edit`
3. Vào menu: **Tiện ích mở rộng (Extensions)** -> **Apps Script**.
4. Dán mã trong `google_apps_script.js` vào (đã hỗ trợ 9 cột gồm cột *Tổng thắng/thua trong ngày*) và bấm **Triển khai (Deploy)** -> **Quản lý bản triển khai (Manage deployments)**:
   - Bấm biểu tượng cây bút **Chỉnh sửa (Edit)** -> Phiên bản: **Phiên bản mới (New version)**
   - Ai có quyền truy cập (Who has access): **Bất kỳ ai (Anyone)**
   - Bấm **Triển khai (Deploy)**
5. Sao chép URL Web App nhận được và dán vào file [config.json](file:///c:/Users/Admin/OneDrive/Desktop/Freelance/automation/config.json).

---

## 5. Định dạng báo cáo xuất ra (Chuẩn 9 cột)

Báo cáo xuất ra chuẩn 100% theo các cột của Google Sheet:

| STT | User | Số trận | Mức cược | Tiền ban đầu | Tiền lúc sau | Tỉ lệ (thắng/thua) | Tổng thắng/thua trong ngày | Thời gian |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 35 | testr32 | 500 | x1 | 10.000 | 8.874 | 57.0% | | 09/11/2026 |
| 35 | testr33 | 500 | x5 | 10.000 | 14.720 | 62.4% | | 09/11/2026 |
| 35 | testr34 | 500 | x10 | 10.000 | 20.130 | 59.6% | +13.724 | 09/11/2026 |

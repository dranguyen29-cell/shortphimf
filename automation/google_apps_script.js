/**
 * GOOGLE APPS SCRIPT CHO GOOGLE SHEET AUTOMATION TEST MINIGAME
 * Sheet URL: https://docs.google.com/spreadsheets/d/1AB1PI1E85uD2zmDVXPxranagL5HxCh9gAlpUQH45DfE/edit
 * 
 * HƯỚNG DẪN 3 BƯỚC THIẾT LẬP (MẤT 1 PHÚT):
 * 1. Mở link Google Sheet trên trình duyệt.
 * 2. Trên thanh menu, chọn: Tiện ích mở rộng (Extensions) -> Apps Script.
 * 3. Xóa hết code trong trình soạn thảo, copy toàn bộ đoạn mã bên dưới dán vào.
 * 4. Bấm "Triển khai" (Deploy) ở góc trên bên phải -> Chọn "Tùy chọn triển khai mới" (New deployment).
 *    - Chọn loại: "Ứng dụng web" (Web app)
 *    - Mô tả: Tool test minigame
 *    - Thực thi dưới dạng (Execute as): "Tôi" (Me)
 *    - Ai có quyền truy cập (Who has access): Chọn "Bất kỳ ai" (Anyone)
 * 5. Bấm "Triển khai" (Deploy) -> Bấm "Ủy quyền truy cập" (Authorize access) bằng tài khoản Google của anh.
 * 6. Copy link "URL ứng dụng web" (có dạng: https://script.google.com/macros/s/.../exec)
 *    và dán vào file: automation/config.json tại trường "google_sheet_webhook_url".
 */

function doPost(e) {
  try {
    var ss = SpreadsheetApp.getActiveSpreadsheet();
    var sheet = ss.getActiveSheet();
    var data = JSON.parse(e.postData.contents);
    var action = data.action || "append_row";

    // --- CHẾ ĐỘ 1: TỰ ĐỘNG CẬP NHẬT DÒNG TỔNG KẾT NGÀY ---
    if (action === "update_daily_summary") {
      var dateStr = data.date || "";
      var label = data.label || ("TỔNG NGÀY " + dateStr);
      var totalVal = Number(data.daily_total) || 0;

      // Xóa dòng tổng cũ của cùng ngày (nếu đã tồn tại từ đợt chạy trước trong ngày)
      var lastRow = sheet.getLastRow();
      for (var r = lastRow; r >= 2; r--) {
        var cellB = String(sheet.getRange(r, 2).getValue()).trim();
        if (cellB === label) {
          sheet.deleteRow(r);
        }
      }

      // Thêm dòng tổng mới xuống cuối bảng
      sheet.appendRow(["", label, "", "", "", "", "", totalVal, dateStr]);
      var summaryRow = sheet.getLastRow();

      // Định dạng nổi bật cho dòng TỔNG NGÀY
      var rowRange = sheet.getRange(summaryRow, 1, 1, 9);
      rowRange.setBackground("#FFF2CC");
      rowRange.setFontWeight("bold");

      var totalCell = sheet.getRange(summaryRow, 8);
      totalCell.setNumberFormat("+#,##0;-#,##0;0");
      totalCell.setFontColor(totalVal >= 0 ? "#008000" : "#C00000");

      return ContentService.createTextOutput(JSON.stringify({
        status: "success",
        message: "Đã cập nhật dòng " + label + ": " + totalVal
      })).setMimeType(ContentService.MimeType.JSON);
    }

    // --- CHẾ ĐỘ 2: THÊM DÒNG KẾT QUẢ USER MỚI ---
    // Nếu dòng cuối đang là dòng TỔNG NGÀY của hôm nay -> xóa tạm để chèn user lên trên
    var dateTime = data.time || "";
    var expectedLabel = "TỔNG NGÀY " + dateTime;
    var curLastRow = sheet.getLastRow();
    if (curLastRow >= 2 && dateTime) {
      var lastCellB = String(sheet.getRange(curLastRow, 2).getValue()).trim();
      if (lastCellB === expectedLabel) {
        sheet.deleteRow(curLastRow);
      }
    }

    // Chuyển các cột tiền về dạng số thuần (tránh lỗi #ERROR! khi có dấu + ở đầu)
    var initialVal = (data.initial !== undefined && data.initial !== "" && !isNaN(Number(data.initial))) ? Number(data.initial) : (data.initial || "");
    var finalVal = (data.final !== undefined && data.final !== "" && !isNaN(Number(data.final))) ? Number(data.final) : (data.final || "");
    var diffVal = (data.daily_total !== undefined && data.daily_total !== "" && !isNaN(Number(data.daily_total))) ? Number(data.daily_total) : (data.daily_total || "");

    // Thêm dòng kết quả mới vào cuối sheet (chuẩn 9 cột theo mẫu Google Sheet)
    // 1: STT | 2: User | 3: Số trận | 4: Mức cược | 5: Tiền ban đầu | 6: Tiền lúc sau | 7: Tỉ lệ | 8: Tổng thắng/thua trong ngày | 9: Thời gian
    sheet.appendRow([
      data.stt !== undefined && data.stt !== null ? data.stt : "",
      data.user || "",
      data.spins !== undefined && data.spins !== null ? data.spins : "",
      data.bet || "",
      initialVal,
      finalVal,
      data.rate || "",
      diffVal,
      dateTime
    ]);

    // Format hiển thị số đẹp cho dòng vừa thêm (có phân cách hàng nghìn & màu xanh/đỏ)
    var newRow = sheet.getLastRow();
    sheet.getRange(newRow, 5, 1, 2).setNumberFormat("#,##0");
    if (typeof diffVal === "number") {
      var diffCell = sheet.getRange(newRow, 8);
      diffCell.setNumberFormat("+#,##0;-#,##0;0");
      diffCell.setFontColor(diffVal > 0 ? "#008000" : (diffVal < 0 ? "#C00000" : "#000000"));
    }

    return ContentService.createTextOutput(JSON.stringify({
      status: "success",
      message: "Đã thêm dòng mới cho user " + data.user
    })).setMimeType(ContentService.MimeType.JSON);

  } catch (err) {
    return ContentService.createTextOutput(JSON.stringify({
      status: "error",
      message: err.toString()
    })).setMimeType(ContentService.MimeType.JSON);
  }
}

function doGet(e) {
  return ContentService.createTextOutput("Webhook Google Apps Script Minigame Tester dang hoat dong binh thuong!");
}


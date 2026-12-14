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

    // --- CHẾ ĐỘ 1: TỰ ĐỘNG NOTE TỔNG THẮNG/THUA VÀO CỘT 8 CỦA DÒNG CUỐI CÙNG TRONG NGÀY ---
    if (action === "update_daily_summary") {
      var dateStr = String(data.date || "").trim();
      var label = data.label || ("TỔNG NGÀY " + dateStr);
      var totalVal = Number(data.daily_total) || 0;

      // Dọn dẹp dòng TỔNG NGÀY cũ (nếu còn sót từ phiên bản trước)
      var lastRow = sheet.getLastRow();
      for (var r = lastRow; r >= 2; r--) {
        var cellB = String(sheet.getRange(r, 2).getDisplayValue()).trim();
        if (cellB === label) {
          sheet.deleteRow(r);
        }
      }

      // Tìm tất cả các dòng thuộc ngày dateStr (dùng getDisplayValue để tránh lỗi Date object)
      lastRow = sheet.getLastRow();
      var matchingRows = [];
      for (var i = 2; i <= lastRow; i++) {
        var rowDate = String(sheet.getRange(i, 9).getDisplayValue()).trim();
        if (dateStr && rowDate === dateStr) {
          matchingRows.push(i);
        }
      }

      if (matchingRows.length === 0) {
        return ContentService.createTextOutput(JSON.stringify({
          status: "warning",
          message: "Không tìm thấy dòng nào thuộc ngày " + dateStr
        })).setMimeType(ContentService.MimeType.JSON);
      }

      // Xóa giá trị cột 8 ở các dòng trước đó trong cùng ngày (chỉ giữ note tổng ở dòng cuối cùng của ngày)
      for (var j = 0; j < matchingRows.length - 1; j++) {
        sheet.getRange(matchingRows[j], 8).setValue("");
      }

      // Ghi tổng thắng/thua cả ngày vào cột 8 của dòng cuối cùng thuộc ngày đó
      var targetRow = matchingRows[matchingRows.length - 1];
      var totalCell = sheet.getRange(targetRow, 8);
      totalCell.setValue(totalVal);
      totalCell.setNumberFormat("#,##0");

      return ContentService.createTextOutput(JSON.stringify({
        status: "success",
        message: "Đã note tổng ngày " + dateStr + " (" + totalVal + ") vào dòng " + targetRow
      })).setMimeType(ContentService.MimeType.JSON);
    }

    // --- CHẾ ĐỘ 2: THÊM DÒNG KẾT QUẢ USER MỚI ---
    // Nếu dòng cuối đang là dòng TỔNG NGÀY cũ -> xóa để không bị lệch bảng
    var dateTime = String(data.time || "").trim();
    var expectedLabel = "TỔNG NGÀY " + dateTime;
    var curLastRow = sheet.getLastRow();
    if (curLastRow >= 2 && dateTime) {
      var lastCellB = String(sheet.getRange(curLastRow, 2).getDisplayValue()).trim();
      if (lastCellB === expectedLabel) {
        sheet.deleteRow(curLastRow);
      }
    }

    // Chuyển các cột tiền về dạng số thuần (tránh lỗi #ERROR! khi có dấu + ở đầu)
    var initialVal = (data.initial !== undefined && data.initial !== "" && !isNaN(Number(data.initial))) ? Number(data.initial) : (data.initial || "");
    var finalVal = (data.final !== undefined && data.final !== "" && !isNaN(Number(data.final))) ? Number(data.final) : (data.final || "");
    var hasDiffVal = (data.daily_total !== undefined && data.daily_total !== null && String(data.daily_total).trim() !== "" && !isNaN(Number(data.daily_total)));
    var diffVal = hasDiffVal ? Number(data.daily_total) : "";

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

    // Format hiển thị số đẹp cho dòng vừa thêm
    var newRow = sheet.getLastRow();
    sheet.getRange(newRow, 5, 1, 2).setNumberFormat("#,##0");
    if (hasDiffVal) {
      sheet.getRange(newRow, 8).setNumberFormat("#,##0");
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


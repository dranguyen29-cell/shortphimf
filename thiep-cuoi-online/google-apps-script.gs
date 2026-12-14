/**
 * Google Apps Script — Nhận lời chúc & RSVP từ Thiệp Cưới Online
 * Spreadsheet: https://docs.google.com/spreadsheets/d/1LPplRnghjZ7efsDMJyEe2r225BvilkP1FGWmDOxO3pA/edit?gid=0#gid=0
 *
 * HƯỚNG DẪN CÀI ĐẶT (1 lần duy nhất, ~30 giây):
 * 1. Mở link Google Sheet ở trên -> menu "Tiện ích mở rộng" (Extensions) -> "Apps Script".
 * 2. Xóa code mẫu trong Code.gs, dán toàn bộ nội dung file này vào rồi bấm Lưu (Ctrl+S).
 * 3. Bấm "Triển khai" (Deploy) -> "Tạo bản triển khai mới" (New deployment).
 * 4. Chọn loại: "Ứng dụng web" (Web app):
 *    - Thực thi dưới dạng (Execute as): Tôi (Me)
 *    - Người có quyền truy cập (Who has access): Bất kỳ ai (Anyone)
 * 5. Bấm Triển khai -> Cấp quyền -> Copy đường dẫn Web App (có đuôi /exec).
 * 6. Dán đường dẫn đó vào biến RSVP_SHEET_WEBAPP_URL trong file index.html.
 */

const SPREADSHEET_ID = '1LPplRnghjZ7efsDMJyEe2r225BvilkP1FGWmDOxO3pA';
const TARGET_GID = 0;

function getTargetSheet_() {
  const ss = SpreadsheetApp.openById(SPREADSHEET_ID);
  const sheets = ss.getSheets();
  const matched = sheets.find((s) => s.getSheetId() === TARGET_GID);
  return matched || sheets[0];
}

function ensureHeaderRow_(sheet) {
  if (sheet.getLastRow() > 0) return;
  const headers = [
    'Thời gian gửi',
    'Tên khách',
    'Lời chúc'
  ];
  sheet.appendRow(headers);
  const headerRange = sheet.getRange(1, 1, 1, headers.length);
  headerRange.setFontWeight('bold');
  headerRange.setBackground('#f3f5ee');
  sheet.setFrozenRows(1);
}

function parsePayload_(e) {
  const params = (e && e.parameter) ? Object.assign({}, e.parameter) : {};
  if (Object.keys(params).length > 0) {
    return params;
  }
  if (e && e.postData && e.postData.contents) {
    try {
      return JSON.parse(e.postData.contents);
    } catch (_) {
      return {};
    }
  }
  return {};
}

function doGet() {
  return ContentService
    .createTextOutput('RSVP Wedding Sheet API is running.')
    .setMimeType(ContentService.MimeType.TEXT);
}

function doPost(e) {
  const lock = LockService.getScriptLock();
  lock.waitLock(10000);
  try {
    const data = parsePayload_(e);
    const sheet = getTargetSheet_();
    ensureHeaderRow_(sheet);

    const nowVn = Utilities.formatDate(new Date(), 'Asia/Ho_Chi_Minh', 'dd/MM/yyyy HH:mm:ss');
    const submittedAt = (data.submittedAt || '').toString().trim() || nowVn;
    const name = (data.name || '').toString().trim() || 'Bạn phương xa';
    const message = (data.message || '').toString().trim();

    sheet.appendRow([submittedAt, name, message]);

    return ContentService
      .createTextOutput(JSON.stringify({ ok: true }))
      .setMimeType(ContentService.MimeType.JSON);
  } catch (err) {
    return ContentService
      .createTextOutput(JSON.stringify({ ok: false, error: String(err) }))
      .setMimeType(ContentService.MimeType.JSON);
  } finally {
    lock.releaseLock();
  }
}

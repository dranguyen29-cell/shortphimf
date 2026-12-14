# -*- coding: utf-8 -*-
"""
Script Automation Test Game Minigame
Web Game: http://13.250.13.115:8088
Backend API: http://13.250.13.115:5509

Mục đích:
- Tự động tạo tài khoản MỚI từ testr9 trở đi cho mỗi lần chạy (luôn tạo tài khoản mới, xóa cache cũ).
- Thực hiện quay tự động với mức cược chỉ định (mặc định x1, 500 lượt).
- Thu thập toàn bộ số liệu: Tiền ban đầu, Tiền lúc sau, Số trận thắng, Tỉ lệ thắng/thua, Jackpot, Free spin.
- Xuất báo cáo chuẩn định dạng theo đúng mẫu Google Sheet:
  Link mẫu: https://docs.google.com/spreadsheets/d/1AB1PI1E85uD2zmDVXPxranagL5HxCh9gAlpUQH45DfE/edit?usp=sharing
"""

import os
import sys
import json
import time
import datetime
import argparse
import urllib.request
import urllib.error
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side

# Thiết lập encoding UTF-8 cho console
if sys.stdout.encoding != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

# --- CẤU HÌNH HỆ THỐNG ---
BASE_URL = "http://13.250.13.115:5509"
SHEET_CSV_URL = "https://docs.google.com/spreadsheets/d/1AB1PI1E85uD2zmDVXPxranagL5HxCh9gAlpUQH45DfE/export?format=csv"
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_FILE = os.path.join(SCRIPT_DIR, "config.json")
TOKENS_FILE = os.path.join(SCRIPT_DIR, "tokens.json")
REPORT_CSV = os.path.join(SCRIPT_DIR, "bao_cao_ket_qua.csv")
REPORT_XLSX = os.path.join(SCRIPT_DIR, "bao_cao_ket_qua.xlsx")

HEADERS_ORDER = [
    "STT",
    "User",
    "Số trận",
    "Mức cược",
    "Tiền ban đầu",
    "Tiền lúc sau",
    "Tỉ lệ (thắng/thua)",
    "Tổng thắng/thua trong ngày",
    "Thời gian"
]

def load_saved_tokens():
    """Tải token đã lưu để tái sử dụng tài khoản"""
    if os.path.exists(TOKENS_FILE):
        try:
            with open(TOKENS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}

def save_token(name, token):
    """Lưu token vào file tokens.json"""
    tokens = load_saved_tokens()
    tokens[name] = token
    with open(TOKENS_FILE, "w", encoding="utf-8") as f:
        json.dump(tokens, f, indent=2, ensure_ascii=False)

def api_request(endpoint, payload=None):
    """Gửi HTTP request đến backend game API"""
    url = f"{BASE_URL}{endpoint}"
    data = json.dumps(payload).encode("utf-8") if payload else None
    headers = {"Content-Type": "application/json"}
    req = urllib.request.Request(url, data=data, headers=headers)
    
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="ignore")
        return {"_error": True, "status": e.code, "body": body}
    except Exception as e:
        return {"_error": True, "status": 0, "body": str(e)}

def load_config():
    """Tải cấu hình từ config.json"""
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}

def is_summary_row(row_parts):
    """Kiểm tra xem một dòng dữ liệu có phải là dòng tổng kết ngày hay không"""
    if not row_parts:
        return False
    col0 = str(row_parts[0]).strip().upper() if len(row_parts) > 0 else ""
    col1 = str(row_parts[1]).strip().upper() if len(row_parts) > 1 else ""
    return col0.startswith("TỔNG") or col1.startswith("TỔNG NGÀY") or col1.startswith("TỔNG KẾT")

def send_to_google_sheet(stats, webhook_url=None):
    """Gửi trực tiếp dòng kết quả lên Google Sheet qua Apps Script Webhook (dạng số chuẩn, tránh lỗi #ERROR!)"""
    if not webhook_url:
        cfg = load_config()
        webhook_url = cfg.get("google_sheet_webhook_url", "").strip()

    if not webhook_url:
        print(" -> [Google Sheet] Chưa cài đặt webhook URL trong config.json (đã lưu vào CSV & Excel cục bộ).")
        return False

    raw_daily_total = stats.get("Tổng thắng/thua trong ngày", "")
    daily_total_payload = "" if str(raw_daily_total).strip() == "" else parse_number_clean(raw_daily_total)

    payload = {
        "action": "append_row",
        "stt": stats.get("STT"),
        "user": stats.get("User"),
        "spins": stats.get("Số trận"),
        "bet": stats.get("Mức cược"),
        "initial": stats.get("_raw_initial", parse_number_clean(stats.get("Tiền ban đầu"))),
        "final": stats.get("_raw_final", parse_number_clean(stats.get("Tiền lúc sau"))),
        "rate": stats.get("Tỉ lệ (thắng/thua)"),
        "daily_total": daily_total_payload,
        "time": stats.get("Thời gian")
    }

    try:
        try:
            import requests
            resp = requests.post(webhook_url, json=payload, timeout=20)
            if resp.status_code == 200:
                print(f" -> [THÀNH CÔNG] Đã tự động note kết quả vào Google Sheet! ({resp.text.strip()})")
                return True
            elif resp.status_code == 403:
                print(" -> [CẢNH BÁO Google Sheet 403]: Quyền truy cập Web App đang bị chặn. Vui lòng mở Apps Script -> Quản lý bản triển khai (Manage deployments) -> Chỉnh sửa -> Chọn Ai có quyền truy cập: 'Bất kỳ ai' (Anyone).")
                return False
            else:
                print(f" -> [CẢNH BÁO] Google Sheet phản hồi mã {resp.status_code}: {resp.text[:200]}")
                return False
        except ImportError:
            data = json.dumps(payload).encode("utf-8")
            req = urllib.request.Request(
                webhook_url,
                data=data,
                headers={"Content-Type": "application/json"}
            )
            with urllib.request.urlopen(req, timeout=20) as resp:
                resp_text = resp.read().decode("utf-8", errors="ignore")
                print(f" -> [THÀNH CÔNG] Đã tự động note kết quả vào Google Sheet! ({resp_text.strip()})")
                return True
    except Exception as e:
        print(f" -> [CẢNH BÁO] Không thể gửi kết quả lên Google Sheet: {e}")
        return False

def send_daily_summary_to_google_sheet(today_str, daily_profit_loss, webhook_url=None):
    """Gửi yêu cầu tự động cập nhật dòng TỔNG NGÀY ở cuối Google Sheet"""
    if not webhook_url:
        cfg = load_config()
        webhook_url = cfg.get("google_sheet_webhook_url", "").strip()

    if not webhook_url:
        return False

    payload = {
        "action": "update_daily_summary",
        "date": today_str,
        "daily_total": int(round(daily_profit_loss)),
        "label": f"TỔNG NGÀY {today_str}"
    }

    try:
        try:
            import requests
            resp = requests.post(webhook_url, json=payload, timeout=20)
            if resp.status_code == 200:
                print(f" -> [THÀNH CÔNG] Đã tự động cập nhật dòng TỔNG NGÀY ({format_profit_loss(daily_profit_loss)}) trên Google Sheet! ({resp.text.strip()})")
                return True
            else:
                print(f" -> [CẢNH BÁO] Không thể cập nhật dòng TỔNG NGÀY (mã {resp.status_code}): {resp.text[:200]}")
                return False
        except ImportError:
            data = json.dumps(payload).encode("utf-8")
            req = urllib.request.Request(
                webhook_url,
                data=data,
                headers={"Content-Type": "application/json"}
            )
            with urllib.request.urlopen(req, timeout=20) as resp:
                resp_text = resp.read().decode("utf-8", errors="ignore")
                print(f" -> [THÀNH CÔNG] Đã tự động cập nhật dòng TỔNG NGÀY ({format_profit_loss(daily_profit_loss)}) trên Google Sheet! ({resp_text.strip()})")
                return True
    except Exception as e:
        print(f" -> [CẢNH BÁO] Không thể cập nhật dòng TỔNG NGÀY lên Google Sheet: {e}")
        return False

def fetch_existing_sheet_data():
    """Tải dữ liệu hiện tại từ Google Sheet để tính chính xác STT tiếp theo (bỏ qua dòng TỔNG NGÀY)"""
    print("[1/5] Đang kiểm tra dữ liệu hiện tại từ Google Sheet...")
    existing_rows = []
    try:
        req = urllib.request.Request(SHEET_CSV_URL, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            csv_text = resp.read().decode("utf-8", errors="ignore")
            lines = [l.strip() for l in csv_text.splitlines() if l.strip()]
            for line in lines[1:]:  # Bỏ qua header
                parts = [p.strip().strip('"') for p in line.split(",")]
                # Bỏ qua dòng tổng kết ngày để không ảnh hưởng STT và tính toán
                if is_summary_row(parts):
                    continue
                # Lấy tất cả dòng có dữ liệu thực tế (bất kể cột STT có trống hay không)
                if parts and any(part for part in parts):
                    existing_rows.append(parts)
        print(f" -> Đã đọc thành công {len(existing_rows)} dòng dữ liệu từ Google Sheet.")
    except Exception as e:
        print(f" -> Không thể kết nối Google Sheet trực tiếp ({e}), sử dụng STT cục bộ.")
    return existing_rows

def calculate_next_stt(existing_rows):
    """Tính STT tiếp theo chuẩn xác dựa trên dữ liệu Google Sheet và CSV cục bộ (chống trùng lặp do cache)"""
    max_num = 0
    total_count = 0

    if existing_rows:
        for r in existing_rows:
            if r and r[0].strip().isdigit():
                max_num = max(max_num, int(r[0].strip()))
        total_count = max(total_count, len(existing_rows))

    # Quét thêm file CSV cục bộ để lấy STT lớn nhất phòng khi Google Sheet bị cache trễ
    if os.path.exists(REPORT_CSV):
        try:
            with open(REPORT_CSV, "r", encoding="utf-8-sig") as f:
                local_lines = [l.strip() for l in f if l.strip()]
                for l in local_lines[1:]:
                    p = l.split(",")
                    if p and p[0].strip().isdigit():
                        max_num = max(max_num, int(p[0].strip()))
                total_count = max(total_count, len(local_lines) - 1)
        except Exception:
            pass

    return max(max_num + 1, total_count + 1, 1)

def parse_number_clean(val):
    """Chuyển chuỗi số dạng '10.000', '8.874', '630', 10000 thành int"""
    if val is None or val == "":
        return 0
    if isinstance(val, (int, float)):
        return int(round(val))
    s = str(val).strip().replace(".", "").replace(",", "").replace("+", "").replace(" ", "")
    try:
        return int(s)
    except Exception:
        return 0

def format_profit_loss(val):
    """Format số tiền thắng/thua: +13.724, -2.475, 0"""
    if val is None or val == "":
        return ""
    try:
        num = int(round(val)) if isinstance(val, (int, float)) else int(round(float(str(val).replace(".", "").replace(",", ""))))
        formatted = format_number(abs(num))
        if num > 0:
            return f"+{formatted}"
        elif num < 0:
            return f"-{formatted}"
        else:
            return "0"
    except Exception:
        return str(val)

def calculate_daily_profit_loss(existing_rows, today_str, session_stats_list=None):
    """
    Tính tổng thắng/thua trong ngày hôm nay:
    Tổng (Tiền lúc sau - Tiền ban đầu) của tất cả user đã chạy trong ngày hôm nay.
    """
    total_diff = 0
    seen_users = set()

    # 1. Quét từ dữ liệu sheet trực tuyến
    if existing_rows:
        for r in existing_rows:
            if not r or len(r) < 6:
                continue
            if any(today_str in str(part) for part in r):
                user = str(r[1]).strip() if len(r) > 1 else ""
                init_val = parse_number_clean(r[4])
                final_val = parse_number_clean(r[5])
                diff = final_val - init_val
                if user and user not in seen_users:
                    total_diff += diff
                    seen_users.add(user)

    # 2. Quét thêm từ CSV cục bộ (nếu sheet chưa kịp cập nhật hoặc có dòng mới)
    if os.path.exists(REPORT_CSV):
        try:
            with open(REPORT_CSV, "r", encoding="utf-8-sig") as f:
                lines = [l.strip() for l in f if l.strip()]
                for l in lines[1:]:
                    parts = [p.strip().strip('"') for p in l.split(",")]
                    if any(today_str in str(p) for p in parts) and len(parts) >= 6:
                        user = parts[1]
                        if user not in seen_users:
                            init_val = parse_number_clean(parts[4])
                            final_val = parse_number_clean(parts[5])
                            diff = final_val - init_val
                            total_diff += diff
                            seen_users.add(user)
        except Exception:
            pass

    # 3. Quét thêm từ các user vừa chạy trong phiên hiện tại (nếu chưa có trong seen_users)
    if session_stats_list:
        for s in session_stats_list:
            user = s.get("User")
            if user and user not in seen_users:
                diff = s.get("_diff", 0)
                total_diff += diff
                seen_users.add(user)

    return total_diff

def get_next_account_number(start_prefix="testr", default_start=9):
    """Xác định số thứ tự tài khoản mới tiếp theo dựa trên các tài khoản đã tạo trước đó"""
    tokens = load_saved_tokens()
    max_num = default_start - 1
    for name in tokens.keys():
        if name.startswith(start_prefix):
            suffix = name[len(start_prefix):]
            if suffix.isdigit():
                max_num = max(max_num, int(suffix))
    return max(default_start, max_num + 1)

def create_new_test_user(start_prefix="testr", start_num=9):
    """Mỗi lần chạy tạo một tài khoản mới toanh (không tái sử dụng tài khoản cũ) bắt đầu từ start_num (vd testr9)"""
    next_num = get_next_account_number(start_prefix=start_prefix, default_start=start_num)
    current_num = max(start_num, next_num)
    
    print(f"[2/5] Đang khởi tạo tài khoản kiểm thử MỚI (bắt đầu từ {start_prefix}{current_num})...")
    
    while current_num < 10000:
        username = f"{start_prefix}{current_num}"
        
        # Luôn đăng ký tài khoản mới toanh
        res = api_request("/api/join", {"name": username})
        if not res.get("_error"):
            token = res["token"]
            save_token(username, token)
            print(f" -> Tạo MỚI thành công tài khoản: {username} (Số dư ban đầu: {format_number(res.get('balance'))} điểm)")
            return username, token, res
        else:
            err_body = str(res.get("body", ""))
            if "tạo đủ tài khoản" in err_body or "đủ tài khoản" in err_body:
                print(f"\n[THÔNG BÁO TỪ SERVER]: {err_body}")
                print(" -> Máy/IP hiện tại đã đạt giới hạn số lượng tài khoản được tạo mới trong ngày.")
                raise RuntimeError(f"Server thông báo: {err_body}")
            elif "Biệt danh này đã có người dùng" in err_body or "already" in err_body.lower() or res.get("status") == 400:
                print(f" -> Biệt danh '{username}' đã được đăng ký trước đó. Đang tự động chuyển sang tài khoản tiếp theo...")
                current_num += 1
                continue
            else:
                print(f" -> Lỗi khi tạo tài khoản {username}: {err_body}")
                current_num += 1
                time.sleep(0.5)

    raise RuntimeError("Không thể tìm hoặc tạo tài khoản mới khả dụng!")

# Giữ alias tương thích
get_or_create_user = create_new_test_user

def format_number(val):
    """Format số theo chuẩn Việt Nam (phân cách hàng nghìn bằng dấu chấm)"""
    if val is None:
        return ""
    try:
        return f"{int(round(val)):,}".replace(",", ".")
    except Exception:
        return str(val)

def run_automation_test(username, token, initial_balance, total_spins=500, bet_multiplier=1):
    """Thực thi chuỗi quay tự động và thu thập số liệu thống kê chi tiết"""
    print(f"\n[3/5] BẮT ĐẦU CHẠY QUAY TỰ ĐỘNG:")
    print(f" - Tài khoản      : {username}")
    print(f" - Mức cược       : x{bet_multiplier} (bet={bet_multiplier})")
    print(f" - Số trận kế hoạch: {total_spins} lượt")
    print(f" - Tiền ban đầu   : {format_number(initial_balance)} điểm\n")

    current_balance = initial_balance
    total_played = 0
    total_wins_count = 0        # Số trận có tiền thưởng (>0)
    total_profit_wins_count = 0 # Số trận có lời (thắng >= chi phí cược)
    total_won_amount = 0
    total_jackpot_count = 0
    total_free_spins_count = 0

    cost_per_spin = 20 * bet_multiplier  # 20 lines x bet

    start_time = time.time()

    for i in range(1, total_spins + 1):
        if current_balance < cost_per_spin:
            print(f"\n[CẢNH BÁO] Số dư ({current_balance}) không đủ cược mức {cost_per_spin}. Dừng ở lượt {i-1}!")
            break

        # Cooldown giữa các lượt quay (SPIN_GAP tối thiểu 300ms)
        time.sleep(0.38)

        spin_res = api_request("/api/spin", {"token": token, "bet": bet_multiplier})

        if spin_res.get("_error"):
            # Nếu gặp 429 Too Many Requests -> sleep thêm rồi thử lại lượt đó
            if spin_res.get("status") == 429:
                time.sleep(0.8)
                spin_res = api_request("/api/spin", {"token": token, "bet": bet_multiplier})
                if spin_res.get("_error"):
                    print(f"Lượt {i}: Lỗi API ({spin_res.get('body')}), bỏ qua.")
                    continue
            else:
                print(f"Lượt {i}: Lỗi ({spin_res.get('body')})")
                continue

        total_played += 1
        win_amount = spin_res.get("total", 0)
        current_balance = spin_res.get("balance", current_balance)
        total_won_amount += win_amount

        is_win = win_amount > 0
        if is_win:
            total_wins_count += 1
        if win_amount >= cost_per_spin:
            total_profit_wins_count += 1

        if spin_res.get("jackpotHit"):
            total_jackpot_count += 1
            print(f" >>> [NỔ HŨ - JACKPOT] Lượt {i}: Ăn {spin_res.get('jackpot', 0):,} điểm! <<<")

        free_spins_awarded = spin_res.get("freeSpins", 0)
        if free_spins_awarded > 0:
            total_free_spins_count += free_spins_awarded

        # In tiến trình mỗi 25 lượt hoặc khi thắng lớn
        if i % 25 == 0 or i == total_spins or win_amount >= cost_per_spin * 5:
            win_rate = (total_wins_count / total_played) * 100 if total_played > 0 else 0
            elapsed = time.time() - start_time
            speed = total_played / elapsed if elapsed > 0 else 0
            sys.stdout.write(
                f"\rĐã quay: {total_played:3d}/{total_spins} | "
                f"Số dư: {format_number(current_balance):>7} | "
                f"Số trận thắng: {total_wins_count:3d} ({win_rate:5.1f}%) | "
                f"Tốc độ: {speed:3.1f} spin/s"
            )
            sys.stdout.flush()

    print("\n\n[4/5] QUAY TỰ ĐỘNG HOÀN TẤT!")

    final_win_rate = (total_wins_count / total_played) * 100 if total_played > 0 else 0
    today_str = datetime.date.today().strftime("%d/%m/%Y")

    stats = {
        "User": username,
        "Số trận": total_played,
        "Mức cược": f"x{bet_multiplier}",
        "Tiền ban đầu": format_number(initial_balance),
        "Tiền lúc sau": format_number(current_balance),
        "Tỉ lệ (thắng/thua)": f"{final_win_rate:.1f}%",
        "Thời gian": today_str,
        # Chi tiết mở rộng
        "_raw_initial": initial_balance,
        "_raw_final": current_balance,
        "_diff": current_balance - initial_balance,
        "_wins_count": total_wins_count,
        "_jackpot_count": total_jackpot_count,
        "_free_spins_count": total_free_spins_count
    }

    return stats

def save_and_append_reports(stats, next_stt, webhook_url=None):
    """Lưu và đồng bộ kết quả vào cả CSV, Excel (XLSX) và Google Sheet trực tiếp (chuẩn 9 cột)"""
    print(f" -> Đang lưu báo cáo cho user {stats.get('User')} (STT: {next_stt})...")

    stats["STT"] = next_stt

    # --- 1. XUẤT CSV ---
    csv_exists = os.path.exists(REPORT_CSV)
    with open(REPORT_CSV, "a" if csv_exists else "w", encoding="utf-8-sig") as f:
        if not csv_exists:
            f.write(",".join(HEADERS_ORDER) + "\n")
        row_values = [str(stats.get(col, "")) for col in HEADERS_ORDER]
        f.write(",".join(row_values) + "\n")
    print(f" -> Đã cập nhật file CSV: {REPORT_CSV}")

    # --- 2. XUẤT EXCEL (XLSX) VỚI FORMAT CHUYÊN NGHIỆP ---
    if os.path.exists(REPORT_XLSX):
        wb = load_workbook(REPORT_XLSX)
        ws = wb.active
    else:
        wb = Workbook()
        ws = wb.active
        ws.title = "Báo Cáo Test Minigame"
        ws.append(HEADERS_ORDER)

        # Style Header
        header_fill = PatternFill(start_color="1F497D", end_color="1F497D", fill_type="solid")
        header_font = Font(name="Arial", size=11, bold=True, color="FFFFFF")
        for cell in ws[1]:
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center", vertical="center")

    # Xóa dòng TỔNG NGÀY của hôm nay nếu đang nằm ở cuối sheet Excel trước khi thêm user mới
    today_label = f"TỔNG NGÀY {stats.get('Thời gian', '')}"
    for r_idx in range(ws.max_row, 1, -1):
        cell_b = str(ws.cell(row=r_idx, column=2).value or "").strip()
        if cell_b == today_label:
            ws.delete_rows(r_idx)

    # Thêm dòng dữ liệu mới (dùng số thuần cho các cột tiền để Excel SUM chuẩn; cột 8 để trống, chỉ note tổng ở dòng cuối ngày)
    raw_daily_col = stats.get("Tổng thắng/thua trong ngày", "")
    daily_col_val = "" if str(raw_daily_col).strip() == "" else parse_number_clean(raw_daily_col)
    row_data = [
        stats.get("STT", ""),
        stats.get("User", ""),
        stats.get("Số trận", ""),
        stats.get("Mức cược", ""),
        stats.get("_raw_initial", parse_number_clean(stats.get("Tiền ban đầu"))),
        stats.get("_raw_final", parse_number_clean(stats.get("Tiền lúc sau"))),
        stats.get("Tỉ lệ (thắng/thua)", ""),
        daily_col_val,
        stats.get("Thời gian", "")
    ]
    ws.append(row_data)

    # Style dòng dữ liệu mới thêm (chuẩn 9 cột)
    last_row = ws.max_row
    thin_border = Border(
        left=Side(style='thin', color='D9D9D9'),
        right=Side(style='thin', color='D9D9D9'),
        top=Side(style='thin', color='D9D9D9'),
        bottom=Side(style='thin', color='D9D9D9')
    )
    for col_idx, cell in enumerate(ws[last_row], 1):
        cell.font = Font(name="Arial", size=10)
        cell.border = thin_border
        if col_idx in [1, 3, 4, 7, 9]:  # STT, Số trận, Mức cược, Tỉ lệ, Thời gian
            cell.alignment = Alignment(horizontal="center", vertical="center")
        elif col_idx in [5, 6]:         # Tiền ban đầu, Tiền lúc sau
            cell.alignment = Alignment(horizontal="right", vertical="center")
            cell.number_format = "#,##0"
        elif col_idx == 8:              # Tổng thắng/thua trong ngày
            cell.alignment = Alignment(horizontal="right", vertical="center")
            if isinstance(cell.value, (int, float)):
                cell.number_format = "#,##0"
        else:
            cell.alignment = Alignment(horizontal="left", vertical="center")

    # Tự động điều chỉnh độ rộng cột
    for col in ws.columns:
        max_len = max(len(str(cell.value or '')) for cell in col)
        col_letter = col[0].column_letter
        ws.column_dimensions[col_letter].width = max(max_len + 4, 12)

    wb.save(REPORT_XLSX)
    print(f" -> Đã cập nhật file Excel: {REPORT_XLSX}")

    # --- 3. ĐỒNG BỘ TRỰC TIẾP LÊN GOOGLE SHEET ---
    send_to_google_sheet(stats, webhook_url=webhook_url)

def update_csv_daily_summary(today_str, daily_profit_loss):
    """Note tổng thắng/thua cả ngày vào cột 8 của dòng cuối cùng thuộc ngày hôm nay trong CSV (không thêm dòng TỔNG NGÀY)"""
    if not os.path.exists(REPORT_CSV):
        return
    try:
        with open(REPORT_CSV, "r", encoding="utf-8-sig") as f:
            lines = [l.rstrip("\r\n") for l in f if l.strip()]
        if len(lines) <= 1:
            return

        header = lines[0]
        rows = [l.split(",") for l in lines[1:]]
        matching_indices = [idx for idx, parts in enumerate(rows) if len(parts) >= 9 and parts[8].strip() == today_str]
        if not matching_indices:
            return

        # Xóa cột 8 ở các dòng trước đó cùng ngày, chỉ note tổng ở dòng cuối cùng của ngày
        for idx in matching_indices[:-1]:
            rows[idx][7] = ""
        rows[matching_indices[-1]][7] = format_profit_loss(daily_profit_loss)

        with open(REPORT_CSV, "w", encoding="utf-8-sig") as f:
            f.write(header + "\n")
            for parts in rows:
                f.write(",".join(parts) + "\n")
    except Exception as e:
        print(f" -> [CẢNH BÁO] Không thể cập nhật tổng ngày vào CSV: {e}")

def update_excel_daily_summary(today_str, daily_profit_loss):
    """Note tổng thắng/thua cả ngày vào cột 8 của dòng cuối cùng thuộc ngày hôm nay trong Excel (không thêm dòng TỔNG NGÀY)"""
    if not os.path.exists(REPORT_XLSX):
        return
    try:
        wb = load_workbook(REPORT_XLSX)
        ws = wb.active
        today_label = f"TỔNG NGÀY {today_str}"

        # Xóa dòng tổng cũ của ngày hôm nay nếu còn sót
        for r_idx in range(ws.max_row, 1, -1):
            cell_b = str(ws.cell(row=r_idx, column=2).value or "").strip()
            if cell_b == today_label:
                ws.delete_rows(r_idx)

        # Tìm tất cả các dòng thuộc ngày hôm nay
        matching_rows = []
        for r_idx in range(2, ws.max_row + 1):
            cell_date = str(ws.cell(row=r_idx, column=9).value or "").strip()
            if cell_date == today_str:
                matching_rows.append(r_idx)

        if not matching_rows:
            return

        # Xóa cột 8 ở các dòng trước đó cùng ngày
        for r_idx in matching_rows[:-1]:
            ws.cell(row=r_idx, column=8).value = ""

        # Ghi tổng thắng/thua cả ngày vào cột 8 của dòng cuối cùng trong ngày
        target_row = matching_rows[-1]
        total_cell = ws.cell(row=target_row, column=8)
        total_cell.value = int(round(daily_profit_loss))
        total_cell.alignment = Alignment(horizontal="right", vertical="center")
        total_cell.number_format = "#,##0"

        wb.save(REPORT_XLSX)
        print(f" -> Đã note tổng ngày {today_str} ({format_profit_loss(daily_profit_loss)}) vào dòng cuối cùng của ngày trong Excel.")
    except Exception as e:
        print(f" -> [CẢNH BÁO] Không thể cập nhật tổng ngày vào Excel: {e}")

def print_summary_table(stats_or_list, daily_total_str=None):
    """In bảng tóm tắt kết quả theo chuẩn 9 cột của Google Sheet"""
    stats_list = stats_or_list if isinstance(stats_or_list, list) else [stats_or_list]

    print("\n" + "=" * 98)
    print("                                BÁO CÁO KẾT QUẢ AUTOMATION TEST")
    print("=" * 98)
    print(f"{'STT':<5} | {'User':<10} | {'Số trận':<8} | {'Cược':<6} | {'Ban đầu':<10} | {'Lúc sau':<10} | {'Tỉ lệ':<8} | {'Tổng T/T ngày':<15} | {'Thời gian':<10}")
    print("-" * 98)
    for s in stats_list:
        print(
            f"{str(s.get('STT', '')):<5} | "
            f"{s.get('User', ''):<10} | "
            f"{str(s.get('Số trận', '')):<8} | "
            f"{s.get('Mức cược', ''):<6} | "
            f"{s.get('Tiền ban đầu', ''):<10} | "
            f"{s.get('Tiền lúc sau', ''):<10} | "
            f"{s.get('Tỉ lệ (thắng/thua)', ''):<8} | "
            f"{s.get('Tổng thắng/thua trong ngày', ''):<15} | "
            f"{s.get('Thời gian', ''):<10}"
        )
    print("=" * 98)
    total_diff_session = sum(s.get("_diff", 0) for s in stats_list)
    session_status = f"LÃI +{format_number(total_diff_session)}" if total_diff_session >= 0 else f"LỖ {format_number(total_diff_session)}"
    total_spins_session = sum(s.get("Số trận", 0) for s in stats_list)
    total_wins_session = sum(s.get("_wins_count", 0) for s in stats_list)
    total_jk_session = sum(s.get("_jackpot_count", 0) for s in stats_list)
    total_fs_session = sum(s.get("_free_spins_count", 0) for s in stats_list)

    print(f"Tổng kết phiên test ({len(stats_list)} user): {session_status} điểm | Trận thắng: {total_wins_session}/{total_spins_session} | Nổ hũ: {total_jk_session} | Free Spins: {total_fs_session}")
    if daily_total_str:
        print(f">>> TỔNG THẮNG/THUA TRONG NGÀY: {daily_total_str} điểm <<<")
    print("=" * 98 + "\n")

def main():
    parser = argparse.ArgumentParser(description="Automation Test Game Minigame")
    parser.add_argument("--spins", type=int, default=500, help="Số lượt quay cho mỗi user (mặc định: 500)")
    parser.add_argument("--bet", type=int, default=1, help="Mức cược multiplier x1, x5, x10 (mặc định: 1)")
    parser.add_argument("--bets", type=str, default=None, help="Danh sách mức cược chạy liên tiếp, cách nhau bởi dấu phẩy (vd: 1,5,10)")
    parser.add_argument("--count", type=int, default=1, help="Số lượng user muốn chạy tự động (mặc định: 1)")
    parser.add_argument("--user", type=str, default=None, help="Tên user cụ thể muốn chạy (vd: testr7)")
    parser.add_argument("--token", type=str, default=None, help="Token của user nếu đã có")
    parser.add_argument("--start", type=int, default=9, help="Số bắt đầu tạo tài khoản mới (mặc định: 9)")
    parser.add_argument("--webhook", type=str, default=None, help="Webhook URL của Google Sheet (nếu có)")
    args = parser.parse_args()

    # Xác định danh sách mức cược sẽ chạy trong phiên này
    if args.bets:
        bet_list = [int(b.strip()) for b in args.bets.split(",") if b.strip().isdigit()]
        if not bet_list:
            bet_list = [args.bet]
    else:
        num_users = max(1, args.count)
        bet_list = [args.bet] * num_users

    total_users_to_run = len(bet_list)
    today_str = datetime.date.today().strftime("%d/%m/%Y")

    print("=" * 80)
    print(f"  KHỞI ĐỘNG PHIÊN KIỂM THỬ: {total_users_to_run} TÀI KHOẢN (Ngày: {today_str})")
    print(f"  Kế hoạch mức cược: {[f'x{b}' for b in bet_list]} | {args.spins} lượt/user")
    print("=" * 80)

    # 1. Tải dữ liệu ban đầu từ Google Sheet để tính STT khởi đầu
    existing_rows = fetch_existing_sheet_data()
    current_stt = calculate_next_stt(existing_rows)

    session_stats_list = []

    # 2. Chạy lần lượt từng user
    for idx, bet_mult in enumerate(bet_list, 1):
        print(f"\n>>> [User {idx}/{total_users_to_run}] Đang chuẩn bị kiểm thử mức cược x{bet_mult}...")

        # Tạo hoặc lấy tài khoản
        try:
            if total_users_to_run == 1 and args.user and args.token:
                username = args.user
                token = args.token
                save_token(username, token)
                user_info = api_request("/api/me", {"token": token})
                if user_info.get("_error"):
                    print(f"Lỗi lấy thông tin tài khoản {username}: {user_info.get('body')}")
                    continue
            elif total_users_to_run == 1 and args.user:
                tokens = load_saved_tokens()
                username = args.user
                if username in tokens:
                    token = tokens[username]
                    user_info = api_request("/api/me", {"token": token})
                else:
                    res = api_request("/api/join", {"name": username})
                    if res.get("_error"):
                        print(f"Không thể tạo user {username}: {res.get('body')}")
                        continue
                    token = res["token"]
                    save_token(username, token)
                    user_info = res
            else:
                username, token, user_info = create_new_test_user(start_prefix="testr", start_num=args.start)
        except Exception as e:
            print(f"\n[DỪNG KIỂM THỬ] Không thể tạo thêm user tiếp theo: {e}")
            break

        initial_balance = user_info.get("balance", 10000)

        # Chạy quay tự động
        stats = run_automation_test(
            username=username,
            token=token,
            initial_balance=initial_balance,
            total_spins=args.spins,
            bet_multiplier=bet_mult
        )
        stats["STT"] = current_stt + len(session_stats_list)
        # Cột 'Tổng thắng/thua trong ngày' để trống ở từng user, chỉ note tổng cả ngày vào dòng cuối cùng của ngày
        user_diff = stats.get("_diff", 0)
        stats["Tổng thắng/thua trong ngày"] = ""
        session_stats_list.append(stats)

        # Lưu NGAY LẬP TỨC vào CSV, Excel và Google Sheet để không bao giờ bị mất dữ liệu
        print(f"\n[LƯU BÁO CÁO] Tự động lưu và đồng bộ cho {username} (Chênh lệch user: {format_profit_loss(user_diff)})...")
        save_and_append_reports(stats, next_stt=stats["STT"], webhook_url=args.webhook)

    if not session_stats_list:
        print("\nKhông có kết quả kiểm thử nào được ghi nhận.")
        return

    # 3. TỔNG HỢP TOÀN BỘ KẾT QUẢ THẮNG/THUA TRONG NGÀY
    print("\n" + "=" * 80)
    print(" -> HOÀN TẤT ĐỢT TEST! Đang tổng hợp toàn bộ số liệu thắng/thua trong ngày...")
    print("=" * 80)

    daily_profit_loss = calculate_daily_profit_loss(
        existing_rows=existing_rows,
        today_str=today_str,
        session_stats_list=session_stats_list
    )
    daily_total_str = format_profit_loss(daily_profit_loss)
    session_stats_list[-1]["Tổng thắng/thua trong ngày"] = daily_total_str

    # Tự động note tổng thắng/thua cả ngày vào cột 8 của dòng cuối cùng trong ngày (CSV, Excel, Google Sheet)
    update_csv_daily_summary(today_str, daily_profit_loss)
    update_excel_daily_summary(today_str, daily_profit_loss)
    send_daily_summary_to_google_sheet(today_str, daily_profit_loss, webhook_url=args.webhook)

    # In bảng kết quả tổng quan
    print_summary_table(session_stats_list, daily_total_str=daily_total_str)

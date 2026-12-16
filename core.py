"""Phần tính toán dùng chung cho app (app.py) và bộ theo dõi chạy nền (monitor.py)."""
from __future__ import annotations

import json
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

import pandas as pd

try:
    import yfinance as yf
except ImportError:  # chạy được cả khi chưa cài yfinance
    yf = None

DATA_FILE = Path(__file__).parent / "mxv_ky_quy.csv"
HE_SO_CA_NHAN = 1.2  # KQ cá nhân = 120% KQ ban đầu; doanh nghiệp = 100%
SO_KY_HAN_HIEN = 8

# Mã MXV -> (mã gốc Yahoo, hậu tố sở). Mã không có ở đây thì nhập giá tay.
YAHOO = {
    "ZLE": ("ZL", "CBT"), "MZL": ("ZL", "CBT"), "ZSE": ("ZS", "CBT"), "XB": ("ZS", "CBT"), "MZS": ("ZS", "CBT"),
    "ZRE": ("ZR", "CBT"), "ZME": ("ZM", "CBT"), "MZM": ("ZM", "CBT"), "ZWA": ("ZW", "CBT"), "XW": ("ZW", "CBT"),
    "MZW": ("ZW", "CBT"), "KWE": ("KE", "CBT"), "ZCE": ("ZC", "CBT"), "XC": ("ZC", "CBT"), "MZC": ("ZC", "CBT"),
    "SIE": ("SI", "CMX"), "MQI": ("SI", "CMX"), "SIL": ("SI", "CMX"), "SI5CO": ("SI", "CMX"),
    "PLE": ("PL", "NYM"), "PL1NY": ("PL", "NYM"),
    "CPE": ("HG", "CMX"), "MQC": ("HG", "CMX"), "MHG": ("HG", "CMX"), "CP2CO": ("HG", "CMX"),
    "ALI": ("ALI", "CMX"),
    "CTE": ("CT", "NYB"), "CCE": ("CC", "NYB"), "KCE": ("KC", "NYB"), "SBE": ("SB", "NYB"),
}
MA_THANG = "FGHJKMNQUVXZ"

# mức trạng thái: số càng lớn càng nguy hiểm
MUC = {0: ("AN TOÀN", "✅"), 1: ("CẢNH BÁO CAM", "🟠"), 2: ("CẢNH BÁO ĐỎ", "🔴"), 3: ("CHÁY – BỊ CẮT", "⛔")}


def load_mxv(path: Path = DATA_FILE) -> pd.DataFrame:
    df = pd.read_csv(path, dtype={"thang_dao_han": str, "ma_hd": str})
    df["lai_lo_1_don_vi"] = pd.to_numeric(df["lai_lo_1_don_vi"], errors="coerce")
    df["kq_ban_dau"] = pd.to_numeric(df["kq_ban_dau"], errors="coerce")
    return df.set_index("ma_hd")


def ky_han_kha_dung(thang_dao_han: str, n: int = SO_KY_HAN_HIEN, tu_ngay: date | None = None) -> list[str]:
    """n kỳ hạn gần nhất (MM/YYYY) tính từ tháng hiện tại, theo danh sách tháng đáo hạn."""
    tu_ngay = tu_ngay or date.today()
    thang_hop_le = {int(x) for x in str(thang_dao_han).split(",") if x.strip().isdigit()}
    ket_qua, y, m = [], tu_ngay.year, tu_ngay.month
    for _ in range(36):
        if m in thang_hop_le:
            ket_qua.append(f"{m:02d}/{y}")
            if len(ket_qua) == n:
                break
        m += 1
        if m > 12:
            m, y = 1, y + 1
    return ket_qua


def lay_gia(ma: str, ky_han: str):
    """(giá, mã Yahoo, giờ VN) cho đúng kỳ hạn; không có thì HĐ gần nhất (=F); lỗi thì None."""
    if yf is None or ma not in YAHOO:
        return None
    goc, so = YAHOO[ma]
    thu = []
    if "/" in str(ky_han):
        m, y = ky_han.split("/")
        thu.append(f"{goc}{MA_THANG[int(m) - 1]}{y[-2:]}.{so}")
    thu.append(f"{goc}=F")
    for ticker in thu:
        try:
            h = yf.Ticker(ticker).history(period="5d", interval="5m")
            if h.empty:
                h = yf.Ticker(ticker).history(period="1mo")
            if not h.empty:
                gio = h.index[-1].tz_convert("Asia/Ho_Chi_Minh").strftime("%H:%M %d/%m")
                return float(h["Close"].iloc[-1]), ticker, gio
        except Exception:
            continue
    return None


def tinh_tai_khoan(mxv: pd.DataFrame, von: float, loai_tk: str, vi_the: list[dict], ty_gia: dict) -> dict:
    """vi_the: [{ma, ky_han, chieu, so_lot, gia_vao, gia_tt, ...}] -> dòng chi tiết + tổng."""
    rows = []
    for v in vi_the:
        sp = mxv.loc[v["ma"]]
        fx = ty_gia.get(sp["tien_te"], 0)
        kq_ca_nhan = round(sp["kq_ban_dau"] * fx * HE_SO_CA_NHAN)
        kq_lot = kq_ca_nhan if loai_tk == "Cá nhân" else round(kq_ca_nhan / HE_SO_CA_NHAN)
        dau = -1 if v["chieu"] == "Bán" else 1
        tick = sp["lai_lo_1_don_vi"]
        if pd.isna(tick):
            lai_lo, he_so_gia = None, None  # thiếu đặc tả
        else:
            he_so_gia = v["so_lot"] * tick * fx  # VND khi giá đi 1 đơn vị
            lai_lo = dau * (v["gia_tt"] - v["gia_vao"]) * he_so_gia
        rows.append({**v, "ten": sp["ten_hang_hoa"], "don_vi_gia": sp["don_vi_gia"], "dau": dau,
                     "he_so_gia": he_so_gia, "lai_lo": lai_lo, "kq_lot": kq_lot, "kq_yc": v["so_lot"] * kq_lot})
    tong_lai_lo = sum(r["lai_lo"] or 0 for r in rows)
    tong_kq = sum(r["kq_yc"] for r in rows)
    ts_rong = von + tong_lai_lo
    return dict(rows=rows, tong_lai_lo=tong_lai_lo, tong_kq=tong_kq, ts_rong=ts_rong,
                ti_le=ts_rong / tong_kq if tong_kq else None)


def gia_cham(kq: dict, r: dict, nguong: float):
    """Giá thị trường của vị thế r làm tỉ lệ chạm ngưỡng (các vị thế khác giữ nguyên giá)."""
    if not kq["tong_kq"] or not r["he_so_gia"]:
        return None
    return max(0.0, r["gia_tt"] + r["dau"] * (nguong * kq["tong_kq"] - kq["ts_rong"]) / r["he_so_gia"])


def muc_canh_bao(ti_le, nguong_cam: float, nguong_do: float, nguong_chay: float) -> int:
    if ti_le is None or ti_le >= nguong_cam:
        return 0
    if ti_le >= nguong_do:
        return 1
    if ti_le >= nguong_chay:
        return 2
    return 3


def noi_dung_canh_bao(ten: str, kq: dict, muc: int, nguong_cam: float) -> str:
    ten_muc, icon = MUC[muc]
    can_nop = max(0, kq["tong_kq"] * nguong_cam - kq["ts_rong"])
    dong = [f"{icon} <b>{ten_muc}</b> – {ten}",
            f"Tỉ lệ ký quỹ: <b>{kq['ti_le']:.1%}</b>",
            f"Tài sản ròng: {kq['ts_rong']:,.0f} VND",
            f"KQ yêu cầu: {kq['tong_kq']:,.0f} VND",
            f"Lãi/lỗ tạm tính: {kq['tong_lai_lo']:,.0f} VND"]
    if can_nop > 0:
        dong.append(f"Cần nộp để về ngưỡng cam: <b>{can_nop:,.0f} VND</b>")
    for r in kq["rows"]:
        dong.append(f"• {r['ma']} {r['ky_han']} {r['chieu']} {r['so_lot']} lot: "
                    f"{r['gia_vao']:,.4f} → {r['gia_tt']:,.4f}")
    dong.append("<i>Công cụ tham khảo, giá trễ. Số liệu chính thức theo hệ thống HCT/MXV.</i>")
    return "\n".join(dong)


def gui_telegram(token: str, chat_id: str, text: str) -> tuple[bool, str]:
    """Gửi tin Telegram (HTML). Trả về (thành công, mô tả)."""
    if not token or not chat_id:
        return False, "Thiếu bot token hoặc chat ID"
    data = urllib.parse.urlencode({"chat_id": chat_id, "text": text, "parse_mode": "HTML"}).encode()
    try:
        with urllib.request.urlopen(f"https://api.telegram.org/bot{token}/sendMessage", data=data, timeout=15) as r:
            ok = json.loads(r.read()).get("ok", False)
            return ok, "Đã gửi" if ok else "Telegram từ chối"
    except Exception as e:  # không in token ra ngoài
        return False, f"Lỗi gửi: {type(e).__name__}"

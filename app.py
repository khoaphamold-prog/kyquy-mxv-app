"""Tính tỉ lệ ký quỹ tài khoản – PKD 08 (bản Streamlit của file PLDK_Tinh_ti_le_ky_quy).

Chạy:  streamlit run app.py
Dữ liệu mức ký quỹ / đặc tả HĐ nằm trong mxv_ky_quy.csv (sửa file này khi MXV đổi mức KQ).
"""
from datetime import date
from pathlib import Path

import pandas as pd
import streamlit as st

DATA_FILE = Path(__file__).parent / "mxv_ky_quy.csv"
MAX_ROWS = 10
HE_SO_CA_NHAN = 1.2  # KQ cá nhân = 120% KQ ban đầu; doanh nghiệp = 100%
SO_KY_HAN_HIEN = 8   # số kỳ hạn gần nhất hiện trong danh sách chọn

st.set_page_config(page_title="Tính tỉ lệ ký quỹ – PKD 08", layout="wide")


# ---------------------------------------------------------------- dữ liệu
@st.cache_data
def load_mxv(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path, dtype={"thang_dao_han": str, "ma_hd": str})
    df["lai_lo_1_don_vi"] = pd.to_numeric(df["lai_lo_1_don_vi"], errors="coerce")
    df["kq_ban_dau"] = pd.to_numeric(df["kq_ban_dau"], errors="coerce")
    return df.set_index("ma_hd")


def ky_han_kha_dung(thang_dao_han: str, n: int = SO_KY_HAN_HIEN, tu_ngay: date | None = None) -> list[str]:
    """Trả về n kỳ hạn gần nhất (MM/YYYY) tính từ tháng hiện tại, theo danh sách tháng đáo hạn."""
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


def fmt_vnd(x) -> str:
    return "" if x is None else f"{x:,.0f}"


mxv = load_mxv(DATA_FILE)

# ---------------------------------------------------------------- sidebar
with st.sidebar:
    st.header("Tỷ giá VND")
    ty_gia = {
        "USD": st.number_input("USD", value=26_080, step=10),
        "JPY": st.number_input("JPY", value=163, step=1),
        "MYR": st.number_input("MYR", value=6_190, step=10),
    }
    st.header("Ngưỡng cảnh báo")
    nguong_cam = st.number_input("Cảnh báo CAM khi tỉ lệ dưới (%)", value=80.0, step=5.0) / 100
    nguong_do = st.number_input("Cảnh báo ĐỎ khi tỉ lệ dưới (%)", value=60.0, step=5.0) / 100
    nguong_chay = st.number_input("CHÁY TK (bị cắt) khi tỉ lệ dưới (%)", value=50.0, step=5.0) / 100
    st.caption("Mức KQ & đặc tả lấy từ mxv_ky_quy.csv. Khi MXV đổi mức KQ, sửa cột kq_ban_dau.")

st.title("TÍNH TỈ LỆ KÝ QUỸ TÀI KHOẢN – PKD 08")
st.caption("Giá nhập đúng đơn vị niêm yết (cột Đơn vị giá).")

# ---------------------------------------------------------------- 1. tài khoản
st.subheader("1. Thông tin tài khoản")
c1, c2, c3 = st.columns(3)
ten_kh = c1.text_input("Tên khách hàng / số TK", value="Nguyễn Văn A")
loai_tk = c2.selectbox("Loại tài khoản", ["Cá nhân", "Doanh nghiệp"])
von = c3.number_input("Vốn tài khoản (VND)", value=100_000_000, step=1_000_000, format="%d")

# ---------------------------------------------------------------- 2. vị thế
st.subheader("2. Vị thế đang mở")
if "so_dong" not in st.session_state:
    st.session_state.so_dong = 1

b1, b2, _ = st.columns([1, 1, 6])
if b1.button("➕ Thêm vị thế", disabled=st.session_state.so_dong >= MAX_ROWS):
    st.session_state.so_dong += 1
if b2.button("➖ Bớt vị thế", disabled=st.session_state.so_dong <= 1):
    st.session_state.so_dong -= 1

ma_list = [""] + mxv.index.tolist()
ten_theo_ma = lambda ma: f"{ma} – {mxv.at[ma, 'ten_hang_hoa']}" if ma else "— chọn mã —"

header = st.columns([2.2, 1.2, 1, 1, 1.2, 1.2])
for col, txt in zip(header, ["Mã HĐ", "Kỳ hạn HĐ", "Mua / Bán", "Số lot", "Giá vào", "Giá thị trường"]):
    col.markdown(f"**{txt}**")

vi_the = []
for i in range(st.session_state.so_dong):
    cols = st.columns([2.2, 1.2, 1, 1, 1.2, 1.2])
    ma = cols[0].selectbox("Mã HĐ", ma_list, key=f"ma_{i}", format_func=ten_theo_ma, label_visibility="collapsed")
    ky_han_opts = ky_han_kha_dung(mxv.at[ma, "thang_dao_han"]) if ma else []
    ky_han = cols[1].selectbox("Kỳ hạn", ky_han_opts or ["—"], key=f"kh_{ma}_{i}", label_visibility="collapsed")
    chieu = cols[2].selectbox("Mua/Bán", ["Mua", "Bán"], key=f"cb_{i}", label_visibility="collapsed")
    so_lot = cols[3].number_input("Lot", min_value=0, value=1, step=1, key=f"lot_{i}", label_visibility="collapsed")
    gia_vao = cols[4].number_input("Giá vào", value=0.0, step=0.01, format="%.4f", key=f"gv_{i}", label_visibility="collapsed")
    gia_tt = cols[5].number_input("Giá TT", value=0.0, step=0.01, format="%.4f", key=f"gt_{i}", label_visibility="collapsed")
    if ma:
        vi_the.append(dict(ma=ma, ky_han=ky_han, chieu=chieu, so_lot=so_lot, gia_vao=gia_vao, gia_tt=gia_tt))

# ---------------------------------------------------------------- tính toán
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
        he_so_gia = v["so_lot"] * tick * fx          # VND khi giá đi 1 đơn vị
        lai_lo = dau * (v["gia_tt"] - v["gia_vao"]) * he_so_gia
    rows.append({**v, "ten": sp["ten_hang_hoa"], "don_vi_gia": sp["don_vi_gia"], "dau": dau,
                 "he_so_gia": he_so_gia, "lai_lo": lai_lo, "kq_lot": kq_lot, "kq_yc": v["so_lot"] * kq_lot})

tong_lai_lo = sum(r["lai_lo"] or 0 for r in rows)
tong_kq = sum(r["kq_yc"] for r in rows)
ts_rong = von + tong_lai_lo
ti_le = ts_rong / tong_kq if tong_kq else None


def gia_cham(nguong: float, r: dict):
    """Giá thị trường của vị thế r làm tỉ lệ chạm ngưỡng (các vị thế khác giữ nguyên giá)."""
    if not tong_kq or not r["he_so_gia"]:
        return None
    return max(0.0, r["gia_tt"] + r["dau"] * (nguong * tong_kq - ts_rong) / r["he_so_gia"])


if rows:
    bang = pd.DataFrame([{
        "Mã HĐ": r["ma"], "Kỳ hạn HĐ": r["ky_han"], "Tên hàng hóa": r["ten"], "Mua/Bán": r["chieu"],
        "Số lot": r["so_lot"], "Giá vào": r["gia_vao"], "Giá TT": r["gia_tt"], "Đơn vị giá": r["don_vi_gia"],
        "Lãi/lỗ (VND)": r["lai_lo"] if r["lai_lo"] is not None else "Thiếu đặc tả",
        "KQ/lot (VND)": r["kq_lot"], "KQ yêu cầu (VND)": r["kq_yc"],
        "Giá chạm CAM": gia_cham(nguong_cam, r), "Giá chạm ĐỎ": gia_cham(nguong_do, r),
        "Giá CHÁY TK": gia_cham(nguong_chay, r),
    } for r in rows])
    st.dataframe(
        bang, hide_index=True, width="stretch",
        column_config={
            "Lãi/lỗ (VND)": st.column_config.NumberColumn(format="%,.0f"),
            "KQ/lot (VND)": st.column_config.NumberColumn(format="%,.0f"),
            "KQ yêu cầu (VND)": st.column_config.NumberColumn(format="%,.0f"),
            "Giá chạm CAM": st.column_config.NumberColumn(format="%.4f"),
            "Giá chạm ĐỎ": st.column_config.NumberColumn(format="%.4f"),
            "Giá CHÁY TK": st.column_config.NumberColumn(format="%.4f"),
        },
    )
    st.caption("Giá cảnh báo: tính riêng từng vị thế, các vị thế khác giữ nguyên giá hiện tại.")

# ---------------------------------------------------------------- 3. kết quả
st.subheader("3. Kết quả")
if not tong_kq:
    st.info("Chưa có vị thế.")
else:
    if ti_le >= nguong_cam:
        trang_thai, hien = "An toàn", st.success
    elif ti_le >= nguong_do:
        trang_thai, hien = "Cảnh báo CAM", st.warning
    elif ti_le >= nguong_chay:
        trang_thai, hien = "Cảnh báo ĐỎ", st.error
    else:
        trang_thai, hien = "CHÁY – bị cắt", st.error

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Tổng lãi/lỗ tạm tính", fmt_vnd(tong_lai_lo))
    k2.metric("Tài sản ký quỹ ròng", fmt_vnd(ts_rong))
    k3.metric("Tổng ký quỹ yêu cầu", fmt_vnd(tong_kq))
    k4.metric("Tỉ lệ ký quỹ", f"{ti_le:.1%}")
    hien(f"**{trang_thai}** – {ten_kh}")

    k5, k6, k7 = st.columns(3)
    k5.metric("Tiền cần nộp để về ngưỡng cam", fmt_vnd(max(0, tong_kq * nguong_cam - ts_rong)))
    k6.metric("Lỗ thêm tối đa trước ngưỡng cam", fmt_vnd(max(0, ts_rong - tong_kq * nguong_cam)))
    k7.metric("Lỗ thêm tối đa trước ngưỡng đỏ", fmt_vnd(max(0, ts_rong - tong_kq * nguong_do)))

with st.expander("Bảng ký quỹ & đặc tả HĐ MXV"):
    st.dataframe(mxv.reset_index(), hide_index=True, width="stretch")

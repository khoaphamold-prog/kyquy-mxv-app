"""Tính tỉ lệ ký quỹ tài khoản – PKD 08 (bản Streamlit của file PLDK_Tinh_ti_le_ky_quy).

Chạy:  streamlit run app.py
Dữ liệu mức ký quỹ / đặc tả HĐ nằm trong mxv_ky_quy.csv (sửa file này khi MXV đổi mức KQ).
"""
import pandas as pd
import streamlit as st

import core
from core import gia_cham, ky_han_kha_dung, muc_canh_bao, noi_dung_canh_bao, tinh_tai_khoan

MAX_ROWS = 10

NAVY, CAM, DO, DEN, XANH = "#1F3864", "#F4A300", "#E03131", "#343A40", "#2F9E44"

st.set_page_config(page_title="Tính tỉ lệ ký quỹ – PKD 08", page_icon="📊", layout="wide")

# ---------------------------------------------------------------- giao diện
st.markdown(f"""
<style>
.block-container {{padding-top: 3.2rem; max-width: 1300px;}}
.hero {{background: linear-gradient(120deg, {NAVY} 0%, #2E5596 100%); color: #fff;
        padding: 1.4rem 1.8rem; border-radius: 14px; margin-bottom: 1.2rem;}}
.hero h1 {{color: #fff; font-size: 1.9rem; margin: 0 0 .2rem 0; padding: 0;}}
.hero p {{color: #D6E0F5; margin: 0; font-size: .95rem;}}
.sec {{color: {NAVY}; font-weight: 700; font-size: 1.15rem; margin: .2rem 0 .6rem 0;
       border-left: 5px solid {NAVY}; padding-left: .6rem;}}
.card {{background: #fff; border: 1px solid #E3E8F2; border-radius: 12px; padding: .9rem 1rem;
        box-shadow: 0 1px 3px rgba(31,56,100,.06); height: 100%;}}
.card .lbl {{color: #6B7A99; font-size: .82rem; margin-bottom: .25rem;}}
.card .val {{color: {NAVY}; font-size: 1.35rem; font-weight: 700;}}
.card .val.am {{color: {DO};}} .card .val.duong {{color: {XANH};}}
.status {{border-radius: 14px; padding: 1.1rem 1.4rem; color: #fff; text-align: center;}}
.status .big {{font-size: 2.4rem; font-weight: 800; line-height: 1.1;}}
.status .txt {{font-size: 1.1rem; font-weight: 600; letter-spacing: .5px;}}
.gauge {{position: relative; height: 16px; border-radius: 8px; margin: 1rem 0 .4rem 0;
        background: linear-gradient(90deg, {DEN} 0 25%, {DO} 25% 30%, {CAM} 30% 40%, {XANH} 40% 100%);}}
.gauge .mk {{position: absolute; top: -26px; transform: translateX(-50%); font-size: .75rem; color: #444;}}
.gauge .pin {{position: absolute; top: -5px; width: 4px; height: 26px; background: {NAVY};
             border: 2px solid #fff; border-radius: 3px; transform: translateX(-50%);}}
.rowlbl {{color: #6B7A99; font-size: .8rem; font-weight: 600;}}
.tag {{display: inline-block; padding: .1rem .55rem; border-radius: 10px; font-size: .78rem;
       font-weight: 600; background: #EEF2FA; color: {NAVY};}}
div[data-testid="stSidebar"] {{background: #F4F6FB;}}
.src {{color: #6B7A99; font-size: .75rem;}}
.pcard .k {{color:#6B7A99;font-size:.78rem}} .pcard .v {{font-weight:700;color:{NAVY}}}
@media (max-width: 640px) {{ .hero h1 {{font-size: 1.35rem;}} .status .big {{font-size: 2rem;}} .card .val {{font-size: 1.15rem;}} .block-container {{padding-left: .8rem; padding-right: .8rem;}} }}
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------- dữ liệu
@st.cache_data
def load_mxv():
    return core.load_mxv()


def telegram_token() -> str:
    try:
        return st.secrets.get("TELEGRAM_BOT_TOKEN", "")
    except Exception:
        return ""


def fmt_vnd(x) -> str:
    return "" if x is None else f"{x:,.0f}"


def card(col, label: str, value: str, tone: str = ""):
    col.markdown(f'<div class="card"><div class="lbl">{label}</div>'
                 f'<div class="val {tone}">{value}</div></div>', unsafe_allow_html=True)


def section(title: str):
    st.markdown(f'<div class="sec">{title}</div>', unsafe_allow_html=True)


mxv = load_mxv()

# ---------------------------------------------------------------- sidebar
with st.sidebar:
    st.markdown("### ⚙️ Thiết lập")
    with st.expander("💱 Tỷ giá VND", expanded=True):
        ty_gia = {
            "USD": st.number_input("USD", value=26_080, step=10),
            "JPY": st.number_input("JPY", value=163, step=1),
            "MYR": st.number_input("MYR", value=6_190, step=10),
        }
    with st.expander("🚦 Ngưỡng cảnh báo (%)", expanded=True):
        nguong_cam = st.number_input("🟠 Cảnh báo CAM khi dưới", value=80.0, step=5.0) / 100
        nguong_do = st.number_input("🔴 Cảnh báo ĐỎ khi dưới", value=60.0, step=5.0) / 100
        nguong_chay = st.number_input("⚫ CHÁY TK (bị cắt) khi dưới", value=50.0, step=5.0) / 100
    with st.expander("🔄 Giá thị trường tự động", expanded=True):
        gia_tu_dong = st.toggle("Tự lấy giá thị trường", value=True)
        chu_ky = st.selectbox("Cập nhật mỗi", [30, 60, 120, 300], index=1,
                              format_func=lambda s: f"{s} giây" if s < 60 else f"{s // 60} phút")
        st.caption("Nguồn: Yahoo Finance, giá sở gốc (CBOT/COMEX/NYMEX/ICE US), trễ khoảng 10–15 phút. "
                   "Không phải giá chính thức của MXV. Mã LME, SGX, OSE, BMDX, ICE EU vẫn nhập tay.")
    # link riêng dạng ...streamlit.app/?tg=<chat ID> sẽ tự bật cảnh báo và điền sẵn chat ID
    tg_mac_dinh = "".join(ch for ch in st.query_params.get("tg", "") if ch.isdigit() or ch == "-")
    with st.expander("📨 Cảnh báo Telegram", expanded=bool(tg_mac_dinh)):
        tg_bat = st.toggle("Gửi cảnh báo qua Telegram", value=bool(tg_mac_dinh))
        tg_chat = st.text_input("Telegram chat ID", value=tg_mac_dinh, placeholder="vd 123456789",
                                help="Nhắn /start cho bot cảnh báo, rồi nhắn @userinfobot để lấy ID của bạn.")
        if not telegram_token():
            st.caption("⚠️ Chưa cài bot token (TELEGRAM_BOT_TOKEN trong Secrets của app).")
        elif st.button("Gửi tin thử", disabled=not tg_chat):
            ok, msg = core.gui_telegram(telegram_token(), tg_chat, "✅ Kết nối cảnh báo ký quỹ thành công.")
            (st.success if ok else st.error)(msg)
        st.caption("Gửi khi tỉ lệ xuống ngưỡng cam/đỏ/cháy, chỉ khi app đang mở. "
                   "Muốn theo dõi 24/7 khi không mở app: dùng bộ theo dõi chạy nền (xem README).")
    st.caption("Mức KQ & đặc tả lấy từ `mxv_ky_quy.csv`. Khi MXV đổi mức KQ, sửa cột `kq_ban_dau`.")

st.markdown(
    '<div class="hero"><h1>📊 Tính tỉ lệ ký quỹ tài khoản</h1>'
    '<p>PKD 08 · Hàng hóa phái sinh MXV · Giá nhập đúng đơn vị niêm yết của từng hợp đồng</p></div>',
    unsafe_allow_html=True)

# ---------------------------------------------------------------- 1. tài khoản
with st.container(border=True):
    section("1. Thông tin tài khoản")
    c1, c2, c3 = st.columns([2, 1, 1.5])
    ten_kh = c1.text_input("👤 Tên khách hàng / số TK", value="Nguyễn Văn A")
    loai_tk = c2.selectbox("🏷️ Loại tài khoản", ["Cá nhân", "Doanh nghiệp"])
    von = c3.number_input("💰 Vốn tài khoản (VND)", value=100_000_000, step=1_000_000, format="%d")

# ---------------------------------------------------------------- giá thị trường
@st.cache_data(ttl=25, show_spinner=False)
def lay_gia(ma: str, ky_han: str):
    return core.lay_gia(ma, ky_han)


# ---------------------------------------------------------------- 2 & 3: vị thế + kết quả (tự chạy lại theo chu kỳ)
if "so_dong" not in st.session_state:
    st.session_state.so_dong = 1

ma_list = [""] + mxv.index.tolist()
ten_theo_ma = lambda ma: f"{ma} – {mxv.at[ma, 'ten_hang_hoa']}" if ma else "— chọn mã —"


@st.fragment(run_every=chu_ky if gia_tu_dong else None)
def vi_the_va_ket_qua():
    vi_the = []
    with st.container(border=True):
        h1, h2 = st.columns([3, 2])
        with h1:
            section("2. Vị thế đang mở")
        with h2:
            b1, b2 = st.columns(2)
            if b1.button("➕ Thêm", width="stretch", disabled=st.session_state.so_dong >= MAX_ROWS):
                st.session_state.so_dong += 1
                st.rerun(scope="fragment")
            if b2.button("➖ Bớt", width="stretch", disabled=st.session_state.so_dong <= 1):
                st.session_state.so_dong -= 1
                st.rerun(scope="fragment")

        # mỗi vị thế là một thẻ; máy tính xếp 2 thẻ/hàng, điện thoại tự xếp dọc
        for start in range(0, st.session_state.so_dong, 2):
            the_cols = st.columns(2)
            for j, i in enumerate(range(start, min(start + 2, st.session_state.so_dong))):
                with the_cols[j].container(border=True):
                    st.markdown(f"**Vị thế {i + 1}**")
                    c = st.columns([1.6, 1])
                    ma = c[0].selectbox("Mã HĐ", ma_list, key=f"ma_{i}", format_func=ten_theo_ma)
                    ky_han_opts = ky_han_kha_dung(mxv.at[ma, "thang_dao_han"]) if ma else []
                    ky_han = c[1].selectbox("Kỳ hạn HĐ", ky_han_opts or ["—"], key=f"kh_{ma}_{i}")
                    c = st.columns(2)
                    chieu = c[0].selectbox("Mua / Bán", ["Mua", "Bán"], key=f"cb_{i}",
                                           format_func=lambda x: "🟢 Mua" if x == "Mua" else "🔴 Bán")
                    so_lot = c[1].number_input("Số lot", min_value=0, value=1, step=1, key=f"lot_{i}")
                    dv = f" ({mxv.at[ma, 'don_vi_gia']})" if ma and isinstance(mxv.at[ma, "don_vi_gia"], str) else ""
                    c = st.columns(2)
                    gia_vao = c[0].number_input(f"Giá vào{dv}", value=0.0, step=0.01, format="%.4f", key=f"gv_{i}")

                    gia = lay_gia(ma, ky_han) if (ma and gia_tu_dong) else None
                    nhap_tay = st.session_state.get(f"tay_{i}", False)
                    if gia and not nhap_tay:
                        gia_tt = gia[0]
                        c[1].markdown(
                            f'<div style="font-size:.875rem;margin-bottom:.35rem">Giá thị trường{dv}</div>'
                            f'<div style="font-size:1.25rem;font-weight:700;color:{NAVY}">{gia_tt:,.4f}</div>'
                            f'<div class="src">📡 {gia[1]} · {gia[2]}</div>', unsafe_allow_html=True)
                    else:
                        gia_tt = c[1].number_input(f"Giá thị trường{dv}", value=0.0, step=0.01,
                                                   format="%.4f", key=f"gt_{i}")
                        if ma and gia_tu_dong and not gia and not nhap_tay:
                            c[1].markdown('<div class="src">Mã này chưa lấy giá tự động được, nhập tay.</div>',
                                          unsafe_allow_html=True)
                    if gia:
                        st.checkbox("Nhập giá thị trường tay", key=f"tay_{i}")
                    if ma:
                        vi_the.append(dict(ma=ma, ky_han=ky_han, chieu=chieu, so_lot=so_lot,
                                           gia_vao=gia_vao, gia_tt=gia_tt, nguon=gia[1] if gia and not nhap_tay else "Nhập tay"))

    # ------------------------------------------------------------ tính toán
    kq = tinh_tai_khoan(mxv, von, loai_tk, vi_the, ty_gia)
    rows, tong_lai_lo, tong_kq, ts_rong, ti_le = (kq["rows"], kq["tong_lai_lo"], kq["tong_kq"],
                                                  kq["ts_rong"], kq["ti_le"])

    # ------------------------------------------------------------ 3. kết quả
    with st.container(border=True):
        section("3. Kết quả")
        if not tong_kq:
            st.info("👆 Chọn mã hợp đồng ở phần vị thế để bắt đầu tính.")
            return
        muc = muc_canh_bao(ti_le, nguong_cam, nguong_do, nguong_chay)
        trang_thai, icon = core.MUC[muc]
        mau = [XANH, CAM, DO, DEN][muc]

        # Telegram: báo khi xấu đi sang mức mới; về an toàn thì reset
        if tg_bat and tg_chat and telegram_token():
            da_bao = st.session_state.get("muc_da_bao", 0)
            if muc > da_bao:
                ok, _ = core.gui_telegram(telegram_token(), tg_chat, noi_dung_canh_bao(ten_kh, kq, muc, nguong_cam))
                if ok:
                    st.session_state.muc_da_bao = muc
                    st.toast(f"📨 Đã gửi cảnh báo Telegram: {trang_thai}")
            elif muc == 0:
                st.session_state.muc_da_bao = 0

        left, right = st.columns([1.1, 2])
        with left:
            st.markdown(
                f'<div class="status" style="background:{mau}"><div class="txt">{icon} {trang_thai}</div>'
                f'<div class="big">{ti_le:.1%}</div><div style="opacity:.85">Tỉ lệ ký quỹ · {ten_kh}</div></div>',
                unsafe_allow_html=True)
            pos = lambda x: min(max(x / 2, 0), 0.99) * 100
            a, b, c = pos(nguong_chay), pos(nguong_do), pos(nguong_cam)
            st.markdown(
                f'<div class="gauge" style="background: linear-gradient(90deg, {DEN} 0 {a}%, {DO} {a}% {b}%, '
                f'{CAM} {b}% {c}%, {XANH} {c}% 100%)"><span class="pin" style="left:{pos(ti_le)}%"></span></div>'
                f'<div style="font-size:.75rem;color:#6B7A99;display:flex;justify-content:space-between">'
                f'<span>⚫ &lt;{nguong_chay:.0%} · 🔴 &lt;{nguong_do:.0%} · 🟠 &lt;{nguong_cam:.0%} · 🟢 an toàn</span>'
                f'<span>0% – 200%</span></div>', unsafe_allow_html=True)
            if gia_tu_dong:
                st.markdown(f'<div class="src">🔄 Tự cập nhật mỗi {chu_ky} giây · lần cuối '
                            f'{pd.Timestamp.now(tz="Asia/Ho_Chi_Minh"):%H:%M:%S}</div>', unsafe_allow_html=True)
        with right:
            r1 = st.columns(3)
            card(r1[0], "Vốn tài khoản", fmt_vnd(von))
            card(r1[1], "Tổng lãi/lỗ tạm tính", fmt_vnd(tong_lai_lo),
                 "am" if tong_lai_lo < 0 else "duong" if tong_lai_lo > 0 else "")
            card(r1[2], "Tài sản ký quỹ ròng", fmt_vnd(ts_rong))
            st.write("")
            r2 = st.columns(3)
            card(r2[0], "Tổng ký quỹ yêu cầu", fmt_vnd(tong_kq))
            can_nop = max(0, tong_kq * nguong_cam - ts_rong)
            card(r2[1], "Tiền cần nộp để về ngưỡng cam", fmt_vnd(can_nop), "am" if can_nop > 0 else "")
            card(r2[2], "Lỗ thêm tối đa trước ngưỡng cam / đỏ",
                 f"{fmt_vnd(max(0, ts_rong - tong_kq * nguong_cam))}<br>"
                 f"<span style='font-size:1rem;color:#6B7A99'>{fmt_vnd(max(0, ts_rong - tong_kq * nguong_do))}</span>")

        st.write("")
        st.markdown("**Chi tiết từng vị thế**")
        fmt_gia = lambda x: "—" if x is None else f"{x:,.4f}"
        for start in range(0, len(rows), 2):
            cols = st.columns(2)
            for j, r in enumerate(rows[start:start + 2]):
                ll = r["lai_lo"]
                mau_ll = DO if (ll or 0) < 0 else XANH if (ll or 0) > 0 else NAVY
                cols[j].markdown(
                    f'<div class="card pcard"><div style="display:flex;justify-content:space-between">'
                    f'<b style="color:{NAVY}">{r["ma"]} · {r["ky_han"]}</b>'
                    f'<span class="tag">{"🟢 Mua" if r["chieu"] == "Mua" else "🔴 Bán"} {r["so_lot"]} lot</span></div>'
                    f'<div class="src">{r["ten"]} · {r["don_vi_gia"] if isinstance(r["don_vi_gia"], str) else ""} · giá: {r["nguon"]}</div>'
                    f'<div style="display:grid;grid-template-columns:1fr 1fr;gap:.35rem .8rem;margin-top:.5rem">'
                    f'<div><div class="k">Lãi/lỗ (VND)</div><div class="v" style="color:{mau_ll}">'
                    f'{"Thiếu đặc tả" if ll is None else fmt_vnd(ll)}</div></div>'
                    f'<div><div class="k">KQ yêu cầu (VND)</div><div class="v">{fmt_vnd(r["kq_yc"])}</div></div>'
                    f'<div><div class="k">Giá vào → Giá TT</div><div class="v">{r["gia_vao"]:,.4f} → {r["gia_tt"]:,.4f}</div></div>'
                    f'<div><div class="k">🟠 Giá chạm CAM</div><div class="v">{fmt_gia(gia_cham(kq, r, nguong_cam))}</div></div>'
                    f'<div><div class="k">🔴 Giá chạm ĐỎ</div><div class="v">{fmt_gia(gia_cham(kq, r, nguong_do))}</div></div>'
                    f'<div><div class="k">⚫ Giá CHÁY TK</div><div class="v">{fmt_gia(gia_cham(kq, r, nguong_chay))}</div></div>'
                    f'</div></div>', unsafe_allow_html=True)
            st.write("")
        st.caption("Giá cảnh báo: tính riêng từng vị thế, các vị thế khác giữ nguyên giá hiện tại.")
        if tg_chat and telegram_token():
            if st.button("📤 Gửi kết quả hiện tại qua Telegram"):
                ok, msg = core.gui_telegram(telegram_token(), tg_chat, noi_dung_canh_bao(ten_kh, kq, muc, nguong_cam))
                (st.success if ok else st.error)(msg)


vi_the_va_ket_qua()

with st.expander("📋 Bảng ký quỹ & đặc tả hợp đồng MXV"):
    st.dataframe(mxv.reset_index(), hide_index=True, width="stretch")

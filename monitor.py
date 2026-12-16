"""Bộ theo dõi tỉ lệ ký quỹ chạy nền (GitHub Actions), gửi cảnh báo Telegram.

Cấu hình qua biến môi trường (đặt trong GitHub > Settings > Secrets and variables > Actions):
  TELEGRAM_BOT_TOKEN  token bot lấy từ @BotFather
  MONITOR_JSON        danh sách tài khoản cần theo dõi (JSON, xem README). Để trong Secret
                      vì có thông tin khách hàng; KHÔNG ghi vào file trong repo công khai.
Trạng thái lần báo trước lưu ở file STATE_FILE (workflow giữ qua actions/cache) để chỉ báo
khi tài khoản xấu đi sang mức mới, không gửi lặp mỗi lần chạy.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path

import core

STATE_FILE = Path(os.environ.get("STATE_FILE", ".monitor_state.json"))


def main() -> int:
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "")
    raw = os.environ.get("MONITOR_JSON", "")
    if not token or not raw:
        print("Chưa cấu hình TELEGRAM_BOT_TOKEN hoặc MONITOR_JSON, bỏ qua.")
        if not STATE_FILE.exists():
            STATE_FILE.write_text("{}")
        return 0
    cfg = json.loads(raw)
    nguong = cfg.get("nguong", {})
    n_cam, n_do, n_chay = nguong.get("cam", 0.8), nguong.get("do", 0.6), nguong.get("chay", 0.5)
    ty_gia = cfg.get("ty_gia", {"USD": 26080, "JPY": 163, "MYR": 6190})
    chat_mac_dinh = str(cfg.get("chat_id", ""))

    mxv = core.load_mxv()
    state = json.loads(STATE_FILE.read_text()) if STATE_FILE.exists() else {}
    cache_gia: dict = {}

    for tk in cfg.get("tai_khoan", []):
        ten = tk.get("ten", "Tài khoản")
        khoa = hashlib.sha256(ten.encode()).hexdigest()[:12]  # không lưu tên khách vào file trạng thái
        vi_the, thieu_gia = [], []
        for v in tk.get("vi_the", []):
            gia_tt = v.get("gia_tt")
            if gia_tt is None:
                k = (v["ma"], v.get("ky_han", ""))
                if k not in cache_gia:
                    cache_gia[k] = core.lay_gia(*k)
                gia_tt = cache_gia[k][0] if cache_gia[k] else None
            if gia_tt is None:
                thieu_gia.append(v["ma"])
                continue
            vi_the.append({"ky_han": "", "chieu": "Mua", "so_lot": 1, **v, "gia_tt": gia_tt})
        if not vi_the:
            print(f"[{khoa}] không có vị thế tính được (thiếu giá: {thieu_gia})")
            continue

        kq = core.tinh_tai_khoan(mxv, tk.get("von", 0), tk.get("loai", "Cá nhân"), vi_the, ty_gia)
        muc = core.muc_canh_bao(kq["ti_le"], n_cam, n_do, n_chay)
        da_bao = state.get(khoa, 0)
        print(f"[{khoa}] tỉ lệ {kq['ti_le']:.1%} mức {muc} (đã báo {da_bao})")

        if muc > da_bao:
            text = core.noi_dung_canh_bao(ten, kq, muc, n_cam)
            if thieu_gia:
                text += f"\n⚠️ Chưa tính vị thế thiếu giá tự động: {', '.join(thieu_gia)}"
            # gửi cho môi giới (chat_id chung) và cho khách nếu có chat_id riêng
            for chat in {chat_mac_dinh, str(tk.get("chat_id", ""))} - {""}:
                ok, msg = core.gui_telegram(token, chat, text)
                print(f"  gửi tới ...{chat[-4:]}: {msg}")
            state[khoa] = muc
        elif muc == 0:
            state[khoa] = 0

    STATE_FILE.write_text(json.dumps(state))
    return 0


if __name__ == "__main__":
    sys.exit(main())

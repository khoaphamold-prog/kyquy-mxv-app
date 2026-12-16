# Tính tỉ lệ ký quỹ tài khoản – PKD 08

App Streamlit tính tỉ lệ ký quỹ cho tài khoản hàng hóa phái sinh MXV, kèm cảnh báo Telegram.

App: https://kyquy-mxv-pkd08.streamlit.app

> Công cụ tham khảo. Giá thị trường lấy từ Yahoo Finance (giá sở gốc, trễ 10–15 phút), không phải giá MXV.
> Tỉ lệ ký quỹ và lệnh gọi ký quỹ chính thức theo hệ thống của HCT/MXV.

## Tệp

| Tệp | Nội dung |
|---|---|
| `app.py` | Giao diện Streamlit |
| `core.py` | Phần tính toán dùng chung (ký quỹ, lãi/lỗ, giá cảnh báo, gửi Telegram) |
| `monitor.py` | Bộ theo dõi chạy nền, gửi cảnh báo khi tài khoản chạm ngưỡng |
| `mxv_ky_quy.csv` | Mức ký quỹ & đặc tả HĐ. Khi MXV đổi mức KQ, sửa cột `kq_ban_dau` |
| `.github/workflows/canh-bao-ky-quy.yml` | Chạy `monitor.py` mỗi 10 phút trên GitHub Actions |

## Cảnh báo Telegram

### 1. Tạo bot (làm một lần)
1. Trên Telegram, nhắn **@BotFather** → `/newbot` → đặt tên → nhận **bot token** (dạng `123456:ABC...`). Giữ bí mật token này.
2. Mỗi người muốn nhận cảnh báo (bạn và khách) nhắn `/start` cho bot vừa tạo. Bot chỉ gửi được cho người đã nhắn nó trước.
3. Lấy **chat ID**: nhắn **@userinfobot**, nó trả về dãy số ID.

### 2. Cảnh báo trong app (khi app đang mở)
1. share.streamlit.io → app → **⋮ → Settings → Secrets**, dán:
   ```toml
   TELEGRAM_BOT_TOKEN = "token-cua-ban"
   ```
2. Trong app, thanh bên trái → **📨 Cảnh báo Telegram** → bật, nhập chat ID → **Gửi tin thử**.

App gửi tin khi tỉ lệ xấu đi sang mức mới (cam → đỏ → cháy), không gửi lặp. Chỉ chạy khi trang app đang mở.

### 3. Theo dõi 24/7 (không cần mở app)
GitHub repo → **Settings → Secrets and variables → Actions → New repository secret**, tạo 2 secret:

- `TELEGRAM_BOT_TOKEN`: token bot.
- `MONITOR_JSON`: danh sách tài khoản. Để trong Secret vì có thông tin khách, **không** ghi vào file trong repo (repo công khai).

```json
{
  "chat_id": "chat-id-cua-moi-gioi",
  "nguong": {"cam": 0.8, "do": 0.6, "chay": 0.5},
  "ty_gia": {"USD": 26080, "JPY": 163, "MYR": 6190},
  "tai_khoan": [
    {
      "ten": "KH001",
      "von": 100000000,
      "loai": "Cá nhân",
      "chat_id": "chat-id-cua-khach (không bắt buộc)",
      "vi_the": [
        {"ma": "SIE", "ky_han": "03/2027", "chieu": "Mua", "so_lot": 1, "gia_vao": 42.70},
        {"ma": "LRC", "ky_han": "03/2027", "chieu": "Bán", "so_lot": 2, "gia_vao": 4100, "gia_tt": 4050}
      ]
    }
  ]
}
```

- Mã có giá tự động (CBOT, COMEX, NYMEX, ICE US) không cần `gia_tt`. Mã LME, SGX, OSE, BMDX, ICE EU phải có `gia_tt` (cập nhật tay trong secret).
- `von` là vốn hiện tại của tài khoản; khi khách nộp/rút tiền hoặc đóng/mở vị thế thì sửa secret.
- Nên dùng mã tài khoản thay vì họ tên khách trong `ten`.

Kiểm tra: tab **Actions → Cảnh báo ký quỹ Telegram → Run workflow**, xem log.

Lưu ý: GitHub có thể chạy lịch trễ vài phút, và tự tắt lịch chạy của repo công khai nếu repo không có commit nào trong 60 ngày (bật lại trong tab Actions).

# Điều khiển Sonoff qua eWeLink API

Điều khiển thiết bị Sonoff (switch, ổ cắm thông minh) qua đám mây eWeLink bằng Python.

## Yêu cầu

- Python 3.8+
- Tài khoản eWeLink (đã đăng ký trên app eWeLink)

## Cài đặt

```bash
# 1. Clone repo
git clone https://github.com/roshanjames/sonoff-ewelink-python-example.git
cd sonoff-ewelink-python-example

# 2. Tạo virtual environment
python3 -m venv .venv

# 3. Kích hoạt venv
source .venv/bin/activate

# 4. Cài thư viện
pip install aiohttp python-telegram-bot
```

## Cấu hình

Mở file `config.py` và điền thông tin tài khoản eWeLink của bạn:

```python
USERNAME = "email_cua_ban@email.com"
PASSWORD = "mat_khau_cua_ban"
COUNTRY_CODE = "+84"           # Mã quốc gia
TELEGRAM_BOT_TOKEN = "..."     # Token từ @BotFather (bỏ trống nếu ko dùng Telegram)
```

Lưu ý: `COUNTRY_CODE` là mã quốc gia bạn đã đăng ký tài khoản eWeLink (VD: `+84` cho Việt Nam, `+1` cho Mỹ).

## Chạy ứng dụng

### 1. Giao diện CLI (menu console)

```bash
source .venv/bin/activate
python cli.py
```

Menu chính → chọn thiết bị → menu con: `[1] BẬT`, `[2] TẮT`, `[R] Refresh`, `[0] Quay lại`.

### 2. Giao diện GUI (tkinter)

```bash
source .venv/bin/activate
python gui.py
```

Nhấn **"Tìm thiết bị"** → chọn thiết bị trong danh sách → nhấn **BẬT (ON)** / **TẮT (OFF)**.

### 3. Telegram Bot

```bash
source .venv/bin/activate
python telegram_bot.py
```

Các lệnh bot:
- `/start` - Hướng dẫn
- `/devices` - Danh sách thiết bị (có nút bấm)
- `/on <device_id>` - Bật thiết bị
- `/off <device_id>` - Tắt thiết bị

### 4. Script test nhanh

```bash
source .venv/bin/activate
python test_sonoff.py
```

## Cấu trúc project

```
.
├── base.py              # Lớp XRegistryBase (kế thừa từ SonoffLAN của AlexxIT)
├── cloud.py             # Lớp XRegistryCloud - kết nối WebSocket eWeLink
├── sonoff_manager.py    # Lớp SonoffManager wrapper
├── config.py            # Cấu hình tài khoản
├── cli.py               # Giao diện dòng lệnh
├── gui.py               # Giao diện đồ họa (tkinter)
├── telegram_bot.py      # Bot điều khiển qua Telegram
└── test_sonoff.py       # Script demo cơ bản
```

## Xử lý lỗi thường gặp

| Lỗi | Nguyên nhân | Cách fix |
|-----|-------------|----------|
| `AuthError` | Sai email/mật khẩu | Kiểm tra lại `config.py` |
| `E#400` | Sai format params | Thiết bị dùng `switches` array cần gửi `{"switches": [...]}` thay vì `{"switch": "..."}` |
| Kết nối thất bại | Sai country code hoặc mất mạng | Kiểm tra `COUNTRY_CODE` và kết nối internet |

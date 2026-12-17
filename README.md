# Telegram HTML5 Game Module

Module Python độc lập để gắn Telegram HTML5 Game vào nhiều bot dùng
`python-telegram-bot` v21 hoặc v22.

## 1. Cấu trúc

- `telegram_game/`: module dùng chung.
- `games/mot_sach/`: cấu hình mẫu cho Mọt Sách Chạy Trốn.
- `examples/`: ví dụ tích hợp.
- `tests/`: kiểm thử cấu hình và kho lưu phiên.
- `MIGRATION.md`: hướng dẫn thay module cũ.

## 2. Cài đặt

```bash
pip install -r requirements.txt
```

## 3. Đăng ký game với BotFather

Mỗi bot Telegram phải được cấu hình game riêng bằng BotFather. Giá trị
`short_name` trong `GameConfig` phải khớp chính xác với tên ngắn của game
đã đăng ký cho bot đó. Với Mọt Sách, cấu hình hiện tại dùng
`mot_sach_chay_tron`.

Nếu bot có nhiều game đăng ký nhầm/trùng, hãy xác định đúng short name
trong BotFather trước khi chạy; module không tự chọn hoặc xoá game trên BotFather.

## 4. Tích hợp vào bot

Sau khi tạo `Application`, thêm:

```python
from telegram_game import GameConfig, register_game

game_module = register_game(
    app,
    GameConfig(
        short_name="mot_sach_chay_tron",
        game_url="https://higo123.github.io/motsach/",
        db_path="data/mot_sach_game.sqlite3",
        instance_id="mot_sach_chay_tron",
        command="game",
        max_score=100_000,
    ),
)
```

Giữ biến `game_module` trong phạm vi sống của ứng dụng. Không cần sửa
`bot_handlers.py` hay các handler quản lý thành viên/tìm sách.

### Nhiều bot và nhiều game

- Có thể dùng module này trên nhiều bot độc lập; mỗi bot có token, cấu hình
  `short_name`, `instance_id` và file SQLite riêng.
- Mỗi `Application` hiện chỉ nên đăng ký **một game module**. Các bot khác nhau
  chạy các `Application` riêng nên không bị giới hạn này.
- Handler callback chỉ nhận callback có đúng `game_short_name`, không bắt nhầm
  callback nút bấm của các tính năng khác.
- Không dùng chung file SQLite giữa nhiều máy chủ/process nếu chưa có cơ chế
  đồng bộ phù hợp.

## 5. Hành vi

- `/game`: gửi game vào chat hiện tại.
- Khi người chơi bấm Play, module tạo token phiên ngẫu nhiên.
- Phiên được lưu trong SQLite, có thời hạn và ràng buộc với user + instance.
- `/start s_TOKEN_SCORE`: xác thực phiên, dùng một lần, sau đó gọi
  `set_game_score` để cập nhật bảng xếp hạng Telegram.
- Phiên hết hạn được dọn khi tạo phiên mới; số phiên được giới hạn theo từng instance.
- Kết nối SQLite được đóng sau mỗi thao tác.

## 6. Bảo mật điểm số — giới hạn quan trọng

Module xác thực token, người chơi, instance, thời hạn và việc sử dụng một lần.
Tuy nhiên, nếu HTML5 client tự gửi điểm qua deep link thì người chơi có thể
sửa điểm trước khi gửi. `max_score` chỉ là giới hạn trên, KHÔNG phải chống gian lận.
Muốn chống gian lận thực sự, cần chuyển logic tính điểm/kiểm chứng lượt chơi
sang server hoặc thiết kế cơ chế xác thực kết quả có thể kiểm chứng.

## 7. Kiểm thử

```bash
python -m unittest discover -s tests -v
python -m compileall -q telegram_game games examples
```

Kiểm thử tự động bao gồm xác thực cấu hình, thời hạn phiên, giới hạn số phiên,
phạm vi user/instance và chống gửi lại token. CI chạy các kiểm thử này trên
Python 3.10, 3.11 và 3.12. Kiểm thử tự động không thay thế việc chạy bot thật
với token Telegram và thử game trong một nhóm thật.

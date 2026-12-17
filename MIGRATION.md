# Chuyển từ `mot_sach_game.py` sang module độc lập

## Thay đổi trong `main.py`

Xoá import cũ:

```python
from mot_sach_game import register as register_mot_sach_chay_tron
```

Thay bằng:

```python
from telegram_game import GameConfig, register_game
```

Trong `build_application`, thay:

```python
register_motsach(app)
```

bằng:

```python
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

Giữ biến `game_module` trong phạm vi hàm/đối tượng tồn tại suốt vòng đời app
(nếu không cần truy cập sau đó, có thể lưu vào `app.bot_data["mot_sach_game"]`).

Giữ nguyên handler `/start` hiện có. Handler deep-link của game được đăng ký
ở group `-1`, chỉ lọc `/start s_...`; lệnh `/start` thông thường vẫn đi tới
handler trợ giúp ở group `0`.

## Lưu ý triển khai

1. Sao lưu bot hiện tại trước khi thay.
2. Cài dependency trong `requirements.txt`.
3. Copy thư mục `telegram_game/` vào cùng cấp với `main.py`.
4. Cấu hình `short_name` đúng với BotFather.
5. Đảm bảo thư mục `data/` có quyền ghi và được lưu bền vững khi deploy.
6. Chạy unit tests trước khi khởi động bot.
7. Thử `/game`, bấm Play, gửi điểm và thử gửi lại cùng một deep link.

Không xoá `mot_sach_game.py` ngay; giữ làm bản rollback cho đến khi test bot thật thành công.

## Giới hạn kiểm chứng

Gói này không chứa toàn bộ dự án bot (các module `bot_config.py`, `storage.py`,
`baucua_bot.py`, `text_utils.py`, cấu hình triển khai và token). Vì vậy không thể
khẳng định toàn bộ bot khởi động thành công chỉ từ ba file nguồn đã có.

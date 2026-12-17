# Hướng dẫn triển khai tích hợp game vào Telegram Bot

Tài liệu này hướng dẫn gắn module `telegram_game/` vào một bot Python hiện có để chạy game **Mọt Sách Chạy Trốn**. Mục tiêu là thay phần xử lý game cũ bằng module dùng chung, đồng thời giữ nguyên các chức năng khác của bot.

> Phạm vi: tài liệu triển khai module game. Không phải hướng dẫn tạo bot mới từ đầu và không yêu cầu thay đổi cách bot hiện tại chạy polling/webhook.

## 1. Những thứ cần chuẩn bị

- Một bot Telegram đã tạo bằng **@BotFather**.
- Quyền quản trị bot và quyền sửa mã nguồn bot.
- Mã nguồn module trong repository này.
- Python 3.10 trở lên.
- URL game đang hoạt động: `https://higo123.github.io/motsach/`.
- Một thư mục dữ liệu có thể ghi và được lưu bền vững để chứa SQLite.

### Phân biệt hai loại thông tin

| Thông tin | Dùng để làm gì |
|---|---|
| **Bot Token** | Cho chương trình Python đăng nhập và gọi Telegram Bot API. Bot hiện tại đã có cách đọc token thì tiếp tục dùng cách đó. |
| **Game short name** | Tên ngắn của game đã đăng ký trong BotFather; module phải khai báo khớp chính xác. |

Với game này, short name là:

```text
mot_sach_chay_tron
```

**Không gửi Bot Token vào chat, không ghi token vào mã nguồn, README, file cấu hình mẫu hoặc commit Git.** Nếu cần cấu hình token trên máy chủ, dùng biến môi trường hoặc kho secrets của nền tảng triển khai. Không thay cơ chế đọc token hiện có của bot nếu chưa kiểm tra mã nguồn bot.

## 2. Đăng ký game trong BotFather

Thực hiện trong Telegram:

1. Mở cuộc trò chuyện với **@BotFather**.
2. Gửi lệnh `/newgame`.
3. Chọn bot sẽ chạy game.
4. Nhập tên hiển thị, mô tả và ảnh game theo yêu cầu của BotFather.
5. Khi BotFather yêu cầu **Short name**, nhập chính xác:

   ```text
   mot_sach_chay_tron
   ```

6. Hoàn tất và kiểm tra game đã được liên kết với đúng bot.

Nếu game đã được tạo trước đó, không tạo thêm game trùng. Kiểm tra short name hiện có và dùng đúng giá trị đó trong cấu hình ở bước 4.

## 3. Đưa module vào mã nguồn bot

Có hai cách:

- **Cách A — chép package:** tải repository module, sau đó chép nguyên thư mục `telegram_game/` vào cùng cấp với file `main.py` của bot.
- **Cách B — cài từ Git:** chỉ nên dùng khi đã chọn một commit/tag ổn định và quy trình deploy của bot hỗ trợ cài package từ Git. Với lần tích hợp đầu tiên, cách A dễ kiểm soát và dễ rollback hơn.

Sau khi chép, cấu trúc tối thiểu sẽ giống như sau:

```text
bot-project/
├── main.py
├── bot_handlers.py          # nếu bot hiện có
├── mot_sach_game.py         # giữ tạm để rollback
├── telegram_game/
│   ├── __init__.py
│   ├── config.py
│   ├── handlers.py
│   └── session_store.py
├── data/                    # SQLite; cần lưu bền vững
└── requirements.txt
```

Không chép đè toàn bộ dự án bot bằng repository module này. Đây là package bổ sung, không phải bản thay thế bot hiện tại.

## 4. Cài thư viện phụ thuộc

Trong môi trường Python của bot, cài dependency:

```bash
pip install "python-telegram-bot[job-queue]>=21.0,<23.0"
```

Nếu bot có `requirements.txt` riêng, thêm dòng tương ứng vào file đó rồi cài lại:

```bash
pip install -r requirements.txt
```

Nên chạy lệnh trong virtual environment mà bot đang sử dụng, không cài nhầm sang một Python khác.

## 5. Sửa phần đăng ký game trong main.py

### 5.1. Thay import cũ

Nếu bot đang dùng module cũ, bỏ import kiểu:

```python
from mot_sach_game import register as register_mot_sach_chay_tron
```

Thay bằng:

```python
from telegram_game import GameConfig, register_game
```

### 5.2. Đăng ký module sau khi tạo Application

Trong hàm khởi tạo ứng dụng (thường là `build_application()`), sau khi đã có đối tượng `app`, đăng ký game:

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

Nếu mã cũ có lời gọi như:

```python
register_motsach(app)
```

thì thay lời gọi đó bằng đoạn `register_game(...)` phía trên. Lưu ý tên hàm phải đúng; không dùng tên import khác với tên hàm đã gọi.

Giữ tham chiếu `game_module` trong vòng đời của ứng dụng. Nếu cấu trúc hàm của bot không giữ biến cục bộ này, có thể lưu:

```python
app.bot_data["mot_sach_game"] = game_module
```

Không tạo `Application` thứ hai chỉ để chạy game. Đăng ký game vào chính Application hiện tại để dùng chung bot và quy trình polling/webhook.

### 5.3. Giữ nguyên các handler khác

Không xóa hoặc thay thế handler trợ giúp `/start`, handler callback của chức năng tìm sách, quản lý thành viên, lọc nội dung hoặc các chức năng khác.

Module game đã xử lý riêng:
- `/game`: gửi game vào chat hiện tại.
- Deep-link `/start s_TOKEN_SCORE`: xác thực phiên và cập nhật điểm.
- Callback game: chỉ nhận callback có `game_short_name` đúng với short name đã cấu hình.

Handler deep-link được đăng ký ở group `-1`, còn `/start` thông thường tiếp tục đi qua handler hiện có ở group `0`. Không tự ý đổi group hoặc viết thêm một handler tổng quát bắt mọi callback nếu không hiểu thứ tự xử lý của `python-telegram-bot`.

## 6. Cấu hình và ý nghĩa các trường

| Trường | Giá trị mẫu | Ý nghĩa |
|---|---|---|
| `short_name` | `mot_sach_chay_tron` | Phải khớp short name trong BotFather. |
| `game_url` | `https://higo123.github.io/motsach/` | URL HTTPS của game HTML5. |
| `db_path` | `data/mot_sach_game.sqlite3` | Đường dẫn file SQLite lưu phiên chơi. |
| `instance_id` | `mot_sach_chay_tron` | Định danh phiên bản game trong bot này. |
| `command` | `game` | Lệnh Telegram để mở game: `/game`. |
| `max_score` | `100_000` | Giới hạn điểm tối đa được chấp nhận; không phải cơ chế chống gian lận. |

Nếu chạy nhiều bot độc lập, mỗi bot nên có cấu hình, `instance_id` và file SQLite riêng. Không dùng chung một file SQLite trên nhiều máy chủ/process.

## 7. Lưu dữ liệu SQLite bền vững

Module tạo và sử dụng file:

```text
data/mot_sach_game.sqlite3
```

Trước khi chạy:
1. Đảm bảo tiến trình bot có quyền tạo/ghi file trong thư mục `data/`.
2. Trên máy chủ/container, gắn thư mục `data/` vào persistent volume hoặc ổ đĩa bền vững.
3. Không đặt SQLite trong thư mục tạm sẽ bị xóa khi redeploy.
4. Sao lưu file SQLite định kỳ nếu cần giữ dữ liệu phiên trong thời gian vận hành.

Nếu deploy bằng container, cần mount volume cho `/app/data` (điều chỉnh theo working directory thực tế của bot). Nếu deploy trên máy Windows, có thể dùng thư mục `data` cạnh `main.py`, miễn là tiến trình có quyền ghi và thư mục không bị xóa khi cập nhật.

## 8. Kiểm tra trước khi chạy bot thật

Chạy tại thư mục repository module:

```bash
python -m unittest discover -s tests -v
python -m compileall -q telegram_game games examples
```

Chạy kiểm tra compile cho dự án bot sau khi tích hợp:

```bash
python -m compileall -q .
```

Các lệnh trên kiểm tra unit tests và cú pháp Python. Chúng **không** xác nhận BotFather đã cấu hình đúng hoặc Telegram Bot API hoạt động với token thật.

## 9. Kiểm thử thực tế trên Telegram

Sau khi khởi động bot bằng đúng cách hiện tại (polling hoặc webhook), dùng tài khoản Telegram thử lần lượt:

1. Gửi `/start`: bot vẫn trả lời như trước khi tích hợp.
2. Gửi `/game`: bot gửi game vào cuộc trò chuyện.
3. Nhấn **Play**: game mở đúng URL và bắt đầu chơi.
4. Chơi một lượt và gửi điểm: điểm được cập nhật trên Telegram.
5. Gửi lại cùng deep-link điểm số: token đã dùng không được chấp nhận lần thứ hai.
6. Mở các nút callback của chức năng khác: chúng vẫn hoạt động bình thường.
7. Khởi động lại bot rồi thử mở game và gửi điểm của một phiên mới.
8. Kiểm tra file SQLite được tạo/cập nhật trong thư mục dữ liệu bền vững.

Nên thử trong chat riêng trước, sau đó mới thử trong nhóm mà bot được phép gửi game.

## 10. Rollback nếu có lỗi

Không xóa `mot_sach_game.py` ngay sau khi tích hợp.

Nếu bot gặp lỗi:
1. Dừng bot.
2. Khôi phục import module game cũ.
3. Khôi phục lời gọi đăng ký game cũ.
4. Khởi động lại bot và kiểm tra các chức năng.
5. Giữ nguyên file SQLite mới để phục vụ điều tra; không xóa dữ liệu khi chưa xác định nguyên nhân.

Chỉ xóa module cũ sau khi game mới đã được kiểm thử thực tế ổn định.

## 11. Giới hạn bảo mật cần hiểu rõ

Module quản lý token phiên, thời hạn, user, instance và chống dùng lại cùng một token. Tuy nhiên, nếu điểm số được tính ở trình duyệt HTML5 rồi gửi lên qua deep-link, người chơi có thể can thiệp điểm trước khi gửi.

Vì vậy:
- `max_score` chỉ chặn điểm vượt ngưỡng cấu hình.
- Token phiên không chứng minh điểm số là trung thực.
- Đây chưa phải hệ thống chống gian lận hoàn chỉnh.

Nếu sau này cần chống gian lận, phải thiết kế xác minh kết quả ở server hoặc cơ chế mà server có thể kiểm chứng.

## 12. Checklist hoàn tất

- [ ] Bot đã có game short name `mot_sach_chay_tron` trong BotFather.
- [ ] Bot Token vẫn được lưu ở nơi bí mật, không nằm trong Git.
- [ ] Package `telegram_game/` nằm cạnh `main.py`.
- [ ] Đã cài đúng dependency trong môi trường bot.
- [ ] Đã thay import và lời gọi đăng ký module cũ.
- [ ] Handler `/start` thường và callback của chức năng khác vẫn được giữ.
- [ ] SQLite dùng thư mục có quyền ghi và lưu bền vững.
- [ ] Unit tests và compile checks đã chạy.
- [ ] Đã thử `/game`, Play, gửi điểm và gửi lại token.
- [ ] Đã giữ phương án rollback cho đến khi kiểm thử thật thành công.

---

**Trạng thái:** Đây là hướng dẫn tích hợp module. Việc đưa tài liệu vào repository không có nghĩa bot đã được tích hợp, deploy hoặc kiểm thử trực tiếp với Telegram.

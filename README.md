# Cheat Lab Bot — bot Telegram chuyên Cheat Engine / cheat game

Bot Telegram chuyên một mảng duy nhất: **cheat game, Cheat Engine, can thiệp bộ nhớ game**.
Cấu hình chỉ cần **2 thứ: bot token + API key của AI**, điền trên web là bot sống.

---

## 1. Chạy thử trên máy (30 giây)

```bash
cd cheatbot
python3 main.py
```

Mở **http://localhost:8080** → dán token + API key → bấm **Lưu & chạy bot**.

Không cần `pip install` gì cả — project dùng Python thuần (3.9+).

---

## 2. Điền gì vào trang cấu hình

| Ô | Lấy ở đâu |
|---|---|
| **Bot token** | Telegram → [@BotFather](https://t.me/BotFather) → `/mybots` → chọn bot → **API Token** |
| **API key** | Trang quản lý của nhà cung cấp AI (DeepSeek / OpenAI / Gemini / OpenRouter / Groq) |
| **Nhà cung cấp** | Chọn trong danh sách, nó tự điền `base_url` + `model` |
| **Giới hạn câu/ngày** | `0` = không giới hạn |

Lưu xong bot tự khởi động lại. Trang sẽ báo:

```
✅ Token bot hợp lệ — bot @ten_bot_cua_ban
✅ API key hoạt động — model deepseek-chat
🔁 Đã khởi động lại bot với cấu hình mới.
```

Rồi vào Telegram bấm **Start** với bot của bạn, gửi thử một câu.

---

## 3. Bot làm được gì

- Cheat Engine: quét giá trị, unknown initial value, next scan, AOB scan, pointer scan, bảng `.CT`
- Script Lua / auto assembler: injection, hook, nop, multi-level pointer
- Android: GameGuardian, Lua GG, offset, freeze giá trị, speed hack
- Aim theo bone: **head / neck / chest**, view matrix, world-to-screen, ESP
- Debug: inject xong crash, script không ăn, giá trị reset sau restart, anti-cheat chặn
- Hỏi ngoài phạm vi → bot từ chối 1 câu rồi kéo về đúng mảng (đã cài trong `app/prompts.py`)

Lệnh trong chat: `/start` `/help` `/reset` (xoá lịch sử) `/id` (xem lượt còn lại)

---

## 4. Đưa lên server để chạy 24/7

### Cách A — VPS Linux (khuyến nghị, giữ được cấu hình)

```bash
scp -r cheatbot root@IP-SERVER:/opt/
ssh root@IP-SERVER
cd /opt/cheatbot
ADMIN_PASSWORD='mat-khau-manh' bash run.sh
```

Mở `http://IP-SERVER:8080` → điền token + key → xong.
Muốn chạy nền vĩnh viễn thì dùng systemd hoặc `tmux new -s bot 'bash run.sh'`.

### Cách B — Docker

```bash
cd cheatbot
docker compose up -d --build
```

### Cách C — Render (miễn phí)

1. Đẩy thư mục này lên một repo **private** trên GitHub
2. Render → **New** → **Blueprint** → chọn repo (đã có `render.yaml`)
3. Điền các biến khi Render hỏi: `ADMIN_PASSWORD`, `BOT_TOKEN`, `AI_API_KEY`

⚠️ Gói free của Render không có ổ đĩa vĩnh viễn: nếu bạn điền trên web thì sau lần deploy/restart tiếp theo cấu hình sẽ mất. Vì vậy trên Render nên điền bằng **Environment Variables** (`BOT_TOKEN`, `AI_API_KEY`, `AI_BASE_URL`, `AI_MODEL`) — lúc đó web chỉ để xem trạng thái.

⚠️ Gói free cũng ngủ sau ~15 phút không có request. Bot long-polling vẫn tự chạy lại khi trang bị gọi, nhưng muốn bot thức liên tục thì dùng UptimeRobot ping `/healthz` mỗi 10 phút, hoặc lên gói Starter.

---

## 5. Biến môi trường (tuỳ chọn)

Đặt trước khi chạy, sẽ ghi đè giá trị trong `data/config.json`:

| Biến | Ý nghĩa |
|---|---|
| `BOT_TOKEN` | token bot |
| `AI_API_KEY` | API key |
| `AI_BASE_URL` | ví dụ `https://api.deepseek.com/v1` |
| `AI_MODEL` | ví dụ `deepseek-chat` |
| `DAILY_LIMIT` | số câu / người / ngày |
| `ADMIN_PASSWORD` | mật khẩu vào trang cấu hình (nên đặt) |
| `PORT` | cổng web, mặc định `8080` |
| `DATA_DIR` | nơi lưu `config.json` + `bot.db` |

---

## 6. Cấu trúc file

```
cheatbot/
├── main.py               # điểm khởi động: web + bot cùng lúc
├── app/
│   ├── config.py         # đọc/ghi data/config.json
│   ├── store.py          # SQLite: lịch sử chat, đếm lượt theo ngày
│   ├── llm.py            # gọi API AI (OpenAI-compatible)
│   ├── prompts.py        # nhân vật + giới hạn phạm vi của bot
│   ├── bot.py            # long polling Telegram, xử lý tin nhắn
│   └── web.py            # trang cấu hình + /status + /healthz
├── templates/setup.html  # giao diện điền token/key
├── data/                 # tự tạo: config.json, bot.db
├── Dockerfile · render.yaml · run.sh · requirements.txt
```

---

## 7. Bảo mật

- `data/config.json` chứa token bot + API key → **ai có file này là điều khiển được bot và tiêu tiền API của bạn**. Đừng commit, đừng gửi cho người khác.
- Luôn đặt `ADMIN_PASSWORD` khi chạy trên server có IP công khai, không thì ai cũng mở được trang cấu hình.
- Token bot bị lộ thì vào @BotFather → `/revoke` để đổi token mới.

---

## 8. Cập nhật: system prompt, AshnaAI, Python sandbox

**System prompt trên web:** mục *📝 System prompt* trong trang cấu hình. Sửa nội dung rồi bấm lưu là bot dùng ngay (không cần sửa code). Xoá hết nội dung rồi lưu để về mặc định.

**AshnaAI:** mục *✨ AshnaAI*. Điền API key, base URL và model của AshnaAI, rồi chọn "AshnaAI" ở ô *Provider đang dùng*. Có thể điền bằng biến môi trường `ASHNA_API_KEY`, `ASHNA_BASE_URL`, `ASHNA_MODEL` và `AI_PROVIDER=ashna`. Base URL phải tương thích OpenAI (`/chat/completions`).

**Python sandbox (`/py`):**
- Mặc định tắt. Bật ở mục *🐍 Python sandbox* và điền Telegram ID của bạn ở mục *Tuỳ chọn*.
- Chỉ đúng ID đó dùng được. Người khác gửi `/py` sẽ bị từ chối.
- Code chạy trong tiến trình con, giới hạn 10 giây CPU và 256 MB RAM, và có thư mục tạm riêng.
- **Giới hạn quan trọng:** đây không phải sandbox cách ly hoàn toàn. Code vẫn chạy trên máy chủ và có thể truy cập mạng cùng file khác. Chỉ bật khi bạn tin tưởng người điều khiển. Muốn an toàn hơn, chạy bằng Docker với `network_mode: none` và không mount thư mục nhạy cảm.
- Đừng để `ADMIN_PASSWORD` trống khi bật sandbox trên server có IP công khai, vì khi đó bất kỳ ai mở được trang web cũng bật được sandbox.

Biến môi trường mới:

| Biến | Ý nghĩa |
|---|---|
| `AI_PROVIDER` | `custom` hoặc `ashna` |
| `ASHNA_API_KEY` / `ASHNA_BASE_URL` / `ASHNA_MODEL` | cấu hình AshnaAI |
| `SANDBOX_ENABLED` | `1` để bật `/py` |

---

## 9. Python sandbox bằng Docker (thay cho mục 8 phần /py)

Mỗi lệnh `/py` chạy trong một container Docker mới rồi bị xoá. Container:
- không có mạng (`--network none`)
- không có file nào của dự án, không có `data/config.json`, không có token hay API key
- chỉ ghi được vào `/tmp` (64 MB, mất sau khi chạy xong)
- giới hạn 10 giây, 512 MB RAM, 1 CPU, 64 tiến trình, không có quyền Linux nào

**Cài đặt trên máy chủ (cần Docker):**

```bash
docker build -f Dockerfile.pybox -t cheatlab-pybox .
```

Image có sẵn numpy, sympy và pillow. Muốn thêm thư viện thì sửa dòng `pip install` trong `Dockerfile.pybox` rồi build lại.

**Cấu hình trên web:** bật checkbox *Bật lệnh /py*, điền Telegram ID của bạn bè (cách nhau bằng dấu phẩy) và số lượt mỗi người mỗi ngày. Admin luôn dùng được và không bị giới hạn.

**Lưu ý:**
- Bot phải chạy trên máy có Docker, và người chạy bot có quyền gọi Docker. Quyền này tương đương quyền root trên máy, nên chỉ chạy trên máy bạn tin tưởng.
- Docker là lớp cách ly tốt cho nhóm tin cậy nhưng không tuyệt đối. Nếu mở cho người lạ thì nên dùng gVisor hoặc một máy ảo riêng.
- Bộ đếm lượt /py lưu trong bộ nhớ nên sẽ reset khi bot khởi động lại.
- Đặt `ADMIN_PASSWORD` để người khác không sửa được danh sách người dùng trên web.

---

## 10. Chỉ cần dán API key

- **DeepSeek, OpenAI, Gemini, OpenRouter, Groq:** chỉ dán API key vào trang cấu hình. Bot tự nhận nhà cung cấp theo tiền tố key (ví dụ `gsk_` là Groq, `AIza` là Gemini, `sk-or-` là OpenRouter). Với key `sk-` thì bot thử DeepSeek rồi OpenAI. Sau đó bot lấy danh sách model và chọn model phù hợp. Chỉ các nhà cung cấp có trong `app/providers.py` được thử, bot không dò địa chỉ lạ.
- **AshnaAI:** chỉ cần dán API key. Địa chỉ mặc định là `https://api.ashna.ai/v1/api`, bot tự lấy model từ đó. Muốn đổi thì sửa mục *Nâng cao: địa chỉ AshnaAI* hoặc biến môi trường `ASHNA_BASE_URL`.
- Các ô *Nâng cao* chỉ dùng khi muốn ghi đè thủ công. Để trống thì bot tự xử lý.

**Model AshnaAI:** bot ưu tiên `gpt-4.1-mini`, rồi lần lượt `deepseek-v4-flash`, `gemini-2.5-Flash`, `claude-haiku-4.5`. Nếu không có model nào trong số này, bot lấy model chat đầu tiên trong danh sách live. Danh sách đầy đủ (71 model) lấy từ `https://api.ashna.ai/v1/api/models`. Trong trang cấu hình, khi chọn routing trên AshnaAI, hãy chọn **Off** để model bot gửi được dùng đúng.

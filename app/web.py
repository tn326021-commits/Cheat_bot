import hashlib
import html
import json
import os
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import config, llm, models, prompts, store
from .bot import manager, log

TEMPLATE_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "templates", "setup.html"
)
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "").strip()
PORT = int(os.environ.get("PORT") or 8080)
COOKIE = "cheatlab_auth"
_started_at = int(time.time())


def _token_hash():
    return hashlib.sha256(("cheatlab:" + ADMIN_PASSWORD).encode()).hexdigest()


def _model_options(cfg):
    """HTML <option> cho dropdown model: dùng danh sách live nếu có key, kèm danh sách dựng sẵn."""
    cur = models.ensure_default(cfg.get("model"))
    live = models.fetch_live(cfg.get("api_key"))
    groups = []
    if live:
        groups.append(("Model của key này", live))
    for title, ids in models.GROUPS:
        ids = [i for i in ids if not live or i in live or i == cur]
        if ids:
            groups.append((title, ids))
    out, seen = [], set()
    for title, ids in groups:
        opts = []
        for m in ids:
            if m in seen:
                continue
            seen.add(m)
            sel = " selected" if m == cur else ""
            opts.append('<option value="%s"%s>%s</option>' % (html.escape(m), sel, html.escape(m)))
        if opts:
            out.append('<optgroup label="%s">%s</optgroup>' % (html.escape(title), "".join(opts)))
    if cur and cur not in seen:
        out.append('<option value="%s" selected>%s (đang lưu)</option>' % (html.escape(cur), html.escape(cur)))
    return "".join(out)


def render(template_vars):
    with open(TEMPLATE_PATH, "r", encoding="utf-8") as f:
        page = f.read()
    for k, v in template_vars.items():
        page = page.replace("{{%s}}" % k, str(v))
    return page


def check_token(token):
    """Gọi getMe để xác nhận token bot còn sống."""
    try:
        import urllib.request

        base = os.environ.get("TG_API_BASE", "https://api.telegram.org").rstrip("/")
        with urllib.request.urlopen("%s/bot%s/getMe" % (base, token), timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8", "replace"))
        if data.get("ok"):
            return True, "@" + data["result"].get("username", "?")
        return False, str(data.get("description"))[:200]
    except Exception as e:
        return False, str(e)[:200]


class Handler(BaseHTTPRequestHandler):
    server_version = "CheatLabBot"

    def log_message(self, fmt, *args):
        pass

    def _send(self, code, body, ctype="text/html; charset=utf-8", extra=None):
        raw = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(raw)))
        for k, v in (extra or []):
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(raw)

    def _authed(self):
        if not ADMIN_PASSWORD:
            return True
        cookies = self.headers.get("Cookie", "")
        for part in cookies.split(";"):
            if "=" in part:
                k, v = part.strip().split("=", 1)
                if k == COOKIE and v == _token_hash():
                    return True
        return False

    def _page_vars(self, message="", level="ok"):
        cfg = config.load()
        st = manager.status()
        s = store.stats()
        block = ""
        if message:
            block = '<div class="msg %s">%s</div>' % (level, message)
        return {
            "MESSAGE_BLOCK": block,
            "MESSAGE": message,
            "LEVEL": level,
            "BOT_TOKEN_MASK": (
                "Đã lưu: " + config.mask(cfg.get("bot_token"))
                if cfg.get("bot_token")
                else "Dán token lấy từ @BotFather"
            ),
            "API_KEY_MASK": (
                "Đã lưu: " + config.mask(cfg.get("api_key"))
                if cfg.get("api_key")
                else "Dán API key AshnaAI vào đây"
            ),
            "MODEL_OPTIONS": _model_options(cfg),
            "DAILY_LIMIT": cfg.get("daily_limit"),
            "ADMIN_ID": html.escape(str(cfg.get("admin_id") or "")),
            "STATUS_STATE": html.escape(str(st.get("state") or "")),
            "STATUS_BOT": html.escape("@" + st.get("username", "") if st.get("username") else "—"),
            "STATUS_ERROR": html.escape(str(st.get("error") or "")),
            "STAT_USERS": s["users"],
            "STAT_MSGS": s["messages"],
            "STAT_TODAY": s["today"],
            "HAS_TOKEN": "1" if cfg.get("bot_token") else "",
            "HAS_KEY": "1" if cfg.get("api_key") else "",
            "PASSWORD_ON": "1" if ADMIN_PASSWORD else "",
            "SYSTEM_PROMPT": html.escape(cfg.get("system_prompt") or prompts.SYSTEM_PROMPT_VI),
            "DEFAULT_PROMPT": html.escape(prompts.SYSTEM_PROMPT_VI),
            "PROMPT_NOTE": (
                "Đang dùng prompt tuỳ chỉnh. Xoá hết nội dung rồi lưu để về mặc định."
                if cfg.get("system_prompt")
                else "Đang dùng prompt mặc định. Sửa rồi bấm lưu để ghi đè."
            ),
            "SANDBOX_CHECKED": "checked" if cfg.get("sandbox_enabled") else "",
            "SANDBOX_USERS": html.escape(cfg.get("sandbox_users") or ""),
            "PY_DAILY_LIMIT": cfg.get("py_daily_limit", 20),
            "UPTIME": int(time.time() - _started_at),
        }

    def do_GET(self):
        path = urllib.parse.urlparse(self.path).path
        if path == "/healthz":
            return self._send(200, json.dumps({"ok": True}), "application/json")
        if path == "/status":
            st = manager.status()
            st["stats"] = store.stats()
            st["configured"] = config.is_ready()
            return self._send(200, json.dumps(st), "application/json")
        if not self._authed():
            return self._send(200, render_login())
        if path == "/logout":
            return self._send(
                302, "", extra=[("Location", "/"), ("Set-Cookie", "%s=; Path=/; Max-Age=0" % COOKIE)]
            )
        page = render(self._page_vars())
        return self._send(200, page)

    def do_POST(self):
        path = urllib.parse.urlparse(self.path).path
        length = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(length).decode("utf-8", "replace")
        form = {k: v[0] for k, v in urllib.parse.parse_qs(body).items()}

        if path == "/login":
            if not ADMIN_PASSWORD or form.get("password") == ADMIN_PASSWORD:
                return self._send(
                    302,
                    "",
                    extra=[
                        ("Location", "/"),
                        (
                            "Set-Cookie",
                            "%s=%s; Path=/; HttpOnly; Max-Age=86400"
                            % (COOKIE, _token_hash()),
                        ),
                    ],
                )
            return self._send(200, render_login(), ctype="text/html; charset=utf-8")

        if not self._authed():
            return self._send(403, "Forbidden")

        if path == "/save":
            cur = config.load()
            model = (form.get("model") or "").strip()
            if model not in models.all_ids():
                # model lạ (vd key có model mới) vẫn cho lưu, nhưng chỉ nhận id hợp lệ dạng chuỗi ngắn
                model = model if model and len(model) <= 64 else (cur.get("model") or config.ASHNA_MODEL_DEFAULT)
            updates = {
                "base_url": config.ASHNA_BASE_URL,
                "model": model,
                "daily_limit": form.get("daily_limit") or cur.get("daily_limit"),
                "admin_id": form.get("admin_id") or "",
            }
            token = (form.get("bot_token") or "").strip()
            key = (form.get("api_key") or "").strip()
            updates["bot_token"] = token or cur.get("bot_token")
            updates["api_key"] = key or cur.get("api_key")
            sp = (form.get("system_prompt") or "").strip()
            # Nếu để nguyên prompt mặc định thì không lưu đè, để sau này sửa mặc định vẫn có hiệu lực
            updates["system_prompt"] = "" if sp == prompts.SYSTEM_PROMPT_VI.strip() else sp
            updates["sandbox_enabled"] = form.get("sandbox_enabled") == "1"
            updates["sandbox_users"] = form.get("sandbox_users") or ""
            updates["py_daily_limit"] = form.get("py_daily_limit") or cur.get("py_daily_limit")
            cfg = config.save(updates)

            notes = []
            level = "ok"
            if cfg.get("bot_token"):
                ok, info = check_token(cfg["bot_token"])
                if ok:
                    notes.append("✅ Token bot hợp lệ — bot %s" % info)
                else:
                    level = "err"
                    notes.append("❌ Token bot không dùng được: %s" % info)
            else:
                level = "err"
                notes.append("❌ Chưa có bot token")

            _, key_, model_ = config.active(cfg)
            if key_:
                try:
                    llm.ping(cfg, timeout=25)
                    notes.append("✅ AshnaAI key hoạt động — model %s" % model_)
                except Exception as e:
                    level = "warn" if level == "ok" else level
                    notes.append("⚠️ AshnaAI key/model chưa kiểm tra được: %s" % (str(e)[:180]))
            else:
                level = "err"
                notes.append("❌ Chưa có API key AshnaAI")

            manager.restart()
            notes.append("🔁 Đã khởi động lại bot với cấu hình mới.")
            page = render(self._page_vars("<br>".join(notes), level))
            return self._send(200, page)

        if path == "/save-prompt":
            sp = (form.get("system_prompt") or "").strip()
            if sp == prompts.SYSTEM_PROMPT_VI.strip():
                sp = ""  # giống mặc định thì lưu rỗng để theo bản mặc định của code
            if not sp:
                cfg = config.save({"system_prompt": ""})
                page = render(self._page_vars(
                    "♻️ Prompt đang để trống → bot dùng prompt mặc định.<br>"
                    "✅ Đã lưu system prompt. Có hiệu lực từ câu hỏi tiếp theo (không cần khởi động lại bot).", "ok"))
                return self._send(200, page)
            cfg = config.save({"system_prompt": sp})
            page = render(self._page_vars(
                "✅ Đã lưu system prompt (%d ký tự). Có hiệu lực từ câu hỏi tiếp theo (không cần khởi động lại bot)."
                % len(sp), "ok"))
            return self._send(200, page)

        if path == "/reset-prompt":
            config.save({"system_prompt": ""})
            page = render(self._page_vars(
                "♻️ Đã khôi phục system prompt mặc định. Có hiệu lực từ câu hỏi tiếp theo.", "ok"))
            return self._send(200, page)

        if path == "/restart":
            manager.restart()
            page = render(self._page_vars("🔁 Đã khởi động lại bot.", "ok"))
            return self._send(200, page)

        if path == "/clear-history":
            chat_id = form.get("chat_id") or ""
            if chat_id.strip():
                store.clear_history(int(chat_id))
            page = render(self._page_vars("🧹 Đã xoá lịch sử chat của %s." % chat_id, "ok"))
            return self._send(200, page)

        return self._send(404, "not found")


def render_login(error=""):
    err = '<div class="msg err">Sai mật khẩu.</div>' if error else ""
    return (
        "<!DOCTYPE html><html lang='vi'><head><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width,initial-scale=1'>"
        "<title>Đăng nhập</title><style>"
        "body{margin:0;min-height:100vh;display:grid;place-items:center;background:#0b0e14;"
        "color:#e6edf7;font:15px/1.6 -apple-system,Segoe UI,Roboto,sans-serif;padding:20px}"
        ".card{width:100%;max-width:380px;background:#121724;border:1px solid #1f2937;"
        "border-radius:16px;padding:24px}h1{font-size:18px;margin:0 0 16px}"
        "input{width:100%;background:#0f1420;border:1px solid #1f2937;color:#e6edf7;"
        "border-radius:10px;padding:12px;margin-bottom:14px;outline:none}"
        "button{width:100%;border:0;border-radius:10px;padding:12px;font-weight:700;"
        "background:linear-gradient(135deg,#39d98a,#2bb673);color:#04170e;cursor:pointer}"
        ".msg{border-radius:10px;padding:10px 12px;margin-bottom:14px;font-size:13px;"
        "background:rgba(239,68,68,.1);border:1px solid rgba(239,68,68,.35)}"
        "p{color:#8b98ad;font-size:13px;margin:0 0 14px}</style></head><body>"
        "<form class='card' method='post' action='/login'><h1>🔒 Cần mật khẩu</h1>"
        + err
        + "<p>Trang cấu hình được bảo vệ bằng ADMIN_PASSWORD.</p>"
        "<input type='password' name='password' placeholder='Mật khẩu' autofocus required>"
        "<button type='submit'>Vào</button></form></body></html>"
    )


LOGIN_BODY = """
<div class="card">
  <h1>🔒 Cần mật khẩu</h1>
  <p class="muted">Trang cấu hình này được bảo vệ bằng ADMIN_PASSWORD.</p>
  <form method="post" action="/login">
    <label>Mật khẩu quản trị</label>
    <input type="password" name="password" autofocus required>
    <button class="btn" type="submit">Vào</button>
  </form>
</div>
"""


def serve():
    httpd = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    log("web cấu hình: http://0.0.0.0:%s" % PORT)
    httpd.serve_forever()

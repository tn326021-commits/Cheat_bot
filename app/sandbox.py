"""Chạy code Python trong container Docker riêng cho từng lệnh /py.

Container không có: mạng, file của dự án (data/config.json), biến môi trường,
bot token hay API key. Code được truyền qua stdin, nên không cần mount thư mục.
"""
import os
import shutil
import subprocess
import threading
import time
import uuid

IMAGE = os.environ.get("PYBOX_IMAGE", "cheatlab-pybox")
TIMEOUT = 10          # giây chạy code bên trong container
MAX_CODE = 6000       # ký tự
MAX_OUT = 3000        # ký tự gửi lại Telegram
MEMORY = "512m"
CPUS = "1"
PIDS = "64"

_lock = threading.Lock()
_usage = {}           # (chat_id, ngày) -> số lượt đã dùng; reset khi bot khởi động lại


def strip_fence(text):
    s = (text or "").strip()
    if s.startswith("```"):
        s = s.split("\n", 1)[1] if "\n" in s else ""
        s = s.rstrip()
        if s.endswith("```"):
            s = s[:-3]
    return s.strip()


def is_admin(chat_id, cfg):
    admin = str(cfg.get("admin_id") or "").strip()
    return bool(admin) and str(chat_id) == admin


def is_allowed(chat_id, cfg):
    """Admin hoặc Telegram ID nằm trong danh sách sandbox_users (phân tách bằng dấu phẩy)."""
    if is_admin(chat_id, cfg):
        return True
    raw = str(cfg.get("sandbox_users") or "").replace(";", ",").replace("\n", ",")
    users = {u.strip() for u in raw.split(",") if u.strip()}
    return str(chat_id) in users


def take_quota(chat_id, limit):
    """Trả về False nếu người này đã hết lượt trong ngày. limit <= 0 nghĩa là không giới hạn."""
    if limit <= 0:
        return True
    key = (str(chat_id), time.strftime("%Y-%m-%d"))
    with _lock:
        used = _usage.get(key, 0)
        if used >= limit:
            return False
        _usage[key] = used + 1
    return True


def docker_available():
    return shutil.which("docker") is not None


def _docker_cmd(name):
    return [
        "docker", "run", "--rm", "-i",
        "--name", name,
        "--network", "none",
        "--read-only",
        "--tmpfs", "/tmp:rw,size=64m,mode=1777",
        "--workdir", "/tmp",
        "--memory", MEMORY, "--memory-swap", MEMORY,
        "--cpus", CPUS,
        "--pids-limit", PIDS,
        "--cap-drop", "ALL",
        "--security-opt", "no-new-privileges",
        "--user", "65534:65534",
        IMAGE,
        "timeout", "-s", "KILL", str(TIMEOUT),
        "python", "-I", "-",
    ]


def run_python(code):
    if not code:
        return "Code rỗng."
    if len(code) > MAX_CODE:
        return "Code quá dài (tối đa %d ký tự)." % MAX_CODE
    if not docker_available():
        return "⚠️ Máy chủ chưa cài Docker nên không chạy được /py."

    name = "pybox_" + uuid.uuid4().hex[:12]
    try:
        proc = subprocess.run(
            _docker_cmd(name),
            input=code.encode("utf-8"),
            capture_output=True,
            timeout=TIMEOUT + 10,
        )
    except subprocess.TimeoutExpired:
        subprocess.run(["docker", "kill", name], capture_output=True, timeout=10)
        return "⏱ Quá %s giây, đã dừng." % TIMEOUT
    except Exception as e:
        return "Lỗi khi chạy: %s" % e

    out = (proc.stdout or b"").decode("utf-8", "replace")
    err = (proc.stderr or b"").decode("utf-8", "replace")

    if proc.returncode == 125:  # lỗi của chính Docker (thường là chưa có image)
        if "Unable to find image" in err or "No such image" in err or "pull access denied" in err:
            return ("⚠️ Chưa có image %s. Trên máy chủ chạy:\n"
                    "docker build -f Dockerfile.pybox -t %s ." % (IMAGE, IMAGE))
        return "⚠️ Lỗi Docker: " + err.strip()[-300:]

    text = out
    if err.strip():
        text += ("\n" if text else "") + "[stderr]\n" + err
    if not text.strip():
        text = "(không có output, exit code %s)" % proc.returncode
    if len(text) > MAX_OUT:
        text = text[:MAX_OUT] + "\n…(đã cắt bớt)"
    return text

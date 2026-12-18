import json
import os
import threading

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.environ.get("DATA_DIR", os.path.join(BASE_DIR, "data"))
CONFIG_PATH = os.environ.get("CONFIG_PATH", os.path.join(DATA_DIR, "config.json"))

# AshnaAI là nhà cung cấp duy nhất: base URL cố định, không cho sửa từ web.
ASHNA_BASE_URL = "https://api.ashna.ai/v1/api"
ASHNA_MODEL_DEFAULT = "gpt-4.1-mini"

DEFAULTS = {
    "bot_token": "",
    "api_key": "",
    "base_url": ASHNA_BASE_URL,
    "model": ASHNA_MODEL_DEFAULT,
    # rỗng = dùng system prompt mặc định trong app/prompts.py
    "system_prompt": "",
    # Python sandbox: chỉ admin dùng được lệnh /py, mặc định tắt
    "sandbox_enabled": False,
    # Telegram ID được dùng /py (ngăn cách bằng dấu phẩy). Admin luôn dùng được.
    "sandbox_users": "",
    # Số lượt /py mỗi người mỗi ngày (0 = không giới hạn). Admin không bị giới hạn.
    "py_daily_limit": 20,
    "daily_limit": 40,
    "admin_id": "",
    "language": "vi",
    "max_history": 12,
    "temperature": 0.7,
}

_lock = threading.RLock()
_cache = None


def _ensure_dir():
    os.makedirs(DATA_DIR, exist_ok=True)


def _read_file():
    cfg = dict(DEFAULTS)
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                cfg.update(json.load(f) or {})
        except Exception:
            pass
    # Tương thích config.json cũ: trước đây có ashna_api_key / ashna_model / provider
    if not str(cfg.get("api_key") or "").strip() and str(cfg.get("ashna_api_key") or "").strip():
        cfg["api_key"] = cfg["ashna_api_key"]
    if str(cfg.get("ashna_model") or "").strip() and (
        not str(cfg.get("model") or "").strip() or cfg.get("model") == DEFAULTS["model"]
    ):
        cfg["model"] = cfg["ashna_model"]
    cfg["base_url"] = ASHNA_BASE_URL
    for legacy in ("provider", "detected_provider", "ashna_api_key", "ashna_base_url", "ashna_model"):
        cfg.pop(legacy, None)
    return cfg


def load():
    global _cache
    with _lock:
        if _cache is not None:
            return dict(_cache)
        cfg = _read_file()
        env = os.environ
        if env.get("BOT_TOKEN"):
            cfg["bot_token"] = env["BOT_TOKEN"].strip()
        for name in ("ASHNA_API_KEY", "AI_API_KEY"):
            if env.get(name):
                cfg["api_key"] = env[name].strip()
        for name in ("ASHNA_MODEL", "AI_MODEL"):
            if env.get(name):
                cfg["model"] = env[name].strip()
        if env.get("SANDBOX_ENABLED"):
            cfg["sandbox_enabled"] = env["SANDBOX_ENABLED"].strip() == "1"
        if env.get("DAILY_LIMIT"):
            try:
                cfg["daily_limit"] = max(0, int(env["DAILY_LIMIT"]))
            except Exception:
                pass
        _cache = cfg
        return dict(cfg)


def save(updates):
    global _cache
    with _lock:
        cfg = _read_file()
        for k, v in updates.items():
            if k in DEFAULTS:
                cfg[k] = v
        cfg["bot_token"] = str(cfg.get("bot_token") or "").strip()
        cfg["api_key"] = str(cfg.get("api_key") or "").strip()
        cfg["base_url"] = ASHNA_BASE_URL
        cfg["model"] = str(cfg.get("model") or ASHNA_MODEL_DEFAULT).strip()
        cfg["system_prompt"] = str(cfg.get("system_prompt") or "").strip()
        cfg["sandbox_enabled"] = bool(cfg.get("sandbox_enabled"))
        cfg["sandbox_users"] = str(cfg.get("sandbox_users") or "").strip()
        try:
            cfg["py_daily_limit"] = max(0, int(cfg.get("py_daily_limit") or 0))
        except Exception:
            cfg["py_daily_limit"] = DEFAULTS["py_daily_limit"]
        try:
            cfg["daily_limit"] = max(0, int(cfg.get("daily_limit") or 0))
        except Exception:
            cfg["daily_limit"] = DEFAULTS["daily_limit"]
        try:
            cfg["max_history"] = max(0, int(cfg.get("max_history") or 0))
        except Exception:
            cfg["max_history"] = DEFAULTS["max_history"]
        _ensure_dir()
        tmp = CONFIG_PATH + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
        os.replace(tmp, CONFIG_PATH)
        try:
            os.chmod(CONFIG_PATH, 0o600)
        except Exception:
            pass
        _cache = cfg
        return dict(cfg)


def active(cfg=None):
    """Trả về (base_url, api_key, model) của AshnaAI."""
    cfg = cfg or load()
    return (
        str(cfg.get("base_url") or ASHNA_BASE_URL).rstrip("/"),
        str(cfg.get("api_key") or ""),
        str(cfg.get("model") or ""),
    )


def is_ready(cfg=None):
    cfg = cfg or load()
    _, key, _ = active(cfg)
    return bool(cfg.get("bot_token")) and bool(key)


def mask(value):
    value = str(value or "")
    if len(value) <= 8:
        return "*" * len(value)
    return value[:4] + "*" * 8 + value[-4:]

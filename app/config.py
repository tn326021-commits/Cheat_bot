import json
import os
import threading

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.environ.get("DATA_DIR", os.path.join(BASE_DIR, "data"))
CONFIG_PATH = os.environ.get("CONFIG_PATH", os.path.join(DATA_DIR, "config.json"))

DEFAULTS = {
    "bot_token": "",
    "api_key": "",
    "base_url": "https://api.deepseek.com/v1",
    "model": "deepseek-chat",
    # provider đang dùng: "custom" (ô API chung) hoặc "ashna" (AshnaAI)
    "provider": "custom",
    # Nhà cung cấp được tự nhận từ API key (ví dụ "deepseek", "groq")
    "detected_provider": "",
    "ashna_api_key": "",
    "ashna_base_url": "https://api.ashna.ai/v1/api",
    "ashna_model": "gpt-4.1-mini",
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
    if not str(cfg.get("ashna_base_url") or "").strip():
        cfg["ashna_base_url"] = DEFAULTS["ashna_base_url"]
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
        if env.get("AI_API_KEY"):
            cfg["api_key"] = env["AI_API_KEY"].strip()
        if env.get("AI_BASE_URL"):
            cfg["base_url"] = env["AI_BASE_URL"].strip()
        if env.get("AI_MODEL"):
            cfg["model"] = env["AI_MODEL"].strip()
        if env.get("AI_PROVIDER"):
            cfg["provider"] = env["AI_PROVIDER"].strip()
        if env.get("ASHNA_API_KEY"):
            cfg["ashna_api_key"] = env["ASHNA_API_KEY"].strip()
        if env.get("ASHNA_BASE_URL"):
            cfg["ashna_base_url"] = env["ASHNA_BASE_URL"].strip()
        if env.get("ASHNA_MODEL"):
            cfg["ashna_model"] = env["ASHNA_MODEL"].strip()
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
        cfg["base_url"] = str(cfg.get("base_url") or DEFAULTS["base_url"]).strip().rstrip("/")
        cfg["model"] = str(cfg.get("model") or DEFAULTS["model"]).strip()
        cfg["provider"] = "ashna" if cfg.get("provider") == "ashna" else "custom"
        cfg["ashna_api_key"] = str(cfg.get("ashna_api_key") or "").strip()
        cfg["ashna_base_url"] = str(cfg.get("ashna_base_url") or DEFAULTS["ashna_base_url"]).strip().rstrip("/")
        cfg["ashna_model"] = str(cfg.get("ashna_model") or "").strip()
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
    """Trả về (base_url, api_key, model) của provider đang chọn."""
    cfg = cfg or load()
    if cfg.get("provider") == "ashna":
        return (
            str(cfg.get("ashna_base_url") or "").rstrip("/"),
            str(cfg.get("ashna_api_key") or ""),
            str(cfg.get("ashna_model") or ""),
        )
    return (
        str(cfg.get("base_url") or "").rstrip("/"),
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

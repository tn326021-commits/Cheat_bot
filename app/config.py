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


def load():
    global _cache
    with _lock:
        if _cache is not None:
            return dict(_cache)
        cfg = dict(DEFAULTS)
        if os.path.exists(CONFIG_PATH):
            try:
                with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                    cfg.update(json.load(f) or {})
            except Exception:
                pass
        if os.environ.get("BOT_TOKEN"):
            cfg["bot_token"] = os.environ["BOT_TOKEN"].strip()
        if os.environ.get("AI_API_KEY"):
            cfg["api_key"] = os.environ["AI_API_KEY"].strip()
        if os.environ.get("AI_BASE_URL"):
            cfg["base_url"] = os.environ["AI_BASE_URL"].strip()
        if os.environ.get("AI_MODEL"):
            cfg["model"] = os.environ["AI_MODEL"].strip()
        if os.environ.get("DAILY_LIMIT"):
            try:
                cfg["daily_limit"] = max(0, int(os.environ["DAILY_LIMIT"]))
            except Exception:
                pass
        _cache = cfg
        return dict(cfg)


def save(updates):
    global _cache
    with _lock:
        cfg = dict(DEFAULTS)
        if os.path.exists(CONFIG_PATH):
            try:
                with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                    cfg.update(json.load(f) or {})
            except Exception:
                pass
        for k, v in updates.items():
            if k in DEFAULTS:
                cfg[k] = v
        cfg["bot_token"] = str(cfg.get("bot_token") or "").strip()
        cfg["api_key"] = str(cfg.get("api_key") or "").strip()
        cfg["base_url"] = str(cfg.get("base_url") or DEFAULTS["base_url"]).strip().rstrip("/")
        cfg["model"] = str(cfg.get("model") or DEFAULTS["model"]).strip()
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


def is_ready(cfg=None):
    cfg = cfg or load()
    return bool(cfg.get("bot_token")) and bool(cfg.get("api_key"))


def mask(value):
    value = str(value or "")
    if len(value) <= 8:
        return "*" * len(value)
    return value[:4] + "*" * 8 + value[-4:]

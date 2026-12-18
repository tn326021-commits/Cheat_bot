"""Tự nhận nhà cung cấp AI từ API key và tự chọn model.

Chỉ thử các nhà cung cấp có trong PRESETS (địa chỉ cố định, đã biết trước).
Không dò địa chỉ lạ trên internet.
"""
import json
import urllib.error
import urllib.request

PRESETS = [
    {
        "id": "deepseek", "name": "DeepSeek",
        "base_url": "https://api.deepseek.com/v1",
        "model": "deepseek-chat",
        "prefixes": ["sk-"],
        "prefer": ["deepseek-chat"],
    },
    {
        "id": "openrouter", "name": "OpenRouter",
        "base_url": "https://openrouter.ai/api/v1",
        "model": "deepseek/deepseek-chat",
        "prefixes": ["sk-or-"],
        "prefer": ["deepseek/deepseek-chat"],
    },
    {
        "id": "groq", "name": "Groq",
        "base_url": "https://api.groq.com/openai/v1",
        "model": "llama-3.3-70b-versatile",
        "prefixes": ["gsk_"],
        "prefer": ["llama-3.3-70b-versatile"],
    },
    {
        "id": "gemini", "name": "Google Gemini",
        "base_url": "https://generativelanguage.googleapis.com/v1beta/openai",
        "model": "gemini-2.0-flash",
        "prefixes": ["AIza"],
        "prefer": ["gemini-2.0-flash"],
    },
    {
        "id": "openai", "name": "OpenAI",
        "base_url": "https://api.openai.com/v1",
        "model": "gpt-4o-mini",
        "prefixes": ["sk-"],
        "prefer": ["gpt-4o-mini"],
    },
]

# Địa chỉ API của AshnaAI (dùng chung cho mọi protocol)
ASHNA_BASE_URL = "https://api.ashna.ai/v1/api"
# Model mặc định của AshnaAI: chọn model cân bằng giá và chất lượng, có trong danh sách 71 model
ASHNA_MODEL_DEFAULT = "gpt-4.1-mini"
# Thứ tự ưu tiên khi lấy danh sách model live của AshnaAI
ASHNA_PREFERRED = [
    "gpt-4.1-mini",
    "deepseek-v4-flash",
    "gemini-2.5-Flash",
    "claude-haiku-4.5",
]

# Các model không dùng để chat
SKIP_WORDS = ("embed", "whisper", "tts", "image", "dall", "moderation", "rerank", "audio")


def by_id(pid):
    for p in PRESETS:
        if p["id"] == pid:
            return p
    return None


def _candidates(key):
    """Nhà cung cấp có tiền tố khớp với key, ưu tiên tiền tố dài hơn (sk-or- trước sk-)."""
    matched = []
    for p in PRESETS:
        lens = [len(x) for x in p["prefixes"] if key.startswith(x)]
        if lens:
            matched.append((max(lens), p))
    if matched:
        matched.sort(key=lambda t: -t[0])
        return [p for _, p in matched]
    return list(PRESETS)  # không khớp tiền tố nào: thử lần lượt các nhà cung cấp đã biết


def fetch_models(base, key, timeout=10):
    req = urllib.request.Request(
        base.rstrip("/") + "/models",
        headers={"Authorization": "Bearer " + key, "User-Agent": "cheatlab-client/1.0"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8", "replace"))
    ids = [m.get("id", "") for m in data.get("data", []) if isinstance(m, dict)]
    return [i for i in ids if i]


def pick_model(preset_prefer, fallback, models):
    if not models:
        return fallback
    for want in preset_prefer:
        for m in models:
            if m == want or m.endswith("/" + want):
                return m
    for m in models:
        if not any(w in m.lower() for w in SKIP_WORDS):
            return m
    return fallback or models[0]


def identify(key):
    """Trả về (preset, base_url, model, lỗi). Nếu lỗi thì preset là None."""
    key = (key or "").strip()
    if not key:
        return None, "", "", "Chưa có API key."
    tried = []
    for p in _candidates(key):
        try:
            models = fetch_models(p["base_url"], key)
        except urllib.error.HTTPError as e:
            tried.append("%s HTTP %s" % (p["name"], e.code))
            continue
        except Exception as e:
            tried.append("%s: %s" % (p["name"], str(e)[:80]))
            continue
        model = pick_model(p["prefer"], p["model"], models)
        return p, p["base_url"], model, ""
    return None, "", "", "Không nhận ra nhà cung cấp của API key này (%s)." % "; ".join(tried)


def identify_ashna(base, key):
    """AshnaAI: chỉ cần API key, base URL mặc định là ASHNA_BASE_URL. Trả về (model, lỗi)."""
    base = (base or "").strip().rstrip("/") or ASHNA_BASE_URL
    try:
        models = fetch_models(base, key)
    except Exception as e:
        return "", "Không lấy được danh sách model AshnaAI: %s" % str(e)[:160]
    model = pick_model(ASHNA_PREFERRED, ASHNA_MODEL_DEFAULT, models)
    if not model:
        return "", "AshnaAI không trả về model nào dùng được."
    return model, ""

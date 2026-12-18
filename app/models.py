"""Danh sách model của AshnaAI (dùng cho dropdown trong trang cấu hình).

Nguồn: https://www.ashna.ai/api-docs (71 model id).
Nếu có API key, trang cấu hình có thể lấy danh sách live qua GET /api/models;
danh sách dưới đây là phương án dự phòng khi chưa có key / không gọi được API.
"""
import json
import urllib.request

from .config import ASHNA_BASE_URL, ASHNA_MODEL_DEFAULT

USER_AGENT = "cheatlab-client/1.0"

# (tên nhóm, [model id, ...]) — model hay dùng xếp trước
GROUPS = [
    ("Phổ biến", ["gpt-4.1-mini", "gpt-4o-mini", "glm-5.3-flash", "deepseek-v4-flash", "ashna-x1"]),
    ("OpenAI", [
        "gpt-6-luna", "gpt-6-sol", "gpt-6-astra", "gpt-5.6-luna", "gpt-5.6-sol", "gpt-5.6-terra",
        "gpt-5.5", "gpt-5.4", "gpt-5.4-thinking", "gpt-5.3-codex", "gpt-5.2", "gpt-5.2-codex",
        "gpt-5.2-thinking", "gpt-5.1", "gpt-5.1-codex", "gpt-5-codex", "gpt-5", "gpt-5-mini",
        "gpt-oss-120b", "gpt-oss-20b", "gpt-o4-mini", "gpt-4.1", "gpt-4.1-mini", "gpt-4.1-nano",
        "gpt-o3-mini", "gpt-o1", "gpt-4o-mini", "gpt-4o", "gpt-6.1-sol", "gpt-6.1-terra",
    ]),
    ("Anthropic (Claude)", [
        "claude-fable-5", "claude-opus-5", "claude-sonnet-5", "claude-opus-4.5",
        "claude-haiku-4.5", "claude-sonnet-4.5", "claude-opus-4.1",
    ]),
    ("Google (Gemini)", [
        "gemini-3.5-Flash", "gemini-3.1-Flash-Lite", "gemini-3.1-Pro", "gemini-3-Flash-Preview",
        "gemini-2.5-Flash-Lite", "gemini-2.5-Flash", "gemini-2.5-Pro", "gemini-3.5-flash-lite",
        "gemini-3.8-flash", "gemini-4-carbon", "gemini-4-hydrogen", "gemini-4-neon",
    ]),
    ("DeepSeek", ["deepseek-v4.1-flash", "deepseek-v4-flash", "deepseek-v4-pro", "deepseek-v4.1-flash-1214"]),
    ("GLM", ["glm-5.3", "glm-5.3-flash", "glm-5.2"]),
    ("Kimi", ["kimi-k3", "kimi-k2.7-code", "kimi-2.6", "kimi-k2.5-thinking", "kimi-k2-thinking", "kimi-k3.1-pro"]),
    ("xAI (Grok)", ["grok-4.3", "grok-4-1-non-reasoning"]),
    ("Mistral", ["mistral-large-3", "mistral-3b-latest", "mistral-open-8.22B"]),
    ("Khác", ["ashna-x1", "nemotron-ultra", "inkling", "mercury-3"]),
]

# Các model không dùng để chat
SKIP_WORDS = ("embed", "whisper", "tts", "image", "dall", "moderation", "rerank", "audio")


def all_ids():
    seen, out = set(), []
    for _, ids in GROUPS:
        for m in ids:
            if m not in seen:
                seen.add(m)
                out.append(m)
    return out


def fetch_live(key, base=None, timeout=10):
    """Lấy danh sách model id live từ AshnaAI. Trả về list (rỗng nếu lỗi)."""
    key = (key or "").strip()
    if not key:
        return []
    req = urllib.request.Request(
        (base or ASHNA_BASE_URL).rstrip("/") + "/models",
        headers={"Authorization": "Bearer " + key, "User-Agent": USER_AGENT},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8", "replace"))
    except Exception:
        return []
    ids = [m.get("id", "") for m in data.get("data", []) if isinstance(m, dict)]
    return [i for i in ids if i and not any(w in i.lower() for w in SKIP_WORDS)]


def ensure_default(model_id):
    """Nếu model đang lưu không còn trong danh sách thì giữ nguyên (vẫn cho chọn)."""
    return (model_id or "").strip() or ASHNA_MODEL_DEFAULT

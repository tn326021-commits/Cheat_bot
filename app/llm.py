import json
import urllib.error
import urllib.request

from . import config


class LLMError(Exception):
    pass


def chat(cfg, messages, timeout=90):
    base, key, model = config.active(cfg)
    if not base or not key or not model:
        raise LLMError("Thiếu base_url / api_key / model")

    url = base + "/chat/completions"
    payload = {
        "model": model,
        "messages": messages,
        "temperature": float(cfg.get("temperature") or 0.7),
        "stream": False,
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": "Bearer " + key,
            "User-Agent": "cheatlab-client/1.0",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        body = ""
        try:
            body = e.read().decode("utf-8", "replace")[:400]
        except Exception:
            pass
        if e.code == 403:
            raise LLMError(
                "HTTP 403: %s — key không có quyền với model này, hoặc model không tồn tại cho key. "
                "Thử model khác (gpt-4o-mini, ashna-x1) hoặc tạo key mới." % (body or e.reason)
            )
        if e.code == 401:
            raise LLMError("HTTP 401: API key sai hoặc đã bị thu hồi.")
        raise LLMError("HTTP %s: %s" % (e.code, body or e.reason))
    except urllib.error.URLError as e:
        raise LLMError("Không kết nối được API: %s" % e.reason)
    except Exception as e:
        raise LLMError("Lỗi gọi API: %s" % e)

    try:
        text = data["choices"][0]["message"]["content"]
    except Exception:
        raise LLMError("Phản hồi API không đúng định dạng: %s" % json.dumps(data)[:300])
    if isinstance(text, list):
        text = "".join(p.get("text", "") for p in text if isinstance(p, dict))
    text = (text or "").strip()
    if not text:
        raise LLMError("API trả về nội dung rỗng")
    return text


def ping(cfg, timeout=25):
    msgs = [{"role": "user", "content": "ping"}]
    chat(cfg, msgs, timeout=timeout)
    return True

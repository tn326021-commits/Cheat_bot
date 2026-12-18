import json
import urllib.error
import urllib.request


class LLMError(Exception):
    pass


def chat(cfg, messages, timeout=90):
    base = str(cfg.get("base_url") or "").rstrip("/")
    key = str(cfg.get("api_key") or "")
    model = str(cfg.get("model") or "")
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
            "User-Agent": "cheatlab-bot/1.0",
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

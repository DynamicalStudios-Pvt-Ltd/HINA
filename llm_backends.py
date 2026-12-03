"""Hybrid LLM Backends for HINA: Local Ollama + Official OpenAI/Gemini/Anthropic APIs."""
import json
import os
import time
import urllib.error
import urllib.request


import memory_store


def _api_config_path() -> str:
    return os.path.join(memory_store.DATA_DIR, "api_config.json")


def _default_config() -> dict:
    return {
        "brain1_backend": "webui",
        "brain2_backend": "webui",
        "fast_router_enabled": False,
        "ollama_url": "http://127.0.0.1:11434",
        "ollama_model": "llama3.2",
        "api_provider": "openai",
        "api_base_url": "https://api.openai.com/v1",
        "api_key": "",
        "api_model": "gpt-4o-mini",
    }


def load_config() -> dict:
    cfg = _default_config()
    cfg_file = _api_config_path()
    if os.path.isfile(cfg_file):
        try:
            with open(cfg_file, "r", encoding="utf-8") as f:
                saved = json.load(f)
            if isinstance(saved, dict):
                cfg.update(saved)
        except Exception:
            pass
    return cfg


def save_config(patch: dict) -> dict:
    cfg = load_config()
    for k in _default_config():
        if k in patch:
            val = patch[k]
            if k == "api_key":
                sval = str(val or "").strip()
                if sval.startswith("****"):
                    continue
                cfg[k] = sval
            elif k == "fast_router_enabled":
                cfg[k] = bool(val)
            else:
                cfg[k] = str(val or "").strip() or cfg[k]
    os.makedirs(memory_store.DATA_DIR, exist_ok=True)
    with open(_api_config_path(), "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2)
    return cfg


def get_public_config() -> dict:
    cfg = load_config()
    key = cfg.pop("api_key", "")
    cfg["has_api_key"] = bool(key)
    cfg["api_key_masked"] = f"****{key[-4:]}" if len(key) >= 4 else ("****" if key else "")
    return cfg


def probe_ollama(ollama_url: str | None = None) -> dict:
    base = (ollama_url or load_config().get("ollama_url") or "http://127.0.0.1:11434").rstrip("/")
    try:
        with urllib.request.urlopen(f"{base}/api/tags", timeout=1.5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        models = [m.get("name", "") for m in (data.get("models") or []) if m.get("name")]
        return {"available": True, "url": base, "models": models}
    except Exception as exc:
        return {"available": False, "url": base, "models": [], "error": str(exc)}


def chat_completion(
    backend: str,
    prompt: str,
    image_b64: str | None = None,
    system_prompt: str = "",
    cfg: dict | None = None,
    model_override: str = "",
) -> tuple[bool, str, int]:
    """Send a prompt directly to Ollama or an official REST API."""
    cfg = cfg or load_config()
    t0 = time.time()
    mode = (backend or "webui").strip().lower()

    try:
        if mode == "ollama":
            base = (cfg.get("ollama_url") or "http://127.0.0.1:11434").rstrip("/")
            model = model_override or cfg.get("ollama_model") or "llama3.2"
            msg: dict = {"role": "user", "content": prompt}
            if image_b64:
                msg["images"] = [image_b64]
            msgs = ([{"role": "system", "content": system_prompt}] if system_prompt else []) + [msg]
            body = json.dumps({"model": model, "messages": msgs, "stream": False}).encode("utf-8")
            req = urllib.request.Request(f"{base}/api/chat", data=body, headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            text = ((data.get("message") or {}).get("content") or "").strip()
            return True, text, int((time.time() - t0) * 1000)

        api_key = cfg.get("api_key", "")
        prov = (cfg.get("api_provider") or "openai").lower()
        model = model_override or cfg.get("api_model") or "gpt-4o-mini"

        if prov == "gemini":
            if not api_key:
                return False, "Missing Gemini API key.", 0
            parts: list[dict] = [{"text": (f"{system_prompt}\n\n" if system_prompt else "") + prompt}]
            if image_b64:
                parts.append({"inlineData": {"mimeType": "image/png", "data": image_b64}})
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
            body = json.dumps({"contents": [{"parts": parts}]}).encode("utf-8")
            req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            cands = data.get("candidates") or []
            p_out = (((cands[0].get("content") or {}).get("parts")) or []) if cands else []
            text = "".join(str(p.get("text") or "") for p in p_out).strip()
            return True, text, int((time.time() - t0) * 1000)

        if prov == "anthropic":
            if not api_key:
                return False, "Missing Anthropic API key.", 0
            content: list[dict] = [{"type": "text", "text": prompt}]
            if image_b64:
                content.insert(0, {"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": image_b64}})
            payload: dict = {"model": model, "max_tokens": 2048, "messages": [{"role": "user", "content": content}]}
            if system_prompt:
                payload["system"] = system_prompt
            req = urllib.request.Request(
                "https://api.anthropic.com/v1/messages",
                data=json.dumps(payload).encode("utf-8"),
                headers={
                    "Content-Type": "application/json",
                    "x-api-key": api_key,
                    "anthropic-version": "2023-06-01",
                },
            )
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            blocks = data.get("content") or []
            text = "".join(b.get("text", "") for b in blocks if b.get("type") == "text").strip()
            return True, text, int((time.time() - t0) * 1000)

        # OpenAI & any OpenAI-compatible API endpoint (OpenRouter, Groq, LM Studio, DeepSeek API)
        base = (cfg.get("api_base_url") or "https://api.openai.com/v1").rstrip("/")
        if not api_key and "127.0.0.1" not in base and "localhost" not in base:
            return False, "Missing API key for OpenAI/compatible endpoint.", 0
        user_content: object = prompt
        if image_b64:
            user_content = [
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{image_b64}"}},
            ]
        msgs = ([{"role": "system", "content": system_prompt}] if system_prompt else []) + [
            {"role": "user", "content": user_content}
        ]
        headers = {"Content-Type": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        req = urllib.request.Request(
            f"{base}/chat/completions",
            data=json.dumps({"model": model, "messages": msgs}).encode("utf-8"),
            headers=headers,
        )
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        text = ((((data.get("choices") or [{}])[0].get("message") or {}).get("content")) or "").strip()
        return True, text, int((time.time() - t0) * 1000)

    except urllib.error.HTTPError as exc:
        err_body = exc.read().decode("utf-8", errors="replace")[:350]
        return False, f"HTTP {exc.code}: {err_body}", int((time.time() - t0) * 1000)
    except Exception as exc:
        return False, f"{exc.__class__.__name__}: {exc}", int((time.time() - t0) * 1000)

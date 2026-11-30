"""Multi-model LLM failover router: never stops on a single model's quota or 429 error.
Priority order (configurable via .env):
  1. FreeLLMAPI / OmniRoute (any OpenAI-compatible gateway: LLM_BASE_URL + LLM_API_KEY + LLM_MODELS)
  2. OpenRouter free models (OPENROUTER_API_KEY)
  3. Groq free tier (GROQ_API_KEY)
  4. Google Gemini API (GEMINI_API_KEY)
  5. Pollinations free text API (https://text.pollinations.ai/openai — zero API key, works in cloud/CI)
  6. Local Ollama (http://127.0.0.1:11434 — auto-discovers installed models)
"""
import json
import os
import random
import re
import time
import requests

from . import config  # noqa: F401 (loads .env)

_LAST_POLLINATIONS_TEXT_TS = 0.0
POLLINATIONS_TEXT_COOLDOWN_S = 48.0


def _fix_inner_quotes(text: str) -> str:
    """Escape stray unescaped double quotes inside JSON string values line-by-line."""
    out = []
    for line in text.splitlines():
        m = re.match(r'^(\s*"[^"]+"\s*:\s*")(.*)(",?\s*)$', line)
        if m:
            prefix, val, suffix = m.groups()
            # Replace unescaped inner double quotes with single quotes
            clean_val = re.sub(r'(?<!\\)"', "'", val)
            out.append(prefix + clean_val + suffix)
        else:
            out.append(line)
    return "\n".join(out)


def _try_parse_json(cand: str) -> str | None:
    cleaned = re.sub(r",(\s*[}\]])", r"\1", cand)
    for variant in (cand, cleaned, _fix_inner_quotes(cleaned)):
        try:
            obj = json.loads(variant)
            return json.dumps(obj, ensure_ascii=False)
        except Exception:
            pass
    try:
        import yaml
        obj = yaml.safe_load(cleaned)
        if isinstance(obj, (dict, list)):
            return json.dumps(obj, ensure_ascii=False)
    except Exception:
        pass
    return None


def _extract_json(text: str) -> str:
    """Strip <think> blocks, markdown code fences, trailing commas, and surrounding prose."""
    t = re.sub(r"<think>.*?</think>", "", text, flags=re.S).strip()
    if "```" in t:
        parts = t.split("```")
        for i in range(1, len(parts), 2):
            cand = parts[i].strip()
            if cand.lower().startswith("json"):
                cand = cand[4:].strip()
            ok = _try_parse_json(cand)
            if ok is not None:
                return ok
    ok = _try_parse_json(t)
    if ok is not None:
        return ok
    for open_c, close_c in (("{", "}"), ("[", "]")):
        s = t.find(open_c)
        e = t.rfind(close_c)
        if s != -1 and e > s:
            ok = _try_parse_json(t[s:e + 1])
            if ok is not None:
                return ok
    raise ValueError(f"Invalid JSON response (len={len(t)}): {t[:180]} ... {t[-100:]}")


def _openai_chat(base_url: str, api_key: str, model: str, prompt: str, system: str,
                 json_mode: bool, temperature: float, timeout=(5, 120), raw_url: str | None = None) -> str:
    url = raw_url or (base_url.rstrip("/") + "/chat/completions")
    headers = {"Content-Type": "application/json", "User-Agent": "HarmisFactory/2.0"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    msgs = []
    if system:
        msgs.append({"role": "system", "content": system})
    msgs.append({"role": "user", "content": prompt})
    body = {"model": model, "messages": msgs, "temperature": temperature, "max_tokens": 4096}
    if raw_url and "pollinations" in raw_url:
        body["seed"] = random.randint(1, 999999)
    if json_mode and not raw_url:
        body["response_format"] = {"type": "json_object"}
    r = requests.post(url, headers=headers, json=body, timeout=timeout)
    if not r.ok:
        raise RuntimeError(f"{url} [{model}] HTTP {r.status_code}: {r.text[:200]}")
    text = r.json()["choices"][0]["message"]["content"].strip()
    if json_mode:
        text = _extract_json(text)
    return text


def _providers():
    """Build ordered list of (name, base_url, api_key, models) from environment."""
    out = []
    # 1. FreeLLMAPI (freellmapi.co, default localhost:3001/v1) or OmniRoute (localhost:20128/v1)
    if os.getenv("LLM_BASE_URL"):
        models = [m.strip() for m in os.getenv("LLM_MODELS", "auto").split(",") if m.strip()]
        out.append(("gateway", os.getenv("LLM_BASE_URL"), os.getenv("LLM_API_KEY", ""), models))
    # Auto-detect local FreeLLMAPI or OmniRoute if running
    for name, url in (("freellmapi-local", "http://127.0.0.1:3001/v1"),
                      ("omniroute-local", "http://127.0.0.1:20128/v1")):
        if os.getenv("LLM_BASE_URL") != url:
            out.append((name, url, os.getenv("LLM_API_KEY", ""), ["auto"]))
    # 2. OpenRouter free models
    if os.getenv("OPENROUTER_API_KEY"):
        out.append(("openrouter", "https://openrouter.ai/api/v1", os.getenv("OPENROUTER_API_KEY"), [
            "google/gemini-2.0-flash-exp:free",
            "meta-llama/llama-3.3-70b-instruct:free",
            "qwen/qwen-2.5-72b-instruct:free",
            "deepseek/deepseek-r1:free",
        ]))
    # 3. Groq free tier
    if os.getenv("GROQ_API_KEY"):
        out.append(("groq", "https://api.groq.com/openai/v1", os.getenv("GROQ_API_KEY"), [
            "llama-3.3-70b-versatile",
            "qwen-qwq-32b",
            "llama-3.1-8b-instant",
        ]))
    return out


def _ollama_models() -> list[str]:
    """Auto-discover installed Ollama models in preferred quality order."""
    preferred = []
    if os.getenv("OLLAMA_MODEL"):
        preferred.append(os.getenv("OLLAMA_MODEL"))
    try:
        r = requests.get("http://127.0.0.1:11434/api/tags", timeout=8)
        r.raise_for_status()
        installed = [m["name"] for m in r.json().get("models", [])]
    except Exception:
        return preferred
    rank = [
        "qwen2.5:7b",
        "qwen3:8b",
        "llama3.1:8b",
        "qwen3:4b",
        "gemma3:4b",
        "gpt-oss:120b-cloud",
        "qwen3-coder:480b-cloud",
        "qwen3-vl:235b-cloud",
    ]
    out = list(preferred)
    for m in rank:
        if m in installed and m not in out:
            out.append(m)
    for m in installed:
        # Skip sub-2B tiny models (e.g. gemma3:1b) that hallucinate complex JSON schemas
        if any(tiny in m.lower() for tiny in (":1b", ":0.5b", ":1.5b")):
            continue
        if m not in out:
            out.append(m)
    return out


def generate(prompt: str, system: str = "", json_mode: bool = False, temperature: float = 0.8) -> str:
    errors = []
    # 0. Direct Google Gemini 3 / 3.5 Flash v1beta REST (Fastest, 100% Free AI Studio Key, Live 200 OK!)
    gkey = os.getenv("GEMINI_API_KEY")
    if gkey:
        gem_models = [
            os.getenv("GEMINI_MODEL", "gemini-3-flash-preview"),
            "gemini-3.1-flash-lite-preview",
            "gemini-3.5-flash-lite",
            "gemini-3.5-flash",
            "gemini-flash-latest",
        ]
        seen_m = set()
        for m in gem_models:
            if not m or m in seen_m:
                continue
            seen_m.add(m)
            try:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent?key={gkey}"
                gen_cfg: dict = {"temperature": temperature, "maxOutputTokens": 8192}
                if json_mode:
                    gen_cfg["responseMimeType"] = "application/json"
                body: dict = {
                    "contents": [{"role": "user", "parts": [{"text": prompt}]}],
                    "generationConfig": gen_cfg,
                }
                if system:
                    body["systemInstruction"] = {"parts": [{"text": system}]}
                r = requests.post(url, json=body, timeout=(8, 75))
                if not r.ok:
                    raise RuntimeError(f"HTTP {r.status_code}: {r.text[:160]}")
                cand = r.json()["candidates"][0]["content"]["parts"]
                txt = "".join(p.get("text", "") for p in cand if "text" in p).strip()
                if json_mode:
                    txt = _extract_json(txt)
                print(f"[llm] ok via gemini-rest ({m})", flush=True)
                return txt
            except Exception as e:
                errors.append(f"gemini-rest/{m}: {str(e)[:110]}")

    # 1-3. OpenAI-compatible routers & free APIs
    for name, base_url, key, models in _providers():
        for m in models:
            try:
                tmo = (2, 120) if "127.0.0.1" in base_url else (10, 120)
                res = _openai_chat(base_url, key, m, prompt, system, json_mode, temperature, timeout=tmo)
                print(f"[llm] ok via {name} ({m})")
                return res
            except Exception as e:
                errors.append(f"{name}/{m}: {str(e)[:90]}")

    # 4. Google Gemini native SDK
    if os.getenv("GEMINI_API_KEY"):
        try:
            from google import genai
            from google.genai import types
            client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
            for m in (os.getenv("GEMINI_MODEL", "gemini-2.5-flash"), "gemini-2.5-flash-lite", "gemini-2.5-pro"):
                try:
                    cfg = types.GenerateContentConfig(
                        system_instruction=system or None,
                        temperature=temperature,
                        response_mime_type="application/json" if json_mode else None,
                    )
                    try:
                        r = client.models.generate_content(model=m, contents=prompt, config=cfg)
                    except Exception as inner_e:
                        if system and "developer instruction" in str(inner_e).lower():
                            cfg_no_sys = types.GenerateContentConfig(
                                temperature=temperature,
                                response_mime_type="application/json" if json_mode else None,
                            )
                            r = client.models.generate_content(
                                model=m,
                                contents=f"SYSTEM INSTRUCTIONS:\n{system}\n\nUSER REQUEST:\n{prompt}",
                                config=cfg_no_sys,
                            )
                        else:
                            raise
                    txt = r.text.strip()
                    if json_mode:
                        txt = _extract_json(txt)
                    print(f"[llm] ok via gemini ({m})")
                    return txt
                except Exception as e:
                    errors.append(f"gemini/{m}: {str(e)[:90]}")
        except Exception as e:
            errors.append(f"gemini-sdk: {str(e)[:90]}")

    # 5. Pollinations free text API (zero API key — works locally AND on GitHub Actions CI/CD)
    global _LAST_POLLINATIONS_TEXT_TS
    pollinations_prompt = (
        prompt + "\n\nCRITICAL: Respond with ONLY valid JSON. No markdown fences, no commentary."
        if json_mode else prompt
    )
    poll_key = os.getenv("POLLINATIONS_API_KEY", "")
    poll_url = (
        "https://gen.pollinations.ai/v1/chat/completions"
        if poll_key else "https://text.pollinations.ai/openai"
    )
    for m in ("openai-fast", "openai"):
        for attempt in range(2 if not poll_key else 1):
            try:
                if not poll_key and _LAST_POLLINATIONS_TEXT_TS > 0:
                    elapsed = time.time() - _LAST_POLLINATIONS_TEXT_TS
                    if elapsed < POLLINATIONS_TEXT_COOLDOWN_S:
                        wait_s = POLLINATIONS_TEXT_COOLDOWN_S - elapsed
                        print(f"[llm] pollinations cooldown: waiting {wait_s:.1f}s...")
                        time.sleep(wait_s)
                res = _openai_chat(
                    "", poll_key, m, pollinations_prompt, system, json_mode, temperature,
                    timeout=(10, 60), raw_url=poll_url,
                )
                if "reached its budget" in res.lower() or "enter.pollinations.ai" in res.lower():
                    raise RuntimeError(f"pollinations budget notice: {res[:90]}")
                _LAST_POLLINATIONS_TEXT_TS = time.time()
                print(f"[llm] ok via pollinations ({m})")
                return res
            except Exception as e:
                msg = str(e)
                if ("HTTP 402" in msg or "HTTP 429" in msg) and attempt < 1 and not poll_key:
                    m_sec = re.search(r"Retry after (\d+)s", msg)
                    wait_s = min(35, int(m_sec.group(1)) + 2) if m_sec else 25
                    print(f"[llm] pollinations rate-limit ({m}), waiting {wait_s}s...")
                    time.sleep(wait_s)
                    continue
                errors.append(f"pollinations/{m}: {msg[:90]}")
                break

    # 6. Local Ollama fallback (capped fast timeout so sluggish CPU loads never stall a 50-video wave)
    for m in _ollama_models()[:2]:
        try:
            body: dict = {
                "model": m,
                "prompt": prompt,
                "system": system,
                "stream": False,
                "options": {"temperature": temperature, "num_ctx": 4096},
            }
            if "qwen3" in m.lower():
                body["think"] = False
            if json_mode:
                body["format"] = "json"
            r = requests.post("http://127.0.0.1:11434/api/generate", json=body, timeout=(2, 120))
            r.raise_for_status()
            txt = r.json()["response"].strip()
            if json_mode:
                txt = _extract_json(txt)
            print(f"[llm] ok via ollama ({m})")
            return txt
        except Exception as e:
            errors.append(f"ollama/{m}: {str(e)[:90]}")

    raise RuntimeError("All LLM providers failed:\n  " + "\n  ".join(errors))


def chat_json(prompt: str, system: str = "", temperature: float = 0.7):
    """Convenience wrapper around `generate(..., json_mode=True)` returning parsed JSON dict/list."""
    raw = generate(prompt, system=system, json_mode=True, temperature=temperature)
    return json.loads(raw)


if __name__ == "__main__":
    print(generate('Reply with JSON: {"status":"ok"}', json_mode=True))

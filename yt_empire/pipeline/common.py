"""Shared utilities, env loader, LLM JSON router, and 2026 compliance sanitizer (`D:/yt_empire/pipeline/common.py`)."""
from __future__ import annotations

import json
import os
import re
import subprocess
from pathlib import Path
from typing import Any

import requests

EMPIRE_ROOT = Path(__file__).resolve().parent.parent
CONFIG_DIR = EMPIRE_ROOT / "config"
CHANNELS_ROOT = EMPIRE_ROOT / "channels"
HARMIS_ROOT = EMPIRE_ROOT.parent if (EMPIRE_ROOT.parent / "harmis").is_dir() else Path(r"C:\GAMES\project harmis")


def load_env() -> dict[str, str]:
    merged: dict[str, str] = {}
    for p in (HARMIS_ROOT / ".env", EMPIRE_ROOT / ".env"):
        if p.exists():
            for ln in p.read_text(encoding="utf-8", errors="ignore").splitlines():
                s = ln.strip()
                if s and not s.startswith("#") and "=" in s:
                    k, v = s.split("=", 1)
                    val = v.strip().strip('"').strip("'")
                    if val:
                        merged[k.strip()] = val
                        os.environ.setdefault(k.strip(), val)
    for k, v in os.environ.items():
        if v:
            merged[k] = v
    return merged


def load_channels_config() -> dict[str, Any]:
    return json.loads((CONFIG_DIR / "channels_config.json").read_text(encoding="utf-8"))


def load_compliance_rules() -> dict[str, Any]:
    return json.loads((CONFIG_DIR / "compliance_rules.json").read_text(encoding="utf-8"))


def load_capabilities() -> dict[str, Any]:
    p = CONFIG_DIR / "system_capabilities.json"
    if not p.exists():
        from importlib import import_module
        mod = import_module("pipeline.00_phase0_audit")
        return mod.run_phase0_audit()
    return json.loads(p.read_text(encoding="utf-8"))


def sanitize_for_monetization(text: str) -> str:
    rules = load_compliance_rules()
    out = str(text or "")
    for bad, safe in (rules.get("demonetization_sensitive_terms_map") or {}).items():
        out = re.sub(rf"\b{re.escape(bad)}\b", safe, out, flags=re.I)
    for banned in rules.get("banned_intro_outro_phrases") or []:
        out = re.sub(rf"\b{re.escape(banned)}[!.,\s]*", "", out, flags=re.I)
    return re.sub(r"\s{2,}", " ", out).strip()


def extract_json_obj(raw: str) -> Any:
    t = re.sub(r"<think>.*?</think>", "", raw or "", flags=re.S).strip()
    if "```" in t:
        for chunk in t.split("```")[1::2]:
            c = re.sub(r"^json\s*", "", chunk.strip(), flags=re.I)
            try:
                return json.loads(c)
            except Exception:
                pass
    for oc, cc in (("{", "}"), ("[", "]")):
        s, e = t.find(oc), t.rfind(cc)
        if s != -1 and e > s:
            cand = re.sub(r",(\s*[}\]])", r"\1", t[s : e + 1])
            try:
                return json.loads(cand)
            except Exception:
                pass
    return json.loads(t)


def llm_json(prompt: str, system: str = "", temperature: float = 0.65) -> Any:
    env = load_env()
    errors: list[str] = []
    gem_key = env.get("GEMINI_API_KEY", "").strip()
    if gem_key:
        for model in (
            "gemini-2.5-flash",
            "gemini-3-flash-preview",
            "gemini-3.5-flash",
            "gemini-3.5-flash-lite",
            "gemini-flash-latest",
        ):
            try:
                gen_cfg: dict[str, Any] = {
                    "responseMimeType": "application/json",
                    "temperature": temperature,
                    "maxOutputTokens": 8192,
                }
                if "2.5" in model:
                    gen_cfg["thinkingConfig"] = {"thinkingBudget": 0}
                body: dict[str, Any] = {
                    "contents": [{"role": "user", "parts": [{"text": prompt}]}],
                    "generationConfig": gen_cfg,
                }
                if system:
                    body["systemInstruction"] = {"parts": [{"text": system}]}
                r = requests.post(
                    f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={gem_key}",
                    json=body,
                    timeout=(10, 90),
                )
                if not r.ok:
                    errors.append(f"{model}: HTTP {r.status_code} {r.text[:120]}")
                    continue
                parts = r.json()["candidates"][0]["content"]["parts"]
                txt = "".join(p.get("text", "") for p in parts if "text" in p).strip()
                return extract_json_obj(txt)
            except Exception as exc:
                errors.append(f"{model}: {str(exc)[:120]}")
                continue

    groq_key = env.get("GROQ_API_KEY", "").strip()
    if groq_key:
        try:
            r = requests.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={"Authorization": f"Bearer {groq_key}", "Content-Type": "application/json"},
                json={
                    "model": "llama-3.3-70b-versatile",
                    "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}],
                    "response_format": {"type": "json_object"},
                    "temperature": temperature,
                },
                timeout=(10, 60),
            )
            if r.ok:
                return extract_json_obj(r.json()["choices"][0]["message"]["content"])
            errors.append(f"groq: HTTP {r.status_code} {r.text[:120]}")
        except Exception as exc:
            errors.append(f"groq: {str(exc)[:120]}")

    try:
        msgs = []
        if system:
            msgs.append({"role": "system", "content": system})
        msgs.append({"role": "user", "content": prompt})
        r = requests.post(
            "https://text.pollinations.ai/openai",
            headers={"Content-Type": "application/json", "User-Agent": "HarmisYTEmpire/1.0"},
            json={"model": "openai", "messages": msgs, "temperature": temperature},
            timeout=(10, 75),
        )
        if r.ok:
            return extract_json_obj(r.json()["choices"][0]["message"]["content"])
        errors.append(f"pollinations: HTTP {r.status_code}")
    except Exception as exc:
        errors.append(f"pollinations: {str(exc)[:120]}")

    err_summary = " | ".join(errors[-4:])
    raise RuntimeError(f"No live JSON LLM responded ({err_summary}); caller should use deterministic research blueprint.")


def run_cmd(cmd: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess:
    cp = subprocess.run(cmd, cwd=str(cwd) if cwd else None, capture_output=True, text=True)
    if cp.returncode != 0:
        raise RuntimeError(f"Command failed ({cp.returncode}): {' '.join(cmd[:8])}\n{cp.stderr[-1800:]}")
    return cp


def ffprobe_json(path: Path) -> dict[str, Any]:
    out = run_cmd(["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(path)]).stdout
    return json.loads(out)


def ffprobe_duration(path: Path) -> float:
    info = ffprobe_json(path)
    return float((info.get("format") or {}).get("duration") or 0.0)

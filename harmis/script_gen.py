"""Script + hook generation with Gemini (structured JSON)."""
import json
import re

from google import genai
from google.genai import types

from .config import GEMINI_API_KEY, GEMINI_MODEL

HOOK_FORMULAS = """
1 Curiosity gap ("Ye AI tool dekh ke log hairan hain...")
2 Negative/warning ("Ye galti mat karna, warna...")
3 Bold claim + proof ("Maine 1 click mein poori website bana di")
4 Secret/insider ("Ye website koi nahi batayega")
5 Number list ("5 AI tools jo aapka kaam 10x fast kar denge")
6 Direct callout ("Agar aap student ho, ye video aapke liye hai")
7 Before/after ("Pehle 5 ghante, ab 5 second")
8 Free/money ("Ye paid tool ab bilkul FREE hai")
9 Question ("Kya aapko pata hai ChatGPT ye bhi kar sakta hai?")
10 Shock stat ("99% log ye feature use hi nahi karte")
11 Story open ("Kal raat maine ek aisa tool dhoondha...")
12 Challenge/versus ("ChatGPT vs Gemini — winner dekh ke shock ho jaoge")
"""

SYSTEM = f"""You are an elite short-form (Instagram Reels / YouTube Shorts) scriptwriter for an Indian
tech & AI-tools creator. Language: natural spoken Hinglish written in ROMAN script (no Devanagari),
energetic, simple words a 16-year-old understands. Every line must earn the next second.
Rules:
- Hook must land in the first 1.5 seconds (max 12 words), pattern-interrupt, no greeting, no "hello guys".
- Total voiceover 90-140 words (~30-45 s). Short sentences. One idea per beat.
- Deliver real, accurate, verifiable value (real tool names/features). Never invent stats, prices or features.
- Open loop after the hook ("aur last wala sabse crazy hai").
- End with the comment-keyword CTA: "Comment karo '<KEYWORD>' aur main aapko link DM kar dunga" + follow ask.
- Original commentary only; never tell viewers to re-upload others' content.
Hook formula bank:{HOOK_FORMULAS}
Return ONLY JSON matching the schema in the user message."""

SCHEMA = """{
 "topic": str,
 "hooks": [{"text": str, "formula": str, "score": int (0-100 predicted stop-scroll power), "why": str}]  (exactly 10),
 "best_hook_index": int,
 "beats": [ {"voice": str (spoken line), "on_screen": str (2-6 word punchy overlay, CAPS ok),
             "kind": "hook"|"point"|"stat"|"reveal"|"cta", "number": str|null (e.g. "1","2","#1"),
             "emoji_word": str|null (one keyword to highlight in yellow)} ]  (6-10 beats; beat 0 = best hook),
 "cta_keyword": str (one short uppercase word),
 "ig_caption": str (hook line + 2-3 value lines + CTA, <= 600 chars),
 "hashtags": [str] (5-8, mix broad + niche, no '#' prefix),
 "yt_title": str (<= 60 chars, curiosity, includes #shorts at end),
 "yt_description": str,
 "yt_tags": [str] (6-10),
 "pinned_comment": str,
 "dm_message": str (friendly DM sent when someone comments the keyword; include placeholder {link}),
 "reply_style_examples": [str] (5 short witty Hinglish comment replies)
}"""


_CLIENT = None


def _client():
    """Keep one client alive (a temporary client gets GC-closed mid-request)."""
    global _CLIENT
    if not GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY missing in .env")
    if _CLIENT is None:
        _CLIENT = genai.Client(api_key=GEMINI_API_KEY)
    return _CLIENT


def _ollama(prompt: str, system: str = "", json_mode=False, temperature=0.8) -> str:
    """Free local fallback (Ollama). Model via OLLAMA_MODEL, default qwen2.5:7b."""
    import os
    import requests
    body = {"model": os.getenv("OLLAMA_MODEL", "qwen2.5:7b"), "prompt": prompt, "system": system,
            "stream": False, "options": {"temperature": temperature}}
    if json_mode:
        body["format"] = "json"
    r = requests.post("http://127.0.0.1:11434/api/generate", json=body, timeout=900)
    r.raise_for_status()
    return r.json()["response"]


def generate_script(topic: str, research_notes: str = "", extra: str = "") -> dict:
    prompt = (f"Topic / idea: {topic}\n\nResearch notes about the reference creator & what goes viral:\n"
              f"{research_notes}\n\n{extra}\n\nSchema:\n{SCHEMA}")
    try:
        resp = _client().models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM,
                response_mime_type="application/json",
                temperature=0.9,
            ),
        )
        return json.loads(resp.text)
    except Exception as e:
        print("[script] Gemini failed, using local Ollama:", str(e)[:120])
        return json.loads(_ollama(prompt, SYSTEM, json_mode=True, temperature=0.9))


def ask(prompt: str, system: str = "", temperature: float = 0.7) -> str:
    try:
        resp = _client().models.generate_content(
            model=GEMINI_MODEL, contents=prompt,
            config=types.GenerateContentConfig(system_instruction=system or None, temperature=temperature))
        return resp.text.strip()
    except Exception as e:
        print("[ask] Gemini failed, using local Ollama:", str(e)[:120])
        return _ollama(prompt, system, temperature=temperature).strip()


# ---------- local heuristic hook scorer (second opinion to the LLM score) ----------
POWER = ["free", "secret", "koi nahi", "galti", "mat", "shock", "crazy", "100%", "1 click", "ai",
         "paise", "hack", "banned", "nobody", "sirf", "seconds", "10x", "jaldi", "warning", "pata hai"]


def heuristic_hook_score(hook: str) -> int:
    h = hook.lower()
    words = len(h.split())
    s = 50
    s += 15 if words <= 10 else (5 if words <= 14 else -15)
    s += min(20, 5 * sum(p in h for p in POWER))
    s += 8 if re.search(r"\d", h) else 0
    s += 7 if "?" in h or "aap" in h or "you" in h else 0
    s -= 20 if re.match(r"^(hi|hello|hey|namaste)", h) else 0
    return max(0, min(100, s))

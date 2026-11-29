"""Cartesia Sonic TTS (very natural, Hindi/Hinglish capable) + voice listing + consented voice cloning.
.env:  CARTESIA_API_KEY=...   CARTESIA_VOICE_ID=<uuid>   (optional) CARTESIA_MODEL=sonic-3  CARTESIA_VERSION=2025-04-16
"""
import base64
import json
import os
import wave
from pathlib import Path

import requests

from . import config  # noqa: F401  (loads .env)

API = "https://api.cartesia.ai"
KEY = os.getenv("CARTESIA_API_KEY")
VERSION = os.getenv("CARTESIA_VERSION", "2025-04-16")
MODEL = os.getenv("CARTESIA_MODEL", "sonic-3")
VOICE_ID = os.getenv("CARTESIA_VOICE_ID")


def _h(json_body=True):
    if not KEY:
        raise RuntimeError("CARTESIA_API_KEY missing in .env")
    h = {"X-API-Key": KEY, "Authorization": f"Bearer {KEY}", "Cartesia-Version": VERSION}
    if json_body:
        h["Content-Type"] = "application/json"
    return h


def list_voices(language="hi", limit=100):
    r = requests.get(f"{API}/voices", headers=_h(False), params={"limit": limit, "language": language}, timeout=60)
    r.raise_for_status()
    data = r.json()
    items = data.get("data", data) if isinstance(data, dict) else data
    return [{"id": v["id"], "name": v.get("name"), "language": v.get("language"),
             "description": (v.get("description") or "")[:120]} for v in items]


def tts(text: str, out_wav: Path, voice_id=None, language="hi", speed=None, emotion=None):
    """Returns word timestamps [{text,start,end}] (empty if the API didn't send them)."""
    vid = voice_id or os.getenv("CARTESIA_VOICE_ID") or VOICE_ID
    body = {"model_id": MODEL, "transcript": text, "language": language,
            "voice": {"mode": "id", "id": vid},
            "output_format": {"container": "raw", "encoding": "pcm_s16le", "sample_rate": 44100},
            "add_timestamps": True}
    ctrl = {}
    speed = speed or (float(os.getenv("CARTESIA_SPEED")) if os.getenv("CARTESIA_SPEED") else None)
    emotion = emotion or os.getenv("CARTESIA_EMOTION")
    if speed:
        ctrl["speed"] = speed
    if emotion:
        ctrl["emotion"] = emotion
    if ctrl:
        body["generation_config"] = ctrl
    pcm, words = bytearray(), []
    with requests.post(f"{API}/tts/sse", headers=_h(), json=body, stream=True, timeout=180) as r:
        if not r.ok:
            raise RuntimeError(f"Cartesia {r.status_code}: {r.text[:400]}")
        for line in r.iter_lines():
            if not line or not line.startswith(b"data:"):
                continue
            ev = json.loads(line[5:].strip() or b"{}")
            if ev.get("data"):
                pcm += base64.b64decode(ev["data"])
            wt = ev.get("word_timestamps")
            if wt:
                for w, s, e in zip(wt.get("words", []), wt.get("start", []), wt.get("end", [])):
                    words.append({"text": w, "start": s, "end": e})
            if ev.get("type") == "error":
                raise RuntimeError(f"Cartesia error: {ev}")
    with wave.open(str(out_wav), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(44100)
        w.writeframes(bytes(pcm))
    return words


def clone_voice(clip: Path, name: str, language="hi", consent_confirmed=False):
    """Clone ONLY your own voice or a voice whose owner gave explicit permission."""
    if not consent_confirmed:
        raise RuntimeError("Voice cloning requires the speaker's consent (pass consent_confirmed=True).")
    with open(clip, "rb") as f:
        r = requests.post(f"{API}/voices/clone", headers=_h(False),
                          data={"name": name, "language": language, "mode": "similarity"},
                          files={"clip": f}, timeout=300)
    if not r.ok:
        raise RuntimeError(f"Cartesia clone {r.status_code}: {r.text[:400]}")
    return r.json()


if __name__ == "__main__":
    for v in list_voices():
        print(v)

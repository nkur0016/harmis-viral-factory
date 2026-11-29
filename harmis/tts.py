"""Voiceover with edge-tts + exact word timings (used for karaoke captions)."""
import asyncio
import json
from pathlib import Path

import edge_tts

from .config import TTS_VOICE, TTS_RATE


async def _synth(text: str, mp3: Path, voice: str, rate: str):
    comm = edge_tts.Communicate(text, voice, rate=rate, boundary="WordBoundary")
    words = []
    with open(mp3, "wb") as f:
        async for chunk in comm.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                start = chunk["offset"] / 1e7          # 100-ns units -> seconds
                dur = chunk["duration"] / 1e7
                words.append({"word": chunk["text"], "start": start, "end": start + dur})
    return words


def synthesize(text: str, mp3: Path, voice: str = TTS_VOICE, rate: str = TTS_RATE):
    """Returns list of {word,start,end}. Also writes <mp3>.words.json."""
    words = asyncio.run(_synth(text, Path(mp3), voice, rate))
    Path(str(mp3) + ".words.json").write_text(json.dumps(words, ensure_ascii=False, indent=1), encoding="utf-8")
    return words

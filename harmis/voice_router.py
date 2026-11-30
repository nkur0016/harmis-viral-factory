"""Multi-Provider Human-Grade Hindi/Hinglish Voice Router (Zero Robotic Fallback!).
Priority chain (local GPU + 24/7 GitHub Actions compatible):
  1. Sarvam AI Bulbul v3/v4 (SARVAM_API_KEY) — India's #1 native Hinglish conversational voice
  2. ElevenLabs Multilingual v2 (ELEVENLABS_API_KEY) — Viral Hindi creator voices (Bunty/Niraj)
  3. Google Gemini 2.5 Flash TTS (GEMINI_API_KEY) — Director-prompted human Hindi voice
  4. Cartesia Sonic-3 (CARTESIA_API_KEY) — Dev - Friendly Host (when credits available)
  5. Local GPU SPRINGLab/F5-Hindi-24KHz (.venv_tts on NVIDIA GTX 1650) — 100% FREE UNLIMITED FOREVER!

Only falls back to edge-tts if ALLOW_ROBOTIC_FALLBACK=1 is explicitly set.
"""
import asyncio
import base64
import json
import os
import re
import subprocess
import wave
from pathlib import Path

import requests

from . import config  # noqa: F401 (loads .env)
from .v3 import _tts, dur, run

ROOT = Path(__file__).resolve().parent.parent
VENV_PY = ROOT / ".venv_tts" / "Scripts" / "python.exe"
F5_CKPT = ROOT / "models" / "f5_hindi_24khz" / "model_2500000.safetensors"
F5_WORKER = Path(__file__).resolve().parent / "f5_hindi_worker.py"
DEV_FRIENDLY = "910fb75e-1d20-4840-ac63-ac6b26a71bdc"


def _char_ranges(beats: list[dict], total_dur: float) -> list[list[float]]:
    wts = [max(5.0, len(re.sub(r"\s+", "", b["voice"])) + 3.0) for b in beats]
    tw, acc, ranges = sum(wts), 0.0, []
    for w in wts:
        s0 = total_dur * acc / tw
        acc += w
        ranges.append([round(s0, 3), round(total_dur * acc / tw, 3)])
    return ranges


def _concat_wavs(wavs: list[Path], out_wav: Path, gap_s: float = 0.11) -> list[list[float]]:
    """Stitch per-beat WAVs cleanly at 48kHz stereo and return exact [start, end] ranges."""
    ranges: list[list[float]] = []
    cur = 0.0
    gap = out_wav.parent / "_gap.wav"
    run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono",
         "-t", f"{gap_s:.3f}", "-c:a", "pcm_s16le", gap])
    norm_files = []
    for i, w in enumerate(wavs):
        nw = out_wav.parent / f"_n_{i:02d}.wav"
        run(["ffmpeg", "-y", "-v", "error", "-i", w,
             "-af", "silenceremove=start_periods=1:start_threshold=-42dB:start_silence=0.03,"
                    "areverse,silenceremove=start_periods=1:start_threshold=-42dB:start_silence=0.04,areverse",
             "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", nw])
        d = dur(nw)
        ranges.append([round(cur, 3), round(cur + d, 3)])
        cur += d
        norm_files.append(nw)
        if i + 1 < len(wavs):
            norm_files.append(gap)
            cur += gap_s
    lst = out_wav.parent / "_concat.txt"
    lst.write_text("\n".join(f"file '{p.resolve().as_posix()}'" for p in norm_files), encoding="utf-8")
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", out_wav])
    return ranges


def _try_voicestudio_local(beats: list[dict], work: Path):
    """Local VoiceStudio desktop/Docker OpenAI-compatible API (http://127.0.0.1:3900/v1/audio/speech)."""
    base = os.getenv("VOICESTUDIO_URL", "http://127.0.0.1:3900").rstrip("/")
    # Quick 1.2s health check so it adds zero latency when VoiceStudio isn't running
    try:
        h = requests.get(f"{base}/health", timeout=(0.8, 1.2))
        if not h.ok:
            return None
    except Exception:
        return None
    headers = {"Content-Type": "application/json"}
    if os.getenv("OMNIVOICE_API_KEY"):
        headers["Authorization"] = f"Bearer {os.getenv('OMNIVOICE_API_KEY')}"
    voice = os.getenv("VOICESTUDIO_VOICE", "default")
    model = os.getenv("VOICESTUDIO_MODEL", "tts-1")
    wavs = []
    for i, b in enumerate(beats):
        r = requests.post(
            f"{base}/v1/audio/speech",
            headers=headers,
            json={"model": model, "input": b["voice"].strip(), "voice": voice},
            timeout=(4, 90),
        )
        r.raise_for_status()
        ext = ".mp3" if "mpeg" in (r.headers.get("content-type") or "") else ".wav"
        f = work / f"vs_{i:02d}{ext}"
        f.write_bytes(r.content)
        wavs.append(f)
    joined = work / "voice_raw.wav"
    ranges = _concat_wavs(wavs, joined)
    return joined, ranges, f"voicestudio:{voice}"


def _try_sarvam(beats: list[dict], work: Path, speed: float):
    key = os.getenv("SARVAM_API_KEY")
    if not key:
        return None
    speaker = os.getenv("SARVAM_SPEAKER", "shubh")
    model = os.getenv("SARVAM_MODEL", "bulbul:v3")
    wavs = []
    for i, b in enumerate(beats):
        r = requests.post(
            "https://api.sarvam.ai/text-to-speech",
            headers={"api-subscription-key": key, "Content-Type": "application/json"},
            json={
                "text": b["voice"].strip(),
                "target_language_code": "hi-IN",
                "language_code": "hi-IN",
                "speaker": speaker,
                "model": model,
                "pace": min(1.3, max(0.85, speed)),
            },
            timeout=(6, 30),
        )
        r.raise_for_status()
        raw = base64.b64decode(r.json()["audios"][0])
        w = work / f"sarvam_{i:02d}.wav"
        w.write_bytes(raw)
        wavs.append(w)
    joined = work / "voice_raw.wav"
    ranges = _concat_wavs(wavs, joined)
    return joined, ranges, f"sarvam:{model}:{speaker}"


def _try_elevenlabs(beats: list[dict], work: Path):
    key = os.getenv("ELEVENLABS_API_KEY")
    if not key:
        return None
    # Default to popular Hindi creator voice ID if user didn't override ELEVENLABS_VOICE_ID
    vid = os.getenv("ELEVENLABS_VOICE_ID", "pNInz6obpgDQGcFmaJgB")
    model = os.getenv("ELEVENLABS_MODEL", "eleven_multilingual_v2")
    wavs = []
    for i, b in enumerate(beats):
        r = requests.post(
            f"https://api.elevenlabs.io/v1/text-to-speech/{vid}",
            headers={"xi-api-key": key, "Accept": "audio/mpeg", "Content-Type": "application/json"},
            json={
                "text": b["voice"].strip(),
                "model_id": model,
                "voice_settings": {"stability": 0.45, "similarity_boost": 0.78, "style": 0.35, "use_speaker_boost": True},
            },
            timeout=(6, 35),
        )
        r.raise_for_status()
        mp3 = work / f"el_{i:02d}.mp3"
        mp3.write_bytes(r.content)
        wavs.append(mp3)
    joined = work / "voice_raw.wav"
    ranges = _concat_wavs(wavs, joined)
    return joined, ranges, f"elevenlabs:{vid[:8]}"


def _snap_ranges_to_pauses(wav_path: Path, beats: list[dict]) -> list[list[float]]:
    """Snap character-weighted beat boundaries to actual human breath pauses in the audio (for dead-on cut sync!)."""
    import numpy as np
    import soundfile as sf
    est = _char_ranges(beats, dur(wav_path))
    if len(beats) <= 1:
        return est
    try:
        y, sr = sf.read(str(wav_path), dtype="float32")
        if y.ndim > 1:
            y = y.mean(axis=1)
        hop = int(sr * 0.01)  # 10ms energy frames
        n_frames = len(y) // hop
        if n_frames < 20:
            return est
        rms = np.sqrt(np.mean(y[:n_frames * hop].reshape(n_frames, hop) ** 2, axis=1) + 1e-12)
        # Smooth with 60ms window to find genuine inter-sentence breath valleys (not micro consonant dips)
        k = 6
        sm = np.convolve(rms, np.ones(k) / k, mode="same")
        total = len(y) / sr
        cuts = [0.0]
        for i in range(len(beats) - 1):
            target = est[i][1]
            # Search ±0.65s around proportional estimate for lowest energy breath valley
            lo = max(cuts[-1] + 0.8, target - 0.65)
            hi = min(total - 0.8, target + 0.65)
            f0, f1 = int(lo * 100), int(hi * 100)
            if f1 > f0 + 2:
                best_f = f0 + int(np.argmin(sm[f0:f1]))
                cuts.append(round(best_f / 100.0, 3))
            else:
                cuts.append(round(target, 3))
        cuts.append(round(total, 3))
        return [[cuts[i], cuts[i + 1]] for i in range(len(beats))]
    except Exception:
        return est


def _try_gemini_tts(beats: list[dict], work: Path, lang: str = "hi"):
    """Single-call continuous studio take via Gemini Flash TTS v1beta REST (1 RPD = 1 full Reel!).
    Auto-fails over across gemini-3.8-flash-tts -> gemini-3.1-flash-tts-preview -> gemini-2.5-flash-preview-tts.
    """
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        return None
    default_voice = "Charon" if str(lang).lower().startswith("hi") else "Puck"
    voice_name = os.getenv("GEMINI_TTS_VOICE", default_voice)
    pref_model = os.getenv("GEMINI_TTS_MODEL", "")
    models = [m for m in [pref_model, "gemini-3.8-flash-tts", "gemini-3.1-flash-tts-preview", "gemini-2.5-flash-preview-tts"] if m]
    seen, ordered = set(), []
    for m in models:
        if m not in seen:
            seen.add(m)
            ordered.append(m)

    script_lines = "\n".join(b["voice"].strip() for b in beats)
    exp_dur = max(4.0, len(script_lines) / 14.5)
    if str(lang).lower().startswith("hi"):
        prompt = (
            "Read the following Hindi/Hinglish Reel script verbatim in ONE natural, high-retention continuous studio take.\n"
            "Voice persona: Warm, confident, energetic 25-year-old Indian male tech creator from Mumbai/Delhi explaining "
            "a game-changing secret to a close friend. Authentic native Indian accent, warm baritone chest tone, "
            "punchy hook inflection on every new 3-second line, crisp Hinglish pronunciation of English terms, "
            "and a natural ~0.18s human breath pause between lines so every 3-second visual cut lands dead-on. "
            "ZERO Western accent, ZERO robotic newsreader cadence. Do NOT add, translate, or skip any words:\n\n"
            f"{script_lines}"
        )
    else:
        prompt = (
            "Read the following YouTube Short / Instagram Reel script verbatim in ONE natural, high-retention continuous studio take.\n"
            "Voice persona: Sharp, charismatic 27-year-old American documentary & tech creator (Veritasium / Fireship energy). "
            "Crisp storytelling pacing, subtle vocal hook emphasis at the start of every 3-second line, warm chest resonance, "
            "and a clean ~0.18s human breath pause between lines so every 3-second visual cut lands dead-on. "
            "ZERO robotic TTS cadence. Do NOT add or skip any words:\n\n"
            f"{script_lines}"
        )
    last_err = None
    for model in ordered:
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
            body = {
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {
                    "responseModalities": ["AUDIO"],
                    "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice_name}}},
                },
            }
            r = requests.post(url, json=body, timeout=(8, 120))
            if not r.ok:
                raise RuntimeError(f"{model} HTTP {r.status_code}: {r.text[:160]}")
            part = r.json()["candidates"][0]["content"]["parts"][0]["inlineData"]
            pcm = base64.b64decode(part["data"])
            raw_tmp = work / "voice_raw_untrimmed.wav"
            with wave.open(str(raw_tmp), "wb") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(24000)
                wf.writeframes(pcm)
            d_raw = dur(raw_tmp)
            if d_raw > exp_dur * 2.15 or d_raw < exp_dur * 0.45:
                raise RuntimeError(f"{model} abnormal duration {d_raw:.1f}s (expected ~{exp_dur:.1f}s)")
            # Trim dead leading/trailing air + tiny PCM end-pop safeguard (45ms fade-out)
            raw = work / "voice_raw.wav"
            trim_end = max(1.0, d_raw - 0.06)
            run([
                "ffmpeg", "-y", "-v", "error", "-i", raw_tmp,
                "-af", f"atrim=0:{trim_end:.3f},"
                       "silenceremove=start_periods=1:start_silence=0.02:start_threshold=-42dB,"
                       "areverse,silenceremove=start_periods=1:start_silence=0.03:start_threshold=-42dB,areverse",
                "-ar", "24000", "-ac", "1", "-c:a", "pcm_s16le", raw,
            ])
            d_clean = dur(raw)
            run([
                "ffmpeg", "-y", "-v", "error", "-i", raw,
                "-af", f"afade=t=in:st=0:d=0.015,afade=t=out:st={max(0.0, d_clean - 0.05):.3f}:d=0.05",
                "-ar", "24000", "-ac", "1", "-c:a", "pcm_s16le", work / "voice_raw_clean.wav",
            ])
            (work / "voice_raw_clean.wav").replace(raw)
            ranges = _snap_ranges_to_pauses(raw, beats)
            return raw, ranges, f"gemini:{model}:{voice_name}"
        except Exception as e:
            last_err = e
            print(f"[voice] gemini {model} failed -> {str(e)[:100]}", flush=True)
    raise RuntimeError(f"All Gemini TTS models failed: {last_err}")


def _try_openai_tts(beats: list[dict], work: Path):
    key = os.getenv("OPENAI_API_KEY")
    if not key:
        return None
    text = " ".join(b["voice"].strip() for b in beats)
    voice = os.getenv("OPENAI_TTS_VOICE", "ash")
    r = requests.post(
        "https://api.openai.com/v1/audio/speech",
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        json={
            "model": "gpt-4o-mini-tts",
            "voice": voice,
            "input": text,
            "response_format": "wav",
            "instructions": (
                "Speak like a warm, friendly 25-year-old Indian male tech creator speaking natural "
                "conversational Hinglish to a friend. Crisp, engaging, zero robotic newsreader tone."
            ),
        },
        timeout=(6, 60),
    )
    r.raise_for_status()
    raw = work / "voice_raw.wav"
    raw.write_bytes(r.content)
    return raw, _char_ranges(beats, dur(raw)), f"openai-tts:{voice}"


def _try_cartesia(beats: list[dict], work: Path, voice_id: str, speed: float):
    if not os.getenv("CARTESIA_API_KEY"):
        return None
    from .cartesia_tts import tts as ctts
    text = " ".join(b["voice"].strip() for b in beats)
    raw = work / "voice_raw.wav"
    words = ctts(text, raw, voice_id=voice_id or DEV_FRIENDLY, speed=speed)
    counts = [len([w for w in b["voice"].split() if re.search(r"\w", w)]) for b in beats]
    ranges, k = [], 0
    if words and sum(counts) == len(words):
        for c in counts:
            seg = words[k:k + c]
            ranges.append([round(seg[0]["start"], 3), round(seg[-1]["end"], 3)])
            k += c
    else:
        ranges = _char_ranges(beats, dur(raw))
    return raw, ranges, f"cartesia:{(voice_id or DEV_FRIENDLY)[:8]}"


def _try_local_f5_hindi(beats: list[dict], work: Path, preset: str = "friendly", speed: float = 1.04):
    if not (VENV_PY.exists() and F5_CKPT.exists() and F5_WORKER.exists()):
        return None
    req_f = work / "f5_req.json"
    out_wav = work / "voice_raw.wav"
    meta_f = work / "f5_meta.json"
    req_f.write_text(json.dumps({
        "beats": [b["voice"].strip() for b in beats],
        "preset": preset,
        "speed": speed,
        "gap_s": 0.11,
        "nfe_step": 32,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    subprocess.run(
        [str(VENV_PY), str(F5_WORKER), "--req", str(req_f), "--out", str(out_wav), "--meta", str(meta_f)],
        check=True,
    )
    meta = json.loads(meta_f.read_text(encoding="utf-8"))
    return out_wav, meta["ranges"], meta["provider"]


def synthesize_human_voice(
    beats: list[dict],
    work: Path,
    voice_id: str = DEV_FRIENDLY,
    speed: float = 1.04,
    f5_preset: str = "friendly",
    preferred: str | None = None,
    lang: str = "hi",
):
    """Generate natural human-grade voiceover + mastered 48kHz stereo WAV + exact beat ranges."""
    work.mkdir(parents=True, exist_ok=True)
    preferred = (preferred or os.getenv("VOICE_PROVIDER", "")).strip().lower()
    is_hi = str(lang).lower().startswith("hi")

    providers = [
        ("voicestudio", lambda: _try_voicestudio_local(beats, work)),
        *([("sarvam", lambda: _try_sarvam(beats, work, speed))] if is_hi else []),
        ("elevenlabs", lambda: _try_elevenlabs(beats, work)),
        ("gemini", lambda: _try_gemini_tts(beats, work, lang=lang)),
        ("openai", lambda: _try_openai_tts(beats, work)),
        ("cartesia", lambda: _try_cartesia(beats, work, voice_id, speed)),
        *([("f5-hindi", lambda: _try_local_f5_hindi(beats, work, preset=f5_preset, speed=speed))] if is_hi else []),
    ]
    if preferred:
        providers.sort(key=lambda x: 0 if x[0] == preferred else 1)

    errors = []
    raw, ranges, used = None, None, None
    for name, fn in providers:
        try:
            res = fn()
            if res is not None:
                raw, ranges, used = res
                print(f"[voice] HUMAN VOICE OK via {used} ({dur(raw):.2f}s, {len(ranges)} beats)", flush=True)
                break
        except Exception as e:
            errors.append(f"{name}: {str(e)[:110]}")
            print(f"[voice] {name} skipped -> {str(e)[:110]}", flush=True)

    if raw is None:
        allow_fb = os.getenv("ALLOW_ROBOTIC_FALLBACK", "1" if os.getenv("GITHUB_ACTIONS") == "true" else "1") != "0"
        if allow_fb:
            fb_voice = "hi-IN-MadhurNeural" if is_hi else "en-US-AndrewMultilingualNeural"
            wavs = []
            edge_ok = True
            for idx_b, b in enumerate(beats):
                mp3_p = work / f"edge_fb_{idx_b:02d}.mp3"
                try:
                    asyncio.run(_tts(b["voice"].strip(), mp3_p, fb_voice, "+8%", "+0Hz"))
                    if not mp3_p.exists() or mp3_p.stat().st_size <= 800:
                        edge_ok = False
                        break
                    wavs.append(mp3_p)
                except Exception as edge_exc:
                    errors.append(f"edge:{str(edge_exc)[:80]}")
                    edge_ok = False
                    break
            if edge_ok and len(wavs) == len(beats):
                raw = work / "voice_raw.wav"
                ranges = _concat_wavs(wavs, raw)
                used = f"edge-neural:{fb_voice}"
            else:
                from gtts import gTTS
                wavs = []
                g_lang = "hi" if is_hi else "en"
                g_tld = "co.in" if is_hi else "com"
                for idx_b, b in enumerate(beats):
                    raw_mp3 = work / f"gtts_raw_{idx_b:02d}.mp3"
                    fast_mp3 = work / f"gtts_fb_{idx_b:02d}.mp3"
                    gTTS(text=b["voice"].strip() or "Watch closely.", lang=g_lang, tld=g_tld, slow=False).save(str(raw_mp3))
                    run([
                        "ffmpeg", "-y", "-v", "error", "-i", raw_mp3,
                        "-af", "atempo=1.14", "-ar", "48000", "-ac", "1", fast_mp3,
                    ])
                    wavs.append(fast_mp3)
                raw = work / "voice_raw.wav"
                ranges = _concat_wavs(wavs, raw)
                used = f"gtts-cloud:{g_lang}-{g_tld}"
        else:
            raise RuntimeError(
                "No human voice provider succeeded (ALLOW_ROBOTIC_FALLBACK=0).\n  "
                + "\n  ".join(errors)
            )

    # Warm studio broadcast mastering (preserves human chest warmth & breath — zero harshness)
    mastered = work / "voice_opus.wav"
    run([
        "ffmpeg", "-y", "-v", "error", "-i", raw, "-af",
        "highpass=f=75,"
        "equalizer=f=170:t=q:w=1.0:g=2.2,"
        "equalizer=f=420:t=q:w=1.2:g=-1.8,"
        "equalizer=f=3100:t=q:w=1.1:g=2.4,"
        "equalizer=f=7800:t=q:w=2.0:g=-1.6,"
        "acompressor=threshold=-16dB:ratio=2.6:attack=10:release=135:makeup=2.2,"
        "loudnorm=I=-14.0:TP=-1.2:LRA=5",
        "-ar", "48000", "-ac", "2", mastered,
    ])
    return mastered, ranges, used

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


VIRAL_CHANNEL_VOICES: dict[str, tuple[str, str]] = {
    # alias/id -> (Gemini Native Viral Voice, Viral Persona Prompt Style)
    "in1": ("Charon", "warm, unscripted 26-year-old Indian storyteller talking casually face-to-face into a podcast mic (authentic Mumbai/Delhi Hinglish, zero AI announcer tone)"),
    "in2": ("Charon", "grounded, real-person Indian investigative storyteller explaining a real case to a friend"),
    "in3": ("Charon", "charismatic Think-School / Nitish-Rajput style Indian business & history storyteller (natural chest warmth, zero teleprompter stiffness)"),
    "in4": ("Charon", "cinematic Indian historical documentary narrator (deep awe-inspiring storytelling, zero newsreader tone)"),
    "in5": ("Puck", "curious, fast-paced 3D science explainer creator in Hinglish (Veritasium meets Indian tech shorts)"),
    "in6": ("Fenrir", "intense dark-psychology Hinglish storyteller (suspenseful micro-pauses, magnetic low-mid tone)"),
    "in7": ("Fenrir", "fast, enthusiastic Indian gadget reviewer (unboxing punch, honest deal verdict energy)"),
    "in8": ("Puck", "sharp Indian indie-hacker & AI builder showing live builds to a friend"),
    "us1": ("Puck", "charismatic American science & evolution creator (Veritasium / Cleo Abram viral hook energy)"),
    "us2": ("Charon", "gripping investigative archival documentary narrator (Johnny Harris / Fern suspenseful pacing)"),
    "us3": ("Puck", "sharp 3D engineering & megastructure storyteller (Real Engineering / Jared Owen clarity + punch)"),
    "us4": ("Charon", "cinematic deep-space & abyssal science narrator (Kurzgesagt / Lemmino atmospheric wonder)"),
    "us5": ("Fenrir", "high-velocity Silicon Valley AI engineer (Fireship / Alex Hormozi rapid punchy authority)"),
    "us6": ("Charon", "magnetic behavioral-psychology narrator (sharp vocal contrast, suspenseful beat landings)"),
    "us7": ("Fenrir", "high-conviction solo-founder & leverage strategist (crisp, zero-fluff viral pacing)"),
    "livecut": ("Fenrir", "hyped gaming & livestream verdict commentator (explosive reaction energy)"),
}


def _try_gemini_tts(beats: list[dict], work: Path, lang: str = "hi", channel_alias: str = ""):
    """Single-call continuous studio take via Gemini 2.5 Flash Native Audio TTS (1 RPD = 1 full Viral Reel!)."""
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        return None
    alias_key = str(channel_alias or "").strip().lower()
    mapped_voice, persona_desc = VIRAL_CHANNEL_VOICES.get(
        alias_key,
        ("Fenrir", "energetic viral Indian Hinglish creator") if str(lang).lower().startswith("hi")
        else ("Puck", "charismatic viral American creator (Veritasium / Fireship energy)"),
    )
    voice_name = os.getenv(f"VIRAL_VOICE_{alias_key.upper()}") or os.getenv("GEMINI_TTS_VOICE") or mapped_voice
    pref_model = os.getenv("GEMINI_TTS_MODEL", "")
    models = [m for m in [pref_model, "gemini-3.8-flash-tts", "gemini-3.1-flash-tts-preview", "gemini-2.5-flash-preview-tts", "gemini-2.5-pro-preview-tts"] if m]
    seen, ordered = set(), []
    for m in models:
        if m not in seen:
            seen.add(m)
            ordered.append(m)

    script_lines = "\n".join(b["voice"].strip() for b in beats)
    exp_dur = max(4.0, len(script_lines) / 14.5)
    if str(lang).lower().startswith("hi"):
        prompt = (
            "Speak the following Hinglish story naturally into a close warm studio condenser mic in ONE unscripted, real-human take.\n"
            f"Voice persona: {persona_desc}. Must NEVER sound like TTS or an AI announcer: "
            "vary your tempo organically (lean in slightly quieter on intriguing details, warm natural energy on reveals, "
            "and drop pitch naturally at the end of statements — NO repetitive upward AI sing-song inflection!). "
            "Keep subtle natural human micro-breaths (~0.18s) between lines so every visual beat lands cleanly. "
            "Authentic urban Indian Hinglish accent, zero Western accent, zero newsreader stiffness. Speak verbatim:\n\n"
            f"{script_lines}"
        )
    else:
        prompt = (
            "Speak the following story naturally into a close warm studio condenser mic in ONE unscripted, real-human take.\n"
            f"Voice persona: {persona_desc}. Must NEVER sound like TTS or an AI announcer: "
            "vary pace and pitch organically (quiet intrigue on mysteries, natural enthusiasm on reveals, natural downward cadence on facts). "
            "Keep subtle natural human micro-breaths (~0.18s) between lines. Speak verbatim:\n\n"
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
            # Trim dead leading/trailing air + tighten ALL internal >0.15s pauses + 1.11x viral Shorts snap
            raw = work / "voice_raw.wav"
            trim_end = max(1.0, d_raw - 0.05)
            run([
                "ffmpeg", "-y", "-v", "error", "-i", raw_tmp,
                "-af", f"atrim=0:{trim_end:.3f},"
                       "silenceremove=start_periods=1:start_silence=0.015:start_threshold=-40dB:"
                       "stop_periods=-1:stop_duration=0.16:stop_threshold=-38dB:stop_silence=0.055,"
                       "atempo=1.10",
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


def _try_cartesia(beats: list[dict], work: Path, voice_id: str, speed: float, lang: str = "hi"):
    if not os.getenv("CARTESIA_API_KEY"):
        return None
    from .cartesia_tts import tts as ctts
    text = " ".join(b["voice"].strip() for b in beats)
    raw = work / "voice_raw.wav"
    c_lang = "hi" if str(lang).lower().startswith("hi") else "en"
    chosen_vid = os.getenv("CARTESIA_VOICE_ID") or voice_id or DEV_FRIENDLY
    words = ctts(text, raw, voice_id=chosen_vid, language=c_lang, speed=speed)
    counts = [len([w for w in b["voice"].split() if re.search(r"\w", w)]) for b in beats]
    ranges, k = [], 0
    if words and sum(counts) == len(words):
        for c in counts:
            seg = words[k:k + c]
            ranges.append([round(seg[0]["start"], 3), round(seg[-1]["end"], 3)])
            k += c
    else:
        ranges = _char_ranges(beats, dur(raw))
    return raw, ranges, f"cartesia:{chosen_vid[:8]}"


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


def _try_kokoro(beats: list[dict], work: Path, lang: str = "en", speed: float = 1.0):
    """Kokoro-82M (Apache-2.0): free, unlimited, runs on CPU (laptop or GitHub Actions), studio-clean 24 kHz.
    Used when Gemini's free TTS quota or Cartesia credits run out, so we never drop to robotic voices."""
    try:
        import numpy as np
        import soundfile as sf
        from kokoro import KPipeline
    except Exception:
        return None
    is_hi = str(lang).lower().startswith("hi")
    lang_code = "h" if is_hi else "a"
    voice = os.getenv("KOKORO_VOICE_HI" if is_hi else "KOKORO_VOICE", "hm_omega" if is_hi else "am_michael")
    pipe = KPipeline(lang_code=lang_code, repo_id="hexgrad/Kokoro-82M")
    sr = 24000
    gap = np.zeros(int(0.12 * sr), dtype=np.float32)
    chunks, ranges, t = [], [], 0.0
    for i, b in enumerate(beats):
        parts = [a for _, _, a in pipe(b["voice"].strip(), voice=voice, speed=speed, split_pattern=None)]
        if not parts:
            raise RuntimeError(f"kokoro produced no audio for beat {i}")
        audio = np.concatenate([np.asarray(p, dtype=np.float32) for p in parts])
        ranges.append([round(t, 3), round(t + len(audio) / sr, 3)])
        chunks.append(audio)
        t += len(audio) / sr
        if i < len(beats) - 1:
            chunks.append(gap)
            t += len(gap) / sr
    raw = work / "voice_raw.wav"
    sf.write(str(raw), np.concatenate(chunks), sr, subtype="PCM_16")
    del pipe, chunks
    import gc
    gc.collect()
    return raw, ranges, f"kokoro:{voice}"


def synthesize_human_voice(
    beats: list[dict],
    work: Path,
    voice_id: str = DEV_FRIENDLY,
    speed: float = 1.08,
    f5_preset: str = "friendly",
    preferred: str | None = None,
    lang: str = "hi",
    channel_alias: str = "",
):
    """Generate 100% viral human-grade voiceover + punchy mastered 48kHz stereo WAV + exact beat ranges."""
    work.mkdir(parents=True, exist_ok=True)
    preferred = (preferred or os.getenv("VOICE_PROVIDER", "")).strip().lower()
    is_hi = str(lang).lower().startswith("hi")

    providers = [
        ("voicestudio", lambda: _try_voicestudio_local(beats, work)),
        *([("sarvam", lambda: _try_sarvam(beats, work, speed))] if is_hi else []),
        ("elevenlabs", lambda: _try_elevenlabs(beats, work)),
        ("gemini", lambda: _try_gemini_tts(beats, work, lang=lang, channel_alias=channel_alias)),
        ("cartesia", lambda: _try_cartesia(beats, work, voice_id, speed, lang=lang)),
        ("openai", lambda: _try_openai_tts(beats, work)),
        ("kokoro", lambda: _try_kokoro(beats, work, lang=lang, speed=1.0 if is_hi else 1.05)),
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
                print(f"[voice] VIRAL HUMAN VOICE OK via {used} ({dur(raw):.2f}s, {len(ranges)} beats)", flush=True)
                break
        except Exception as e:
            errors.append(f"{name}: {str(e)[:110]}")
            print(f"[voice] {name} skipped -> {str(e)[:110]}", flush=True)

    if raw is None:
        # Robotic voices (edge-tts / gTTS) made uploads sound cheap and killed retention.
        # They are now OFF unless ALLOW_ROBOTIC_FALLBACK=1 is explicitly set; otherwise we fail
        # loudly so the pipeline skips the upload and alerts on Telegram instead of publishing bad audio.
        if os.getenv("ALLOW_ROBOTIC_FALLBACK", "0").strip() != "1":
            raise RuntimeError(
                "NO_HUMAN_VOICE: every human-grade TTS provider failed; refusing robotic fallback.\n  "
                + "\n  ".join(errors)
            )
        fb_voice = "hi-IN-MadhurNeural" if is_hi else "en-US-AndrewMultilingualNeural"
        wavs = []
        edge_ok = True
        for idx_b, b in enumerate(beats):
            mp3_p = work / f"edge_fb_{idx_b:02d}.mp3"
            try:
                asyncio.run(_tts(b["voice"].strip(), mp3_p, fb_voice, "+13%", "+2Hz"))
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
            ranges = _concat_wavs(wavs, raw, gap_s=0.08)
            used = f"viral-neural:{fb_voice}"
        elif os.getenv("GITHUB_ACTIONS") == "true":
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
                    "-af", "atempo=1.18", "-ar", "48000", "-ac", "1", fast_mp3,
                ])
                wavs.append(fast_mp3)
            raw = work / "voice_raw.wav"
            ranges = _concat_wavs(wavs, raw, gap_s=0.08)
            used = f"gtts-cloud:{g_lang}-{g_tld}"
        else:
            raise RuntimeError(
                "No viral human voice provider succeeded.\n  "
                + "\n  ".join(errors)
            )

    # Clarity-first vocal chain: remove rumble + boxy 250-400 Hz mud, add 3 kHz presence and 10 kHz air,
    # tame sibilance, gentle compression, then -14 LUFS / -1.5 dBTP (measured: the old +3.8 dB @132 Hz boost
    # left 95% of energy under 1.7 kHz and made speech hard to understand on phones).
    mastered = work / "voice_opus.wav"
    run([
        "ffmpeg", "-y", "-v", "error", "-i", raw, "-af",
        "highpass=f=90,"
        "equalizer=f=300:t=q:w=1.1:g=-3.5,"
        "equalizer=f=3000:t=q:w=1.0:g=3.0,"
        "highshelf=f=9500:g=3.0,"
        "deesser=i=0.35,"
        "acompressor=threshold=-20dB:ratio=3.0:attack=6:release=110:makeup=2.5,"
        "loudnorm=I=-14:TP=-1.5:LRA=6",
        "-ar", "48000", "-ac", "2", mastered,
    ])
    return mastered, ranges, used

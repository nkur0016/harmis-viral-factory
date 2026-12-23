"""Smooth Continuous Single-Stream 3-Layer Cinema Sound Engine (Zero Stuttering, Warm Film Score).

Fixes ALL choppy/robotic voice issues:
  1. Synthesizes the ENTIRE script in ONE continuous take (never chops/glues per-beat with
     mismatched pitch/rate jumps that caused 'atak-atak' stuttering!).
  2. Voice priority:
       Tier 1: Gemini 2.5 Flash Native Audio (GEMINI_API_KEY) — real warm human Hinglish storyteller.
       Tier 2: Cartesia Sonic-3 (CARTESIA_API_KEY) — studio Hindi voice.
       Tier 3: Single-stream continuous edge-tts (hi-IN-MadhurNeural at steady natural +6%, 0Hz)
               with gentle breath preservation (never slices mid-word or chops consonants!).
  3. Warm Hans-Zimmer-style subtle cinema pad + soft low-end pulse (-20 dB under voice) + gentle
     organic cinema transition whooshes (ZERO harsh synthetic beeps or square-wave glitches!).
  4. Broadcast 2-pass EBU R128 mastering (-14.0 LUFS, <= -1.5 dBTP, 0 dead air > 350ms).
"""
from __future__ import annotations

import asyncio
import base64
import json
import math
import os
import re
import subprocess
import wave
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import edge_tts
import numpy as np
import requests
import soundfile as sf
from scipy.signal import butter, filtfilt

SR = 48000


@dataclass
class AudioBuildResult:
    mastered_wav: Path
    voice_only_wav: Path
    duration_sec: float
    beat_ranges: list[list[float]]
    word_captions: list[dict[str, Any]]
    voice_engine: str


def _run_ffmpeg(cmd: list[str], timeout: int = 90) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, capture_output=True, text=True, check=True, timeout=timeout)


def _trim_silence(
    samples: np.ndarray,
    events: list[dict[str, Any]],
    sr: int = SR,
    thresh_db: float = -44.0,
    keep_lead_s: float = 0.035,
    keep_tail_s: float = 0.055,
    max_internal_gap_s: float = 0.27,
    target_internal_gap_s: float = 0.14,
) -> tuple[np.ndarray, list[dict[str, Any]]]:
    """Gently trims ONLY long dead-air gaps (>270ms) down to natural 140ms human breaths with smooth 22ms cross-fades."""
    if len(samples) == 0:
        return samples, events

    hop = int(0.020 * sr)
    n_frames = max(1, len(samples) // hop)
    thresh = 10.0 ** (thresh_db / 20.0)

    is_silent = np.zeros(n_frames, dtype=bool)
    for i in range(n_frames):
        seg = samples[i * hop : (i + 1) * hop]
        rms = float(np.sqrt(np.mean(seg * seg) + 1e-12))
        is_silent[i] = rms < thresh

    keep_ranges: list[tuple[int, int]] = []
    shift_pts: list[tuple[float, float]] = [(0.0, 0.0)]
    removed_cum = 0.0
    fi = 0
    last_kept = 0

    while fi < n_frames:
        if is_silent[fi]:
            fj = fi
            while fj < n_frames and is_silent[fj]:
                fj += 1
            s0 = fi * hop
            s1 = min(len(samples), fj * hop)
            dur = (s1 - s0) / float(sr)

            if fi == 0 and dur > keep_lead_s:
                k0 = max(s0, s1 - int(keep_lead_s * sr))
                removed_cum += (k0 - s0) / float(sr)
                last_kept = k0
                shift_pts.append((k0 / float(sr), removed_cum))
            elif fj == n_frames and dur > keep_tail_s:
                k1 = min(s1, s0 + int(keep_tail_s * sr))
                if k1 > last_kept:
                    keep_ranges.append((last_kept, k1))
                removed_cum += (s1 - k1) / float(sr)
                last_kept = len(samples)
                shift_pts.append((s1 / float(sr), removed_cum))
            elif dur > max_internal_gap_s:
                half = int((target_internal_gap_s / 2.0) * sr)
                ca = s0 + half
                cb = s1 - half
                if cb > ca:
                    if ca > last_kept:
                        keep_ranges.append((last_kept, ca))
                    last_kept = cb
                    removed_cum += (cb - ca) / float(sr)
                    shift_pts.append((cb / float(sr), removed_cum))
            fi = fj
        else:
            fi += 1

    if last_kept < len(samples):
        keep_ranges.append((last_kept, len(samples)))
    if not keep_ranges:
        keep_ranges = [(0, len(samples))]

    fade = min(int(0.022 * sr), 1056)
    chunks: list[np.ndarray] = []
    for idx, (a, b) in enumerate(keep_ranges):
        if b <= a:
            continue
        c = samples[a:b].copy()
        if idx > 0 and len(c) > fade:
            # Smooth raised-cosine fade-in (zero click, zero choppy splice)
            t_f = np.linspace(0.0, np.pi, fade, dtype=np.float32)
            c[:fade] *= 0.5 * (1.0 - np.cos(t_f))
        if idx < len(keep_ranges) - 1 and len(c) > fade:
            t_f = np.linspace(0.0, np.pi, fade, dtype=np.float32)
            c[-fade:] *= 0.5 * (1.0 + np.cos(t_f))
        chunks.append(c)

    out = np.concatenate(chunks).astype(np.float32) if chunks else samples.astype(np.float32)
    out_dur = len(out) / float(sr)

    def remap(t: float) -> float:
        rem = 0.0
        for pt_t, pt_rem in shift_pts:
            if t >= pt_t:
                rem = pt_rem
            else:
                break
        return max(0.0, min(out_dur, t - rem))

    mapped: list[dict[str, Any]] = []
    for ev in events:
        st = remap(float(ev["start"]))
        en = remap(float(ev["end"]))
        if en <= st:
            en = min(out_dur, st + 0.08)
        mapped.append({"text": ev["text"], "start": st, "end": en})
    return out, mapped


def _align_roman_words_to_events(
    roman_text: str,
    raw_events: list[dict[str, Any]],
    beat_start: float,
    beat_dur: float,
) -> list[dict[str, Any]]:
    words = [w.strip("—–") for w in roman_text.split() if w.strip("—–")]
    if not words:
        return []
    if len(raw_events) >= 2:
        t0 = beat_start + raw_events[0]["start"]
        t1 = beat_start + max(raw_events[-1]["end"], raw_events[0]["start"] + 0.15)
    else:
        t0 = beat_start + 0.03
        t1 = beat_start + max(0.25, beat_dur - 0.04)

    span = max(0.15, t1 - t0)
    weights = [max(2.0, float(len(w))) for w in words]
    total_w = sum(weights)
    acc = 0.0
    out: list[dict[str, Any]] = []
    for w, wt in zip(words, weights):
        ws = t0 + span * (acc / total_w)
        acc += wt
        we = t0 + span * (acc / total_w)
        out.append({"word": w, "start": round(ws, 3), "end": round(we, 3)})
    return out


def _distribute_beats_over_duration(
    beats: list[dict[str, Any]],
    total_dur: float,
    word_events: list[dict[str, Any]] | None = None,
) -> tuple[list[list[float]], list[dict[str, Any]]]:
    """Maps continuous single-take speech cleanly onto per-beat ranges and synced Roman Hinglish captions."""
    roman_beats = [[w.strip("—–") for w in b["voice"].split() if w.strip("—–")] for b in beats]
    total_roman_words = sum(len(wb) for wb in roman_beats)

    # When WordBoundary events exist from single-stream synthesis, anchor beat & word timings directly to speech pace
    if word_events and len(word_events) >= max(8, int(total_roman_words * 0.45)):
        n_ev = len(word_events)
        beat_ranges: list[list[float]] = []
        word_captions: list[dict[str, Any]] = []
        w_cursor = 0
        for b_idx, words in enumerate(roman_beats):
            cnt = max(1, len(words))
            ev_i0 = min(n_ev - 1, int(round(w_cursor / max(1, total_roman_words) * n_ev)))
            w_cursor += cnt
            ev_i1 = min(n_ev - 1, max(ev_i0, int(round(w_cursor / max(1, total_roman_words) * n_ev)) - 1))
            s0 = float(word_events[ev_i0]["start"]) if b_idx > 0 else 0.0
            s1 = float(word_events[ev_i1]["end"]) if b_idx < len(beats) - 1 else total_dur
            if s1 <= s0 + 0.15:
                s1 = min(total_dur, s0 + 0.35)
            beat_ranges.append([round(s0, 3), round(s1, 3)])
            word_captions.extend(_align_roman_words_to_events(" ".join(words), [], s0, s1 - s0))
        return beat_ranges, word_captions

    weights = [max(6.0, float(len(b["voice"].replace(" ", ""))) + 2.5) for b in beats]
    tw = sum(weights)
    acc = 0.0
    beat_ranges = []
    word_captions = []
    for b, wt in zip(beats, weights):
        s0 = total_dur * (acc / tw)
        acc += wt
        s1 = total_dur * (acc / tw)
        beat_ranges.append([round(s0, 3), round(s1, 3)])
        word_captions.extend(_align_roman_words_to_events(b["voice"], [], s0, max(0.2, s1 - s0)))
    return beat_ranges, word_captions


def _clean_continuous_script(beats: list[dict[str, Any]], use_spoken: bool = False) -> str:
    """Joins beats into one natural, smooth, phonetically fluent paragraph without choppy breaks."""
    parts: list[str] = []
    for idx, b in enumerate(beats):
        raw = (b.get("spoken") if (use_spoken and b.get("spoken")) else b["voice"]).strip()
        raw = raw.replace("—", ",").replace("–", ",").replace("  ", " ").strip()
        raw = re.sub(r"\s*,\s*", ", ", raw)
        if idx == len(beats) - 1:
            # Open loop ending flows seamlessly back into Line 1 without hard stop
            raw = raw.rstrip(".।!?, ")
        else:
            if raw and raw[-1] not in ".!?।,":
                raw += ","
        parts.append(raw)
    return " ".join(parts)


def _try_gemini_studio_voice(
    beats: list[dict[str, Any]],
    work_dir: Path,
) -> tuple[np.ndarray, list[list[float]], list[dict[str, Any]], str] | None:
    """Single-call warm human studio Hinglish voiceover via Gemini Native Audio (zero robotic sound)."""
    key = (os.getenv("GEMINI_API_KEY") or "").strip()
    if not key:
        return None

    script_paragraph = _clean_continuous_script(beats, use_spoken=False)
    exp_dur = max(6.0, len(script_paragraph) / 14.5)
    voice_name = (os.getenv("GEMINI_TTS_VOICE") or "Fenrir").strip()
    prompt = (
        "Read the following Hinglish cinema breakdown in ONE smooth, continuous, natural human take "
        "into a warm close studio microphone — like a calm, gripping Indian documentary storyteller (Dhruv Rathee / Mohak style).\n"
        "Strict vocal rules: ZERO stuttering, ZERO robotic syllable breaks, ZERO overly fast rushed words, "
        "natural Indian English pronunciation for movie/character names, smooth connected flow across clauses, "
        "warm expressive pitch variation with natural downward endings. Read verbatim:\n\n"
        f"{script_paragraph}"
    )

    for model in ("gemini-2.5-flash-preview-tts", "gemini-2.5-pro-preview-tts"):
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
                print(f"[voice] gemini {model} HTTP {r.status_code}: {r.text[:120]}", flush=True)
                continue
            part = r.json()["candidates"][0]["content"]["parts"][0]["inlineData"]
            pcm = base64.b64decode(part["data"])
            raw_24k = work_dir / "_gemini_raw_24k.wav"
            with wave.open(str(raw_24k), "wb") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(24000)
                wf.writeframes(pcm)
            arr_check, sr_check = sf.read(str(raw_24k), dtype="float32")
            raw_dur = len(arr_check) / float(sr_check)
            if raw_dur < exp_dur * 0.42 or raw_dur > exp_dur * 2.25:
                print(f"[voice] gemini {model} abnormal duration {raw_dur:.1f}s (expected ~{exp_dur:.1f}s)", flush=True)
                continue

            smooth_48k = work_dir / "_gemini_smooth_48k.wav"
            _run_ffmpeg(
                [
                    "ffmpeg", "-y", "-v", "error", "-i", str(raw_24k),
                    "-af", "atempo=1.06",
                    "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le", str(smooth_48k),
                ]
            )
            arr, _ = sf.read(str(smooth_48k), dtype="float32")
            if arr.ndim > 1:
                arr = arr.mean(axis=1)
            trimmed, _ = _trim_silence(arr.astype(np.float32), [], sr=SR)
            dur_s = len(trimmed) / float(SR)
            beat_ranges, word_captions = _distribute_beats_over_duration(beats, dur_s)
            return trimmed, beat_ranges, word_captions, f"gemini_studio:{model}:{voice_name}"
        except Exception as exc:
            print(f"[voice] gemini {model} skipped -> {str(exc)[:110]}", flush=True)
    return None


def _try_cartesia_studio_voice(
    beats: list[dict[str, Any]],
    work_dir: Path,
) -> tuple[np.ndarray, list[list[float]], list[dict[str, Any]], str] | None:
    """Smooth single-take Hindi studio voiceover via Cartesia Sonic when CARTESIA_API_KEY is configured."""
    key = (os.getenv("CARTESIA_API_KEY") or "").strip()
    if not key:
        return None
    vid = (os.getenv("CARTESIA_VOICE_ID") or "910fb75e-1d20-4840-ac63-ac6b26a71bdc").strip()
    text = _clean_continuous_script(beats, use_spoken=False)
    try:
        r = requests.post(
            "https://api.cartesia.ai/tts/bytes",
            headers={
                "X-API-Key": key,
                "Cartesia-Version": "2025-04-16",
                "Content-Type": "application/json",
            },
            json={
                "model_id": "sonic-2",
                "transcript": text,
                "voice": {"mode": "id", "id": vid},
                "language": "hi",
                "output_format": {"container": "wav", "encoding": "pcm_s16le", "sample_rate": 44100},
            },
            timeout=(8, 60),
        )
        if not r.ok or len(r.content) < 8000:
            print(f"[voice] cartesia HTTP {r.status_code}: {r.text[:110]}", flush=True)
            return None
        raw_p = work_dir / "_cartesia_raw.wav"
        smooth_48k = work_dir / "_cartesia_48k.wav"
        raw_p.write_bytes(r.content)
        _run_ffmpeg(
            [
                "ffmpeg", "-y", "-v", "error", "-i", str(raw_p),
                "-af", "atempo=1.04",
                "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le", str(smooth_48k),
            ]
        )
        arr, _ = sf.read(str(smooth_48k), dtype="float32")
        if arr.ndim > 1:
            arr = arr.mean(axis=1)
        trimmed, _ = _trim_silence(arr.astype(np.float32), [], sr=SR)
        dur_s = len(trimmed) / float(SR)
        beat_ranges, word_captions = _distribute_beats_over_duration(beats, dur_s)
        return trimmed, beat_ranges, word_captions, f"cartesia_studio:{vid[:8]}"
    except Exception as exc:
        print(f"[voice] cartesia skipped -> {str(exc)[:110]}", flush=True)
        return None


async def _synth_edge_continuous(
    full_text: str,
    voice: str,
    out_mp3: Path,
    rate: str = "+7%",
) -> list[dict[str, Any]]:
    """Synthesizes the ENTIRE script in ONE continuous stream so prosody flows smoothly with ZERO stuttering."""
    comm = edge_tts.Communicate(full_text, voice, rate=rate, pitch="+0Hz", boundary="WordBoundary")
    events: list[dict[str, Any]] = []
    with open(out_mp3, "wb") as f:
        async for chunk in comm.stream():
            ctype = chunk.get("type")
            if ctype == "audio":
                f.write(chunk["data"])
            elif ctype == "WordBoundary":
                off_s = float(chunk.get("offset", 0)) / 10_000_000.0
                dur_s = max(0.06, float(chunk.get("duration", 0)) / 10_000_000.0)
                events.append({"text": str(chunk.get("text", "")).strip(), "start": off_s, "end": off_s + dur_s})
    return events


def _synth_sfx(kind: str, sr: int = SR) -> np.ndarray:
    """Synthesizes warm, organic, cinema-grade SFX (NO harsh synthetic beeps or buzzing square waves)."""
    rng = np.random.default_rng(abs(hash(kind)) % (2**31 - 1))

    if kind == "impact_boom":
        dur = 0.45
        t = np.linspace(0, dur, int(sr * dur), endpoint=False, dtype=np.float32)
        freq = 88.0 * np.exp(-t * 5.2) + 34.0
        ph = 2.0 * np.pi * np.cumsum(freq) / sr
        sub = np.sin(ph) * np.exp(-t * 6.0)
        air = rng.standard_normal(len(t)).astype(np.float32) * np.exp(-t * 24.0)
        b, a = butter(2, 420.0 / (0.5 * sr), btype="low")
        air = filtfilt(b, a, air).astype(np.float32)
        return ((0.72 * sub + 0.28 * air) * 0.38).astype(np.float32)

    if kind == "solar_flare":
        dur = 0.50
        t = np.linspace(0, dur, int(sr * dur), endpoint=False, dtype=np.float32)
        env = np.sin(np.pi * (t / dur)) ** 1.1
        # Warm soft cinematic fifth swell
        swell = 0.50 * np.sin(2 * np.pi * 220.0 * t) + 0.35 * np.sin(2 * np.pi * 329.63 * t)
        return (swell * env * 0.22).astype(np.float32)

    # Organic film whoosh / soft low-pass air transition for all other cues (clean, non-distracting!)
    dur = 0.26
    t = np.linspace(0, dur, int(sr * dur), endpoint=False, dtype=np.float32)
    noise = rng.standard_normal(len(t)).astype(np.float32)
    b, a = butter(2, [180.0 / (0.5 * sr), 1200.0 / (0.5 * sr)], btype="band")
    w = filtfilt(b, a, noise).astype(np.float32)
    env = np.sin(np.pi * (t / dur)) ** 1.4
    return (w * env * 0.26).astype(np.float32)


def _synth_scifi_bgm(total_samples: int, sr: int = SR) -> np.ndarray:
    """Generates a warm, lush Hans-Zimmer-inspired cinema ambient underscore (soft, never harsh or beepy)."""
    t = np.arange(total_samples, dtype=np.float32) / float(sr)
    # Slow cinematic minor progression (D2 -> Bb1 -> F2 -> C2 every 4 seconds)
    roots = [73.42, 58.27, 87.31, 65.41]
    bar_idx = (t / 4.0).astype(np.int32) % len(roots)
    root_f = np.array([roots[i] for i in bar_idx], dtype=np.float32)

    # Smooth low-frequency cello/sub drone
    ph1 = 2.0 * np.pi * np.cumsum(root_f) / sr
    ph2 = 2.0 * np.pi * np.cumsum(root_f * 1.5) / sr  # warm fifth
    ph3 = 2.0 * np.pi * np.cumsum(root_f * 2.0) / sr  # octave
    ph4 = 2.0 * np.pi * np.cumsum(root_f * 2.995) / sr  # subtle stereo shimmer

    # Gentle organic cinema heartbeat pulse (soft low thump every 1.25s — feels cinematic!)
    pulse = 0.72 + 0.28 * np.exp(-((t % 1.25) / 0.28))

    left = (0.52 * np.sin(ph1) + 0.26 * np.sin(ph2) + 0.16 * np.sin(ph3) + 0.08 * np.sin(ph4)) * pulse
    right = (0.52 * np.sin(ph1 + 0.15) + 0.26 * np.sin(ph2 - 0.12) + 0.16 * np.sin(ph3 + 0.2) + 0.08 * np.sin(ph4 + 0.4)) * pulse

    # Warm low-pass at 900 Hz so vocal presence (1.2–4.5 kHz) is 100% crystal clear & untouched
    b_hp, a_hp = butter(2, 48.0 / (0.5 * sr), btype="high")
    b_lp, a_lp = butter(2, 920.0 / (0.5 * sr), btype="low")
    left = filtfilt(b_lp, a_lp, filtfilt(b_hp, a_hp, left)).astype(np.float32)
    right = filtfilt(b_lp, a_lp, filtfilt(b_hp, a_hp, right)).astype(np.float32)

    fade = min(int(0.030 * sr), total_samples // 10)
    if fade > 0:
        ramp = np.linspace(0.0, 1.0, fade, dtype=np.float32)
        left[:fade] *= ramp
        right[:fade] *= ramp
        left[-fade:] *= ramp[::-1]
        right[-fade:] *= ramp[::-1]

    stereo = np.stack([left, right], axis=1)
    peak = float(np.max(np.abs(stereo)) + 1e-9)
    return (stereo / peak * 0.12).astype(np.float32)


def _sidechain_duck(bgm_stereo: np.ndarray, voice_mono: np.ndarray, sr: int = SR, duck_db: float = -10.5) -> np.ndarray:
    """Smoothly ducks underscore underneath speech using gentle RMS envelope follower."""
    hop = int(0.020 * sr)
    n_blocks = max(1, int(math.ceil(len(voice_mono) / float(hop))))
    env = np.zeros(n_blocks, dtype=np.float32)
    for i in range(n_blocks):
        seg = voice_mono[i * hop : min(len(voice_mono), (i + 1) * hop)]
        env[i] = float(np.sqrt(np.mean(seg * seg) + 1e-12))

    smooth = np.zeros_like(env)
    cur = 0.0
    for i, val in enumerate(env):
        alpha = 0.45 if val > cur else 0.10
        cur = (1.0 - alpha) * cur + alpha * float(val)
        smooth[i] = cur

    active = np.clip((smooth - 0.012) / 0.045, 0.0, 1.0)
    duck_lin = 10.0 ** (duck_db / 20.0)
    gain_blocks = 1.0 - active * (1.0 - duck_lin)

    sample_idx = np.linspace(0, n_blocks - 1, len(voice_mono), dtype=np.float32)
    gain = np.interp(sample_idx, np.arange(n_blocks, dtype=np.float32), gain_blocks).astype(np.float32)
    return bgm_stereo * gain[:, None]


def _two_pass_loudnorm(raw_wav: Path, out_wav: Path) -> None:
    """Broadcast 2-pass EBU R128 mastering to -14.0 LUFS, <= -1.5 dBTP."""
    p1 = _run_ffmpeg(
        [
            "ffmpeg", "-y", "-v", "error", "-i", str(raw_wav),
            "-af", "loudnorm=I=-14.0:TP=-1.5:LRA=9:print_format=json",
            "-f", "null", "-",
        ]
    )
    txt = p1.stderr
    js, je = txt.rfind("{"), txt.rfind("}")
    if js != -1 and je != -1:
        st = json.loads(txt[js : je + 1])
        af = (
            f"loudnorm=I=-14.0:TP=-1.5:LRA=9:"
            f"measured_I={st['input_i']}:measured_TP={st['input_tp']}:"
            f"measured_LRA={st['input_lra']}:measured_thresh={st['input_thresh']}:"
            f"offset={st['target_offset']}:linear=true,"
            "alimiter=limit=0.84:attack=3:release=45:level=false"
        )
    else:
        af = "loudnorm=I=-14.0:TP=-1.5:LRA=9,alimiter=limit=0.84:attack=3:release=45:level=false"

    _run_ffmpeg(
        [
            "ffmpeg", "-y", "-v", "error", "-i", str(raw_wav),
            "-af", af, "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(out_wav),
        ]
    )


def build_episode_audio(
    episode: dict[str, Any],
    work_dir: Path,
    voice_name: str = "hi-IN-MadhurNeural",
) -> AudioBuildResult:
    """Builds smooth, stutter-free 3-layer broadcast audio (Gemini -> Cartesia -> Single-Stream Neural)."""
    work_dir.mkdir(parents=True, exist_ok=True)
    beats = episode["beats"]

    voice_mono: np.ndarray | None = None
    beat_ranges: list[list[float]] = []
    word_captions: list[dict[str, Any]] = []
    used_engine = ""

    # Tier 1: Gemini 2.5 Flash Native Audio (ONE smooth human take)
    studio = _try_gemini_studio_voice(beats, work_dir)
    if studio is None:
        # Tier 2: Cartesia Sonic-2/3 (ONE smooth studio Hindi take)
        studio = _try_cartesia_studio_voice(beats, work_dir)

    if studio is not None:
        voice_mono, beat_ranges, word_captions, used_engine = studio
    else:
        # Tier 3: ONE SINGLE CONTINUOUS STREAM (eliminates ALL per-beat pitch/rate jump stuttering!)
        # Use clean Devanagari spoken text with hi-IN-MadhurNeural so Indian phonetics flow naturally
        full_text = _clean_continuous_script(beats, use_spoken=True)
        mp3_p = work_dir / "_continuous_voice.mp3"
        wav_p = work_dir / "_continuous_voice.wav"
        raw_events = asyncio.run(_synth_edge_continuous(full_text, voice_name, mp3_p, rate="+8%"))
        _run_ffmpeg(["ffmpeg", "-y", "-v", "error", "-i", str(mp3_p), "-ar", str(SR), "-ac", "1", str(wav_p)])
        arr, _ = sf.read(str(wav_p), dtype="float32")
        if arr.ndim > 1:
            arr = arr.mean(axis=1)
        trimmed, mapped_ev = _trim_silence(arr.astype(np.float32), raw_events, sr=SR)
        dur_s = len(trimmed) / float(SR)
        beat_ranges, word_captions = _distribute_beats_over_duration(beats, dur_s, word_events=mapped_ev)
        voice_mono = trimmed
        used_engine = f"edge_single_stream:{voice_name}"

    # Smooth 0.14s ambient tail so loop blends seamlessly without abrupt cutoff
    voice_mono = np.concatenate([voice_mono, np.zeros(int(0.14 * SR), dtype=np.float32)]).astype(np.float32)

    v_raw_p = work_dir / "_voice_raw.wav"
    v_eq_p = work_dir / "voice_only.wav"
    sf.write(str(v_raw_p), voice_mono, SR)
    # Warm broadcast radio/podcast voice EQ (gentle warmth at 180Hz, smooth presence at 2.6kHz, soft de-ess at 6.5kHz)
    _run_ffmpeg(
        [
            "ffmpeg", "-y", "-v", "error", "-i", str(v_raw_p),
            "-af",
            "highpass=f=75,equalizer=f=180:width_type=o:width=1.2:g=1.8,"
            "equalizer=f=2600:width_type=o:width=1.3:g=2.0,"
            "equalizer=f=6800:width_type=o:width=1.0:g=-1.5,"
            "acompressor=threshold=-16dB:ratio=2.0:attack=12:release=140:makeup=1.8",
            "-ar", str(SR), "-ac", "1", str(v_eq_p),
        ]
    )
    voice_clean, _ = sf.read(str(v_eq_p), dtype="float32")
    if voice_clean.ndim > 1:
        voice_clean = voice_clean.mean(axis=1)
    voice_clean = voice_clean.astype(np.float32)

    total_samples = len(voice_clean)
    total_dur = total_samples / float(SR)

    bgm = _synth_scifi_bgm(total_samples, sr=SR)
    bgm_ducked = _sidechain_duck(bgm, voice_clean, sr=SR, duck_db=-9.5)

    # Subtle organic transition whooshes / warm booms (low volume so voice always stays #1)
    sfx_bus = np.zeros((total_samples, 2), dtype=np.float32)
    for idx_s, (br, b) in enumerate(zip(beat_ranges, beats)):
        if idx_s not in (0, 3, 6, len(beats) - 2):
            continue  # Only accentuate key story beats — never clutter every sentence with beeps!
        kind = str(b.get("sfx") or "whoosh")
        clip = _synth_sfx(kind, sr=SR)
        pos = int(float(br[0]) * SR)
        end = min(total_samples, pos + len(clip))
        if end > pos:
            seg = clip[: end - pos]
            sfx_bus[pos:end, 0] += seg * 0.30
            sfx_bus[pos:end, 1] += seg * 0.30

    voice_stereo = np.stack([voice_clean, voice_clean], axis=1) * 0.94
    mix = voice_stereo + bgm_ducked + sfx_bus
    mix_peak = float(np.max(np.abs(mix)) + 1e-9)
    if mix_peak > 0.92:
        mix = mix / mix_peak * 0.90

    raw_mix_p = work_dir / "_mix_raw.wav"
    mastered_p = work_dir / "audio_master.wav"
    sf.write(str(raw_mix_p), mix.astype(np.float32), SR)
    _two_pass_loudnorm(raw_mix_p, mastered_p)

    if beat_ranges:
        beat_ranges[-1][1] = round(total_dur, 3)

    return AudioBuildResult(
        mastered_wav=mastered_p,
        voice_only_wav=v_eq_p,
        duration_sec=round(total_dur, 3),
        beat_ranges=beat_ranges,
        word_captions=word_captions,
        voice_engine=used_engine,
    )

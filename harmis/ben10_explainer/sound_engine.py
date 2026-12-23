"""3-Layer Broadcast Sound Engine for 100% Human-Grade Cinema & Cartoon Explainers.

Voice Priority Chain (Zero Robotic AI Announcer Sound!):
  1. Gemini 2.5 Flash Native Audio Studio Take (GEMINI_API_KEY) — single unscripted warm
     Indian Hinglish storyteller take with natural breaths & zero TTS stiffness.
  2. Cartesia Sonic-3 (CARTESIA_API_KEY + CARTESIA_VOICE_ID) — studio Hindi voice.
  3. Expressive edge-tts (hi-IN-MadhurNeural with dynamic beat prosody) — clean fallback.

Mix & Mastering:
  - Layer 2: Original royalty-free 48kHz stereo cinema tension underscore with voice sidechain ducking (-10dB).
  - Layer 3: Beat-synced cinema/sci-fi SFX cues.
  - 2-pass FFmpeg EBU R128 loudnorm targeting -14.0 LUFS, <= -1.5 dBTP, 0 dead air > 350ms.
"""
from __future__ import annotations

import asyncio
import base64
import json
import math
import os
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

PROSODY_CYCLE = [
    ("+22%", "+3Hz"),   # 0: Hook — punchy, urgent
    ("+18%", "-2Hz"),   # 1: Twist — lower, serious
    ("+20%", "+1Hz"),   # 2: Setup — conversational
    ("+19%", "-3Hz"),   # 3: Reveal — dramatic drop
    ("+21%", "+2Hz"),   # 4: Mechanism — energetic
    ("+19%", "+0Hz"),   # 5: Escalation
    ("+18%", "-2Hz"),   # 6: Tension build
    ("+23%", "+4Hz"),   # 7: Climax action
    ("+20%", "-1Hz"),   # 8: Contrast payoff
    ("+21%", "+3Hz"),   # 9: Resolution
    ("+24%", "+2Hz"),   # 10: Seamless loop bridge
]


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
    thresh_db: float = -40.0,
    keep_lead_s: float = 0.025,
    keep_tail_s: float = 0.035,
    max_internal_gap_s: float = 0.16,
    target_internal_gap_s: float = 0.065,
) -> tuple[np.ndarray, list[dict[str, Any]]]:
    """Removes excess edge silence and compresses internal pauses >160ms while remapping WordBoundary events."""
    if len(samples) == 0:
        return samples, events

    hop = int(0.015 * sr)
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

    fade = min(int(0.012 * sr), 320)
    chunks: list[np.ndarray] = []
    for idx, (a, b) in enumerate(keep_ranges):
        if b <= a:
            continue
        c = samples[a:b].copy()
        if idx > 0 and len(c) > fade:
            c[:fade] *= np.linspace(0.0, 1.0, fade, dtype=np.float32)
        if idx < len(keep_ranges) - 1 and len(c) > fade:
            c[-fade:] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)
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


def _distribute_beats_over_duration(
    beats: list[dict[str, Any]],
    total_dur: float,
) -> tuple[list[list[float]], list[dict[str, Any]]]:
    """Allocates proportional beat ranges and word-level caption timestamps across a single studio take."""
    weights = [max(6.0, float(len(b["voice"].replace(" ", ""))) + 2.5) for b in beats]
    tw = sum(weights)
    acc = 0.0
    beat_ranges: list[list[float]] = []
    word_captions: list[dict[str, Any]] = []
    for b, wt in zip(beats, weights):
        s0 = total_dur * (acc / tw)
        acc += wt
        s1 = total_dur * (acc / tw)
        beat_ranges.append([round(s0, 3), round(s1, 3)])
        word_captions.extend(_align_roman_words_to_events(b["voice"], [], s0, max(0.2, s1 - s0)))
    return beat_ranges, word_captions


def _try_gemini_studio_voice(
    beats: list[dict[str, Any]],
    work_dir: Path,
) -> tuple[np.ndarray, list[list[float]], list[dict[str, Any]], str] | None:
    """Single-call human studio Hinglish voiceover via Gemini Native Audio TTS (zero robotic sound)."""
    key = (os.getenv("GEMINI_API_KEY") or "").strip()
    if not key:
        return None

    script_lines = "\n".join(b["voice"].strip() for b in beats)
    exp_dur = max(6.0, len(script_lines) / 14.5)
    voice_name = (os.getenv("GEMINI_TTS_VOICE") or "Fenrir").strip()
    prompt = (
        "Speak the following Hinglish movie/story breakdown naturally into a warm studio condenser mic "
        "in ONE energetic, real-human take like a top Indian YouTube storyteller.\n"
        "Vary pace organically: sharp punch on line 1, intrigue on secrets, natural downward pitch "
        "on statements. Authentic urban Indian Hinglish pronunciation, zero robotic cadence, zero newsreader stiffness. "
        "Speak verbatim:\n\n"
        f"{script_lines}"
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

            # Tighten pace to crisp viral Shorts tempo (1.12x) and resample cleanly to 48kHz
            fast_48k = work_dir / "_gemini_fast_48k.wav"
            _run_ffmpeg(
                [
                    "ffmpeg", "-y", "-v", "error", "-i", str(raw_24k),
                    "-af", "atempo=1.12",
                    "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le", str(fast_48k),
                ]
            )
            arr, _ = sf.read(str(fast_48k), dtype="float32")
            if arr.ndim > 1:
                arr = arr.mean(axis=1)
            trimmed, _ = _trim_silence(arr.astype(np.float32), [], sr=SR, max_internal_gap_s=0.18, target_internal_gap_s=0.07)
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
    """Human-grade Hindi studio voiceover via Cartesia Sonic-3 when CARTESIA_API_KEY is configured."""
    key = (os.getenv("CARTESIA_API_KEY") or "").strip()
    if not key:
        return None
    vid = (os.getenv("CARTESIA_VOICE_ID") or "910fb75e-1d20-4840-ac63-ac6b26a71bdc").strip()
    text = " ".join(b["voice"].strip() for b in beats)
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
        fast_48k = work_dir / "_cartesia_48k.wav"
        raw_p.write_bytes(r.content)
        _run_ffmpeg(
            [
                "ffmpeg", "-y", "-v", "error", "-i", str(raw_p),
                "-af", "atempo=1.08",
                "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le", str(fast_48k),
            ]
        )
        arr, _ = sf.read(str(fast_48k), dtype="float32")
        if arr.ndim > 1:
            arr = arr.mean(axis=1)
        trimmed, _ = _trim_silence(arr.astype(np.float32), [], sr=SR, max_internal_gap_s=0.18, target_internal_gap_s=0.07)
        dur_s = len(trimmed) / float(SR)
        beat_ranges, word_captions = _distribute_beats_over_duration(beats, dur_s)
        return trimmed, beat_ranges, word_captions, f"cartesia_studio:{vid[:8]}"
    except Exception as exc:
        print(f"[voice] cartesia skipped -> {str(exc)[:110]}", flush=True)
        return None


async def _synth_edge_beat(
    text: str,
    voice: str,
    out_mp3: Path,
    rate: str,
    pitch: str,
) -> list[dict[str, Any]]:
    comm = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch, boundary="WordBoundary")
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


def _align_roman_words_to_events(
    roman_text: str,
    raw_events: list[dict[str, Any]],
    beat_start: float,
    beat_dur: float,
) -> list[dict[str, Any]]:
    """Maps readable Hinglish Roman display words onto exact beat word timing for clean on-screen captions."""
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


def _synth_sfx(kind: str, sr: int = SR) -> np.ndarray:
    """Synthesizes clean original cinema/sci-fi SFX (mono float32)."""
    rng = np.random.default_rng(abs(hash(kind)) % (2**31 - 1))

    if kind == "omnitrix_charge":
        dur = 0.36
        t = np.linspace(0, dur, int(sr * dur), endpoint=False, dtype=np.float32)
        f1 = np.linspace(420.0, 1280.0, len(t), dtype=np.float32)
        f2 = f1 * 1.5
        ph1 = 2.0 * np.pi * np.cumsum(f1) / sr
        ph2 = 2.0 * np.pi * np.cumsum(f2) / sr
        click = np.exp(-t * 95.0) * np.sin(2 * np.pi * 2100.0 * t)
        env = np.sin(np.pi * (t / dur)) ** 0.7
        sig = (0.45 * np.sin(ph1) + 0.25 * np.sin(ph2)) * env + 0.45 * click
        return (sig * 0.42).astype(np.float32)

    if kind == "impact_boom":
        dur = 0.42
        t = np.linspace(0, dur, int(sr * dur), endpoint=False, dtype=np.float32)
        freq = 115.0 * np.exp(-t * 6.5) + 38.0
        ph = 2.0 * np.pi * np.cumsum(freq) / sr
        sub = np.sin(ph) * np.exp(-t * 7.5)
        punch = rng.standard_normal(len(t)).astype(np.float32) * np.exp(-t * 48.0)
        b, a = butter(2, 950.0 / (0.5 * sr), btype="low")
        punch = filtfilt(b, a, punch).astype(np.float32)
        return ((0.75 * sub + 0.35 * punch) * 0.55).astype(np.float32)

    if kind == "glitch_hit":
        dur = 0.20
        t = np.linspace(0, dur, int(sr * dur), endpoint=False, dtype=np.float32)
        carrier = np.sign(np.sin(2 * np.pi * 190.0 * t + 4.0 * np.sin(2 * np.pi * 47.0 * t)))
        noise = rng.standard_normal(len(t)).astype(np.float32) * 0.35
        gate = ((np.floor(t * 55.0) % 2) > 0).astype(np.float32)
        env = np.exp(-t * 11.0)
        sig = (0.55 * carrier + noise) * (0.4 + 0.6 * gate) * env
        b, a = butter(2, [350.0 / (0.5 * sr), 4200.0 / (0.5 * sr)], btype="band")
        sig = filtfilt(b, a, sig).astype(np.float32)
        return (sig * 0.36).astype(np.float32)

    if kind == "dna_scan":
        dur = 0.34
        t = np.linspace(0, dur, int(sr * dur), endpoint=False, dtype=np.float32)
        f = 580.0 + 950.0 * (0.5 - 0.5 * np.cos(2 * np.pi * t / dur))
        ph = 2.0 * np.pi * np.cumsum(f) / sr
        env = np.sin(np.pi * (t / dur)) ** 0.8
        sig = (0.55 * np.sin(ph) + 0.22 * np.sin(2.0 * ph)) * env
        return (sig * 0.34).astype(np.float32)

    if kind == "alarm":
        dur = 0.38
        t = np.linspace(0, dur, int(sr * dur), endpoint=False, dtype=np.float32)
        pulse = (0.5 + 0.5 * np.sin(2 * np.pi * 6.5 * t))
        sig = (np.sin(2 * np.pi * 520.0 * t) * 0.55 + np.sin(2 * np.pi * 780.0 * t) * 0.35) * pulse
        env = np.sin(np.pi * (t / dur)) ** 0.6
        return (sig * env * 0.30).astype(np.float32)

    if kind == "solar_flare":
        dur = 0.48
        t = np.linspace(0, dur, int(sr * dur), endpoint=False, dtype=np.float32)
        env = np.sin(np.pi * (t / dur)) ** 0.85
        chord = (
            0.40 * np.sin(2 * np.pi * 440.0 * t)
            + 0.30 * np.sin(2 * np.pi * 659.25 * t)
            + 0.25 * np.sin(2 * np.pi * 880.0 * t)
            + 0.15 * np.sin(2 * np.pi * 1318.5 * t)
        )
        shimmer = 0.8 + 0.2 * np.sin(2 * np.pi * 9.0 * t)
        return (chord * shimmer * env * 0.34).astype(np.float32)

    dur = 0.24
    t = np.linspace(0, dur, int(sr * dur), endpoint=False, dtype=np.float32)
    noise = rng.standard_normal(len(t)).astype(np.float32)
    b, a = butter(2, [280.0 / (0.5 * sr), 2200.0 / (0.5 * sr)], btype="band")
    w = filtfilt(b, a, noise).astype(np.float32)
    env = np.sin(np.pi * (t / dur)) ** 1.2
    return (w * env * 0.38).astype(np.float32)


def _synth_scifi_bgm(total_samples: int, sr: int = SR) -> np.ndarray:
    """Generates a stereo 48kHz dark cinema tension underscore (100% original royalty-free)."""
    t = np.arange(total_samples, dtype=np.float32) / float(sr)
    bpm = 124.0
    beat_sec = 60.0 / bpm
    step_sec = beat_sec / 2.0

    roots = [55.0, 43.65, 49.0, 41.20]
    bar_idx = (t / (beat_sec * 4.0)).astype(np.int32) % len(roots)
    root_freq = np.array([roots[i] for i in bar_idx], dtype=np.float32)

    ph_bass = 2.0 * np.pi * np.cumsum(root_freq) / sr
    pulse_env = 0.45 + 0.55 * np.exp(-((t % step_sec) / (step_sec * 0.45)))
    sub_bass = (0.65 * np.sin(ph_bass) + 0.25 * np.sin(2.0 * ph_bass)) * pulse_env

    ph_pad_l = 2.0 * np.pi * np.cumsum(root_freq * 3.0) / sr
    ph_pad_r = 2.0 * np.pi * np.cumsum(root_freq * 2.378) / sr
    pad_l = 0.22 * np.sin(ph_pad_l) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.25 * t))
    pad_r = 0.22 * np.sin(ph_pad_r) * (0.7 + 0.3 * np.cos(2 * np.pi * 0.22 * t))

    arp_notes = [220.0, 261.63, 329.63, 293.66]
    step_idx = (t / step_sec).astype(np.int32) % len(arp_notes)
    arp_f = np.array([arp_notes[i] for i in step_idx], dtype=np.float32)
    arp_env = np.exp(-((t % step_sec) / 0.085))
    arp = 0.14 * np.sin(2.0 * np.pi * np.cumsum(arp_f) / sr) * arp_env

    left = (sub_bass + pad_l + arp * 0.9).astype(np.float32)
    right = (sub_bass + pad_r + arp * 1.1).astype(np.float32)

    b_hp, a_hp = butter(2, 62.0 / (0.5 * sr), btype="high")
    b_lp, a_lp = butter(2, 1850.0 / (0.5 * sr), btype="low")
    left = filtfilt(b_lp, a_lp, filtfilt(b_hp, a_hp, left)).astype(np.float32)
    right = filtfilt(b_lp, a_lp, filtfilt(b_hp, a_hp, right)).astype(np.float32)

    fade = min(int(0.015 * sr), total_samples // 10)
    if fade > 0:
        ramp = np.linspace(0.0, 1.0, fade, dtype=np.float32)
        left[:fade] *= ramp
        right[:fade] *= ramp
        left[-fade:] *= ramp[::-1]
        right[-fade:] *= ramp[::-1]

    stereo = np.stack([left, right], axis=1)
    peak = float(np.max(np.abs(stereo)) + 1e-9)
    return (stereo / peak * 0.17).astype(np.float32)


def _sidechain_duck(bgm_stereo: np.ndarray, voice_mono: np.ndarray, sr: int = SR, duck_db: float = -10.5) -> np.ndarray:
    """Ducks BGM cleanly underneath speech using smoothed RMS envelope follower."""
    hop = int(0.020 * sr)
    n_blocks = max(1, int(math.ceil(len(voice_mono) / float(hop))))
    env = np.zeros(n_blocks, dtype=np.float32)
    for i in range(n_blocks):
        seg = voice_mono[i * hop : min(len(voice_mono), (i + 1) * hop)]
        env[i] = float(np.sqrt(np.mean(seg * seg) + 1e-12))

    smooth = np.zeros_like(env)
    cur = 0.0
    for i, val in enumerate(env):
        alpha = 0.55 if val > cur else 0.14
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
    """Builds complete 3-layer broadcast audio using human-first voice routing (Gemini -> Cartesia -> Edge)."""
    work_dir.mkdir(parents=True, exist_ok=True)
    beats = episode["beats"]

    voice_mono: np.ndarray | None = None
    beat_ranges: list[list[float]] = []
    word_captions: list[dict[str, Any]] = []
    used_engine = ""

    # Tier 1: Gemini 2.5 Flash Native Audio Studio Take (100% natural human Hinglish storyteller)
    studio = _try_gemini_studio_voice(beats, work_dir)
    if studio is None:
        # Tier 2: Cartesia Sonic-3 Studio Hindi Voice
        studio = _try_cartesia_studio_voice(beats, work_dir)

    if studio is not None:
        voice_mono, beat_ranges, word_captions, used_engine = studio
    else:
        # Tier 3: Expressive dynamic-prosody Edge neural fallback
        gap_samples = int(0.065 * SR)
        beat_wavs: list[np.ndarray] = []
        cursor_sec = 0.0

        async def _run_all_beats():
            out_list = []
            for idx, b in enumerate(beats):
                rate, pitch = PROSODY_CYCLE[idx % len(PROSODY_CYCLE)]
                spoken = (b.get("spoken") or b["voice"]).strip()
                mp3_p = work_dir / f"_beat_{idx:02d}.mp3"
                wav_p = work_dir / f"_beat_{idx:02d}.wav"
                ev = await _synth_edge_beat(spoken, voice_name, mp3_p, rate=rate, pitch=pitch)
                _run_ffmpeg(["ffmpeg", "-y", "-v", "error", "-i", str(mp3_p), "-ar", str(SR), "-ac", "1", str(wav_p)])
                arr, _ = sf.read(str(wav_p), dtype="float32")
                if arr.ndim > 1:
                    arr = arr.mean(axis=1)
                out_list.append((arr.astype(np.float32), ev))
            return out_list

        raw_beats = asyncio.run(_run_all_beats())
        for idx, ((arr, raw_ev), b) in enumerate(zip(raw_beats, beats)):
            trimmed, mapped_ev = _trim_silence(arr, raw_ev, sr=SR)
            dur_s = len(trimmed) / float(SR)
            b_start = cursor_sec
            b_end = b_start + dur_s
            beat_wavs.append(trimmed)
            beat_ranges.append([round(b_start, 3), round(b_end, 3)])
            word_captions.extend(_align_roman_words_to_events(b["voice"], mapped_ev, b_start, dur_s))
            cursor_sec = b_end
            if idx < len(beats) - 1:
                beat_wavs.append(np.zeros(gap_samples, dtype=np.float32))
                cursor_sec += gap_samples / float(SR)

        voice_mono = np.concatenate(beat_wavs).astype(np.float32)
        used_engine = f"edge_tts_prosody:{voice_name}"

    # Small 0.12s musical tail so loop connects seamlessly without abrupt audio cutoff
    voice_mono = np.concatenate([voice_mono, np.zeros(int(0.12 * SR), dtype=np.float32)]).astype(np.float32)

    v_raw_p = work_dir / "_voice_raw.wav"
    v_eq_p = work_dir / "voice_only.wav"
    sf.write(str(v_raw_p), voice_mono, SR)
    _run_ffmpeg(
        [
            "ffmpeg", "-y", "-v", "error", "-i", str(v_raw_p),
            "-af",
            "highpass=f=85,equalizer=f=220:width_type=o:width=1.0:g=1.5,"
            "equalizer=f=2900:width_type=o:width=1.2:g=2.6,"
            "acompressor=threshold=-16dB:ratio=2.2:attack=10:release=110:makeup=2.0",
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
    bgm_ducked = _sidechain_duck(bgm, voice_clean, sr=SR, duck_db=-10.0)

    sfx_bus = np.zeros((total_samples, 2), dtype=np.float32)
    for idx_s, (br, b) in enumerate(zip(beat_ranges, beats)):
        kind = str(b.get("sfx") or "whoosh")
        clip = _synth_sfx(kind, sr=SR)
        pos = int(float(br[0]) * SR)
        end = min(total_samples, pos + len(clip))
        if end > pos:
            seg = clip[: end - pos]
            pan_l = 0.92 if (idx_s % 2 == 0) else 0.78
            pan_r = 0.78 if (idx_s % 2 == 0) else 0.92
            sfx_bus[pos:end, 0] += seg * pan_l * 0.40
            sfx_bus[pos:end, 1] += seg * pan_r * 0.40

    voice_stereo = np.stack([voice_clean, voice_clean], axis=1) * 0.92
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

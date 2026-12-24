"""Skill 4: Expressive Multi-Voice Acting Engine (Zero Default Edge-TTS, Zero Mechanical Pitch Shift).

Uses the local Kokoro v1.0 Neural Acoustic Transformer (kokoro-v1.0.onnx) with 4 distinct,
age/gender-accurate native Hindi vocal casts + subtle organic acoustic acting layers:
  1. narrator : Deep, intimate, hushed late-night male storyteller (hm_omega, close-mic warmth + breath air).
  2. riya     : Trembling, breathy scared child/teen girl (hf_beta, natural youth vocal tract + organic fear quiver).
  3. maa_warm : Warm, calm reassuring Indian mother (hf_alpha, soft chest warmth).
  4. maa_cold : Eerie cold sub-whisper mother (hf_alpha slower + phase-locked aspirate whisper envelope, ZERO muddy echo).
  5. dadi     : Authentic frail, raspy elderly grandmother (hf_alpha+hf_beta blend, slower frail cadence + gentle age tremor,
                NEVER a male voice, NEVER mechanical asetrate pitch-shifting).
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro
from scipy.signal import butter, filtfilt

SR = 48000
KOKORO_DIR = Path("/home/antigravity/nkur0016/harmis-autonomous-core/assets/models/kokoro")


@dataclass
class LineAudioStem:
    shot_id: str
    speaker: str
    text: str
    samples_48k: np.ndarray
    start_sec: float
    end_sec: float
    pre_twist_silence: float


def _bandpass(sig: np.ndarray, low_hz: float, high_hz: float, sr: int = SR) -> np.ndarray:
    b, a = butter(2, [low_hz / (sr * 0.5), min(0.98, high_hz / (sr * 0.5))], btype="band")
    return filtfilt(b, a, sig).astype(np.float32)


def _lowpass(sig: np.ndarray, cutoff_hz: float, sr: int = SR) -> np.ndarray:
    b, a = butter(2, min(0.98, cutoff_hz / (sr * 0.5)), btype="low")
    return filtfilt(b, a, sig).astype(np.float32)


def _resample_to_48k(sig: np.ndarray, orig_sr: int) -> np.ndarray:
    if orig_sr == SR:
        return sig.astype(np.float32)
    n_out = int(round(len(sig) * SR / float(orig_sr)))
    x_old = np.linspace(0.0, 1.0, len(sig), endpoint=False)
    x_new = np.linspace(0.0, 1.0, n_out, endpoint=False)
    return np.interp(x_new, x_old, sig).astype(np.float32)


def _trim_stem_edges(sig: np.ndarray, sr: int = SR) -> np.ndarray:
    peak = float(np.max(np.abs(sig)) + 1e-9)
    idx = np.where(np.abs(sig) > peak * 0.014)[0]
    if len(idx) == 0:
        return sig
    s0 = max(0, int(idx[0]) - int(0.025 * sr))
    s1 = min(len(sig), int(idx[-1]) + int(0.055 * sr))
    out = sig[s0:s1].copy()
    # Smooth 15ms cosine edge fades so cuts never click
    fade = min(int(0.015 * sr), len(out) // 4)
    if fade > 4:
        w = 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, fade, dtype=np.float32))
        out[:fade] *= w
        out[-fade:] *= w[::-1]
    return out


def _apply_acting_acoustics(sig: np.ndarray, speaker: str, seed: int = 7) -> np.ndarray:
    """Applies subtle, realistic vocal-acting acoustics (zero mechanical pitch-shift, zero muddy echo)."""
    t = np.arange(len(sig), dtype=np.float32) / float(SR)
    rng = np.random.default_rng(seed)
    env = np.convolve(np.abs(sig), np.ones(600, dtype=np.float32) / 600.0, mode="same")

    if speaker == "narrator":
        # Intimate close-mic late-night storyteller: warm proximity chest body + hushed air
        warm_low = _lowpass(sig, 210.0) * 0.24
        hush_air = _bandpass(rng.standard_normal(len(sig)).astype(np.float32), 2800.0, 6800.0) * env * 0.055
        out = sig * 0.96 + warm_low + hush_air
    elif speaker == "riya":
        # Scared breathless teen girl: natural subtle fear quiver (5.8 Hz + 8.3 Hz organic micro-tremor) + breath air
        quiver = 1.0 + 0.065 * np.sin(2.0 * np.pi * 5.8 * t) + 0.035 * np.sin(2.0 * np.pi * 8.3 * t + 1.1)
        breath = _bandpass(rng.standard_normal(len(sig)).astype(np.float32), 3000.0, 7500.0) * env * 0.075
        out = sig * quiver + breath
    elif speaker == "maa_warm":
        # Calm, gentle motherly warmth
        warm = _lowpass(sig, 320.0) * 0.16
        out = _lowpass(sig, 9500.0) * 0.95 + warm
    elif speaker == "maa_cold":
        # Eerie cold whisper: phase-locked aspirate whisper air layer + subtle cold presence (NO delay echo!)
        whisper_noise = _bandpass(rng.standard_normal(len(sig)).astype(np.float32), 2200.0, 6400.0)
        aspirate = whisper_noise * (env ** 0.85) * 0.24
        high_whisper = _bandpass(sig, 1400.0, 5800.0) * 0.30
        out = sig * 0.84 + high_whisper + aspirate
    elif speaker == "dadi":
        # Frail, raspy elderly female grandmother: subtle elder vocal tremor + breath rasp (female tract intact!)
        elder_tremor = 1.0 + 0.085 * np.sin(2.0 * np.pi * 5.1 * t + 0.4) + 0.04 * np.sin(2.0 * np.pi * 11.3 * t)
        rasp = _bandpass(rng.standard_normal(len(sig)).astype(np.float32), 1600.0, 5200.0) * env * 0.11
        # Very subtle short stair-hall early reflection (28ms single reflection at -17dB, NOT muddy overlapping echo)
        d_samp = int(0.028 * SR)
        early_ref = np.zeros_like(sig)
        if len(sig) > d_samp:
            early_ref[d_samp:] = _lowpass(sig[:-d_samp], 3800.0) * 0.14
        out = sig * elder_tremor * 0.92 + rasp + early_ref
    else:
        out = sig

    peak = float(np.max(np.abs(out)) + 1e-9)
    return (out / peak * 0.88).astype(np.float32)


def synthesize_multi_voice_dialogue(
    beats: list[dict[str, Any]],
    out_dir: Path,
    pace_scale: float = 1.08,
) -> tuple[np.ndarray, list[LineAudioStem]]:
    """Synthesizes all dialogue beats with the 4-cast Kokoro v1.0 Hindi neural voices.

    Automatically tightens pacing if total runtime exceeds 51.5s so Shorts always land inside 42-52s.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    kokoro = Kokoro(str(KOKORO_DIR / "kokoro-v1.0.onnx"), str(KOKORO_DIR / "voices-v1.0.bin"))

    # 100% native Hindi style vectors -> crisp Devanagari retroflex/aspirated articulation
    voice_styles = {
        "narrator": 0.90 * kokoro.get_voice_style("hm_omega") + 0.10 * kokoro.get_voice_style("hm_psi"),
        "riya": kokoro.get_voice_style("hf_beta"),
        "maa_warm": kokoro.get_voice_style("hf_alpha"),
        "maa_cold": kokoro.get_voice_style("hf_alpha"),
        "dadi": 0.86 * kokoro.get_voice_style("hf_alpha") + 0.14 * kokoro.get_voice_style("hf_beta"),
    }
    base_speeds = {
        "narrator": 1.03,
        "riya": 1.12,
        "maa_warm": 1.04,
        "maa_cold": 0.96,
        "dadi": 0.98,
    }

    def _pass(scale: float) -> tuple[np.ndarray, list[LineAudioStem]]:
        stems: list[LineAudioStem] = []
        chunks: list[np.ndarray] = []
        cursor = 0.04  # Instant 40ms start — zero dead opening air!
        chunks.append(np.zeros(int(cursor * SR), dtype=np.float32))

        for idx, b in enumerate(beats):
            sp = b["speaker"]
            pre_sil = float(b.get("pre_twist_silence", 0.0))
            pause = pre_sil if pre_sil > 0 else float(b.get("pause_before", 0.08)) / scale
            if idx == 0:
                pause = 0.0
            if pause > 0:
                chunks.append(np.zeros(int(pause * SR), dtype=np.float32))
                cursor += pause

            spd = min(1.48, base_speeds.get(sp, 1.04) * scale)
            raw_24k, orig_sr = kokoro.create(b["text"], voice=voice_styles[sp], speed=spd, lang="hi")
            wav_48k = _resample_to_48k(np.asarray(raw_24k, dtype=np.float32), orig_sr)
            wav_48k = _trim_stem_edges(wav_48k, SR)
            acted = _apply_acting_acoustics(wav_48k, sp, seed=100 + idx)

            start_t = cursor
            dur_t = len(acted) / float(SR)
            end_t = start_t + dur_t
            stems.append(
                LineAudioStem(
                    shot_id=b["shot_id"],
                    speaker=sp,
                    text=b["text"],
                    samples_48k=acted,
                    start_sec=start_t,
                    end_sec=end_t,
                    pre_twist_silence=pre_sil,
                )
            )
            chunks.append(acted)
            cursor = end_t

        # Tiny 0.14s tail breath so final word flows straight into 0:00 seamless loop
        tail = 0.14
        chunks.append(np.zeros(int(tail * SR), dtype=np.float32))
        full_voice = np.concatenate(chunks).astype(np.float32)
        return full_voice, stems

    voice_track, stems = _pass(pace_scale)
    total_dur = len(voice_track) / float(SR)
    # Auto-tighten or auto-relax to land strictly inside 45.0 - 50.5s (dead center of 42-52s!)
    for _ in range(2):
        if 44.0 <= total_dur <= 51.0:
            break
        target_dur = 48.0
        pace_scale = max(0.90, min(1.46, pace_scale * (total_dur / target_dur)))
        voice_track, stems = _pass(pace_scale)
        total_dur = len(voice_track) / float(SR)

    for st in stems:
        sf.write(str(out_dir / f"stem_{st.shot_id}.wav"), st.samples_48k, SR)
    sf.write(str(out_dir / "voice_only.wav"), voice_track, SR)
    return voice_track, stems

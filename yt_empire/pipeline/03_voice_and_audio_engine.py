"""Stage 03: Human Voice + Real Sound Design + -14 LUFS Mastering (`03_voice_and_audio_engine.py`).

Rebuilt after the OAyApLx4-GU post-mortem (muddy voice, robotic fallbacks, numpy sine-wave "SFX"):
  - Voice: human-grade TTS only, via `harmis.voice_router.synthesize_human_voice` (Gemini TTS -> Cartesia ...).
    One continuous take per Short and per long-form act, so the voice never switches mid-video.
    If every human provider fails we raise NO_HUMAN_VOICE instead of shipping a robotic voice.
  - SFX: real recorded Mixkit/studio one-shots from `studio/public/audio` (no synthesized tones), placed sparingly.
  - Music: one licensed Mixkit bed per niche, side-chain ducked under the voice.
  - Master: true 2-pass loudnorm to -14 LUFS / -1.5 dBTP.
  - No time-stretching to hit a target length and no silence padding (natural pacing only).
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

from .common import HARMIS_ROOT, ffprobe_duration, load_channels_config, run_cmd

AUDIO_LIB = HARMIS_ROOT / "studio" / "public" / "audio"

# Real recorded one-shots (Mixkit / studio library). First existing file wins.
SFX_FILES: dict[str, list[str]] = {
    "bass_hit": ["impact_deep.mp3", "pro_impact_cine.mp3", "bass_hit.mp3"],
    "whoosh": ["pro_air_whoosh.mp3", "whoosh_fast.mp3", "whoosh_deep.mp3"],
    "ui_click": ["pro_ui_pop.mp3", "pro_switch_tap.mp3", "click.mp3"],
    "riser": ["cinema_riser.wav", "pro_shimmer.mp3"],
    "pulse_ping": ["cinema_ping.wav", "pro_chime.mp3"],
}

NICHE_BGM: dict[str, list[str]] = {
    "ch01_visual_curiosity": ["paint_sfx/bgm_curious.mp3", "bgm_dream_837.mp3"],
    "ch02_dark_docs": ["paint_sfx/bgm_mystery.mp3", "cinema_tension_bed.wav"],
    "ch03_fast_tech_ai": ["bgm_techhouse_130.mp3", "bgm_tonight.mp3"],
    "ch04_money_economics": ["bgm_walking_963.mp3", "bgm_acoustic_724.mp3"],
    "ch05_animated_explainers": ["bgm_serene_443.mp3", "paint_sfx/bgm_ambient.mp3"],
}


def _first_existing(names: list[str]) -> Path | None:
    for n in names:
        p = AUDIO_LIB / n
        if p.exists() and p.stat().st_size > 1000:
            return p
    return None


def _voice_router():
    if str(HARMIS_ROOT) not in sys.path:
        sys.path.insert(0, str(HARMIS_ROOT))
    from harmis import voice_router  # noqa: WPS433

    return voice_router


def _synthesize_block(lines: list[str], work: Path, gemini_voice: str) -> tuple[Path, list[list[float]], str]:
    """One continuous human take for a block of lines. Returns (mastered_wav, per-line [start,end], provider)."""
    vr = _voice_router()
    prev = os.environ.get("GEMINI_TTS_VOICE")
    os.environ["GEMINI_TTS_VOICE"] = gemini_voice
    try:
        beats = [{"voice": ln} for ln in lines]
        wav, ranges, used = vr.synthesize_human_voice(beats, work, lang="en", preferred="gemini")
    finally:
        if prev is None:
            os.environ.pop("GEMINI_TTS_VOICE", None)
        else:
            os.environ["GEMINI_TTS_VOICE"] = prev
    if str(used).startswith(("gtts", "viral-neural")):
        raise RuntimeError(f"NO_HUMAN_VOICE: router returned robotic provider {used}")
    return Path(wav), [[float(a), float(b)] for a, b in ranges], str(used)


def _build_sfx_track(out_wav: Path, total_dur: float, cues: list[tuple[float, str]]) -> Path:
    """Place real one-shots at cue times with adelay; quiet (-16 dB) so they accent cuts, never mask speech."""
    inputs: list[str] = []
    chains: list[str] = []
    n = 0
    for ts, kind in cues:
        f = _first_existing(SFX_FILES.get(kind, []))
        if not f or ts >= total_dur - 0.3:
            continue
        inputs += ["-i", str(f)]
        ms = int(max(0.0, ts) * 1000)
        chains.append(f"[{n + 1}:a]aformat=sample_rates=48000:channel_layouts=stereo,volume=0.16,adelay={ms}|{ms}[s{n}]")
        n += 1
    base = ["-f", "lavfi", "-t", f"{total_dur:.3f}", "-i", "anullsrc=r=48000:cl=stereo"]
    if n == 0:
        run_cmd(["ffmpeg", "-y", "-v", "error", *base, "-c:a", "pcm_s16le", str(out_wav)])
        return out_wav
    mix_in = "[0:a]" + "".join(f"[s{i}]" for i in range(n))
    fc = ";".join(chains) + f";{mix_in}amix=inputs={n + 1}:duration=first:normalize=0[out]"
    run_cmd(["ffmpeg", "-y", "-v", "error", *base, *inputs, "-filter_complex", fc, "-map", "[out]", "-c:a", "pcm_s16le", str(out_wav)])
    return out_wav


def _mix_and_master(voice_wav: Path, sfx_wav: Path, bgm: Path | None, out_m4a: Path, total_dur: float, fade_loop: bool) -> dict[str, float]:
    """Voice (already clarity-EQ'd) + ducked music + sparse SFX -> 2-pass loudnorm -14 LUFS / -1.5 dBTP."""
    premix = out_m4a.with_suffix(".premix.wav")
    if bgm is not None:
        fc = (
            f"[0:a]aformat=sample_rates=48000:channel_layouts=stereo,apad=whole_dur={total_dur:.3f},atrim=0:{total_dur:.3f},asplit=2[vo][vokey];"
            f"[2:a]aformat=sample_rates=48000:channel_layouts=stereo,atrim=0:{total_dur:.3f},highpass=f=60,"
            f"equalizer=f=2800:t=q:w=1.4:g=-5,volume=0.20[bgm0];"
            f"[bgm0][vokey]sidechaincompress=threshold=0.03:ratio=6:attack=15:release=250[bgm];"
            f"[1:a]aformat=sample_rates=48000:channel_layouts=stereo,atrim=0:{total_dur:.3f}[sfx];"
            f"[vo][bgm][sfx]amix=inputs=3:duration=first:normalize=0[mix]"
        )
        ins = ["-i", str(voice_wav), "-i", str(sfx_wav), "-stream_loop", "-1", "-i", str(bgm)]
    else:
        fc = (
            f"[0:a]aformat=sample_rates=48000:channel_layouts=stereo,apad=whole_dur={total_dur:.3f},atrim=0:{total_dur:.3f}[vo];"
            f"[1:a]aformat=sample_rates=48000:channel_layouts=stereo,atrim=0:{total_dur:.3f}[sfx];"
            f"[vo][sfx]amix=inputs=2:duration=first:normalize=0[mix]"
        )
        ins = ["-i", str(voice_wav), "-i", str(sfx_wav)]
    run_cmd(["ffmpeg", "-y", "-v", "error", *ins, "-filter_complex", fc, "-map", "[mix]", "-t", f"{total_dur:.3f}",
             "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(premix)])

    p1 = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", str(premix), "-af", "loudnorm=I=-14:TP=-1.5:LRA=7:print_format=json", "-f", "null", "-"],
        capture_output=True, text=True,
    )
    m = re.search(r"\{\s*\"input_i\"[\s\S]*?\}", p1.stderr)
    ln = "loudnorm=I=-14:TP=-1.5:LRA=7"
    if m:
        st = json.loads(m.group(0))
        ln += (f":measured_I={st['input_i']}:measured_TP={st['input_tp']}:measured_LRA={st['input_lra']}"
               f":measured_thresh={st['input_thresh']}:offset={st['target_offset']}:linear=true")
    fades = f",afade=t=in:st=0:d=0.02,afade=t=out:st={max(0.1, total_dur - 0.04):.3f}:d=0.04" if fade_loop else ""
    run_cmd(["ffmpeg", "-y", "-v", "error", "-i", str(premix), "-af", ln + fades,
             "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", str(out_m4a)])
    premix.unlink(missing_ok=True)
    return {"duration_sec": round(ffprobe_duration(out_m4a), 2)}


def build_short_and_long_audio(channel_id: str, storyboard: dict[str, Any], run_dir: Path) -> dict[str, Any]:
    ch_cfg = load_channels_config()["channels"][channel_id]
    g_voice = ch_cfg["voice_spec"].get("gemini_voice") or "Puck"
    bgm = _first_existing(NICHE_BGM.get(channel_id, []))

    # ==================== SHORT: one continuous take ====================
    s_dir = run_dir / "audio_short"
    s_dir.mkdir(parents=True, exist_ok=True)
    short_scenes = storyboard["short"]["scenes"]
    s_voice, s_ranges, s_used = _synthesize_block([s["narration_line"] for s in short_scenes], s_dir, g_voice)
    s_total = ffprobe_duration(s_voice)
    s_cues: list[tuple[float, str]] = []
    for i, (sc, rg) in enumerate(zip(short_scenes, s_ranges)):
        st = 0.0 if i == 0 else round(rg[0], 3)
        en = round(s_total if i == len(short_scenes) - 1 else s_ranges[i + 1][0], 3)
        sc["start_sec"], sc["end_sec"] = st, max(st + 0.4, en)
        if i % 2 == 0:  # accent every other cut only
            s_cues.append((st, sc.get("sfx_cue", "whoosh")))
    s_sfx = _build_sfx_track(s_dir / "sfx_track.wav", s_total, s_cues)
    s_master = run_dir / "short_audio_master.m4a"
    s_info = _mix_and_master(s_voice, s_sfx, bgm, s_master, s_total, fade_loop=True)

    # ==================== LONG: one continuous take per act ====================
    l_dir = run_dir / "audio_long"
    l_dir.mkdir(parents=True, exist_ok=True)
    long_scenes = storyboard["long"]["scenes"]
    acts: dict[int, list[dict[str, Any]]] = {}
    for sc in long_scenes:
        acts.setdefault(int(sc["act_index"]), []).append(sc)

    act_wavs: list[Path] = []
    cursor = 0.0
    l_cues: list[tuple[float, str]] = []
    used_providers: set[str] = set()
    for a_idx in sorted(acts):
        scenes = acts[a_idx]
        a_dir = l_dir / f"act_{a_idx:02d}"
        a_wav, a_ranges, a_used = _synthesize_block([s["narration_line"] for s in scenes], a_dir, g_voice)
        used_providers.add(a_used)
        a_dur = ffprobe_duration(a_wav)
        gap = 0.8 if any(s.get("is_midroll_break") for s in scenes) else 0.35
        for j, (sc, rg) in enumerate(zip(scenes, a_ranges)):
            st = cursor + (0.0 if j == 0 else rg[0])
            en = cursor + (a_dur + gap if j == len(scenes) - 1 else a_ranges[j + 1][0])
            sc["start_sec"], sc["end_sec"] = round(st, 3), round(max(st + 1.0, en), 3)
            if j == 0:
                l_cues.append((st, "riser" if a_idx > 1 else "bass_hit"))
            elif j % 3 == 0:
                l_cues.append((st, "whoosh"))
        padded = a_dir / "act_padded.wav"
        run_cmd(["ffmpeg", "-y", "-v", "error", "-i", str(a_wav), "-af", f"apad=pad_dur={gap:.2f}", "-ar", "48000", "-ac", "2", str(padded)])
        act_wavs.append(padded)
        cursor += a_dur + gap

    if len(used_providers) > 1:
        print(f"[03_audio] WARNING: long-form acts used different voices: {sorted(used_providers)}", flush=True)
    l_concat = l_dir / "concat.txt"
    l_concat.write_text("".join(f"file '{p.resolve().as_posix()}'\n" for p in act_wavs), encoding="utf-8")
    l_voice = l_dir / "long_voice.wav"
    run_cmd(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(l_concat), "-c:a", "pcm_s16le", str(l_voice)])
    l_total = ffprobe_duration(l_voice)
    l_sfx = _build_sfx_track(l_dir / "sfx_track.wav", l_total, l_cues)
    l_master = run_dir / "long_audio_master.m4a"
    l_info = _mix_and_master(l_voice, l_sfx, bgm, l_master, l_total, fade_loop=False)

    (run_dir / "02_storyboard.json").write_text(json.dumps(storyboard, indent=2), encoding="utf-8")
    audio_meta = {
        "short_voice_wav": str(s_voice),
        "short_master_m4a": str(s_master),
        "short_duration_sec": s_info["duration_sec"],
        "short_voice_provider": s_used,
        "long_voice_wav": str(l_voice),
        "long_master_m4a": str(l_master),
        "long_duration_sec": l_info["duration_sec"],
        "long_voice_providers": sorted(used_providers),
        "bgm_file": str(bgm) if bgm else None,
        "sfx_source": "recorded one-shots from studio/public/audio (no synthesized tones)",
    }
    (run_dir / "03_audio_manifest.json").write_text(json.dumps(audio_meta, indent=2), encoding="utf-8")
    return audio_meta

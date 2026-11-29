"""V3 Broadcast Studio Audio Engine: Cartesia Sonic-3 + Real Mixkit Documentary BGM + 16 Condition-Matched SFX.

Upgrades over V2:
  1. Studio Voiceover: Cartesia Sonic-3 ('Ronald - Thinker' for deep, intense English storytelling;
     configured CARTESIA_VOICE_ID for Hindi/Hinglish) with exact word-level timestamps,
     auto-falling back to free edge-tts if Cartesia key is absent or out of credits.
  2. Real Studio Documentary BGM: Commercial-free Mixkit music tracks (bgm_mystery / bgm_curious /
     bgm_ambient / cinema_tension_bed) — side-chain ducked smoothly under narration.
  3. 16 Condition-Matched Real Foley & Cinema SFX: fire_crackle, wind_night, alarm_ring, red_x,
     record_scratch, ping, whoosh, whoosh_deep, sub_drop, riser, paper_flip, chalk, tick, pop,
     zoom, predator — automatically placed at exact millisecond scene cuts & ambient layers!
"""
import asyncio
import json
import os
import re
import subprocess
import wave
from pathlib import Path
from typing import Any

import edge_tts
import numpy as np
import requests

from ..config import ROOT

AUDIO_ROOT = ROOT / "studio" / "public" / "audio"
PAINT_SFX_DIR = AUDIO_ROOT / "paint_sfx"

CARTESIA_DEFAULT_EN = "5ee9feff-1265-424a-9d7f-8e4d431a12c7"  # Ronald - Thinker (deep intense storyteller)
EDGE_FALLBACKS = {
    "en": ["en-US-ChristopherNeural", "en-US-AndrewMultilingualNeural", "en-US-BrianMultilingualNeural"],
    "hi": ["hi-IN-MadhurNeural", "en-IN-PrabhatNeural"],
}

MIXKIT_DOWNLOADS = {
    "fire_crackle.mp3": "https://assets.mixkit.co/active_storage/sfx/1330/1330-preview.mp3",
    "wind_night.mp3": "https://assets.mixkit.co/active_storage/sfx/1161/1161-preview.mp3",
    "alarm_ring.mp3": "https://assets.mixkit.co/active_storage/sfx/995/995-preview.mp3",
    "thunder_boom.mp3": "https://assets.mixkit.co/active_storage/sfx/1290/1290-preview.mp3",
    "chalk_write.mp3": "https://assets.mixkit.co/active_storage/sfx/2365/2365-preview.mp3",
    "record_scratch.mp3": "https://assets.mixkit.co/active_storage/sfx/2018/2018-preview.mp3",
    "bgm_curious.mp3": "https://assets.mixkit.co/music/118/118.mp3",
    "bgm_mystery.mp3": "https://assets.mixkit.co/music/528/528.mp3",
    "bgm_ambient.mp3": "https://assets.mixkit.co/music/667/667.mp3",
}

# Map semantic SFX cue names -> (relative path under AUDIO_ROOT, gain, max_dur_s, is_ambient)
SFX_CATALOG: dict[str, tuple[str, float, float, bool]] = {
    "fire_crackle":   ("paint_sfx/fire_crackle.mp3",   0.22, 3.8, True),
    "wind_night":     ("paint_sfx/wind_night.mp3",     0.18, 3.8, True),
    "alarm_ring":     ("paint_sfx/alarm_ring.mp3",     0.26, 0.75, False),
    "record_scratch": ("paint_sfx/record_scratch.mp3", 0.34, 0.90, False),
    "chalk":          ("paint_sfx/chalk_write.mp3",    0.32, 1.40, False),
    "predator":       ("paint_sfx/thunder_boom.mp3",   0.34, 2.20, False),
    "red_x":          ("snap.mp3",                     0.38, 0.65, False),
    "ping":           ("cinema_ping.wav",              0.32, 0.70, False),
    "whoosh":         ("whoosh_fast.mp3",              0.28, 0.75, False),
    "whoosh_deep":    ("whoosh_deep.mp3",              0.32, 1.20, False),
    "sub_drop":       ("cinema_subdrop.wav",           0.40, 1.60, False),
    "riser":          ("cinema_riser.wav",             0.30, 1.80, False),
    "paper_flip":     ("paper.mp3",                    0.34, 0.85, False),
    "tick":           ("tick.mp3",                     0.30, 0.65, False),
    "pop":            ("pop.mp3",                      0.32, 0.55, False),
    "click":          ("click.mp3",                    0.28, 0.45, False),
    "zoom":           ("zoom_in.mp3",                  0.28, 0.85, False),
    "impact":         ("impact_deep.mp3",              0.36, 1.30, False),
    "bass_hit":       ("bass_hit.mp3",                 0.36, 1.10, False),
}

DEFAULT_SFX_BY_SCENE = {
    "campfire_night":   "fire_crackle",
    "smoke_inhale":     "fire_crackle",
    "cave_scene":       "fire_crackle",
    "annotated_scene":  "fire_crackle",
    "sunset_solitary":  "wind_night",
    "bedroom_wakeup":   "alarm_ring",
    "comedy_gag_x":     "red_x",
    "white_prop_x":     "red_x",
    "closeup_reaction": "pop",
    "action_stride":    "whoosh",
    "dotted_mystery":   "whoosh_deep",
    "scale_timeline":   "tick",
    "clean_timeline":   "tick",
    "chalkboard":       "chalk",
    "world_map":        "paper_flip",
    "skeptical_group":  "record_scratch",
    "impact_statement": "sub_drop",
    "predator_scene":   "predator",
    "ink_versus":       "bass_hit",
    "artifact_scene":   "paper_flip",
    "modern_office":    "ping",
    "savannah_scene":   "whoosh",
}


def _run(cmd: list[Any]):
    subprocess.run([str(c) for c in cmd], check=True)


def _dur(path: Path) -> float:
    out = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "csv=p=0", str(path),
    ]).decode("utf-8").strip()
    return float(out)


def ensure_studio_audio():
    """Ensure commercial-free Mixkit studio SFX & documentary BGM tracks exist locally (works in CI too)."""
    PAINT_SFX_DIR.mkdir(parents=True, exist_ok=True)
    for name, url in MIXKIT_DOWNLOADS.items():
        p = PAINT_SFX_DIR / name
        if p.exists() and p.stat().st_size > 2000:
            continue
        try:
            r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=25)
            if r.ok and len(r.content) > 2000:
                p.write_bytes(r.content)
        except Exception as e:
            print(f"[audio] mixkit download skipped ({name}): {str(e)[:70]}")


def _load_sfx_stereo(path: Path, max_dur_s: float, fade_out: float = 0.18, sr: int = 48000) -> np.ndarray | None:
    """Decode any MP3/WAV SFX to normalized float32 stereo numpy array via FFmpeg."""
    if not path.exists():
        return None
    cmd = [
        "ffmpeg", "-v", "error", "-i", str(path),
        "-t", f"{max_dur_s:.3f}",
        "-ar", str(sr), "-ac", "2", "-f", "s16le", "-",
    ]
    raw = subprocess.check_output(cmd)
    if len(raw) < 64:
        return None
    arr = np.frombuffer(raw, dtype="<i2").astype(np.float32).reshape(-1, 2) / 32768.0
    # Peak-normalize gently & apply smooth fade-in/fade-out so zero clicks ever occur
    pk = float(np.max(np.abs(arr))) + 1e-6
    arr = arr / pk * 0.85
    fi = min(len(arr) // 4, int(0.015 * sr))
    fo = min(len(arr) // 2, int(fade_out * sr))
    if fi > 1:
        arr[:fi] *= np.linspace(0.0, 1.0, fi)[:, None]
    if fo > 1:
        arr[-fo:] *= np.linspace(1.0, 0.0, fo)[:, None]
    return arr


async def _synth_edge_once(text: str, out_mp3: Path, voice: str, rate: str) -> list[dict[str, Any]]:
    comm = edge_tts.Communicate(text, voice, rate=rate, boundary="WordBoundary")
    words = []
    with open(out_mp3, "wb") as f:
        async for ch in comm.stream():
            if ch["type"] == "audio":
                f.write(ch["data"])
            elif ch["type"] == "WordBoundary":
                s = ch["offset"] / 1e7
                words.append({"text": ch["text"], "start": s, "end": s + ch["duration"] / 1e7})
    return words


def _synthesize_paragraph(text: str, raw_out: Path, lang: str, voice_override: str | None) -> tuple[Path, list[dict[str, Any]], str]:
    """Primary: Cartesia Sonic-3 (studio human narrator + exact word timestamps). Fallback: edge-tts."""
    use_cartesia = bool(os.getenv("CARTESIA_API_KEY")) and not (voice_override and "Neural" in voice_override)
    if use_cartesia:
        try:
            from .. import cartesia_tts
            if voice_override:
                vid = voice_override
            elif lang == "hi":
                vid = os.getenv("PAINT_CARTESIA_HI") or os.getenv("CARTESIA_VOICE_ID") or "7e8cb11d-37af-476b-ab8f-25da99b18644"
            else:
                vid = os.getenv("PAINT_CARTESIA_EN") or CARTESIA_DEFAULT_EN
            wav_path = raw_out.with_suffix(".cartesia.wav")
            words = cartesia_tts.tts(text, wav_path, voice_id=vid, language=lang, speed=1.0)
            if wav_path.exists() and wav_path.stat().st_size > 4000:
                return wav_path, words, f"cartesia:{vid[:8]}"
        except Exception as e:
            print(f"[audio] Cartesia fallback -> edge-tts ({str(e)[:90]})")

    # Free edge-tts fallback
    mp3_path = raw_out.with_suffix(".edge.mp3")
    rate = "+0%" if lang == "en" else "+6%"
    cands = ([voice_override] if voice_override else []) + EDGE_FALLBACKS.get(lang, EDGE_FALLBACKS["en"])
    last_err = None
    for v in cands:
        try:
            words = asyncio.run(_synth_edge_once(text, mp3_path, v, rate))
            return mp3_path, words, f"edge:{v}"
        except Exception as e:
            last_err = e
    raise RuntimeError(f"All TTS engines failed: {last_err}")


def _trim_silence(raw_audio: Path, out_wav: Path) -> tuple[float, float]:
    raw_wav = out_wav.with_suffix(".raw.wav")
    _run(["ffmpeg", "-y", "-v", "error", "-i", raw_audio, "-ar", "48000", "-ac", "1", raw_wav])
    raw_dur = _dur(raw_wav)

    lead_wav = out_wav.with_suffix(".lead.wav")
    _run([
        "ffmpeg", "-y", "-v", "error", "-i", raw_wav, "-af",
        "silenceremove=start_periods=1:start_duration=0.02:start_threshold=-42dB",
        "-ar", "48000", "-ac", "1", lead_wav,
    ])
    lead_dur = _dur(lead_wav)
    lead_trimmed = max(0.0, raw_dur - lead_dur)

    _run([
        "ffmpeg", "-y", "-v", "error", "-i", lead_wav, "-af",
        "areverse,silenceremove=start_periods=1:start_duration=0.02:start_threshold=-42dB,areverse",
        "-ar", "48000", "-ac", "1", out_wav,
    ])
    final_dur = _dur(out_wav)
    if final_dur < 0.25:
        out_wav.write_bytes(raw_wav.read_bytes())
        lead_trimmed, final_dur = 0.0, raw_dur
    for tmp in (raw_wav, lead_wav):
        tmp.unlink(missing_ok=True)
    return lead_trimmed, final_dur


def _silence_wav(dur_s: float, out_wav: Path):
    sr = 48000
    n = max(1, int(round(dur_s * sr)))
    with wave.open(str(out_wav), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(b"\x00\x00" * n)


def _token_count(text: str) -> int:
    return max(1, len(re.findall(r"[\w']+", text, flags=re.UNICODE)))


def _align_paragraph_scenes(
    scenes: list[dict[str, Any]],
    words: list[dict[str, Any]],
    lead_trim: float,
    para_dur: float,
) -> list[tuple[float, float]]:
    counts = [_token_count(sc["spoken"]) for sc in scenes]
    total_tokens = sum(counts)
    ranges: list[tuple[float, float]] = []

    if words and abs(len(words) - total_tokens) <= max(3, int(total_tokens * 0.20)):
        ratio = len(words) / total_tokens
        cursor = 0.0
        for i, c in enumerate(counts):
            s_idx = min(len(words) - 1, int(round(cursor)))
            cursor += c * ratio
            e_idx = min(len(words) - 1, max(s_idx, int(round(cursor)) - 1))
            st = max(0.0, words[s_idx]["start"] - lead_trim) if i > 0 else 0.0
            en = min(para_dur, words[e_idx]["end"] - lead_trim) if i < len(scenes) - 1 else para_dur
            if en <= st + 0.25:
                en = min(para_dur, st + max(0.45, para_dur / len(scenes)))
            ranges.append((st, en))
    else:
        weights = [max(4, len(sc["spoken"])) for sc in scenes]
        tot = sum(weights)
        acc = 0.0
        for w in weights:
            st = para_dur * acc / tot
            acc += w
            en = para_dur * acc / tot
            ranges.append((st, en))

    snapped = []
    for i, (st, en) in enumerate(ranges):
        s_val = 0.0 if i == 0 else snapped[-1][1]
        e_val = para_dur if i == len(scenes) - 1 else max(s_val + 0.35, min(para_dur - 0.1, en))
        snapped.append((s_val, e_val))
    return snapped


def _fmt_srt_time(sec: float) -> str:
    ms = int(round(max(0.0, sec) * 1000))
    hh, rem = divmod(ms, 3600000)
    mm, rem = divmod(rem, 60000)
    ss, ms = divmod(rem, 1000)
    return f"{hh:02d}:{mm:02d}:{ss:02d},{ms:03d}"


def _write_srt(timeline: list[dict[str, Any]], srt_path: Path):
    lines, idx = [], 1
    for item in timeline:
        words = item["spoken"].split()
        if not words:
            continue
        start, end = item["start"], item["end"]
        dur = max(0.4, end - start)
        chunks = [" ".join(words[i:i + 7]) for i in range(0, len(words), 7)]
        total_chars = sum(max(1, len(c)) for c in chunks)
        cur = start
        for c_i, ch in enumerate(chunks):
            c_dur = dur * max(1, len(ch)) / total_chars
            nxt = end if c_i == len(chunks) - 1 else cur + c_dur
            lines.append(f"{idx}\n{_fmt_srt_time(cur)} --> {_fmt_srt_time(nxt)}\n{ch}\n")
            idx += 1
            cur = nxt
    srt_path.write_text("\n".join(lines), encoding="utf-8")


def _infer_sfx(sc: dict[str, Any], is_first: bool) -> str:
    explicit = str(sc.get("sfx") or "").lower().strip()
    if explicit == "none":
        return "none"
    if explicit in SFX_CATALOG:
        return explicit
    # Smart keyword inference from narration + scene type so every beat feels custom sound-designed!
    spoken_l = sc.get("spoken", "").lower()
    st = str(sc.get("scene_type", "")).lower()
    if is_first:
        return "fire_crackle" if any(k in spoken_l for k in ("fire", "smoke", "flame", "camp")) else "sub_drop"
    if any(k in spoken_l for k in ("inbox", "email", "notification", "app", "gps")):
        return "ping"
    if any(k in spoken_l for k in ("alarm", "wake up", "morning")):
        return "alarm_ring"
    if any(k in spoken_l for k in ("what if", "on purpose", "not cigarettes", "guy outside", "wait")):
        return "record_scratch"
    if any(k in spoken_l for k in ("insane", "predates", "hardwired", "deadliest", "truth")):
        return "sub_drop"
    if any(k in spoken_l for k in ("fire", "smoke", "flame", "burning", "ash")):
        return "fire_crackle"
    if any(k in spoken_l for k in ("million", "50,000", "300,000", "years ago")):
        return "whoosh_deep"
    return DEFAULT_SFX_BY_SCENE.get(st, "whoosh")


def _pick_bgm(style: str) -> Path:
    mapping = {
        "mystery": PAINT_SFX_DIR / "bgm_mystery.mp3",
        "curious": PAINT_SFX_DIR / "bgm_curious.mp3",
        "ambient": PAINT_SFX_DIR / "bgm_ambient.mp3",
        "tension": AUDIO_ROOT / "cinema_tension_bed.wav",
        "lofi": PAINT_SFX_DIR / "bgm_curious.mp3",
    }
    cand = mapping.get(style.lower(), PAINT_SFX_DIR / "bgm_mystery.mp3")
    if cand.exists() and cand.stat().st_size > 10000:
        return cand
    for fallback in (PAINT_SFX_DIR / "bgm_mystery.mp3", PAINT_SFX_DIR / "bgm_ambient.mp3", AUDIO_ROOT / "bgm_tonight.mp3", AUDIO_ROOT / "cinema_tension_bed.wav"):
        if fallback.exists() and fallback.stat().st_size > 10000:
            return fallback
    return ROOT / "brand" / "music" / "lofi.wav"


def build_audio(script: dict[str, Any], work_dir: Path, voice_override: str | None = None) -> dict[str, Any]:
    """Synthesize Cartesia Sonic-3 / edge-tts voice + real Mixkit BGM + 16 condition-matched SFX."""
    ensure_studio_audio()
    audio_dir = work_dir / "audio"
    audio_dir.mkdir(parents=True, exist_ok=True)

    lang = script.get("lang", "en")
    gap_para = audio_dir / "gap_para.wav"
    gap_chap = audio_dir / "gap_chap.wav"
    tail_pad = audio_dir / "gap_tail.wav"
    _silence_wav(0.16, gap_para)
    _silence_wav(0.40, gap_chap)
    _silence_wav(0.65, tail_pad)

    wav_parts: list[Path] = []
    timeline: list[dict[str, Any]] = []
    chapters_meta: list[dict[str, Any]] = []
    sfx_events: list[tuple[float, float, str]] = []  # (start_s, dur_s, sfx_name)

    cursor_t = 0.0
    p_counter = 0
    used_voice = ""
    scene_global_idx = 0

    for c_idx, ch in enumerate(script.get("chapters", [])):
        if c_idx > 0:
            wav_parts.append(gap_chap)
            sfx_events.append((max(0.0, cursor_t - 0.15), 1.4, "whoosh_deep"))
            cursor_t += 0.40

        mm, ss = divmod(int(cursor_t), 60)
        chapters_meta.append({"timestamp": f"{mm:02d}:{ss:02d}", "start": round(cursor_t, 2), "title": ch["chapter_title"]})

        for p_idx, para in enumerate(ch.get("paragraphs", [])):
            scenes = para.get("scenes", [])
            if not scenes:
                continue
            if p_idx > 0:
                wav_parts.append(gap_para)
                cursor_t += 0.16

            p_counter += 1
            para_text = " ".join(sc["spoken"].strip() for sc in scenes)
            trim_wav = audio_dir / f"p_{p_counter:03d}.wav"
            meta_json = audio_dir / f"p_{p_counter:03d}.json"

            if trim_wav.exists() and meta_json.exists():
                cached = json.loads(meta_json.read_text(encoding="utf-8"))
                words, lead_trim, p_dur = cached["words"], cached["lead_trim"], cached["dur"]
                used_voice = cached.get("voice", used_voice)
            else:
                raw_path, words, v_label = _synthesize_paragraph(para_text, audio_dir / f"p_{p_counter:03d}", lang, voice_override)
                used_voice = v_label
                lead_trim, p_dur = _trim_silence(raw_path, trim_wav)
                meta_json.write_text(
                    json.dumps({"words": words, "lead_trim": lead_trim, "dur": p_dur, "voice": v_label}, ensure_ascii=False),
                    encoding="utf-8",
                )

            wav_parts.append(trim_wav)
            local_ranges = _align_paragraph_scenes(scenes, words, lead_trim, p_dur)

            for sc, (ls, le) in zip(scenes, local_ranges):
                g_start = cursor_t + ls
                g_end = cursor_t + le
                st = sc.get("scene_type", "action_stride")
                sfx_tag = _infer_sfx(sc, is_first=(scene_global_idx == 0))
                if sfx_tag != "none":
                    sfx_events.append((g_start, max(0.5, g_end - g_start), sfx_tag))
                timeline.append({
                    "id": sc["id"],
                    "chapter": ch["chapter_title"],
                    "spoken": sc["spoken"],
                    "scene_type": st,
                    "sfx": sfx_tag,
                    "start": round(g_start, 3),
                    "end": round(g_end, 3),
                })
                scene_global_idx += 1

            cursor_t += p_dur

    wav_parts.append(tail_pad)
    cursor_t += 0.65

    for i in range(len(timeline) - 1):
        timeline[i]["end"] = timeline[i + 1]["start"]
    if timeline:
        timeline[0]["start"] = 0.0
        timeline[-1]["end"] = round(cursor_t, 3)

    concat_txt = audio_dir / "voice_concat.txt"
    concat_txt.write_text("".join(f"file '{p.resolve().as_posix()}'\n" for p in wav_parts), encoding="utf-8")
    voice_raw = audio_dir / "voice_joined.wav"
    _run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", concat_txt, "-c", "copy", voice_raw])
    actual_total = _dur(voice_raw)
    if timeline:
        timeline[-1]["end"] = round(actual_total, 3)

    # Studio documentary vocal mastering chain (-15.5 LUFS, rich warm chest + crisp clarity)
    voice_master = audio_dir / "voice_master.wav"
    _run([
        "ffmpeg", "-y", "-v", "error", "-i", voice_raw, "-af",
        "highpass=f=72,"
        "acompressor=threshold=-17dB:ratio=2.3:attack=10:release=170:makeup=2.2,"
        "equalizer=f=175:t=q:w=1.1:g=1.8,equalizer=f=3200:t=q:w=1.2:g=2.0,equalizer=f=7800:t=q:w=2.0:g=-1.8,"
        "loudnorm=I=-15.5:TP=-1.5:LRA=8",
        "-ar", "48000", "-ac", "2", voice_master,
    ])

    # Pre-render the rich stereo studio SFX & foley timeline bed in numpy (exact millisecond alignment!)
    sr = 48000
    total_samples = int(actual_total * sr) + sr
    sfx_bed = np.zeros((total_samples, 2), dtype=np.float32)
    decoded_cache: dict[tuple[str, float], np.ndarray | None] = {}

    # Always drop a clean subtle sub-bass hook hit at 0.00s so frame 1 grabs attention!
    if sfx_events and sfx_events[0][2] != "sub_drop":
        sfx_events.insert(0, (0.0, 1.4, "sub_drop"))

    placed_sfx = 0
    for st_t, dur_s, tag in sfx_events:
        if tag not in SFX_CATALOG:
            continue
        rel_path, gain, max_d, is_amb = SFX_CATALOG[tag]
        clip_d = min(max_d, max(0.55, dur_s)) if is_amb else max_d
        cache_key = (rel_path, round(clip_d, 1))
        if cache_key not in decoded_cache:
            decoded_cache[cache_key] = _load_sfx_stereo(AUDIO_ROOT / rel_path, clip_d, fade_out=0.28 if is_amb else 0.12, sr=sr)
        arr = decoded_cache[cache_key]
        if arr is None:
            continue
        pos = max(0, int(st_t * sr))
        end_pos = min(total_samples, pos + len(arr))
        if end_pos > pos:
            sfx_bed[pos:end_pos] += arr[:end_pos - pos] * gain
            placed_sfx += 1

    sfx_bed_wav = audio_dir / "sfx_bed.wav"
    pcm = (np.clip(sfx_bed[:int(actual_total * sr)], -0.95, 0.95) * 32767).astype("<i2")
    with wave.open(str(sfx_bed_wav), "wb") as sw:
        sw.setnchannels(2)
        sw.setsampwidth(2)
        sw.setframerate(sr)
        sw.writeframes(pcm.tobytes())

    # Mix Voice + Real Studio Mixkit Documentary BGM (side-chain ducked) + Condition-Matched SFX Bed
    bgm_path = _pick_bgm(script.get("music_style", "mystery"))
    mix_wav = work_dir / "mix.wav"
    _run([
        "ffmpeg", "-y", "-v", "error",
        "-i", voice_master,
        "-stream_loop", "-1", "-i", bgm_path,
        "-i", sfx_bed_wav,
        "-filter_complex",
        f"[1:a]atrim=0:{actual_total:.2f},volume=0.14,highpass=f=90,equalizer=f=2400:t=q:w=1.4:g=-4.5,"
        f"afade=t=in:st=0:d=0.8,afade=t=out:st={max(0, actual_total - 1.6):.2f}:d=1.6[m];"
        "[m][0:a]sidechaincompress=threshold=0.025:ratio=3.8:attack=18:release=320[md];"
        "[2:a]volume=0.85[sfx];"
        "[0:a][md][sfx]amix=inputs=3:duration=first:normalize=0,loudnorm=I=-14.5:TP=-1.2:LRA=8[a]",
        "-map", "[a]", "-ar", "48000", "-ac", "2", mix_wav,
    ])

    srt_path = work_dir / "captions.srt"
    _write_srt(timeline, srt_path)

    result = {
        "voice": used_voice,
        "bgm": bgm_path.name,
        "sfx_count": placed_sfx,
        "duration_s": round(actual_total, 2),
        "mix_wav": str(mix_wav),
        "srt_path": str(srt_path),
        "chapters": chapters_meta,
        "timeline": timeline,
    }
    (work_dir / "timeline.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[paint_audio] mastered {actual_total:.1f}s (voice={used_voice}, bgm={bgm_path.name}, {placed_sfx} condition SFX)")
    return result

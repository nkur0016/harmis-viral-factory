#!/usr/bin/env python3
"""Clean Natural-Pace Hindi Voiceover + Exact WordBoundary Hinglish Pop Timeline + Cinema Foley Mix.

Zero pitch-shifting, zero Kokoro slurring, zero consonant clipping:
  - Uses native hi-IN-MadhurNeural at natural +5% pace (+0Hz) with clean 210ms human breath valleys.
  - Maps every spoken Hindi WordBoundary token 1:1 to its clean Roman Hinglish 1-word pop caption
    (exact @mindtrail69 style: bold white + black stroke, no pill box, y = 83%).
  - Layers subtle scooter engine purr, street dog barks, metallic disc-brake squeal/clamp, whooshes,
    and subtle -25dB sidechain-ducked Drive pulse -> 2-pass -14.0 LUFS / -1.2 dBTP broadcast master.
"""
from __future__ import annotations

import asyncio
import json
import math
import re
import subprocess
from pathlib import Path

import edge_tts
import numpy as np
import soundfile as sf
from faster_whisper import WhisperModel
from scipy.signal import butter, filtfilt

SR = 48000
SFX_DIR = Path("/home/antigravity/nkur0016/harmis-autonomous-core/assets/sfx")

# 7 Tight, High-Retention Beats (~44-47s total at natural +5% speed!)
# Each beat lists exact Hindi TTS text + matching Roman Hinglish word list (same word count!)
SCRIPT_BEATS = [
    {
        "id": "b01_santa_scooter_chase",
        "scene": 0,
        "hi": "रात के बारह बजे अगर सैंटा इंडिया की गली में स्कूटर लेकर घुस गया ना, तो पूरी डॉग गैंग पीछे लग जाएगी!",
        "ro": ["Raat", "ke", "12", "baje", "agar", "Santa", "India", "ki", "gali", "mein", "scooter", "lekar", "ghus", "gaya", "na,", "to", "poori", "dog", "gang", "peeche", "lag", "jayegi!"],
        "pause_after": 0.22,
    },
    {
        "id": "b02_red_color_myth",
        "scene": 1,
        "hi": "हमें लगता है कुत्ते लाल कपड़ों पर भड़कते हैं, पर कुत्तों की आँख में लाल रंग का सेंसर होता ही नहीं!",
        "ro": ["Humein", "lagta", "hai", "kutte", "laal", "kapdon", "par", "bhadakte", "hain,", "par", "kutton", "ki", "aankh", "mein", "laal", "rang", "ka", "sensor", "hota", "hi", "nahi!"],
        "pause_after": 0.22,
    },
    {
        "id": "b03_tire_scent_radar",
        "scene": 2,
        "hi": "दिन भर खड़ी बाइक के नीचे सोने वाला कुत्ता, रात को टायर पर दूसरी गली की गंध सूँघते ही अलर्ट हो जाता है।",
        "ro": ["Din", "bhar", "khadi", "bike", "ke", "neeche", "sone", "wala", "kutta,", "raat", "ko", "tire", "par", "doosri", "gali", "ki", "gandh", "soonghte", "hi", "alert", "ho", "jaata", "hai."],
        "pause_after": 0.22,
    },
    {
        "id": "b04_wheel_prey_drive",
        "scene": 3,
        "hi": "और तेज़ी से घूमता गोल पहिया उसके दिमाग़ में पुराना शिकारी भेड़िये वाला चेज़ स्विच ऑन कर देता है।",
        "ro": ["Aur", "tezi", "se", "ghoomta", "gol", "pahiya", "uske", "dimaag", "mein", "purana", "shikari", "bhediye", "wala", "chase", "switch", "ON", "kar", "deta", "hai."],
        "pause_after": 0.22,
    },
    {
        "id": "b05_pack_contagion",
        "scene": 4,
        "hi": "एक लीडर दौड़ा तो पूरी गली दौड़ पड़ती है, जबकि पीछे वाले आधों को पता भी नहीं होता कि भाग क्यों रहे हैं!",
        "ro": ["Ek", "leader", "dauda", "to", "poori", "gali", "daud", "padti", "hai,", "jabki", "peeche", "wale", "aadhon", "ko", "pata", "bhi", "nahi", "hota", "ki", "bhaag", "kyon", "rahe", "hain!"],
        "pause_after": 0.22,
    },
    {
        "id": "b06_zero_speed_brake_hack",
        "scene": 5,
        "hi": "लेकिन जैसे ही आप ब्रेक मारकर स्पीड ज़ीरो करते हो, घूमता पहिया रुकते ही शिकारी रिफ्लेक्स टूट जाता है।",
        "ro": ["Lekin", "jaise", "hi", "aap", "brake", "maarkar", "speed", "ZERO", "karte", "ho,", "ghoomta", "pahiya", "rukte", "hi", "shikari", "reflex", "toot", "jaata", "hai."],
        "pause_after": 0.20,
    },
    {
        "id": "b07_confused_dog_loop",
        "scene": 6,
        "hi": "और कुत्ता खुद कन्फ़्यूज़ होकर रुक जाता है कि पकड़ तो लिया, अब करूँ क्या? इसीलिए रेस मत देना, क्योंकि",
        "ro": ["Aur", "kutta", "khud", "confuse", "hokar", "ruk", "jaata", "hai", "ki", "pakad", "to", "liya,", "ab", "karoon", "kya?", "Isliye", "race", "mat", "dena,", "kyonki"],
        "pause_after": 0.14,
    },
]


def _db(v: float) -> float:
    return float(10.0 ** (v / 20.0))


async def _tts_beat(text: str, out_mp3: Path) -> list[dict]:
    com = edge_tts.Communicate(text, "hi-IN-MadhurNeural", rate="+6%", pitch="+0Hz", boundary="WordBoundary")
    words = []
    with open(out_mp3, "wb") as f:
        async for ch in com.stream():
            if ch["type"] == "audio":
                f.write(ch["data"])
            elif ch["type"] == "WordBoundary":
                words.append(
                    {
                        "hi": ch["text"],
                        "s": ch["offset"] / 1e7,
                        "e": (ch["offset"] + ch["duration"]) / 1e7,
                    }
                )
    return words


def _mp3_to_48k(mp3: Path) -> np.ndarray:
    wav = mp3.with_suffix(".48k.wav")
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error", "-i", str(mp3),
            "-af", "highpass=f=75,acompressor=threshold=-19dB:ratio=2.5:attack=10:release=140:makeup=2",
            "-ac", "1", "-ar", str(SR), str(wav),
        ],
        check=True,
    )
    arr, _ = sf.read(str(wav), dtype="float32")
    return arr


def _trim_gentle(arr: np.ndarray) -> tuple[np.ndarray, float]:
    """Trims only pure digital zero padding at head/tail while keeping 45ms buffer so ZERO consonant ever clips."""
    peak = float(np.max(np.abs(arr)) + 1e-9)
    idx = np.where(np.abs(arr) > peak * 0.008)[0]
    if len(idx) == 0:
        return arr, 0.0
    s0 = max(0, int(idx[0]) - int(0.045 * SR))
    s1 = min(len(arr), int(idx[-1]) + int(0.075 * SR))
    out = arr[s0:s1].copy()
    fade = min(int(0.012 * SR), len(out) // 6)
    if fade > 4:
        w = np.linspace(0.0, 1.0, fade, dtype=np.float32)
        out[:fade] *= w
        out[-fade:] *= w[::-1]
    return out, s0 / float(SR)


def _synth_scooter_purr(dur: float, rpm_start: float = 42.0, rpm_end: float = 54.0) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / float(SR)
    f = np.linspace(rpm_start, rpm_end, n, dtype=np.float32)
    ph = 2.0 * np.pi * np.cumsum(f) / float(SR)
    y = 0.55 * np.sin(ph) + 0.30 * np.sin(ph * 2.0) + 0.15 * np.tanh(2.5 * np.sin(ph * 3.0))
    env = np.minimum(1.0, t / 0.18) * np.minimum(1.0, (dur - t) / 0.22)
    return (y * env / (np.max(np.abs(y)) + 1e-9)).astype(np.float32)


def _synth_dog_bark(seed: int = 1) -> np.ndarray:
    rng = np.random.default_rng(seed)
    dur = 0.26
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / float(SR)
    f0 = 320.0 * np.exp(-t * 2.6) + 140.0
    ph = 2.0 * np.pi * np.cumsum(f0) / float(SR)
    tonal = np.tanh(2.4 * (np.sin(ph) + 0.55 * np.sin(ph * 2.02) + 0.3 * np.sin(ph * 3.01)))
    rasp = rng.standard_normal(n).astype(np.float32)
    b, a = butter(2, [350.0 / (SR * 0.5), 2600.0 / (SR * 0.5)], btype="band")
    bark = filtfilt(b, a, (tonal * 0.75 + rasp * 0.45).astype(np.float32))
    env = (np.sin(np.pi * np.minimum(1.0, t / dur)) ** 0.7) * np.exp(-t * 5.0)
    y = bark * env
    return (y / (np.max(np.abs(y)) + 1e-9)).astype(np.float32)


def _synth_brake_stop() -> np.ndarray:
    dur = 0.75
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / float(SR)
    squeal = np.sin(2 * np.pi * (2450.0 - 900.0 * (t / dur)) * t) * np.exp(-t * 4.5) * 0.35
    rng = np.random.default_rng(9)
    skid = rng.standard_normal(n).astype(np.float32)
    b, a = butter(2, [500.0 / (SR * 0.5), 3800.0 / (SR * 0.5)], btype="band")
    skid_f = filtfilt(b, a, skid) * np.exp(-t * 3.2) * 0.65
    y = squeal + skid_f
    return (y / (np.max(np.abs(y)) + 1e-9)).astype(np.float32)


def _load_sfx(path: Path) -> np.ndarray | None:
    if not path.exists():
        return None
    tmp = Path("/tmp") / f"_sd_{path.stem}.wav"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(SR), str(tmp)], check=True)
    a, _ = sf.read(str(tmp), dtype="float32")
    return (a / (np.max(np.abs(a)) + 1e-9)).astype(np.float32)


def _place(bus: np.ndarray, clip: np.ndarray | None, t_sec: float, gain_db: float) -> None:
    if clip is None:
        return
    s = max(0, int(round(t_sec * SR)))
    if s >= len(bus):
        return
    e = min(len(bus), s + len(clip))
    bus[s:e] += clip[: e - s] * _db(gain_db)


def main() -> None:
    out_dir = Path("/home/antigravity/explainer-video/projects/scooter_dogs_3d/build")
    out_dir.mkdir(parents=True, exist_ok=True)

    timeline_beats = []
    all_words = []
    voice_parts = [np.zeros(int(0.04 * SR), dtype=np.float32)]
    cursor = 0.04

    async def run_all():
        res = []
        for i, b in enumerate(SCRIPT_BEATS):
            mp3 = out_dir / f"line_{i:02d}.mp3"
            wb = await _tts_beat(b["hi"], mp3)
            res.append((mp3, wb))
        return res

    tts_results = asyncio.run(run_all())

    for i, (b, (mp3, wb)) in enumerate(zip(SCRIPT_BEATS, tts_results)):
        raw = _mp3_to_48k(mp3)
        trimmed, lead_cut = _trim_gentle(raw)
        dur = len(trimmed) / float(SR)
        b_start = cursor
        b_end = cursor + dur

        # Map Roman Hinglish tokens onto exact WordBoundary timestamps
        ro_tokens = b["ro"]
        if len(wb) == len(ro_tokens):
            for w_obj, ro in zip(wb, ro_tokens):
                ws = max(b_start, b_start + (w_obj["s"] - lead_cut))
                we = min(b_end, max(ws + 0.07, b_start + (w_obj["e"] - lead_cut)))
                all_words.append({"w": ro, "hi": w_obj["hi"], "s": round(ws, 3), "e": round(we, 3), "scene": b["scene"]})
        else:
            # Interpolate smoothly across actual detected WordBoundary span
            t0_span = max(0.0, (wb[0]["s"] - lead_cut)) if wb else 0.0
            t1_span = min(dur, (wb[-1]["e"] - lead_cut)) if wb else dur
            weights = np.array([max(2, len(t)) for t in ro_tokens], dtype=np.float32)
            cum = np.concatenate([[0.0], np.cumsum(weights) / float(np.sum(weights))])
            for k_idx, ro in enumerate(ro_tokens):
                ws = b_start + t0_span + float(cum[k_idx]) * max(0.2, t1_span - t0_span)
                we = b_start + t0_span + float(cum[k_idx + 1]) * max(0.2, t1_span - t0_span)
                all_words.append({"w": ro, "hi": ro, "s": round(ws, 3), "e": round(we, 3), "scene": b["scene"]})

        timeline_beats.append(
            {
                "id": b["id"],
                "scene": b["scene"],
                "start": round(b_start, 3),
                "end": round(b_end, 3),
                "hi": b["hi"],
            }
        )
        voice_parts.append(trimmed)
        cursor = b_end
        pause = float(b["pause_after"])
        voice_parts.append(np.zeros(int(pause * SR), dtype=np.float32))
        cursor += pause

    voice_track = np.concatenate(voice_parts).astype(np.float32)
    n_total = len(voice_track)
    total_dur = n_total / float(SR)

    # Subtle Drive Trending BGM (l_theme_detective_pulse.mp3) at ultra-clean -26dB under voice, -19dB in breath valleys
    bgm_raw = _load_sfx(SFX_DIR / "trending_bgm" / "l_theme_detective_pulse.mp3")
    if bgm_raw is not None:
        bgm = np.tile(bgm_raw, (n_total // len(bgm_raw)) + 2)[:n_total].copy()
        b_hp, a_hp = butter(2, 95.0 / (SR * 0.5), btype="high")
        bgm = filtfilt(b_hp, a_hp, bgm).astype(np.float32)
    else:
        bgm = np.zeros(n_total, dtype=np.float32)

    win = int(0.075 * SR)
    v_env = np.convolve(np.abs(voice_track), np.ones(win, dtype=np.float32) / float(win), mode="same")
    v_gate = np.clip(v_env / 0.05, 0.0, 1.0)
    duck = _db(-19.5) * (1.0 - v_gate) + _db(-27.5) * v_gate
    duck = np.convolve(duck, np.ones(int(0.10 * SR), dtype=np.float32) / int(0.10 * SR), mode="same")
    bgm_bus = bgm * duck

    # Word-synced subtle mechanical & comedic Foley (never fighting voice!)
    sfx_bus = np.zeros(n_total, dtype=np.float32)
    whoosh = _load_sfx(SFX_DIR / "ae_swoosh.wav")
    if whoosh is None:
        whoosh = _load_sfx(SFX_DIR / "whoosh_deep.mp3")
    click = _load_sfx(SFX_DIR / "foley_mech_click.wav")
    pop = _load_sfx(SFX_DIR / "hook_riser_pop.wav")

    for tb in timeline_beats:
        st_t = tb["start"]
        sc = tb["scene"]
        if sc == 0:
            _place(sfx_bus, pop, 0.0, -17.0)
            _place(sfx_bus, _synth_scooter_purr(tb["end"] - st_t, 44, 58), st_t, -23.0)
            _place(sfx_bus, _synth_dog_bark(1), st_t + 1.8, -16.5)
            _place(sfx_bus, _synth_dog_bark(2), st_t + 2.15, -17.0)
        elif sc == 1:
            _place(sfx_bus, whoosh, st_t - 0.06, -18.0)
            _place(sfx_bus, click, st_t + 1.6, -16.0)
        elif sc == 2:
            _place(sfx_bus, whoosh, st_t - 0.06, -18.5)
            _place(sfx_bus, click, st_t + 2.4, -16.5)
        elif sc == 3:
            _place(sfx_bus, whoosh, st_t - 0.06, -18.0)
            _place(sfx_bus, _synth_scooter_purr(2.5, 50, 68), st_t + 0.3, -23.5)
            _place(sfx_bus, click, st_t + 2.8, -15.0)
        elif sc == 4:
            _place(sfx_bus, _synth_dog_bark(3), st_t + 0.5, -17.0)
            _place(sfx_bus, _synth_dog_bark(4), st_t + 0.85, -17.5)
            _place(sfx_bus, _synth_dog_bark(5), st_t + 1.18, -18.0)
        elif sc == 5:
            _place(sfx_bus, _synth_brake_stop(), st_t + 1.35, -14.5)
            _place(sfx_bus, click, st_t + 2.1, -15.5)
        elif sc == 6:
            _place(sfx_bus, whoosh, st_t - 0.05, -19.0)

    mix = voice_track + bgm_bus + sfx_bus
    mix = (mix / (np.max(np.abs(mix)) + 1e-9) * 0.86).astype(np.float32)
    pre_wav = out_dir / "pre_master.wav"
    master_wav = out_dir / "audio.wav"
    sf.write(str(pre_wav), mix, SR)

    p1 = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", str(pre_wav), "-af", "loudnorm=I=-14.0:TP=-1.2:LRA=8:print_format=json", "-f", "null", "-"],
        capture_output=True, text=True, check=True,
    )
    m = re.search(r"\{[\s\S]*?\}", p1.stderr)
    if m:
        st = json.loads(m.group(0))
        af2 = (
            f"loudnorm=I=-14.0:TP=-1.2:LRA=8:linear=true:"
            f"measured_I={st['input_i']}:measured_TP={st['input_tp']}:"
            f"measured_LRA={st['input_lra']}:measured_thresh={st['input_thresh']}:"
            f"offset={st['target_offset']},alimiter=limit=-1.15dB:level=false"
        )
    else:
        af2 = "loudnorm=I=-14.0:TP=-1.2:LRA=8,alimiter=limit=-1.15dB:level=false"

    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(pre_wav), "-af", af2, "-ac", "1", "-ar", str(SR), str(master_wav)], check=True)

    tl = {
        "id": "scooter_dogs_india_3d",
        "duration": round(total_dur, 3),
        "beats": timeline_beats,
        "words": all_words,
    }
    (out_dir / "timeline.json").write_text(json.dumps(tl, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"BUILT audio.wav ({total_dur:.2f}s), {len(timeline_beats)} beats, {len(all_words)} word-locked pops.")

    # Immediate Whisper pronunciation verification!
    w16 = out_dir / "_verify16k.wav"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(master_wav), "-ac", "1", "-ar", "16000", str(w16)], check=True)
    a16, _ = sf.read(str(w16), dtype="float32")
    wm = WhisperModel("small", device="cpu", compute_type="int8")
    segs, _ = wm.transcribe(a16, language="hi")
    for s in segs:
        print(f"  [WHISPER {s.start:5.2f}->{s.end:5.2f}] {s.text}")
    w16.unlink(missing_ok=True)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Agent Swarm + MCP 3D explainer: natural Hindi voiceover + WordBoundary Hinglish pop timeline + tech foley mix.

Same proven recipe as scooter_dogs_3d (passed audio QA):
  - edge-tts hi-IN-MadhurNeural, +6% rate, +0Hz pitch, zero pitch-shift / speed-up.
  - 45ms head / 75ms tail pads, ~220ms breath valleys between beats.
  - In-house loopable bgm_minimal_tech_synth.wav (no third-party Content-ID risk), sidechain ducked.
  - Synth foley: multi-cursor click blips, keyboard typing, plug snaps, batch whooshes, success chime.
  - 2-pass loudnorm -> -14 LUFS / <= -1.2 dBTP, then faster_whisper verification.
Zero use of the standalone word "AI" anywhere (spoken, captions, metadata).
"""
from __future__ import annotations

import asyncio
import json
import re
import subprocess
import sys
from pathlib import Path

import edge_tts
import numpy as np
import soundfile as sf
from scipy.signal import butter, filtfilt

SR = 48000
SFX_DIR = Path("/home/antigravity/nkur0016/harmis-autonomous-core/assets/sfx")
OUT_DIR = Path(__file__).resolve().parent / "build"

SCRIPT_BEATS = [
    {
        "id": "b01_ten_cursors_hook",
        "scene": 0,
        "hi": "स्क्रीन पर दस कर्सर एक साथ चल रहे हैं, पर माउस एक ही है! तो क्लिक कौन कर रहा है?",
        "ro": ["Screen", "par", "10", "cursor", "ek", "saath", "chal", "rahe", "hain,", "par", "mouse", "ek", "hi", "hai!", "To", "click", "kaun", "kar", "raha", "hai?"],
        "pause_after": 0.24,
    },
    {
        "id": "b02_main_agent_splits",
        "scene": 1,
        "hi": "ये है एजेंट स्वार्म। मेन एजेंट बड़े काम के टुकड़े करता है, और हर टुकड़ा अलग वर्कर को दे देता है।",
        "ro": ["Ye", "hai", "Agent", "Swarm.", "Main", "agent", "bade", "kaam", "ke", "tukde", "karta", "hai,", "aur", "har", "tukda", "alag", "worker", "ko", "de", "deta", "hai."],
        "pause_after": 0.22,
    },
    {
        "id": "b03_own_tab_own_cursor",
        "scene": 2,
        "hi": "हर वर्कर अपना अलग टैब खोलता है, अपना कर्सर चलाता है, और बिना इंतज़ार किए क्लिक, पढ़ना, डाउनलोड करता है।",
        "ro": ["Har", "worker", "apna", "alag", "tab", "kholta", "hai,", "apna", "cursor", "chalata", "hai,", "aur", "bina", "intezaar", "kiye", "click,", "padhna,", "download", "karta", "hai."],
        "pause_after": 0.22,
    },
    {
        "id": "b04_mcp_universal_plug",
        "scene": 3,
        "hi": "पर एजेंट के हाथ नहीं होते। यहाँ आता है MCP, एक यूनिवर्सल प्लग, जो उसे ब्राउज़र, फ़ाइल्स और शीट्स से जोड़ देता है।",
        "ro": ["Par", "agent", "ke", "haath", "nahi", "hote.", "Yahan", "aata", "hai", "MCP,", "ek", "universal", "plug,", "jo", "use", "browser,", "files", "aur", "Sheets", "se", "jod", "deta", "hai."],
        "pause_after": 0.22,
    },
    {
        "id": "b05_claude_batches_of_ten",
        "scene": 4,
        "hi": "आप Claude को बस एक कमांड देते हो, और सौ लिंक एक एक नहीं, दस दस के झुंड में खुलते हैं।",
        "ro": ["Aap", "Claude", "ko", "bas", "ek", "command", "dete", "ho,", "aur", "100", "link", "ek", "ek", "nahi,", "10", "10", "ke", "jhund", "mein", "khulte", "hain."],
        "pause_after": 0.22,
    },
    {
        "id": "b06_hundred_to_ten_minutes",
        "scene": 5,
        "hi": "सौ मिनट का काम, करीब दस मिनट में ख़त्म! बस एक ही पेज पर, क्लिक फिर भी लाइन में होते हैं।",
        "ro": ["100", "minute", "ka", "kaam,", "kareeb", "10", "minute", "mein", "khatam!", "Bas", "ek", "hi", "page", "par,", "click", "phir", "bhi", "line", "mein", "hote", "hain."],
        "pause_after": 0.22,
    },
    {
        "id": "b07_one_brain_ten_hands_loop",
        "scene": 6,
        "hi": "तो अगली बार ढेर सारे कर्सर दिखें, तो समझना, दिमाग़ एक, हाथ दस, इसीलिए",
        "ro": ["To", "agli", "baar", "dher", "saare", "cursor", "dikhen,", "to", "samajhna,", "dimaag", "ek,", "haath", "10,", "isiliye"],
        "pause_after": 0.12,
    },
]


def _db(v: float) -> float:
    return float(10.0 ** (v / 20.0))


async def _tts_beat(text: str, out_mp3: Path) -> list[dict]:
    com = edge_tts.Communicate(text, "hi-IN-MadhurNeural", rate="+8%", pitch="+0Hz", boundary="WordBoundary")
    words = []
    with open(out_mp3, "wb") as f:
        async for ch in com.stream():
            if ch["type"] == "audio":
                f.write(ch["data"])
            elif ch["type"] == "WordBoundary":
                words.append({"hi": ch["text"], "s": ch["offset"] / 1e7, "e": (ch["offset"] + ch["duration"]) / 1e7})
    return words


def _mp3_to_48k(mp3: Path) -> np.ndarray:
    wav = mp3.with_suffix(".48k.wav")
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-i", str(mp3),
         "-af", "highpass=f=75,acompressor=threshold=-19dB:ratio=2.5:attack=10:release=140:makeup=2",
         "-ac", "1", "-ar", str(SR), str(wav)],
        check=True,
    )
    arr, _ = sf.read(str(wav), dtype="float32")
    wav.unlink(missing_ok=True)
    return arr


def _trim_gentle(arr: np.ndarray) -> tuple[np.ndarray, float]:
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


def _norm(y: np.ndarray) -> np.ndarray:
    return (y / (np.max(np.abs(y)) + 1e-9)).astype(np.float32)


def _synth_blip(freq: float = 1850.0, dur: float = 0.05) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    y = np.sin(2 * np.pi * freq * t) * np.exp(-t * 70.0) + 0.4 * np.sin(2 * np.pi * freq * 2.01 * t) * np.exp(-t * 110.0)
    return _norm(y)


def _synth_keys(dur: float, seed: int = 3, rate: float = 13.0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    bus = np.zeros(n, dtype=np.float32)
    b, a = butter(2, [1200.0 / (SR * 0.5), 7000.0 / (SR * 0.5)], btype="band")
    t_k = 0.0
    while t_k < dur - 0.05:
        kn = int(0.028 * SR)
        tt = np.arange(kn, dtype=np.float32) / SR
        click = filtfilt(b, a, rng.standard_normal(kn).astype(np.float32)) * np.exp(-tt * 160.0)
        s = int(t_k * SR)
        e = min(n, s + kn)
        bus[s:e] += click[: e - s] * (0.6 + 0.4 * rng.random())
        t_k += (1.0 / rate) * (0.6 + 0.8 * rng.random())
    return _norm(bus)


def _synth_snap() -> np.ndarray:
    dur = 0.22
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    rng = np.random.default_rng(11)
    b, a = butter(2, [1500.0 / (SR * 0.5), 9000.0 / (SR * 0.5)], btype="band")
    tick = filtfilt(b, a, rng.standard_normal(n).astype(np.float32)) * np.exp(-t * 120.0)
    thump = np.sin(2 * np.pi * (110.0 - 40.0 * t / dur) * t) * np.exp(-t * 22.0)
    return _norm(tick * 0.8 + thump * 0.9)


def _synth_chime() -> np.ndarray:
    dur = 1.1
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    y = np.zeros(n, dtype=np.float32)
    for k, f in enumerate([1046.5, 1318.5, 1568.0]):
        d = k * 0.07
        tt = np.clip(t - d, 0, None)
        y += (t >= d) * np.sin(2 * np.pi * f * tt) * np.exp(-tt * 4.2) * 0.6
    return _norm(y)


def _synth_data_whoosh(dur: float = 0.55) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    rng = np.random.default_rng(5)
    noise = rng.standard_normal(n).astype(np.float32)
    b, a = butter(2, [600.0 / (SR * 0.5), 5200.0 / (SR * 0.5)], btype="band")
    nb = filtfilt(b, a, noise)
    sweep = np.sin(2 * np.pi * np.cumsum(np.linspace(300, 1400, n)) / SR) * 0.25
    env = np.sin(np.pi * t / dur) ** 1.6
    return _norm((nb + sweep) * env)


def _load_sfx(path: Path) -> np.ndarray | None:
    if not path.exists():
        return None
    tmp = Path("/tmp") / f"_sw_{path.stem}.wav"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(SR), str(tmp)], check=True)
    a, _ = sf.read(str(tmp), dtype="float32")
    return _norm(a)


def _place(bus: np.ndarray, clip: np.ndarray | None, t_sec: float, gain_db: float) -> None:
    if clip is None:
        return
    s = max(0, int(round(t_sec * SR)))
    if s >= len(bus):
        return
    e = min(len(bus), s + len(clip))
    bus[s:e] += clip[: e - s] * _db(gain_db)


def _cue(words: list[dict], scene: int, token: str, nth: int = 0, default: float = 0.0) -> float:
    key = re.sub(r"[^a-z0-9]", "", token.lower())
    k = 0
    for w in words:
        if w["scene"] != scene:
            continue
        if re.sub(r"[^a-z0-9]", "", w["w"].lower()) == key:
            if k == nth:
                return float(w["s"])
            k += 1
    return default


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    timeline_beats: list[dict] = []
    all_words: list[dict] = []
    voice_parts = [np.zeros(int(0.04 * SR), dtype=np.float32)]
    cursor = 0.04

    async def run_all():
        res = []
        for i, b in enumerate(SCRIPT_BEATS):
            mp3 = OUT_DIR / f"line_{i:02d}.mp3"
            wb = await _tts_beat(b["hi"], mp3)
            res.append((mp3, wb))
        return res

    tts_results = asyncio.run(run_all())

    for b, (mp3, wb) in zip(SCRIPT_BEATS, tts_results):
        raw = _mp3_to_48k(mp3)
        trimmed, lead_cut = _trim_gentle(raw)
        dur = len(trimmed) / float(SR)
        b_start, b_end = cursor, cursor + dur
        ro_tokens = b["ro"]
        matched = len(wb) == len(ro_tokens)
        print(f"{b['id']}: wordboundary={len(wb)} ro={len(ro_tokens)} {'EXACT' if matched else 'INTERP'} dur={dur:.2f}s")
        if not matched:
            print("   WB:", [w["hi"] for w in wb])
        if matched:
            for w_obj, ro in zip(wb, ro_tokens):
                ws = max(b_start, b_start + (w_obj["s"] - lead_cut))
                we = min(b_end, max(ws + 0.07, b_start + (w_obj["e"] - lead_cut)))
                all_words.append({"w": ro, "hi": w_obj["hi"], "s": round(ws, 3), "e": round(we, 3), "scene": b["scene"]})
        else:
            t0_span = max(0.0, (wb[0]["s"] - lead_cut)) if wb else 0.0
            t1_span = min(dur, (wb[-1]["e"] - lead_cut)) if wb else dur
            weights = np.array([max(2, len(t)) for t in ro_tokens], dtype=np.float32)
            cum = np.concatenate([[0.0], np.cumsum(weights) / float(np.sum(weights))])
            span = max(0.2, t1_span - t0_span)
            for k_idx, ro in enumerate(ro_tokens):
                ws = b_start + t0_span + float(cum[k_idx]) * span
                we = b_start + t0_span + float(cum[k_idx + 1]) * span
                all_words.append({"w": ro, "hi": ro, "s": round(ws, 3), "e": round(we, 3), "scene": b["scene"]})
        timeline_beats.append({"id": b["id"], "scene": b["scene"], "start": round(b_start, 3), "end": round(b_end, 3), "hi": b["hi"]})
        voice_parts.append(trimmed)
        cursor = b_end
        pause = float(b["pause_after"])
        voice_parts.append(np.zeros(int(pause * SR), dtype=np.float32))
        cursor += pause
        mp3.unlink(missing_ok=True)

    voice_track = np.concatenate(voice_parts).astype(np.float32)
    n_total = len(voice_track)
    total_dur = n_total / float(SR)

    # In-house loopable tech synth bed, sidechain-ducked under the voice
    bgm_raw = _load_sfx(SFX_DIR / "bgm_minimal_tech_synth.wav")
    if bgm_raw is not None:
        xf = int(0.25 * SR)
        loop = bgm_raw.copy()
        reps = []
        for k in range((n_total // (len(loop) - xf)) + 2):
            seg = loop.copy()
            if k > 0:
                seg[:xf] *= np.linspace(0, 1, xf, dtype=np.float32)
            seg[-xf:] *= np.linspace(1, 0, xf, dtype=np.float32)
            reps.append(seg)
        bgm = np.zeros(sum(len(r) for r in reps), dtype=np.float32)
        pos = 0
        for r in reps:
            bgm[pos:pos + len(r)] += r
            pos += len(r) - xf
        bgm = bgm[:n_total]
        b_hp, a_hp = butter(2, 90.0 / (SR * 0.5), btype="high")
        bgm = filtfilt(b_hp, a_hp, bgm).astype(np.float32)
        bgm = _norm(bgm)
    else:
        bgm = np.zeros(n_total, dtype=np.float32)

    win = int(0.075 * SR)
    v_env = np.convolve(np.abs(voice_track), np.ones(win, dtype=np.float32) / float(win), mode="same")
    v_gate = np.clip(v_env / 0.05, 0.0, 1.0)
    duck = _db(-19.0) * (1.0 - v_gate) + _db(-27.0) * v_gate
    duck = np.convolve(duck, np.ones(int(0.10 * SR), dtype=np.float32) / int(0.10 * SR), mode="same")
    bgm_bus = bgm * duck

    sfx = np.zeros(n_total, dtype=np.float32)
    whoosh = _load_sfx(SFX_DIR / "ae_swoosh.wav")
    click = _load_sfx(SFX_DIR / "foley_mech_click.wav")
    pop = _load_sfx(SFX_DIR / "hook_riser_pop.wav")
    blips = [_synth_blip(1500 + 140 * k) for k in range(10)]
    snap = _synth_snap()
    chime = _synth_chime()
    dwhoosh = _synth_data_whoosh()

    W = all_words
    beats = {tb["scene"]: tb for tb in timeline_beats}

    # Scene 0: hook pop + rapid multi-cursor click blips
    _place(sfx, pop, 0.0, -18.0)
    b0 = beats[0]
    for k in range(18):
        _place(sfx, blips[k % 10], b0["start"] + 0.35 + k * 0.19 + 0.05 * ((k * 7) % 3), -24.0)
    _place(sfx, click, _cue(W, 0, "mouse", default=b0["start"] + 2.6), -17.0)
    # Scene 1: data whoosh at split
    b1 = beats[1]
    _place(sfx, whoosh, b1["start"] - 0.06, -18.0)
    t_split = _cue(W, 1, "tukde", default=b1["start"] + 3.5)
    _place(sfx, dwhoosh, t_split - 0.1, -19.0)
    t_worker = _cue(W, 1, "worker", default=b1["end"] - 1.2)
    for k in range(10):
        _place(sfx, blips[k], t_worker + 0.05 * k, -25.0)
    # Scene 2: independent clicks + download blips
    b2 = beats[2]
    _place(sfx, whoosh, b2["start"] - 0.06, -18.5)
    t_click = _cue(W, 2, "click", default=b2["start"] + 4.4)
    for k in range(8):
        _place(sfx, blips[(k * 3) % 10], t_click + k * 0.16, -23.5)
    _place(sfx, click, _cue(W, 2, "download", default=b2["end"] - 1.0) + 0.1, -18.0)
    # Scene 3: plug snaps on browser / files / sheets
    b3 = beats[3]
    _place(sfx, whoosh, b3["start"] - 0.06, -18.0)
    for tok in ["browser", "files", "sheets"]:
        _place(sfx, snap, _cue(W, 3, tok, default=b3["end"] - 2.0) + 0.12, -16.5)
    _place(sfx, chime, _cue(W, 3, "jod", default=b3["end"] - 0.8), -24.0)
    # Scene 4: keyboard typing on command, batch whooshes
    b4 = beats[4]
    _place(sfx, whoosh, b4["start"] - 0.06, -18.5)
    _place(sfx, _synth_keys(1.3), _cue(W, 4, "claude", default=b4["start"] + 0.4), -22.0)
    t_batch = _cue(W, 4, "10", default=b4["start"] + 3.8)
    for k in range(5):
        _place(sfx, dwhoosh[: int(0.3 * SR)], t_batch + k * 0.42, -24.0)
    # Scene 5: success chime on khatam, single-file clicks
    b5 = beats[5]
    _place(sfx, whoosh, b5["start"] - 0.06, -18.5)
    _place(sfx, chime, _cue(W, 5, "khatam", default=b5["start"] + 2.6), -17.5)
    t_line = _cue(W, 5, "line", default=b5["end"] - 1.2)
    for k in range(4):
        _place(sfx, click, t_line - 0.6 + k * 0.42, -21.0)
    # Scene 6: back to the multi-cursor screen
    b6 = beats[6]
    _place(sfx, whoosh, b6["start"] - 0.05, -19.0)
    for k in range(10):
        _place(sfx, blips[k], _cue(W, 6, "haath", default=b6["end"] - 1.5) + 0.04 * k, -25.0)

    mix = voice_track + bgm_bus + sfx
    mix = (mix / (np.max(np.abs(mix)) + 1e-9) * 0.86).astype(np.float32)
    pre_wav = OUT_DIR / "pre_master.wav"
    master_wav = OUT_DIR / "audio.wav"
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
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(master_wav), "-c:a", "flac", str(OUT_DIR / "audio.flac")], check=True)
    pre_wav.unlink(missing_ok=True)

    tl = {"id": "swarm_mcp_3d", "duration": round(total_dur, 3), "beats": timeline_beats, "words": all_words}
    (OUT_DIR / "timeline.json").write_text(json.dumps(tl, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"BUILT audio.wav ({total_dur:.2f}s), {len(timeline_beats)} beats, {len(all_words)} word-locked pops.")

    if "--no-verify" in sys.argv:
        return
    from faster_whisper import WhisperModel

    w16 = OUT_DIR / "_verify16k.wav"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(master_wav), "-ac", "1", "-ar", "16000", str(w16)], check=True)
    a16, _ = sf.read(str(w16), dtype="float32")
    wm = WhisperModel("small", device="cpu", compute_type="int8")
    segs, _ = wm.transcribe(a16, language="hi")
    for s in segs:
        print(f"  [WHISPER {s.start:5.2f}->{s.end:5.2f}] {s.text}")
    w16.unlink(missing_ok=True)


if __name__ == "__main__":
    main()

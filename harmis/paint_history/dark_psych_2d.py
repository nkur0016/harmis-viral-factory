"""DarkPsych 2D V3 Perfectionist Producer (Hindi + English Flagship 16:9).

Engineered from frame-by-frame & audio-by-audio forensic breakdown of:
  - Hindi #1 Viral Hit:   Core Mind (2.65M views — 30 shots/60s, intimate 'तुम' thriller voice, haunting dark piano + sub drone, shutter/whoosh cuts)
  - English #1 Viral Hit: EverythingProfessor (3.0M views — cold 1-word hook, 8 cuts in first 8.8s, tactile click/card SFX, 2-character speech drama, counter-moves)
  - LIVE_UPGRADE_DIRECTIVES.md: 0-2.2s proof-first interrupt, <=1.8s visual state changes (subShots + 2-panel manga splits), mid-video open loop, 'SHIELD' conversion CTA, Drive_Vault sync.

Strict Quality Gates:
  - ZERO robotic edge-tts! Uses Gemini 2.5 Flash Native Human Studio Audio (`Charon`) in 3 seamless emotional acts + Cartesia `sonic-latest` failover.
  - ZERO synthetic sine sweeps or comedy BGM! Uses ONLY ears-auditioned studio SFX & haunting dark piano (`studio/public/dark_psych_sfx/`).
  - Every beat auto-cuts between story-matched 2D panels / 2-panel split screens every ~1.70s with frame-locked cinema SFX.
"""
from __future__ import annotations

import base64
import datetime as dt
import html
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
import wave
from pathlib import Path

import requests
from playwright.sync_api import sync_playwright

from ..config import GEMINI_API_KEY, OUTPUT_DIR, ROOT

STUDIO_DIR = ROOT / "studio"
SFX_DIR = STUDIO_DIR / "public" / "dark_psych_sfx"
PUB_DIR = STUDIO_DIR / "public" / "dark_psych_2d"
OUT_BASE = OUTPUT_DIR / "rea_darkpsych"
DRIVE_VAULT = Path(r"D:\Harmis-Autonomous-OS\Drive_Vault\DarkPsych2D")

CAM_CYCLE = ["snap_zoom", "push_in", "pan_right", "whip_shake", "pull_out", "pan_left"]
SUBCUT_SFX_CYCLE = ["ae_swoosh.wav", "cam_zoom.mp3", "switch_click.mp3"]


def _run(cmd: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess:
    r = subprocess.run(cmd, cwd=str(cwd) if cwd else None, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"Command failed ({r.returncode}): {' '.join(cmd)}\n{r.stderr[-2500:]}\n{r.stdout[-1000:]}")
    return r


def _dur(path: Path) -> float:
    return float(
        _run([
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1", str(path),
        ]).stdout.strip()
    )


# =========================================================================
# 1. HUMAN STUDIO VOICE ENGINE (GEMINI 2.5 FLASH NATIVE AUDIO + CARTESIA)
# =========================================================================
GEMINI_TTS_MODELS = [
    "gemini-3.8-flash-tts",
    "gemini-3.8-flash-lite-tts",
    "gemini-3.1-flash-tts-preview",
    "gemini-2.5-flash-preview-tts",
    "gemini-2.5-pro-preview-tts",
]


def _gemini_act_take(lines: list[str], out_wav: Path, lang: str, voice_name: str = "Charon") -> bool:
    gkey = os.getenv("GEMINI_API_KEY") or GEMINI_API_KEY
    if not gkey:
        return False

    # Join as one flowing script separated by '...' breath cues so TTS never stops after paragraph 1!
    body_text = " ... ".join(ln.strip() for ln in lines)
    min_expected_sec = max(8.0, len(re.sub(r"\s+", "", body_text)) / 18.0)

    if lang == "hi":
        persona = (
            "Read the following Hindi dark-psychology documentary script verbatim in ONE complete, continuous studio take from start to finish.\n"
            "Voice persona: Intense, magnetic Indian male documentary narrator (like Core Mind) speaking close into a warm Shure SM7B mic. "
            "100% authentic Indian Hindi, rich chest warmth, crisp suspenseful pauses at '...', zero robotic tone. "
            "Read EVERY word from beginning to end without stopping early:\n\n"
            f"{body_text}"
        )
    else:
        persona = (
            "Read the following English dark-psychology documentary script verbatim in ONE complete, continuous studio take from start to finish.\n"
            "Voice persona: Calm, razor-sharp US documentary narrator (like EverythingProfessor & Lemmino) speaking close into a warm Shure SM7B mic. "
            "Deep intimate human baritone, natural breaths at '...', zero robotic cadence. "
            "Read EVERY word from beginning to end without stopping early:\n\n"
            f"{body_text}"
        )

    for model in GEMINI_TTS_MODELS:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={gkey}"
        try:
            r = requests.post(
                url,
                json={
                    "contents": [{"parts": [{"text": persona}]}],
                    "generationConfig": {
                        "responseModalities": ["AUDIO"],
                        "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice_name}}},
                    },
                },
                timeout=180,
            )
            if not r.ok:
                print(f"[voice:{model}] HTTP {r.status_code}: {r.text[:120]}", flush=True)
                time.sleep(2)
                continue
            cand = (r.json().get("candidates") or [{}])[0]
            parts = (cand.get("content") or {}).get("parts") or []
            if not parts or "inlineData" not in parts[0]:
                print(f"[voice:{model}] empty audio part, trying next model", flush=True)
                continue
            pcm = base64.b64decode(parts[0]["inlineData"]["data"])
            actual_sec = len(pcm) / (24000 * 2)
            if actual_sec < min_expected_sec * 0.58:
                print(f"[voice:{model}] truncated take ({actual_sec:.1f}s < {min_expected_sec*0.58:.1f}s), retrying next model!", flush=True)
                continue
            with wave.open(str(out_wav), "wb") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(24000)
                wf.writeframes(pcm)
            print(f"[voice:{model}] FULL HUMAN TAKE VERIFIED ({actual_sec:.1f}s, {len(pcm)//1024} KB)", flush=True)
            return True
        except Exception as exc:
            print(f"[voice:{model}] err: {str(exc)[:110]}", flush=True)
            time.sleep(2)
    return False


def _cartesia_act_take(lines: list[str], out_wav: Path, lang: str) -> bool:
    ckey = os.getenv("CARTESIA_API_KEY")
    cvid = os.getenv("CARTESIA_VOICE_ID")
    if not ckey or not cvid:
        return False
    r = requests.post(
        "https://api.cartesia.ai/tts/bytes",
        headers={"X-API-Key": ckey, "Cartesia-Version": "2025-04-16", "Content-Type": "application/json"},
        json={
            "model_id": "sonic-latest",
            "transcript": " ... ".join(ln.strip() for ln in lines),
            "voice": {"mode": "id", "id": cvid},
            "output_format": {"container": "wav", "encoding": "pcm_s16le", "sample_rate": 44100},
            "language": "hi" if lang == "hi" else "en",
        },
        timeout=90,
    )
    if r.ok and len(r.content) > 16000:
        out_wav.write_bytes(r.content)
        return True
    print(f"[voice:cartesia] HTTP {r.status_code}: {r.text[:140]}", flush=True)
    return False


def _polish_act_wav(raw_wav: Path, clean_wav: Path) -> float:
    """Tighten dead pauses >0.32s down to crisp 0.22s human breaths + apply warm Shure SM7B EQ."""
    _run([
        "ffmpeg", "-y", "-v", "error", "-i", str(raw_wav),
        "-af",
        "silenceremove=start_periods=1:start_duration=0.02:start_threshold=-42dB:"
        "stop_periods=-1:stop_duration=0.26:stop_threshold=-40dB,"
        "areverse,silenceremove=start_periods=1:start_duration=0.03:start_threshold=-42dB,areverse,"
        "highpass=f=75,"
        "equalizer=f=165:t=q:w=1.0:g=2.4,"
        "equalizer=f=410:t=q:w=1.2:g=-1.8,"
        "equalizer=f=3050:t=q:w=1.2:g=2.1,"
        "equalizer=f=7600:t=q:w=2.0:g=-1.4,"
        "acompressor=threshold=-17dB:ratio=2.5:attack=8:release=130:makeup=2.2,"
        "afade=t=in:st=0:d=0.02",
        "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(clean_wav),
    ])
    return _dur(clean_wav)


def _align_act_beats(act_beats: list[dict], wav_path: Path, start_offset: float) -> list[tuple[float, float]]:
    """Snap beat cut points inside a continuous studio act to real speech breath valleys."""
    total = _dur(wav_path)
    res = subprocess.run(
        ["ffmpeg", "-i", str(wav_path), "-af", "silencedetect=noise=-34dB:d=0.14", "-f", "null", "-"],
        capture_output=True, text=True,
    )
    s_starts = [float(x) for x in re.findall(r"silence_start:\s*([0-9.]+)", res.stderr)]
    s_ends = [float(x) for x in re.findall(r"silence_end:\s*([0-9.]+)", res.stderr)]
    mids = [(a + b) / 2.0 for a, b in zip(s_starts, s_ends) if 0.45 < (a + b) / 2.0 < total - 0.45]

    weights = [max(6, len(re.sub(r"[\s,।.!?—\-:;\"'()]+", "", b["vo"]))) for b in act_beats]
    tot_w = sum(weights)
    ideal = []
    acc = 0.0
    for w in weights[:-1]:
        acc += w
        ideal.append(total * (acc / tot_w))

    snapped = []
    used = set()
    for ic in ideal:
        best_idx, best_val, best_dist = None, None, 1.05
        for idx, pm in enumerate(mids):
            if idx in used:
                continue
            dist = abs(pm - ic)
            prev = snapped[-1] if snapped else 0.0
            if dist < best_dist and pm > prev + 1.1:
                best_idx, best_val, best_dist = idx, pm, dist
        if best_idx is not None and best_val is not None:
            used.add(best_idx)
            snapped.append(best_val)
        else:
            snapped.append(ic)

    pts = [0.0] + snapped + [total]
    return [(round(start_offset + pts[i], 3), round(start_offset + pts[i + 1], 3)) for i in range(len(act_beats))]


def synthesize_human_acts(beats: list[dict], work: Path, lang: str, force_regen: bool = False) -> tuple[Path, list[tuple[float, float]]]:
    """Synthesize all beats in 3 seamless human studio acts (7 beats/act), stitch with 0.16s studio breaths, and return full narration WAV + exact (start, end) per beat."""
    chunks = [beats[0:7], beats[7:14], beats[14:]]
    act_wavs: list[Path] = []
    all_ranges: list[tuple[float, float]] = []
    cursor = 0.18
    lead_sil = work / "sil_lead.wav"
    act_gap_s = 0.18
    gap_sil = work / "sil_act_gap.wav"
    tail_sil = work / "sil_tail.wav"

    _run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", "0.18", "-c:a", "pcm_s16le", str(lead_sil)])
    _run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", f"{act_gap_s:.2f}", "-c:a", "pcm_s16le", str(gap_sil)])
    _run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", "0.65", "-c:a", "pcm_s16le", str(tail_sil)])

    concat_parts = [lead_sil]
    for idx, grp in enumerate(chunks, 1):
        if not grp:
            continue
        raw_w = work / f"act_{idx}_raw.wav"
        clean_w = work / f"act_{idx}_clean.wav"
        lines = [b["vo"] for b in grp]
        min_bytes = int(max(8.0, len(re.sub(r"\s+", "", "".join(lines))) / 18.0) * 0.58 * 48000)
        if not (raw_w.exists() and raw_w.stat().st_size >= min_bytes and not force_regen):
            if idx > 1:
                time.sleep(6)  # smooth spacing for Gemini TTS RPM safety
            ok = _gemini_act_take(lines, raw_w, lang=lang, voice_name="Charon")
            if not ok:
                ok = _cartesia_act_take(lines, raw_w, lang=lang)
            if not ok:
                raise RuntimeError(f"Human voice API failed on Act {idx} ({lang}) — refusing robotic fallback!")
            print(f"[voice:{lang}] Act {idx}/3 HUMAN STUDIO TAKE OK ({raw_w.stat().st_size//1024} KB)", flush=True)
        else:
            print(f"[voice:{lang}] Reusing verified human Act {idx}/3 ({raw_w.name})", flush=True)

        d_act = _polish_act_wav(raw_w, clean_w)
        act_ranges = _align_act_beats(grp, clean_w, cursor)
        all_ranges.extend(act_ranges)
        act_wavs.append(clean_w)
        concat_parts.append(clean_w)
        cursor += d_act
        if idx < len(chunks):
            concat_parts.append(gap_sil)
            cursor += act_gap_s

    concat_parts.append(tail_sil)
    concat_txt = work / "narration_concat.txt"
    concat_txt.write_text("\n".join(f"file '{p.resolve().as_posix()}'" for p in concat_parts), encoding="utf-8")
    narration_wav = work / "narration_human.wav"
    _run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-c", "copy", str(narration_wav)])
    return narration_wav, all_ranges


# =========================================================================
# 2. <= 1.8s SUB-CUT BUILDER + EARS-VERIFIED DARK CINEMA AUDIO MIXER
# =========================================================================
def _inject_subshots_and_sfx(beats: list[dict], ranges: list[tuple[float, float]]) -> tuple[list[dict], list[tuple[str, float, float]]]:
    """Guarantee a visual frame/angle change every ~1.70s AND lock every cut/reveal to an auditioned cinema SFX."""
    timed_beats: list[dict] = []
    sfx_events: list[tuple[str, float, float]] = []

    for idx, (b, (t0, t1)) in enumerate(zip(beats, ranges)):
        dur = max(0.5, round(t1 - t0, 3))
        bt = {k: v for k, v in b.items() if k not in ("sfx", "chapter", "panelPool", "splitPair")}
        bt["start"] = t0
        bt["end"] = t1

        # Build <=1.75s subShots across this beat!
        pool: list[str] = b.get("panelPool") or [b["image"]]
        split_pair: tuple[str, str] | None = b.get("splitPair")
        tags: list[str] = b.get("forensicTags") or [
            f"SHOT {idx+1:02d}A • HOOK",
            f"SHOT {idx+1:02d}B • MICRO-TELL",
            f"SHOT {idx+1:02d}C • MIND LOCK",
            f"SHOT {idx+1:02d}D • EVIDENCE",
        ]
        n_subs = max(1, int(math.ceil(dur / 1.72)))
        step = dur / n_subs
        subs = []
        for s_i in range(n_subs):
            off = round(s_i * step, 3)
            img = pool[s_i % len(pool)]
            sub_obj: dict = {
                "offset": off,
                "image": img,
                "camera": CAM_CYCLE[(idx * 3 + s_i) % len(CAM_CYCLE)],
                "flash": (s_i > 0) or bool(b.get("glitchIn")),
                "tag": tags[s_i % len(tags)],
            }
            # On middle sub-cut, trigger dramatic 2-panel graphic-novel split-screen if configured!
            if split_pair and s_i == 1:
                sub_obj["image"] = split_pair[0]
                sub_obj["splitImage"] = split_pair[1]
            subs.append(sub_obj)
            # Lock subtle crisp transition SFX onto every internal sub-cut!
            if s_i > 0:
                sc_sfx = SUBCUT_SFX_CYCLE[(idx + s_i) % len(SUBCUT_SFX_CYCLE)]
                sfx_events.append((sc_sfx, round(t0 + off, 3), 0.11))

        bt["subShots"] = subs

        # Beat-entry primary transition / impact SFX
        if idx == 0:
            sfx_events.append(("whoosh_deep.mp3", max(0.0, t0 - 0.08), 0.48))
            sfx_events.append(("impact_boom.mp3", t0 + 0.02, 0.42))
        elif b["mode"] == "trick_card":
            sfx_events.append(("impact_boom.mp3", max(0.0, t0 - 0.04), 0.46))
            sfx_events.append(("pro_shutter.mp3", t0 + 0.18, 0.30))
        elif b["mode"] == "power_flip":
            sfx_events.append(("hit_punch.mp3", max(0.0, t0 - 0.06), 0.44))
        elif b["mode"] == "choice_trap_ui":
            sfx_events.append(("stomp.mp3", t0 + 0.04, 0.36))
            sfx_events.append(("card_deal.mp3", t0 + 0.35, 0.32))
        else:
            sfx_events.append(("ae_trans_swoosh.wav", max(0.0, t0 - 0.10), 0.28))

        # Mode-specific internal choreography SFX
        if b["mode"] == "dialogue_drama":
            r_delay = min(dur * 0.52, float(b.get("rightDelay", 2.0)))
            bt["rightDelay"] = round(r_delay, 2)
            sfx_events.append(("card_deal.mp3", t0 + 0.12, 0.32))
            sfx_events.append(("card_deal.mp3", t0 + r_delay, 0.34))

        if b["mode"] == "silence_timer":
            for tk in (0.45, 1.35, 2.25):
                if tk < dur - 0.2:
                    sfx_events.append(("pro_clock_tick.mp3", t0 + tk, 0.38))

        if b["mode"] == "interactive_trap":
            rev_off = round(dur * 0.60, 2)
            bt["revealOffset"] = rev_off
            for tk in (max(0.25, rev_off - 2.4), max(0.55, rev_off - 1.6), max(0.85, rev_off - 0.8)):
                sfx_events.append(("pro_clock_tick.mp3", t0 + tk, 0.40))
            sfx_events.append(("whoosh_swirl.mp3", t0 + max(0.1, rev_off - 0.55), 0.34))
            sfx_events.append(("hit_punch.mp3", t0 + rev_off, 0.50))

        for custom_sf, custom_off, custom_vol in b.get("sfx", []):
            sfx_events.append((custom_sf, round(t0 + custom_off, 3), custom_vol))

        timed_beats.append(bt)

    return timed_beats, sfx_events


def mix_dark_cinema_master(work: Path, narration_wav: Path, total_dur: float, sfx_events: list[tuple[str, float, float]]) -> Path:
    """Mix human studio narration + haunting minor-key piano + sub-bass drone + frame-locked cinema SFX -> -14.0 LUFS."""
    bgm_piano = SFX_DIR / "bgm_dark_piano.mp3"
    bgm_drone = SFX_DIR / "bgm_sub_drone.wav"
    if not bgm_piano.exists():
        raise FileNotFoundError(f"Missing verified dark piano BGM: {bgm_piano}")

    # Render clean SFX bus first so FFmpeg input count stays compact and fast
    sfx_bus = work / "sfx_bus_v3.wav"
    valid_sfx = [(SFX_DIR / fn, max(0.0, t), g) for fn, t, g in sfx_events if (SFX_DIR / fn).exists() and t < total_dur - 0.08]
    inputs = ["-f", "lavfi", "-t", f"{total_dur:.3f}", "-i", "anullsrc=r=48000:cl=stereo"]
    parts = []
    labels = ["[0:a]"]
    for i, (fp, t_s, vol) in enumerate(valid_sfx, 1):
        inputs.extend(["-i", str(fp)])
        ms = int(round(t_s * 1000))
        lbl = f"[s{i}]"
        parts.append(
            f"[{i}:a]aformat=sample_rates=48000:channel_layouts=stereo,"
            f"volume={vol:.3f},adelay={ms}|{ms},apad=whole_dur={total_dur:.3f},atrim=0:{total_dur:.3f}{lbl};"
        )
        labels.append(lbl)

    sfx_graph = "".join(parts) + "".join(labels) + f"amix=inputs={len(labels)}:duration=first:normalize=0,alimiter=limit=0.85:level=disabled[sbus]"
    _run(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", sfx_graph, "-map", "[sbus]", "-c:a", "pcm_s16le", str(sfx_bus)])

    fade_st = max(0.5, total_dur - 1.8)
    mix_inputs = [
        "-i", str(narration_wav),
        "-i", str(sfx_bus),
        "-stream_loop", "-1", "-i", str(bgm_piano),
        "-stream_loop", "-1", "-i", str(bgm_drone),
    ]
    graph = (
        f"[0:a]aformat=sample_rates=48000:channel_layouts=stereo,apad=whole_dur={total_dur:.3f},atrim=0:{total_dur:.3f},asplit=2[v][vk];"
        f"[1:a]aformat=sample_rates=48000:channel_layouts=stereo,atrim=0:{total_dur:.3f}[sfx];"
        f"[2:a]atrim=0:{total_dur:.3f},asetpts=PTS-STARTPTS,aformat=sample_rates=48000:channel_layouts=stereo,"
        f"highpass=f=65,lowpass=f=9500,equalizer=f=2600:t=q:w=1.3:g=-5.0,"
        f"afade=t=in:d=0.6,afade=t=out:st={fade_st:.3f}:d=1.7,volume=-14.5dB[mp];"
        f"[3:a]atrim=0:{total_dur:.3f},asetpts=PTS-STARTPTS,aformat=sample_rates=48000:channel_layouts=stereo,"
        f"lowpass=f=160,afade=t=in:d=0.9,afade=t=out:st={fade_st:.3f}:d=1.7,volume=-24.0dB[mdrone];"
        "[mp][mdrone]amix=inputs=2:duration=first:normalize=0[mbed];"
        "[mbed][vk]sidechaincompress=threshold=0.020:ratio=4.2:attack=18:release=360:makeup=1.0:knee=4[mduck];"
        "[v][sfx][mduck]amix=inputs=3:duration=first:normalize=0,alimiter=limit=0.92:level=disabled"
    )
    r1 = _run(["ffmpeg", "-v", "info", "-y", *mix_inputs, "-filter_complex", graph + ",loudnorm=I=-14.0:TP=-1.4:LRA=8:print_format=json", "-f", "null", "-"])
    m = json.loads(re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r1.stderr, re.S).group(0))
    ln = (
        f"loudnorm=I=-14.0:TP=-1.4:LRA=8:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
        f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true"
    )
    master_m4a = work / "master_audio.m4a"
    _run([
        "ffmpeg", "-v", "error", "-y", *mix_inputs,
        "-filter_complex", graph + "," + ln + ",aresample=48000",
        "-c:a", "aac", "-b:a", "224k", str(master_m4a),
    ])
    # Also export a 35s MP3 preview for mandatory human-ear QA via read_file!
    _run(["ffmpeg", "-y", "-v", "error", "-i", str(master_m4a), "-t", "35", "-b:a", "128k", str(work / "qa_preview_35s.mp3")])
    print(f"[darkpsych:v3:audio] {master_m4a} ({_dur(master_m4a):.2f}s, {m['input_i']} -> -14.0 LUFS)", flush=True)
    return master_m4a


# =========================================================================
# 3. DUAL-LANGUAGE SCRIPTS (100% AUTHENTIC DEVANAGARI HINDI + US ENGLISH)
# =========================================================================
def build_script(lang: str) -> dict:
    if lang == "hi":
        return {
            "folder": "hindi_master",
            "title": "5 Dark Psychology Tricks जिनसे लोग चुपचाप आपका दिमाग़ कंट्रोल करते हैं (2D Breakdown)",
            "thumb_kicker": "5 DARK PSYCHOLOGY TRICKS",
            "thumb_line1": "दिमाग़ कंट्रोल",
            "thumb_line2": "कैसे करते हैं?",
            "thumb_sub": "बचने के 5 असली तरीके • 2D EXPLAINED",
            "tags": [
                "dark psychology hindi",
                "manipulation tricks in hindi",
                "human psychology facts hindi",
                "how to read anyone in hindi",
                "gaslighting explained hindi",
                "2d animation hindi",
                "core mind style hindi",
                "psychology self defense hindi",
            ],
            "pinned_comment": "Comment करो \"SHIELD\" — इस वीडियो की पाँचों Dark Psychology Tricks और उनके exact 1-line जवाब की चीट-शीट यहीं रिप्लाई में मिल जाएगी! और सच बताना: 3-Second Test में क्या तुमने सही ऑप्शन (B) पकड़ा था?",
            "beats": [
                {
                    "id": 1,
                    "mode": "word_flash_drama",
                    "image": "dark_psych_2d/dp_01.jpg",
                    "panelPool": ["dark_psych_2d/dp_01.jpg", "dark_psych_2d/dp_18.jpg", "dark_psych_2d/dp_16.jpg"],
                    "splitPair": ("dark_psych_2d/dp_01.jpg", "dark_psych_2d/dp_17.jpg"),
                    "glitchIn": True,
                    "kicker": "PROOF-FIRST PSYCHOLOGY",
                    "headline": "सोचो... तुम्हारा फ़ैसला किसका है?",
                    "subline": "बिना आवाज़ उठाए दिमाग़ मोड़ने का खेल",
                    "flashWords": ["FAKE CHOICE", "GASLIGHT", "SILENCE", "GUILT TRAP"],
                    "chapter": "Cold Open: The Invisible Strings",
                    "vo": "सोचो... अगर कोई बिना आवाज़ उठाए, सिर्फ़ एक शांत से सवाल से तुम्हारा दिमाग़ अपने हिसाब से मोड़ दे?",
                    "caption": "सोचो... सिर्फ़ एक शांत सवाल से कोई तुम्हारा दिमाग़ मोड़ दे?",
                },
                {
                    "id": 2,
                    "mode": "badge_wheel",
                    "image": "dark_psych_2d/dp_14.jpg",
                    "panelPool": ["dark_psych_2d/dp_14.jpg", "dark_psych_2d/dp_21.jpg", "dark_psych_2d/dp_02.jpg"],
                    "glitchIn": True,
                    "kicker": "DARK PSYCHOLOGY DECODED",
                    "headline": "5 HIDDEN MIND TRAPS",
                    "badges": ["#1 CHOICE TRAP", "#2 GASLIGHTING", "#3 SILENT STARE", "#4 GUILT HOOK", "#5 LOVE MASK"],
                    "vo": "बॉस से बात मनवानी हो, दोस्त से हाँ बुलवानी हो, या किसी को खुद की ही याददाश्त पर शक करवाना हो — चालाक लोग रोज़ इन पाँच डार्क साइकोलॉजी ट्रिक्स का इस्तेमाल करते हैं।",
                    "caption": "चालाक लोग रोज़ इन 5 डार्क साइकोलॉजी ट्रिक्स का इस्तेमाल करते हैं।",
                },
                {
                    "id": 3,
                    "mode": "kinetic_noir",
                    "image": "dark_psych_2d/dp_23.jpg",
                    "panelPool": ["dark_psych_2d/dp_23.jpg", "dark_psych_2d/dp_11.jpg"],
                    "kicker": "MENTAL SELF-DEFENSE",
                    "headline": "हर जाल का 1-लाइन तोड़",
                    "subline": "ध्यान से देखना — चौथी ट्रिक सबसे ख़तरनाक है",
                    "vo": "ये कोई जादू नहीं, तुम्हारे दिमाग़ के ब्लाइंड-स्पॉट्स का खेल है। और आज तुम इन पाँचों जाल को एक सेकंड में तोड़ना सीखोगे।",
                    "caption": "आज तुम इन पाँचों जाल को 1 सेकंड में तोड़ना सीखोगे।",
                },
                {
                    "id": 4,
                    "mode": "trick_card",
                    "image": "dark_psych_2d/dp_04.jpg",
                    "panelPool": ["dark_psych_2d/dp_04.jpg", "dark_psych_2d/dp_17.jpg"],
                    "glitchIn": True,
                    "trickNum": "TRICK #01",
                    "trickName": "ILLUSION OF CHOICE",
                    "trickTag": "नकली आज़ादी का जाल",
                    "chapter": "Trick #1: Illusion of Choice",
                    "vo": "ट्रिक नंबर एक — इल्यूज़न ऑफ़ चॉइस, यानी नकली आज़ादी का जाल।",
                    "caption": "ट्रिक #1 — Illusion of Choice (नकली आज़ादी का जाल)",
                },
                {
                    "id": 5,
                    "mode": "dialogue_drama",
                    "image": "dark_psych_2d/dp_05.jpg",
                    "panelPool": ["dark_psych_2d/dp_05.jpg", "dark_psych_2d/dp_17.jpg", "dark_psych_2d/dp_09.jpg"],
                    "splitPair": ("dark_psych_2d/dp_17.jpg", "dark_psych_2d/dp_09.jpg"),
                    "leftBubble": "“ये प्रोजेक्ट आज रात पूरा करोगे, या कल सुबह 6 बजे?”",
                    "rightBubble": "“अम्म... ठीक है, कल सुबह 6 बजे कर दूँगा।”",
                    "rightDelay": 2.3,
                    "vo": "शातिर इंसान कभी सीधा हुक्म नहीं देता। वो पूछता है — ये प्रोजेक्ट आज रात पूरा करोगे, या कल सुबह छह बजे? और तुम बिना सोचे बोल देते हो — ठीक है, कल सुबह कर दूँगा।",
                    "caption": "आज रात या कल सुबह 6 बजे? तुम बिना सोचे फँस गए!",
                },
                {
                    "id": 6,
                    "mode": "choice_trap_ui",
                    "image": "dark_psych_2d/dp_04.jpg",
                    "panelPool": ["dark_psych_2d/dp_04.jpg", "dark_psych_2d/dp_18.jpg", "dark_psych_2d/dp_02.jpg"],
                    "glitchIn": True,
                    "choiceA": "आज रात काम करो",
                    "choiceB": "कल सुबह 6 बजे काम करो",
                    "trapFooter": "दोनों दरवाज़े = मैनिपुलेटर की जीत!",
                    "vo": "ध्यान से देखो! दरवाज़ा ए भी उसका फ़ायदा, दरवाज़ा बी भी उसका फ़ायदा। उसने तुम्हारा 'ना' बोलने का अधिकार चुपचाप गायब कर दिया!",
                    "caption": "दोनों दरवाज़े उसके — तुम्हारा 'ना' चुपचाप गायब कर दिया!",
                },
                {
                    "id": 7,
                    "mode": "power_flip",
                    "image": "dark_psych_2d/dp_13.jpg",
                    "panelPool": ["dark_psych_2d/dp_13.jpg", "dark_psych_2d/dp_24.jpg"],
                    "glitchIn": True,
                    "kicker": "COUNTER-MOVE #01",
                    "afterLabel": "CONTROL",
                    "counterPhrase": "“इन दोनों में से कोई नहीं — मैं शुक्रवार को शेड्यूल देखकर बताऊँगा।”",
                    "vo": "इसका तोड़? उसके दिए दोनों दरवाज़े ठुकरा दो। शांत आवाज़ में बोलो — इन दोनों में से कोई नहीं, मैं शुक्रवार को देखकर बताऊँगा। खेल वहीं ख़त्म।",
                    "caption": "दोनों ठुकराओ — “मैं शुक्रवार को देखकर बताऊँगा।”",
                },
                {
                    "id": 8,
                    "mode": "trick_card",
                    "image": "dark_psych_2d/dp_06.jpg",
                    "panelPool": ["dark_psych_2d/dp_06.jpg", "dark_psych_2d/dp_07.jpg"],
                    "glitchIn": True,
                    "trickNum": "TRICK #02",
                    "trickName": "REALITY GASLIGHTING",
                    "trickTag": "याददाश्त और सच को धुँधला करना",
                    "chapter": "Trick #2: Reality Gaslighting",
                    "vo": "ट्रिक नंबर दो — रियलिटी गैसलाइटिंग।",
                    "caption": "ट्रिक #2 — Reality Gaslighting (सच को धुँधला करना)",
                },
                {
                    "id": 9,
                    "mode": "dialogue_drama",
                    "image": "dark_psych_2d/dp_06.jpg",
                    "panelPool": ["dark_psych_2d/dp_06.jpg", "dark_psych_2d/dp_17.jpg", "dark_psych_2d/dp_07.jpg"],
                    "splitPair": ("dark_psych_2d/dp_06.jpg", "dark_psych_2d/dp_07.jpg"),
                    "leftBubble": "“मैंने ऐसा कभी नहीं कहा... तुम हमेशा ज़्यादा सोचते हो!”",
                    "rightBubble": "“शायद... मेरी ही ग़लती होगी, सॉरी।”",
                    "rightDelay": 2.2,
                    "vo": "तुम्हें बात साफ़ याद है, फिर भी सामने वाला मुस्कुराकर कहता है — मैंने ऐसा कभी नहीं कहा, तुम हर बात को ज़्यादा सोचते हो। और धीरे-धीरे तुम खुद से ही माफ़ी माँगने लगते हो।",
                    "caption": "“तुम ज़्यादा सोचते हो” — और तुम खुद पर शक करने लगते हो।",
                },
                {
                    "id": 10,
                    "mode": "trio_escalator",
                    "image": "dark_psych_2d/dp_07.jpg",
                    "panelPool": ["dark_psych_2d/dp_07.jpg", "dark_psych_2d/dp_18.jpg", "dark_psych_2d/dp_12.jpg"],
                    "trioWords": ["CONFUSION", "SELF-DOUBT", "TOTAL CONTROL"],
                    "vo": "गैसलाइटिंग हमेशा तीन कदमों में काम करती है — पहले कन्फ़्यूज़न, फिर खुद पर शक, और आख़िर में पूरा कंट्रोल। इसे तोड़ने के लिए बहस मत करो, सबूत लिखकर रखो और एक लाइन बोलो — मुझे अपनी याददाश्त पर पूरा भरोसा है।",
                    "caption": "Confusion → Self-Doubt → Control. सबूत लिखकर रखो!",
                },
                {
                    "id": 11,
                    "mode": "word_flash_drama",
                    "image": "dark_psych_2d/dp_21.jpg",
                    "panelPool": ["dark_psych_2d/dp_21.jpg", "dark_psych_2d/dp_01.jpg"],
                    "glitchIn": True,
                    "kicker": "WAIT • OPEN LOOP WARNING",
                    "headline": "लेकिन रुकना — ट्रिक #4 सबसे ख़तरनाक है!",
                    "subline": "क्योंकि इसे दुश्मन नहीं... तुम्हारे अपने लोग इस्तेमाल करते हैं",
                    "flashWords": ["CLOSE PEOPLE", "EMOTIONAL DEBT", "STAY SHARP"],
                    "vo": "लेकिन रुकना — आगे आने वाली चौथी ट्रिक इस लिस्ट में सबसे ख़तरनाक है, क्योंकि उसे दुश्मन नहीं... तुम्हारे सबसे क़रीबी लोग इस्तेमाल करते हैं।",
                    "caption": "रुकना — चौथी ट्रिक तुम्हारे सबसे क़रीबी लोग इस्तेमाल करते हैं!",
                },
                {
                    "id": 12,
                    "mode": "interactive_trap",
                    "image": "dark_psych_2d/dp_19.jpg",
                    "panelPool": ["dark_psych_2d/dp_19.jpg", "dark_psych_2d/dp_10.jpg", "dark_psych_2d/dp_23.jpg"],
                    "question": "“मैंने तुम्हारे लिए इतना कुछ किया, और तुम एक छोटा सा काम नहीं कर सकते?” — ये कौन सी ट्रिक है?",
                    "options": ["सच्ची दोस्ती (Genuine Care)", "Weaponized Guilt-Tripping", "सीधी बातचीत (Fair Logic)"],
                    "correctIdx": 1,
                    "stampText": "EXPOSED!",
                    "chapter": "Live 3-Second Manipulation Test",
                    "vo": "उससे पहले तीन सेकंड का लाइव टेस्ट! अगर कोई बोले — मैंने तुम्हारे लिए इतना किया, और तुम एक छोटा काम नहीं कर सकते? पकड़ो कौन सी ट्रिक है... तीन, दो, एक — बिल्कुल सही, ऑप्शन बी, वेपनाइज़्ड गिल्ट-ट्रिपिंग!",
                    "caption": "3-Second Test: क्या तुमने सही ऑप्शन B पकड़ा?",
                },
                {
                    "id": 13,
                    "mode": "trick_card",
                    "image": "dark_psych_2d/dp_08.jpg",
                    "panelPool": ["dark_psych_2d/dp_08.jpg", "dark_psych_2d/dp_20.jpg"],
                    "glitchIn": True,
                    "trickNum": "TRICK #03",
                    "trickName": "THE 3-SECOND SILENT STARE",
                    "trickTag": "ख़ामोशी का दबाव",
                    "chapter": "Trick #3: The 3-Second Silent Stare",
                    "vo": "ट्रिक नंबर तीन — द थ्री सेकंड साइलेंट स्टेयर।",
                    "caption": "ट्रिक #3 — 3-Second Silent Stare (ख़ामोशी का दबाव)",
                },
                {
                    "id": 14,
                    "mode": "silence_timer",
                    "image": "dark_psych_2d/dp_08.jpg",
                    "panelPool": ["dark_psych_2d/dp_08.jpg", "dark_psych_2d/dp_20.jpg", "dark_psych_2d/dp_09.jpg"],
                    "splitPair": ("dark_psych_2d/dp_08.jpg", "dark_psych_2d/dp_20.jpg"),
                    "timerLabel": "SILENCE PRESSURE",
                    "vo": "जब कोई तुमसे झूठ बोले या अजीब माँग रखे, तो कुछ मत बोलो। बस चार सेकंड शांत रहकर उसकी आँखों में देखो। सन्नाटे की घबराहट में वो खुद सच उगल देगा!",
                    "caption": "4 सेकंड शांत रहकर आँखों में देखो — झूठ खुद बाहर आएगा!",
                },
                {
                    "id": 15,
                    "mode": "trick_card",
                    "image": "dark_psych_2d/dp_10.jpg",
                    "panelPool": ["dark_psych_2d/dp_10.jpg", "dark_psych_2d/dp_18.jpg"],
                    "glitchIn": True,
                    "trickNum": "TRICK #04",
                    "trickName": "THE HIDDEN GUILT HOOK",
                    "trickTag": "अहसान के बदले गुलामी",
                    "chapter": "Trick #4: Hidden Guilt Hook",
                    "vo": "अब वो चौथी सबसे ख़तरनाक ट्रिक — द हिडन गिल्ट हुक।",
                    "caption": "ट्रिक #4 — Hidden Guilt Hook (अहसान का जाल)",
                },
                {
                    "id": 16,
                    "mode": "kinetic_noir",
                    "image": "dark_psych_2d/dp_19.jpg",
                    "panelPool": ["dark_psych_2d/dp_19.jpg", "dark_psych_2d/dp_10.jpg", "dark_psych_2d/dp_18.jpg"],
                    "kicker": "EMOTIONAL DEBT TRAP",
                    "headline": "छोटा अहसान → बड़ा क़र्ज़",
                    "subline": "वो मदद इसलिए करते हैं ताकि बाद में तुम्हें 'ना' न बोलने दें",
                    "vo": "कुछ लोग बिना माँगे तुम्हारी छोटी सी मदद करते हैं, और फिर महीनों तक उस एक अहसान को हथियार बनाकर तुमसे बड़े-बड़े काम निकलवाते हैं।",
                    "caption": "छोटा अहसान याद दिलाकर महीनों तक तुम्हारा इस्तेमाल करते हैं।",
                },
                {
                    "id": 17,
                    "mode": "power_flip",
                    "image": "dark_psych_2d/dp_13.jpg",
                    "panelPool": ["dark_psych_2d/dp_13.jpg", "dark_psych_2d/dp_23.jpg"],
                    "glitchIn": True,
                    "kicker": "COUNTER-MOVE #04",
                    "afterLabel": "STRINGS CUT",
                    "counterPhrase": "“तुम्हारी मदद की मैं क़द्र करता हूँ — पर इस काम के लिए मैं अभी उपलब्ध नहीं हूँ।”",
                    "vo": "इसे एक लाइन में तोड़ो — तुम्हारी मदद की मैं क़द्र करता हूँ, पर इस काम के लिए मैं अभी उपलब्ध नहीं हूँ। शराफ़त भी रही, और बाउंड्री भी नहीं टूटी!",
                    "caption": "मदद की क़द्र करो, पर अपनी बाउंड्री कभी मत तोड़ो!",
                },
                {
                    "id": 18,
                    "mode": "trick_card",
                    "image": "dark_psych_2d/dp_03.jpg",
                    "panelPool": ["dark_psych_2d/dp_03.jpg", "dark_psych_2d/dp_22.jpg"],
                    "glitchIn": True,
                    "trickNum": "TRICK #05",
                    "trickName": "LOVE-BOMBING MASK",
                    "trickTag": "हद से ज़्यादा तारीफ़ = ख़तरे की घंटी",
                    "chapter": "Trick #5: Love-Bombing Mask",
                    "vo": "और पाँचवीं ट्रिक — लव बॉम्बिंग मास्क।",
                    "caption": "ट्रिक #5 — Love-Bombing Mask (झूठी तारीफ़ का मुखौटा)",
                },
                {
                    "id": 19,
                    "mode": "kinetic_noir",
                    "image": "dark_psych_2d/dp_22.jpg",
                    "panelPool": ["dark_psych_2d/dp_22.jpg", "dark_psych_2d/dp_03.jpg", "dark_psych_2d/dp_11.jpg"],
                    "splitPair": ("dark_psych_2d/dp_03.jpg", "dark_psych_2d/dp_22.jpg"),
                    "kicker": "SPOT THE MASK",
                    "headline": "शब्दों को नहीं — पैटर्न को देखो",
                    "subline": "जो पहले दिन सर पर बिठाता है, वही सबसे तेज़ गिराता है",
                    "vo": "अगर कोई पहले ही हफ़्ते में तुम्हारी हद से ज़्यादा तारीफ़ करे और तुम्हें सबसे ख़ास बताए, तो सावधान हो जाओ। शब्दों पर नहीं, तीन हफ़्ते के व्यवहार पर भरोसा करो।",
                    "caption": "मीठे शब्दों पर नहीं — 3 हफ़्ते के असली पैटर्न पर भरोसा करो!",
                },
                {
                    "id": 20,
                    "mode": "badge_wheel",
                    "image": "dark_psych_2d/dp_24.jpg",
                    "panelPool": ["dark_psych_2d/dp_24.jpg", "dark_psych_2d/dp_23.jpg", "dark_psych_2d/dp_15.jpg"],
                    "glitchIn": True,
                    "kicker": "MIND SHIELD ACTIVATED • COMMENT 'SHIELD'",
                    "headline": "अब तुम्हारा दिमाग़ कोई हैक नहीं कर सकता",
                    "badges": ["PAUSE 3s", "WRITE FACTS", "HOLD STARE", "GUARD BOUNDARY", "WATCH PATTERN"],
                    "chapter": "Your 5-Rule Mental Shield",
                    "vo": "याद रखो — डार्क साइकोलॉजी जानने का मक़सद किसी को फँसाना नहीं, अपनी ढाल बनाना है। अगर इन पाँचों जवाबों की चीट-शीट चाहिए तो नीचे SHIELD कमेंट करो, और अगले एपिसोड के लिए अभी सब्सक्राइब करो!",
                    "caption": "नीचे SHIELD कमेंट करो और चैनल को अभी SUBSCRIBE करो!",
                },
            ],
        }

    return {
        "folder": "english_master",
        "title": "5 Dark Psychology Tricks People Secretly Use on You (And How to Break Them)",
        "thumb_kicker": "5 DARK PSYCHOLOGY TRICKS",
        "thumb_line1": "THEY CONTROL",
        "thumb_line2": "YOUR MIND",
        "thumb_sub": "AND HOW TO BREAK EVERY ONE • 2D EXPLAINED",
        "tags": [
            "dark psychology tricks",
            "manipulation techniques explained",
            "how to spot manipulation",
            "gaslighting explained",
            "psychology 2d animation",
            "how to read anyone",
            "dark psychology defense",
            "animated psychology documentary",
        ],
        "pinned_comment": "Comment \"SHIELD\" below and I'll reply with the complete 5-Trick Anti-Manipulation Counter-Script Cheat-Sheet! Be honest — did you catch Option B before the 3-second timer hit zero?",
        "beats": [
            {
                "id": 1,
                "mode": "word_flash_drama",
                "image": "dark_psych_2d/dp_01.jpg",
                "panelPool": ["dark_psych_2d/dp_01.jpg", "dark_psych_2d/dp_18.jpg", "dark_psych_2d/dp_16.jpg"],
                "splitPair": ("dark_psych_2d/dp_01.jpg", "dark_psych_2d/dp_17.jpg"),
                "glitchIn": True,
                "kicker": "PROOF-FIRST PSYCHOLOGY",
                "headline": "MANIPULATION.",
                "subline": "How people rewrite your choices without raising their voice",
                "flashWords": ["FAKE CHOICE", "GASLIGHT", "SILENCE", "GUILT HOOK"],
                "chapter": "Cold Open: Invisible Manipulation",
                "vo": "Manipulation. Everyone thinks they'd spot it instantly, until someone quietly rewrites their choices without raising their voice.",
                "caption": "Manipulation — rewriting your choices without raising a voice.",
            },
            {
                "id": 2,
                "mode": "badge_wheel",
                "image": "dark_psych_2d/dp_14.jpg",
                "panelPool": ["dark_psych_2d/dp_14.jpg", "dark_psych_2d/dp_21.jpg", "dark_psych_2d/dp_02.jpg"],
                "glitchIn": True,
                "kicker": "DARK PSYCHOLOGY DECODED",
                "headline": "5 COVERT MIND TRAPS",
                "badges": ["#1 CHOICE TRAP", "#2 GASLIGHTING", "#3 SILENT STARE", "#4 GUILT HOOK", "#5 LOVE MASK"],
                "vo": "It doesn't look dramatic. Sometimes it's one harmless question, three seconds of cold silence, and suddenly you're apologizing for something you never did.",
                "caption": "One calm question, three cold seconds — and you're apologizing.",
            },
            {
                "id": 3,
                "mode": "kinetic_noir",
                "image": "dark_psych_2d/dp_23.jpg",
                "panelPool": ["dark_psych_2d/dp_23.jpg", "dark_psych_2d/dp_11.jpg"],
                "kicker": "MENTAL SELF-DEFENSE",
                "headline": "SPOT IT • DISARM IT • FLIP IT",
                "subline": "Watch closely — Trick #4 is used by people closest to you",
                "vo": "Here are five covert dark psychology tricks people use every single day — and the exact one-sentence counter that shatters each one.",
                "caption": "5 covert dark psychology tricks — and how to break every one.",
            },
            {
                "id": 4,
                "mode": "trick_card",
                "image": "dark_psych_2d/dp_04.jpg",
                "panelPool": ["dark_psych_2d/dp_04.jpg", "dark_psych_2d/dp_17.jpg"],
                "glitchIn": True,
                "trickNum": "TRICK #01",
                "trickName": "ILLUSION OF CHOICE",
                "trickTag": "THE FAKE FREEDOM TRAP",
                "chapter": "Trick #1: Illusion of Choice",
                "vo": "Trick number one: The Illusion of Choice.",
                "caption": "Trick #1 — The Illusion of Choice",
            },
            {
                "id": 5,
                "mode": "dialogue_drama",
                "image": "dark_psych_2d/dp_05.jpg",
                "panelPool": ["dark_psych_2d/dp_05.jpg", "dark_psych_2d/dp_17.jpg", "dark_psych_2d/dp_09.jpg"],
                "splitPair": ("dark_psych_2d/dp_17.jpg", "dark_psych_2d/dp_09.jpg"),
                "leftBubble": "“Should we finish my report tonight, or at 6 AM tomorrow?”",
                "rightBubble": "“Uh... fine, let's do 6 AM tomorrow.”",
                "rightDelay": 2.1,
                "vo": "Skilled manipulators never demand a yes or no. They ask: should we finish my report tonight, or at six AM tomorrow? And on autopilot, you pick six AM.",
                "caption": "Tonight or 6 AM tomorrow? On autopilot, you pick one.",
            },
            {
                "id": 6,
                "mode": "choice_trap_ui",
                "image": "dark_psych_2d/dp_04.jpg",
                "panelPool": ["dark_psych_2d/dp_04.jpg", "dark_psych_2d/dp_18.jpg", "dark_psych_2d/dp_02.jpg"],
                "glitchIn": True,
                "choiceA": "WORK LATE TONIGHT",
                "choiceB": "WAKE UP AT 6 AM",
                "trapFooter": "BOTH DOORS = MANIPULATOR WINS!",
                "vo": "Look at the architecture. Door A serves them. Door B serves them. Your right to say no was quietly deleted from the room.",
                "caption": "Both doors serve them — your 'NO' vanished from the room.",
            },
            {
                "id": 7,
                "mode": "power_flip",
                "image": "dark_psych_2d/dp_13.jpg",
                "panelPool": ["dark_psych_2d/dp_13.jpg", "dark_psych_2d/dp_24.jpg"],
                "glitchIn": True,
                "kicker": "COUNTER-MOVE #01",
                "afterLabel": "CONTROL",
                "counterPhrase": "“Neither works for me — I'll check my schedule Friday and let you know.”",
                "vo": "To break it, step outside their frame completely. Say calmly: neither works for me, I'll check my schedule Friday. Their script collapses instantly.",
                "caption": "Step outside both doors: “Neither works — I'll check Friday.”",
            },
            {
                "id": 8,
                "mode": "trick_card",
                "image": "dark_psych_2d/dp_06.jpg",
                "panelPool": ["dark_psych_2d/dp_06.jpg", "dark_psych_2d/dp_07.jpg"],
                "glitchIn": True,
                "trickNum": "TRICK #02",
                "trickName": "REALITY GASLIGHTING",
                "trickTag": "REWRITING YOUR MEMORY",
                "chapter": "Trick #2: Reality Gaslighting",
                "vo": "Trick number two: Reality Gaslighting.",
                "caption": "Trick #2 — Reality Gaslighting",
            },
            {
                "id": 9,
                "mode": "dialogue_drama",
                "image": "dark_psych_2d/dp_06.jpg",
                "panelPool": ["dark_psych_2d/dp_06.jpg", "dark_psych_2d/dp_17.jpg", "dark_psych_2d/dp_07.jpg"],
                "splitPair": ("dark_psych_2d/dp_06.jpg", "dark_psych_2d/dp_07.jpg"),
                "leftBubble": "“I never said that. Why are you always so overly sensitive?”",
                "rightBubble": "“Maybe I overreacted... I'm sorry.”",
                "rightDelay": 2.1,
                "vo": "You remember exactly what happened, yet they look calm and say: I never said that, why are you always so sensitive? Suddenly, you're apologizing instead of holding them accountable.",
                "caption": "“You're too sensitive” — until you apologize for their mistake.",
            },
            {
                "id": 10,
                "mode": "trio_escalator",
                "image": "dark_psych_2d/dp_07.jpg",
                "panelPool": ["dark_psych_2d/dp_07.jpg", "dark_psych_2d/dp_18.jpg", "dark_psych_2d/dp_12.jpg"],
                "trioWords": ["CONFUSION", "SELF-DOUBT", "TOTAL CONTROL"],
                "vo": "Gaslighting follows a ruthless three-stage ladder: confusion, self-doubt, then total control. Never debate your memory — keep written notes and say: we remember this differently, and I trust my notes.",
                "caption": "Confusion → Self-Doubt → Control. Keep written receipts!",
            },
            {
                "id": 11,
                "mode": "word_flash_drama",
                "image": "dark_psych_2d/dp_21.jpg",
                "panelPool": ["dark_psych_2d/dp_21.jpg", "dark_psych_2d/dp_01.jpg"],
                "glitchIn": True,
                "kicker": "WAIT • OPEN LOOP WARNING",
                "headline": "BUT TRICK #4 IS THE DEADLIEST ONE",
                "subline": "Because strangers rarely use it — people close to you do",
                "flashWords": ["INNER CIRCLE", "HIDDEN DEBT", "WATCH OUT"],
                "vo": "But stay sharp — because Trick number four is the deadliest one on this list, and it almost never comes from strangers. It comes from people inside your circle.",
                "caption": "Stay sharp — Trick #4 comes from people inside your circle.",
            },
            {
                "id": 12,
                "mode": "interactive_trap",
                "image": "dark_psych_2d/dp_19.jpg",
                "panelPool": ["dark_psych_2d/dp_19.jpg", "dark_psych_2d/dp_10.jpg", "dark_psych_2d/dp_23.jpg"],
                "question": "“After everything I've done for you, you won't do one small favor?” — Spot the tactic:",
                "options": ["Honest Friendship", "Weaponized Guilt-Tripping", "Logical Negotiation"],
                "correctIdx": 1,
                "stampText": "EXPOSED!",
                "chapter": "Live 3-Second Manipulation Test",
                "vo": "First, take this three-second test. Someone texts you: after everything I've done for you, you won't do one small favor? Spot the tactic in three, two, one — Option B, Weaponized Guilt-Tripping!",
                "caption": "Live 3-Second Test: Did you catch Option B in time?",
            },
            {
                "id": 13,
                "mode": "trick_card",
                "image": "dark_psych_2d/dp_08.jpg",
                "panelPool": ["dark_psych_2d/dp_08.jpg", "dark_psych_2d/dp_20.jpg"],
                "glitchIn": True,
                "trickNum": "TRICK #03",
                "trickName": "THE 3-SECOND SILENT STARE",
                "trickTag": "WEAPONIZED VACUUM PRESSURE",
                "chapter": "Trick #3: The 3-Second Silent Stare",
                "vo": "Trick number three: The Three-Second Silent Stare.",
                "caption": "Trick #3 — The 3-Second Silent Stare",
            },
            {
                "id": 14,
                "mode": "silence_timer",
                "image": "dark_psych_2d/dp_08.jpg",
                "panelPool": ["dark_psych_2d/dp_08.jpg", "dark_psych_2d/dp_20.jpg", "dark_psych_2d/dp_09.jpg"],
                "splitPair": ("dark_psych_2d/dp_08.jpg", "dark_psych_2d/dp_20.jpg"),
                "timerLabel": "SILENCE PRESSURE",
                "vo": "Human brains panic inside dead air. When someone hands you an excuse or an unfair demand, say nothing — just hold calm eye contact for four full seconds, and watch them expose their real motive.",
                "caption": "Hold four seconds of calm silence — watch the lie unravel.",
            },
            {
                "id": 15,
                "mode": "trick_card",
                "image": "dark_psych_2d/dp_10.jpg",
                "panelPool": ["dark_psych_2d/dp_10.jpg", "dark_psych_2d/dp_18.jpg"],
                "glitchIn": True,
                "trickNum": "TRICK #04",
                "trickName": "THE HIDDEN GUILT HOOK",
                "trickTag": "MANUFACTURED EMOTIONAL DEBT",
                "chapter": "Trick #4: Hidden Guilt Hook",
                "vo": "Now, Trick number four: The Hidden Guilt Hook.",
                "caption": "Trick #4 — The Hidden Guilt Hook",
            },
            {
                "id": 16,
                "mode": "kinetic_noir",
                "image": "dark_psych_2d/dp_19.jpg",
                "panelPool": ["dark_psych_2d/dp_19.jpg", "dark_psych_2d/dp_10.jpg", "dark_psych_2d/dp_18.jpg"],
                "kicker": "MANUFACTURED DEBT",
                "headline": "TINY FAVOR → LIFETIME LEASH",
                "subline": "They give unasked help today to buy your obedience tomorrow",
                "vo": "Covert manipulators do small unasked favors early on — then cash that tiny favor in ten times over whenever you try to set a boundary.",
                "caption": "Small unasked favors cashed in ten times over as guilt.",
            },
            {
                "id": 17,
                "mode": "power_flip",
                "image": "dark_psych_2d/dp_13.jpg",
                "panelPool": ["dark_psych_2d/dp_13.jpg", "dark_psych_2d/dp_23.jpg"],
                "glitchIn": True,
                "kicker": "COUNTER-MOVE #04",
                "afterLabel": "STRINGS SNAPPED",
                "counterPhrase": "“I appreciate what you did — and I still can't say yes to this.”",
                "vo": "Cut the leash cleanly with one calm sentence: I appreciate what you did, and I still can't say yes to this. Gratitude stays intact, boundary stays locked.",
                "caption": "Acknowledge the favor — never surrender your boundary.",
            },
            {
                "id": 18,
                "mode": "trick_card",
                "image": "dark_psych_2d/dp_03.jpg",
                "panelPool": ["dark_psych_2d/dp_03.jpg", "dark_psych_2d/dp_22.jpg"],
                "glitchIn": True,
                "trickNum": "TRICK #05",
                "trickName": "THE CHARMING MASK",
                "trickTag": "LOVE-BOMBING BEFORE CONTROL",
                "chapter": "Trick #5: The Charming Mask",
                "vo": "And Trick number five: The Charming Love-Bomb Mask.",
                "caption": "Trick #5 — The Charming Love-Bomb Mask",
            },
            {
                "id": 19,
                "mode": "kinetic_noir",
                "image": "dark_psych_2d/dp_22.jpg",
                "panelPool": ["dark_psych_2d/dp_22.jpg", "dark_psych_2d/dp_03.jpg", "dark_psych_2d/dp_11.jpg"],
                "splitPair": ("dark_psych_2d/dp_03.jpg", "dark_psych_2d/dp_22.jpg"),
                "kicker": "SHATTER THE ILLUSION",
                "headline": "MEASURE PATTERNS • NOT PRAISE",
                "subline": "Real trust is built slowly; manipulation rushes intimacy in week one",
                "vo": "Overwhelming praise in week one isn't soulmate energy — it's speed-running your defenses. Slow the pace down, and judge three weeks of actions, never day-one flattery.",
                "caption": "Slow the pace down — judge 3 weeks of actions, not praise.",
            },
            {
                "id": 20,
                "mode": "badge_wheel",
                "image": "dark_psych_2d/dp_24.jpg",
                "panelPool": ["dark_psych_2d/dp_24.jpg", "dark_psych_2d/dp_23.jpg", "dark_psych_2d/dp_15.jpg"],
                "glitchIn": True,
                "kicker": "MIND SHIELD ACTIVE • COMMENT 'SHIELD'",
                "headline": "YOUR MIND IS NOW OFF-LIMITS",
                "badges": ["PAUSE 3s", "WRITE FACTS", "HOLD STARE", "GUARD NO", "WATCH ACTIONS"],
                "chapter": "Your 5-Rule Mental Shield",
                "vo": "Knowing dark psychology isn't about controlling people — it's about making your mind impossible to hijack. Comment SHIELD below for the full counter-script sheet, and subscribe now so you never miss part two.",
                "caption": "Comment SHIELD below — and SUBSCRIBE for Part 2!",
            },
        ],
    }


def _render_thumbnail(hero_img: Path, out_jpg: Path, kicker: str, l1: str, l2: str, sub: str, is_hi: bool) -> Path:
    b64 = base64.b64encode(hero_img.read_bytes()).decode("ascii")
    font_main = "'Nirmala UI','Segoe UI',sans-serif" if is_hi else "'Impact','Arial Black','Segoe UI',sans-serif"
    l1_size = "98px" if is_hi else "118px"
    l2_size = "92px" if is_hi else "118px"
    l1_lh = "1.18" if is_hi else "1.0"
    l2_lh = "1.18" if is_hi else "1.02"
    l2_mt = "14px" if is_hi else "8px"
    doc = f"""<!doctype html><html><head><meta charset="utf-8"><style>
      * {{ box-sizing:border-box; margin:0; padding:0; }}
      body {{ width:1280px; height:720px; overflow:hidden; position:relative; background:#06070B; }}
      .bg {{ position:absolute; inset:0; width:100%; height:100%; object-fit:cover; filter:contrast(1.12) saturate(1.14); }}
      .scrim {{
        position:absolute; inset:0;
        background:linear-gradient(90deg, rgba(5,6,10,0.95) 0%, rgba(5,6,10,0.80) 44%, rgba(5,6,10,0.08) 76%, rgba(5,6,10,0.18) 100%);
      }}
      .wrap {{
        position:relative; z-index:2; height:100%;
        display:flex; flex-direction:column; justify-content:center;
        padding:0 64px; max-width:760px;
      }}
      .kicker {{
        display:inline-block; align-self:flex-start;
        background:#E11D48; color:#FFF;
        font-family:'Segoe UI',Arial,sans-serif; font-weight:900;
        font-size:25px; letter-spacing:3px; padding:10px 22px; border-radius:8px;
        margin-bottom:22px; box-shadow:0 0 32px rgba(225,29,72,0.55);
      }}
      .l1 {{
        font-family:{font_main}; font-weight:900; font-size:{l1_size}; line-height:{l1_lh};
        color:#FFFFFF; text-shadow:0 10px 30px rgba(0,0,0,0.95);
      }}
      .l2 {{
        font-family:{font_main}; font-weight:900; font-size:{l2_size}; line-height:{l2_lh};
        color:#F59E0B; margin-top:{l2_mt};
        text-shadow:0 0 36px rgba(245,158,11,0.55), 0 10px 30px rgba(0,0,0,0.95);
      }}
      .sub {{
        margin-top:26px; border-left:6px solid #E11D48; padding-left:18px;
        font-family:'Nirmala UI','Segoe UI',Arial,sans-serif; font-size:27px; font-weight:800;
        color:#E2E8F0; letter-spacing:1.2px; text-shadow:0 4px 16px rgba(0,0,0,0.95);
      }}
    </style></head><body>
      <img class="bg" src="data:image/jpeg;base64,{b64}" />
      <div class="scrim"></div>
      <div class="wrap">
        <div class="kicker">{html.escape(kicker)}</div>
        <div class="l1">{html.escape(l1)}</div>
        <div class="l2">{html.escape(l2)}</div>
        <div class="sub">{html.escape(sub)}</div>
      </div>
    </body></html>"""
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        pg = br.new_page(viewport={"width": 1280, "height": 720})
        pg.set_content(doc)
        pg.screenshot(path=str(out_jpg), type="jpeg", quality=93)
        br.close()
    return out_jpg


def _write_srt(beats_timed: list[dict], out_srt: Path) -> None:
    def _fmt(sec: float) -> str:
        ms = int(round(max(0.0, sec) * 1000))
        return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"
    blocks = [f"{i}\n{_fmt(b['start'])} --> {_fmt(b['end'])}\n{b.get('caption') or b['vo']}" for i, b in enumerate(beats_timed, 1)]
    out_srt.write_text("\n\n".join(blocks) + "\n", encoding="utf-8")


def _sync_drive_vault(lang: str, out_dir: Path) -> None:
    try:
        vdir = DRIVE_VAULT / f"{dt.date.today().isoformat()}_{lang}"
        vdir.mkdir(parents=True, exist_ok=True)
        for fn in ("video.mp4", "thumbnail.jpg", "captions.srt", "meta.json", "short_9x16.mp4", "cover_9x16.jpg", "short_meta.json"):
            src = out_dir / fn
            if src.exists():
                shutil.copy2(src, vdir / fn)
    except Exception as exc:
        print(f"[vault:{lang}] sync skipped: {exc}", flush=True)


def produce_language(lang: str, audio_only: bool = False, force_voice: bool = False) -> Path:
    spec = build_script(lang)
    out_dir = OUT_BASE / spec["folder"]
    work = out_dir / "audio_v3"
    work.mkdir(parents=True, exist_ok=True)

    for i in range(1, 25):
        fp = PUB_DIR / f"dp_{i:02d}.jpg"
        if not fp.exists():
            raise FileNotFoundError(f"Missing 2D dark-psych artwork: {fp}")

    narration_wav, ranges = synthesize_human_acts(spec["beats"], work, lang=lang, force_regen=force_voice)
    total_dur = round(_dur(narration_wav), 2)

    chapters = []
    for b, (t0, _) in zip(spec["beats"], ranges):
        if b.get("chapter"):
            chapters.append(f"{int(t0)//60:02d}:{int(t0)%60:02d} {b['chapter']}")

    beats_timed, sfx_events = _inject_subshots_and_sfx(spec["beats"], ranges)
    beats_timed[-1]["end"] = total_dur

    total_subshots = sum(len(bt.get("subShots", [])) for bt in beats_timed)
    avg_cut = round(total_dur / max(1, total_subshots), 2)
    print(f"[darkpsych:v3:{lang}] {len(beats_timed)} story beats -> {total_subshots} visual frame cuts ({avg_cut}s/cut!) + {len(sfx_events)} cinema SFX hits", flush=True)

    master = mix_dark_cinema_master(work, narration_wav, total_dur, sfx_events)
    audio_pub_name = f"master_v3_{lang}.m4a"
    shutil.copy2(master, PUB_DIR / audio_pub_name)

    props = {
        "title": spec["title"],
        "lang": lang,
        "duration": total_dur,
        "audioFile": f"dark_psych_2d/{audio_pub_name}",
        "beats": beats_timed,
    }
    props_path = out_dir / "props.json"
    props_path.write_text(json.dumps(props, indent=2, ensure_ascii=False), encoding="utf-8")

    if audio_only:
        print(f"[AUDIO-ONLY QA READY:{lang.upper()}] Preview -> {work / 'qa_preview_35s.mp3'}", flush=True)
        return out_dir

    raw_mp4 = out_dir / "video_raw.mp4"
    _run(
        [
            "npx.cmd" if os.name == "nt" else "npx",
            "remotion", "render", "DarkPsych2D", str(raw_mp4),
            "--props", str(props_path),
            "--codec", "h264", "--crf", "20", "--concurrency", "2", "--gl", "angle",
        ],
        cwd=STUDIO_DIR,
    )
    final_mp4 = out_dir / "video.mp4"
    _run([
        "ffmpeg", "-y", "-v", "error", "-i", str(raw_mp4),
        "-c:v", "libx264", "-preset", "fast", "-crf", "22", "-pix_fmt", "yuv420p",
        "-c:a", "copy", "-movflags", "+faststart", str(final_mp4),
    ])

    _write_srt(beats_timed, out_dir / "captions.srt")
    thumb = _render_thumbnail(
        PUB_DIR / "dp_16.jpg", out_dir / "thumbnail.jpg",
        spec["thumb_kicker"], spec["thumb_line1"], spec["thumb_line2"], spec["thumb_sub"],
        is_hi=(lang == "hi"),
    )

    # Extract QA stills INCLUDING consecutive 1.8s sub-cut frames to prove rapid visual cuts!
    qa_dir = out_dir / "qa_stills"
    qa_dir.mkdir(exist_ok=True)
    for b in [beats_timed[0], beats_timed[1], beats_timed[4], beats_timed[5], beats_timed[9], beats_timed[11], beats_timed[13], beats_timed[19]]:
        ts = b["start"] + (b["end"] - b["start"]) * (0.72 if b["mode"] in ("interactive_trap", "dialogue_drama") else 0.52)
        _run(["ffmpeg", "-y", "-v", "error", "-ss", f"{ts:.2f}", "-i", str(final_mp4), "-frames:v", "1", str(qa_dir / f"b{b['id']:02d}_{b['mode']}.jpg")])

    # Also build a 12-frame 1.8s-interval rhythm proof contact sheet (0s..21.6s)
    _run([
        "ffmpeg", "-y", "-v", "error", "-i", str(final_mp4), "-t", "22",
        "-vf", "fps=1/1.8,scale=480:270,tile=4x3",
        "-frames:v", "1", str(qa_dir / "rhythm_proof_1_8s_grid.jpg"),
    ])

    desc = "\n".join([
        'Comment "SHIELD" below for the 5-Trick Anti-Manipulation Counter-Script Cheat-Sheet!',
        "",
        spec["title"],
        "",
        "Chapters:",
        *chapters,
        "",
        spec["pinned_comment"],
        "",
        " ".join(f"#{t.replace(' ', '')}" for t in spec["tags"][:6]),
    ])
    meta = {
        "lang": lang,
        "version": "v3_perfectionist",
        "title": spec["title"],
        "description": desc,
        "tags": spec["tags"],
        "category_id": "27",
        "cta_keyword": "SHIELD",
        "pinned_comment": spec["pinned_comment"],
        "duration_sec": round(_dur(final_mp4), 2),
        "beat_count": len(beats_timed),
        "visual_cut_count": total_subshots,
        "avg_sec_per_cut": avg_cut,
        "chapters": chapters,
        "video": str(final_mp4),
        "thumbnail": str(thumb),
        "created_at": dt.datetime.now(dt.timezone.utc).isoformat(),
    }
    (out_dir / "meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    _sync_drive_vault(lang, out_dir)
    print(f"[DARK-PSYCH-V3:{lang.upper()} DONE] {final_mp4} ({meta['duration_sec']}s, {total_subshots} cuts @ {avg_cut}s/cut, {final_mp4.stat().st_size/1e6:.1f} MB)", flush=True)
    return out_dir


if __name__ == "__main__":
    audio_only_flag = "--audio-only" in sys.argv
    force_voice_flag = "--force-voice" in sys.argv
    langs = [a for a in sys.argv[1:] if not a.startswith("--")] or ["hi", "en"]
    for lg in langs:
        produce_language(lg, audio_only=audio_only_flag, force_voice=force_voice_flag)

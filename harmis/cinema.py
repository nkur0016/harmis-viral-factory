"""Next-Gen 2-Second-Cut Cinema Storytelling Builder (9:16 Viral Reels & 16:9 Part-Wise Documentaries).
Features:
  - Expressive Cartesia Sonic-3 storytelling narration (Anuj - Engaging Narrator, 1.12x crisp pace, zero dead air)
  - 3-Tier Cinema Soundscape:
      1. Warm broadcast-mastered narration (chest warmth + presence + de-ess + tight 2.8:1 compression)
      2. Dynamic dark thriller underscore + 55Hz sub-bass tension pulse WITH automatic plot-twist silence drop!
      3. Frame-0 Hook Sound Stack + layered Mixkit/Cinema micro-SFX on EVERY 2-second visual cut
  - Automatic 1.8s-2.5s visual pacing mapped directly to exact spoken phrases!
Usage:
  python -m harmis.cinema output/<slug>/script.json
"""
import asyncio
import json
import os
import re
import shutil
import sys
from pathlib import Path

from .v3 import STUDIO, caption_words, dur, run
from .voice_router import synthesize_human_voice

ANUJ_STORY = "7e8cb11d-37af-476b-ab8f-25da99b18644"


def _cinema_voice(beats: list[dict], work: Path, voice_id: str, speed: float):
    """ONE continuous natural human storytelling take -> cinema broadcast master + exact per-shot timing."""
    mastered, ranges, used = synthesize_human_voice(beats, work, voice_id=voice_id, speed=speed)
    print(f"[cinema] human voice via {used}: {dur(mastered):.1f}s across {len(beats)} beats", flush=True)
    return mastered, ranges
    return mastered, ranges


def _mix_3tier_audio(voice_wav: Path, total: float, bgm_name: str, drop_beat_idx: int | None, ranges: list, work: Path):
    """Layer Voice + Darkened Mixkit Underscore + 55Hz Cinema Tension Pulse with dramatic plot-twist silence drop."""
    aud_dir = STUDIO / "public" / "audio"
    bgm = aud_dir / bgm_name
    bed = aud_dir / "cinema_tension_bed.wav"
    if not bgm.exists() and not bed.exists():
        return voice_wav

    # Optional dramatic silence drop (0.85s mute right before twist beat!)
    drop_expr = ""
    if drop_beat_idx is not None and 0 <= drop_beat_idx < len(ranges):
        dt_start = max(0.5, ranges[drop_beat_idx][0] - 0.85)
        dt_end = ranges[drop_beat_idx][0] - 0.04
        drop_expr = f",volume='if(between(t,{dt_start:.2f},{dt_end:.2f}),0.02,1.0)':eval=frame"

    mixed = work / "cinema_mix.wav"
    inputs = ["-i", voice_wav]
    fc_parts = []
    music_tags = []

    if bgm.exists():
        idx = inputs.count("-i")
        inputs += ["-stream_loop", "-1", "-i", bgm]
        # Darken & pitch-shift (-1.5 semitones via asetrate) for moody thriller score + vocal clarity pocket
        fc_parts.append(
            f"[{idx}:a]atrim=0:{total:.2f},asetrate=44100*0.92,aresample=48000,"
            f"highpass=f=60,lowpass=f=5000,equalizer=f=2400:t=q:w=1.3:g=-5.0,"
            f"volume=0.14{drop_expr},afade=t=in:d=0.35,afade=t=out:st={max(0, total - 1.2):.2f}:d=1.2[m1]"
        )
        music_tags.append("[m1]")

    if bed.exists():
        idx = inputs.count("-i")
        inputs += ["-stream_loop", "-1", "-i", bed]
        fc_parts.append(
            f"[{idx}:a]atrim=0:{total:.2f},volume=0.20{drop_expr},"
            f"afade=t=in:d=0.25,afade=t=out:st={max(0, total - 1.2):.2f}:d=1.2[m2]"
        )
        music_tags.append("[m2]")

    if len(music_tags) == 2:
        fc_parts.append("[m1][m2]amix=inputs=2:duration=first:normalize=0[mraw]")
    else:
        fc_parts.append(f"{music_tags[0]}anull[mraw]")

    # Sidechain duck music cleanly under voice + master to -14 LUFS punchy broadcast loudness
    fc_parts.append("[mraw][0:a]sidechaincompress=threshold=0.022:ratio=3.8:attack=15:release=240[mduck]")
    fc_parts.append("[0:a][mduck]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14:TP=-1.0:LRA=7[out]")

    run(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", ";".join(fc_parts),
         "-map", "[out]", "-ar", "48000", "-ac", "2", mixed])
    return mixed


def build(script_path: Path):
    s = json.loads(script_path.read_text(encoding="utf-8-sig"))
    slug, work, beats = s["slug"], script_path.parent, s["beats"]
    comp = "CinemaLong" if s.get("format") == "16:9" else "CinemaReel"

    pub = STUDIO / "public" / slug
    if pub.exists():
        shutil.rmtree(pub)
    pub.mkdir(parents=True)

    voice_wav, ranges = _cinema_voice(
        beats, work,
        voice_id=s.get("voice_id", ANUJ_STORY),
        speed=float(s.get("speed", 1.12)),
    )
    total = dur(voice_wav) + 0.55
    mixed = _mix_3tier_audio(
        voice_wav, total,
        bgm_name=s.get("bgm", "bgm_tonight.mp3"),
        drop_beat_idx=s.get("twist_drop_beat"),
        ranges=ranges,
        work=work,
    )
    shutil.copy(mixed, pub / "cinema_mix.wav")

    # Build shots locked tightly to spoken phrases + enforce strict <= 2.6s visual cut pacing!
    raw_shots = []
    for i, (b, (st, en)) in enumerate(zip(beats, ranges)):
        start = 0.0 if i == 0 else round(max(0.0, st - 0.05), 3)
        end = round(ranges[i + 1][0] - 0.05, 3) if i + 1 < len(beats) else round(total, 3)
        if end <= start + 0.25:
            end = round(start + 0.25, 3)
        sh = {k: b[k] for k in ("type", "img", "img2", "zoom", "kicker", "title", "data",
                                "sfx", "sfx2", "sfxVol", "shake", "flash", "glitch", "partLabel", "altImg") if k in b}
        sh.update(start=start, end=end)
        raw_shots.append(sh)

    # Auto-split any shot exceeding max_cut_s (default 2.6s) into dynamic 2-second visual cuts!
    max_cut = float(s.get("max_cut_s", 2.6))
    alt_zooms = ["out", "panR", "in", "panL", "panU"]
    shots = []
    for idx_r, sh in enumerate(raw_shots):
        span = sh["end"] - sh["start"]
        if span <= max_cut or sh["type"] in ("part_card", "cta_loop"):
            shots.append(sh)
            continue
        n_parts = max(2, int(round(span / 2.1)))
        step = span / n_parts
        for k in range(n_parts):
            sub = dict(sh)
            sub["start"] = round(sh["start"] + k * step, 3)
            sub["end"] = round(sh["start"] + (k + 1) * step, 3) if k < n_parts - 1 else sh["end"]
            if k > 0:
                # Fresh visual cut on every 2-second beat (alternate angle/image + crisp cut SFX)
                sub["zoom"] = alt_zooms[(idx_r + k) % len(alt_zooms)]
                sub["flash"] = (k == 1)
                sub["glitch"] = (k % 2 == 1 and sh["type"] in ("cine_push", "chat_alert"))
                sub["shake"] = False
                sub["sfx"] = "audio/whoosh_fast.mp3" if k % 2 == 1 else "audio/shutter.mp3"
                sub.pop("sfx2", None)
                if sh.get("altImg"):
                    sub["img"] = sh["altImg"]
                elif sh["type"] in ("headline_highlight", "chat_alert", "evidence_zoom", "quote_cut") and k == n_parts - 1 and sh.get("img"):
                    # Cut from UI/document back to dramatic full-bleed cinema reaction shot!
                    sub["type"] = "cine_push"
                    sub["title"] = sh.get("title")
            shots.append(sub)

    avg_cut = total / max(1, len(shots))
    print(f"[cinema] {comp}: {len(shots)} shots across {total:.1f}s (avg {avg_cut:.2f}s/cut!)", flush=True)

    words = caption_words(beats, ranges)
    props = {
        "duration": round(total, 3),
        "audio": f"{slug}/cinema_mix.wav",
        "hookSfx": s.get("hook_sfx", ["audio/cinema_subdrop.wav", "audio/cinema_riser.wav", "audio/glitch.mp3"]),
        "words": words,
        "shots": shots,
        "accentWords": s.get("accent_words", ["210", "Crore", "Deepfake", "AI", "Fake", "LIVE", "Zero", "15"]),
        "handle": s.get("handle", "@neuralvortex_ai"),
        "showCaptions": True,
    }
    pfile = work / "props.json"
    pfile.write_text(json.dumps(props, ensure_ascii=False, indent=1), encoding="utf-8")

    npx = "npx.cmd" if sys.platform == "win32" else "npx"
    out = work / "video.mp4"
    run([npx, "remotion", "render", "src/index.ts", comp, str(out), f"--props={pfile}",
         "--codec=h264", "--crf=17", "--audio-bitrate=320k", "--concurrency=4"], cwd=STUDIO)

    # Clean caption-free cover / thumbnail
    cover_frame = int(s.get("cover_frame", 32))
    cover_props = {**props, "showCaptions": False}
    cpfile = work / "props_cover.json"
    cpfile.write_text(json.dumps(cover_props, ensure_ascii=False, indent=1), encoding="utf-8")
    run([npx, "remotion", "still", "src/index.ts", comp, str(work / "cover.jpg"), f"--props={cpfile}",
         f"--frame={cover_frame}", "--image-format=jpeg"], cwd=STUDIO)
    print("DONE:", out, f"({round(total, 1)}s, {len(shots)} cuts)", flush=True)
    return out


if __name__ == "__main__":
    build(Path(sys.argv[1]).resolve())

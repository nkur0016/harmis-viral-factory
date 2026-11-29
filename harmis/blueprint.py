"""Blueprint Viral Reel Builder (v4 — Bright Keynote Motion Graphics + Upbeat 108-120 BPM Commercial Groove).
Modeled on the 52K-view / 1,820-comment viral formula:
  - Bright Apple-keynote light canvas + warm glow + 3-color discipline + persistent INTRO/STEPS/START bar
  - 100% literal 1:1 word-to-visual sync every 1.8-2.5 seconds (clock, typing comment box, terminal, live site, checklist)
  - Warm, friendly, bright conversational Hindi voice (Cartesia Dev - Friendly Host -> bright edge-tts fallback)
  - Confident upbeat commercial-free Mixkit groove (bgm_techhouse_130 / bgm_acoustic_724) at -13.2 LUFS + action-matched SFX
Usage:
  python -m harmis.blueprint output/<slug>/script.json
"""
import asyncio
import json
import os
import re
import shutil
import sys
from pathlib import Path

from .v3 import STUDIO, dur, run
from .voice_router import DEV_FRIENDLY, synthesize_human_voice


def _friendly_voice(beats: list[dict], work: Path, voice_id: str, speed: float):
    """ONE continuous bright, friendly human conversational Hindi take -> mastered voice + exact per-beat timing."""
    mastered, ranges, used = synthesize_human_voice(beats, work, voice_id=voice_id, speed=speed)
    print(f"[blueprint] human voice via {used}: {dur(mastered):.1f}s across {len(beats)} beats", flush=True)
    return mastered, ranges


def _mix_upbeat_groove(voice_wav: Path, total: float, bgm_name: str, work: Path):
    """Mix bright voice with confident upbeat Mixkit groove (swells in micro-gaps, -13.2 LUFS commercial polish!)."""
    bgm = STUDIO / "public" / "audio" / bgm_name
    if not bgm.exists():
        return voice_wav
    mixed = work / "blueprint_mix.wav"
    run([
        "ffmpeg", "-y", "-v", "error",
        "-i", voice_wav,
        "-stream_loop", "-1", "-i", bgm,
        "-filter_complex",
        f"[1:a]atrim=0:{total:.2f},highpass=f=45,equalizer=f=2400:t=q:w=1.3:g=-4.2,"
        f"volume=0.22,afade=t=in:d=0.25,afade=t=out:st={max(0, total - 1.0):.2f}:d=1.0[m];"
        "[m][0:a]sidechaincompress=threshold=0.025:ratio=3.2:attack=12:release=175[md];"
        "[0:a][md]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-13.2:TP=-1.2:LRA=5[out]",
        "-map", "[out]", "-ar", "48000", "-ac", "2", mixed,
    ])
    return mixed


def _auto_action_sfx(visual: dict, span: float) -> tuple[str, list[dict]]:
    """Assign exact literal action-matched SFX based on what is physically happening on screen."""
    vt = visual.get("type", "")
    if vt == "hero_badge":
        return "audio/whoosh_fast.mp3", [{"at": 0.12, "file": "audio/pop.mp3", "vol": 0.42}]
    if vt == "pain_clock":
        return "audio/tick.mp3", [{"at": 0.34, "file": "audio/snap.mp3", "vol": 0.44}]
    if vt == "big_step_num":
        return "audio/whoosh_fast.mp3", [{"at": 0.14, "file": "audio/cinema_ping.wav", "vol": 0.38}]
    if vt == "comment_box":
        kw = str(visual.get("keyword", "BUILD"))
        evs = [{"at": round(0.20 + i * 0.11, 2), "file": "audio/click.mp3", "vol": 0.32} for i in range(min(5, len(kw)))]
        evs.append({"at": round(0.20 + min(5, len(kw)) * 0.11 + 0.14, 2), "file": "audio/pop.mp3", "vol": 0.42})
        return "audio/whoosh_fast.mp3", evs
    if vt == "download_card":
        return "audio/whoosh_fast.mp3", [{"at": round(min(span * 0.72, 0.9), 2), "file": "audio/cinema_ping.wav", "vol": 0.40}]
    if vt == "terminal_code":
        evs = [{"at": round(0.16 + i * 0.14, 2), "file": "audio/click.mp3", "vol": 0.28} for i in range(min(6, max(3, int(span / 0.28))))]
        return "audio/pop.mp3", evs
    if vt == "browser_live":
        return "audio/whoosh_fast.mp3", [
            {"at": 0.18, "file": "audio/pop.mp3", "vol": 0.34},
            {"at": 0.45, "file": "audio/cinema_ping.wav", "vol": 0.40},
        ]
    if vt == "checklist_auto":
        n = len(visual.get("items", [])) or 4
        step = max(0.32, (span - 0.35) / n)
        evs = [{"at": round(0.14 + i * step, 2), "file": "audio/pop.mp3", "vol": 0.38} for i in range(n)]
        return "audio/whoosh_fast.mp3", evs
    if vt == "cost_slash":
        return "audio/whoosh_fast.mp3", [
            {"at": 0.24, "file": "audio/snap.mp3", "vol": 0.44},
            {"at": 0.48, "file": "audio/cinema_ping.wav", "vol": 0.42},
        ]
    if vt == "dm_popup":
        return "audio/cinema_ping.wav", [{"at": 0.35, "file": "audio/pop.mp3", "vol": 0.40}]
    return "audio/whoosh_fast.mp3", []


def build(script_path: Path):
    s = json.loads(script_path.read_text(encoding="utf-8-sig"))
    slug, work, beats = s["slug"], script_path.parent, s["beats"]
    comp = "BlueprintWide" if s.get("format") == "16:9" else "BlueprintReel"

    pub = STUDIO / "public" / slug
    if pub.exists():
        shutil.rmtree(pub)
    pub.mkdir(parents=True)

    voice_wav, ranges = _friendly_voice(
        beats, work,
        voice_id=s.get("voice_id", DEV_FRIENDLY),
        speed=float(s.get("speed", 1.08)),
    )
    total = dur(voice_wav) + 0.55
    mixed = _mix_upbeat_groove(voice_wav, total, s.get("bgm", "bgm_techhouse_130.mp3"), work)
    shutil.copy(mixed, pub / "blueprint_mix.wav")

    bp_beats = []
    for i, (b, (st, en)) in enumerate(zip(beats, ranges)):
        start = 0.0 if i == 0 else round(max(0.0, st - 0.04), 3)
        end = round(ranges[i + 1][0] - 0.04, 3) if i + 1 < len(beats) else round(total, 3)
        if end <= start + 0.3:
            end = round(start + 0.3, 3)
        sfx_main, sfx_evs = _auto_action_sfx(b["visual"], end - start)
        bp_beats.append({
            "start": start,
            "end": end,
            "phase": int(b.get("phase", 0)),
            "pill": b.get("pill"),
            "watermark": b.get("watermark"),
            "lines": b["lines"],
            "visual": b["visual"],
            "sfx": b.get("sfx", sfx_main),
            "sfxEvents": b.get("sfxEvents", sfx_evs),
        })

    avg = total / max(1, len(bp_beats))
    print(f"[blueprint] {comp}: {len(bp_beats)} synced beats across {total:.1f}s (avg {avg:.2f}s/beat!)", flush=True)

    props = {
        "duration": round(total, 3),
        "audio": f"{slug}/blueprint_mix.wav",
        "theme": s.get("theme", "forest"),
        "phases": s.get("phases", ["INTRO", "STEPS", "START"]),
        "beats": bp_beats,
        "handle": s.get("handle", "@neuralvortex_ai"),
    }
    pfile = work / "props.json"
    pfile.write_text(json.dumps(props, ensure_ascii=False, indent=1), encoding="utf-8")

    npx = "npx.cmd" if sys.platform == "win32" else "npx"
    out = work / "video.mp4"
    run([npx, "remotion", "render", "src/index.ts", comp, str(out), f"--props={pfile}",
         "--codec=h264", "--crf=17", "--audio-bitrate=320k", "--concurrency=4"], cwd=STUDIO)
    run([npx, "remotion", "still", "src/index.ts", comp, str(work / "cover.jpg"), f"--props={pfile}",
         f"--frame={int(s.get('cover_frame', 24))}", "--image-format=jpeg"], cwd=STUDIO)
    print("DONE:", out, f"({round(total, 1)}s)", flush=True)
    return out


if __name__ == "__main__":
    build(Path(sys.argv[1]).resolve())

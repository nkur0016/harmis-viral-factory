"""OpusDirector Film Builder — combines motionmaxxing + video-shotcraft craft:
  - REAL Cartesia Sonic-3 friendly conversational Hindi voice (Dev - Friendly Host, <= 640 chars)
  - REAL warm acoustic-guitar indie-pop Mixkit groove (bgm_walking_963.mp3 — auditioned by ear to match user's reference vibe!)
  - Automatic 0.45s music breath right before the 3D Live Website Hero Reveal
  - Hand-placed, human-auditioned video-shotcraft SFX (alternating soft/hard keystrokes, marker draw, paper turn, optical shimmer, cursor tap)
  - REAL 2x Retina Playwright website & Cloudflare Pages captures flown by a 2.5D camera
"""
import asyncio
import json
import os
import re
import shutil
import sys
from pathlib import Path

from .v3 import STUDIO, caption_words, dur, run
from .voice_router import DEV_FRIENDLY, synthesize_human_voice


def _voice(beats: list[dict], work: Path, voice_id: str, speed: float, f5_preset: str = "friendly", provider: str | None = None):
    mastered, ranges, used = synthesize_human_voice(
        beats, work, voice_id=voice_id, speed=speed, f5_preset=f5_preset, preferred=provider,
    )
    print(f"[opus] voice mastered via {used}: {dur(mastered):.2f}s across {len(beats)} beats", flush=True)
    return mastered, ranges, used


def _mix_warm_acoustic(voice_wav: Path, total: float, bgm_name: str, breath_at: float | None, work: Path):
    """Mix warm acoustic-guitar indie-pop groove (bgm_walking_963.mp3) with smooth vocal breathing + silence dip before hero reveal."""
    bgm = STUDIO / "public" / "audio" / bgm_name
    if not bgm.exists():
        return voice_wav
    # Start track at 4.0s (past quiet intro straight into the warm acoustic guitar + live drum groove!)
    dip = ""
    if breath_at is not None:
        d0, d1 = max(0.4, breath_at - 0.48), max(0.5, breath_at - 0.04)
        dip = f",volume='if(between(t,{d0:.2f},{d1:.2f}),0.08,1.0)':eval=frame"
    mixed = work / "opus_mix.wav"
    run([
        "ffmpeg", "-y", "-v", "error",
        "-i", voice_wav,
        "-ss", "4.0", "-stream_loop", "-1", "-i", bgm,
        "-filter_complex",
        f"[1:a]atrim=0:{total:.2f},highpass=f=45,equalizer=f=2400:t=q:w=1.3:g=-4.5,"
        f"volume=0.22{dip},afade=t=in:d=0.3,afade=t=out:st={max(0, total - 1.1):.2f}:d=1.1[m];"
        "[m][0:a]sidechaincompress=threshold=0.024:ratio=3.0:attack=12:release=180[md];"
        "[0:a][md]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-13.6:TP=-1.8:LRA=4.5[out]",
        "-map", "[out]", "-ar", "48000", "-ac", "2", mixed,
    ])
    return mixed


def _build_sfx_cues(shots: list[dict]) -> list[dict]:
    """Hand-placed, human-auditioned video-shotcraft SFX cues (zero game bleeps, zero machine-gun clicks)."""
    cues = []
    for sh in shots:
        t, kind = sh["start"], sh["kind"]
        if kind == "site_flyover":
            cues += [{"at": 0.0, "file": "audio/pro_air_whoosh.mp3", "vol": 0.42},
                     {"at": 0.25, "file": "audio/pro_shimmer.mp3", "vol": 0.28}]
        elif kind == "price_slice":
            cues += [{"at": t, "file": "audio/pro_sweep_short.mp3", "vol": 0.34},
                     {"at": t + 0.34, "file": "audio/pro_marker_line.mp3", "vol": 0.46},
                     {"at": t + 0.68, "file": "audio/pro_hit_exciting.mp3", "vol": 0.40}]
        elif kind == "comment_macro":
            cues.append({"at": t, "file": "audio/pro_paper_slide.mp3", "vol": 0.32})
            for k in range(5):  # alternating soft/hard keystrokes — never machine-gun!
                cues.append({"at": round(t + 0.34 + k * 0.13, 2),
                             "file": "audio/pro_type_soft.mp3" if k % 2 == 0 else "audio/pro_type_hard.mp3",
                             "vol": 0.26, "dur": 0.25})
            cues.append({"at": round(t + 1.13, 2), "file": "audio/pro_switch_tap.mp3", "vol": 0.44})
        elif kind == "ios_dm_drop":
            cues += [{"at": t + 0.04, "file": "audio/pro_ui_pop.mp3", "vol": 0.36},
                     {"at": t + 0.48, "file": "audio/pro_paper_turn.mp3", "vol": 0.42}]
        elif kind == "prompt_darkroom":
            cues.append({"at": t, "file": "audio/pro_zoom_swipe.mp3", "vol": 0.36})
            for k in range(6):
                cues.append({"at": round(t + 0.22 + k * 0.16, 2),
                             "file": "audio/pro_type_soft.mp3" if k % 2 == 0 else "audio/pro_type_hard.mp3",
                             "vol": 0.22, "dur": 0.25})
            cues.append({"at": round(max(t + 0.8, sh["end"] - 0.38), 2), "file": "audio/pro_type_bell.mp3", "vol": 0.36})
        elif kind == "code_stream":
            cues.append({"at": t, "file": "audio/pro_shutter.mp3", "vol": 0.38})
        elif kind == "site_reveal_3d":
            cues += [{"at": t, "file": "audio/pro_shimmer.mp3", "vol": 0.40},
                     {"at": t + 0.06, "file": "audio/pro_zoom_swipe.mp3", "vol": 0.38}]
        elif kind == "projects_macro":
            cues.append({"at": t, "file": "audio/pro_air_whoosh.mp3", "vol": 0.34})
        elif kind == "cf_drag_deploy":
            cues += [{"at": t, "file": "audio/pro_paper_slide.mp3", "vol": 0.34},
                     {"at": t + 0.88, "file": "audio/pro_switch_tap.mp3", "vol": 0.42},
                     {"at": t + 0.98, "file": "audio/pro_ui_success.mp3", "vol": 0.38}]
        elif kind == "iphone_mobile_3d":
            cues.append({"at": t, "file": "audio/pro_zoom_swipe.mp3", "vol": 0.34})
        elif kind == "evergreen_payoff":
            cues += [{"at": t, "file": "audio/pro_paper_turn.mp3", "vol": 0.36},
                     {"at": t + 0.35, "file": "audio/pro_marker_line.mp3", "vol": 0.34}]
        elif kind == "calm_close":
            cues.append({"at": t + 0.06, "file": "audio/pro_chime.mp3", "vol": 0.34})

        # Enforce <= 3.0s Reverse-Engineered Micro-Hook SFX Rule:
        # Any beat lasting > 2.85s automatically fires a mid-beat visual punch + subtle tactile SFX!
        dur_s = sh["end"] - t
        if dur_s > 2.85 and kind not in ("comment_macro", "prompt_darkroom", "calm_close"):
            mid_t = round(t + dur_s * 0.52, 2)
            cues.append({"at": mid_t, "file": "audio/pro_ui_pop.mp3" if kind != "code_stream" else "audio/pro_type_bell.mp3", "vol": 0.28})
    return cues


def build(script_path: Path):
    s = json.loads(script_path.read_text(encoding="utf-8-sig"))
    slug, work, beats = s["slug"], script_path.parent, s["beats"]
    pub = STUDIO / "public" / slug
    if pub.exists():
        shutil.rmtree(pub)
    pub.mkdir(parents=True)

    voice_wav, ranges, voice_provider = _voice(
        beats, work,
        s.get("voice_id", DEV_FRIENDLY),
        float(s.get("speed", 1.04)),
        f5_preset=s.get("f5_preset", "friendly"),
        provider=s.get("voice_provider"),
    )
    total = dur(voice_wav) + 0.45

    shots = []
    reveal_t = None
    for i, (b, (st, en)) in enumerate(zip(beats, ranges)):
        start = 0.0 if i == 0 else round(max(0.0, st - 0.04), 3)
        end = round(ranges[i + 1][0] - 0.04, 3) if i + 1 < len(beats) else round(total, 3)
        if end <= start + 0.3:
            end = round(start + 0.3, 3)
        if b["kind"] == "site_reveal_3d":
            reveal_t = start
        shots.append({"start": start, "end": end, "kind": b["kind"], "data": b.get("data", {})})

    mixed = _mix_warm_acoustic(voice_wav, total, s.get("bgm", "bgm_walking_963.mp3"), reveal_t, work)
    shutil.copy(mixed, pub / "opus_mix.wav")

    words = caption_words(beats, ranges)
    sfx_cues = _build_sfx_cues(shots)
    props = {
        "duration": round(total, 3),
        "audio": f"{slug}/opus_mix.wav",
        "words": words,
        "shots": shots,
        "sfxCues": sfx_cues,
        "handle": s.get("handle", "@neuralvortex_ai"),
        "showCaptions": True,
    }
    pfile = work / "props.json"
    pfile.write_text(json.dumps(props, ensure_ascii=False, indent=1), encoding="utf-8")

    # Also write events.json for motionmaxxing/scripts/look.py automated Gate audit!
    events = [{"type": "cut", "t": sh["start"], "label": sh["kind"]} for sh in shots[1:]]
    (work / "video.mp4.events.json").write_text(json.dumps(events, indent=2), encoding="utf-8")

    npx = "npx.cmd" if sys.platform == "win32" else "npx"
    out = work / "video.mp4"
    run([npx, "remotion", "render", "src/index.ts", "OpusDirector", str(out), f"--props={pfile}",
         "--codec=h264", "--crf=16", "--audio-bitrate=320k", "--concurrency=2", "--timeout=90000"], cwd=STUDIO)

    cover_props = {**props, "showCaptions": False}
    cpfile = work / "props_cover.json"
    cpfile.write_text(json.dumps(cover_props, ensure_ascii=False, indent=1), encoding="utf-8")
    run([npx, "remotion", "still", "src/index.ts", "OpusDirector", str(work / "cover.jpg"), f"--props={cpfile}",
         "--frame=22", "--image-format=jpeg", "--timeout=90000"], cwd=STUDIO)
    print("DONE:", out, f"({round(total, 1)}s, {len(shots)} shots, {len(sfx_cues)} auditioned SFX)", flush=True)
    return out


if __name__ == "__main__":
    build(Path(sys.argv[1]).resolve())

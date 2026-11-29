"""Studio Editorial Reel Builder (Kallaway 1.1M-view aesthetic + motionmaxxing curves + real Mixkit SFX/BGM).
  python -m harmis.editorial output/<slug>/script.json
"""
import json
import os
import shutil
import sys
from pathlib import Path

from .config import ROOT
from .v3 import STUDIO, caption_words, dur, run
from .voice_router import synthesize_human_voice

NEERAJ_DEEP = "9b953e7b-86a8-42f0-b625-1434fb15392b"


def build(script_path: Path):
    s = json.loads(script_path.read_text(encoding="utf-8-sig"))
    slug, work, beats = s["slug"], script_path.parent, s["beats"]
    pub = STUDIO / "public" / slug
    if pub.exists():
        shutil.rmtree(pub)
    pub.mkdir(parents=True)

    # Human-grade voice via multi-provider router (Gemini 3.8 Flash TTS / Sarvam / ElevenLabs / Cartesia)
    mastered, ranges, _ = synthesize_human_voice(
        beats, work, voice_id=s.get("voice_id", NEERAJ_DEEP), speed=float(s.get("speed", 1.04)),
    )
    total = dur(mastered) + 0.55

    # Mix with REAL studio Mixkit Hip-Hop BGM (commercial-free, sidechain-ducked, -15 LUFS)
    bgm_name = s.get("bgm", "bgm_hiphop.mp3")
    bgm = STUDIO / "public" / "audio" / bgm_name
    if bgm.exists():
        mixed = work / "mix.wav"
        run(["ffmpeg", "-y", "-v", "error", "-i", mastered, "-stream_loop", "-1", "-i", bgm,
             "-filter_complex",
             f"[1:a]atrim=0:{total:.2f},volume=0.09,highpass=f=45,"
             f"equalizer=f=2400:t=q:w=1.4:g=-4.5,afade=t=in:d=0.4,afade=t=out:st={max(0, total - 1.0):.2f}:d=1.0[m];"
             "[m][0:a]sidechaincompress=threshold=0.025:ratio=3.5:attack=18:release=320[md];"
             "[0:a][md]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-15:TP=-1.5:LRA=8[a]",
             "-map", "[a]", "-ar", "48000", "-ac", "2", mixed])
        mastered = mixed

    shutil.copy(mastered, pub / "voice.wav")

    scenes = []
    for i, (b, (st, en)) in enumerate(zip(beats, ranges)):
        start = 0.0 if i == 0 else round(max(0.0, st - 0.06), 3)
        end = round(ranges[i + 1][0] - 0.06, 3) if i + 1 < len(beats) else round(total, 3)
        sc = {k: b[k] for k in ("canvas", "kicker", "title", "subtitle", "visual", "sfx") if k in b}
        sc.update(start=start, end=end)
        scenes.append(sc)

    words = caption_words(beats, ranges)
    props = {
        "duration": round(total, 3),
        "voice": f"{slug}/voice.wav",
        "words": words,
        "scenes": scenes,
        "keyword": s.get("keyword", "AI"),
        "handle": s.get("handle", "@neuralvortex_ai"),
        "accentWords": s.get("accent_words", ["Mirror", "Context", "Filter", "Flip", "Gold", "AI", "Free", "10x"]),
        "theme": s.get("theme", "emerald"),
    }
    pfile = work / "props.json"
    pfile.write_text(json.dumps(props, ensure_ascii=False, indent=1), encoding="utf-8")

    npx = "npx.cmd" if sys.platform == "win32" else "npx"
    out = work / "video.mp4"
    run([npx, "remotion", "render", "src/index.ts", "Editorial", str(out), f"--props={pfile}",
         "--codec=h264", "--crf=16", "--audio-bitrate=320k", "--concurrency=4"], cwd=STUDIO)
    # Cover = clean hook frame at 1.5s without mid-sentence captions
    cover_props = {**props, "words": []}
    cpfile = work / "props_cover.json"
    cpfile.write_text(json.dumps(cover_props, ensure_ascii=False, indent=1), encoding="utf-8")
    run([npx, "remotion", "still", "src/index.ts", "Editorial", str(work / "cover.jpg"), f"--props={cpfile}",
         "--frame=45", "--image-format=jpeg"], cwd=STUDIO)
    print("DONE:", out, f"({round(total, 1)}s)")
    return out


if __name__ == "__main__":
    build(Path(sys.argv[1]).resolve())

"""Story-format reel (light pastel explainer, kinetic typography, UI mockups) — the viral 'warning -> truth ->
pivot -> free guide -> comment' structure.   python -m harmis.story output/<slug>/script.json"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

from .config import ROOT
from .v3 import STUDIO, dur, make_sfx, run, voice_track


def build(script_path: Path):
    s = json.loads(script_path.read_text(encoding="utf-8-sig"))
    slug, work, beats = s["slug"], script_path.parent, s["beats"]
    pub = STUDIO / "public" / slug
    if pub.exists():
        shutil.rmtree(pub)
    pub.mkdir(parents=True)

    import os
    if s.get("voice_id"):
        os.environ["CARTESIA_VOICE_ID"] = s["voice_id"]
    if s.get("emotion"):
        os.environ["CARTESIA_EMOTION"] = s["emotion"]
    if s.get("speed"):
        os.environ["CARTESIA_SPEED"] = str(s["speed"])
    mastered, ranges = voice_track(beats, work, "hi-IN-MadhurNeural", "+10%", "+0Hz")
    total = dur(mastered) + 0.6
    # original synthesized music bed, side-chain ducked under the voice (zero copyright risk)
    style = s.get("music", "tech")
    if style:
        music = ROOT / "brand" / "music" / f"{style}.wav"
        if not music.exists():
            run([sys.executable, ROOT / "tools" / "music_synth.py", style, "90", music])
        mixed = work / "mix.wav"
        # music = felt, not followed (cinematic-skill rule): very low, 2.4 kHz dip to clear the voice,
        # side-chain ducked under narration, final -15 LUFS / -1.5 dBTP
        run(["ffmpeg", "-y", "-v", "error", "-i", mastered, "-stream_loop", "-1", "-i", music, "-filter_complex",
             f"[1:a]atrim=0:{total:.2f},volume=0.07,equalizer=f=2400:t=q:w=1.5:g=-4,"
             f"afade=t=out:st={max(0, total - 1.2):.2f}:d=1.2[m];"
             "[m][0:a]sidechaincompress=threshold=0.03:ratio=3:attack=20:release=350[md];"
             "[0:a][md]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-15:TP=-1.5:LRA=9[a]",
             "-map", "[a]", "-ar", "48000", "-ac", "2", mixed])
        mastered = mixed
    shutil.copy(mastered, pub / "voice.wav")

    assets = {}
    if s.get("guide_image"):
        shutil.copy(ROOT / "site" / s["guide_image"], pub / "guide.png")
        assets["@guide"] = f"{slug}/guide.png"
    if s.get("source_url"):
        cached = work / "shots" / "shot_00.png"
        if cached.exists():
            shutil.copy(cached, pub / "shot_00.png")
            assets["@shot_00"] = f"{slug}/shot_00.png"
        else:
            try:
                from .screen_capture import shots
                caps = shots(s["source_url"], work / "shots", [])
                shutil.copy(caps[0][0], pub / "shot_00.png")
                assets["@shot_00"] = f"{slug}/shot_00.png"
            except Exception as e:
                print(f"[story] screenshot skipped ({str(e)[:80]}), using card fallback")
    make_sfx(STUDIO / "public" / "sfx")

    scenes = []
    for i, (b, (st, en)) in enumerate(zip(beats, ranges)):
        start = 0 if i == 0 else round(st - 0.06, 3)
        end = round(ranges[i + 1][0] - 0.06, 3) if i + 1 < len(beats) else round(total, 3)
        sc = {k: b[k] for k in ("bg", "kicker", "lines", "pill", "header", "visual", "note", "size") if k in b}
        if sc.get("visual"):
            sc["visual"] = {k: assets.get(v, v) if isinstance(v, str) else v for k, v in sc["visual"].items()}
        sc.update(start=start, end=end)
        scenes.append(sc)

    props = {"duration": round(total, 3), "voice": f"{slug}/voice.wav", "scenes": scenes,
             "keyword": s.get("keyword", "ANYTHING"), "handle": s.get("handle", "@neuralvortex_ai"),
             "split": bool(s.get("split", False)), "panel": s.get("panel", "physics"),
             "sfx": {"whoosh": "sfx/whoosh.wav", "pop": "sfx/pop.wav", "ding": "sfx/ding.wav", "riser": "sfx/riser.wav"}}
    pfile = work / "props.json"
    pfile.write_text(json.dumps(props, ensure_ascii=False, indent=1), encoding="utf-8")
    npx = "npx.cmd" if sys.platform == "win32" else "npx"
    out = work / "video.mp4"
    run([npx, "remotion", "render", "src/index.ts", "Story", str(out), f"--props={pfile}",
         "--codec=h264", "--crf=16", "--audio-bitrate=320k", "--concurrency=4"], cwd=STUDIO)
    run([npx, "remotion", "still", "src/index.ts", "Story", str(work / "cover.jpg"), f"--props={pfile}",
         "--frame=40", "--image-format=jpeg"], cwd=STUDIO)
    print("DONE:", out)
    return out


if __name__ == "__main__":
    build(Path(sys.argv[1]).resolve())

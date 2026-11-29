"""Premium reel builder (v3): continuous natural voice + broadcast audio chain + Remotion motion design.
  python -m harmis.v3 output/<slug>/script.json [--music path.mp3] [--voice hi-IN-MadhurNeural]
"""
import argparse
import asyncio
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import edge_tts

from .config import ROOT

STUDIO = ROOT / "studio"


def run(cmd, **kw):
    subprocess.run([str(c) for c in cmd], check=True, **kw)


def dur(p):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                          "-of", "csv=p=0", str(p)]).strip())


# ------------------------------------------------------------------ voice
async def _tts(text, mp3, voice, rate, pitch):
    comm = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch, boundary="WordBoundary")
    words = []
    with open(mp3, "wb") as f:
        async for ch in comm.stream():
            if ch["type"] == "audio":
                f.write(ch["data"])
            elif ch["type"] == "WordBoundary":
                s = ch["offset"] / 1e7
                words.append({"text": ch["text"], "start": s, "end": s + ch["duration"] / 1e7})
    return words


def voice_track(beats, work: Path, voice, rate, pitch):
    """ONE continuous TTS pass (no choppy joins) -> mastered voice + per-beat time ranges.
    Uses Cartesia Sonic when CARTESIA_API_KEY + CARTESIA_VOICE_ID are set, else free edge-tts."""
    import os
    text = " ".join(b["voice"].strip() for b in beats)
    if os.getenv("CARTESIA_API_KEY") and os.getenv("CARTESIA_VOICE_ID"):
        try:
            from .cartesia_tts import tts as ctts
            raw = work / "voice_raw.wav"
            words = ctts(text, raw)
            print(f"[v3] Cartesia voice, {len(words)} word timestamps")
        except Exception as e:
            print(f"[v3] Cartesia failed ({str(e)[:80]}), falling back to edge-tts")
            raw = work / "voice_raw.mp3"
            words = asyncio.run(_tts(text, raw, voice, rate, pitch))
    else:
        raw = work / "voice_raw.mp3"
        words = asyncio.run(_tts(text, raw, voice, rate, pitch))
    # beat boundaries: count spoken tokens per beat and walk the boundary list
    counts = [len([w for w in b["voice"].split() if re.search(r"\w", w)]) for b in beats]
    ranges, k = [], 0
    if sum(counts) == len(words):
        for c in counts:
            seg = words[k:k + c]
            ranges.append([seg[0]["start"], seg[-1]["end"]])
            k += c
    else:  # fallback: proportional by characters
        total = dur(raw)
        lens = [len(b["voice"]) for b in beats]
        acc = 0
        for L in lens:
            ranges.append([total * acc / sum(lens), total * (acc + L) / sum(lens)])
            acc += L
        print(f"[v3] boundary mismatch {sum(counts)} vs {len(words)} -> proportional timing")
    # clean broadcast chain (no echo/reverb — that made the voice sound distant):
    # rumble cut, gentle 2:1 compression, light presence lift, de-harsh, two-pass-ish loudness -16 LUFS
    mastered = work / "voice.wav"
    run(["ffmpeg", "-y", "-v", "error", "-i", raw, "-af",
         "highpass=f=75,"
         "acompressor=threshold=-18dB:ratio=2:attack=12:release=180:makeup=2,"
         "equalizer=f=200:t=q:w=1.0:g=1.5,equalizer=f=3000:t=q:w=1.2:g=2,equalizer=f=8000:t=q:w=2:g=-1.5,"
         "loudnorm=I=-16:TP=-1.5:LRA=8",
         "-ar", "48000", "-ac", "2", mastered])
    return mastered, ranges


def caption_words(beats, ranges):
    """Roman Hinglish caption words spread over each beat's spoken time (weighted by length)."""
    out = []
    for b, (s, e) in zip(beats, ranges):
        toks = b["caption"].split()
        weights = [max(2, len(t)) for t in toks]
        tot, acc = sum(weights), 0
        for t, w in zip(toks, weights):
            ws = s + (e - s) * acc / tot
            acc += w
            out.append({"text": t, "start": round(ws, 3), "end": round(s + (e - s) * acc / tot, 3)})
    return out


# ------------------------------------------------------------------ sfx (synthesized = copyright-free)
def make_sfx(d: Path):
    d.mkdir(parents=True, exist_ok=True)
    specs = {
        "whoosh.wav": ["-f", "lavfi", "-i", "anoisesrc=d=0.45:c=pink:a=0.7", "-af",
                       "highpass=f=400,lowpass=f=6000,afade=t=in:d=0.22,afade=t=out:st=0.22:d=0.23,volume=0.8"],
        "pop.wav": ["-f", "lavfi", "-i", "aevalsrc='0.8*sin(2*PI*(500+2500*exp(-35*t))*t)*exp(-22*t)':d=0.18:s=48000"],
        "ding.wav": ["-f", "lavfi", "-i",
                     "aevalsrc='0.35*(sin(2*PI*1318*t)+0.6*sin(2*PI*1975*t))*exp(-4*t)':d=1.2:s=48000"],
        "riser.wav": ["-f", "lavfi", "-i",
                      "aevalsrc='0.25*sin(2*PI*(200+900*t*t)*t)*min(1,t*2)*exp(-3*max(0,t-0.9))':d=1.4:s=48000"],
    }
    for name, args in specs.items():
        p = d / name
        if not p.exists():
            run(["ffmpeg", "-y", "-v", "error", *args, "-ar", "48000", "-ac", "2", p])


# ------------------------------------------------------------------ build
def build(script_path: Path, music: Path | None = None, voice=None):
    s = json.loads(script_path.read_text(encoding="utf-8-sig"))
    slug = s["slug"]
    work = script_path.parent
    pub = STUDIO / "public" / slug
    if pub.exists():
        shutil.rmtree(pub)
    pub.mkdir(parents=True)
    beats = s["beats"]

    mastered, ranges = voice_track(beats, work, voice or s.get("voice", "hi-IN-MadhurNeural"),
                                   s.get("rate", "+10%"), s.get("pitch", "+0Hz"))
    shutil.copy(mastered, pub / "voice.wav")
    total = dur(mastered) + 0.5

    # real website screenshots for phone mockups
    shots_map = {}
    if s.get("source_url"):
        from .screen_capture import shots
        idx = [i for i, b in enumerate(beats) if b.get("shot_text")]
        caps = shots(s["source_url"], work / "shots", [beats[i]["shot_text"] for i in idx])
        shutil.copy(caps[0][0], pub / "shot_00.png")
        shots_map["top"] = (f"{slug}/shot_00.png", [0.5, 0.35])
        for k, i in enumerate(idx):
            pth, focus = caps[k + 1]
            shutil.copy(pth, pub / pth.name)
            shots_map[i] = (f"{slug}/{pth.name}", focus or [0.5, 0.5])

    sfx_dir = STUDIO / "public" / "sfx"
    make_sfx(sfx_dir)

    scenes = []
    for i, (b, (st, en)) in enumerate(zip(beats, ranges)):
        start = 0 if i == 0 else round(st - 0.08, 3)
        end = round(ranges[i + 1][0] - 0.08, 3) if i + 1 < len(beats) else round(total, 3)
        sc = {k: b[k] for k in ("kind", "title", "accent", "kicker", "number", "note", "counter") if b.get(k)}
        sc.update(start=start, end=end)
        if b["kind"] in ("reveal", "point"):
            img, focus = shots_map.get(i, shots_map.get("top", (None, None)))
            if img:
                sc["image"], sc["focus"] = img, focus
        scenes.append(sc)

    props = {"duration": round(total, 3), "voice": f"{slug}/voice.wav", "words": caption_words(beats, ranges),
             "scenes": scenes, "keyword": s.get("keyword", "ANYTHING"), "handle": s.get("handle", "@neuralvortex_ai"),
             "sfx": {"whoosh": "sfx/whoosh.wav", "pop": "sfx/pop.wav", "ding": "sfx/ding.wav", "riser": "sfx/riser.wav"}}
    if music:
        shutil.copy(music, pub / f"music{Path(music).suffix}")
        props["music"] = f"{slug}/music{Path(music).suffix}"
        props["musicVolume"] = 0.10
    pfile = work / "props.json"
    pfile.write_text(json.dumps(props, ensure_ascii=False, indent=1), encoding="utf-8")

    out = work / "video.mp4"
    npx = "npx.cmd" if sys.platform == "win32" else "npx"
    run([npx, "remotion", "render", "src/index.ts", "Reel", str(out), f"--props={pfile}",
         "--codec=h264", "--crf=16", "--audio-bitrate=320k", "--concurrency=4"], cwd=STUDIO)
    # cover = hook frame at 1.2s (counter + FREE stamp visible)
    run([npx, "remotion", "still", "src/index.ts", "Reel", str(work / "cover.jpg"), f"--props={pfile}",
         "--frame=45", "--image-format=jpeg"], cwd=STUDIO)
    print("DONE:", out)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("script")
    ap.add_argument("--music")
    ap.add_argument("--voice")
    a = ap.parse_args()
    build(Path(a.script).resolve(), Path(a.music) if a.music else None, a.voice)

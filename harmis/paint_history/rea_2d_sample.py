"""Reverse-Engineered 2D Animated Sample Producer (Built directly from `rea-video` forensics of @MackExplains7).

Measured `rea-video` DNA preserved 1:1 (adapt mode — 100% original topic & script):
  - Rapid 2.2s–3.4s visual beat cadence (17 beats in ~56s, matching @MackExplains7's 2.40s/shot rhythm!)
  - Opening 3-shot "NO MODERN COMFORT" Red-X hook wave (first 6 seconds!)
  - Clean 2D hand-drawn expressive characters with ZERO heavy dark HUD / ZERO cluttering subtitle walls
  - Alternating 2D story scenes + pure-white comic punchline & animated physics diagram cuts
  - Conversational deadpan narrator + crisp condition-matched SFX on every cut + ducked curious BGM (-14 LUFS)
"""
from __future__ import annotations

import asyncio
import base64
import datetime as dt
import html
import json
import re
import shutil
import subprocess
from pathlib import Path

from playwright.sync_api import sync_playwright

from ..config import OUTPUT_DIR, ROOT

STUDIO_DIR = ROOT / "studio"
AUDIO_DIR = STUDIO_DIR / "public" / "audio"
PUB_DIR = STUDIO_DIR / "public" / "rea_2d_sample"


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


async def _tts(text: str, out_mp3: Path, voice: str = "en-US-ChristopherNeural") -> None:
    import edge_tts
    await edge_tts.Communicate(text, voice=voice, rate="+8%").save(str(out_mp3))


def _synth_beat(text: str, out_wav: Path) -> float:
    tmp = out_wav.with_suffix(".mp3")
    asyncio.run(_tts(text, tmp))
    _run([
        "ffmpeg", "-y", "-v", "error", "-i", str(tmp),
        "-af", "silenceremove=start_periods=1:start_duration=0.03:start_threshold=-46dB,areverse,silenceremove=start_periods=1:start_duration=0.05:start_threshold=-46dB,areverse",
        "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", str(out_wav),
    ])
    tmp.unlink(missing_ok=True)
    return _dur(out_wav)


def build_rea_2d_script() -> dict:
    """17 rapid-fire 2D beats (~2.5-3.4s each) following `rea-video`'s measured @MackExplains7 blueprint."""
    b = "rea_2d_sample"
    return {
        "slug": "2026-11-29_rea2d_how-ancient-humans-survived-minus-40-winters",
        "title": "How Did Ancient Humans Survive -40°C Winters Without Heaters?",
        "pinned_comment": (
            "Did you guess B (buried hot river stones) before the 3-second timer ran out? "
            "Drop your answer below — and tell us which ancient survival mystery we should animate in 2D next!"
        ),
        "tags": [
            "ancient humans winter survival", "ice age history animated", "2d animated explainer",
            "how ancient humans survived", "prehistoric survival", "animated history",
        ],
        "beats": [
            # HOOK WAVE (Shots 1-4: 3 rapid NO-COMFORT Red-X shots + white punchline — exact MackExplains DNA!)
            {
                "id": 1, "mode": "scene_clean", "image": f"{b}/rea2d_01.jpg", "motion": "shake_shiver",
                "vo": "Imagine waking up in the middle of winter and your room is freezing.",
                "sfx": [("pro_ui_pop.mp3", 0.0, 0.7), ("wind_night.mp3", 0.1, 0.25)], "gap": 0.12,
            },
            {
                "id": 2, "mode": "scene_red_x", "image": f"{b}/rea2d_02.jpg", "motion": "snap_in",
                "xPos": [73, 58], "xDelay": 0.35,
                "vo": "Now take away your space heater and thermostat.",
                "sfx": [("pro_impact_cine.mp3", 0.35, 0.85)], "gap": 0.10,
            },
            {
                "id": 3, "mode": "scene_red_x", "image": f"{b}/rea2d_03.jpg", "motion": "snap_in",
                "xPos": [73, 52], "xDelay": 0.30,
                "vo": "Take away your puffy winter jacket and hot coffee too.",
                "sfx": [("pro_hit_exciting.mp3", 0.30, 0.85)], "gap": 0.12,
            },
            {
                "id": 4, "mode": "white_thermometer",
                "vo": "Now drop the temperature straight down to minus forty degrees.",
                "sfx": [("whoosh_deep.mp3", 0.05, 0.75)], "gap": 0.16,
            },
            # CONTRAST & POSE-SWAP GAG (Exact MackExplains Shot #16 caveman contrast + ? reaction!)
            {
                "id": 5, "mode": "scene_clean", "image": f"{b}/rea2d_04.jpg", "motion": "pop_bounce",
                "vo": "Somehow, Ice Age humans lived through that every single year — and didn't even complain.",
                "sfx": [("pro_ui_pop.mp3", 0.0, 0.65)], "gap": 0.14,
            },
            {
                "id": 6, "mode": "scene_callout", "image": f"{b}/rea2d_05.jpg", "motion": "snap_in",
                "calloutKind": "question", "calloutPos": [41, 24], "calloutDelay": 0.40,
                "vo": "Meanwhile, we step outside in a light breeze and immediately regret being alive.",
                "sfx": [("pro_switch_tap.mp3", 0.35, 0.7), ("record_scratch.mp3", 1.8, 0.65)], "gap": 0.18,
            },
            # INTERACTIVE 3-SECOND 2D COMIC QUIZ
            {
                "id": 7, "mode": "white_quiz",
                "question": "HOW DID CAVEMEN HEAT CAVES ALL NIGHT?",
                "options": [
                    "Blazing bonfire till morning",
                    "Glowing river stones buried under dirt",
                    "Doing jumping jacks every hour",
                ],
                "correctIndices": [1],
                "revealWord": "answer is b",
                "vo": "Quick three-second guess: how did cavemen keep caves warm all night without choking on smoke? Three, two, one — answer is B! Buried hot river stones.",
                "sfx": [("pro_ui_pop.mp3", 0.0, 0.65)], "gap": 0.18,
            },
            # TRICK 1: BURIED HOT STONES
            {
                "id": 8, "mode": "scene_callout", "image": f"{b}/rea2d_06.jpg", "motion": "zoom_in",
                "calloutKind": "check", "calloutPos": [82, 26], "calloutDelay": 0.45,
                "vo": "They heated heavy stones in the fire, buried them under sand and pelts, and slept on a homemade floor heater till sunrise.",
                "sfx": [("fire_crackle.mp3", 0.05, 0.35), ("pro_ui_success.mp3", 0.45, 0.7)], "gap": 0.14,
            },
            # TRICK 2: GRASS-STUFFED REINDEER BOOTS + WHITE PUNCHLINE
            {
                "id": 9, "mode": "scene_callout", "image": f"{b}/rea2d_07.jpg", "motion": "pan_slight",
                "calloutKind": "arrow_left", "calloutPos": [76, 56], "calloutDelay": 0.45,
                "vo": "Next, they stuffed dry meadow grass inside double-layered reindeer-hide boots.",
                "sfx": [("pro_marker_line.mp3", 0.40, 0.7)], "gap": 0.12,
            },
            {
                "id": 10, "mode": "white_boot_vs",
                "word": "ACTUALLY WARMER",
                "wordColor": "#16A34A",
                "vo": "Hollow grass fibers wicked away sweat and trapped warm air better than many four-hundred-dollar modern boots.",
                "sfx": [("pro_hit_exciting.mp3", 0.05, 0.8), ("pro_chime.mp3", 1.2, 0.55)], "gap": 0.15,
            },
            # TRICK 3: ANIMAL-FAT WIND SHIELD (Hilarious facial reaction gag!)
            {
                "id": 11, "mode": "scene_clean", "image": f"{b}/rea2d_08.jpg", "motion": "snap_in",
                "vo": "And before heading out? They literally smeared thick animal fat straight onto their faces.",
                "sfx": [("pro_ui_pop.mp3", 0.05, 0.75)], "gap": 0.14,
            },
            {
                "id": 12, "mode": "scene_clean", "image": f"{b}/rea2d_09.jpg", "motion": "pan_slight",
                "vo": "It looked ridiculous — but it worked like an invisible windproof shield against frostbite.",
                "sfx": [("whoosh_fast.mp3", 0.05, 0.7), ("pro_ui_success.mp3", 1.6, 0.6)], "gap": 0.15,
            },
            # TRICK 4: MAMMOTH-BONE HUT + SUNKEN COLD-TRAP PHYSICS DIAGRAM
            {
                "id": 13, "mode": "scene_clean", "image": f"{b}/rea2d_10.jpg", "motion": "zoom_in",
                "vo": "Even their shelters were genius — mammoth-bone domes insulated with thick pelts and snow.",
                "sfx": [("cinema_ping.wav", 0.1, 0.55)], "gap": 0.14,
            },
            {
                "id": 14, "mode": "white_cold_trap",
                "vo": "They dug the doorway LOWER than the sleeping loft, so heavy freezing air sank down while warm air stayed trapped above.",
                "sfx": [("pro_marker_line.mp3", 0.25, 0.75), ("whoosh_fast.mp3", 2.0, 0.5)], "gap": 0.16,
            },
            # PUNCHLINE + FINALE (Exact MackExplains Shot #15 & Shot #25 green upvote arrow homage!)
            {
                "id": 15, "mode": "white_word_slam",
                "word": "HUMBLED.",
                "subWord": "ZERO ELECTRICITY REQUIRED.",
                "wordColor": "#DC2626",
                "vo": "Zero electricity. Pure physics.",
                "sfx": [("record_scratch.mp3", 0.0, 0.8), ("pro_impact_cine.mp3", 0.12, 0.85)], "gap": 0.16,
            },
            {
                "id": 16, "mode": "scene_clean", "image": f"{b}/rea2d_11.jpg", "motion": "shake_shiver",
                "vo": "Meanwhile, we panic if the Wi-Fi drops and the thermostat ticks down two degrees.",
                "sfx": [("pro_ui_pop.mp3", 0.0, 0.65)], "gap": 0.14,
            },
            {
                "id": 17, "mode": "scene_callout", "image": f"{b}/rea2d_12.jpg", "motion": "pop_bounce",
                "calloutKind": "upvote", "calloutPos": [78, 46], "calloutDelay": 0.35,
                "vo": "Comment which survival trick surprised you most — and subscribe for more ancient history made simple!",
                "sfx": [("pro_ui_success.mp3", 0.35, 0.75), ("pro_chime.mp3", 1.8, 0.55)], "gap": 0.0,
            },
        ],
    }


def _mix_audio(work_dir: Path, beats_timed: list[dict], total_dur: float, sfx_events: list[tuple[str, float, float]]) -> Path:
    narration = work_dir / "narration.wav"
    lines = []
    sil0 = work_dir / "sil_lead.wav"
    _run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", "0.20", str(sil0)])
    lines.append(f"file '{sil0.resolve().as_posix()}'\n")
    for idx, b in enumerate(beats_timed):
        lines.append(f"file '{Path(b['_wav']).resolve().as_posix()}'\n")
        if b.get("gap", 0) > 0:
            sg = work_dir / f"sil_g{idx:02d}.wav"
            _run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", f"{b['gap']:.3f}", str(sg)])
            lines.append(f"file '{sg.resolve().as_posix()}'\n")
    silt = work_dir / "sil_tail.wav"
    _run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", "0.60", str(silt)])
    lines.append(f"file '{silt.resolve().as_posix()}'\n")

    clist = work_dir / "concat.txt"
    clist.write_text("".join(lines), encoding="utf-8")
    _run([
        "ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(clist),
        "-af", "highpass=f=80,equalizer=f=3000:t=q:w=1.2:g=2.0,acompressor=threshold=-18dB:ratio=2.6:attack=10:release=130:makeup=2,loudnorm=I=-15:TP=-1.5:LRA=9,aresample=48000",
        "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(narration),
    ])

    sfx_bus = work_dir / "sfx_bus.wav"
    valid = []
    for fn, ts, g in sfx_events:
        cand = AUDIO_DIR / fn
        if not cand.exists():
            cand = AUDIO_DIR / "paint_sfx" / fn
        if cand.exists() and 0 <= ts < total_dur:
            valid.append((cand, ts, g))
    if valid:
        inputs = ["-f", "lavfi", "-t", f"{total_dur:.3f}", "-i", "anullsrc=r=48000:cl=stereo"]
        fc, labels = [], ["[0:a]"]
        for i, (sf, ts, g) in enumerate(valid, 1):
            inputs += ["-i", str(sf)]
            ms = int(round(ts * 1000))
            # Cap long ambient SFX (wind/fire) cleanly to 2.2s so they never bleed into the next joke
            trim = "atrim=0:2.2,afade=t=out:st=1.7:d=0.5," if sf.name in ("wind_night.mp3", "fire_crackle.mp3") else ""
            fc.append(f"[{i}:a]{trim}aformat=sample_rates=48000:channel_layouts=stereo,volume={g:.2f},adelay={ms}|{ms}[s{i}];")
            labels.append(f"[s{i}]")
        fc.append("".join(labels) + f"amix=inputs={len(labels)}:duration=first:normalize=0,alimiter=limit=0.92[out]")
        _run(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", "".join(fc), "-map", "[out]", "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(sfx_bus)])
    else:
        _run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-t", f"{total_dur:.3f}", "-i", "anullsrc=r=48000:cl=stereo", "-c:a", "pcm_s16le", str(sfx_bus)])

    bgm = AUDIO_DIR / "paint_sfx" / "bgm_curious.mp3"
    master = work_dir / "master_audio.m4a"
    fade_st = max(1.0, total_dur - 1.5)
    inputs = ["-i", str(narration), "-i", str(sfx_bus), "-stream_loop", "-1", "-i", str(bgm)]
    graph = (
        "[0:a]aformat=sample_rates=48000:channel_layouts=stereo,asplit=2[v][vk];"
        "[1:a]aformat=sample_rates=48000:channel_layouts=stereo,volume=-4.5dB[sfx];"
        f"[2:a]atrim=0:{total_dur:.3f},asetpts=PTS-STARTPTS,aformat=sample_rates=48000:channel_layouts=stereo,"
        f"equalizer=f=2400:t=q:w=1.1:g=-4.0,afade=t=in:d=0.6,afade=t=out:st={fade_st:.3f}:d=1.4,volume=-15.5dB[m];"
        "[m][vk]sidechaincompress=threshold=0.025:ratio=3.5:attack=30:release=450:makeup=1:knee=4[md];"
        "[v][sfx][md]amix=inputs=3:duration=first:normalize=0,alimiter=limit=0.92:level=disabled"
    )
    r1 = _run(["ffmpeg", "-v", "info", "-y", *inputs, "-filter_complex", graph + ",loudnorm=I=-14.0:TP=-1.5:LRA=10:print_format=json", "-f", "null", "-"])
    m = json.loads(re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r1.stderr, re.S).group(0))
    ln = (
        f"loudnorm=I=-14.0:TP=-1.5:LRA=10:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
        f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true"
    )
    _run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", graph + "," + ln + ",aresample=48000", "-c:a", "aac", "-b:a", "224k", str(master)])
    print(f"[rea2d:audio] Mastered {master} ({_dur(master):.2f}s, {m['input_i']} -> -14.0 LUFS)")
    return master


def _render_2d_thumbnail(hero_img: Path, out_jpg: Path) -> Path:
    b64 = base64.b64encode(hero_img.read_bytes()).decode("ascii")
    doc = f"""<!doctype html><html><head><meta charset="utf-8"><style>
      * {{ box-sizing:border-box; margin:0; padding:0; }}
      body {{ width:1280px; height:720px; overflow:hidden; position:relative; font-family:'Impact','Arial Black',sans-serif; }}
      .bg {{ position:absolute; inset:0; width:100%; height:100%; object-fit:cover; }}
      .right {{
        position:absolute; right:48px; top:50%; transform:translateY(-50%);
        width:590px; text-align:left;
      }}
      .pill {{
        display:inline-block; background:#DC2626; color:#FFF; border:5px solid #18181B;
        padding:10px 24px; border-radius:12px; font-size:38px; letter-spacing:3px;
        box-shadow:8px 8px 0 #18181B; margin-bottom:22px; transform:rotate(-2deg);
      }}
      .big {{
        font-size:138px; line-height:0.92; color:#FACC15;
        -webkit-text-stroke: 6px #18181B; paint-order:stroke fill;
        text-shadow:10px 10px 0 #18181B;
      }}
      .big2 {{
        font-size:112px; line-height:0.96; color:#FFFFFF;
        -webkit-text-stroke: 6px #18181B; paint-order:stroke fill;
        text-shadow:10px 10px 0 #18181B; margin-top:8px;
      }}
    </style></head><body>
      <img class="bg" src="data:image/jpeg;base64,{b64}" />
      <div class="right">
        <div class="pill">NO HEATER?!</div>
        <div class="big">-40°C</div>
        <div class="big2">NO PROBLEM.</div>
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
    blocks = [f"{i}\n{_fmt(b['start'])} --> {_fmt(b['end'])}\n{b['vo']}" for i, b in enumerate(beats_timed, 1)]
    out_srt.write_text("\n\n".join(blocks) + "\n", encoding="utf-8")


def produce_rea_2d_sample() -> Path:
    spec = build_rea_2d_script()
    out_dir = OUTPUT_DIR / "rea_reverse" / "sample_2d_output"
    work = out_dir / "audio_work"
    work.mkdir(parents=True, exist_ok=True)

    for idx in range(1, 13):
        p = PUB_DIR / f"rea2d_{idx:02d}.jpg"
        if not p.exists():
            raise FileNotFoundError(f"Missing 2D scene frame: {p}")

    cursor = 0.20
    beats_timed, sfx_events = [], []
    for b in spec["beats"]:
        wav = work / f"beat_{b['id']:02d}.wav"
        d = _synth_beat(b["vo"], wav)
        t0, t1 = round(cursor, 3), round(cursor + d, 3)
        bt = {k: v for k, v in b.items() if k not in ("sfx", "revealWord")}
        bt["start"] = t0
        bt["end"] = round(t1 + b.get("gap", 0.0), 3)
        bt["_wav"] = str(wav)

        if b["mode"] == "white_quiz" and b.get("revealWord"):
            pos = b["vo"].lower().find(b["revealWord"].lower())
            rev_off = round(d * (pos / max(1, len(b["vo"]))), 2) if pos > 0 else round(d * 0.62, 2)
            bt["revealOffset"] = rev_off
            sfx_events.extend([
                ("pro_clock_tick.mp3", t0 + max(0.4, rev_off - 2.4), 0.72),
                ("pro_clock_tick.mp3", t0 + max(0.7, rev_off - 1.6), 0.72),
                ("pro_clock_tick.mp3", t0 + max(1.0, rev_off - 0.8), 0.72),
                ("pro_ui_success.mp3", t0 + rev_off, 0.90),
            ])
        for sf, off, g in b.get("sfx", []):
            sfx_events.append((sf, t0 + off, g))

        beats_timed.append(bt)
        cursor = t1 + b.get("gap", 0.0)

    total_dur = round(cursor + 0.60, 2)
    beats_timed[-1]["end"] = total_dur

    master = _mix_audio(work, beats_timed, total_dur, sfx_events)
    shutil.copy2(master, PUB_DIR / "master_audio.m4a")

    clean_beats = [{k: v for k, v in bt.items() if k != "_wav"} for bt in beats_timed]
    props = {
        "title": spec["title"],
        "duration": total_dur,
        "audioFile": "rea_2d_sample/master_audio.m4a",
        "beats": clean_beats,
    }
    props_path = out_dir / "props.json"
    props_path.write_text(json.dumps(props, indent=2), encoding="utf-8")

    raw_mp4 = out_dir / "video_raw.mp4"
    _run(
        [
            "npx.cmd", "remotion", "render", "Rea2DSample", str(raw_mp4),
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
    thumb = _render_2d_thumbnail(PUB_DIR / "rea2d_12.jpg", out_dir / "thumbnail.jpg")

    qa_dir = out_dir / "qa_stills"
    qa_dir.mkdir(exist_ok=True)
    for b in [beats_timed[0], beats_timed[1], beats_timed[3], beats_timed[5], beats_timed[6], beats_timed[9], beats_timed[13], beats_timed[16]]:
        ts = b["start"] + (b["end"] - b["start"]) * (0.76 if b["mode"] == "white_quiz" else 0.58)
        _run(["ffmpeg", "-y", "-v", "error", "-ss", f"{ts:.2f}", "-i", str(final_mp4), "-frames:v", "1", str(qa_dir / f"s{b['id']:02d}_{b['mode']}.jpg")])

    meta = {
        "title": spec["title"],
        "description": (
            "Reverse-engineered 2D animated explainer sample built directly from `rea-video` shot forensics: "
            "rapid 2–3s visual beats, expressive 2D characters, pure-white punchlines, and a 3-second interactive quiz!\n\n"
            + spec["pinned_comment"]
        ),
        "tags": spec["tags"],
        "category_id": "27",
        "pinned_comment": spec["pinned_comment"],
        "duration_sec": round(_dur(final_mp4), 2),
        "beat_count": len(beats_timed),
        "avg_sec_per_beat": round(total_dur / len(beats_timed), 2),
        "video": str(final_mp4),
        "thumbnail": str(thumb),
        "created_at": dt.datetime.now(dt.timezone.utc).isoformat(),
    }
    (out_dir / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"[REA-2D DONE] {final_mp4} ({meta['duration_sec']}s, {meta['beat_count']} beats @ {meta['avg_sec_per_beat']}s/cut, {final_mp4.stat().st_size/1e6:.1f} MB)")
    return out_dir


if __name__ == "__main__":
    produce_rea_2d_sample()

"""V5 Prestige Cinema Documentary Producer (`CinemaDoc.tsx` + Art-Directed 16:9 Keyframes + Layered Cinema SFX).

Produces true Netflix / Fern / Veritasium-grade interactive 1080p30 documentaries:
  - 12 cohesive full-bleed art-directed 16:9 cinema scenes with 2.5D camera motion
  - Live interactive psychological experiment run directly on the viewer's own brain (DRM false memory)
  - Layered studio cinema audio: broadcast narration + 25+ millisecond-synced cinema SFX
    (`cinema_riser`, `cinema_subdrop`, `pro_impact_cine`, `pro_air_whoosh`, `record_scratch`,
    `pro_clock_tick`, `pro_shimmer`) + sidechain-ducked Mixkit mystery score mastered to -14.0 LUFS
  - High-CTR 1280x720 editorial thumbnail composited directly on the hero cinema artwork
  - Clean clickable YouTube Chapters + SRT captions + `meta.json`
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
CINEMA_PUBLIC_DIR = STUDIO_DIR / "public" / "cinema_doc" / "brain_memory"


def _run(cmd: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess:
    r = subprocess.run(cmd, cwd=str(cwd) if cwd else None, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"Failed ({r.returncode}): {' '.join(cmd)}\n{r.stderr[-2500:]}\n{r.stdout[-1000:]}")
    return r


def _dur(path: Path) -> float:
    out = _run([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(path),
    ]).stdout.strip()
    return float(out)


async def _edge_tts(text: str, out_mp3: Path, voice: str = "en-US-ChristopherNeural") -> None:
    import edge_tts
    comm = edge_tts.Communicate(text, voice=voice, rate="+4%")
    await comm.save(str(out_mp3))


def _synth_beat(text: str, out_wav: Path, voice: str = "en-US-ChristopherNeural") -> float:
    tmp_mp3 = out_wav.with_suffix(".mp3")
    asyncio.run(_edge_tts(text, tmp_mp3, voice))
    # Only trim leading & trailing silence via areverse (NEVER cut mid-sentence pauses!)
    _run([
        "ffmpeg", "-y", "-v", "error", "-i", str(tmp_mp3),
        "-af", "silenceremove=start_periods=1:start_duration=0.04:start_threshold=-46dB,areverse,silenceremove=start_periods=1:start_duration=0.06:start_threshold=-46dB,areverse",
        "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", str(out_wav),
    ])
    tmp_mp3.unlink(missing_ok=True)
    return _dur(out_wav)


def build_brain_memory_script() -> dict:
    """100% original, deeply researched prestige documentary with LIVE viewer false-memory test."""
    base = "cinema_doc/brain_memory"
    return {
        "slug": "2026-11-25_en_why-your-brain-erases-90-percent-of-memories",
        "title": "Why Your Brain Erases 90% of Your Memories (Live 3-Second Test)",
        "thumb_kicker": "LIVE BRAIN EXPERIMENT",
        "thumb_lines": ["YOUR BRAIN", "IS LYING", "TO YOU"],
        "thumb_sub": "TEST YOURSELF IN 3 SECONDS",
        "pinned_comment": (
            "Be 100% honest — did your brain trick you into thinking 'SLEEP' was on that 6-word list?! "
            "Drop YES or NO below (over 70% of people fail this exact lab test!). "
            "And tell us which mind-bending brain glitch we should investigate next!"
        ),
        "tags": [
            "false memory experiment", "how human memory works", "why your brain lies to you",
            "elizabeth loftus car crash experiment", "memory reconsolidation explained",
            "psychology documentary", "neuroscience explained", "drm false memory test",
            "brain secrets", "veritasium style documentary",
        ],
        "beats": [
            {
                "id": 1,
                "chapter": "The 3-Second Memory Glitch",
                "image": f"{base}/scene_01.jpg",
                "camera": "dramatic_zoom",
                "overlay": "hero_title",
                "kicker": "NEUROSCIENCE INVESTIGATION",
                "headline": "YOUR BRAIN IS REWRITING YOUR PAST",
                "subline": "And in 45 seconds, you'll catch it happening live.",
                "align": "center",
                "vo": "Right now, your brain is quietly deleting ninety percent of everything you experienced this week — and fabricating the missing pieces without asking your permission.",
                "sfx": [("cinema_subdrop.wav", 0.05, 0.85), ("cinema_riser.wav", 5.8, 0.55)],
                "gap": 0.28,
            },
            {
                "id": 2,
                "image": f"{base}/scene_02.jpg",
                "camera": "push_in",
                "overlay": "clean_cinema",
                "vo": "Don't believe me? Picture a coin you have held ten thousand times. Which direction does the face look? Where is the date? Almost nobody gets it right — even though you stared at it yesterday.",
                "sfx": [("pro_impact_cine.mp3", 0.0, 0.65), ("pro_air_whoosh.mp3", 0.05, 0.45)],
                "gap": 0.25,
            },
            {
                "id": 3,
                "chapter": "The Filing Cabinet Myth",
                "image": f"{base}/scene_03.jpg",
                "camera": "pan_right",
                "overlay": "stat_callout",
                "align": "left",
                "kicker": "THE BIGGEST MYTH IN PSYCHOLOGY",
                "statValue": 90,
                "statSuffix": "%",
                "statLabel": "Of daily sensory details discarded before they ever reach long-term storage.",
                "vo": "For centuries, people pictured human memory like a steel filing cabinet — or a security camera recording crisp footage you can simply rewind and replay.",
                "sfx": [("pro_zoom_swipe.mp3", 0.0, 0.5), ("pro_type_soft.mp3", 0.45, 0.4)],
                "gap": 0.22,
            },
            {
                "id": 4,
                "image": f"{base}/scene_04.jpg",
                "camera": "breathe_close",
                "overlay": "quote_evidence",
                "quote": "Every time you recall a memory, your brain physically unlocks it — and saves back an edited version.",
                "author": "MEMORY RECONSOLIDATION • KARIM NADER, MCGILL UNIV.",
                "vo": "Neuroscience discovered the terrifying opposite. Every single time you remember a moment, your brain literally unlocks those neural connections, rebuilds the scene from scratch, and overwrites the original file.",
                "sfx": [("pro_shimmer.mp3", 0.15, 0.55), ("cinema_ping.wav", 2.8, 0.45)],
                "gap": 0.30,
            },
            {
                "id": 5,
                "chapter": "Live Experiment: Remember 6 Words",
                "image": f"{base}/scene_08.jpg",
                "camera": "snap_focus",
                "overlay": "memory_flash",
                "kicker": "LIVE EXPERIMENT • LOCK IN THESE 6 WORDS",
                "flashWords": ["BED", "REST", "AWAKE", "TIRED", "DREAM", "BLANKET"],
                "vo": "Let's prove it on your own brain right now. Read these six words carefully — I will test you in thirty seconds. Bed. Rest. Awake. Tired. Dream. Blanket.",
                "sfx": [
                    ("pro_hit_exciting.mp3", 0.0, 0.65),
                    ("pro_clock_tick.mp3", 3.6, 0.55),
                    ("pro_clock_tick.mp3", 4.5, 0.55),
                    ("pro_clock_tick.mp3", 5.4, 0.55),
                    ("pro_clock_tick.mp3", 6.3, 0.55),
                    ("pro_clock_tick.mp3", 7.2, 0.55),
                    ("pro_clock_tick.mp3", 8.1, 0.55),
                ],
                "gap": 0.45,
            },
            {
                "id": 6,
                "chapter": "The 1974 Car Crash Illusion",
                "image": f"{base}/scene_05.jpg",
                "camera": "push_in",
                "overlay": "stat_callout",
                "align": "right",
                "kicker": "INNOCENCE PROJECT DNA AUDIT",
                "statValue": 69,
                "statSuffix": "%",
                "statLabel": "Of overturned wrongful convictions involved confident eyewitness misidentification.",
                "vo": "Keep those six words locked in your head. Meanwhile, look at why this brain glitch has upended courtrooms worldwide. Nearly seventy percent of DNA-overturned convictions traced back to sincere eyewitnesses whose brains rewrote what they saw.",
                "sfx": [("pro_air_whoosh.mp3", 0.0, 0.55), ("cinema_subdrop.wav", 0.15, 0.7)],
                "gap": 0.25,
            },
            {
                "id": 7,
                "image": f"{base}/scene_06.jpg",
                "camera": "pan_left",
                "overlay": "split_evidence",
                "kicker": "LOFTUS & PALMER • 1974 LAB STUDY",
                "headline": "ONE SINGLE WORD REWROTE THE CRASH",
                "rows": [
                    {"label": "Asked: How fast when cars 'CONTACTED'?", "value": 31.8, "display": "31.8 MPH"},
                    {"label": "Asked: How fast when cars 'HIT'?", "value": 34.0, "display": "34.0 MPH"},
                    {"label": "Asked: How fast when cars 'SMASHED'?", "value": 40.5, "display": "40.5 MPH", "highlight": True},
                ],
                "vo": "In nineteen seventy-four, psychologist Elizabeth Loftus showed volunteers the exact same car-crash film. Just changing one verb — asking how fast the cars smashed instead of hit — made people estimate speeds nearly ten miles per hour higher.",
                "sfx": [("pro_zoom_swipe.mp3", 0.0, 0.55), ("pro_marker_line.mp3", 3.5, 0.5)],
                "gap": 0.22,
            },
            {
                "id": 8,
                "image": f"{base}/scene_07.jpg",
                "camera": "dramatic_zoom",
                "overlay": "stat_callout",
                "align": "left",
                "kicker": "ONE WEEK LATER • FOLLOW-UP QUESTION",
                "statValue": 32,
                "statSuffix": "%",
                "statLabel": "Swore they clearly saw broken glass on the road. There was ZERO glass in the film.",
                "vo": "Worse — one week later, researchers asked if they saw broken glass on the pavement. Nearly a third of the smashed group swore they vividly saw shattered glass. There was zero glass in the original video.",
                "sfx": [("pro_impact_cine.mp3", 0.05, 0.8), ("cinema_riser.wav", 6.2, 0.65)],
                "gap": 0.35,
            },
            {
                "id": 9,
                "chapter": "The 3-Second Brain Trap Reveal",
                "image": f"{base}/scene_08.jpg",
                "camera": "snap_focus",
                "overlay": "interactive_trap",
                "kicker": "TIME'S UP • ANSWER OUT LOUD",
                "trapPrompt": "Was this exact word in our 6-word list?",
                "trapWord": "SLEEP",
                "trapStamp": "NEVER SHOWN",
                "trapProofWords": ["BED", "REST", "AWAKE", "TIRED", "DREAM", "BLANKET"],
                "revealWord": "sleep was never",
                "vo": "Time is up — test your own memory right now. Three, two, one: was the word SLEEP on our six-word list? If your brain shouted yes, you just got caught. Sleep was never shown! Your brain automatically stitched it in from bed, tired, and dream.",
                "sfx": [
                    ("pro_clock_tick.mp3", 2.0, 0.7),
                    ("pro_clock_tick.mp3", 2.9, 0.7),
                    ("pro_clock_tick.mp3", 3.8, 0.7),
                    ("record_scratch.mp3", 6.9, 0.85),
                    ("pro_impact_cine.mp3", 7.1, 0.95),
                ],
                "gap": 0.42,
            },
            {
                "id": 10,
                "chapter": "Why Evolution Designed a Lying Brain",
                "image": f"{base}/scene_09.jpg",
                "camera": "pull_out",
                "overlay": "clean_cinema",
                "vo": "So why would evolution build a mind that edits the past? Because in the ancient wild, remembering every leaf on a tree got you killed. Surviving required one superpower: compressing old fragments to predict tomorrow's danger faster.",
                "sfx": [("pro_air_whoosh.mp3", 0.0, 0.55), ("cinema_subdrop.wav", 0.25, 0.7)],
                "gap": 0.25,
            },
            {
                "id": 11,
                "image": f"{base}/scene_10.jpg",
                "camera": "tilt_up",
                "overlay": "quote_evidence",
                "quote": "Forgetting isn't a bug in your brain — it's nightly maintenance that makes room for new insight.",
                "author": "SYNAPTIC PRUNING • DEEP SLOW-WAVE SLEEP",
                "vo": "Every night during deep sleep, your brain runs an aggressive cleanup sweep called synaptic pruning — literally shrinking weak daytime connections so your vital skills and sharpest lessons lock in stronger by morning.",
                "sfx": [("pro_shimmer.mp3", 0.1, 0.65), ("pro_chime.mp3", 3.6, 0.45)],
                "gap": 0.28,
            },
            {
                "id": 12,
                "chapter": "3 Lab-Proven Ways to Beat the Glitch",
                "image": f"{base}/scene_11.jpg",
                "camera": "push_in",
                "overlay": "hack_steps",
                "headline": "3 PROVEN WAYS TO LOCK IN TRUE MEMORY",
                "steps": [
                    {"num": "01", "title": "WRITE IMMEDIATELY", "detail": "Log exact details before the first sleep cycle rewrites them."},
                    {"num": "02", "title": "ACTIVE RECALL", "detail": "Force retrieval without peeking — effort strengthens neural myelin."},
                    {"num": "03", "title": "SPACED INTERVALS", "detail": "Review on Day 1, Day 3, and Day 7 to defeat the forgetting curve."},
                ],
                "vo": "And you can hack that exact system in three lab-proven moves: capture critical facts immediately before recall mutates them, test yourself without notes, and space reviews across days one, three, and seven.",
                "sfx": [("pro_zoom_swipe.mp3", 0.0, 0.55), ("pro_ui_success.mp3", 3.2, 0.5), ("pro_ui_success.mp3", 5.8, 0.5)],
                "gap": 0.28,
            },
            {
                "id": 13,
                "image": f"{base}/scene_12.jpg",
                "camera": "pull_out",
                "overlay": "finale_cta",
                "kicker": "COMMENT YOUR RESULT BELOW",
                "headline": "DID YOU FALL FOR 'SLEEP'?",
                "subline": "Subscribe for daily science & brain investigations.",
                "align": "left",
                "vo": "Your memory isn't a dusty archive — it's a living prediction machine rewriting itself every time you look back. Comment YES or NO if your brain hallucinated the word sleep, and subscribe for tomorrow's deep dive.",
                "sfx": [("cinema_subdrop.wav", 0.1, 0.8), ("pro_chime.mp3", 4.5, 0.55)],
                "gap": 0.0,
            },
        ],
    }


def _mix_cinema_master_audio(
    work_dir: Path,
    beats_timed: list[dict],
    total_dur: float,
    sfx_events: list[tuple[str, float, float]],
) -> Path:
    """Build layered broadcast cinema audio: narration + cinema SFX + sidechain-ducked mystery score (-14 LUFS)."""
    # 1. Concatenate voice parts into narration.wav
    narration_wav = work_dir / "narration.wav"
    concat_lines = []
    sil_idx = 0
    lead_sil = work_dir / "sil_lead.wav"
    _run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", "0.30", str(lead_sil)])
    concat_lines.append(f"file '{lead_sil.resolve().as_posix()}'\n")

    for b in beats_timed:
        concat_lines.append(f"file '{Path(b['_wav']).resolve().as_posix()}'\n")
        if b.get("gap", 0) > 0:
            sil_idx += 1
            sg = work_dir / f"sil_g{sil_idx:02d}.wav"
            _run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", f"{b['gap']:.3f}", str(sg)])
            concat_lines.append(f"file '{sg.resolve().as_posix()}'\n")

    tail_sil = work_dir / "sil_tail.wav"
    _run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", "0.90", str(tail_sil)])
    concat_lines.append(f"file '{tail_sil.resolve().as_posix()}'\n")

    clist = work_dir / "voice_concat.txt"
    clist.write_text("".join(concat_lines), encoding="utf-8")
    _run([
        "ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(clist),
        "-af", "highpass=f=75,equalizer=f=180:t=q:w=1.2:g=2.0,equalizer=f=3200:t=q:w=1.1:g=2.2,acompressor=threshold=-18dB:ratio=2.8:attack=12:release=140:makeup=2,loudnorm=I=-15:TP=-1.5:LRA=9,aresample=48000",
        "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(narration_wav),
    ])

    # 2. Mix SFX bus onto exact millisecond timestamps
    sfx_bus = work_dir / "sfx_bus.wav"
    valid_sfx = []
    for fname, t_sec, gain in sfx_events:
        cand = AUDIO_DIR / fname
        if not cand.exists():
            cand = AUDIO_DIR / "paint_sfx" / fname
        if cand.exists() and 0.0 <= t_sec < total_dur:
            valid_sfx.append((cand, t_sec, gain))

    if valid_sfx:
        inputs = ["-f", "lavfi", "-t", f"{total_dur:.3f}", "-i", "anullsrc=r=48000:cl=stereo"]
        fc = []
        mix_labels = ["[0:a]"]
        for i, (sf, ts, g) in enumerate(valid_sfx, start=1):
            inputs += ["-i", str(sf)]
            ms = int(round(ts * 1000))
            fc.append(f"[{i}:a]aformat=sample_rates=48000:channel_layouts=stereo,volume={g:.2f},adelay={ms}|{ms}[s{i}];")
            mix_labels.append(f"[s{i}]")
        fc.append("".join(mix_labels) + f"amix=inputs={len(mix_labels)}:duration=first:normalize=0,alimiter=limit=0.92[out]")
        _run(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", "".join(fc), "-map", "[out]", "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(sfx_bus)])
    else:
        _run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-t", f"{total_dur:.3f}", "-i", "anullsrc=r=48000:cl=stereo", "-c:a", "pcm_s16le", str(sfx_bus)])

    # 3. Sidechain-duck Mixkit mystery score + subtle cinema tension bed under narration & SFX -> -14.0 LUFS
    bgm_src = AUDIO_DIR / "paint_sfx" / "bgm_mystery.mp3"
    if not bgm_src.exists():
        bgm_src = AUDIO_DIR / "bgm_dream_837.mp3"
    tension_src = AUDIO_DIR / "cinema_tension_bed.wav"

    master_m4a = work_dir / "master_audio.m4a"
    inputs = ["-i", str(narration_wav), "-i", str(sfx_bus), "-stream_loop", "-1", "-i", str(bgm_src)]
    has_tension = tension_src.exists()
    if has_tension:
        inputs += ["-stream_loop", "-1", "-i", str(tension_src)]

    fade_out_st = max(1.0, total_dur - 2.2)
    graph = (
        "[0:a]aformat=sample_rates=48000:channel_layouts=stereo,asplit=2[v][vk];"
        "[1:a]aformat=sample_rates=48000:channel_layouts=stereo,volume=-5.0dB[sfx];"
        f"[2:a]atrim=0:{total_dur:.3f},asetpts=PTS-STARTPTS,aformat=sample_rates=48000:channel_layouts=stereo,"
        f"equalizer=f=2400:t=q:w=1.2:g=-4.5,afade=t=in:d=1.0,afade=t=out:st={fade_out_st:.3f}:d=2.0,volume=-11.5dB[m];"
    )
    if has_tension:
        graph += (
            f"[3:a]atrim=0:{total_dur:.3f},asetpts=PTS-STARTPTS,aformat=sample_rates=48000:channel_layouts=stereo,"
            f"lowpass=f=220,afade=t=in:d=1.2,afade=t=out:st={fade_out_st:.3f}:d=2.0,volume=-22.0dB[tb];"
            "[m][tb]amix=inputs=2:duration=first:normalize=0[score];"
            "[score][vk]sidechaincompress=threshold=0.025:ratio=3.5:attack=35:release=520:makeup=1:knee=4[md];"
        )
    else:
        graph += "[m][vk]sidechaincompress=threshold=0.025:ratio=3.5:attack=35:release=520:makeup=1:knee=4[md];"

    premix = graph + "[v][sfx][md]amix=inputs=3:duration=first:normalize=0,alimiter=limit=0.92:level=disabled"

    # Two-pass true broadcast loudnorm (-14.0 LUFS)
    r1 = _run(["ffmpeg", "-v", "info", "-y", *inputs, "-filter_complex", premix + ",loudnorm=I=-14.0:TP=-1.5:LRA=10:print_format=json", "-f", "null", "-"])
    m = json.loads(re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r1.stderr, re.S).group(0))
    ln = (
        f"loudnorm=I=-14.0:TP=-1.5:LRA=10:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
        f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true"
    )
    _run([
        "ffmpeg", "-v", "error", "-y", *inputs,
        "-filter_complex", premix + "," + ln + ",aresample=48000",
        "-c:a", "aac", "-b:a", "224k", str(master_m4a),
    ])
    print(f"[audio] Mastered cinema soundtrack: {master_m4a} ({_dur(master_m4a):.2f}s, {m['input_i']} -> -14.0 LUFS)")
    return master_m4a


def _write_srt(beats_timed: list[dict], out_srt: Path) -> None:
    def _fmt(sec: float) -> str:
        ms = int(round(max(0.0, sec) * 1000))
        return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"

    blocks, idx = [], 1
    for b in beats_timed:
        words = b["vo"].split()
        t0, t1 = b["start"], b["end"]
        span = max(0.3, t1 - t0)
        chunks = [words[i : i + 8] for i in range(0, len(words), 8)]
        total_c = sum(len(" ".join(c)) for c in chunks) or 1
        cur = t0
        for ci, cw in enumerate(chunks):
            txt = " ".join(cw)
            nxt = t1 if ci == len(chunks) - 1 else min(t1, cur + span * len(txt) / total_c)
            blocks.append(f"{idx}\n{_fmt(cur)} --> {_fmt(nxt)}\n{txt}")
            idx += 1
            cur = nxt
    out_srt.write_text("\n\n".join(blocks) + "\n", encoding="utf-8")


def _render_cinema_thumbnail(hero_img: Path, out_jpg: Path, kicker: str, lines: list[str], sub: str) -> Path:
    b64 = base64.b64encode(hero_img.read_bytes()).decode("ascii")
    hl_html = "".join(
        f'<div class="hl {"hl-gold" if i == 1 else ""}">{html.escape(ln)}</div>'
        for i, ln in enumerate(lines[:3])
    )
    doc = f"""<!doctype html><html><head><meta charset="utf-8"><style>
      * {{ box-sizing:border-box; margin:0; padding:0; }}
      body {{
        width:1280px; height:720px; overflow:hidden; position:relative;
        background:#05070B; font-family:'Impact','Arial Black','Segoe UI',sans-serif;
      }}
      .bg {{ position:absolute; inset:0; width:100%; height:100%; object-fit:cover; filter:contrast(1.1) saturate(1.12); }}
      .scrim {{
        position:absolute; inset:0;
        background:linear-gradient(90deg, rgba(4,6,11,0.92) 0%, rgba(4,6,11,0.72) 44%, rgba(4,6,11,0.08) 76%, rgba(4,6,11,0.22) 100%);
      }}
      .wrap {{
        position:relative; z-index:2; height:100%;
        display:flex; flex-direction:column; justify-content:center;
        padding:0 68px; max-width:760px;
      }}
      .kicker {{
        display:inline-block; align-self:flex-start;
        background:#EF4444; color:#FFF;
        font-family:'Segoe UI',Arial,sans-serif; font-weight:900;
        font-size:24px; letter-spacing:3.5px; padding:10px 20px; border-radius:6px;
        margin-bottom:20px; box-shadow:0 10px 28px rgba(239,68,68,0.45);
      }}
      .hl {{
        font-size:122px; line-height:0.92; color:#FFFFFF; letter-spacing:2px;
        text-shadow:0 10px 30px rgba(0,0,0,0.9);
      }}
      .hl-gold {{
        color:#FBBF24;
        text-shadow:0 0 38px rgba(245,158,11,0.55), 0 10px 30px rgba(0,0,0,0.9);
      }}
      .sub {{
        margin-top:24px; display:inline-block; align-self:flex-start;
        border-left:6px solid #38BDF8; padding-left:18px;
        font-family:'Segoe UI',Arial,sans-serif; font-size:28px; font-weight:800;
        color:#E2E8F0; letter-spacing:1.8px; text-shadow:0 4px 16px rgba(0,0,0,0.95);
      }}
    </style></head><body>
      <img class="bg" src="data:image/jpeg;base64,{b64}" />
      <div class="scrim"></div>
      <div class="wrap">
        <div class="kicker">{html.escape(kicker)}</div>
        {hl_html}
        <div class="sub">{html.escape(sub)}</div>
      </div>
    </body></html>"""
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={"width": 1280, "height": 720})
        page.set_content(doc)
        page.screenshot(path=str(out_jpg), type="jpeg", quality=93)
        browser.close()
    return out_jpg


def produce_v5_cinema_film() -> Path:
    spec = build_brain_memory_script()
    out_dir = OUTPUT_DIR / "cinema_v5" / spec["slug"]
    audio_work = out_dir / "audio_work"
    audio_work.mkdir(parents=True, exist_ok=True)

    # 1. Verify all 12 art-directed 16:9 keyframes exist in studio/public/cinema_doc/brain_memory/
    for idx in range(1, 13):
        p = CINEMA_PUBLIC_DIR / f"scene_{idx:02d}.jpg"
        if not p.exists():
            raise FileNotFoundError(f"Missing art-directed cinema frame: {p}")

    # 2. Synthesize per-beat broadcast voiceover & compute exact timestamps
    cursor = 0.30
    beats_timed: list[dict] = []
    sfx_events: list[tuple[str, float, float]] = []
    chapters: list[str] = []

    for b in spec["beats"]:
        wav = audio_work / f"beat_{b['id']:02d}.wav"
        d = _synth_beat(b["vo"], wav)
        t0 = round(cursor, 3)
        t1 = round(cursor + d, 3)

        if b.get("chapter"):
            mm, ss = int(t0) // 60, int(t0) % 60
            chapters.append(f"{mm:02d}:{ss:02d} {b['chapter']}")

        bt = {k: v for k, v in b.items() if k not in ("sfx", "chapter", "revealWord")}
        bt["start"] = t0
        bt["end"] = round(t1 + b.get("gap", 0.0), 3)
        bt["_wav"] = str(wav)

        # Compute exact word-level offset for the interactive_trap twist!
        if b.get("overlay") == "interactive_trap" and b.get("revealWord"):
            vo_low = b["vo"].lower()
            pos = vo_low.find(b["revealWord"].lower())
            if pos > 0:
                frac = pos / max(1, len(vo_low))
                rev_off = round(d * frac, 2)
                bt["revealOffsetSec"] = rev_off
                # Sync record scratch + impact hit right onto the exact reveal word!
                sfx_events.append(("pro_clock_tick.mp3", t0 + max(0.5, rev_off - 3.0), 0.72))
                sfx_events.append(("pro_clock_tick.mp3", t0 + max(0.8, rev_off - 2.0), 0.72))
                sfx_events.append(("pro_clock_tick.mp3", t0 + max(1.1, rev_off - 1.0), 0.72))
                sfx_events.append(("record_scratch.mp3", t0 + max(0.2, rev_off - 0.15), 0.85))
                sfx_events.append(("pro_impact_cine.mp3", t0 + rev_off, 0.95))
            else:
                bt["revealOffsetSec"] = round(d * 0.52, 2)
        else:
            for sf_name, sf_off, sf_gain in b.get("sfx", []):
                if sf_off < d + b.get("gap", 0.0):
                    sfx_events.append((sf_name, t0 + sf_off, sf_gain))

        beats_timed.append(bt)
        cursor = t1 + b.get("gap", 0.0)

    total_dur = round(cursor + 0.90, 2)
    beats_timed[-1]["end"] = total_dur

    # 3. Mix layered cinema master audio (-14.0 LUFS) and copy into studio/public
    master_m4a = _mix_cinema_master_audio(audio_work, beats_timed, total_dur, sfx_events)
    pub_audio = CINEMA_PUBLIC_DIR / "master_audio.m4a"
    shutil.copy2(master_m4a, pub_audio)

    # 4. Write Remotion props.json
    clean_beats = [{k: v for k, v in bt.items() if k != "_wav"} for bt in beats_timed]
    props = {
        "title": spec["title"],
        "duration": total_dur,
        "audioFile": "cinema_doc/brain_memory/master_audio.m4a",
        "accent": "#F59E0B",
        "secondary": "#38BDF8",
        "beats": clean_beats,
    }
    props_path = out_dir / "props.json"
    props_path.write_text(json.dumps(props, indent=2), encoding="utf-8")

    # 5. Render 1080p30 CinemaDoc via Remotion
    raw_mp4 = out_dir / "video_raw.mp4"
    _run(
        [
            "npx.cmd", "remotion", "render", "CinemaDoc", str(raw_mp4),
            "--props", str(props_path),
            "--codec", "h264",
            "--crf", "20",
            "--concurrency", "2",
            "--gl", "angle",
        ],
        cwd=STUDIO_DIR,
    )

    # 6. Faststart optimize final video.mp4 (crisp 1080p30, cleanly packaged)
    final_mp4 = out_dir / "video.mp4"
    _run([
        "ffmpeg", "-y", "-v", "error", "-i", str(raw_mp4),
        "-c:v", "libx264", "-preset", "fast", "-crf", "22", "-pix_fmt", "yuv420p",
        "-c:a", "copy", "-movflags", "+faststart", str(final_mp4),
    ])

    # 7. Write SRT captions & high-CTR 1280x720 thumbnail
    _write_srt(beats_timed, out_dir / "captions.srt")
    thumb = _render_cinema_thumbnail(
        CINEMA_PUBLIC_DIR / "scene_12.jpg",
        out_dir / "thumbnail.jpg",
        spec["thumb_kicker"],
        spec["thumb_lines"],
        spec["thumb_sub"],
    )

    # 8. Extract 6 QA frames across the finished video.mp4
    qa_dir = out_dir / "qa_stills"
    qa_dir.mkdir(exist_ok=True)
    for b in [beats_timed[0], beats_timed[2], beats_timed[4], beats_timed[6], beats_timed[8], beats_timed[11], beats_timed[12]]:
        ts = b["start"] + (b["end"] - b["start"]) * (0.72 if b["overlay"] == "interactive_trap" else 0.55)
        _run(["ffmpeg", "-y", "-v", "error", "-ss", f"{ts:.2f}", "-i", str(final_mp4), "-frames:v", "1", str(qa_dir / f"b{b['id']:02d}_{b['overlay']}.jpg")])

    desc = "\n".join([
        "Right now, your brain is erasing 90% of what you saw this week — and quietly rewriting the rest. "
        "Take the live 6-word false-memory experiment inside this video and see if your own mind tricks you in 3 seconds.",
        "",
        "Chapters:",
        *chapters,
        "",
        "Studies Referenced:",
        "- Deese-Roediger-McDermott (DRM) False Memory Paradigm (1959 / 1995)",
        "- Prof. Elizabeth Loftus & John Palmer — Car Crash Verb Experiment (1974)",
        "- Prof. Karim Nader (McGill University) — Memory Reconsolidation",
        "- Innocence Project Eyewitness Identification DNA Audit",
        "",
        "Comment below: Did your brain tell you 'SLEEP' was on the list? YES or NO!",
        "",
        "#neuroscience #psychology #memory #brainsecrets #scienceexplainer #documentary",
    ])
    meta = {
        "title": spec["title"],
        "description": desc,
        "tags": spec["tags"],
        "category_id": "27",
        "pinned_comment": spec["pinned_comment"],
        "duration_sec": round(_dur(final_mp4), 2),
        "chapters": chapters,
        "video": str(final_mp4),
        "thumbnail": str(thumb),
        "created_at": dt.datetime.now(dt.timezone.utc).isoformat(),
    }
    (out_dir / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"[V5 CINEMA DONE] {final_mp4} ({meta['duration_sec']}s, {final_mp4.stat().st_size / 1e6:.1f} MB) + thumb -> {thumb}")
    return out_dir


if __name__ == "__main__":
    produce_v5_cinema_film()

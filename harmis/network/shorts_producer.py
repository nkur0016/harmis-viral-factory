"""Unified 5-Skill 9:16 Viral Shorts/Reels + 4-Page PDF Lead Magnet + Anti-Slop QA Engine.

Combines craft laws from all 5 installed skills:
  1. `viral-reel-factory`: Kallaway 9-part pacing, bright/dark pattern interrupts, Mixkit sidechain-ducked
     upbeat groove (-13.5 LUFS), action-matched SFX, 4-page PDF Lead Magnet + `site/drops.json` vault
  2. `cinematic-film`: Real Wikimedia Commons PD/CC-BY archival photos, red-string evidence cards, stamps
  3. `motionmaxxing`: Measured 9f decelerating entry curves, zero page chrome/HUD, animated counters, QA gate
  4. `video-shotcraft`: 2.5D perspective `PageCam` browser frames & live UI/code walkthroughs
  5. `3dviz-pro-max`: Deterministic 3D projection canvas (helix / planet / turbine cutaways — zero GPU flake)

Produces per Short/Reel:
  - `video.mp4` (1080x1920, 30fps, H.264, -13.5 LUFS broadcast audio)
  - `cover_9x16.jpg` (clean hook frame for Instagram Reels cover)
  - `captions.srt` (exact word-chunk SRT subtitles)
  - `guide.pdf` (4-page A4 downloadable PDF when `ch['pdf_guide']` is True, mirrored to `site/guides/`)
  - `meta.json` (YouTube Shorts + Instagram Trial Reel metadata + Auto-DM keyword + first comments)
  - `qa_sheet.jpg` & `qa_report.json` (automated anti-slop frame/motion/audio gate)
"""
from __future__ import annotations

import asyncio
import base64
import concurrent.futures
import datetime as dt
import html
import json
import math
import re
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageStat
from playwright.sync_api import sync_playwright

from .. import llm_router
from ..config import ROOT
from .channels import (
    AUDIO_ROOT,
    bgm_path_for,
    get_channel,
    mark_topic_done,
    next_topic,
    shorts_output_root_for,
    slugify,
)
from .curated_scripts import get_curated_short
from .skia_producer import fetch_commons_photos
from .skia_shorts import render_short_skia

STAGE_HTML = Path(__file__).resolve().parent / "shorts_stage.html"
SITE_DIR = ROOT / "site"
SITE_GUIDES_DIR = SITE_DIR / "guides"

HOOK_MODES = [
    "Contrarian Myth-Buster (open by shattering a common assumption with a concrete number)",
    "Hidden Mechanism Reveal (open with a visual paradox: how does X do Y without Z?)",
    "Cost/Time Trap Flip (open with what 99% of people waste, then show the 3-step fix)",
    "Case-File Investigation (open with a specific date/place/event and a sudden turning point)",
    "Live 3-Step Blueprint (open with exact tangible outcome achievable in under 5 minutes)",
]


def _run(cmd: list[str]) -> subprocess.CompletedProcess:
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"Command failed ({r.returncode}): {' '.join(cmd)}\n{r.stderr[-1800:]}")
    return r


def _ffprobe_duration(path: Path) -> float:
    out = _run([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(path),
    ]).stdout.strip()
    return float(out)


def _img_to_data_uri(path: Path) -> str:
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    ext = path.suffix.lower().lstrip(".")
    mime = "png" if ext == "png" else "jpeg"
    return f"data:image/{mime};base64,{b64}"


def _pick_default_3d_mesh(ch: dict) -> str:
    st = ch.get("short_style", "")
    if "paper" in st or "ancient_body" in ch["id"]:
        return "helix"
    if "cosmos" in st or "abyss" in ch["id"]:
        return "planet"
    return "turbine"


def _allowed_visual_types(ch: dict) -> list[str]:
    st = ch.get("short_style", "")
    if st in ("paper_3d", "blueprint_3d", "cosmos_3d", "vigyan_3d"):
        return ["hero_stat", "mesh_3d", "vs_split", "steps_card", "bar_chart", "dm_cta"]
    if st in ("evidence_board", "archival_slate"):
        return ["archival_photo", "hero_stat", "vs_split", "steps_card", "bar_chart", "dm_cta"]
    if st in ("motionmaxxing_shotcraft", "blueprint_keynote"):
        return ["hero_stat", "vs_split", "browser_cam", "steps_card", "bar_chart", "dm_cta"]
    return ["hero_stat", "vs_split", "steps_card", "bar_chart", "browser_cam", "dm_cta"]


def plan_short_script(ch: dict, topic: str, slot_index: int = 0) -> dict:
    """Generate a high-retention 7-beat Kallaway short script + 4-page PDF guide via multi-model LLM router."""
    hook_style = HOOK_MODES[slot_index % len(HOOK_MODES)]
    is_in = ch["region"] == "IN"
    lang_rule = (
        "Write voiceover in crisp, bright conversational Roman Hinglish (easy Indian spoken Hinglish using Latin alphabet, "
        "natural punctuation, 10-18 words per beat). Keep headlines punchy English/Hinglish (3-6 words)."
        if is_in
        else "Write voiceover in sharp, authoritative American English (11-19 words per beat, punchy rhythm, zero fluff). "
             "Keep headlines 3-5 bold words."
    )
    visual_types = _allowed_visual_types(ch)
    mesh_default = _pick_default_3d_mesh(ch)
    cta_instruction = (
        f"Beat 6 MUST use visual.type='dm_cta' with keyword='{ch['dm_keyword']}', offering our FREE 4-page PDF checklist/setup kit."
        if ch.get("auto_dm")
        else "Beat 6 MUST use visual.type='hero_stat' or 'dm_cta' with a sharp retention loop / question to drive comments & full-doc clicks."
    )

    system = (
        f"You are a senior viral short-form director for '{ch['name']}' ({ch['region']} region, niche: {ch['niche']}). "
        f"Current year is 2026: use up-to-date 2026 tool/product names (e.g. Google AI Studio, Gemini, NotebookLM, Gemini CLI — NEVER outdated names like Bard). "
        f"Return ONLY valid JSON with real, verifiable facts. Never invent fake statistics, fake news, or personalized financial/medical advice."
    )
    prompt = f"""Create a viral 38-second 7-beat YouTube Short & Instagram Reel script.
TOPIC: {topic}
HOOK STYLE FOR THIS SLOT: {hook_style}
LANGUAGE RULE: {lang_rule}
ALLOWED VISUAL TYPES: {visual_types}
DEFAULT 3D MESH (when using mesh_3d): "{mesh_default}"
CTA RULE: {cta_instruction}

BEAT ARCHITECTURE (exactly 7 beats, ~5s each = ~35-42s total):
- Beat 0: Pattern-Interrupt Hook (specific number or surprising contrast)
- Beat 1: Curiosity Lock-In (why 99% miss this / the real mechanism)
- Beat 2: Core Proof / Step 1 (visual.type = "{visual_types[1]}")
- Beat 3: Rehook Twist / Data Split (use canvas "grid" or "light" for pattern interrupt, visual.type = "vs_split" or "bar_chart")
- Beat 4: Deep Mechanism / Step 2-3 (visual.type = "steps_card" with 3 concise items)
- Beat 5: Concrete Payoff / Takeaway (visual.type = "{visual_types[0]}" or "browser_cam")
- Beat 6: Value-Ramp CTA & Comment Trigger (keyword "{ch['dm_keyword']}")

JSON SCHEMA:
{{
  "title": "Punchy YouTube Shorts title <= 75 chars with #shorts",
  "wikimedia_query": "2-4 English keywords for a real archival/science photo on Wikimedia Commons",
  "keyword": "{ch['dm_keyword']}",
  "beats": [
    {{
      "canvas": "dark" | "light" | "grid",
      "headline": "3-5 PUNCHY WORDS",
      "accent_word": "ONE_KEY_WORD_FROM_HEADLINE",
      "subline": "Short 5-8 word concrete context line",
      "voice": "11-18 words spoken aloud clearly",
      "sfx": "impact" | "whoosh" | "pop" | "type" | "paper" | "tick" | "ping",
      "visual": {{
        "type": "hero_stat | vs_split | steps_card | archival_photo | browser_cam | mesh_3d | bar_chart | dm_cta",
        "value": "e.g. $0 or 4,500 YRS (for hero_stat)",
        "label": "Short caption under stat or 3D model",
        "mesh": "{mesh_default}",
        "left_tag": "OLD", "left_val": "X", "left_desc": "short",
        "right_tag": "NEW", "right_val": "Y", "right_desc": "short",
        "items": [{{"title": "Step 1", "sub": "concise detail"}}, {{"title": "Step 2", "sub": "detail"}}, {{"title": "Step 3", "sub": "detail"}}],
        "bars": [{{"label": "Old", "val": "20%", "pct": 25}}, {{"label": "New", "val": "95%", "pct": 95}}],
        "url": "https://official-tool-or-source", "badge": "LIVE DEMO", "code": "step command or highlight",
        "stamp": "VERIFIED", "caption": "archival caption",
        "keyword": "{ch['dm_keyword']}", "title": "COMMENT {ch['dm_keyword']}", "sub": "Instant Free PDF Kit in DM"
      }}
    }}
  ],
  "yt_description": "3-4 line engaging SEO description with hashtags",
  "tags": ["tag1", "tag2", "tag3", "tag4", "tag5", "shorts"],
  "pinned_comment": "High-engagement pinned question or CTA comment",
  "ig_caption": "Punchy Instagram Reel caption with clear CTA + 6 niche hashtags",
  "ig_first_comment": "Conversation-starting first comment",
  "guide": {{
    "title": "Actionable 4-Page Mini-Guide Title",
    "subtitle": "Step-by-step verified blueprint by {ch['name']}",
    "steps": ["Action step 1", "Action step 2", "Action step 3"],
    "sections": [
      {{"heading": "Page 1: Core Breakdown", "bullets": ["Concrete point 1", "Concrete point 2", "Concrete point 3"]}},
      {{"heading": "Page 2: Step-by-Step Blueprint", "bullets": ["Action 1", "Action 2", "Action 3"]}},
      {{"heading": "Page 3: Common Mistakes to Avoid", "bullets": ["Pitfall 1", "Pitfall 2", "Pitfall 3"]}},
      {{"heading": "Page 4: Verified Resources & Checklist", "bullets": ["Checklist item 1", "Checklist item 2", "Checklist item 3"]}}
    ]
  }}
}}"""

    try:
        raw = llm_router.generate(prompt, system=system, json_mode=True, temperature=0.82)
        plan = json.loads(raw)
        if not isinstance(plan.get("beats"), list) or len(plan["beats"]) < 5:
            raise ValueError("LLM returned fewer than 5 beats")
        return plan
    except Exception as exc:
        print(f"[short:{ch['alias']}] LLM plan fallback triggered ({str(exc)[:90]})")
        return _deterministic_fallback_plan(ch, topic)


def _deterministic_fallback_plan(ch: dict, topic: str) -> dict:
    kw = ch.get("dm_keyword", "GUIDE")
    mesh = _pick_default_3d_mesh(ch)
    is_in = ch["region"] == "IN"
    short_head = " ".join(topic.split()[:5]).upper()
    beats = [
        {
            "canvas": "dark",
            "headline": short_head,
            "accent_word": short_head.split()[0],
            "subline": f"{ch['name']} Deep Breakdown",
            "voice": f"Kya aap jaante hain {topic}? Ninety nine percent log iska asli mechanism miss kar dete hain." if is_in
                     else f"Almost nobody understands {topic} — and the real mechanism behind it changes everything.",
            "sfx": "impact",
            "visual": {"type": "hero_stat", "value": "99%", "label": "MISS THIS MECHANISM"},
        },
        {
            "canvas": "grid",
            "headline": "OLD WAY VS REALITY",
            "accent_word": "REALITY",
            "subline": "Why standard assumptions break down",
            "voice": "Pehle log guess aur slow methods use karte the, par verified system bilkul alag kaam karta hai." if is_in
                     else "Conventional wisdom blames luck or scale, when the actual physics comes down to one design shift.",
            "sfx": "whoosh",
            "visual": {
                "type": "vs_split",
                "left_tag": "MYTH", "left_val": "SLOW", "left_desc": "Guesswork & wasted effort",
                "right_tag": "SYSTEM", "right_val": "10X", "right_desc": "Verified structural edge",
            },
        },
        {
            "canvas": "dark",
            "headline": "INSIDE THE MECHANISM",
            "accent_word": "MECHANISM",
            "subline": "Live 3D visual breakdown",
            "voice": "Jab hum ise 3D cutaway mein dekhte hain, to har ek layer ka exact role samajh aa jata hai." if is_in
                     else "Zoom into the core geometry and you immediately see why this architecture refuses to fail.",
            "sfx": "ping",
            "visual": {"type": "mesh_3d", "mesh": mesh, "label": "3D CORE STRUCTURE"},
        },
        {
            "canvas": "light",
            "headline": "3 VERIFIED STEPS",
            "accent_word": "VERIFIED",
            "subline": "Zero fluff practical blueprint",
            "voice": "Step one exact bottleneck identify karo. Step two smart workflow apply karo. Step three result verify karo." if is_in
                     else "Step one isolates the stress point. Step two redirects the load. Step three locks in stability.",
            "sfx": "pop",
            "visual": {
                "type": "steps_card",
                "items": [
                    {"title": "Isolate Core Bottleneck", "sub": "Cut wasted friction first"},
                    {"title": "Apply Exact Mechanism", "sub": "Use verified blueprint"},
                    {"title": "Compound Daily Output", "sub": "Repeatable measurable result"},
                ],
            },
        },
        {
            "canvas": "dark",
            "headline": "THE MEASURED IMPACT",
            "accent_word": "IMPACT",
            "subline": "Before vs after comparison",
            "voice": "Data clearly dikhata hai ki sahi framework apply karne par efficiency kai guna badh jati hai." if is_in
                     else "Measure the output side by side and the performance gap becomes impossible to ignore.",
            "sfx": "whoosh",
            "visual": {
                "type": "bar_chart",
                "bars": [
                    {"label": "Standard", "val": "1x", "pct": 24},
                    {"label": "Optimized", "val": "4x", "pct": 60},
                    {"label": "System", "val": "10x", "pct": 95},
                ],
            },
        },
        {
            "canvas": "light",
            "headline": f"COMMENT {kw}",
            "accent_word": kw,
            "subline": "Free 4-page verified PDF blueprint",
            "voice": f"Poora step by step free PDF kit chahiye to neeche {kw} comment karo aur video save kar lo." if is_in
                     else f"Drop {kw} in the comments for the breakdown and subscribe to {ch['name']} for daily deep dives.",
            "sfx": "type",
            "visual": {"type": "dm_cta", "badge": "FREE 4-PAGE PDF KIT", "title": f"COMMENT {kw}", "keyword": kw, "sub": "Link in DM & Pinned Comment"},
        },
    ]
    return {
        "title": f"{topic[:82]} #shorts",
        "wikimedia_query": " ".join(re.findall(r"[A-Za-z]{4,}", topic)[:3]) or "science engineering architecture",
        "keyword": kw,
        "beats": beats,
        "yt_description": f"{topic}\n\nDaily breakdowns by {ch['name']}. #shorts",
        "tags": list(ch["keywords"][:8]) + ["shorts"],
        "pinned_comment": f"Comment '{kw}' below for the complete checklist & tell us what topic to break down next!",
        "ig_caption": f"{topic}\n\nComment '{kw}' to get the FREE 4-page PDF guide in your DM!\n\n#shorts #reels #{slugify(ch['name']).replace('-', '')}",
        "ig_first_comment": f"Comment '{kw}' below — complete step-by-step PDF kit turant DM mein aayega!" if is_in else f"Which part surprised you most? Drop '{kw}' below!",
        "guide": {
            "title": topic,
            "subtitle": f"Verified 4-Page Quick-Action Blueprint — {ch['name']}",
            "steps": ["Audit your current setup", "Apply the 3-step mechanism", "Verify & automate daily"],
            "sections": [
                {"heading": "Page 1: Core Mechanism", "bullets": [topic, "Why conventional methods stall", "Key insight to remember"]},
                {"heading": "Page 2: 3-Step Execution", "bullets": ["Step 1: Isolate bottleneck", "Step 2: Apply exact system", "Step 3: Measure result"]},
                {"heading": "Page 3: Pitfalls to Avoid", "bullets": ["Skipping verification", "Over-complicating tools", "Inconsistent cadence"]},
                {"heading": "Page 4: Action Checklist", "bullets": ["Bookmark official resources", "Test once end-to-end", f"Follow {ch['handles'][0]} for daily drops"]},
            ],
        },
    }


async def _synth_edge_clip(text: str, out_mp3: Path, voice: str, rate: str, pitch: str) -> None:
    import edge_tts
    comm = edge_tts.Communicate(text, voice=voice, rate=rate, pitch=pitch)
    await comm.save(str(out_mp3))


def _synthesize_beats_audio(ch: dict, beats: list[dict], work_dir: Path) -> tuple[Path, list[dict], list[dict]]:
    """Synthesize per-beat bright mastered voice + exact beat timings + word-chunk captions + SFX events."""
    audio_dir = work_dir / "audio"
    audio_dir.mkdir(parents=True, exist_ok=True)
    voice = ch.get("short_voice") or ch["voice"]
    rate = "+12%" if ch["region"] == "IN" else "+8%"
    pitch = "+1Hz" if ch["region"] == "IN" else "+0Hz"

    beat_wavs: list[Path] = []
    timed_beats: list[dict] = []
    caption_chunks: list[dict] = []
    sfx_events: list[tuple[float, str, float]] = []
    cursor = 0.0

    sfx_map = {
        "impact": ("pro_hit_exciting.mp3", 0.36),
        "whoosh": ("pro_air_whoosh.mp3", 0.32),
        "pop": ("pro_ui_pop.mp3", 0.36),
        "type": ("pro_type_hard.mp3", 0.34),
        "paper": ("pro_paper_slide.mp3", 0.34),
        "tick": ("pro_clock_tick.mp3", 0.36),
        "ping": ("cinema_ping.wav", 0.34),
    }

    for idx, b in enumerate(beats):
        raw_mp3 = audio_dir / f"beat_{idx:02d}.mp3"
        clean_wav = audio_dir / f"beat_{idx:02d}.wav"
        spoken = re.sub(r"\s+", " ", str(b.get("voice", "")).strip())
        if not spoken:
            spoken = str(b.get("headline", "Watch closely."))
        fallback_voice = "hi-IN-MadhurNeural" if ch["region"] == "IN" else "en-US-ChristopherNeural"
        for v_try in (voice, fallback_voice):
            try:
                asyncio.run(_synth_edge_clip(spoken, raw_mp3, v_try, rate, pitch))
                if raw_mp3.exists() and raw_mp3.stat().st_size > 600:
                    break
            except Exception:
                continue
        if not raw_mp3.exists() or raw_mp3.stat().st_size <= 600:
            raise RuntimeError(f"TTS failed on beat {idx} for {ch['id']}")

        # Crisp broadcast EQ + dead-air trim (>0.14s) + gentle pad of 0.10s for tight rapid-cut pacing
        _run([
            "ffmpeg", "-y", "-v", "error", "-i", str(raw_mp3),
            "-af",
            "silenceremove=start_periods=1:start_silence=0.03:start_threshold=-42dB:"
            "stop_periods=-1:stop_duration=0.15:stop_threshold=-40dB,"
            "highpass=f=80,equalizer=f=170:t=q:w=1.0:g=2.0,equalizer=f=420:t=q:w=1.2:g=-1.8,"
            "equalizer=f=3200:t=q:w=1.1:g=2.8,acompressor=threshold=-16dB:ratio=3:attack=8:release=110:makeup=2.2,"
            "apad=pad_dur=0.12",
            "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(clean_wav),
        ])
        raw_mp3.unlink(missing_ok=True)
        d = _ffprobe_duration(clean_wav)
        beat_wavs.append(clean_wav)

        tb = dict(b)
        tb["start"] = round(cursor, 3)
        tb["end"] = round(cursor + d, 3)
        timed_beats.append(tb)

        # Action-matched SFX on beat onset (+ typing ticks for dm_cta)
        sf_key = str(b.get("sfx", "whoosh")).lower()
        sf_file, sf_vol = sfx_map.get(sf_key, ("pro_air_whoosh.mp3", 0.30))
        if (AUDIO_ROOT / sf_file).exists():
            sfx_events.append((max(0.0, cursor + 0.02), sf_file, sf_vol))
        if (b.get("visual") or {}).get("type") == "dm_cta" and (AUDIO_ROOT / "click.mp3").exists():
            for k in range(4):
                sfx_events.append((cursor + 0.22 + k * 0.12, "click.mp3", 0.28))

        # Word-chunk captions (3 words per chunk for instant mobile readability)
        words = spoken.split()
        chunk_size = 3
        chunks = [" ".join(words[i:i + chunk_size]) for i in range(0, len(words), chunk_size)] or [spoken]
        weights = [max(3, len(c)) for c in chunks]
        tot_w = sum(weights)
        acc = 0.0
        for c_txt, w in zip(chunks, weights):
            c0 = cursor + (d * acc / tot_w)
            acc += w
            c1 = cursor + (d * acc / tot_w)
            caption_chunks.append({"start": round(c0, 3), "end": round(c1, 3), "text": c_txt})

        cursor += d

    # Concat voice beats losslessly
    vlist = audio_dir / "voice_concat.txt"
    vlist.write_text("".join(f"file '{p.resolve().as_posix()}'\n" for p in beat_wavs), encoding="utf-8")
    voice_master = audio_dir / "voice_master.wav"
    _run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(vlist), "-c", "copy", str(voice_master)])
    total_dur = _ffprobe_duration(voice_master)

    # Mix voice + sidechain-ducked Mixkit BGM + action-matched SFX -> broadcast -13.5 LUFS
    final_mix = audio_dir / "final_mix.m4a"
    bgm = bgm_path_for(ch["id"], is_short=True)

    inputs = ["-i", str(voice_master)]
    f_parts = []
    mix_labels = ["[0:a]"]
    idx_in = 1

    if bgm and bgm.exists():
        inputs += ["-stream_loop", "-1", "-i", str(bgm)]
        bgm_vol = 0.19 if ch["region"] == "IN" else 0.15
        f_parts.append(
            f"[{idx_in}:a]atrim=0:{total_dur:.2f},highpass=f=45,equalizer=f=2400:t=q:w=1.3:g=-4.2,"
            f"volume={bgm_vol},afade=t=in:d=0.2,afade=t=out:st={max(0, total_dur - 0.9):.2f}:d=0.9[bgm_raw];"
            f"[bgm_raw][0:a]sidechaincompress=threshold=0.025:ratio=3.2:attack=12:release=180[bgm_duck]"
        )
        mix_labels.append("[bgm_duck]")
        idx_in += 1

    # Add up to 14 timed SFX inputs
    for s_time, s_name, s_vol in sfx_events[:14]:
        sp = AUDIO_ROOT / s_name
        if not sp.exists():
            continue
        ms = max(0, int(round(s_time * 1000)))
        inputs += ["-i", str(sp)]
        lbl = f"[sfx{idx_in}]"
        f_parts.append(f"[{idx_in}:a]aresample=48000,aformat=channel_layouts=stereo,volume={s_vol:.2f},adelay={ms}|{ms}{lbl}")
        mix_labels.append(lbl)
        idx_in += 1

    f_parts.append(
        f"{''.join(mix_labels)}amix=inputs={len(mix_labels)}:duration=first:normalize=0,"
        f"loudnorm=I=-13.5:TP=-1.2:LRA=5[out]"
    )
    _run([
        "ffmpeg", "-y", "-v", "error", *inputs,
        "-filter_complex", ";".join(f_parts),
        "-map", "[out]", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", str(final_mix),
    ])
    return final_mix, timed_beats, caption_chunks


def _render_frame_chunk(args: tuple) -> int:
    stage_uri, spec, frames_dir, start_f, end_f, fps = args
    frames_dir = Path(frames_dir)
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--disable-gpu-sandbox", "--font-render-hinting=none"])
        page = browser.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
        page.goto(stage_uri, wait_until="load")
        page.evaluate("(s) => window.initSpec(s)", spec)
        page.wait_for_timeout(150)
        for f in range(start_f, end_f):
            page.evaluate("(t) => window.renderAt(t)", f / fps)
            page.screenshot(path=str(frames_dir / f"f_{f:05d}.jpg"), type="jpeg", quality=92)
        browser.close()
    return end_f - start_f


def _write_srt(chunks: list[dict], out_srt: Path) -> None:
    def _fmt(sec: float) -> str:
        ms = int(round(max(0.0, sec) * 1000))
        return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"
    blocks = [f"{i+1}\n{_fmt(c['start'])} --> {_fmt(c['end'])}\n{c['text']}" for i, c in enumerate(chunks)]
    out_srt.write_text("\n\n".join(blocks) + "\n", encoding="utf-8")


def _render_pdf_guide(ch: dict, plan: dict, slug: str, work_dir: Path) -> Path | None:
    """Render a real 4-page A4 downloadable PDF Lead Magnet & register in `site/drops.json`."""
    if not ch.get("pdf_guide"):
        return None
    g = plan.get("guide") or {}
    p = ch["palette"]
    sections = g.get("sections") or [
        {"heading": "Page 1: Core Breakdown", "bullets": g.get("steps", ["Audit", "Apply", "Verify"])}
    ]
    pages_html = []
    for idx, sec in enumerate(sections[:4]):
        bullets = "".join(f"<li>{html.escape(str(b))}</li>" for b in (sec.get("bullets") or [])[:5])
        pages_html.append(f"""
        <section class="page">
          <div class="top-bar" style="background:{p['accent']};">
            <span>{html.escape(ch['name'].upper())} · {html.escape(ch['handles'][0])}</span>
            <span>PAGE {idx + 1} / {min(4, len(sections))}</span>
          </div>
          <div class="content">
            {f'<h1>{html.escape(str(g.get("title", plan["title"])))}</h1><p class="sub">{html.escape(str(g.get("subtitle", "")))}</p>' if idx == 0 else ''}
            <h2 style="color:{p['accent']};">{html.escape(str(sec.get('heading', f'Part {idx+1}')))}</h2>
            <ul>{bullets}</ul>
          </div>
          <div class="footer">Free Verified Guide · Comment <strong>{html.escape(ch['dm_keyword'])}</strong> on {html.escape(ch['handles'][0])} for daily drops</div>
        </section>""")

    doc_html = f"""<!doctype html><html><head><meta charset="utf-8"><style>
      @page {{ size: A4; margin: 0; }}
      * {{ box-sizing:border-box; margin:0; padding:0; }}
      body {{ font-family:'Segoe UI',Arial,sans-serif; color:#0F172A; background:#FFF; }}
      .page {{ width:210mm; height:297mm; page-break-after:always; display:flex; flex-direction:column; justify-content:space-between; }}
      .top-bar {{ padding:14mm 18mm; color:#FFF; font-weight:900; font-size:13pt; letter-spacing:1.5px; display:flex; justify-content:space-between; }}
      .content {{ flex:1; padding:18mm; }}
      h1 {{ font-size:26pt; line-height:1.12; margin-bottom:6mm; color:#0F172A; }}
      .sub {{ font-size:13pt; color:#475569; margin-bottom:12mm; font-weight:600; }}
      h2 {{ font-size:19pt; margin-bottom:8mm; border-bottom:3px solid #E2E8F0; padding-bottom:3mm; }}
      ul {{ list-style:none; display:flex; flex-direction:column; gap:7mm; }}
      li {{ font-size:14pt; line-height:1.45; padding:6mm 7mm; background:#F8FAFC; border-left:5px solid {p['accent']}; border-radius:6px; font-weight:600; }}
      .footer {{ padding:9mm 18mm; background:#F1F5F9; color:#334155; font-size:11pt; text-align:center; }}
    </style></head><body>{''.join(pages_html)}</body></html>"""

    pdf_path = work_dir / "guide.pdf"
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page()
        page.set_content(doc_html)
        page.pdf(path=str(pdf_path), format="A4", print_background=True, margin={"top": "0", "bottom": "0", "left": "0", "right": "0"})
        browser.close()

    # Mirror to site/guides/ and register in site/drops.json
    try:
        SITE_GUIDES_DIR.mkdir(parents=True, exist_ok=True)
        pub_name = f"{ch['alias']}_{slug}.pdf"
        shutil.copy2(pdf_path, SITE_GUIDES_DIR / pub_name)
        drops_f = SITE_DIR / "drops.json"
        if drops_f.exists():
            db = json.loads(drops_f.read_text(encoding="utf-8-sig"))
            drops = db.get("drops", [])
            drop_id = f"{ch['alias']}-{slug}"
            if not any(d.get("id") == drop_id for d in drops):
                drops.insert(0, {
                    "id": drop_id,
                    "channel": ch["name"],
                    "keyword": ch["dm_keyword"],
                    "date": dt.date.today().strftime("%d %b %Y"),
                    "category": ch["region"] + " · " + ch["name"],
                    "title": f"{g.get('title', plan['title'])} (PDF)",
                    "summary": g.get("subtitle", ""),
                    "steps": (g.get("steps") or [])[:3],
                    "url": f"guides/{pub_name}",
                    "cta": "Open Free Guide (PDF) ->",
                    "note": f"Free PDF · {ch['handles'][0]}",
                })
                db["drops"] = drops[:200]
                drops_f.write_text(json.dumps(db, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception as exc:
        print(f"[pdf:{ch['alias']}] vault sync skipped ({exc})")
    return pdf_path


def run_video_qa(work_dir: Path) -> dict:
    """Automated Anti-Slop QA Gate (inspired by motionmaxxing look.py): checks decode, blank frames, motion, audio."""
    work_dir = Path(work_dir)
    mp4 = work_dir / "video.mp4"
    if not mp4.exists():
        raise FileNotFoundError(f"Missing {mp4}")

    probe = json.loads(_run([
        "ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(mp4)
    ]).stdout)
    v_stream = next((s for s in probe.get("streams", []) if s.get("codec_type") == "video"), {})
    a_stream = next((s for s in probe.get("streams", []) if s.get("codec_type") == "audio"), {})
    dur = float(probe.get("format", {}).get("duration", 0))
    width, height = int(v_stream.get("width", 0)), int(v_stream.get("height", 0))

    # Measure audio mean volume (ensure non-silent!)
    vol_res = subprocess.run(
        ["ffmpeg", "-i", str(mp4), "-af", "volumedetect", "-f", "null", "-"],
        capture_output=True, text=True,
    )
    m_vol = re.search(r"mean_volume:\s*([-0-9.]+)\s*dB", vol_res.stderr)
    mean_db = float(m_vol.group(1)) if m_vol else -99.0

    # Extract 5 evenly spaced QA frames + compute variance & inter-frame motion delta
    qa_dir = work_dir / "_qa"
    qa_dir.mkdir(exist_ok=True)
    imgs: list[Image.Image] = []
    stds: list[float] = []
    for i, frac in enumerate((0.08, 0.28, 0.50, 0.72, 0.90)):
        ts = max(0.1, dur * frac)
        fp = qa_dir / f"q_{i}.jpg"
        _run(["ffmpeg", "-y", "-v", "error", "-ss", f"{ts:.2f}", "-i", str(mp4), "-frames:v", "1", "-q:v", "4", str(fp)])
        im = Image.open(fp).convert("RGB")
        imgs.append(im)
        st = ImageStat.Stat(im)
        stds.append(round(sum(st.stddev) / 3.0, 2))

    deltas: list[float] = []
    for a, b in zip(imgs, imgs[1:]):
        diff = ImageChops.difference(a.resize((270, 480)), b.resize((270, 480)))
        deltas.append(round(sum(ImageStat.Stat(diff).mean) / 3.0, 2))

    # Build 5-frame horizontal QA contact sheet
    tw, th = 270, 480
    sheet = Image.new("RGB", (tw * len(imgs), th), (12, 16, 24))
    for i, im in enumerate(imgs):
        sheet.paste(im.resize((tw, th), Image.Resampling.LANCZOS), (i * tw, 0))
    sheet_path = work_dir / "qa_sheet.jpg"
    sheet.save(sheet_path, quality=88)
    shutil.rmtree(qa_dir, ignore_errors=True)

    checks = {
        "g0_decodes_and_hd": width >= 1080 and height >= 1920,
        "g0_duration_ok": 12.0 <= dur <= 62.0,
        "g0_audio_present_and_audible": bool(a_stream) and mean_db > -34.0,
        "g2_no_blank_frames": all(s >= 12.0 for s in stds),
        "g2_motion_present": bool(deltas) and max(deltas) >= 3.0,
    }
    report = {
        "passed": all(checks.values()),
        "width": width,
        "height": height,
        "duration_sec": round(dur, 2),
        "mean_audio_db": mean_db,
        "frame_stddevs": stds,
        "frame_motion_deltas": deltas,
        "checks": checks,
        "qa_sheet": str(sheet_path),
    }
    (work_dir / "qa_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def produce_short(
    ch_id: str,
    topic: str | None = None,
    slot_index: int = 0,
    workers: int = 6,
    fps: int = 30,
    preview_max_sec: float | None = None,
    use_playwright: bool = False,
) -> Path:
    """End-to-end production of one 9:16 viral Short/Reel + cover + PDF guide + automated QA audit."""
    ch = get_channel(ch_id)
    curated = get_curated_short(ch["id"], slot_index=slot_index, topic=topic)
    if curated is not None:
        chosen_topic = curated["topic"]
        from_queue = True
        plan = curated
        print(f"\n=== [SHORT:{ch['alias']} #{slot_index + 1}] {ch['name']} (CURATED · {ch['short_style']}) :: {chosen_topic} ===", flush=True)
    else:
        chosen_topic, from_queue = next_topic(ch["id"], topic)
        print(f"\n=== [SHORT:{ch['alias']} #{slot_index + 1}] {ch['name']} ({ch['short_style']}) :: {chosen_topic} ===", flush=True)
        plan = plan_short_script(ch, chosen_topic, slot_index=slot_index)

    date_tag = dt.date.today().isoformat()
    slug = f"s{slot_index + 1}_{slugify(chosen_topic, 34)}"
    work_dir = shorts_output_root_for(ch["id"]) / f"{date_tag}_{slug}"
    work_dir.mkdir(parents=True, exist_ok=True)

    beats = [dict(b) for b in plan["beats"]]
    if preview_max_sec and preview_max_sec > 0:
        beats = beats[:4]

    # Attach real Wikimedia Commons archival photo if any beat uses archival_photo (or evidence/slate world)
    needs_photo = any((b.get("visual") or {}).get("type") == "archival_photo" for b in beats)
    photos = []
    if needs_photo or ch["short_style"] in ("evidence_board", "archival_slate"):
        photos = fetch_commons_photos(plan.get("wikimedia_query", chosen_topic), work_dir / "photos", limit=2)
        if photos:
            photo_fp = work_dir / "photos" / photos[0]["file"]
            uri = _img_to_data_uri(photo_fp)
            for b in beats:
                v = dict(b.get("visual") or {})
                if v.get("type") == "archival_photo":
                    v["photo_data_uri"] = uri
                    v["image_path"] = str(photo_fp)
                b["visual"] = v
            credits_lines = [
                f"- {p.get('title', p['id'])}: {p.get('credit', 'Wikimedia Commons')} ({p.get('license', 'PD')}) {p.get('source', '')}"
                for p in photos
            ]
            (work_dir / "credits.md").write_text("# Archival Media Credits\n\n" + "\n".join(credits_lines) + "\n", encoding="utf-8")
        else:
            for b in beats:
                v = dict(b.get("visual") or {})
                if v.get("type") == "archival_photo":
                    v["type"] = "mesh_3d"
                    v["mesh"] = v.get("mesh") or _pick_default_3d_mesh(ch)
                b["visual"] = v

    # Synthesize mastered voice + Mixkit BGM + action-matched SFX
    mix_audio, timed_beats, caption_chunks = _synthesize_beats_audio(ch, beats, work_dir)
    total_dur = _ffprobe_duration(mix_audio)

    spec = {
        "channel_id": ch["id"],
        "short_style": ch["short_style"],
        "palette": ch["palette"],
        "dm_keyword": plan.get("keyword", ch["dm_keyword"]),
        "beats": timed_beats,
        "caption_chunks": caption_chunks,
    }
    (work_dir / "spec.json").write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8")

    final_mp4 = work_dir / "video.mp4"
    cover_jpg = work_dir / "cover_9x16.jpg"

    if not use_playwright:
        # Blazing-fast Native Skia C++ 1080x1920 pipeline (~30-45s per full 40s Short!)
        render_short_skia(
            spec,
            audio_path=mix_audio,
            out_mp4=final_mp4,
            cover_out=cover_jpg,
            total_dur=total_dur,
            fps=fps,
            workers=workers,
        )
    else:
        total_frames = max(30, int(math.ceil(total_dur * fps)))
        frames_dir = work_dir / "_frames"
        if frames_dir.exists():
            shutil.rmtree(frames_dir)
        frames_dir.mkdir(parents=True)
        n_workers = max(1, min(workers, 6))
        chunk = math.ceil(total_frames / n_workers)
        tasks = []
        stage_uri = STAGE_HTML.as_uri()
        for i in range(n_workers):
            sf = i * chunk
            ef = min(total_frames, (i + 1) * chunk)
            if sf < ef:
                tasks.append((stage_uri, spec, str(frames_dir), sf, ef, fps))
        with concurrent.futures.ProcessPoolExecutor(max_workers=len(tasks)) as pool:
            list(pool.map(_render_frame_chunk, tasks))
        _run([
            "ffmpeg", "-y", "-v", "error",
            "-framerate", str(fps), "-i", str(frames_dir / "f_%05d.jpg"),
            "-i", str(mix_audio),
            "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
            "-c:a", "copy", "-shortest", "-movflags", "+faststart",
            str(final_mp4),
        ])
        cover_idx = min(total_frames - 1, max(12, int(fps * 0.7)))
        shutil.copy2(frames_dir / f"f_{cover_idx:05d}.jpg", cover_jpg)
        shutil.rmtree(frames_dir, ignore_errors=True)

    # SRT captions + optional 4-page PDF guide
    _write_srt(caption_chunks, work_dir / "captions.srt")
    pdf_path = _render_pdf_guide(ch, plan, slug, work_dir)

    # Automated Anti-Slop QA Gate
    qa = run_video_qa(work_dir)
    print(f"[QA:{ch['alias']}] passed={qa['passed']} | {qa['width']}x{qa['height']} | {qa['duration_sec']}s | audio={qa['mean_audio_db']}dB | std={qa['frame_stddevs']}", flush=True)

    meta = {
        "channel_id": ch["id"],
        "alias": ch["alias"],
        "region": ch["region"],
        "channel_name": ch["name"],
        "is_short": True,
        "slot_index": slot_index,
        "topic": chosen_topic,
        "title": str(plan.get("title", f"{chosen_topic[:80]} #shorts"))[:100],
        "description": str(plan.get("yt_description", chosen_topic)),
        "tags": plan.get("tags", ch["keywords"])[:20],
        "category_id": ch["category_id"],
        "pinned_comment": str(plan.get("pinned_comment", "")),
        "ig_caption": str(plan.get("ig_caption", plan.get("yt_description", ""))),
        "ig_first_comment": str(plan.get("ig_first_comment", "")),
        "dm_keyword": plan.get("keyword", ch["dm_keyword"]),
        "duration_sec": qa["duration_sec"],
        "qa_passed": qa["passed"],
        "video": str(final_mp4),
        "cover": str(cover_jpg),
        "guide_pdf": str(pdf_path) if pdf_path else None,
        "created_at": dt.datetime.now(dt.timezone.utc).isoformat(),
    }
    (work_dir / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

    if from_queue and topic is None:
        mark_topic_done(ch["id"], chosen_topic)

    return work_dir

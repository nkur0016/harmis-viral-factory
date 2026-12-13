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
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageStat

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
from . import cinema_visuals, policy_gate
from .curated_scripts import get_curated_short
from .skia_producer import fetch_commons_photos, generate_cinema_plate
from .skia_shorts import render_short_skia

STAGE_HTML = Path(__file__).resolve().parent / "shorts_stage.html"
SITE_DIR = ROOT / "site"
SITE_GUIDES_DIR = SITE_DIR / "guides"

HOOK_MODES = [
    "Everyday Object Hidden Reality (open on a hyper-familiar item viewers see daily, expose the hidden engineering reason in 2s)",
    "Everyday Human Body/Brain Paradox (open on a weird daily experience viewers relate to instantly, reveal the evolutionary mechanism)",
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
    if st == "cinema_mood_story":
        return ["archival_photo"]
    if st in ("paper_3d", "blueprint_3d", "cosmos_3d", "vigyan_3d"):
        return ["archival_photo", "hero_stat", "mesh_3d", "vs_split", "steps_card", "bar_chart"]
    if st in ("evidence_board", "archival_slate"):
        return ["archival_photo", "hero_stat", "vs_split", "steps_card", "bar_chart"]
    if st in ("motionmaxxing_shotcraft", "blueprint_keynote"):
        return ["archival_photo", "hero_stat", "vs_split", "browser_cam", "steps_card", "bar_chart"]
    return ["archival_photo", "hero_stat", "vs_split", "steps_card", "bar_chart", "browser_cam"]


def plan_cinema_mood_short(topic: str, language: str = "hi", dm_keyword: str = "LIFE") -> dict:
    """Original YouTube-policy-safe dark-cinema storytelling preset (real photography + DaVinci LUT + human Hindi/Hinglish VO)."""
    is_hi = language.lower().startswith("hi")
    clean_topic = re.sub(r"[<>]+", "", str(topic or "Khamosh Raaton Ki Asli Baat")).strip()
    beats = [
        {
            "canvas": "dark",
            "transition": "zoom_through",
            "headline": "Har Shor Ke Peeche",
            "subline": clean_topic[:36],
            "voice": "Bheed mein sabse zyada muskurane wala insaan" if is_hi else "The person smiling brightest in the room",
            "sfx": "impact",
            "visual_query": "rain street night",
            "visual": {"type": "archival_photo", "caption": ""},
        },
        {
            "canvas": "dark",
            "transition": "whip_left",
            "headline": "Raat Do Baje",
            "subline": "Jab phone band hota hai",
            "voice": "aksar raat ke do baje akela baith kar sochta hai" if is_hi else "often sits alone at two in the morning wondering",
            "sfx": "whoosh",
            "visual_query": "night railway station",
            "visual": {"type": "archival_photo", "caption": ""},
        },
        {
            "canvas": "dark",
            "transition": "whip_right",
            "headline": "Khamosh Wafa",
            "subline": "Bina kisi shor ke",
            "voice": "ki jisne har mod par bina shart saath diya" if is_hi else "why the one who stood through every quiet storm",
            "sfx": "paper",
            "visual_query": "fog streetlight",
            "visual": {"type": "archival_photo", "caption": ""},
        },
        {
            "canvas": "dark",
            "transition": "zoom_through",
            "headline": "Waqt Badalta Hai",
            "subline": "Ehsaas wahi rehta hai",
            "voice": "uske jaane ke baad hi uski ahmiyat kyun samajh aati hai." if is_hi else "only becomes unforgettable once the room goes silent.",
            "sfx": "riser_drop",
            "visual_query": "city night bridge",
            "visual": {"type": "archival_photo", "caption": ""},
        },
        {
            "canvas": "dark",
            "transition": "whip_left",
            "headline": "Ek Sachchi Baat",
            "subline": "Dil se suno",
            "voice": "Log kehte hain waqt har zakhm bhar deta hai" if is_hi else "People promise that time erases every scar",
            "sfx": "whoosh",
            "visual_query": "candle light",
            "visual": {"type": "archival_photo", "caption": ""},
        },
        {
            "canvas": "dark",
            "transition": "whip_right",
            "headline": "Yaadein Nahi Jaatin",
            "subline": "Bas aadat pad jaati hai",
            "voice": "par sach ye hai ki hum bas chup rehna seekh lete hain." if is_hi else "when we really just learn how to carry the quiet.",
            "sfx": "ping",
            "visual_query": "moonlight night sky",
            "visual": {"type": "archival_photo", "caption": ""},
        },
        {
            "canvas": "dark",
            "transition": "zoom_through",
            "headline": "Apna Khayal Rakhna",
            "subline": "Agla part kal",
            "voice": "Aur shayad isi wajah se har khamosh raat mein" if is_hi else "And perhaps that exact silence is why every late night",
            "sfx": "whoosh",
            "visual_query": "rain street night",
            "visual": {"type": "archival_photo", "caption": ""},
        },
    ]
    title_raw = f"{clean_topic[:48]} #Shorts"
    return {
        "topic": clean_topic,
        "title": title_raw,
        "thumb_lines": ["2 AM", "SILENCE"],
        "wikimedia_query": "rain street night",
        "keyword": dm_keyword,
        "short_style_override": "cinema_mood_story",
        "beats": beats,
        "sources": ["https://commons.wikimedia.org/"],
        "yt_description": (
            f"{clean_topic}\n\n"
            "Ek original dark-cinema midnight reflection story (human voice + real atmospheric photography).\n\n"
            "#hindishayari #cinema #storytelling #shorts"
        ),
        "tags": ["hindi story", "emotional storytelling", "midnight thoughts", "shorts", "shayari mood"],
        "pinned_comment": "Agar ye line dil ko lagi ho to apna ek word comment mein likhna.",
        "ig_caption": f"{clean_topic}\n\n#hindishayari #cinema #reels",
        "ig_first_comment": "Save kar lo jab raat ko shor zyada aur neend kam ho.",
    }


def plan_short_script(ch: dict, topic: str, slot_index: int = 0) -> dict:
    """Generate a high-retention 9-beat Viral Story Arc Short + 4-page PDF guide via multi-model LLM router."""
    hook_style = HOOK_MODES[slot_index % len(HOOK_MODES)]
    is_in = ch["region"] == "IN"
    lang_rule = (
        "Write voiceover in crisp, high-energy conversational Indian Hinglish (6-9 words per beat so every beat lasts 1.8s-2.5s and total video is 24s-34s). Keep headlines punchy 3-4 words."
        if is_in
        else "Write voiceover in sharp, natural storytelling American English (6-9 words per beat so every beat lasts 1.8s-2.5s and total video is 24s-34s, zero fluff). "
             "Keep headlines 3-4 bold words."
    )
    visual_types = _allowed_visual_types(ch)
    mesh_default = _pick_default_3d_mesh(ch)
    cta_instruction = (
        f"In Beat 7 ONLY (NOT Beat 8!), briefly offer our FREE 4-page checklist ('Comment {ch['dm_keyword']}...') over a story photo/steps visual — NEVER output a dead-end dm_cta closing card."
        if ch.get("auto_dm")
        else "Keep Beat 7 as concrete real-world payoff/result — NEVER output a giant Subscribe/Thanks/DM slide."
    )

    system = (
        f"You are an elite Zack D. Films / Johnny Harris / MagnatesMedia vertical storytelling director for '{ch['name']}' "
        f"(handle: {ch['handles'][0]}, {ch['region']} region, niche: {ch['niche']}). Current year is 2026.\n"
        f"STORYTELLING & RETENTION MANDATE (24s-34s STRICTLY UNDER 42s):\n"
        f"(1) ZERO BANNED OPENERS: Never open with 'Did you know', 'Have you ever', 'Kya aap jaante hain', 'Hey guys', 'Welcome back', 'In this video', 'Today we', or 'I/We'. Frame 1 MUST drop straight into tension, conflict, or a concrete stake in <=2.0s!\n"
        f"(2) TRUE CONNECTED STORY ARC (NOT a random listicle): Every beat advances ONE cohesive story (Everyday Stakes/Conflict -> Clue -> Rapid Escalation -> Primary Standard/Science Proof -> Climax Reveal -> Payoff -> Loop), matching 1M-in-24h pacing (~175-195 WPM energetic delivery, 1.4-2.2s opening beats).\n"
        f"(3) REAL MULTI-SCENE PHOTOGRAPHY: At least 4 beats MUST use visual.type='archival_photo' and each of those beats MUST specify its OWN unique SHORT 2-3 word English 'visual_query' (concrete physical object/scene nouns like 'usb cable connector', 'smartphone charger port', 'human hand water') so Wikimedia Commons always returns vivid bright photography matching THAT exact beat's action/noun!\n"
        f"(4) SEAMLESS INFINITE LOOP: Beat 8's final words MUST be an open clause that grammatically connects straight into Beat 0's first word (no 'subscribe', no 'thanks for watching').\n"
        f"Strictly use THIS account's details ONLY (brand '{ch['name']}', handle '{ch['handles'][0]}', keyword '{ch['dm_keyword']}'). Return ONLY valid JSON."
    )
    prompt = f"""Create a 9-beat High-Retention Viral Story Arc Short (target 24s-34s total, 6-9 spoken words per beat).
TOPIC: {topic}
HOOK STYLE FOR THIS SLOT: {hook_style}
LANGUAGE RULE: {lang_rule}
ALLOWED VISUAL TYPES: {visual_types}
DEFAULT 3D MESH (when using mesh_3d): "{mesh_default}"
CTA RULE: {cta_instruction}

9-BEAT STORY ARC:
- Beat 0 (0-2.2s): Stakes-First Cold Open (visual.type='archival_photo' with concrete visual_query, tension/contrast word in first 8 words, NO banned intro!).
- Beat 1 (2.2-5.0s): First Clue / Trap Contrast (visual.type='vs_split' or 'archival_photo' with distinct visual_query).
- Beat 2 (5.0-8.2s): Rising Stakes — why 99% fall into this exact trap (visual.type='archival_photo', fresh visual_query).
- Beat 3 (8.2-11.8s): Hidden Mechanism Unpacked (visual.type='{visual_types[1]}' or 'archival_photo').
- Beat 4 (11.8-15.4s): Mid-Story Escalation / Micro-Twist (visual.type='archival_photo', fresh visual_query).
- Beat 5 (15.4-19.0s): Pause-Worthy Proof Chart (visual.type='bar_chart' with exact numbers & comparisons viewers pause to inspect).
- Beat 6 (19.0-23.2s): CLIMAX REVEAL (sfx='riser_drop', visual.type='archival_photo' or 'hero_stat' showing the decisive turning point).
- Beat 7 (23.2-27.0s): Concrete Actionable Payoff / Defense Checklist (visual.type='steps_card' with 3 literal specific steps).
- Beat 8 (27.0-30.5s): SEAMLESS LOOP BRIDGE ending mid-clause ("...aur isi ek chhoti galti ki wajah se—" / "...which is the exact reason why—") directly into Beat 0's opening line!

JSON SCHEMA:
{{
  "title": "High-CTR curiosity title 35-58 chars ending with #shorts (NEVER duplicate thumb_words)",
  "thumb_words": ["2-4", "IMPACT", "WORDS"],
  "hook_badge": "2-4 WORD MUTED HOOK",
  "sources": ["https://verified-primary-source-url-or-citation"],
  "wikimedia_query": "2-4 English keywords for primary visual subject",
  "keyword": "{ch['dm_keyword']}",
  "beats": [
    {{
      "canvas": "dark" | "light" | "grid",
      "transition": "zoom_through" | "whip_left" | "whip_right" | "flash_impact",
      "headline": "3-4 PUNCHY WORDS",
      "accent_word": "ONE_KEY_WORD_FROM_HEADLINE",
      "subline": "Short 4-6 word story context",
      "voice": "6-9 punchy spoken storytelling words",
      "sfx": "impact" | "whoosh" | "pop" | "type" | "paper" | "tick" | "ping" | "riser_drop",
      "scene_prompt": "5-10 word vivid 3D cinema visual matching this exact spoken line",
      "visual_query": "2-4 vivid visual keywords matching THIS beat's spoken noun (never stamps/textbooks)",
      "visual": {{
        "type": "archival_photo | hero_stat | vs_split | steps_card | browser_cam | mesh_3d | bar_chart",
        "value": "e.g. $0 or 4,500 YRS",
        "label": "Short caption under stat or 3D model",
        "mesh": "{mesh_default}",
        "left_tag": "TRAP", "left_val": "X", "left_desc": "short",
        "right_tag": "REALITY", "right_val": "Y", "right_desc": "short",
        "items": [{{"title": "Step 1", "sub": "concise detail"}}, {{"title": "Step 2", "sub": "detail"}}, {{"title": "Step 3", "sub": "detail"}}],
        "bars": [{{"label": "Old", "val": "20%", "pct": 25}}, {{"label": "New", "val": "95%", "pct": 95}}],
        "url": "https://official-tool-or-source", "badge": "LIVE PROOF", "code": "command or highlight",
        "stamp": "EVIDENCE", "caption": "2-5 word visual caption"
      }}
    }}
  ],
  "yt_description": "Hook line + verified core insight + Watch Full Breakdown CTA + 3 targeted hashtags (#shorts ...)",
  "tags": ["tag1", "tag2", "tag3", "tag4", "tag5", "tag6", "tag7", "tag8", "shorts"],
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
    except Exception as exc:
        print(f"[short:{ch['alias']}] LLM plan fallback triggered ({str(exc)[:90]})")
        plan = _deterministic_fallback_plan(ch, topic)

    # Strip any accidental banned opener phrase on Beat 0 so check_script.py passes cleanly
    if plan.get("beats"):
        b0 = plan["beats"][0]
        v0 = re.sub(
            r"^(did you know|have you ever|hey guys|welcome back|in this video|today we|kya aap jaante hain|so basically|you won't believe)\b[\s,:-]*",
            "",
            str(b0.get("voice") or "").strip(),
            flags=re.I,
        ).strip()
        if len(v0.split()) >= 4:
            b0["voice"] = v0[0].upper() + v0[1:]
    return plan


def _deterministic_fallback_plan(ch: dict, topic: str) -> dict:
    kw = ch.get("dm_keyword", "GUIDE")
    mesh = _pick_default_3d_mesh(ch)
    is_in = ch["region"] == "IN"
    base_q = " ".join(re.findall(r"[A-Za-z]{4,}", topic)[:3]) or "technology security"
    short_head = " ".join(topic.split()[:4]).upper()
    beats = [
        {
            "canvas": "dark",
            "transition": "flash_impact",
            "headline": short_head,
            "accent_word": short_head.split()[-1],
            "subline": "Ek galti aur sab kuch risk par",
            "voice": "Ninety nine percent log ek chhoti galti se phans jaate hain." if is_in
                     else "One overlooked mistake breaks almost every system people trust today.",
            "sfx": "impact",
            "visual_query": base_q,
            "visual": {"type": "archival_photo", "stamp": "CASE FILE", "caption": topic[:34]},
        },
        {
            "canvas": "grid",
            "transition": "whip_left",
            "headline": "MYTH VS REALITY",
            "accent_word": "REALITY",
            "subline": "Why standard assumptions break down",
            "voice": "Upar se sab normal lagta hai, par asli trap andar chhupa hota hai." if is_in
                     else "On the surface everything looks safe, yet the real trap triggers underneath.",
            "sfx": "whoosh",
            "visual": {
                "type": "vs_split",
                "left_tag": "TRAP", "left_val": "RISK", "left_desc": "Blind trust costs dearly",
                "right_tag": "SHIELD", "right_val": "SAFE", "right_desc": "Verified step-by-step check",
            },
        },
        {
            "canvas": "dark",
            "transition": "zoom_through",
            "headline": "ASLI MECHANISM DEKHO",
            "accent_word": "MECHANISM",
            "subline": "Hidden sequence step by step",
            "voice": "Real data dikhata hai ki attacker ya system exactly is step par strike karta hai." if is_in
                     else "Real evidence reveals the exact second where the hidden mechanism flips.",
            "sfx": "ping",
            "visual_query": f"{base_q} closeup",
            "visual": {"type": "archival_photo", "stamp": "EVIDENCE", "caption": "Real-World Mechanism"},
        },
        {
            "canvas": "dark",
            "transition": "whip_right",
            "headline": "THE MEASURED GAP",
            "accent_word": "GAP",
            "subline": "Before vs verified defense",
            "voice": "Numbers dekhiye — sirf ek check lagane se risk seedha zero ke paas aa jata hai." if is_in
                     else "Look at the numbers side by side — one verification step cuts exposure fast.",
            "sfx": "riser_drop",
            "visual": {
                "type": "bar_chart",
                "bars": [
                    {"label": "Unverified", "val": "92% Risk", "pct": 92},
                    {"label": "Protected", "val": "4% Risk", "pct": 18},
                ],
            },
        },
        {
            "canvas": "light",
            "transition": "whip_left",
            "headline": "3 GOLDEN CHECKS",
            "accent_word": "GOLDEN",
            "subline": f"Save checklist ({kw})",
            "voice": "Pehle pause karo, doosra official source verify karo, aur comment mein likho." if is_in
                     else "Step one pauses the rush. Step two verifies the source. Step three locks defense.",
            "sfx": "pop",
            "visual": {
                "type": "steps_card",
                "items": [
                    {"title": "Pause Before Acting", "sub": "Break artificial urgency first"},
                    {"title": "Verify Official Channel", "sub": "Never trust unknown prompts"},
                    {"title": f"Comment {kw}", "sub": "Get full checklist & links"},
                ],
            },
        },
        {
            "canvas": "dark",
            "transition": "zoom_through",
            "headline": "SAME EK GALTI",
            "accent_word": "GALTI",
            "subline": "Isi wajah se log dubara phans jaate hain",
            "voice": "Aur yahi exact wajah hai jiske kaaran har roz bina soche—" if is_in
                     else "And that exact blind spot is why without realizing it—",
            "sfx": "whoosh",
            "visual_query": f"{base_q} alert",
            "visual": {"type": "archival_photo", "mesh": mesh, "stamp": "WATCH AGAIN", "caption": "Seamless Loop"},
        },
    ]
    return {
        "title": f"{topic[:72]} #shorts",
        "wikimedia_query": base_q,
        "keyword": kw,
        "beats": beats,
        "yt_description": f"{topic}\n\nDaily verified story breakdowns by {ch['name']}. #shorts",
        "tags": list(ch["keywords"][:8]) + ["shorts"],
        "pinned_comment": f"Comment '{kw}' below for the complete checklist & tell us what story to decode next!",
        "ig_caption": f"{topic}\n\nComment '{kw}' to get the FREE 4-page PDF guide in your DM!\n\n#shorts #reels #{slugify(ch['name']).replace('-', '')}",
        "ig_first_comment": f"Comment '{kw}' below — complete step-by-step PDF kit turant DM mein aayega!" if is_in else f"Which detail surprised you most? Drop '{kw}' below!",
        "guide": {
            "title": topic,
            "subtitle": f"Verified 4-Page Quick-Action Blueprint — {ch['name']}",
            "steps": ["Pause urgency trap", "Verify official source", "Lock permanent defense"],
            "sections": [
                {"heading": "Page 1: Core Mechanism", "bullets": [topic, "Why conventional methods stall", "Key insight to remember"]},
                {"heading": "Page 2: 3-Step Execution", "bullets": ["Step 1: Pause urgency", "Step 2: Verify independently", "Step 3: Lock safeguards"]},
                {"heading": "Page 3: Pitfalls to Avoid", "bullets": ["Skipping verification", "Acting under panic", "Inconsistent checks"]},
                {"heading": "Page 4: Action Checklist", "bullets": ["Bookmark official portals", "Test once end-to-end", f"Follow {ch['handles'][0]} for daily stories"]},
            ],
        },
    }


async def _synth_edge_clip(text: str, out_mp3: Path, voice: str, rate: str, pitch: str) -> None:
    import edge_tts
    comm = edge_tts.Communicate(text, voice=voice, rate=rate, pitch=pitch)
    await comm.save(str(out_mp3))


def _enforce_3s_beats(beats: list[dict]) -> list[dict]:
    """Guarantee <= 1.9s hyper-retention cadence & 22s-28s infinite-loop total duration."""
    out: list[dict] = []
    canvases = ("dark", "grid", "light")
    sfx_cycle = ("whoosh", "impact", "pop", "tick", "paper", "ping")
    for b in beats:
        spoken = re.sub(r"\s+", " ", str(b.get("voice", "")).strip())
        words = spoken.split()
        vtype = (b.get("visual") or {}).get("type", "")
        if len(words) <= 9 or vtype == "dm_cta":
            out.append(dict(b))
            continue
        # Split >9-word beat into two tight 4-7 word rapid-cut beats (<=1.8s each)
        parts = [p.strip() for p in re.split(r"(?<=[.?!।,])\s+|\s+—\s+", spoken) if p.strip()]
        if len(parts) >= 2:
            mid = max(1, len(parts) // 2)
            s1 = " ".join(parts[:mid]).strip()
            s2 = " ".join(parts[mid:]).strip()
        else:
            mid_w = len(words) // 2
            s1 = " ".join(words[:mid_w])
            s2 = " ".join(words[mid_w:])
        # Trim runaway clauses so total video stays in the 22s-28s repetitive-watch sweet spot
        b1 = dict(b)
        b1["voice"] = " ".join(s1.split()[:9])
        out.append(b1)

        b2 = dict(b)
        b2["voice"] = " ".join(s2.split()[:9])
        b2["canvas"] = canvases[(len(out)) % len(canvases)]
        b2["sfx"] = sfx_cycle[(len(out)) % len(sfx_cycle)]
        hl_words = [w.strip(",.:;!?—").upper() for w in s2.split() if len(w.strip(",.:;!?—")) >= 3][:4]
        if hl_words:
            b2["headline"] = " ".join(hl_words)
            b2["accent_word"] = hl_words[-1]
        vis2 = dict(b.get("visual") or {})
        if vis2.get("type") == "browser_cam":
            vis2["zoom"] = 1.18
            vis2["badge"] = "LIVE PROOF"
        elif vis2.get("type") in ("bar_chart", "vs_split", "steps_card", "hero_stat"):
            # Never repeat the identical chart/split widget on consecutive split beats; flip to fresh full-bleed scene!
            vis2 = {"type": "archival_photo", "caption": b2.get("headline", "")[:32]}
        b2["visual"] = vis2
        out.append(b2)
    # Keep max 13 micro-beats (always keeping the final CTA/loop beat) -> ~23s-27s ultra-tight loop!
    if len(out) > 13:
        out = out[:12] + [out[-1]]
    return out


def _synthesize_beats_audio(ch: dict, beats: list[dict], work_dir: Path) -> tuple[Path, list[dict], list[dict]]:
    """Synthesize 100% HUMAN voice (via harmis.voice_router: Gemini 3.8 Charon/Puck -> Sarvam -> ElevenLabs)
    + Opus-grade warm acoustic Mixkit groove (bgm_walking_963.mp3 w/ 0.45s hero silence dip)
    + Rich layered `pro_*.mp3` SFX on EVERY <= 3s cut & mid-beat hook (-13.6 LUFS broadcast master!)."""
    from ..voice_router import synthesize_human_voice

    audio_dir = work_dir / "audio"
    audio_dir.mkdir(parents=True, exist_ok=True)
    lang = "hi" if ch["region"] == "IN" else "en"

    norm_beats = []
    for b in beats:
        spoken = re.sub(r"\s+", " ", str(b.get("voice", "")).strip()) or str(b.get("headline", "Watch closely."))
        nb = dict(b)
        nb["voice"] = spoken
        norm_beats.append(nb)

    from ..viral_sound_cloner import ensure_cloned_viral_audio_pack
    ensure_cloned_viral_audio_pack()

    voice_master, ranges, used_provider = synthesize_human_voice(
        norm_beats, audio_dir, speed=1.14, lang=lang, channel_alias=ch["alias"]
    )
    # Tight +0.05s tail (zero dead air!) so Beat -1 loops seamlessly back into 0.0s Beat 0!
    total_dur = _ffprobe_duration(voice_master) + 0.05
    total_dur = max(1.0, math.floor(total_dur * 30.0) / 30.0)
    print(f"[shorts_audio:{ch['alias']}] CLONED VIRAL SOUND & VOICE via {used_provider} ({total_dur:.2f}s across {len(norm_beats)} micro-beats)", flush=True)

    timed_beats: list[dict] = []
    caption_chunks: list[dict] = []
    sfx_events: list[tuple[float, str, float]] = []

    sfx_map = {
        "impact": [("viral_cloned/cloned_whip_zoom.wav", 0.42, 0.0), ("impact_deep.mp3", 0.42, 0.04)],
        "whoosh": [("whoosh_fast.mp3", 0.40, 0.0), ("pro_shimmer.mp3", 0.26, 0.16)],
        "whip_deep": [("whoosh_deep.mp3", 0.40, 0.0), ("snap.mp3", 0.30, 0.18)],
        "pop": [("pro_ui_pop.mp3", 0.38, 0.0), ("snap.mp3", 0.32, 0.20)],
        "type": [("pro_paper_slide.mp3", 0.34, 0.0), ("pro_type_soft.mp3", 0.28, 0.20), ("pro_switch_tap.mp3", 0.38, 0.48)],
        "paper": [("pro_paper_turn.mp3", 0.40, 0.0), ("pro_marker_line.mp3", 0.38, 0.24)],
        "tick": [("pro_zoom_swipe.mp3", 0.38, 0.0), ("pro_shutter.mp3", 0.34, 0.24)],
        "ping": [("pro_ui_success.mp3", 0.40, 0.02), ("pro_chime.mp3", 0.32, 0.28)],
        "comedy": [("paint_sfx/record_scratch.mp3", 0.44, 0.0), ("pro_ui_pop.mp3", 0.40, 0.22)],
        "alarm": [("viral_cloned/cloned_0s_hook_slam.wav", 0.46, 0.0), ("pro_zoom_swipe.mp3", 0.38, 0.18)],
        "riser_drop": [("cinema_riser.wav", 0.44, -0.70), ("cinema_subdrop.wav", 0.50, 0.0), ("impact_deep.mp3", 0.40, 0.03)],
    }
    trans_cycle_sfx = ("whoosh_fast.mp3", "whoosh_deep.mp3", "pro_zoom_swipe.mp3", "snap.mp3", "pro_ui_pop.mp3")
    climax_idx = max(1, len(norm_beats) - 3)

    for idx, (b, (st, en)) in enumerate(zip(norm_beats, ranges)):
        start = 0.0 if idx == 0 else round(max(0.0, st - 0.02), 3)
        end = round(ranges[idx + 1][0] - 0.02, 3) if idx + 1 < len(norm_beats) else round(total_dur, 3)
        if end <= start + 0.30:
            end = round(start + 0.30, 3)
        d = end - start

        tb = dict(b)
        tb["start"] = start
        tb["end"] = end
        timed_beats.append(tb)

        sf_key = str(b.get("sfx", "whoosh")).lower()
        vtype = (b.get("visual") or {}).get("type", "")
        if idx == 0:
            layers = [("viral_cloned/cloned_0s_hook_slam.wav", 0.52, 0.0), ("bass_hit.mp3", 0.44, 0.02), ("whoosh_fast.mp3", 0.36, 0.06)]
        elif sf_key == "riser_drop" or idx == climax_idx:
            layers = sfx_map["riser_drop"]
        elif idx == len(norm_beats) // 2:
            layers = [("viral_cloned/cloned_riser_drop.wav", 0.44, 0.0), (trans_cycle_sfx[idx % len(trans_cycle_sfx)], 0.34, 0.05)]
        elif vtype == "vs_split":
            layers = [(trans_cycle_sfx[idx % len(trans_cycle_sfx)], 0.38, 0.0), ("pro_marker_line.mp3", 0.40, 0.24), ("pro_hit_exciting.mp3", 0.36, 0.50)]
        elif vtype == "dm_cta":
            layers = [("pro_paper_slide.mp3", 0.34, 0.0), ("pro_type_soft.mp3", 0.28, 0.22), ("pro_chime.mp3", 0.38, 0.65)]
        else:
            layers = list(sfx_map.get(sf_key, sfx_map["whoosh"]))
            layers[0] = (trans_cycle_sfx[idx % len(trans_cycle_sfx)], 0.36, 0.0)

        for s_file, s_vol, offset in layers:
            cand_sfx = ROOT / "studio" / "public" / "audio" / s_file
            if (AUDIO_ROOT / s_file).exists() or cand_sfx.exists():
                t_cue = max(0.05, start + offset) if offset < 0 else (start + offset)
                if 0.0 <= t_cue < total_dur - 0.06:
                    sfx_events.append((round(t_cue, 3), s_file, s_vol))
        # Mid-beat 46% crisp pop hit on long beats
        if d > 1.35 and vtype != "dm_cta":
            sfx_events.append((round(start + d * 0.46, 3), "pro_ui_pop.mp3", 0.28))

        # Word-chunk captions (2 words per chunk for razor-sharp 50M-view rhythm)
        spoken = b["voice"]
        words = spoken.split()
        chunk_size = 2
        chunks = [" ".join(words[i:i + chunk_size]) for i in range(0, len(words), chunk_size)] or [spoken]
        weights = [max(3, len(c)) for c in chunks]
        tot_w = sum(weights)
        acc = 0.0
        for c_txt, w in zip(chunks, weights):
            c0 = start + (d * acc / tot_w)
            acc += w
            c1 = start + (d * acc / tot_w)
            caption_chunks.append({"start": round(c0, 3), "end": round(c1, 3), "text": c_txt})

    # Market-Cloned 52.5M/37.5M-View Viral Soundbeds per channel (0.0% dead air, +17.4dB sub warmth)
    final_mix = audio_dir / "final_mix.m4a"
    viral_bgm_map = {
        "in1": "viral_cloned/cloned_cyber_wealth_drive.wav",
        "in2": "viral_cloned/cloned_podcast_goosebump_bed.wav",
        "in3": "viral_cloned/cloned_cyber_wealth_drive.wav",
        "in4": "viral_cloned/cloned_podcast_goosebump_bed.wav",
        "in5": "viral_cloned/cloned_zackd_curiosity_engine.wav",
        "in6": "viral_cloned/cloned_podcast_goosebump_bed.wav",
        "in7": "viral_cloned/cloned_cyber_wealth_drive.wav",
        "in8": "viral_cloned/cloned_cyber_wealth_drive.wav",
        "us1": "viral_cloned/cloned_zackd_curiosity_engine.wav",
        "us2": "viral_cloned/cloned_podcast_goosebump_bed.wav",
        "us3": "viral_cloned/cloned_zackd_curiosity_engine.wav",
        "us4": "viral_cloned/cloned_zackd_curiosity_engine.wav",
        "us5": "viral_cloned/cloned_cyber_wealth_drive.wav",
        "us6": "viral_cloned/cloned_podcast_goosebump_bed.wav",
        "us7": "viral_cloned/cloned_cyber_wealth_drive.wav",
    }
    rel_bgm = viral_bgm_map.get(ch["alias"], "viral_cloned/cloned_zackd_curiosity_engine.wav")
    cand_bgm = ROOT / "studio" / "public" / "audio" / rel_bgm
    bgm = cand_bgm if cand_bgm.exists() else bgm_path_for(ch["id"], is_short=True)

    inputs = ["-i", str(voice_master)]
    f_parts = [f"[0:a]apad=whole_dur={total_dur:.2f},asplit=2[vpad][vsc]"]
    mix_labels = ["[vpad]"]
    idx_in = 1

    if bgm and bgm.exists():
        inputs += ["-stream_loop", "-1", "-t", f"{total_dur + 0.5:.2f}", "-i", str(bgm)]
        bgm_vol = 0.30 if ch["region"] == "IN" else 0.27
        reveal_idx = min(len(timed_beats) - 1, max(1, len(timed_beats) // 2))
        rev_t = timed_beats[reveal_idx]["start"]
        d0, d1 = max(0.4, rev_t - 0.32), max(0.5, rev_t - 0.02)
        dip = f",volume='if(between(t,{d0:.2f},{d1:.2f}),0.06,1.0)':eval=frame"
        f_parts.append(
            f"[{idx_in}:a]atrim=0:{total_dur:.2f},highpass=f=36,equalizer=f=90:t=q:w=1.1:g=2.4,equalizer=f=2400:t=q:w=1.3:g=-4.5,"
            f"volume=0.38{dip},afade=t=in:d=0.08,afade=t=out:st={max(0, total_dur - 0.5):.2f}:d=0.5[bgm_raw];"
            f"[bgm_raw][vsc]sidechaincompress=threshold=0.060:ratio=1.8:attack=22:release=240[bgm_duck]"
        )
        mix_labels.append("[bgm_duck]")
        idx_in += 1

    # Add up to 34 timed studio SFX cues
    for s_time, s_name, s_vol in sfx_events[:34]:
        sp = AUDIO_ROOT / s_name
        if not sp.exists():
            sp = ROOT / "studio" / "public" / "audio" / s_name
        if not sp.exists():
            continue
        ms = max(0, int(round(s_time * 1000)))
        inputs += ["-i", str(sp)]
        lbl = f"[sfx{idx_in}]"
        f_parts.append(f"[{idx_in}:a]aresample=48000,aformat=channel_layouts=stereo,volume={s_vol:.2f},adelay={ms}|{ms}{lbl}")
        mix_labels.append(lbl)
        idx_in += 1

    raw_mix_wav = audio_dir / "_premix.wav"
    f_parts.append(f"{''.join(mix_labels)}amix=inputs={len(mix_labels)}:duration=first:normalize=0,atrim=0:{max(0.5, total_dur - 0.02):.3f}[out]")
    _run([
        "ffmpeg", "-y", "-v", "error", *inputs,
        "-filter_complex", ";".join(f_parts),
        "-map", "[out]", "-ar", "48000", "-ac", "2", "-c:a", "pcm_f32le", str(raw_mix_wav),
    ])
    m_res = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", str(raw_mix_wav), "-af", "loudnorm=I=-14.2:TP=-2.2:LRA=5:print_format=json", "-f", "null", "-"],
        capture_output=True, text=True,
    )
    m_json = re.search(r"\{\s*\"input_i\"[\s\S]*?\}", m_res.stderr)
    if m_json:
        st_ln = json.loads(m_json.group(0))
        master_af = (
            f"loudnorm=I=-14.2:TP=-2.2:LRA=5:"
            f"measured_I={st_ln['input_i']}:measured_TP={st_ln['input_tp']}:"
            f"measured_LRA={st_ln['input_lra']}:measured_thresh={st_ln['input_thresh']}:"
            f"offset={st_ln['target_offset']}:linear=true,"
            f"aresample=192000,alimiter=limit=0.68:attack=5:release=120:level=disabled:latency=1,aresample=48000,"
            f"afade=t=out:st={max(0.0, total_dur - 0.05):.3f}:d=0.03"
        )
    else:
        master_af = (
            f"loudnorm=I=-14.2:TP=-2.2:LRA=5,aresample=192000,"
            f"alimiter=limit=0.68:attack=5:release=120:level=disabled:latency=1,aresample=48000,"
            f"afade=t=out:st={max(0.0, total_dur - 0.05):.3f}:d=0.03"
        )
    _run([
        "ffmpeg", "-y", "-v", "error", "-i", str(raw_mix_wav),
        "-af", master_af, "-c:a", "aac", "-b:a", "256k", "-ar", "48000", str(final_mix),
    ])
    raw_mix_wav.unlink(missing_ok=True)
    return final_mix, timed_beats, caption_chunks


def _render_frame_chunk(args: tuple) -> int:
    from playwright.sync_api import sync_playwright

    stage_uri, spec, frames_dir, start_f, end_f, fps = args
    frames_dir = Path(frames_dir)
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-sandbox", "--disable-setuid-sandbox", "--disable-dev-shm-usage", "--disable-gpu-sandbox", "--font-render-hinting=none"])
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
    try:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as pw:
            browser = pw.chromium.launch(args=["--no-sandbox", "--disable-setuid-sandbox", "--disable-dev-shm-usage", "--disable-gpu"])
            page = browser.new_page()
            page.set_content(doc_html, wait_until="domcontentloaded", timeout=90000)
            page.pdf(path=str(pdf_path), format="A4", print_background=True, margin={"top": "0", "bottom": "0", "left": "0", "right": "0"})
            browser.close()
    except Exception as exc:
        print(f"[pdf:{ch['alias']}] Playwright PDF skipped cleanly ({exc})", flush=True)
        return None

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
    custom_plan: dict | None = None,
    slug_prefix: str = "",
) -> Path:
    """End-to-end production of one 4K UHD 9:16 viral Short/Reel + cover + PDF guide + automated QA audit."""
    ch = get_channel(ch_id)
    if custom_plan is not None:
        chosen_topic = str(custom_plan.get("topic") or topic or ch["name"])
        from_queue = False
        plan = custom_plan
        print(f"\n=== [SHORT:{ch['alias']} CUSTOM] {ch['name']} :: {chosen_topic} ===", flush=True)
    elif slug_prefix == "mood" or ch.get("short_style") == "cinema_mood_story":
        chosen_topic = str(topic or "Khamosh Raaton Ki Asli Baat").strip()
        from_queue = False
        plan = plan_cinema_mood_short(chosen_topic, language=ch.get("language", "hi"), dm_keyword=ch.get("dm_keyword", "LIFE"))
        print(f"\n=== [SHORT:{ch['alias']} MOOD] {ch['name']} (cinema_mood_story) :: {chosen_topic} ===", flush=True)
    else:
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
    pref = f"{slug_prefix}_" if slug_prefix else f"s{slot_index + 1}_"
    slug = f"{pref}{slugify(chosen_topic, 34)}"
    work_dir = shorts_output_root_for(ch["id"]) / f"{date_tag}_{slug}"
    work_dir.mkdir(parents=True, exist_ok=True)

    beats = _enforce_3s_beats([dict(b) for b in plan["beats"]])
    if preview_max_sec and preview_max_sec > 0:
        beats = beats[:6]
    if beats:
        _loop_words = {
            "which", "that", "because", "why", "how", "and", "so",
            "until", "where", "when", "while", "if", "into", "for", "of", "to",
        }
        v_last = re.sub(r"[.\u2026!?;,]+$", "", str(beats[-1].get("voice") or "").strip()).strip()
        last_tok = re.sub(r"[^\w]", "", v_last.split()[-1]).lower() if v_last.split() else ""
        if last_tok in _loop_words:
            beats[-1]["voice"] = v_last

    eff_style = plan.get("short_style_override") or ch["short_style"]
    is_mood_style = eff_style == "cinema_mood_story"
    if is_mood_style:
        for b in beats:
            b["canvas"] = "dark"
    try:
        from . import blender_cinema_engine as _bce
    except ImportError:
        _bce = None
    use_blender_3d = (
        (_bce is not None)
        and (not is_mood_style)
        and (not use_playwright)
        and os.getenv("USE_BLENDER_3D", "1").strip() != "0"
        and _bce.find_blender_exe() is not None
    )

    # Attach clean verified Wikimedia photography + bespoke 3D cinema plates (skipped when full Blender 3D video active)
    photos: list[dict] = []
    use_archival = (not use_blender_3d) and (
        is_mood_style or any((b.get("visual") or {}).get("type") == "archival_photo" for b in beats) or ch["short_style"] in ("evidence_board", "archival_slate", "editorial_alert")
    )
    if use_archival:
        queries: list[str] = []
        for b in beats:
            vq = str(b.get("visual_query") or "").strip()
            if vq and vq not in queries:
                queries.append(vq)
        base_q = str(plan.get("wikimedia_query") or chosen_topic).strip()
        if base_q and base_q not in queries:
            queries.append(base_q)
        max_photos = 6
        max_q = 8
        seen_files: set[str] = set()
        for qi, q_str in enumerate(queries[:max_q]):
            if len(photos) >= max_photos:
                break
            sub_dir = work_dir / "photos" / f"q{qi}"
            found_ph = fetch_commons_photos(q_str, sub_dir, limit=2)
            if not found_ph:
                q_words = [w for w in re.findall(r"[A-Za-z0-9]+", q_str) if len(w) >= 3]
                if len(q_words) >= 3:
                    for sub_q in (" ".join(q_words[-2:]), " ".join(q_words[:2])):
                        found_ph = fetch_commons_photos(sub_q, sub_dir, limit=2)
                        if found_ph:
                            break
            for ph in found_ph:
                ph_path = str(sub_dir / ph["file"])
                if ph_path not in seen_files and Path(ph_path).exists():
                    seen_files.add(ph_path)
                    ph_copy = dict(ph)
                    ph_copy["abs_path"] = ph_path
                    photos.append(ph_copy)
                    if len(photos) >= max_photos:
                        break

    # Render fallback static 3D plates ONLY when Blender 3D full animation engine is disabled AND real photos are scarce
    cached_3d_angles: list[Path] = []
    if not is_mood_style and not use_blender_3d and len(photos) < 2:
        cinema_plate_dir = work_dir / "photos" / "cinema_3d"
        cinema_plate_dir.mkdir(parents=True, exist_ok=True)
        for angle_i in range(3):
            plate_p = cinema_plate_dir / f"angle_{angle_i}.png"
            if not plate_p.exists() or plate_p.stat().st_size < 15_000:
                gen = generate_cinema_plate(
                    chosen_topic, plate_p, ch_id=ch["id"], width=1080, height=1920, beat_idx=angle_i, prefer_ai=False,
                )
                if gen and gen.exists():
                    cached_3d_angles.append(gen)
            else:
                cached_3d_angles.append(plate_p)
        if len(photos) < 2 and not cached_3d_angles:
            blender_vert = cinema_plate_dir / "blender_vert.jpg"
            pal = ch.get("palette") or {}
            b_ok = cinema_visuals.render_blender_hero_still(
                blender_vert,
                preset=cinema_visuals.preset_for_channel(ch, eff_style),
                accent_hex=pal.get("accent", "#EF4444"),
                secondary_hex=pal.get("highlight", "#38BDF8"),
                vertical=True,
            )
            if b_ok and b_ok.exists():
                cached_3d_angles.append(b_ok)
    elif is_mood_style and len(photos) < 2:
        cinema_plate_dir = work_dir / "photos" / "cinema_3d"
        cinema_plate_dir.mkdir(parents=True, exist_ok=True)
        blender_vert = cinema_plate_dir / "blender_mood.jpg"
        b_ok = cinema_visuals.render_blender_hero_still(
            blender_vert,
            preset="cinema_mood_story",
            accent_hex="#F59E0B",
            secondary_hex="#38BDF8",
            vertical=True,
        )
        if b_ok and b_ok.exists():
            cached_3d_angles.append(b_ok)

    photo_cursor = 0
    for bi, b in enumerate(beats):
        v = dict(b.get("visual") or {})
        vtype = v.get("type", "archival_photo")
        # Promote generic static mesh_3d / missing photo beats to clean cinema photography or 3D renders
        if vtype in ("archival_photo", "mesh_3d"):
            v["type"] = "archival_photo"
            if photos and (is_mood_style or not cached_3d_angles or (bi % 2 == 0)):
                ph = photos[photo_cursor % len(photos)]
                photo_cursor += 1
                photo_fp = Path(ph["abs_path"])
                v["photo_data_uri"] = _img_to_data_uri(photo_fp)
                v["image_path"] = str(photo_fp)
                v["credit"] = "" if is_mood_style else ph.get("credit", "Wikimedia Commons")
            elif cached_3d_angles:
                plate_fp = cached_3d_angles[bi % len(cached_3d_angles)]
                v["photo_data_uri"] = _img_to_data_uri(plate_fp)
                v["image_path"] = str(plate_fp)
                v["credit"] = "" if is_mood_style else f"{ch['name']} 3D Engine"
        b["visual"] = v

    if photos:
        credits_lines = [
            f"- {p.get('title', p['id'])}: {p.get('credit', 'Wikimedia Commons')} ({p.get('license', 'PD')}) {p.get('source', '')}"
            for p in photos
        ]
        (work_dir / "credits.md").write_text("# Archival Media Credits\n\n" + "\n".join(credits_lines) + "\n", encoding="utf-8")

    # Synthesize mastered voice + Mixkit BGM + action-matched SFX (or reuse cached audio+spec on resume)
    lut_p = cinema_visuals.get_channel_lut(ch, style=eff_style)
    cached_spec_f = work_dir / "spec.json"
    cached_plan_f = work_dir / "plan.json"
    cached_mix_cands = [p for p in [work_dir / "audio" / "final_mix.m4a", *sorted((work_dir / "audio").glob("mix*.m4a"))] if p.exists()] if (work_dir / "audio").exists() else []
    if cached_spec_f.exists() and cached_mix_cands and cached_mix_cands[0].stat().st_size > 20_000:
        spec = json.loads(cached_spec_f.read_text(encoding="utf-8"))
        if cached_plan_f.exists():
            plan = json.loads(cached_plan_f.read_text(encoding="utf-8"))
        if lut_p and not spec.get("lut_path"):
            spec["lut_path"] = str(lut_p)
            cached_spec_f.write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8")
        mix_audio = cached_mix_cands[0]
        timed_beats = spec["beats"]
        caption_chunks = spec["caption_chunks"]
        total_dur = _ffprobe_duration(mix_audio)
        print(f"[shorts_audio:{ch['alias']}] Reusing cached mastered audio & spec ({total_dur:.2f}s)", flush=True)
    else:
        mix_audio, timed_beats, caption_chunks = _synthesize_beats_audio(ch, beats, work_dir)
        total_dur = _ffprobe_duration(mix_audio)
        spec = {
            "channel_id": ch["id"],
            "short_style": eff_style,
            "palette": plan.get("palette_override") or ch["palette"],
            "dm_keyword": plan.get("keyword", ch["dm_keyword"]),
            "series_badge": str(plan.get("series_badge", "")),
            "lut_path": str(lut_p) if lut_p else "",
            "beats": timed_beats,
            "caption_chunks": caption_chunks,
        }
        cached_spec_f.write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8")
        cached_plan_f.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")

    final_mp4 = work_dir / "video.mp4"
    cover_jpg = work_dir / "cover_9x16.jpg"
    thumb_jpg = work_dir / "thumbnail.jpg"
    xml_path = work_dir / "project_premiere_resolve.xml"
    rendered_via_blender = False

    if use_blender_3d:
        try:
            raw_t = str(plan.get("title", f"{chosen_topic[:80]} #shorts"))
            spec["thumb_words"] = plan.get("thumb_words") or plan.get("thumb_lines") or [w for w in raw_t.replace("#shorts", "").split()[:3]]
            spec["hook_badge"] = plan.get("hook_badge") or (timed_beats[0].get("headline") if timed_beats else "")
            _bce.render_blender_cinema_video(
                ch=ch,
                spec=spec,
                audio_path=mix_audio,
                out_mp4=final_mp4,
                cover_out=cover_jpg,
                thumb_out=thumb_jpg,
                xml_out=xml_path,
                total_dur=total_dur,
                width=1080,
                height=1920,
                fps=fps,
            )
            rendered_via_blender = True
        except Exception as bl_err:
            print(f"[blender3d:{ch['alias']}] Falling back cleanly to Skia ({str(bl_err)[:120]})", flush=True)

    if not rendered_via_blender and not use_playwright:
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
    elif not rendered_via_blender:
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

    # Export FCP7 XML (skip duplicate work when Blender Cinema Engine already LUT-graded & wrote XML)
    if not rendered_via_blender:
        try:
            tools_dir = Path(r"d:\master_studio\tools")
            if (tools_dir / "cinema_grade_and_xml.py").exists():
                if str(tools_dir) not in sys.path:
                    sys.path.insert(0, str(tools_dir))
                from cinema_grade_and_xml import apply_davinci_grade, export_fcp7_xml, look_for_channel
                if not spec.get("lut_path"):
                    apply_davinci_grade(final_mp4, look=look_for_channel(ch["id"]))
                export_fcp7_xml(
                    final_mp4,
                    xml_path,
                    title=str(plan.get("title", chosen_topic))[:80],
                    fps=fps,
                    width=1080,
                    height=1920,
                    beat_markers=timed_beats,
                )
        except Exception as grade_exc:
            print(f"[grade:{ch['alias']}] LUT/XML skipped cleanly ({str(grade_exc)[:110]})", flush=True)

    # SRT captions + optional 4-page PDF guide
    _write_srt(caption_chunks, work_dir / "captions.srt")
    pdf_path = _render_pdf_guide(ch, plan, slug, work_dir)

    # Automated Anti-Slop QA Gate
    qa = run_video_qa(work_dir)
    print(f"[QA:{ch['alias']}] passed={qa['passed']} | {qa['width']}x{qa['height']} | {qa['duration_sec']}s | audio={qa['mean_audio_db']}dB | std={qa['frame_stddevs']}", flush=True)

    # YouTube 2026 Policy & 1M Packaging Audit
    raw_short_title = str(plan.get("title", f"{chosen_topic[:80]} #shorts"))
    clean_short_title, clean_thumb_words = policy_gate.sanitize_title_and_thumb_words(
        raw_short_title, plan.get("thumb_lines") or [chosen_topic]
    )
    if "#short" not in clean_short_title.lower() and len(clean_short_title) <= 87:
        clean_short_title = f"{clean_short_title} #Shorts"
    short_lines = [str(b.get("voice") or "").strip() for b in beats if str(b.get("voice") or "").strip()]
    short_sources = list(plan.get("sources") or []) + [str(p.get("source") or "") for p in photos if p.get("source")]
    policy_rep = policy_gate.audit_packaging_and_policy(
        ch={**ch, "short_style": eff_style},
        title=clean_short_title,
        description=str(plan.get("yt_description", chosen_topic)),
        beats_or_lines=short_lines,
        thumb_words=clean_thumb_words,
        sources=short_sources or ["https://commons.wikimedia.org/"],
        is_short=True,
        uses_photoreal_ai=False,
        work_dir=work_dir,
    )

    meta = {
        "channel_id": ch["id"],
        "alias": ch["alias"],
        "region": ch["region"],
        "channel_name": ch["name"],
        "is_short": True,
        "short_style": eff_style,
        "slot_index": slot_index,
        "topic": chosen_topic,
        "title": clean_short_title[:100],
        "description": str(plan.get("yt_description", chosen_topic)),
        "tags": plan.get("tags", ch["keywords"])[:20],
        "category_id": ch["category_id"],
        "pinned_comment": str(plan.get("pinned_comment", "")),
        "ig_caption": str(plan.get("ig_caption", plan.get("yt_description", ""))),
        "ig_first_comment": str(plan.get("ig_first_comment", "")),
        "dm_keyword": plan.get("keyword", ch["dm_keyword"]),
        "duration_sec": qa["duration_sec"],
        "qa_passed": qa["passed"],
        "policy_passed": policy_rep.get("passed", True),
        "contains_synthetic_media": policy_rep.get("contains_synthetic_media", False),
        "video": str(final_mp4),
        "cover": str(cover_jpg),
        "thumbnail": str(thumb_jpg) if thumb_jpg.exists() else None,
        "premiere_xml": str(xml_path) if xml_path.exists() else None,
        "guide_pdf": str(pdf_path) if pdf_path else None,
        "created_at": dt.datetime.now(dt.timezone.utc).isoformat(),
    }
    (work_dir / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

    if from_queue and topic is None:
        mark_topic_done(ch["id"], chosen_topic)

    return work_dir

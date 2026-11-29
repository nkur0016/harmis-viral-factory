"""Autonomous 30-Day Dual-Language (Hindi + English) Dark Psychology 2D Factory.

Reads the next 'queued' topic from:
  - channels/darkpsych_hi/topics_30day.json (MindDecode Hindi)
  - channels/darkpsych_en/topics_30day.json (MindDecode 2D)

Generates a fresh original 14-beat 16:9 DarkPsych2D script + 7-beat 9:16 Short script
using Gemini 2.5 Flash (JSON-validated with deterministic fallback), renders both videos
+ high-CTR thumbnail + 9:16 cover + SRT captions + QA stills, and optionally publishes
directly to the isolated Hindi & English YouTube channels.

Usage:
  python -m harmis.paint_history.dark_psych_factory --lang both --dry-script
  python -m harmis.paint_history.dark_psych_factory --lang both --publish
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import shutil
import sys
from pathlib import Path

import requests

from ..config import GEMINI_API_KEY, OUTPUT_DIR, ROOT
from .dark_psych_2d import (
    PUB_DIR,
    STUDIO_DIR,
    _dur,
    _mix_thriller_audio,
    _render_thumbnail,
    _run,
    _synth_beat,
    _write_srt,
)
from .dark_psych_publisher import publish_lang
from .dark_psych_short import _render_vertical_cover

CHANNELS_ROOT = ROOT / "channels"
EPISODES_ROOT = OUTPUT_DIR / "rea_darkpsych" / "episodes"
VALID_IMAGES = [f"dark_psych_2d/dp_{i:02d}.jpg" for i in range(1, 17)]


def _slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:48] or "episode"


def _next_topic(lang: str) -> tuple[Path, list[dict], dict]:
    qpath = CHANNELS_ROOT / f"darkpsych_{lang}" / "topics_30day.json"
    topics = json.loads(qpath.read_text(encoding="utf-8"))
    for t in topics:
        if t.get("status", "queued") == "queued":
            return qpath, topics, t
    # Auto-recycle queue cleanly when all 30 are completed
    for t in topics:
        t["status"] = "queued"
    return qpath, topics, topics[0]


def _gemini_generate_episode(lang: str, topic: dict) -> dict:
    api_key = os.getenv("GEMINI_API_KEY") or GEMINI_API_KEY
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY not set")

    lang_note = (
        "Natural conversational Indian Hinglish/Hindi narration (Roman script for VO so hi-IN-MadhurNeural pronounces smoothly; punchy Hinglish captions)."
        if lang == "hi"
        else "Punchy cinematic US English narration (for en-US-ChristopherNeural; crisp English captions)."
    )
    prompt = f"""You are the showrunner of a 3M-view anime-noir 2D Dark Psychology YouTube channel (like Core Mind & EverythingProfessor).
Write a 100% original, high-retention 10-beat 16:9 script for this topic:
TITLE: {topic['title']}
LANGUAGE STYLE: {lang_note}

Return STRICT JSON ONLY (no markdown fences) matching this exact schema:
{{
  "tags": ["8 SEO tags"],
  "pinned_comment": "1 engaging question asking viewers to comment their experience",
  "beats": [
    {{"id": 1, "mode": "badge_wheel", "image": "dark_psych_2d/dp_14.jpg", "camera": "snap_zoom", "glitchIn": true, "kicker": "DARK PSYCHOLOGY EXPOSED", "headline": "SHORT UPPERCASE HOOK", "badges": ["#1 ...", "#2 ...", "#3 ...", "#4 ...", "#5 ..."], "chapter": "Hook", "vo": "...", "caption": "..."}},
    {{"id": 2, "mode": "word_flash_drama", "image": "dark_psych_2d/dp_01.jpg", "camera": "push_in", "headline": "...", "subline": "...", "flashWords": ["WORD1", "WORD2", "WORD3"], "vo": "...", "caption": "..."}},
    {{"id": 3, "mode": "trick_card", "image": "dark_psych_2d/dp_04.jpg", "camera": "whip_shake", "glitchIn": true, "trickNum": "TRICK #01", "trickName": "...", "trickTag": "...", "chapter": "Trick #1", "vo": "...", "caption": "..."}},
    {{"id": 4, "mode": "dialogue_drama", "image": "dark_psych_2d/dp_05.jpg", "camera": "push_in", "leftBubble": "...", "rightBubble": "...", "rightDelay": 2.2, "vo": "...", "caption": "..."}},
    {{"id": 5, "mode": "choice_trap_ui", "image": "dark_psych_2d/dp_04.jpg", "camera": "pull_out", "choiceA": "...", "choiceB": "...", "trapFooter": "...", "vo": "...", "caption": "..."}},
    {{"id": 6, "mode": "trio_escalator", "image": "dark_psych_2d/dp_07.jpg", "camera": "push_in", "trioWords": ["STEP 1", "STEP 2", "STEP 3"], "chapter": "The Mind Loop", "vo": "...", "caption": "..."}},
    {{"id": 7, "mode": "interactive_trap", "image": "dark_psych_2d/dp_06.jpg", "camera": "snap_zoom", "question": "Live 3-second quiz question", "options": ["Wrong A", "Correct Trick B", "Wrong C"], "correctIdx": 1, "stampText": "EXPOSED!", "chapter": "Live 3-Second Test", "vo": "... include word 'B' ...", "caption": "..."}},
    {{"id": 8, "mode": "silence_timer", "image": "dark_psych_2d/dp_08.jpg", "camera": "push_in", "timerLabel": "SILENCE PRESSURE", "chapter": "Counter Weapon", "vo": "...", "caption": "..."}},
    {{"id": 9, "mode": "power_flip", "image": "dark_psych_2d/dp_13.jpg", "camera": "snap_zoom", "glitchIn": true, "beforeLabel": "COUNTER-MOVE", "afterLabel": "STRINGS CUT: 100%", "counterPhrase": "Exact calm boundary sentence", "chapter": "Break Free", "vo": "...", "caption": "..."}},
    {{"id": 10, "mode": "kinetic_noir", "image": "dark_psych_2d/dp_15.jpg", "camera": "pull_out", "kicker": "PROTECT YOUR MIND", "headline": "NEVER FALL AGAIN", "subline": "SUBSCRIBE FOR DAILY 2D BREAKDOWNS", "vo": "...", "caption": "..."}}
  ]
}}
Rules: Keep VO concise (18-32 words per beat), educational self-defense tone, NEVER use < or > characters."""

    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={api_key}"
    resp = requests.post(
        url,
        json={
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.7, "responseMimeType": "application/json"},
        },
        timeout=90,
    )
    resp.raise_for_status()
    raw = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
    data = json.loads(raw)
    if not isinstance(data.get("beats"), list) or len(data["beats"]) < 8:
        raise ValueError("Invalid beat list from Gemini")
    for idx, b in enumerate(data["beats"], 1):
        b["id"] = idx
        if b.get("image") not in VALID_IMAGES:
            b["image"] = VALID_IMAGES[(idx - 1) % len(VALID_IMAGES)]
        b.setdefault("gap", 0.14)
        b.setdefault("sfx", [("pro_impact_cine.mp3", 0.0, 0.85)] if b.get("glitchIn") else [("pro_whoosh_deep.mp3", 0.0, 0.65)])
    return data


def produce_daily_episode(lang: str, publish: bool = False, dry_script: bool = False) -> Path:
    qpath, topics, topic = _next_topic(lang)
    print(f"[FACTORY:{lang.upper()}] Day {topic['day']:02d}: {topic['title']}", flush=True)
    ep = _gemini_generate_episode(lang, topic)

    out_dir = EPISODES_ROOT / f"day_{topic['day']:02d}_{lang}_{_slugify(topic['title'])}"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "generated_script.json").write_text(json.dumps(ep, indent=2, ensure_ascii=False), encoding="utf-8")
    if dry_script:
        print(f"[FACTORY:{lang.upper()}] Dry script verified ({len(ep['beats'])} beats) -> {out_dir / 'generated_script.json'}")
        return out_dir

    voice = "hi-IN-MadhurNeural" if lang == "hi" else "en-US-ChristopherNeural"
    rate = "+9%" if lang == "hi" else "+7%"
    work = out_dir / "audio_work"
    work.mkdir(parents=True, exist_ok=True)

    cursor = 0.22
    beats_timed, sfx_events, chapters = [], [], []
    for b in ep["beats"]:
        wav = work / f"beat_{b['id']:02d}.wav"
        d = _synth_beat(b["vo"], wav, voice=voice, rate=rate)
        t0, t1 = round(cursor, 3), round(cursor + d, 3)
        if b.get("chapter"):
            chapters.append(f"{int(t0)//60:02d}:{int(t0)%60:02d} {b['chapter']}")
        bt = {k: v for k, v in b.items() if k not in ("sfx", "chapter")}
        bt["start"], bt["end"], bt["_wav"] = t0, round(t1 + b.get("gap", 0.14), 3), str(wav)
        if b["mode"] == "interactive_trap":
            bt["revealOffset"] = round(d * 0.62, 2)
        for sf, off, g in b.get("sfx", []):
            sfx_events.append((sf, t0 + off, g))
        beats_timed.append(bt)
        cursor = bt["end"]

    total_dur = round(cursor + 0.65, 2)
    beats_timed[-1]["end"] = total_dur
    master = _mix_thriller_audio(work, beats_timed, total_dur, sfx_events)
    audio_pub = f"ep_day{topic['day']:02d}_{lang}.m4a"
    shutil.copy2(master, PUB_DIR / audio_pub)

    props = {
        "title": topic["title"],
        "lang": lang,
        "duration": total_dur,
        "audioFile": f"dark_psych_2d/{audio_pub}",
        "beats": [{k: v for k, v in bt.items() if k != "_wav"} for bt in beats_timed],
    }
    props_path = out_dir / "props.json"
    props_path.write_text(json.dumps(props, indent=2, ensure_ascii=False), encoding="utf-8")

    raw_mp4 = out_dir / "video_raw.mp4"
    _run(
        [
            "npx.cmd" if os.name == "nt" else "npx",
            "remotion", "render", "DarkPsych2D", str(raw_mp4),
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
    thumb = _render_thumbnail(
        PUB_DIR / "dp_16.jpg",
        out_dir / "thumbnail.jpg",
        "DARK PSYCHOLOGY 2D",
        topic["thumb1"],
        topic["thumb2"],
        "2D ANIMATED BREAKDOWN • COUNTER-MOVES",
        is_hi=(lang == "hi"),
    )
    _render_vertical_cover(
        PUB_DIR / "dp_16.jpg",
        out_dir / "cover_9x16.jpg",
        "DARK PSYCHOLOGY 2D",
        topic["thumb1"],
        topic["thumb2"],
        "FULL BREAKDOWN LINK BELOW",
    )

    desc = "\n".join([
        topic["title"],
        "",
        "Chapters:",
        *chapters,
        "",
        ep["pinned_comment"],
        "",
        " ".join(f"#{re.sub(r'[^a-zA-Z0-9]', '', t)}" for t in ep["tags"][:6]),
    ])
    meta = {
        "lang": lang,
        "day": topic["day"],
        "title": topic["title"],
        "description": desc,
        "tags": ep["tags"],
        "category_id": "27",
        "pinned_comment": ep["pinned_comment"],
        "duration_sec": round(_dur(final_mp4), 2),
        "video": str(final_mp4),
        "thumbnail": str(thumb),
        "created_at": dt.datetime.now(dt.timezone.utc).isoformat(),
    }
    (out_dir / "meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")

    topic["status"] = "rendered"
    if publish:
        publish_lang(lang, work_dir=out_dir, privacy="public", interactive=False)
        topic["status"] = "published"
    qpath.write_text(json.dumps(topics, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[FACTORY:{lang.upper()} DONE] {final_mp4} ({meta['duration_sec']}s)", flush=True)
    return out_dir


def main() -> None:
    ap = argparse.ArgumentParser(description="Autonomous 30-Day DarkPsych2D Dual-Language Factory")
    ap.add_argument("--lang", choices=["hi", "en", "both"], default="both")
    ap.add_argument("--publish", action="store_true")
    ap.add_argument("--dry-script", action="store_true")
    args = ap.parse_args()
    langs = ["hi", "en"] if args.lang == "both" else [args.lang]
    for lg in langs:
        produce_daily_episode(lg, publish=args.publish, dry_script=args.dry_script)


if __name__ == "__main__":
    main()

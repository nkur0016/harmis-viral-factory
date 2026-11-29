"""Autonomous 30-Day Dual-Language (Hindi + English) Dark Psychology 2D V3 Factory.

Uses:
  - Gemini 2.5 Flash for original multi-layer 2D script generation (Devanagari Hindi + US English)
  - Gemini 2.5 Flash Native Human Studio Audio (`Charon`) + Cartesia `sonic-latest` failover (ZERO robotic edge-tts!)
  - <=1.72s automatic subShots + 2-panel graphic-novel split screens (`_inject_subshots_and_sfx`)
  - 100% ears-verified dark piano + sub-drone + studio cinema SFX (`mix_dark_cinema_master`)
  - 'SHIELD' conversion CTA + Drive_Vault sync
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import shutil
from pathlib import Path

import requests

from ..config import GEMINI_API_KEY, OUTPUT_DIR, ROOT
from .dark_psych_2d import (
    PUB_DIR,
    STUDIO_DIR,
    _dur,
    _inject_subshots_and_sfx,
    _render_thumbnail,
    _run,
    _sync_drive_vault,
    _write_srt,
    mix_dark_cinema_master,
    synthesize_human_acts,
)
from .dark_psych_publisher import publish_lang
from .dark_psych_short import _render_vertical_cover

CHANNELS_ROOT = ROOT / "channels"
EPISODES_ROOT = OUTPUT_DIR / "rea_darkpsych" / "episodes"
VALID_IMAGES = [f"dark_psych_2d/dp_{i:02d}.jpg" for i in range(1, 25)]


def _slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:48] or "episode"


def _next_topic(lang: str) -> tuple[Path, list[dict], dict]:
    qpath = CHANNELS_ROOT / f"darkpsych_{lang}" / "topics_30day.json"
    topics = json.loads(qpath.read_text(encoding="utf-8"))
    for t in topics:
        if t.get("status", "queued") == "queued":
            return qpath, topics, t
    for t in topics:
        t["status"] = "queued"
    return qpath, topics, topics[0]


def _gemini_generate_episode(lang: str, topic: dict) -> dict:
    api_key = os.getenv("GEMINI_API_KEY") or GEMINI_API_KEY
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY not set")

    lang_note = (
        "100% authentic natural conversational Devanagari Hindi addressing 'तुम' (like Core Mind 2.65M views) for BOTH vo and caption."
        if lang == "hi"
        else "Cold, razor-sharp US documentary English (like EverythingProfessor & Lemmino) for BOTH vo and caption."
    )
    prompt = f"""You are the showrunner of a 3M-view anime-noir 2D Dark Psychology YouTube channel.
Write a 100% original, high-retention 12-beat 16:9 script for this topic:
TITLE: {topic['title']}
LANGUAGE STYLE: {lang_note}

Return STRICT JSON ONLY matching this exact schema:
{{
  "tags": ["8 SEO tags"],
  "pinned_comment": "Comment 'SHIELD' for the counter-script sheet + 1 engaging viewer question",
  "beats": [
    {{"id": 1, "mode": "word_flash_drama", "image": "dark_psych_2d/dp_01.jpg", "glitchIn": true, "kicker": "PROOF-FIRST PSYCHOLOGY", "headline": "...", "subline": "...", "flashWords": ["TRAP 1", "TRAP 2", "EXPOSED"], "chapter": "Cold Open", "vo": "...", "caption": "..."}},
    {{"id": 2, "mode": "badge_wheel", "image": "dark_psych_2d/dp_14.jpg", "glitchIn": true, "kicker": "DARK PSYCHOLOGY DECODED", "headline": "...", "badges": ["#1 ...", "#2 ...", "#3 ...", "#4 ...", "#5 ..."], "vo": "...", "caption": "..."}},
    {{"id": 3, "mode": "trick_card", "image": "dark_psych_2d/dp_04.jpg", "glitchIn": true, "trickNum": "TRICK #01", "trickName": "...", "trickTag": "...", "chapter": "Trick #1", "vo": "...", "caption": "..."}},
    {{"id": 4, "mode": "dialogue_drama", "image": "dark_psych_2d/dp_05.jpg", "leftBubble": "...", "rightBubble": "...", "rightDelay": 2.1, "vo": "...", "caption": "..."}},
    {{"id": 5, "mode": "choice_trap_ui", "image": "dark_psych_2d/dp_04.jpg", "glitchIn": true, "choiceA": "...", "choiceB": "...", "trapFooter": "...", "vo": "...", "caption": "..."}},
    {{"id": 6, "mode": "power_flip", "image": "dark_psych_2d/dp_13.jpg", "glitchIn": true, "kicker": "COUNTER-MOVE #01", "afterLabel": "CONTROL", "counterPhrase": "...", "vo": "...", "caption": "..."}},
    {{"id": 7, "mode": "trio_escalator", "image": "dark_psych_2d/dp_07.jpg", "trioWords": ["STEP 1", "STEP 2", "STEP 3"], "chapter": "The Mind Loop", "vo": "...", "caption": "..."}},
    {{"id": 8, "mode": "word_flash_drama", "image": "dark_psych_2d/dp_21.jpg", "glitchIn": true, "kicker": "WAIT • OPEN LOOP", "headline": "...", "subline": "...", "flashWords": ["INNER CIRCLE", "DANGER", "WATCH"], "vo": "...", "caption": "..."}},
    {{"id": 9, "mode": "interactive_trap", "image": "dark_psych_2d/dp_19.jpg", "question": "...", "options": ["Wrong A", "Correct Trick B", "Wrong C"], "correctIdx": 1, "stampText": "EXPOSED!", "chapter": "Live 3-Second Test", "vo": "...", "caption": "..."}},
    {{"id": 10, "mode": "silence_timer", "image": "dark_psych_2d/dp_08.jpg", "timerLabel": "SILENCE PRESSURE", "chapter": "Counter Weapon", "vo": "...", "caption": "..."}},
    {{"id": 11, "mode": "power_flip", "image": "dark_psych_2d/dp_23.jpg", "glitchIn": true, "kicker": "FINAL SHIELD", "afterLabel": "STRINGS CUT", "counterPhrase": "...", "vo": "...", "caption": "..."}},
    {{"id": 12, "mode": "badge_wheel", "image": "dark_psych_2d/dp_24.jpg", "glitchIn": true, "kicker": "COMMENT 'SHIELD'", "headline": "...", "badges": ["PAUSE 3s", "WRITE FACTS", "HOLD STARE", "GUARD NO", "WATCH ACTIONS"], "chapter": "Mental Shield", "vo": "... ask viewers to comment SHIELD and subscribe ...", "caption": "..."}}
  ]
}}
Rules: Keep VO crisp (18-32 words per beat), educational self-defense tone, NEVER use < or > characters."""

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
    data = json.loads(resp.json()["candidates"][0]["content"]["parts"][0]["text"])
    if not isinstance(data.get("beats"), list) or len(data["beats"]) < 8:
        raise ValueError("Invalid beat list from Gemini")
    for idx, b in enumerate(data["beats"], 1):
        b["id"] = idx
        if b.get("image") not in VALID_IMAGES:
            b["image"] = VALID_IMAGES[(idx - 1) % len(VALID_IMAGES)]
        b["panelPool"] = [
            b["image"],
            VALID_IMAGES[(idx * 3) % len(VALID_IMAGES)],
            VALID_IMAGES[(idx * 5 + 2) % len(VALID_IMAGES)],
        ]
    return data


def produce_daily_episode(lang: str, publish: bool = False, dry_script: bool = False) -> Path:
    qpath, topics, topic = _next_topic(lang)
    print(f"[FACTORY-V3:{lang.upper()}] Day {topic['day']:02d}: {topic['title']}", flush=True)
    ep = _gemini_generate_episode(lang, topic)

    out_dir = EPISODES_ROOT / f"day_{topic['day']:02d}_{lang}_{_slugify(topic['title'])}"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "generated_script.json").write_text(json.dumps(ep, indent=2, ensure_ascii=False), encoding="utf-8")
    if dry_script:
        print(f"[FACTORY-V3:{lang.upper()}] Dry script verified ({len(ep['beats'])} beats) -> {out_dir / 'generated_script.json'}")
        return out_dir

    work = out_dir / "audio_v3"
    work.mkdir(parents=True, exist_ok=True)
    narration_wav, ranges = synthesize_human_acts(ep["beats"], work, lang=lang)
    total_dur = round(_dur(narration_wav), 2)

    chapters = [f"{int(t0)//60:02d}:{int(t0)%60:02d} {b['chapter']}" for b, (t0, _) in zip(ep["beats"], ranges) if b.get("chapter")]
    beats_timed, sfx_events = _inject_subshots_and_sfx(ep["beats"], ranges)
    beats_timed[-1]["end"] = total_dur

    master = mix_dark_cinema_master(work, narration_wav, total_dur, sfx_events)
    audio_pub = f"ep_v3_day{topic['day']:02d}_{lang}.m4a"
    shutil.copy2(master, PUB_DIR / audio_pub)

    props = {
        "title": topic["title"],
        "lang": lang,
        "duration": total_dur,
        "audioFile": f"dark_psych_2d/{audio_pub}",
        "beats": beats_timed,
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
        'Comment "SHIELD" below for the Anti-Manipulation Counter-Script Cheat-Sheet!',
        "",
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
        "version": "v3_perfectionist",
        "day": topic["day"],
        "cta_keyword": "SHIELD",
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
    _sync_drive_vault(lang, out_dir)

    topic["status"] = "rendered"
    if publish:
        publish_lang(lang, work_dir=out_dir, privacy="public", interactive=False)
        topic["status"] = "published"
    qpath.write_text(json.dumps(topics, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[FACTORY-V3:{lang.upper()} DONE] {final_mp4} ({meta['duration_sec']}s)", flush=True)
    return out_dir


def main() -> None:
    ap = argparse.ArgumentParser(description="Autonomous 30-Day DarkPsych2D V3 Dual-Language Factory")
    ap.add_argument("--lang", choices=["hi", "en", "both"], default="both")
    ap.add_argument("--publish", action="store_true")
    ap.add_argument("--dry-script", action="store_true")
    args = ap.parse_args()
    langs = ["hi", "en"] if args.lang == "both" else [args.lang]
    for lg in langs:
        produce_daily_episode(lg, publish=args.publish, dry_script=args.dry_script)


if __name__ == "__main__":
    main()

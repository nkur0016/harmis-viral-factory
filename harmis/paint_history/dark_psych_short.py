"""Dual-Language (Hindi + English) 9:16 Viral Dark Psychology 2D Shorts Producer.

Builds native 1080x1920 @ 30fps vertical anime-noir Shorts that funnel viewers straight
to the flagship 16:9 DarkPsych2D breakdown (Core Mind / EverythingProfessor growth funnel).
Outputs inside each master directory:
  - short_9x16.mp4        (1080x1920, H.264, 48kHz AAC, -14.0 LUFS)
  - cover_9x16.jpg        (1080x1920 bold vertical cover)
  - short_captions.srt    (SRT captions)
  - short_meta.json       (Shorts SEO title, description, tags, pinned CTA comment)
  - short_qa_stills/*.jpg (4 rendered frames for visual QA)
"""
from __future__ import annotations

import base64
import datetime as dt
import html
import json
import shutil
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

from .dark_psych_2d import (
    OUT_BASE,
    PUB_DIR,
    STUDIO_DIR,
    _dur,
    _mix_thriller_audio,
    _run,
    _synth_beat,
    _write_srt,
)


def build_short_script(lang: str) -> dict:
    if lang == "hi":
        return {
            "folder": "hindi_master",
            "voice": "hi-IN-MadhurNeural",
            "rate": "+11%",
            "title": "Ye 1 Dark Psychology Trick Aapka Dimaag 5 Second Mein Control Karti Hai #shorts",
            "short_series": "MINDDECODE HINDI",
            "cover_kicker": "DARK PSYCHOLOGY • TRICK #01",
            "cover_l1": "5 SECOND MEIN",
            "cover_l2": "DIMAAG CONTROL!",
            "cover_sub": "ILLUSION OF CHOICE EXPOSED",
            "tags": [
                "dark psychology hindi",
                "manipulation tricks hindi",
                "psychology shorts hindi",
                "illusion of choice hindi",
                "human psychology facts",
                "shorts",
            ],
            "pinned_comment": "Kya kisi ne aap par ye Choice Trap use kiya hai? Full 5 Dark Psychology Tricks breakdown link description mein hai — aur aise videos ke liye SUBSCRIBE zaroor karo!",
            "beats": [
                {
                    "id": 1,
                    "mode": "word_flash_drama",
                    "image": "dark_psych_2d/dp_01.jpg",
                    "camera": "snap_zoom",
                    "glitchIn": True,
                    "kicker": "DARK PSYCHOLOGY #01",
                    "headline": "LOG AAPKO KAISE CONTROL KARTE HAIN?",
                    "subline": "Sirf 1 sawal se...",
                    "flashWords": ["FAKE CHOICE", "MIND TRAP", "EXPOSED"],
                    "vo": "Koi bhi smart manipulator aapko kabhi direct order nahi deta — wo sirf ek chalak sawal puch kar aapka dimaag lock kar deta hai!",
                    "caption": "Smart manipulator order nahi — chalak sawal puchta hai!",
                    "sfx": [("pro_impact_cine.mp3", 0.0, 0.9), ("pro_whoosh_deep.mp3", 1.8, 0.7)],
                    "gap": 0.08,
                },
                {
                    "id": 2,
                    "mode": "trick_card",
                    "image": "dark_psych_2d/dp_04.jpg",
                    "camera": "whip_shake",
                    "glitchIn": True,
                    "kicker": "PSYCHOLOGY TRAP",
                    "trickNum": "TRICK #01",
                    "trickName": "ILLUSION OF CHOICE",
                    "trickTag": "नकली आज़ादी का जाल",
                    "vo": "Iska naam hai Illusion of Choice — jahan aapko lagta hai decision aapka hai!",
                    "caption": "Trick #1: Illusion of Choice (Nakli Azaadi)",
                    "sfx": [("pro_impact_cine.mp3", 0.0, 0.92)],
                    "gap": 0.08,
                },
                {
                    "id": 3,
                    "mode": "dialogue_drama",
                    "image": "dark_psych_2d/dp_05.jpg",
                    "camera": "push_in",
                    "kicker": "LIVE EXAMPLE",
                    "leftBubble": "“Mera kaam aaj raat karoge, ya kal subah 6 baje?”",
                    "rightBubble": "“Umm... theek hai kal subah kar dunga!”",
                    "rightDelay": 2.4,
                    "vo": "Suno kaise: wo bolega, mera project aaj raat karoge ya kal subah cheh baje? Aur aap bina soche bol dete ho, theek hai kal subah!",
                    "caption": "Aaj raat ya kal subah? Aap phas gaye!",
                    "sfx": [("pop.mp3", 0.15, 0.72), ("pop.mp3", 2.4, 0.75)],
                    "gap": 0.08,
                },
                {
                    "id": 4,
                    "mode": "choice_trap_ui",
                    "image": "dark_psych_2d/dp_04.jpg",
                    "camera": "pull_out",
                    "glitchIn": True,
                    "kicker": "HIDDEN SYSTEM",
                    "choiceA": "AAJ RAAT KAAM KARO",
                    "choiceB": "KAL SUBAH 6 BAJE",
                    "trapFooter": "DONO OPTIONS = MANIPULATOR KI JEET!",
                    "vo": "Dhyan se dekho! Option A bhi uska fayda, Option B bhi uska fayda — usne aapka 'NAHI' bolne ka option gayab kar diya!",
                    "caption": "Dono options uske — aapka 'NO' chhupa diya!",
                    "sfx": [("record_scratch.mp3", 0.05, 0.8), ("pro_impact_cine.mp3", 1.1, 0.85)],
                    "gap": 0.1,
                },
                {
                    "id": 5,
                    "mode": "silence_timer",
                    "image": "dark_psych_2d/dp_08.jpg",
                    "camera": "push_in",
                    "kicker": "COUNTER WEAPON",
                    "timerLabel": "3-SECOND POWER PAUSE",
                    "vo": "Is jaal ko todne ka rule simple hai: turant jawab mat do! Teen second chup raho, aur teesra option khud banao.",
                    "caption": "Turant jawab mat do — 3 second pause lo!",
                    "sfx": [("pro_clock_tick.mp3", 0.5, 0.75), ("pro_clock_tick.mp3", 1.4, 0.75), ("pro_clock_tick.mp3", 2.3, 0.75)],
                    "gap": 0.08,
                },
                {
                    "id": 6,
                    "mode": "power_flip",
                    "image": "dark_psych_2d/dp_13.jpg",
                    "camera": "snap_zoom",
                    "glitchIn": True,
                    "kicker": "BREAK THE STRINGS",
                    "beforeLabel": "EXACT COUNTER SCRIPT",
                    "afterLabel": "STRINGS CUT: 100%",
                    "counterPhrase": "“Dono mein se koi nahi — main Friday tak check karke bataunga.”",
                    "subline": "Control wapas aapke haath mein!",
                    "vo": "Seedha bolo: dono mein se koi nahi, main Friday ko dekh kar bataunga! Ek second mein uski puppet strings toot jayengi.",
                    "caption": "Dono nahi — main Friday bataunga! Game over.",
                    "sfx": [("pro_impact_cine.mp3", 0.0, 0.92), ("pro_whoosh_deep.mp3", 1.4, 0.7)],
                    "gap": 0.08,
                },
                {
                    "id": 7,
                    "mode": "kinetic_noir",
                    "image": "dark_psych_2d/dp_16.jpg",
                    "camera": "push_in",
                    "kicker": "FULL 5 TRICKS",
                    "headline": "BAKI 4 TRICKS AUR KHATARNAK HAIN!",
                    "subline": "Full 2D Video neeche pinned link mein • SUBSCRIBE NOW",
                    "vo": "Ye toh sirf Trick number one thi! Baki chaar dark psychology tricks dekhne ke liye neeche full video click karo aur abhi subscribe karo!",
                    "caption": "Baki 4 tricks full video mein — SUBSCRIBE karo!",
                    "sfx": [("pro_whoosh_deep.mp3", 0.0, 0.75)],
                    "gap": 0.25,
                },
            ],
        }

    return {
        "folder": "english_master",
        "voice": "en-US-ChristopherNeural",
        "rate": "+9%",
        "title": "This 1 Dark Psychology Trick Controls Your Brain in 5 Seconds #shorts",
        "short_series": "MINDDECODE 2D",
        "cover_kicker": "DARK PSYCHOLOGY • TRICK #01",
        "cover_l1": "HOW THEY STEER",
        "cover_l2": "YOUR MIND!",
        "cover_sub": "ILLUSION OF CHOICE EXPOSED",
        "tags": [
            "dark psychology",
            "manipulation tricks",
            "psychology shorts",
            "illusion of choice",
            "how to read anyone",
            "shorts",
        ],
        "pinned_comment": "Have you ever fallen for this Choice Trap? Watch the full 5 Dark Psychology Tricks 2D breakdown linked below — and SUBSCRIBE so nobody manipulates you again!",
        "beats": [
            {
                "id": 1,
                "mode": "word_flash_drama",
                "image": "dark_psych_2d/dp_01.jpg",
                "camera": "snap_zoom",
                "glitchIn": True,
                "kicker": "DARK PSYCHOLOGY #01",
                "headline": "HOW MANIPULATORS HIJACK YOUR CHOICE",
                "subline": "With one harmless question...",
                "flashWords": ["FAKE CHOICE", "MIND TRAP", "EXPOSED"],
                "vo": "A skilled manipulator never gives you an order — they hide their demand inside one clever question that traps your brain in five seconds!",
                "caption": "Manipulators never order — they trap you with one question!",
                "sfx": [("pro_impact_cine.mp3", 0.0, 0.9), ("pro_whoosh_deep.mp3", 1.7, 0.7)],
                "gap": 0.08,
            },
            {
                "id": 2,
                "mode": "trick_card",
                "image": "dark_psych_2d/dp_04.jpg",
                "camera": "whip_shake",
                "glitchIn": True,
                "kicker": "PSYCHOLOGY TRAP",
                "trickNum": "TRICK #01",
                "trickName": "ILLUSION OF CHOICE",
                "trickTag": "THE FAKE FREEDOM TRAP",
                "vo": "It's called the Illusion of Choice — and you've probably fallen for it this week.",
                "caption": "Trick #1: The Illusion of Choice",
                "sfx": [("pro_impact_cine.mp3", 0.0, 0.92)],
                "gap": 0.08,
            },
            {
                "id": 3,
                "mode": "dialogue_drama",
                "image": "dark_psych_2d/dp_05.jpg",
                "camera": "push_in",
                "kicker": "LIVE EXAMPLE",
                "leftBubble": "“Should we finish my project tonight, or at 6 AM tomorrow?”",
                "rightBubble": "“Uh... fine, let's do 6 AM tomorrow.”",
                "rightDelay": 2.1,
                "vo": "Watch closely: they ask, should we finish my project tonight or at six AM tomorrow? And on autopilot, you pick six AM.",
                "caption": "Tonight or 6 AM? You just fell in the trap!",
                "sfx": [("pop.mp3", 0.15, 0.72), ("pop.mp3", 2.1, 0.75)],
                "gap": 0.08,
            },
            {
                "id": 4,
                "mode": "choice_trap_ui",
                "image": "dark_psych_2d/dp_04.jpg",
                "camera": "pull_out",
                "glitchIn": True,
                "kicker": "HIDDEN SYSTEM",
                "choiceA": "WORK TONIGHT",
                "choiceB": "6 AM TOMORROW",
                "trapFooter": "BOTH DOORS = MANIPULATOR WINS!",
                "vo": "Look at the doors! Option A serves them. Option B serves them. They quietly erased your right to say NO!",
                "caption": "Both doors serve them — your NO vanished!",
                "sfx": [("record_scratch.mp3", 0.05, 0.8), ("pro_impact_cine.mp3", 1.0, 0.85)],
                "gap": 0.1,
            },
            {
                "id": 5,
                "mode": "silence_timer",
                "image": "dark_psych_2d/dp_08.jpg",
                "camera": "push_in",
                "kicker": "COUNTER WEAPON",
                "timerLabel": "3-SECOND POWER PAUSE",
                "vo": "Here's how to break it instantly: pause for three cold seconds, refuse both doors, and invent door number three.",
                "caption": "Pause 3 seconds — refuse both fake doors!",
                "sfx": [("pro_clock_tick.mp3", 0.4, 0.75), ("pro_clock_tick.mp3", 1.3, 0.75), ("pro_clock_tick.mp3", 2.2, 0.75)],
                "gap": 0.08,
            },
            {
                "id": 6,
                "mode": "power_flip",
                "image": "dark_psych_2d/dp_13.jpg",
                "camera": "snap_zoom",
                "glitchIn": True,
                "kicker": "BREAK THE STRINGS",
                "beforeLabel": "EXACT COUNTER SCRIPT",
                "afterLabel": "STRINGS SNAPPED: 100%",
                "counterPhrase": "“Neither works for me — I'll let you know if I'm free Friday.”",
                "subline": "Power flips right back to you.",
                "vo": "Say calmly: neither works for me, I'll tell you if I'm free Friday. Their script collapses on the spot.",
                "caption": "Neither works — I'll check Friday. Strings snapped!",
                "sfx": [("pro_impact_cine.mp3", 0.0, 0.92), ("pro_whoosh_deep.mp3", 1.3, 0.7)],
                "gap": 0.08,
            },
            {
                "id": 7,
                "mode": "kinetic_noir",
                "image": "dark_psych_2d/dp_16.jpg",
                "camera": "push_in",
                "kicker": "FULL 5 TRICKS",
                "headline": "THE OTHER 4 TRICKS ARE EVEN DARKER!",
                "subline": "Tap the full 2D video below • SUBSCRIBE NOW",
                "vo": "That's only Trick number one. Tap the full 2D breakdown below to master all five defenses — and subscribe right now!",
                "caption": "Master all 5 tricks below — SUBSCRIBE!",
                "sfx": [("pro_whoosh_deep.mp3", 0.0, 0.75)],
                "gap": 0.25,
            },
        ],
    }


def _render_vertical_cover(hero_img: Path, out_jpg: Path, kicker: str, l1: str, l2: str, sub: str) -> Path:
    b64 = base64.b64encode(hero_img.read_bytes()).decode("ascii")
    doc = f"""<!doctype html><html><head><meta charset="utf-8"><style>
      * {{ box-sizing:border-box; margin:0; padding:0; }}
      body {{ width:1080px; height:1920px; overflow:hidden; position:relative; background:#06070B; }}
      .bg {{ position:absolute; inset:0; width:100%; height:100%; object-fit:cover; object-position:80% 18%; filter:contrast(1.14) saturate(1.12); }}
      .scrim {{
        position:absolute; inset:0;
        background:linear-gradient(180deg, rgba(5,6,11,0.92) 0%, rgba(5,6,11,0.35) 36%, rgba(5,6,11,0.88) 76%, rgba(5,6,11,0.98) 100%);
      }}
      .wrap {{
        position:absolute; left:64px; right:64px; bottom:210px; z-index:2;
        display:flex; flex-direction:column; align-items:flex-start;
      }}
      .kicker {{
        background:#E11D48; color:#FFF; font-family:'Segoe UI',Arial,sans-serif; font-weight:900;
        font-size:32px; letter-spacing:3px; padding:12px 26px; border-radius:10px;
        margin-bottom:28px; box-shadow:0 0 36px rgba(225,29,72,0.6);
      }}
      .l1 {{
        font-family:'Impact','Arial Black','Nirmala UI',sans-serif; font-weight:900; font-size:112px; line-height:1.05;
        color:#FFFFFF; text-shadow:0 12px 34px rgba(0,0,0,0.95);
      }}
      .l2 {{
        font-family:'Impact','Arial Black','Nirmala UI',sans-serif; font-weight:900; font-size:112px; line-height:1.06;
        color:#F59E0B; margin-top:10px; text-shadow:0 0 40px rgba(245,158,11,0.6), 0 12px 34px rgba(0,0,0,0.95);
      }}
      .sub {{
        margin-top:32px; border-left:8px solid #E11D48; padding-left:20px;
        font-family:'Nirmala UI','Segoe UI',Arial,sans-serif; font-size:34px; font-weight:900;
        color:#E2E8F0; letter-spacing:2px;
      }}
    </style></head><body>
      <img class="bg" src="data:image/jpeg;base64,{b64}" />
      <div class="scrim"></div>
      <div class="wrap">
        <div class="kicker">{html.escape(kicker)}</div>
        <div class="l1">{html.escape(l1)}</div>
        <div class="l2">{html.escape(l2)}</div>
        <div class="sub">{html.escape(sub)}</div>
      </div>
    </body></html>"""
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        pg = br.new_page(viewport={"width": 1080, "height": 1920})
        pg.set_content(doc)
        pg.screenshot(path=str(out_jpg), type="jpeg", quality=92)
        br.close()
    return out_jpg


def produce_short(lang: str) -> Path:
    spec = build_short_script(lang)
    out_dir = OUT_BASE / spec["folder"]
    work = out_dir / "short_audio_work"
    work.mkdir(parents=True, exist_ok=True)

    cursor = 0.18
    beats_timed, sfx_events = [], []
    for b in spec["beats"]:
        wav = work / f"sbeat_{b['id']:02d}.wav"
        d = _synth_beat(b["vo"], wav, voice=spec["voice"], rate=spec["rate"])
        t0, t1 = round(cursor, 3), round(cursor + d, 3)
        bt = {k: v for k, v in b.items() if k != "sfx"}
        bt["start"] = t0
        bt["end"] = round(t1 + b.get("gap", 0.0), 3)
        bt["_wav"] = str(wav)
        for sf, off, g in b.get("sfx", []):
            sfx_events.append((sf, t0 + off, g))
        beats_timed.append(bt)
        cursor = t1 + b.get("gap", 0.0)

    total_dur = round(cursor + 0.55, 2)
    beats_timed[-1]["end"] = total_dur

    master = _mix_thriller_audio(work, beats_timed, total_dur, sfx_events)
    audio_pub_name = f"short_master_{lang}.m4a"
    shutil.copy2(master, PUB_DIR / audio_pub_name)

    clean_beats = [{k: v for k, v in bt.items() if k != "_wav"} for bt in beats_timed]
    props = {
        "title": spec["short_series"],
        "lang": lang,
        "duration": total_dur,
        "audioFile": f"dark_psych_2d/{audio_pub_name}",
        "beats": clean_beats,
    }
    props_path = out_dir / "short_props.json"
    props_path.write_text(json.dumps(props, indent=2, ensure_ascii=False), encoding="utf-8")

    raw_mp4 = out_dir / "short_raw.mp4"
    _run(
        [
            "npx.cmd", "remotion", "render", "DarkPsych2DShort", str(raw_mp4),
            "--props", str(props_path),
            "--codec", "h264", "--crf", "20", "--concurrency", "2", "--gl", "angle",
        ],
        cwd=STUDIO_DIR,
    )
    final_mp4 = out_dir / "short_9x16.mp4"
    _run([
        "ffmpeg", "-y", "-v", "error", "-i", str(raw_mp4),
        "-c:v", "libx264", "-preset", "fast", "-crf", "22", "-pix_fmt", "yuv420p",
        "-c:a", "copy", "-movflags", "+faststart", str(final_mp4),
    ])

    _write_srt(beats_timed, out_dir / "short_captions.srt")
    cover = _render_vertical_cover(
        PUB_DIR / "dp_16.jpg",
        out_dir / "cover_9x16.jpg",
        spec["cover_kicker"],
        spec["cover_l1"],
        spec["cover_l2"],
        spec["cover_sub"],
    )

    qa_dir = out_dir / "short_qa_stills"
    qa_dir.mkdir(exist_ok=True)
    for b in [beats_timed[0], beats_timed[2], beats_timed[3], beats_timed[5]]:
        ts = b["start"] + (b["end"] - b["start"]) * (0.76 if b["mode"] == "dialogue_drama" else 0.56)
        _run(["ffmpeg", "-y", "-v", "error", "-ss", f"{ts:.2f}", "-i", str(final_mp4), "-frames:v", "1", str(qa_dir / f"s{b['id']:02d}_{b['mode']}.jpg")])

    desc = "\n".join([
        spec["title"],
        "",
        spec["pinned_comment"],
        "",
        " ".join(f"#{t.replace(' ', '')}" for t in spec["tags"]),
    ])
    meta = {
        "lang": lang,
        "is_short": True,
        "title": spec["title"],
        "description": desc,
        "tags": spec["tags"],
        "category_id": "27",
        "pinned_comment": spec["pinned_comment"],
        "duration_sec": round(_dur(final_mp4), 2),
        "beat_count": len(beats_timed),
        "video": str(final_mp4),
        "thumbnail": str(cover),
        "created_at": dt.datetime.now(dt.timezone.utc).isoformat(),
    }
    (out_dir / "short_meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[DARK-PSYCH-SHORT:{lang.upper()} DONE] {final_mp4} ({meta['duration_sec']}s, {final_mp4.stat().st_size/1e6:.1f} MB) + cover -> {cover}", flush=True)
    return out_dir


if __name__ == "__main__":
    langs = sys.argv[1:] or ["hi", "en"]
    for lg in langs:
        produce_short(lg)

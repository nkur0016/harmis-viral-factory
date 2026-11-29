"""DarkPsych 2D V3 Perfectionist 9:16 Vertical Shorts Producer (Hindi + English).

- ONE continuous human studio take per Short via Gemini 2.5 Flash Native Audio (`Charon`) + Cartesia `sonic-latest` failover (ZERO robotic edge-tts!).
- Strict <=1.65s vertical sub-cuts + 2-panel top/bottom manga split-screens (`subShots`).
- 100% ears-auditioned dark piano + sub-drone + real studio cinema SFX (`studio/public/dark_psych_sfx/`).
- Wired with 'SHIELD' conversion CTA + automatic Drive_Vault sync.
"""
from __future__ import annotations

import base64
import datetime as dt
import html
import json
import os
import shutil
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

from .dark_psych_2d import (
    OUT_BASE,
    PUB_DIR,
    STUDIO_DIR,
    _align_act_beats,
    _cartesia_act_take,
    _dur,
    _gemini_act_take,
    _inject_subshots_and_sfx,
    _polish_act_wav,
    _run,
    _sync_drive_vault,
    _write_srt,
    mix_dark_cinema_master,
)


def build_short_script(lang: str) -> dict:
    if lang == "hi":
        return {
            "folder": "hindi_master",
            "title": "ये 1 Dark Psychology Trick 5 सेकंड में आपका दिमाग़ कंट्रोल करती है #shorts",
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
            "pinned_comment": "Comment करो \"SHIELD\" — पूरी 5 Dark Psychology Tricks और उनके 1-लाइन जवाब की चीट-शीट तुरंत रिप्लाई में मिलेगी! Full 2D वीडियो नीचे लिंक है — और चैनल को SUBSCRIBE ज़रूर करो!",
            "beats": [
                {
                    "id": 1,
                    "mode": "word_flash_drama",
                    "image": "dark_psych_2d/dp_01.jpg",
                    "panelPool": ["dark_psych_2d/dp_01.jpg", "dark_psych_2d/dp_18.jpg", "dark_psych_2d/dp_16.jpg"],
                    "splitPair": ("dark_psych_2d/dp_01.jpg", "dark_psych_2d/dp_17.jpg"),
                    "glitchIn": True,
                    "kicker": "DARK PSYCHOLOGY #01",
                    "headline": "सोचो... तुम्हें कैसे कंट्रोल करते हैं?",
                    "subline": "सिर्फ़ 1 शांत सवाल से!",
                    "flashWords": ["FAKE CHOICE", "MIND TRAP", "EXPOSED"],
                    "vo": "सोचो... कोई चालाक इंसान तुम्हें कभी सीधा हुक्म नहीं देता — वो सिर्फ़ एक शांत सवाल पूछकर पाँच सेकंड में तुम्हारा दिमाग़ लॉक कर देता है!",
                    "caption": "चालाक इंसान हुक्म नहीं — शांत सवाल से दिमाग़ लॉक करता है!",
                },
                {
                    "id": 2,
                    "mode": "trick_card",
                    "image": "dark_psych_2d/dp_04.jpg",
                    "panelPool": ["dark_psych_2d/dp_04.jpg", "dark_psych_2d/dp_17.jpg"],
                    "glitchIn": True,
                    "kicker": "PSYCHOLOGY TRAP",
                    "trickNum": "TRICK #01",
                    "trickName": "ILLUSION OF CHOICE",
                    "trickTag": "नकली आज़ादी का जाल",
                    "vo": "इसका नाम है इल्यूज़न ऑफ़ चॉइस — यानी नकली आज़ादी का जाल।",
                    "caption": "Trick #1: Illusion of Choice (नकली आज़ादी)",
                },
                {
                    "id": 3,
                    "mode": "dialogue_drama",
                    "image": "dark_psych_2d/dp_05.jpg",
                    "panelPool": ["dark_psych_2d/dp_05.jpg", "dark_psych_2d/dp_17.jpg", "dark_psych_2d/dp_09.jpg"],
                    "splitPair": ("dark_psych_2d/dp_17.jpg", "dark_psych_2d/dp_09.jpg"),
                    "kicker": "LIVE EXAMPLE",
                    "leftBubble": "“ये प्रोजेक्ट आज रात करोगे, या कल सुबह 6 बजे?”",
                    "rightBubble": "“अम्म... ठीक है, कल सुबह कर दूँगा!”",
                    "rightDelay": 2.0,
                    "vo": "सुनो कैसे: वो पूछेगा — मेरा काम आज रात करोगे, या कल सुबह छह बजे? और तुम बिना सोचे बोल देते हो — ठीक है, कल सुबह!",
                    "caption": "आज रात या कल सुबह? तुम जाल में फँस गए!",
                },
                {
                    "id": 4,
                    "mode": "choice_trap_ui",
                    "image": "dark_psych_2d/dp_04.jpg",
                    "panelPool": ["dark_psych_2d/dp_04.jpg", "dark_psych_2d/dp_18.jpg"],
                    "glitchIn": True,
                    "kicker": "HIDDEN SYSTEM",
                    "choiceA": "आज रात काम करो",
                    "choiceB": "कल सुबह 6 बजे",
                    "trapFooter": "दोनों दरवाज़े = मैनिपुलेटर की जीत!",
                    "vo": "ध्यान से देखो! ऑप्शन ए भी उसका फ़ायदा, ऑप्शन बी भी उसका फ़ायदा — उसने तुम्हारा 'ना' बोलने का रास्ता ही गायब कर दिया!",
                    "caption": "दोनों रास्ते उसके — तुम्हारा 'ना' गायब कर दिया!",
                },
                {
                    "id": 5,
                    "mode": "silence_timer",
                    "image": "dark_psych_2d/dp_08.jpg",
                    "panelPool": ["dark_psych_2d/dp_08.jpg", "dark_psych_2d/dp_20.jpg"],
                    "kicker": "COUNTER WEAPON",
                    "timerLabel": "3-SECOND POWER PAUSE",
                    "vo": "इसे तोड़ने का नियम सीधा है: तुरंत जवाब मत दो! तीन सेकंड शांत रहो, और दोनों दरवाज़े ठुकराकर तीसरा रास्ता खुद बनाओ।",
                    "caption": "तुरंत जवाब मत दो — 3 सेकंड शांत रहो!",
                },
                {
                    "id": 6,
                    "mode": "power_flip",
                    "image": "dark_psych_2d/dp_13.jpg",
                    "panelPool": ["dark_psych_2d/dp_13.jpg", "dark_psych_2d/dp_24.jpg"],
                    "glitchIn": True,
                    "kicker": "BREAK THE STRINGS",
                    "beforeLabel": "1-LINE COUNTER",
                    "afterLabel": "STRINGS CUT: 100%",
                    "counterPhrase": "“दोनों में से कोई नहीं — मैं शुक्रवार को देखकर बताऊँगा।”",
                    "subline": "पूरा कंट्रोल वापस तुम्हारे हाथ में!",
                    "vo": "सीधा बोलो — दोनों में से कोई नहीं, मैं शुक्रवार को देखकर बताऊँगा! एक सेकंड में उसकी सारी स्ट्रिंग्स टूट जाएँगी।",
                    "caption": "“दोनों नहीं — मैं शुक्रवार को बताऊँगा!” खेल ख़त्म।",
                },
                {
                    "id": 7,
                    "mode": "kinetic_noir",
                    "image": "dark_psych_2d/dp_23.jpg",
                    "panelPool": ["dark_psych_2d/dp_23.jpg", "dark_psych_2d/dp_16.jpg"],
                    "kicker": "COMMENT 'SHIELD' • SUBSCRIBE",
                    "headline": "बाक़ी 4 ट्रिक्स और ख़तरनाक हैं!",
                    "subline": "नीचे SHIELD कमेंट करो • Full 2D वीडियो पिन है",
                    "vo": "ये तो सिर्फ़ पहली ट्रिक थी! पाँचों जवाबों की चीट-शीट के लिए नीचे SHIELD कमेंट करो, और अभी सब्सक्राइब करो!",
                    "caption": "नीचे SHIELD कमेंट करो और SUBSCRIBE करो!",
                },
            ],
        }

    return {
        "folder": "english_master",
        "title": "This 1 Dark Psychology Trick Hijacks Your Brain in 5 Seconds #shorts",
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
        "pinned_comment": "Comment \"SHIELD\" below for the complete 5-Trick Anti-Manipulation Counter-Script Cheat-Sheet! Tap the full 2D breakdown linked below — and SUBSCRIBE so nobody pulls your strings again!",
        "beats": [
            {
                "id": 1,
                "mode": "word_flash_drama",
                "image": "dark_psych_2d/dp_01.jpg",
                "panelPool": ["dark_psych_2d/dp_01.jpg", "dark_psych_2d/dp_18.jpg", "dark_psych_2d/dp_16.jpg"],
                "splitPair": ("dark_psych_2d/dp_01.jpg", "dark_psych_2d/dp_17.jpg"),
                "glitchIn": True,
                "kicker": "DARK PSYCHOLOGY #01",
                "headline": "HOW MANIPULATORS HIJACK YOUR CHOICE",
                "subline": "With one calm question...",
                "flashWords": ["FAKE CHOICE", "MIND TRAP", "EXPOSED"],
                "vo": "A skilled manipulator never gives you an order — they hide their demand inside one calm question that locks your brain in five seconds.",
                "caption": "Manipulators never order — one calm question locks your brain.",
            },
            {
                "id": 2,
                "mode": "trick_card",
                "image": "dark_psych_2d/dp_04.jpg",
                "panelPool": ["dark_psych_2d/dp_04.jpg", "dark_psych_2d/dp_17.jpg"],
                "glitchIn": True,
                "kicker": "PSYCHOLOGY TRAP",
                "trickNum": "TRICK #01",
                "trickName": "ILLUSION OF CHOICE",
                "trickTag": "THE FAKE FREEDOM TRAP",
                "vo": "It's called the Illusion of Choice — and people use it on you every single week.",
                "caption": "Trick #1: The Illusion of Choice",
            },
            {
                "id": 3,
                "mode": "dialogue_drama",
                "image": "dark_psych_2d/dp_05.jpg",
                "panelPool": ["dark_psych_2d/dp_05.jpg", "dark_psych_2d/dp_17.jpg", "dark_psych_2d/dp_09.jpg"],
                "splitPair": ("dark_psych_2d/dp_17.jpg", "dark_psych_2d/dp_09.jpg"),
                "kicker": "LIVE EXAMPLE",
                "leftBubble": "“Should we finish my report tonight, or at 6 AM tomorrow?”",
                "rightBubble": "“Uh... fine, let's do 6 AM tomorrow.”",
                "rightDelay": 1.9,
                "vo": "Listen closely: they ask, should we finish my report tonight or at six AM tomorrow? And on autopilot, you pick six AM.",
                "caption": "Tonight or 6 AM? On autopilot, you stepped inside!",
            },
            {
                "id": 4,
                "mode": "choice_trap_ui",
                "image": "dark_psych_2d/dp_04.jpg",
                "panelPool": ["dark_psych_2d/dp_04.jpg", "dark_psych_2d/dp_18.jpg"],
                "glitchIn": True,
                "kicker": "HIDDEN SYSTEM",
                "choiceA": "WORK LATE TONIGHT",
                "choiceB": "6 AM TOMORROW",
                "trapFooter": "BOTH DOORS = MANIPULATOR WINS!",
                "vo": "Look at both doors! Door A serves them. Door B serves them. Your right to say no was quietly erased from the room.",
                "caption": "Both doors serve them — your NO vanished!",
            },
            {
                "id": 5,
                "mode": "silence_timer",
                "image": "dark_psych_2d/dp_08.jpg",
                "panelPool": ["dark_psych_2d/dp_08.jpg", "dark_psych_2d/dp_20.jpg"],
                "kicker": "COUNTER WEAPON",
                "timerLabel": "3-SECOND POWER PAUSE",
                "vo": "Break it instantly: hold three cold seconds of silence, reject both fake doors, and introduce option three.",
                "caption": "Pause 3 cold seconds — reject both fake doors!",
            },
            {
                "id": 6,
                "mode": "power_flip",
                "image": "dark_psych_2d/dp_13.jpg",
                "panelPool": ["dark_psych_2d/dp_13.jpg", "dark_psych_2d/dp_24.jpg"],
                "glitchIn": True,
                "kicker": "BREAK THE STRINGS",
                "beforeLabel": "EXACT COUNTER SCRIPT",
                "afterLabel": "STRINGS SNAPPED: 100%",
                "counterPhrase": "“Neither works for me — I'll check my schedule Friday.”",
                "subline": "Control flips straight back to you.",
                "vo": "Say calmly: neither works for me, I'll check my schedule Friday. Their entire frame collapses on the spot.",
                "caption": "“Neither works — I'll check Friday.” Frame shattered!",
            },
            {
                "id": 7,
                "mode": "kinetic_noir",
                "image": "dark_psych_2d/dp_23.jpg",
                "panelPool": ["dark_psych_2d/dp_23.jpg", "dark_psych_2d/dp_16.jpg"],
                "kicker": "COMMENT 'SHIELD' • SUBSCRIBE",
                "headline": "THE OTHER 4 TRICKS ARE EVEN DARKER!",
                "subline": "Comment SHIELD • Tap Full 2D Video Below",
                "vo": "That's only Trick one. Comment SHIELD for all five counter-scripts, tap the full 2D breakdown below, and subscribe right now!",
                "caption": "Comment SHIELD + tap full 2D video below!",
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


def produce_short(lang: str, audio_only: bool = False, force_voice: bool = False) -> Path:
    spec = build_short_script(lang)
    out_dir = OUT_BASE / spec["folder"]
    work = out_dir / "short_audio_v3"
    work.mkdir(parents=True, exist_ok=True)

    raw_w = work / "short_take_raw.wav"
    clean_w = work / "short_take_clean.wav"
    lines = [b["vo"] for b in spec["beats"]]
    if not (raw_w.exists() and raw_w.stat().st_size > 20000 and not force_voice):
        ok = _gemini_act_take(lines, raw_w, lang=lang, voice_name="Charon")
        if not ok:
            ok = _cartesia_act_take(lines, raw_w, lang=lang)
        if not ok:
            raise RuntimeError(f"Human voice API failed for Short ({lang}) — refusing robotic fallback!")
        print(f"[short:voice:{lang}] SINGLE CONTINUOUS HUMAN TAKE OK ({raw_w.stat().st_size//1024} KB)", flush=True)

    _polish_act_wav(raw_w, clean_w)
    lead_sil = work / "sil_lead.wav"
    tail_sil = work / "sil_tail.wav"
    _run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", "0.14", "-c:a", "pcm_s16le", str(lead_sil)])
    _run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", "0.45", "-c:a", "pcm_s16le", str(tail_sil)])
    concat_txt = work / "short_concat.txt"
    concat_txt.write_text("\n".join(f"file '{p.resolve().as_posix()}'" for p in (lead_sil, clean_w, tail_sil)), encoding="utf-8")
    narration_wav = work / "short_narration_human.wav"
    _run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-c", "copy", str(narration_wav)])

    ranges = _align_act_beats(spec["beats"], clean_w, 0.14)
    total_dur = round(_dur(narration_wav), 2)
    beats_timed, sfx_events = _inject_subshots_and_sfx(spec["beats"], ranges)
    beats_timed[-1]["end"] = total_dur

    total_subshots = sum(len(bt.get("subShots", [])) for bt in beats_timed)
    avg_cut = round(total_dur / max(1, total_subshots), 2)
    print(f"[short:v3:{lang}] {len(beats_timed)} beats -> {total_subshots} vertical cuts ({avg_cut}s/cut!) + {len(sfx_events)} SFX hits", flush=True)

    master = mix_dark_cinema_master(work, narration_wav, total_dur, sfx_events)
    audio_pub_name = f"short_master_v3_{lang}.m4a"
    shutil.copy2(master, PUB_DIR / audio_pub_name)

    props = {
        "title": spec["short_series"],
        "lang": lang,
        "duration": total_dur,
        "audioFile": f"dark_psych_2d/{audio_pub_name}",
        "beats": beats_timed,
    }
    props_path = out_dir / "short_props.json"
    props_path.write_text(json.dumps(props, indent=2, ensure_ascii=False), encoding="utf-8")

    if audio_only:
        print(f"[SHORT AUDIO-ONLY QA READY:{lang.upper()}] -> {work / 'qa_preview_35s.mp3'}", flush=True)
        return out_dir

    raw_mp4 = out_dir / "short_raw.mp4"
    _run(
        [
            "npx.cmd" if os.name == "nt" else "npx",
            "remotion", "render", "DarkPsych2DShort", str(raw_mp4),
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
        ts = b["start"] + (b["end"] - b["start"]) * (0.72 if b["mode"] == "dialogue_drama" else 0.52)
        _run(["ffmpeg", "-y", "-v", "error", "-ss", f"{ts:.2f}", "-i", str(final_mp4), "-frames:v", "1", str(qa_dir / f"s{b['id']:02d}_{b['mode']}.jpg")])

    desc = "\n".join([
        'Comment "SHIELD" for the 5-Trick Anti-Manipulation Counter-Script Cheat-Sheet!',
        "",
        spec["title"],
        "",
        spec["pinned_comment"],
        "",
        " ".join(f"#{t.replace(' ', '')}" for t in spec["tags"]),
    ])
    meta = {
        "lang": lang,
        "version": "v3_perfectionist",
        "is_short": True,
        "cta_keyword": "SHIELD",
        "title": spec["title"],
        "description": desc,
        "tags": spec["tags"],
        "category_id": "27",
        "pinned_comment": spec["pinned_comment"],
        "duration_sec": round(_dur(final_mp4), 2),
        "beat_count": len(beats_timed),
        "visual_cut_count": total_subshots,
        "avg_sec_per_cut": avg_cut,
        "video": str(final_mp4),
        "thumbnail": str(cover),
        "created_at": dt.datetime.now(dt.timezone.utc).isoformat(),
    }
    (out_dir / "short_meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    _sync_drive_vault(lang, out_dir)
    print(f"[DARK-PSYCH-SHORT-V3:{lang.upper()} DONE] {final_mp4} ({meta['duration_sec']}s, {total_subshots} cuts @ {avg_cut}s/cut, {final_mp4.stat().st_size/1e6:.1f} MB)", flush=True)
    return out_dir


if __name__ == "__main__":
    audio_only_flag = "--audio-only" in sys.argv
    force_voice_flag = "--force-voice" in sys.argv
    langs = [a for a in sys.argv[1:] if not a.startswith("--")] or ["hi", "en"]
    for lg in langs:
        produce_short(lg, audio_only=audio_only_flag, force_voice=force_voice_flag)

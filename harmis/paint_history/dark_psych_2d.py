"""Dual-Language (Hindi + English) Viral Dark Psychology 2D Graphic-Novel Producer.

Reverse-engineered directly via `rea-video` from:
  - Hindi #1 Viral Hit:   Core Mind (2.65M views, 30 cuts/60s = 2.0s/cut, dark anime noir aesthetic)
  - English #1 Viral Hit: EverythingProfessor (3.0M views, 0:00 badge wheel + 2-character speech drama + counter-moves)

Produces BOTH:
  - Hindi Master  (`hi-IN-MadhurNeural`, native conversational Indian Hindi script + Devanagari/Hinglish thumbnail)
  - English Master (`en-US-ChristopherNeural`, punchy US storytelling + high-CTR English thumbnail)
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
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

from ..config import OUTPUT_DIR, ROOT

STUDIO_DIR = ROOT / "studio"
AUDIO_DIR = STUDIO_DIR / "public" / "audio"
PUB_DIR = STUDIO_DIR / "public" / "dark_psych_2d"
OUT_BASE = OUTPUT_DIR / "rea_darkpsych"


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


async def _edge_tts(text: str, out_mp3: Path, voice: str, rate: str) -> None:
    import edge_tts
    await edge_tts.Communicate(text, voice=voice, rate=rate).save(str(out_mp3))


def _synth_beat(text: str, out_wav: Path, voice: str, rate: str = "+7%") -> float:
    tmp = out_wav.with_suffix(".mp3")
    asyncio.run(_edge_tts(text, tmp, voice, rate))
    _run([
        "ffmpeg", "-y", "-v", "error", "-i", str(tmp),
        "-af", "silenceremove=start_periods=1:start_duration=0.03:start_threshold=-46dB,areverse,silenceremove=start_periods=1:start_duration=0.05:start_threshold=-46dB,areverse",
        "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", str(out_wav),
    ])
    tmp.unlink(missing_ok=True)
    return _dur(out_wav)


def build_script(lang: str) -> dict:
    """24 rapid-fire multi-layer 2D beats (~2.4-3.8s each) in native Hindi or English."""
    p = "dark_psych_2d"
    if lang == "hi":
        return {
            "folder": "hindi_master",
            "voice": "hi-IN-MadhurNeural",
            "rate": "+9%",
            "title": "5 Dark Psychology Tricks Jinse Log Aapko Control Karte Hain (Aur Unhe Kaise Todein!)",
            "thumb_kicker": "5 DARK PSYCHOLOGY TRICKS",
            "thumb_line1": "दिमाग़ कंट्रोल",
            "thumb_line2": "कैसे करते हैं?",
            "thumb_sub": "बचने के 5 असली तरीके • 2D EXPLAINED",
            "pinned_comment": (
                "Sach batana — in 5 dark psychology tricks mein se kaunsi trick kisi ne aap par use ki hai? "
                "Aur kya aapne 3-second test mein sahi option (B) guess kiya tha? Comment mein batao!"
            ),
            "tags": [
                "dark psychology hindi", "manipulation tricks in hindi", "human psychology facts hindi",
                "how to read anyone in hindi", "gaslighting explained hindi", "2d animation hindi",
                "dark psychology tricks", "psychology documentary hindi",
            ],
            "beats": [
                {
                    "id": 1, "chapter": "5 Hidden Mind Traps", "mode": "badge_wheel",
                    "image": f"{p}/dp_14.jpg", "camera": "snap_zoom", "glitchIn": True,
                    "kicker": "DARK PSYCHOLOGY EXPOSED", "headline": "5 TRICKS JO AAPKA DIMAAG CONTROL KARTI HAIN",
                    "badges": ["CHOICE TRAP", "GASLIGHTING", "SILENT STARE", "GUILT HOOK", "BREAK FREE"],
                    "vo": "आज मैं आपको पाँच ऐसी डार्क साइकोलॉजी ट्रिक्स दिखाऊँगा जिनसे लोग चुपचाप आपका दिमाग़ कंट्रोल करते हैं — और बिना लड़े उन्हें तोड़ने का असली तरीका।",
                    "caption": "5 Dark Psychology Tricks jo aapka dimaag control karti hain",
                    "sfx": [("cinema_subdrop.wav", 0.0, 0.9), ("pro_ui_pop.mp3", 0.4, 0.5), ("pro_ui_pop.mp3", 0.8, 0.5), ("pro_ui_pop.mp3", 1.2, 0.5)],
                    "gap": 0.14,
                },
                {
                    "id": 2, "mode": "word_flash_drama", "image": f"{p}/dp_01.jpg", "camera": "whip_shake", "glitchIn": True,
                    "flashWords": ["NO MAGIC.", "NO HYPNOTISM.", "PURE PSYCHOLOGY."],
                    "vo": "ये कोई जादू नहीं है। ये आपके दिमाग़ के शॉर्टकट्स का खेल है।",
                    "caption": "Ye koi jaadu nahi — ye aapke brain ke shortcuts ka khel hai.",
                    "sfx": [("pro_impact_cine.mp3", 0.0, 0.85), ("pro_hit_exciting.mp3", 1.4, 0.7)],
                    "gap": 0.12,
                },
                {
                    "id": 3, "mode": "kinetic_noir", "image": f"{p}/dp_02.jpg", "camera": "push_in",
                    "kicker": "WARNING • EDUCATIONAL ONLY", "headline": "SHIKAAR MAT BANO",
                    "vo": "ध्यान से देखना — हो सकता है इनमें से तीसरी ट्रिक आज ही किसी ने आप पर इस्तेमाल की हो।",
                    "caption": "Dhyan se dekho — shayad Trick #3 aaj hi kisi ne aap par use ki ho.",
                    "sfx": [("cinema_riser.wav", 1.2, 0.55)],
                    "gap": 0.16,
                },
                # TRICK 1: ILLUSION OF CHOICE
                {
                    "id": 4, "chapter": "Trick #1: Illusion of Choice", "mode": "trick_card",
                    "image": f"{p}/dp_04.jpg", "camera": "snap_zoom", "glitchIn": True,
                    "trickNum": "TRICK #01", "trickName": "ILLUSION OF CHOICE", "trickTag": "नकली आज़ादी का जाल",
                    "vo": "ट्रिक नंबर एक — द इल्यूज़न ऑफ़ चॉइस।",
                    "caption": "Trick #1 — The Illusion of Choice (Nakli Azaadi ka Jaal)",
                    "sfx": [("cinema_subdrop.wav", 0.0, 0.9), ("pro_air_whoosh.mp3", 0.05, 0.6)],
                    "gap": 0.14,
                },
                {
                    "id": 5, "mode": "dialogue_drama", "image": f"{p}/dp_05.jpg", "camera": "pan_right",
                    "leftBubble": "Project aaj raat complete karoge ya kal subah 6 baje?",
                    "rightBubble": "Umm... theek hai kal subah kar dunga!",
                    "rightDelay": 2.4,
                    "vo": "चालाक लोग आपसे हाँ या ना नहीं पूछते। वो पूछते हैं — काम आज रात करोगे या कल सुबह छह बजे? और आप अनजाने में हाँ बोल देते हो।",
                    "caption": "Chalaak log HAAN ya NA nahi — do nakli options puchte hain!",
                    "sfx": [("pro_ui_pop.mp3", 0.2, 0.65), ("pro_switch_tap.mp3", 2.4, 0.65)],
                    "gap": 0.14,
                },
                {
                    "id": 6, "mode": "choice_trap_ui", "image": f"{p}/dp_04.jpg", "camera": "push_in",
                    "choiceA": "AAJ RAAT KAAM KARO", "choiceB": "KAL SUBAH 6 BAJE",
                    "trapFooter": "DONO OPTIONS = MANIPULATOR KI JEET!",
                    "vo": "आपके दिमाग़ को लगता है कि फैसला आपने लिया — लेकिन दोनों ही रास्तों से जीत सामने वाले की हुई।",
                    "caption": "Dono options unhone set kiye — aapka 'NO' chhupa diya gaya!",
                    "sfx": [("pro_marker_line.mp3", 1.1, 0.7), ("pro_impact_cine.mp3", 2.2, 0.75)],
                    "gap": 0.16,
                },
                {
                    "id": 7, "mode": "power_flip", "image": f"{p}/dp_11.jpg", "camera": "snap_zoom",
                    "kicker": "COUNTER-MOVE #01", "afterLabel": "YOUR POWER",
                    "counterPhrase": "“Dono mein se koi nahi — main Friday tak update dunga.”",
                    "vo": "इसे तोड़ने का तरीका — कभी उनके दिए दो ऑप्शन मत चुनो। हमेशा तीसरा ऑप्शन खुद बनाओ।",
                    "caption": "Counter-Move: Unke 2 options reject karke 3rd option khud do!",
                    "sfx": [("pro_ui_success.mp3", 0.35, 0.8), ("pro_chime.mp3", 1.5, 0.55)],
                    "gap": 0.18,
                },
                # TRICK 2: GASLIGHTING
                {
                    "id": 8, "chapter": "Trick #2: Reality Gaslighting", "mode": "trick_card",
                    "image": f"{p}/dp_06.jpg", "camera": "snap_zoom", "glitchIn": True,
                    "trickNum": "TRICK #02", "trickName": "REALITY GASLIGHTING", "trickTag": "अपनी ही याददाश्त पर शक कराना",
                    "vo": "ट्रिक नंबर दो — रियलिटी गैसलाइटिंग।",
                    "caption": "Trick #2 — Reality Gaslighting",
                    "sfx": [("cinema_subdrop.wav", 0.0, 0.9)],
                    "gap": 0.12,
                },
                {
                    "id": 9, "mode": "dialogue_drama", "image": f"{p}/dp_06.jpg", "camera": "push_in",
                    "leftBubble": "Maine aisa kabhi nahi kaha! Tum zyada overreact kar rahe ho.",
                    "rightBubble": "Shayad meri hi galti thi...?",
                    "rightDelay": 2.3,
                    "vo": "जब आप उनकी गलती पकड़ते हो, वो गुस्सा नहीं होते — वो शांत आवाज़ में कहते हैं: मैंने ऐसा कभी नहीं कहा, तुम ओवररिएक्ट कर रहे हो।",
                    "caption": "Galti unki hoti hai — par blame aapke dimaag par daal dete hain!",
                    "sfx": [("record_scratch.mp3", 0.2, 0.75), ("pro_ui_pop.mp3", 2.3, 0.6)],
                    "gap": 0.14,
                },
                {
                    "id": 10, "mode": "trio_escalator", "image": f"{p}/dp_07.jpg", "camera": "whip_shake", "glitchIn": True,
                    "trioWords": ["CONFUSION", "SELF-DOUBT", "TOTAL CONTROL"],
                    "vo": "धीरे-धीरे कन्फ्यूज़न बनता है, फिर खुद पर शक — और एक दिन आप अपनी आँखों से ज़्यादा उनकी बातों पर यकीन करने लगते हो।",
                    "caption": "Confusion → Self-Doubt → Total Control!",
                    "sfx": [("pro_hit_exciting.mp3", 0.05, 0.7), ("pro_hit_exciting.mp3", 0.7, 0.75), ("pro_impact_cine.mp3", 1.35, 0.9)],
                    "gap": 0.16,
                },
                {
                    "id": 11, "mode": "power_flip", "image": f"{p}/dp_12.jpg", "camera": "pull_out",
                    "kicker": "COUNTER-MOVE #02", "afterLabel": "REALITY LOCKED",
                    "counterPhrase": "“Important baatein WhatsApp / notes mein likho — proof kabhi jhooth nahi bolta.”",
                    "vo": "इसका इलाज — बहस मत करो। ज़रूरी बातें मैसेज या नोट्स में लिखो। गैसलाइटर सबूत देखते ही पीछे हट जाता है।",
                    "caption": "Counter-Move: Behas chhodo, written proof rakho!",
                    "sfx": [("pro_ui_success.mp3", 0.35, 0.8)],
                    "gap": 0.18,
                },
                # INTERACTIVE 3-SECOND VIEWER TEST!
                {
                    "id": 12, "chapter": "Live 3-Second Manipulation Test", "mode": "interactive_trap",
                    "image": f"{p}/dp_03.jpg", "camera": "snap_zoom", "glitchIn": True,
                    "kicker": "LIVE 3-SECOND TEST • COMMENT BELOW",
                    "question": "“Itna sab kiya tumhare liye, aur tum ek chhota kaam nahi kar sakte?” — Ye kaunsi trick hai?",
                    "options": [
                        "Sincere Friendship",
                        "Weaponized Guilt-Tripping",
                        "Logical Negotiation",
                    ],
                    "correctIdx": 1,
                    "stampText": "EXPOSED!",
                    "revealWord": "सही जवाब है बी",
                    "vo": "अब आपका तीन सेकंड का लाइव टेस्ट! अगर कोई कहे — मैंने तुम्हारे लिए इतना किया और तुम एक छोटा काम नहीं कर सकते — ये क्या है? तीन, दो, एक — सही जवाब है बी! ये वेपनाइज़्ड गिल्ट-ट्रिपिंग है।",
                    "caption": "3-Second Test: Ye kaunsi manipulation trick hai? Comment B if you got it!",
                    "sfx": [],
                    "gap": 0.20,
                },
                # TRICK 3: WEAPONIZED SILENCE
                {
                    "id": 13, "chapter": "Trick #3: The 3-Second Silent Stare", "mode": "trick_card",
                    "image": f"{p}/dp_08.jpg", "camera": "snap_zoom", "glitchIn": True,
                    "trickNum": "TRICK #03", "trickName": "WEAPONIZED SILENCE", "trickTag": "3 सेकंड की ख़ामोशी का दबाव",
                    "vo": "ट्रिक नंबर तीन — द थ्री-सेकंड साइलेंट स्टेयर।",
                    "caption": "Trick #3 — Weaponized Silence (3-Second Silent Stare)",
                    "sfx": [("cinema_subdrop.wav", 0.0, 0.9)],
                    "gap": 0.14,
                },
                {
                    "id": 14, "mode": "silence_timer", "image": f"{p}/dp_08.jpg", "camera": "push_in",
                    "timerLabel": "SILENCE PRESSURE",
                    "vo": "जब कोई झूठ बोल रहा हो या अजीब बात कहे, तो चिल्लाओ मत — बस तीन सेकंड चुपचाप उनकी आँखों में देखो।",
                    "caption": "Chillaao mat — bas 3 second chupchaap unki aankhon mein dekho!",
                    "sfx": [("pro_clock_tick.mp3", 1.2, 0.75), ("pro_clock_tick.mp3", 2.1, 0.75), ("pro_clock_tick.mp3", 3.0, 0.75)],
                    "gap": 0.14,
                },
                {
                    "id": 15, "mode": "kinetic_noir", "image": f"{p}/dp_09.jpg", "camera": "whip_shake",
                    "kicker": "INSTANT REACTION", "headline": "KHUD SACH UGAL DENGE!",
                    "vo": "इंसानी दिमाग़ को सन्नाटा बर्दाश्त नहीं होता — घबराकर सामने वाला खुद ओवर-एक्सप्लेन करने लगेगा और सच बाहर आ जाएगा।",
                    "caption": "Sannaata dekhkar jhootha insaan khud over-explain kar deta hai!",
                    "sfx": [("pro_hit_exciting.mp3", 0.1, 0.8), ("pro_shimmer.mp3", 2.2, 0.55)],
                    "gap": 0.16,
                },
                # TRICK 4: GUILT HOOK
                {
                    "id": 16, "chapter": "Trick #4: Hidden Guilt Hook", "mode": "trick_card",
                    "image": f"{p}/dp_10.jpg", "camera": "snap_zoom", "glitchIn": True,
                    "trickNum": "TRICK #04", "trickName": "THE GUILT HOOK", "trickTag": "एहसान दिखाकर क़र्ज़दार बनाना",
                    "vo": "ट्रिक नंबर चार — द हिडन गिल्ट हुक।",
                    "caption": "Trick #4 — The Hidden Guilt Hook",
                    "sfx": [("cinema_subdrop.wav", 0.0, 0.85)],
                    "gap": 0.12,
                },
                {
                    "id": 17, "mode": "kinetic_noir", "image": f"{p}/dp_10.jpg", "camera": "pan_left",
                    "kicker": "THE RECIPROCITY TRAP", "headline": "FREE FAVOR ≠ FREE",
                    "vo": "कुछ लोग बिना माँगे छोटी मदद करते हैं — प्यार से नहीं, बल्कि बाद में बड़ा फेवर वसूलने का इमोशनल बिल बनाने के लिए।",
                    "caption": "Bina maange chhoti madad — baad mein bada emotional bill vasoolne ke liye!",
                    "sfx": [("pro_air_whoosh.mp3", 0.05, 0.6)],
                    "gap": 0.14,
                },
                {
                    "id": 18, "mode": "power_flip", "image": f"{p}/dp_13.jpg", "camera": "snap_zoom", "glitchIn": True,
                    "kicker": "COUNTER-MOVE #04", "afterLabel": "STRINGS CUT",
                    "counterPhrase": "“Thanks for helping — par main is cheez ke liye abhi available nahi hoon.”",
                    "vo": "जवाब सिंपल है — मदद के लिए थैंक्स बोलो, लेकिन गिल्ट में आकर कभी अपनी बाउंड्री मत तोड़ो।",
                    "caption": "Counter-Move: Thanks bolo, par guilt mein apni boundary mat todo!",
                    "sfx": [("pro_impact_cine.mp3", 0.1, 0.9), ("pro_ui_success.mp3", 0.55, 0.75)],
                    "gap": 0.18,
                },
                # TRICK 5: THE CHARMING MASK + FINALE
                {
                    "id": 19, "chapter": "Trick #5: Love Bombing Mask", "mode": "trick_card",
                    "image": f"{p}/dp_03.jpg", "camera": "snap_zoom", "glitchIn": True,
                    "trickNum": "TRICK #05", "trickName": "THE CHARMING MASK", "trickTag": "हद से ज़्यादा तारीफ़ का जाल",
                    "vo": "और पाँचवीं सबसे ख़तरनाक ट्रिक — द चार्मिंग मास्क, यानी लव बॉम्बिंग।",
                    "caption": "Trick #5 — The Charming Mask (Love Bombing)",
                    "sfx": [("cinema_subdrop.wav", 0.0, 0.9)],
                    "gap": 0.14,
                },
                {
                    "id": 20, "mode": "kinetic_noir", "image": f"{p}/dp_03.jpg", "camera": "push_in",
                    "kicker": "RULE OF TRUST", "headline": "FAST TRUST = RED FLAG",
                    "vo": "जो इंसान पहले ही दिन आपको दुनिया का सबसे ख़ास व्यक्ति बता दे — समझ लो वो आपका गार्ड नीचे गिरा रहा है। असली भरोसा वक़्त लेता है।",
                    "caption": "Pehle hi din had se zyada tareef = Red Flag! Asli bharosa waqt leta hai.",
                    "sfx": [("cinema_ping.wav", 0.4, 0.65), ("pro_air_whoosh.mp3", 3.2, 0.5)],
                    "gap": 0.16,
                },
                {
                    "id": 21, "mode": "kinetic_noir", "image": f"{p}/dp_15.jpg", "camera": "pull_out",
                    "kicker": "SUBSCRIBE • DAILY 2D PSYCHOLOGY", "headline": "AB CONTROL AAPKE HAATH MEIN",
                    "subline": "Comment karo — kaunsi trick sabse khatarnak lagi?",
                    "vo": "डार्क साइकोलॉजी दूसरों को नुकसान पहुँचाने के लिए नहीं, खुद को बचाने के लिए सीखनी चाहिए। कमेंट में बताओ कौनसी ट्रिक सबसे ख़तरनाक लगी — और सब्सक्राइब करो अगले एपिसोड के लिए!",
                    "caption": "Comment karo kaunsi trick sabse khatarnak lagi — aur Subscribe karo!",
                    "sfx": [("cinema_subdrop.wav", 0.05, 0.8), ("pro_chime.mp3", 4.0, 0.6)],
                    "gap": 0.0,
                },
            ],
        }

    # ENGLISH HIGH-RPM MASTER TWIN
    return {
        "folder": "english_master",
        "voice": "en-US-ChristopherNeural",
        "rate": "+7%",
        "title": "5 Dark Psychology Tricks People Secretly Use on You (And How to Break Them)",
        "thumb_kicker": "5 DARK PSYCHOLOGY TRICKS",
        "thumb_line1": "THEY CONTROL",
        "thumb_line2": "YOUR MIND",
        "thumb_sub": "AND HOW TO BREAK EVERY ONE • 2D EXPLAINED",
        "pinned_comment": (
            "Be honest — which of these 5 dark psychology tricks have you caught someone using on you? "
            "And did you spot B before the 3-second countdown hit zero? Drop it below!"
        ),
        "tags": [
            "dark psychology tricks", "manipulation techniques explained", "how to spot manipulation",
            "gaslighting explained", "psychology 2d animation", "how to read anyone",
            "dark psychology defense", "animated psychology documentary",
        ],
        "beats": [
            {
                "id": 1, "chapter": "5 Hidden Mind Traps", "mode": "badge_wheel",
                "image": f"{p}/dp_14.jpg", "camera": "snap_zoom", "glitchIn": True,
                "kicker": "DARK PSYCHOLOGY EXPOSED", "headline": "5 TRICKS SECRETLY USED ON YOUR MIND",
                "badges": ["CHOICE TRAP", "GASLIGHTING", "SILENT STARE", "GUILT HOOK", "BREAK FREE"],
                "vo": "Today I will expose five dark psychology tricks people quietly use to steer your decisions — and the exact counter-move that shuts down every single one.",
                "caption": "5 dark psychology tricks used to steer your mind — and how to break them.",
                "sfx": [("cinema_subdrop.wav", 0.0, 0.9), ("pro_ui_pop.mp3", 0.4, 0.5), ("pro_ui_pop.mp3", 0.8, 0.5), ("pro_ui_pop.mp3", 1.2, 0.5)],
                "gap": 0.14,
            },
            {
                "id": 2, "mode": "word_flash_drama", "image": f"{p}/dp_01.jpg", "camera": "whip_shake", "glitchIn": True,
                "flashWords": ["NOT MAGIC.", "NOT HYPNOTISM.", "PURE PSYCHOLOGY."],
                "vo": "It isn't magic or hypnosis. It's hijacking shortcuts already wired inside your brain.",
                "caption": "It isn't magic — it's hijacking shortcuts wired into your brain.",
                "sfx": [("pro_impact_cine.mp3", 0.0, 0.85), ("pro_hit_exciting.mp3", 1.5, 0.7)],
                "gap": 0.12,
            },
            {
                "id": 3, "mode": "kinetic_noir", "image": f"{p}/dp_02.jpg", "camera": "push_in",
                "kicker": "SELF-DEFENSE ONLY", "headline": "DON'T BE THE PUPPET",
                "vo": "Watch closely — there is a high chance someone used Trick Number Three on you this very week.",
                "caption": "Watch closely — someone may have used Trick #3 on you this week.",
                "sfx": [("cinema_riser.wav", 1.2, 0.55)],
                "gap": 0.16,
            },
            {
                "id": 4, "chapter": "Trick #1: Illusion of Choice", "mode": "trick_card",
                "image": f"{p}/dp_04.jpg", "camera": "snap_zoom", "glitchIn": True,
                "trickNum": "TRICK #01", "trickName": "ILLUSION OF CHOICE", "trickTag": "THE FAKE FREEDOM TRAP",
                "vo": "Trick number one — the Illusion of Choice.",
                "caption": "Trick #1 — The Illusion of Choice",
                "sfx": [("cinema_subdrop.wav", 0.0, 0.9), ("pro_air_whoosh.mp3", 0.05, 0.6)],
                "gap": 0.14,
            },
            {
                "id": 5, "mode": "dialogue_drama", "image": f"{p}/dp_05.jpg", "camera": "pan_right",
                "leftBubble": "Should we finish my project tonight, or at 6 AM tomorrow?",
                "rightBubble": "Uh... fine, let's do 6 AM tomorrow.",
                "rightDelay": 2.3,
                "vo": "Skilled manipulators never ask yes or no. They ask: do you want to finish this tonight, or at six A.M. tomorrow? And you agree without realizing 'no' vanished.",
                "caption": "Manipulators never ask YES or NO — they hide 'NO' behind two fake options.",
                "sfx": [("pro_ui_pop.mp3", 0.2, 0.65), ("pro_switch_tap.mp3", 2.3, 0.65)],
                "gap": 0.14,
            },
            {
                "id": 6, "mode": "choice_trap_ui", "image": f"{p}/dp_04.jpg", "camera": "push_in",
                "choiceA": "WORK TONIGHT", "choiceB": "6 AM TOMORROW",
                "trapFooter": "BOTH DOORS = MANIPULATOR WINS!",
                "vo": "Your brain feels free because you picked door B — yet both doors were wired straight to their agenda.",
                "caption": "You feel free picking Door B — yet both doors serve their agenda.",
                "sfx": [("pro_marker_line.mp3", 1.1, 0.7), ("pro_impact_cine.mp3", 2.1, 0.75)],
                "gap": 0.16,
            },
            {
                "id": 7, "mode": "power_flip", "image": f"{p}/dp_11.jpg", "camera": "snap_zoom",
                "kicker": "COUNTER-MOVE #01", "afterLabel": "YOUR CONTROL",
                "counterPhrase": "“Neither works for me — I'll send an update on Friday.”",
                "vo": "How to break it: reject the false menu completely and introduce Option C on your own terms.",
                "caption": "Counter-Move: Reject both fake options and invent Option C.",
                "sfx": [("pro_ui_success.mp3", 0.35, 0.8), ("pro_chime.mp3", 1.5, 0.55)],
                "gap": 0.18,
            },
            {
                "id": 8, "chapter": "Trick #2: Reality Gaslighting", "mode": "trick_card",
                "image": f"{p}/dp_06.jpg", "camera": "snap_zoom", "glitchIn": True,
                "trickNum": "TRICK #02", "trickName": "REALITY GASLIGHTING", "trickTag": "MAKING YOU DOUBT YOUR OWN MEMORY",
                "vo": "Trick number two — Reality Gaslighting.",
                "caption": "Trick #2 — Reality Gaslighting",
                "sfx": [("cinema_subdrop.wav", 0.0, 0.9)],
                "gap": 0.12,
            },
            {
                "id": 9, "mode": "dialogue_drama", "image": f"{p}/dp_06.jpg", "camera": "push_in",
                "leftBubble": "I never said that! You always overreact and imagine things.",
                "rightBubble": "Wait... did I misremember it?",
                "rightDelay": 2.2,
                "vo": "When you catch their lie, they don't panic. They calmly flip the script: I never said that, you are just being too sensitive.",
                "caption": "They don't panic when caught — they calmly make you doubt your memory.",
                "sfx": [("record_scratch.mp3", 0.2, 0.75), ("pro_ui_pop.mp3", 2.2, 0.6)],
                "gap": 0.14,
            },
            {
                "id": 10, "mode": "trio_escalator", "image": f"{p}/dp_07.jpg", "camera": "whip_shake", "glitchIn": True,
                "trioWords": ["CONFUSION", "SELF-DOUBT", "TOTAL CONTROL"],
                "vo": "First comes confusion, then quiet self-doubt — until you start trusting their version of reality more than your own eyes.",
                "caption": "Confusion → Self-Doubt → Total Control.",
                "sfx": [("pro_hit_exciting.mp3", 0.05, 0.7), ("pro_hit_exciting.mp3", 0.7, 0.75), ("pro_impact_cine.mp3", 1.35, 0.9)],
                "gap": 0.16,
            },
            {
                "id": 11, "mode": "power_flip", "image": f"{p}/dp_12.jpg", "camera": "pull_out",
                "kicker": "COUNTER-MOVE #02", "afterLabel": "REALITY LOCKED",
                "counterPhrase": "“Document key promises in writing — gaslighting dies on contact with timestamps.”",
                "vo": "How to break it: stop arguing over feelings. Confirm agreements in text — gaslighting collapses instantly against timestamps.",
                "caption": "Counter-Move: Stop arguing — gaslighting collapses against written proof.",
                "sfx": [("pro_ui_success.mp3", 0.35, 0.8)],
                "gap": 0.18,
            },
            {
                "id": 12, "chapter": "Live 3-Second Manipulation Test", "mode": "interactive_trap",
                "image": f"{p}/dp_03.jpg", "camera": "snap_zoom", "glitchIn": True,
                "kicker": "LIVE 3-SECOND TEST • COMMENT BELOW",
                "question": "“After everything I've done for you, you won't do one small favor?” — Spot the trick:",
                "options": [
                    "Honest Friendship",
                    "Weaponized Guilt-Tripping",
                    "Fair Negotiation",
                ],
                "correctIdx": 1,
                "stampText": "EXPOSED!",
                "revealWord": "answer is b",
                "vo": "Quick three-second test on you: After everything I've done for you, you won't do this one small favor? Three, two, one — answer is B! Classic weaponized guilt-tripping.",
                "caption": "3-Second Live Test: Spot the hidden trap! Did you guess B?",
                "sfx": [],
                "gap": 0.20,
            },
            {
                "id": 13, "chapter": "Trick #3: The 3-Second Silent Stare", "mode": "trick_card",
                "image": f"{p}/dp_08.jpg", "camera": "snap_zoom", "glitchIn": True,
                "trickNum": "TRICK #03", "trickName": "WEAPONIZED SILENCE", "trickTag": "THE 3-SECOND PRESSURE STARE",
                "vo": "Trick number three — the Three-Second Silent Stare.",
                "caption": "Trick #3 — Weaponized Silence (3-Second Stare)",
                "sfx": [("cinema_subdrop.wav", 0.0, 0.9)],
                "gap": 0.14,
            },
            {
                "id": 14, "mode": "silence_timer", "image": f"{p}/dp_08.jpg", "camera": "push_in",
                "timerLabel": "SILENCE PRESSURE",
                "vo": "When someone gives you a shady excuse or subtle insult, don't react — just hold calm, silent eye contact for three full seconds.",
                "caption": "Don't react — hold calm silent eye contact for 3 full seconds.",
                "sfx": [("pro_clock_tick.mp3", 1.2, 0.75), ("pro_clock_tick.mp3", 2.1, 0.75), ("pro_clock_tick.mp3", 3.0, 0.75)],
                "gap": 0.14,
            },
            {
                "id": 15, "mode": "kinetic_noir", "image": f"{p}/dp_09.jpg", "camera": "whip_shake",
                "kicker": "INSTANT REACTION", "headline": "THEY EXPOSE THEMSELVES",
                "vo": "The human brain hates awkward silence so intensely that a liar immediately rushes to fill the gap — over-explaining until the truth slips out.",
                "caption": "Liars hate silence — they rush to over-explain and expose themselves.",
                "sfx": [("pro_hit_exciting.mp3", 0.1, 0.8), ("pro_shimmer.mp3", 2.2, 0.55)],
                "gap": 0.16,
            },
            {
                "id": 16, "chapter": "Trick #4: Hidden Guilt Hook", "mode": "trick_card",
                "image": f"{p}/dp_10.jpg", "camera": "snap_zoom", "glitchIn": True,
                "trickNum": "TRICK #04", "trickName": "THE GUILT HOOK", "trickTag": "WEAPONIZED RECIPROCITY",
                "vo": "Trick number four — the Hidden Guilt Hook.",
                "caption": "Trick #4 — The Hidden Guilt Hook",
                "sfx": [("cinema_subdrop.wav", 0.0, 0.85)],
                "gap": 0.12,
            },
            {
                "id": 17, "mode": "kinetic_noir", "image": f"{p}/dp_10.jpg", "camera": "pan_left",
                "kicker": "THE RECIPROCITY TRAP", "headline": "UNASKED FAVOR ≠ FREE",
                "vo": "Some people hand out unasked favors — not out of kindness, but to quietly plant an invisible emotional invoice they will cash in later.",
                "caption": "Unasked favors often come with a hidden emotional invoice.",
                "sfx": [("pro_air_whoosh.mp3", 0.05, 0.6)],
                "gap": 0.14,
            },
            {
                "id": 18, "mode": "power_flip", "image": f"{p}/dp_13.jpg", "camera": "snap_zoom", "glitchIn": True,
                "kicker": "COUNTER-MOVE #04", "afterLabel": "STRINGS SNAPPED",
                "counterPhrase": "“I appreciate your help — and I still can't say yes to this.”",
                "vo": "How to break it: thank them warmly for the favor, while keeping your boundary completely unnegotiable.",
                "caption": "Counter-Move: Thank them — but never trade away your boundary.",
                "sfx": [("pro_impact_cine.mp3", 0.1, 0.9), ("pro_ui_success.mp3", 0.55, 0.75)],
                "gap": 0.18,
            },
            {
                "id": 19, "chapter": "Trick #5: The Charming Mask", "mode": "trick_card",
                "image": f"{p}/dp_03.jpg", "camera": "snap_zoom", "glitchIn": True,
                "trickNum": "TRICK #05", "trickName": "THE CHARMING MASK", "trickTag": "INSTANT LOVE BOMBING",
                "vo": "And trick number five — the most deceptive of all: Love Bombing.",
                "caption": "Trick #5 — The Charming Mask (Love Bombing)",
                "sfx": [("cinema_subdrop.wav", 0.0, 0.9)],
                "gap": 0.14,
            },
            {
                "id": 20, "mode": "kinetic_noir", "image": f"{p}/dp_03.jpg", "camera": "push_in",
                "kicker": "RULE OF TRUST", "headline": "RUSHED TRUST = RED FLAG",
                "vo": "When someone floods you with extreme praise on day one, they aren't admiring you — they are speeding past your instincts before you notice the mask.",
                "caption": "Extreme praise on Day 1 is a red flag — real trust takes time.",
                "sfx": [("cinema_ping.wav", 0.4, 0.65), ("pro_air_whoosh.mp3", 3.2, 0.5)],
                "gap": 0.16,
            },
            {
                "id": 21, "mode": "kinetic_noir", "image": f"{p}/dp_15.jpg", "camera": "pull_out",
                "kicker": "SUBSCRIBE • DAILY 2D PSYCHOLOGY", "headline": "NOW YOU SEE THE STRINGS",
                "subline": "Comment which trick you've experienced — and subscribe!",
                "vo": "Learn dark psychology not to control others, but so nobody can pull your strings again. Comment which trick hit closest to home — and subscribe for tomorrow's deep breakdown.",
                "caption": "Comment which trick hit closest to home — and subscribe!",
                "sfx": [("cinema_subdrop.wav", 0.05, 0.8), ("pro_chime.mp3", 3.8, 0.6)],
                "gap": 0.0,
            },
        ],
    }


def _mix_thriller_audio(
    work_dir: Path,
    beats_timed: list[dict],
    total_dur: float,
    sfx_events: list[tuple[str, float, float]],
) -> Path:
    narration = work_dir / "narration.wav"
    lines = []
    sil0 = work_dir / "sil_lead.wav"
    _run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", "0.22", str(sil0)])
    lines.append(f"file '{sil0.resolve().as_posix()}'\n")
    for idx, b in enumerate(beats_timed):
        lines.append(f"file '{Path(b['_wav']).resolve().as_posix()}'\n")
        if b.get("gap", 0) > 0:
            sg = work_dir / f"sil_g{idx:02d}.wav"
            _run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", f"{b['gap']:.3f}", str(sg)])
            lines.append(f"file '{sg.resolve().as_posix()}'\n")
    silt = work_dir / "sil_tail.wav"
    _run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", "0.70", str(silt)])
    lines.append(f"file '{silt.resolve().as_posix()}'\n")

    clist = work_dir / "concat.txt"
    clist.write_text("".join(lines), encoding="utf-8")
    _run([
        "ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(clist),
        "-af", "highpass=f=78,equalizer=f=170:t=q:w=1.2:g=2.2,equalizer=f=3200:t=q:w=1.1:g=2.2,acompressor=threshold=-18dB:ratio=2.8:attack=10:release=130:makeup=2,loudnorm=I=-15:TP=-1.5:LRA=9,aresample=48000",
        "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(narration),
    ])

    sfx_bus = work_dir / "sfx_bus.wav"
    valid = []
    for fn, ts, g in sfx_events:
        cand = AUDIO_DIR / fn
        if not cand.exists():
            cand = AUDIO_DIR / "paint_sfx" / fn
        if cand.exists() and 0.0 <= ts < total_dur:
            valid.append((cand, ts, g))
    if valid:
        inputs = ["-f", "lavfi", "-t", f"{total_dur:.3f}", "-i", "anullsrc=r=48000:cl=stereo"]
        fc, labels = [], ["[0:a]"]
        for i, (sf, ts, g) in enumerate(valid, 1):
            inputs += ["-i", str(sf)]
            ms = int(round(ts * 1000))
            fc.append(f"[{i}:a]aformat=sample_rates=48000:channel_layouts=stereo,volume={g:.2f},adelay={ms}|{ms}[s{i}];")
            labels.append(f"[s{i}]")
        fc.append("".join(labels) + f"amix=inputs={len(labels)}:duration=first:normalize=0,alimiter=limit=0.92[out]")
        _run(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", "".join(fc), "-map", "[out]", "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(sfx_bus)])
    else:
        _run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-t", f"{total_dur:.3f}", "-i", "anullsrc=r=48000:cl=stereo", "-c:a", "pcm_s16le", str(sfx_bus)])

    bgm = AUDIO_DIR / "paint_sfx" / "bgm_mystery.mp3"
    tension = AUDIO_DIR / "cinema_tension_bed.wav"
    master = work_dir / "master_audio.m4a"
    fade_st = max(1.0, total_dur - 1.8)

    inputs = ["-i", str(narration), "-i", str(sfx_bus), "-stream_loop", "-1", "-i", str(bgm)]
    has_t = tension.exists()
    if has_t:
        inputs += ["-stream_loop", "-1", "-i", str(tension)]

    graph = (
        "[0:a]aformat=sample_rates=48000:channel_layouts=stereo,asplit=2[v][vk];"
        "[1:a]aformat=sample_rates=48000:channel_layouts=stereo,volume=-4.5dB[sfx];"
        f"[2:a]atrim=0:{total_dur:.3f},asetpts=PTS-STARTPTS,aformat=sample_rates=48000:channel_layouts=stereo,"
        f"equalizer=f=2400:t=q:w=1.2:g=-4.5,afade=t=in:d=0.8,afade=t=out:st={fade_st:.3f}:d=1.7,volume=-11.5dB[m];"
    )
    if has_t:
        graph += (
            f"[3:a]atrim=0:{total_dur:.3f},asetpts=PTS-STARTPTS,aformat=sample_rates=48000:channel_layouts=stereo,"
            f"lowpass=f=220,afade=t=in:d=1.0,afade=t=out:st={fade_st:.3f}:d=1.7,volume=-21.0dB[tb];"
            "[m][tb]amix=inputs=2:duration=first:normalize=0[score];"
            "[score][vk]sidechaincompress=threshold=0.025:ratio=3.6:attack=30:release=480:makeup=1:knee=4[md];"
        )
    else:
        graph += "[m][vk]sidechaincompress=threshold=0.025:ratio=3.6:attack=30:release=480:makeup=1:knee=4[md];"

    premix = graph + "[v][sfx][md]amix=inputs=3:duration=first:normalize=0,alimiter=limit=0.92:level=disabled"
    r1 = _run(["ffmpeg", "-v", "info", "-y", *inputs, "-filter_complex", premix + ",loudnorm=I=-14.0:TP=-1.5:LRA=10:print_format=json", "-f", "null", "-"])
    m = json.loads(re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r1.stderr, re.S).group(0))
    ln = (
        f"loudnorm=I=-14.0:TP=-1.5:LRA=10:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
        f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true"
    )
    _run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", premix + "," + ln + ",aresample=48000", "-c:a", "aac", "-b:a", "224k", str(master)])
    print(f"[darkpsych:audio] {master} ({_dur(master):.2f}s, {m['input_i']} -> -14.0 LUFS)")
    return master


def _render_thumbnail(hero_img: Path, out_jpg: Path, kicker: str, l1: str, l2: str, sub: str, is_hi: bool) -> Path:
    b64 = base64.b64encode(hero_img.read_bytes()).decode("ascii")
    font_main = "'Nirmala UI','Segoe UI',sans-serif" if is_hi else "'Impact','Arial Black','Segoe UI',sans-serif"
    l1_size = "98px" if is_hi else "118px"
    l2_size = "92px" if is_hi else "118px"
    l1_lh = "1.18" if is_hi else "1.0"
    l2_lh = "1.18" if is_hi else "1.02"
    l2_mt = "14px" if is_hi else "8px"
    doc = f"""<!doctype html><html><head><meta charset="utf-8"><style>
      * {{ box-sizing:border-box; margin:0; padding:0; }}
      body {{ width:1280px; height:720px; overflow:hidden; position:relative; background:#06070B; }}
      .bg {{ position:absolute; inset:0; width:100%; height:100%; object-fit:cover; filter:contrast(1.1) saturate(1.12); }}
      .scrim {{
        position:absolute; inset:0;
        background:linear-gradient(90deg, rgba(5,6,10,0.95) 0%, rgba(5,6,10,0.80) 44%, rgba(5,6,10,0.08) 76%, rgba(5,6,10,0.18) 100%);
      }}
      .wrap {{
        position:relative; z-index:2; height:100%;
        display:flex; flex-direction:column; justify-content:center;
        padding:0 64px; max-width:760px;
      }}
      .kicker {{
        display:inline-block; align-self:flex-start;
        background:#E11D48; color:#FFF;
        font-family:'Segoe UI',Arial,sans-serif; font-weight:900;
        font-size:25px; letter-spacing:3px; padding:10px 22px; border-radius:8px;
        margin-bottom:22px; box-shadow:0 0 32px rgba(225,29,72,0.55);
      }}
      .l1 {{
        font-family:{font_main}; font-weight:900; font-size:{l1_size}; line-height:{l1_lh};
        color:#FFFFFF; text-shadow:0 10px 30px rgba(0,0,0,0.95);
      }}
      .l2 {{
        font-family:{font_main}; font-weight:900; font-size:{l2_size}; line-height:{l2_lh};
        color:#F59E0B; margin-top:{l2_mt};
        text-shadow:0 0 36px rgba(245,158,11,0.55), 0 10px 30px rgba(0,0,0,0.95);
      }}
      .sub {{
        margin-top:26px; border-left:6px solid #E11D48; padding-left:18px;
        font-family:'Nirmala UI','Segoe UI',Arial,sans-serif; font-size:27px; font-weight:800;
        color:#E2E8F0; letter-spacing:1.2px; text-shadow:0 4px 16px rgba(0,0,0,0.95);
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
        pg = br.new_page(viewport={"width": 1280, "height": 720})
        pg.set_content(doc)
        pg.screenshot(path=str(out_jpg), type="jpeg", quality=93)
        br.close()
    return out_jpg


def _write_srt(beats_timed: list[dict], out_srt: Path) -> None:
    def _fmt(sec: float) -> str:
        ms = int(round(max(0.0, sec) * 1000))
        return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"
    blocks = [f"{i}\n{_fmt(b['start'])} --> {_fmt(b['end'])}\n{b.get('caption') or b['vo']}" for i, b in enumerate(beats_timed, 1)]
    out_srt.write_text("\n\n".join(blocks) + "\n", encoding="utf-8")


def produce_language(lang: str) -> Path:
    spec = build_script(lang)
    out_dir = OUT_BASE / spec["folder"]
    work = out_dir / "audio_work"
    work.mkdir(parents=True, exist_ok=True)

    for i in range(1, 17):
        fp = PUB_DIR / f"dp_{i:02d}.jpg"
        if not fp.exists():
            raise FileNotFoundError(f"Missing 2D dark-psych artwork: {fp}")

    cursor = 0.22
    beats_timed, sfx_events, chapters = [], [], []
    for b in spec["beats"]:
        wav = work / f"beat_{b['id']:02d}.wav"
        d = _synth_beat(b["vo"], wav, voice=spec["voice"], rate=spec["rate"])
        t0, t1 = round(cursor, 3), round(cursor + d, 3)

        if b.get("chapter"):
            mm, ss = int(t0) // 60, int(t0) % 60
            chapters.append(f"{mm:02d}:{ss:02d} {b['chapter']}")

        bt = {k: v for k, v in b.items() if k not in ("sfx", "chapter", "revealWord")}
        bt["start"] = t0
        bt["end"] = round(t1 + b.get("gap", 0.0), 3)
        bt["_wav"] = str(wav)

        if b["mode"] == "interactive_trap" and b.get("revealWord"):
            pos = b["vo"].lower().find(b["revealWord"].lower())
            rev_off = round(d * (pos / max(1, len(b["vo"]))), 2) if pos > 0 else round(d * 0.62, 2)
            bt["revealOffset"] = rev_off
            sfx_events.extend([
                ("pro_clock_tick.mp3", t0 + max(0.5, rev_off - 2.6), 0.72),
                ("pro_clock_tick.mp3", t0 + max(0.8, rev_off - 1.7), 0.72),
                ("pro_clock_tick.mp3", t0 + max(1.1, rev_off - 0.8), 0.72),
                ("record_scratch.mp3", t0 + max(0.2, rev_off - 0.15), 0.82),
                ("pro_impact_cine.mp3", t0 + rev_off, 0.95),
            ])
        for sf, off, g in b.get("sfx", []):
            sfx_events.append((sf, t0 + off, g))

        beats_timed.append(bt)
        cursor = t1 + b.get("gap", 0.0)

    total_dur = round(cursor + 0.70, 2)
    beats_timed[-1]["end"] = total_dur

    master = _mix_thriller_audio(work, beats_timed, total_dur, sfx_events)
    audio_pub_name = f"master_{lang}.m4a"
    shutil.copy2(master, PUB_DIR / audio_pub_name)

    clean_beats = [{k: v for k, v in bt.items() if k != "_wav"} for bt in beats_timed]
    props = {
        "title": spec["title"],
        "lang": lang,
        "duration": total_dur,
        "audioFile": f"dark_psych_2d/{audio_pub_name}",
        "beats": clean_beats,
    }
    props_path = out_dir / "props.json"
    props_path.write_text(json.dumps(props, indent=2, ensure_ascii=False), encoding="utf-8")

    raw_mp4 = out_dir / "video_raw.mp4"
    _run(
        [
            "npx.cmd", "remotion", "render", "DarkPsych2D", str(raw_mp4),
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
        PUB_DIR / "dp_16.jpg", out_dir / "thumbnail.jpg",
        spec["thumb_kicker"], spec["thumb_line1"], spec["thumb_line2"], spec["thumb_sub"],
        is_hi=(lang == "hi"),
    )

    qa_dir = out_dir / "qa_stills"
    qa_dir.mkdir(exist_ok=True)
    for b in [beats_timed[0], beats_timed[3], beats_timed[4], beats_timed[5], beats_timed[9], beats_timed[11], beats_timed[13], beats_timed[17]]:
        ts = b["start"] + (b["end"] - b["start"]) * (0.76 if b["mode"] in ("interactive_trap", "dialogue_drama") else 0.58)
        _run(["ffmpeg", "-y", "-v", "error", "-ss", f"{ts:.2f}", "-i", str(final_mp4), "-frames:v", "1", str(qa_dir / f"b{b['id']:02d}_{b['mode']}.jpg")])

    desc = "\n".join([
        spec["title"],
        "",
        "Chapters:",
        *chapters,
        "",
        spec["pinned_comment"],
        "",
        " ".join(f"#{t.replace(' ', '')}" for t in spec["tags"][:6]),
    ])
    meta = {
        "lang": lang,
        "title": spec["title"],
        "description": desc,
        "tags": spec["tags"],
        "category_id": "27",
        "pinned_comment": spec["pinned_comment"],
        "duration_sec": round(_dur(final_mp4), 2),
        "beat_count": len(beats_timed),
        "chapters": chapters,
        "video": str(final_mp4),
        "thumbnail": str(thumb),
        "created_at": dt.datetime.now(dt.timezone.utc).isoformat(),
    }
    (out_dir / "meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[DARK-PSYCH-2D:{lang.upper()} DONE] {final_mp4} ({meta['duration_sec']}s, {final_mp4.stat().st_size/1e6:.1f} MB) + thumb -> {thumb}")
    return out_dir


if __name__ == "__main__":
    langs = sys.argv[1:] or ["hi", "en"]
    for lg in langs:
        produce_language(lg)

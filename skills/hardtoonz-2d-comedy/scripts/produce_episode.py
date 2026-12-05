#!/usr/bin/env python3
"""Desi 2D Toonz Studio V2 — Cohesive 3-Act Multi-Voice 2D Comedy Episode Producer & QA Verifier.

Upgraded V2 Production Pipeline:
  - Cohesive 24-Beat 3-Act Chronological Storytelling (~72-85s complete story arc:
      Act 1 Home Setup -> Act 2 Colony Van Puncture & Samosa Trap -> Act 3 Classroom Twist & Home Payoff)
  - 6 Distinct Multi-Character Hindi/Hinglish Studio Voices:
      * Gemini 2.5 Native Studio TTS per character (with RPM-safe pacing + strict slice-duration verification)
      * Character-consistent high-energy sculpted Hindi profiles (+26%..+32% HardToonz comedy tempo)
  - Unified-Silhouette Skeletal 2D Characters + 3/4-Perspective Indian Sets (`desi_toonz_engine.py` V2)
  - 9 Procedural cartoon SFX stems + 118-BPM comedy pizzicato BGM + `bgm_cut` drops + NaN-free musical ending tail
  - Native 4K UHD (`3840x2160` 16:9 + `2160x3840` 9:16 Cliffhanger Short) + FFprobe/EBUR128 QA
"""
from __future__ import annotations

import argparse
import asyncio
import base64
import json
import math
import os
import re
import subprocess
import sys
import time
import wave
from pathlib import Path
from typing import Any

import numpy as np
import requests
from PIL import Image, ImageDraw, ImageFont

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import desi_toonz_engine as engine  # noqa: E402

SAMPLE_RATE = 48000


def _load_harmis_env() -> None:
    env_file = Path(r"C:\GAMES\project harmis\.env")
    if env_file.exists():
        try:
            from dotenv import load_dotenv

            load_dotenv(env_file, override=False)
        except Exception:
            for line in env_file.read_text(encoding="utf-8", errors="ignore").splitlines():
                s = line.strip()
                if s and not s.startswith("#") and "=" in s:
                    k, v = s.split("=", 1)
                    os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


# ---------------------------------------------------------------------------
# 1. MULTI-CHARACTER STUDIO VOICE PROFILES (6 DISTINCT INDIAN COMEDY VOICES)
# ---------------------------------------------------------------------------
VOICE_PROFILES: dict[str, dict[str, Any]] = {
    "bantu": {
        "gemini_voice": "Puck",
        "persona": "energetic, witty 17-year-old Indian teen comedy storyteller speaking fast, punchy conversational Hindi (HardToonz / RG Bucket List comic timing)",
        "voice": "hi-IN-MadhurNeural",
        "rate": "+28%",
        "pitch": "+5Hz",
        "pitch_mult": 1.04,
        "eq": "equalizer=f=2800:t=q:w=1.4:g=2.5,highpass=f=100",
    },
    "papa": {
        "gemini_voice": "Fenrir",
        "persona": "booming, sarcastic, exasperated middle-class Indian father speaking fast native Hindi with authoritative comic anger",
        "voice": "hi-IN-MadhurNeural",
        "rate": "+22%",
        "pitch": "-12Hz",
        "pitch_mult": 0.88,
        "eq": "equalizer=f=185:t=q:w=1.2:g=4.5,equalizer=f=1100:t=q:w=1.6:g=2.0,highpass=f=75",
    },
    "mummy": {
        "gemini_voice": "Aoede",
        "persona": "sharp, rapid-fire, dramatic Indian mother scolding in authentic expressive native Hindi",
        "voice": "hi-IN-SwaraNeural",
        "rate": "+26%",
        "pitch": "+7Hz",
        "pitch_mult": 1.03,
        "eq": "equalizer=f=2400:t=q:w=1.5:g=2.5,highpass=f=120",
    },
    "chintu": {
        "gemini_voice": "Zephyr",
        "persona": "hyper, cheeky, food-obsessed Indian backbencher best friend speaking fast mischievous native Hindi",
        "voice": "hi-IN-MadhurNeural",
        "rate": "+32%",
        "pitch": "+15Hz",
        "pitch_mult": 1.14,
        "eq": "equalizer=f=3200:t=q:w=1.5:g=3.0,highpass=f=140",
    },
    "shukla_sir": {
        "gemini_voice": "Charon",
        "persona": "strict, stern, suspicious Indian school teacher speaking crisp authoritative native Hindi",
        "voice": "hi-IN-MadhurNeural",
        "rate": "+20%",
        "pitch": "-8Hz",
        "pitch_mult": 0.92,
        "eq": "equalizer=f=1450:t=q:w=2.0:g=5.0,highpass=f=110",
    },
    "bhaiya_ji": {
        "gemini_voice": "Orus",
        "persona": "gruff, street-smart North Indian school-van driver Bhaiya Ji speaking funny rustic native Hindi",
        "voice": "hi-IN-MadhurNeural",
        "rate": "+25%",
        "pitch": "-10Hz",
        "pitch_mult": 0.89,
        "eq": "equalizer=f=175:t=q:w=1.3:g=4.5,equalizer=f=2100:t=q:w=1.6:g=2.5,highpass=f=85",
    },
}


# ---------------------------------------------------------------------------
# 2. FLAGSHIP 24-BEAT 3-ACT COHESIVE EPISODE (`school_van_chaos`)
#    100% Cause-and-Effect Chronological Story (Zero random scene jumps!):
#      Act 1 (Beats 0-5): 7 AM Bedroom Fan-Off Attack -> Living Room Papa + Mummy's Lauki Tiffin Setup
#      Act 2 (Beats 6-14): Colony Van Rush -> Tire Puncture -> Sharma Samosa Temptation -> Van Leaves Them!
#      Act 3 (Beats 15-23): Classroom Lie -> Chintu's Samosa Chutney Slip -> Bag Raid -> Evening Boiled Lauki Payoff!
# ---------------------------------------------------------------------------
def build_demo_school_van_chaos() -> dict[str, Any]:
    return {
        "title": "Subah 7 Baje Wali School Van & Samosa Kaand!! | Desi 2D Comedy",
        "short_hook_header": "7 AM SCHOOL VAN KAAND!!",
        "short_max_beats": 14,
        "thumbnail": {
            "title_lines": ["SCHOOL VAN", "CHHOOT GAYI!", "20 Rs SAMOSA", "PADA MEHENGA!"],
            "hero_char": "bantu",
            "villain_left": "mummy",
            "villain_right": "shukla_sir",
            "bg": "street_van",
        },
        "beats": [
            # ==================== ACT 1: PROPER STARTING (7:00 AM HOME RUSH) ====================
            {
                "speaker": "bantu",
                "listener": "mummy",
                "bg": "bedroom_morning",
                "fan_on": False,
                "shot": "punch_closeup",
                "expr": "shock",
                "pose": "panic",
                "shake": True,
                "flash": True,
                "sfx": "slap",
                "tts": "सुबह ठीक सात बजे हमारे घर अलार्म नहीं बजता, सीधा मम्मी पंखा बंद करती हैं!",
                "subtitle": "Subah 7 baje hamare ghar alarm nahi bajta, seedha Mummy pankha band karti hain!",
            },
            {
                "speaker": "mummy",
                "listener": "bantu",
                "bg": "bedroom_morning",
                "fan_on": False,
                "shot": "two_shot",
                "speaker_side": "right",
                "expr": "angry",
                "listener_expr": "shock",
                "pose": "hips",
                "listener_pose": "panic",
                "listener_stance": "sit",
                "sfx": "whoosh",
                "tts": "उठ जा कुंभकरण! सात बज के दस मिनट हो गए, नीचे स्कूल वैन हॉर्न बजा रही है!",
                "subtitle": "Uth ja Kumbhkaran! 7:10 ho gaye, neeche school van horn baja rahi hai!",
            },
            {
                "speaker": "bantu",
                "listener": "mummy",
                "bg": "bedroom_morning",
                "shot": "psychedelic_panic",
                "expr": "shock",
                "pose": "panic",
                "shake": True,
                "sfx": "boing",
                "tts": "हैं?! सात दस?! वैन छूटी तो पापा स्कूटी पे ताने सुनाते हुए स्कूल छोड़ेंगे!",
                "subtitle": "7:10?! Van chhooti toh Papa scooty pe taane sunate hue school chhodenge!",
            },
            {
                "speaker": "papa",
                "listener": "bantu",
                "bg": "living_room",
                "tod": "morning",
                "shot": "ots_reverse",
                "expr": "angry",
                "pose": "hold",
                "stance": "sit",
                "prop_hand": "newspaper",
                "sfx": "pop",
                "tts": "ओए मिल्खा सिंह! रात भर रील देखेगा तो सुबह आँख कैसे खुलेगी?! जल्दी भाग!",
                "subtitle": "Oye Milkha Singh! Raat bhar reel dekhega toh subah aankh kaise khulegi?!",
            },
            {
                "speaker": "mummy",
                "listener": "bantu",
                "bg": "living_room",
                "tod": "morning",
                "shot": "two_shot",
                "speaker_side": "left",
                "expr": "angry",
                "listener_expr": "deadpan",
                "pose": "hold",
                "prop_hand": "tiffin",
                "listener_pose": "shrug",
                "sfx": "pop",
                "tts": "ये पकड़ टिफ़िन! आज हरी लौकी रखी है — छुट्टी में डिब्बा पूरा साफ़ मिलना चाहिए!",
                "subtitle": "Ye pakad tiffin! Aaj hari lauki hai — chhutti mein dabba saaf milna chahiye!",
            },
            {
                "speaker": "bantu",
                "listener": "mummy",
                "bg": "living_room",
                "tod": "morning",
                "shot": "host_cutin",
                "expr": "deadpan",
                "listener_expr": "angry",
                "pose": "hold",
                "prop_hand": "tiffin",
                "listener_pose": "hips",
                "sfx": "scratch",
                "bgm_cut": True,
                "tts": "पॉलीथिन वाली लौकी... जिसका तेल चौथे पीरियड तक मैथ्स की कॉपी को समोसा बना देता है!",
                "subtitle": "Polythene wali lauki... jiska tel Maths copy ko samosa bana deta hai!",
            },

            # ==================== ACT 2: CONNECTED ESCALATION (VAN PUNCTURE & SAMOSA TRAP!) ====================
            {
                "speaker": "bhaiya_ji",
                "listener": "bantu",
                "bg": "street_van",
                "van_moving": False,
                "flat_tire": False,
                "shot": "wide_room",
                "cast": ["bantu", "chintu", "bhaiya_ji"],
                "expr": "angry",
                "listener_expr": "shock",
                "pose": "point",
                "listener_pose": "shrug",
                "sfx": "horn",
                "sfx_text": "PEE-POO!!",
                "tts": "जल्दी कूद के बैठ बंटू! छह सीट में सत्रह बच्चे सेट हैं, तू अठारहवाँ है!",
                "subtitle": "Jaldi baith Bantu! 6 seat mein 17 bacche set hain, tu 18wa hai!",
            },
            {
                "speaker": "chintu",
                "listener": "bantu",
                "bg": "street_van",
                "van_moving": True,
                "flat_tire": False,
                "shot": "two_shot",
                "speaker_side": "right",
                "expr": "shock",
                "listener_expr": "deadpan",
                "pose": "panic",
                "listener_pose": "idle",
                "sfx": "boing",
                "tts": "भाई भैया जी ने मुझे सीएनजी सिलेंडर पे बिठाया है, हर गड्ढे पे रॉकेट बन रहा हूँ!",
                "subtitle": "Bhaiya Ji ne mujhe CNG cylinder pe bithaya hai — har gaddhe pe rocket ban raha hoon!",
            },
            {
                "speaker": "bhaiya_ji",
                "listener": "chintu",
                "bg": "street_van",
                "van_moving": True,
                "flat_tire": False,
                "shot": "extreme_macro_face",
                "expr": "smug",
                "sfx": "scratch",
                "bgm_cut": True,
                "tts": "ओए चश्मिश! तेरे पापा सौ रुपये कम देते हैं, सीएनजी सिलेंडर ही तेरा वीआईपी सोफ़ा है!",
                "subtitle": "Tere Papa 100 rupaye kam dete hain — CNG cylinder hi tera VIP sofa hai!",
            },
            {
                "speaker": "bantu",
                "listener": "chintu",
                "bg": "street_van",
                "flat_tire": True,
                "shot": "punch_closeup",
                "expr": "shock",
                "pose": "panic",
                "shake": True,
                "speedlines": True,
                "flash": True,
                "sfx": "boom",
                "sfx_text": "PHUSSS—BOOM!!",
                "tts": "तभी स्कूल से दो किलोमीटर पहले ज़ोर का धमाका हुआ — वैन का अगला टायर सीधा पंचर!",
                "subtitle": "Tabhi school se 2 km pehle dhamaka hua — van ka agla tire seedha PUNCTURE!",
            },
            {
                "speaker": "bhaiya_ji",
                "listener": "bantu",
                "bg": "street_van",
                "flat_tire": True,
                "shot": "wide_room",
                "cast": ["bantu", "chintu", "bhaiya_ji"],
                "expr": "angry",
                "listener_expr": "normal",
                "pose": "point",
                "sfx": "slap",
                "tts": "अरे यार स्टेपनी बदलने में पंद्रह मिनट लगेंगे! खबरदार जो कोई वैन से नीचे उतरा!",
                "subtitle": "Stepney badalne mein 15 minute lagenge! Khabardar jo koi neeche utra!",
            },
            {
                "speaker": "chintu",
                "listener": "bantu",
                "bg": "street_van",
                "flat_tire": True,
                "shot": "two_shot",
                "speaker_side": "right",
                "expr": "smug",
                "listener_expr": "shock",
                "pose": "point",
                "listener_pose": "think",
                "sfx": "ding",
                "tts": "ओए बंटू सूँघ! ठीक सामने शर्मा हलवाई के गरम समोसे छन रहे हैं... चुपके से चलें?!",
                "subtitle": "Oye Bantu! Saamne Sharma Halwai ke garam samose chhan rahe hain... chalein?!",
            },
            {
                "speaker": "bantu",
                "listener": "chintu",
                "bg": "street_van",
                "flat_tire": True,
                "shot": "split_diagonal",
                "expr": "happy",
                "pose": "hold",
                "prop_hand": "samosa",
                "listener_prop": "samosa",
                "sfx": "whoosh",
                "tts": "मेरे शरीफ़ दिल ने दो सेकंड मना किया... और तीसरे सेकंड हम समोसे में चटनी डलवा रहे थे!",
                "subtitle": "Mere dil ne 2 second mana kiya... aur teesre second hum chutney dalwa रहे the!",
            },
            {
                "speaker": "chintu",
                "listener": "bantu",
                "bg": "street_van",
                "van_gone": True,
                "shot": "punch_closeup",
                "expr": "shock",
                "pose": "hold",
                "prop_hand": "samosa",
                "shake": True,
                "speedlines": True,
                "flash": True,
                "sfx": "horn",
                "bgm_cut": True,
                "tts": "अबे बंटू पीछे देख!! भैया जी ने हवा भरवा ली — हमारी वैन हमें छोड़ के भाग गई!!",
                "subtitle": "Abey Bantu peeche dekh!! Hamari school van humein chhod ke BHAAG GAYI!!",
            },
            {
                "speaker": "bantu",
                "listener": "chintu",
                "bg": "street_van",
                "van_gone": True,
                "chase_motion": True,
                "shot": "wide_room",
                "cast": ["bantu", "chintu"],
                "expr": "shock",
                "listener_expr": "shock",
                "pose": "run",
                "stance": "run",
                "listener_pose": "run",
                "listener_stance": "run",
                "shake": True,
                "sfx": "whoosh",
                "tts": "रुक जाओ भैया जी!! अठारह में से दो बच्चे कम हैं, एक बार गिनती तो कर लो!!",
                "subtitle": "Ruk jao Bhaiya Ji!! 18 mein se 2 bacche kam hain, ginti toh kar lo!!",
            },

            # ==================== ACT 3: CLIMAX & PROPER ENDING (CLASSROOM -> EVENING LAUKI PAYOFF!) ====================
            {
                "speaker": "shukla_sir",
                "listener": "bantu",
                "bg": "classroom",
                "desks_fg": False,
                "shot": "wide_room",
                "cast": ["bantu", "chintu", "shukla_sir"],
                "expr": "angry",
                "listener_expr": "shock",
                "pose": "hold",
                "prop_hand": "ruler",
                "listener_pose": "panic",
                "sfx": "slap",
                "tts": "रुको दोनों! आठ बज के तीस मिनट! दो किलोमीटर दौड़ के अब क्लास में घुस रहे हो?!",
                "subtitle": "Ruko dono! 8:30 baje! Ab haanfte hue class mein ghus rahe ho?!",
            },
            {
                "speaker": "bantu",
                "listener": "shukla_sir",
                "bg": "classroom",
                "desks_fg": True,
                "shot": "two_shot",
                "speaker_side": "left",
                "expr": "deadpan",
                "listener_expr": "angry",
                "pose": "think",
                "stance": "sit",
                "listener_pose": "hold",
                "listener_prop": "ruler",
                "sfx": "pop",
                "tts": "सर वैन पंचर हो गई थी! हम दोनों ही पीछे से धक्का मार के वैन स्कूल लाए हैं!",
                "subtitle": "Sir van puncture thi! Hum dono hi dhakka maar ke van school laaye hain!",
            },
            {
                "speaker": "shukla_sir",
                "listener": "chintu",
                "bg": "classroom",
                "desks_fg": True,
                "shot": "ots_reverse",
                "expr": "smug",
                "pose": "hold",
                "prop_hand": "ruler",
                "sfx": "pop",
                "tts": "अच्छा? दोनों ने पूरी वैन को धक्का मारा? सच बोल रहे हो चिंटू?",
                "subtitle": "Accha? Dono ne poori van ko dhakka maara? Sach bol rahe ho Chintu?",
            },
            {
                "speaker": "chintu",
                "listener": "shukla_sir",
                "bg": "classroom",
                "desks_fg": True,
                "shot": "two_shot",
                "speaker_side": "left",
                "expr": "happy",
                "listener_expr": "shock",
                "pose": "shrug",
                "stance": "sit",
                "sfx": "ding",
                "bgm_cut": True,
                "tts": "हाँ सर बिल्कुल! बस शर्मा हलवाई के समोसे में हरी चटनी थोड़ी तीखी थी... अरे उप्स!",
                "subtitle": "Haan Sir! Bas Sharma Halwai ke samose mein hari chutney teekhi thi... OOPS!",
            },
            {
                "speaker": "bantu",
                "listener": "chintu",
                "bg": "classroom",
                "shot": "extreme_macro_face",
                "expr": "shock",
                "veins": True,
                "sweat": True,
                "shake": True,
                "sfx": "scratch",
                "bgm_cut": True,
                "tts": "उस पल समझ आ गया भाई — साँप पाल लेना, पर भूखे दोस्त पे कभी भरोसा मत करना!",
                "subtitle": "Saamp paal lena bhai, par bhookhe dost pe kabhi bharosa mat karna!",
            },
            {
                "speaker": "shukla_sir",
                "listener": "bantu",
                "bg": "classroom",
                "shot": "insert_prop_gag",
                "expr": "angry",
                "sfx": "boom",
                "prop": {
                    "headline": "SHUKLA SIR BAG RAID REPORT",
                    "big_value": "SAMOSA + LAUKI LEAK!",
                    "lines": [
                        "EVIDENCE 1 = HARI CHUTNEY KA DONA",
                        "EVIDENCE 2 = MATHS COPY MEIN LAUKI OIL",
                        "ACTION = PAPA KO SEEDHA PHONE CALL!",
                    ],
                    "stamp": "CAUGHT 100%!!",
                },
                "tts": "धक्का मार रहे थे?! बैग में समोसे का दोना और लौकी का तेल बह रहा है — पापा को फ़ोन लगाओ!",
                "subtitle": "Bag mein samose ka dona aur lauki ka tel beh raha hai — Papa ko phone lagao!",
            },
            {
                "speaker": "papa",
                "listener": "bantu",
                "bg": "living_room",
                "tod": "evening",
                "table_prop": "lauki_feast",
                "shot": "wide_room",
                "cast": ["mummy", "bantu", "papa"],
                "expr": "angry",
                "listener_expr": "deadpan",
                "pose": "point",
                "listener_pose": "hold",
                "listener_prop": "lauki_bowl",
                "sfx": "slap",
                "tts": "वाह लाट साहब! सुबह समोसा पार्टी की थी ना? अब पूरे हफ़्ते तीनों टाइम उबली लौकी खाएगा!",
                "subtitle": "Subah samosa party ki thi na? Ab poore hafte teeno time UBLI LAUKI khayega!",
            },
            {
                "speaker": "mummy",
                "listener": "bantu",
                "bg": "living_room",
                "tod": "evening",
                "table_prop": "lauki_feast",
                "shot": "two_shot",
                "speaker_side": "left",
                "expr": "smug",
                "listener_expr": "shock",
                "pose": "hips",
                "listener_pose": "panic",
                "sfx": "boing",
                "bgm_cut": True,
                "tts": "और कल सुबह साढ़े छह बजे मैं पंखा नहीं, सीधा कमरे की एमसीबी गिरा दूँगी!",
                "subtitle": "Aur kal subah 6:30 baje pankha nahi, seedha kamre ki MCB gira doongi!",
            },
            {
                "speaker": "bantu",
                "listener": "papa",
                "bg": "living_room",
                "tod": "evening",
                "table_prop": "lauki_feast",
                "shot": "host_cutin",
                "expr": "deadpan",
                "listener_expr": "angry",
                "pose": "hold",
                "prop_hand": "lauki_bowl",
                "sfx": "pop",
                "outro_hold": 1.6,
                "tts": "बीस रुपये के समोसे ने पूरी ज़िंदगी लौकी बना दी! तुम्हारे दोस्त ने भी फ़ंसाया है तो कमेंट में समोसा लिखो और सब्सक्राइब ठोको!",
                "subtitle": "20 rupaye ke samose ne zindagi lauki bana di! Comment mein SAMOSA likho & SUBSCRIBE thoko!",
            },
        ],
    }


def build_demo_bijli_bill() -> dict[str, Any]:
    return build_demo_school_van_chaos()


# ---------------------------------------------------------------------------
# 3. COHESIVE 3-ACT LLM SCRIPT GENERATOR (`--topic "..."`)
# ---------------------------------------------------------------------------
def generate_script_from_topic(topic: str) -> dict[str, Any]:
    _load_harmis_env()
    if r"C:\GAMES\project harmis" not in sys.path:
        sys.path.insert(0, r"C:\GAMES\project harmis")

    prompt = f"""Write a cohesive, chronological 20-beat 3-Act Indian 2D comedy storytime episode JSON in @Hardtoonz22 style (100% original IP) about: "{topic}".
CRITICAL STORY STRUCTURE:
  - Act 1 (Beats 0-5): Immediate relatable morning/home setup + clear problem & object planted.
  - Act 2 (Beats 6-13): Chronological cause-and-effect escalation ("Therefore" / "But" — NEVER jump randomly!).
  - Act 3 (Beats 14-19): Climax confrontation where Act 1 & Act 2 collide + funny ironic consequence back home + natural ending CTA.
Keep every `tts` line 10-14 crisp Devanagari Hindi words so every beat runs 2.2s-3.6s!
Return STRICT valid JSON with keys: title, short_hook_header, short_max_beats (12), thumbnail, beats."""

    from harmis.llm_router import chat_json  # type: ignore

    raw_parsed = chat_json(prompt, temperature=0.75)
    data = raw_parsed[0] if isinstance(raw_parsed, list) and raw_parsed else raw_parsed
    if not isinstance(data, dict) or not isinstance(data.get("beats"), list) or len(data["beats"]) < 8:
        raise ValueError("Generated episode JSON has too few beats")
    return data


# ---------------------------------------------------------------------------
# 4. STUDIO MULTI-CHARACTER HINDI TTS (SAFE LEAD/TRAIL TRIM + STRICT DURATION GUARD)
# ---------------------------------------------------------------------------
def _split_multi_line_wav(wav_path: Path, lines: list[str], out_paths: list[Path]) -> bool:
    """Split a studio multi-line WAV cleanly WITHOUT `stop_periods=-1` eating soft syllables, verifying every beat's duration!"""
    clip = read_wav_mono_float(wav_path)
    total_s = len(clip) / float(SAMPLE_RATE)
    k = len(lines)
    # ONLY trim outer leading/trailing silence at -46dB (never cut soft vowels mid-sentence!)
    safe_af = (
        "silenceremove=start_periods=1:start_duration=0.015:start_threshold=-46dB,"
        "areverse,silenceremove=start_periods=1:start_duration=0.015:start_threshold=-46dB,areverse,"
        "atempo=1.12,acompressor=threshold=-18dB:ratio=3.2:attack=8:release=90:makeup=2,alimiter=limit=0.92"
    )
    if k == 1:
        exp_s = max(1.4, len(re.sub(r"\s+", "", lines[0])) / 15.5)
        if total_s < exp_s * 0.55 or total_s > exp_s * 2.4:
            return False
        subprocess.run(
            [
                "ffmpeg", "-y", "-v", "error", "-i", str(wav_path),
                "-af", safe_af,
                "-ac", "1", "-ar", str(SAMPLE_RATE), "-c:a", "pcm_s16le", str(out_paths[0]),
            ],
            check=True,
        )
        return out_paths[0].exists() and out_paths[0].stat().st_size > 2400

    hop = SAMPLE_RATE // 100
    n_frames = len(clip) // hop
    if n_frames < k * 140:
        return False
    framed = clip[: n_frames * hop].reshape(n_frames, hop)
    rms_10ms = np.sqrt(np.mean(framed * framed, axis=1))
    ker = np.ones(11, dtype=np.float32) / 11.0
    sm = np.convolve(rms_10ms, ker, mode="same")

    is_sil = sm < 0.009
    runs: list[tuple[float, float]] = []
    i = 12
    while i < n_frames - 12:
        if is_sil[i]:
            j = i
            while j < n_frames - 12 and is_sil[j]:
                j += 1
            dur_r = (j - i) * 0.01
            if dur_r >= 0.30:
                runs.append((((i + j) * 0.5) * 0.01, dur_r))
            i = j
        else:
            i += 1

    # Require at least k-1 clear >=300ms silence pauses so lines NEVER bleed into each other!
    if len(runs) < k - 1:
        return False

    wts = [max(10.0, float(len(re.sub(r"\s+", "", ln))) + 8.0) for ln in lines]
    tw = sum(wts)
    cuts = [0.0]
    acc = 0.0
    for idx in range(k - 1):
        acc += wts[idx]
        est_s = total_s * (acc / tw)
        lo_s = max(cuts[-1] + 1.25, est_s - 2.2)
        hi_s = min(total_s - 1.25, est_s + 2.2)
        cands = [r for r in runs if lo_s <= r[0] <= hi_s]
        if not cands:
            return False
        best = max(cands, key=lambda r: r[1] - 0.14 * abs(r[0] - est_s))
        cuts.append(round(best[0], 3))
    cuts.append(round(total_s, 3))

    for idx in range(k):
        s0, s1 = cuts[idx], cuts[idx + 1]
        exp_s = max(1.4, len(re.sub(r"\s+", "", lines[idx])) / 15.5)
        if (s1 - s0) < max(1.35, exp_s * 0.55) or (s1 - s0) > exp_s * 2.5:
            return False
        subprocess.run(
            [
                "ffmpeg", "-y", "-v", "error", "-i", str(wav_path),
                "-af", f"atrim={s0:.3f}:{s1:.3f},asetpts=PTS-STARTPTS,{safe_af}",
                "-ac", "1", "-ar", str(SAMPLE_RATE), "-c:a", "pcm_s16le", str(out_paths[idx]),
            ],
            check=True,
        )
        # Verify post-trim duration >= 1.30s!
        d_post = len(read_wav_mono_float(out_paths[idx])) / float(SAMPLE_RATE)
        if d_post < 1.30:
            return False
    return True


def _try_gemini_character_batch(
    sp: str,
    batch_tag: str,
    beat_indices: list[int],
    lines: list[str],
    tts_dir: Path,
) -> dict[int, Path] | None:
    key = os.getenv("GEMINI_API_KEY", "").strip()
    if not key:
        return None
    prof = VOICE_PROFILES.get(sp, VOICE_PROFILES["bantu"])
    voice_name = str(prof.get("gemini_voice", "Puck"))
    persona = str(prof.get("persona", "expressive Indian comedy voice actor"))

    joined = "\n\n[PAUSE 1.5 SECONDS]\n\n".join(ln.strip() for ln in lines)
    prompt = (
        f"Perform the following Hindi comedy animation lines in character as: {persona}.\n"
        "Authentic native Indian accent, fast YouTube animation comedy energy, expressive pitch, ZERO robotic tone.\n"
        "CRITICAL: At every '[PAUSE 1.5 SECONDS]' marker, remain completely silent for 1.5 seconds (do NOT say the word pause), "
        "then perform the next line clearly:\n\n"
        f"{joined}"
    )

    for model in ("gemini-2.5-flash-preview-tts", "gemini-2.5-pro-preview-tts"):
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
        body = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "responseModalities": ["AUDIO"],
                "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice_name}}},
            },
        }
        try:
            r = requests.post(url, json=body, timeout=(8, 95))
            if not r.ok:
                continue
            part = r.json()["candidates"][0]["content"]["parts"][0]["inlineData"]
            pcm = base64.b64decode(part["data"])
            raw_char_wav = tts_dir / f"gemini_raw_{sp}_{batch_tag}.wav"
            with wave.open(str(raw_char_wav), "wb") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(24000)
                wf.writeframes(pcm)
            out_paths = [tts_dir / f"beat_{b_idx:03d}_{sp}.wav" for b_idx in beat_indices]
            if _split_multi_line_wav(raw_char_wav, lines, out_paths):
                print(f"      [tts] Gemini ({model}) '{voice_name}' -> '{sp}' [{batch_tag}] ({len(lines)} beats)")
                return dict(zip(beat_indices, out_paths))
        except Exception as exc:
            print(f"      [tts] Gemini ({sp}/{model}) note: {str(exc)[:70]}")
    return None


async def _synth_edge_tts_one(text: str, voice: str, rate: str, pitch: str, mp3_path: Path) -> None:
    import edge_tts

    comm = edge_tts.Communicate(text=text, voice=voice, rate=rate, pitch=pitch)
    await comm.save(str(mp3_path))


async def synth_all_voices(beats: list[dict[str, Any]], work_dir: Path, tts_mode: str = "auto") -> list[Path]:
    _load_harmis_env()
    tts_dir = work_dir / "tts"
    tts_dir.mkdir(parents=True, exist_ok=True)

    resolved: dict[int, Path] = {}

    if tts_mode in ("auto", "gemini") and os.getenv("GEMINI_API_KEY"):
        by_speaker: dict[str, list[tuple[int, str]]] = {}
        for idx, beat in enumerate(beats):
            sp = str(beat.get("speaker", "bantu"))
            spoken = str(beat.get("tts") or beat.get("subtitle") or "अरे सुनो!").strip()
            by_speaker.setdefault(sp, []).append((idx, spoken))

        call_num = 0
        for sp, items in by_speaker.items():
            sp_ok = True
            sp_results: dict[int, Path] = {}
            for chunk_i in range(0, len(items), 5):
                chunk = items[chunk_i : chunk_i + 5]
                if call_num > 0:
                    time.sleep(2.5)
                call_num += 1
                got = _try_gemini_character_batch(
                    sp=sp,
                    batch_tag=f"c{chunk_i // 5}",
                    beat_indices=[it[0] for it in chunk],
                    lines=[it[1] for it in chunk],
                    tts_dir=tts_dir,
                )
                if not got:
                    sp_ok = False
                    break
                sp_results.update(got)
            if sp_ok:
                resolved.update(sp_results)

    # High-energy sculpted Hindi character profiles for any remaining speakers (100% consistent per character!)
    missing = [(i, b) for i, b in enumerate(beats) if i not in resolved]
    if missing:
        sem = asyncio.Semaphore(4)

        async def _worker(idx: int, beat: dict[str, Any]) -> tuple[int, Path]:
            sp = str(beat.get("speaker", "bantu"))
            prof = VOICE_PROFILES.get(sp, VOICE_PROFILES["bantu"])
            spoken = str(beat.get("tts") or beat.get("subtitle") or "अरे सुनो!").strip()
            mp3_out = tts_dir / f"beat_{idx:03d}_{sp}.mp3"
            async with sem:
                for attempt in range(3):
                    try:
                        await _synth_edge_tts_one(spoken, prof["voice"], prof["rate"], prof["pitch"], mp3_out)
                        if mp3_out.exists() and mp3_out.stat().st_size > 800:
                            break
                    except Exception:
                        if attempt == 2:
                            raise
                        await asyncio.sleep(0.8 * (attempt + 1))
            return idx, mp3_out

        mp3_pairs = await asyncio.gather(*[_worker(i, b) for i, b in missing])
        for idx, mp3_p in mp3_pairs:
            beat = beats[idx]
            sp = str(beat.get("speaker", "bantu"))
            prof = VOICE_PROFILES.get(sp, VOICE_PROFILES["bantu"])
            pm = float(prof.get("pitch_mult", 1.0))
            eq = str(prof.get("eq", "highpass=f=90"))
            wav_out = tts_dir / f"beat_{idx:03d}_{sp}.wav"

            filters: list[str] = [f"aresample={SAMPLE_RATE}"]
            if abs(pm - 1.0) > 0.005:
                inv_tempo = 1.0 / pm
                filters.append(f"asetrate={int(SAMPLE_RATE * pm)}")
                filters.append(f"aresample={SAMPLE_RATE}")
                filters.append(f"atempo={inv_tempo:.5f}")
            filters.append(eq)
            filters.append(
                "silenceremove=start_periods=1:start_duration=0.01:start_threshold=-45dB:"
                "stop_periods=-1:stop_duration=0.14:stop_threshold=-44dB:stop_silence=0.04,"
                "areverse,silenceremove=start_periods=1:start_duration=0.01:start_threshold=-45dB,areverse"
            )
            filters.append("atempo=1.18,acompressor=threshold=-18dB:ratio=3.2:attack=8:release=90:makeup=2,alimiter=limit=0.92")

            subprocess.run(
                [
                    "ffmpeg", "-y", "-v", "error", "-i", str(mp3_p),
                    "-af", ",".join(filters),
                    "-ac", "1", "-ar", str(SAMPLE_RATE), "-c:a", "pcm_s16le", str(wav_out),
                ],
                check=True,
            )
            resolved[idx] = wav_out

    return [resolved[i] for i in range(len(beats))]


def read_wav_mono_float(path: Path) -> np.ndarray:
    with wave.open(str(path), "rb") as wf:
        frames = wf.readframes(wf.getnframes())
        data = np.frombuffer(frames, dtype=np.int16).astype(np.float32) / 32768.0
        if wf.getnchannels() == 2:
            data = data.reshape(-1, 2).mean(axis=1)
    return data


def write_wav_stereo_float(path: Path, stereo: np.ndarray, sr: int = SAMPLE_RATE) -> None:
    safe = np.nan_to_num(stereo, nan=0.0, posinf=0.0, neginf=0.0)
    clipped = np.clip(safe, -0.99, 0.99)
    pcm = (clipped * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


# ---------------------------------------------------------------------------
# 5. PROCEDURAL CARTOON SFX (9 STEMS) + 118-BPM COMEDY BGM
# ---------------------------------------------------------------------------
def synth_sfx(kind: str, sr: int = SAMPLE_RATE) -> np.ndarray:
    if not kind or kind == "none":
        return np.zeros(1, dtype=np.float32)

    rng = np.random.default_rng(abs(hash(kind)) % 100000)

    if kind == "thunder":
        dur = 0.82
        n = int(sr * dur)
        t = np.linspace(0, dur, n, endpoint=False, dtype=np.float32)
        crack = rng.standard_normal(n).astype(np.float32) * np.exp(-t * 26.0)
        rumble_raw = rng.standard_normal(n).astype(np.float32)
        k = np.hanning(181).astype(np.float32); k /= k.sum()
        rumble = np.convolve(rumble_raw, k, mode="same") * 3.2
        sub = 0.55 * np.sin(2.0 * np.pi * (44.0 + 28.0 * np.exp(-t * 4.5)) * t)
        env = np.minimum(1.0, t / 0.004) * np.exp(-t * 2.7)
        return (0.76 * np.tanh(1.6 * (0.55 * crack + rumble + sub)) * env).astype(np.float32)

    if kind == "horn":
        dur = 0.46
        n = int(sr * dur)
        t = np.linspace(0, dur, n, endpoint=False, dtype=np.float32)
        f1 = np.where(t < 0.21, 466.16, 587.33)
        f2 = f1 * 1.2599
        ph1 = 2.0 * np.pi * np.cumsum(f1) / sr
        ph2 = 2.0 * np.pi * np.cumsum(f2) / sr
        raw = 0.48 * np.sin(ph1) + 0.36 * np.sin(ph2) + 0.22 * np.sin(2.0 * ph1) + 0.16 * np.sin(3.0 * ph1)
        gate = np.where((t > 0.19) & (t < 0.225), 0.12, 1.0).astype(np.float32)
        env = np.minimum(1.0, t / 0.008) * np.exp(-np.maximum(0.0, t - 0.30) * 14.0) * gate
        return (0.68 * np.tanh(1.5 * raw) * env).astype(np.float32)

    if kind == "pop":
        dur = 0.11
        t = np.linspace(0, dur, int(sr * dur), endpoint=False, dtype=np.float32)
        freq = 180.0 + 680.0 * (t / dur) ** 0.7
        phase = 2.0 * np.pi * np.cumsum(freq) / sr
        env = np.exp(-t * 28.0) * np.minimum(1.0, t / 0.006)
        return (0.65 * np.sin(phase) * env).astype(np.float32)

    if kind == "whoosh":
        dur = 0.24
        n = int(sr * dur)
        t = np.linspace(0, dur, n, endpoint=False, dtype=np.float32)
        noise = rng.standard_normal(n).astype(np.float32)
        k = np.hanning(31).astype(np.float32); k /= k.sum()
        filt = np.convolve(noise, k, mode="same")
        tone = 0.25 * np.sin(2.0 * np.pi * np.cumsum(260.0 + 900.0 * np.sin(np.pi * t / dur)) / sr)
        env = np.sin(np.pi * t / dur) ** 1.6
        return (0.55 * (filt * 1.4 + tone) * env).astype(np.float32)

    if kind == "boom":
        dur = 0.58
        t = np.linspace(0, dur, int(sr * dur), endpoint=False, dtype=np.float32)
        freq = 36.0 + 95.0 * np.exp(-t * 14.0)
        phase = 2.0 * np.pi * np.cumsum(freq) / sr
        sub = np.tanh(2.4 * np.sin(phase))
        punch = 0.45 * rng.standard_normal(len(t)).astype(np.float32) * np.exp(-t * 48.0)
        env = np.exp(-t * 4.8) * np.minimum(1.0, t / 0.004)
        return (0.72 * (sub + punch) * env).astype(np.float32)

    if kind == "boing":
        dur = 0.38
        t = np.linspace(0, dur, int(sr * dur), endpoint=False, dtype=np.float32)
        freq = 160.0 + 260.0 * (t / dur) + 55.0 * np.sin(2.0 * np.pi * 19.0 * t)
        phase = 2.0 * np.pi * np.cumsum(freq) / sr
        env = np.exp(-t * 5.5) * np.minimum(1.0, t / 0.008)
        sig = 0.55 * np.sin(2.0 * np.pi * phase) + 0.22 * np.sin(4.0 * np.pi * phase) if False else (0.55 * np.sin(phase) + 0.22 * np.sin(2.0 * phase))
        return (sig * env).astype(np.float32)

    if kind == "slap":
        dur = 0.16
        n = int(sr * dur)
        t = np.linspace(0, dur, n, endpoint=False, dtype=np.float32)
        crack = rng.standard_normal(n).astype(np.float32) * np.exp(-t * 36.0)
        thump = np.sin(2.0 * np.pi * 190.0 * t) * np.exp(-t * 24.0)
        return (0.75 * np.tanh(1.8 * (crack + 0.6 * thump))).astype(np.float32)

    if kind == "ding":
        dur = 0.50
        t = np.linspace(0, dur, int(sr * dur), endpoint=False, dtype=np.float32)
        sig = (
            0.55 * np.sin(2.0 * np.pi * 1318.5 * t) * np.exp(-t * 6.5)
            + 0.28 * np.sin(2.0 * np.pi * 2637.0 * t) * np.exp(-t * 10.0)
            + 0.14 * np.sin(2.0 * np.pi * 3955.5 * t) * np.exp(-t * 15.0)
        )
        return (sig * np.minimum(1.0, t / 0.003)).astype(np.float32)

    if kind == "scratch":
        dur = 0.28
        n = int(sr * dur)
        t = np.linspace(0, dur, n, endpoint=False, dtype=np.float32)
        freq = 1600.0 * np.exp(-t * 9.0) + 420.0 * np.sin(2.0 * np.pi * 16.0 * t)
        phase = 2.0 * np.pi * np.cumsum(np.maximum(80.0, freq)) / sr
        grit = 0.28 * rng.standard_normal(n).astype(np.float32)
        env = np.minimum(1.0, t / 0.01) * np.exp(-t * 4.5)
        return (0.58 * (np.tanh(1.5 * np.sin(phase)) + grit) * env).astype(np.float32)

    return np.zeros(1, dtype=np.float32)


def synth_comedy_bgm(total_sec: float, sr: int = SAMPLE_RATE) -> np.ndarray:
    n_total = int(math.ceil(total_sec * sr))
    out = np.zeros(n_total, dtype=np.float32)
    bpm = 118.0
    step_sec = 60.0 / bpm / 2.0
    step_samples = int(step_sec * sr)

    bass_notes = [130.81, 0, 155.56, 164.81, 196.00, 0, 155.56, 130.81,
                  146.83, 0, 174.61, 196.00, 196.00, 0, 146.83, 123.47]
    pluck_notes = [0, 523.25, 0, 622.25, 0, 587.33, 523.25, 0,
                   0, 587.33, 0, 698.46, 0, 622.25, 587.33, 493.88]

    rng = np.random.default_rng(2026)
    n_steps = int(math.ceil(n_total / step_samples))

    for s in range(n_steps):
        pos = s * step_samples
        if pos >= n_total:
            break
        m = s % 16

        bf = bass_notes[m]
        if bf > 0:
            ln = min(int(0.22 * sr), n_total - pos)
            t = np.linspace(0, ln / sr, ln, endpoint=False, dtype=np.float32)
            env = np.exp(-t * 11.5) * np.minimum(1.0, t / 0.005)
            tone = 0.55 * np.sin(2.0 * np.pi * bf * t) + 0.25 * np.sin(4.0 * np.pi * bf * t)
            out[pos : pos + ln] += 0.34 * tone * env

        pf = pluck_notes[m]
        if pf > 0:
            ln = min(int(0.14 * sr), n_total - pos)
            t = np.linspace(0, ln / sr, ln, endpoint=False, dtype=np.float32)
            env = np.exp(-t * 19.0) * np.minimum(1.0, t / 0.003)
            tone = 0.65 * np.sin(2.0 * np.pi * pf * t) + 0.20 * np.sin(6.0 * np.pi * pf * t)
            out[pos : pos + ln] += 0.20 * tone * env

        if m in (2, 6, 10, 14):
            ln = min(int(0.045 * sr), n_total - pos)
            t = np.linspace(0, ln / sr, ln, endpoint=False, dtype=np.float32)
            tick = (0.5 * np.sin(2.0 * np.pi * 880.0 * t) + 0.35 * rng.standard_normal(ln)) * np.exp(-t * 65.0)
            out[pos : pos + ln] += 0.14 * tick.astype(np.float32)

    return out


# ---------------------------------------------------------------------------
# 6. MASTER TIMELINE BUILDER (NAN-SAFE MUSICAL ENDING RESOLVE!)
# ---------------------------------------------------------------------------
def assemble_audio_and_timeline(
    beats: list[dict[str, Any]],
    wav_paths: list[Path],
    fps: int,
    work_dir: Path,
) -> tuple[list[dict[str, Any]], Path, float]:
    timeline: list[dict[str, Any]] = []
    cursor_sec = 0.05

    voice_clips: list[np.ndarray] = []
    for idx, (beat, wp) in enumerate(zip(beats, wav_paths)):
        clip = read_wav_mono_float(wp)
        dur = max(0.85, len(clip) / SAMPLE_RATE)
        extra_tail = float(beat.get("outro_hold", 0.0)) if idx == len(beats) - 1 else 0.0
        gap = (0.10 if beat.get("bgm_cut") else 0.05) + extra_tail
        start_s = cursor_sec
        end_s = start_s + dur + gap
        voice_clips.append(clip)

        n_frames = max(1, int(round((end_s - start_s) * fps)))
        spf = int(round(SAMPLE_RATE / fps))
        rms_arr: list[float] = []
        for f in range(n_frames):
            s0 = f * spf
            s1 = min(len(clip), s0 + spf)
            if s0 >= len(clip):
                rms_arr.append(0.0)
            else:
                seg = clip[s0:s1]
                rms = float(np.sqrt(np.mean(seg * seg))) if len(seg) else 0.0
                rms_arr.append(rms)

        timeline.append(
            {
                "idx": idx,
                "beat": beat,
                "start": start_s,
                "end": end_s,
                "dur": end_s - start_s,
                "n_frames": n_frames,
                "rms": rms_arr,
                "voice_samples": len(clip),
            }
        )
        cursor_sec = end_s

    total_sec = cursor_sec + 0.12
    n_total = int(math.ceil(total_sec * SAMPLE_RATE))

    voice_bus = np.zeros(n_total, dtype=np.float32)
    sfx_bus = np.zeros(n_total, dtype=np.float32)
    bgm_env = np.ones(n_total, dtype=np.float32) * 0.14

    for entry, clip in zip(timeline, voice_clips):
        b = entry["beat"]
        p0 = int(round(entry["start"] * SAMPLE_RATE))
        p1 = min(n_total, p0 + len(clip))
        voice_bus[p0:p1] += clip[: p1 - p0]

        if b.get("bgm_cut"):
            e1 = min(n_total, p1 + int(0.05 * SAMPLE_RATE))
            bgm_env[p0:e1] = 0.0

        if b.get("outro_hold"):
            swell_0 = p1
            swell_1 = n_total
            if swell_1 > swell_0 + 200:
                ln_sw = swell_1 - swell_0
                s_vals = np.ones(ln_sw, dtype=np.float32)
                fade_n = min(int(0.28 * SAMPLE_RATE), ln_sw)
                s_vals[-fade_n:] = np.linspace(1.0, 0.25, fade_n, dtype=np.float32)
                bgm_env[swell_0:swell_1] = 0.58 * s_vals

        sfx_name = str(b.get("sfx") or "none").lower()
        if sfx_name != "none":
            sfx_wave = synth_sfx(sfx_name, SAMPLE_RATE)
            sp0 = max(0, p0 - int(0.02 * SAMPLE_RATE))
            sp1 = min(n_total, sp0 + len(sfx_wave))
            sfx_bus[sp0:sp1] += sfx_wave[: sp1 - sp0] * 0.60

    smooth_k = np.ones(int(0.018 * SAMPLE_RATE), dtype=np.float32)
    smooth_k /= smooth_k.sum()
    bgm_env = np.convolve(bgm_env, smooth_k, mode="same")

    bgm_bus = synth_comedy_bgm(total_sec, SAMPLE_RATE) * bgm_env

    left = voice_bus * 0.92 + sfx_bus * 0.85 + bgm_bus * 0.95
    right = voice_bus * 0.92 + sfx_bus * 0.78 + bgm_bus * 1.05
    stereo = np.stack([left, right], axis=1)

    raw_mix = work_dir / "master_raw.wav"
    master_wav = work_dir / "master_audio.wav"
    write_wav_stereo_float(raw_mix, stereo, SAMPLE_RATE)

    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error", "-i", str(raw_mix),
            "-af", "loudnorm=I=-14.4:TP=-2.1:LRA=5.0",
            "-ar", str(SAMPLE_RATE), "-ac", "2", "-c:a", "pcm_s16le", str(master_wav),
        ],
        check=True,
    )
    return timeline, master_wav, total_sec


# ---------------------------------------------------------------------------
# 7. STREAM SKIA FRAMES DIRECTLY INTO FFMPEG (1080p OR 4K UHD) + CONTACT SHEET
# ---------------------------------------------------------------------------
def build_contact_sheet(samples: list[tuple[str, np.ndarray]], out_jpg: Path) -> None:
    n = len(samples)
    cols = 4
    rows = max(4, int(math.ceil(n / cols)))
    tw, th = 480, 270
    sheet = Image.new("RGB", (cols * tw, rows * th), (16, 16, 22))
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", 18)
    except Exception:
        font = ImageFont.load_default()

    for idx, (label, rgb) in enumerate(samples[: cols * rows]):
        r, c = divmod(idx, cols)
        tile = Image.fromarray(rgb).resize((tw, th), Image.Resampling.LANCZOS)
        sheet.paste(tile, (c * tw, r * th))
        draw.rectangle([c * tw + 6, r * th + 6, c * tw + 355, r * th + 34], fill=(12, 12, 18))
        draw.text((c * tw + 12, r * th + 10), label[:39], fill=(254, 240, 138), font=font)

    out_jpg.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(str(out_jpg), quality=92)


def render_episode_video(
    timeline: list[dict[str, Any]],
    master_wav: Path,
    out_mp4: Path,
    qa_sheet_jpg: Path,
    fps: int = 24,
    W: int = 1920,
    H: int = 1080,
    uhd_4k: bool = False,
) -> int:
    total_frames = sum(item["n_frames"] for item in timeline)
    sample_map: dict[int, str] = {}
    cur_f = 0
    for entry in timeline:
        mid_f = cur_f + entry["n_frames"] // 2
        t_sec = mid_f / float(fps)
        b = entry["beat"]
        sample_map[mid_f] = f"B{entry['idx']:02d} {t_sec:4.1f}s | {b.get('bg','')} ({b.get('speaker','')})"
        cur_f += entry["n_frames"]

    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps),
        "-i", "pipe:0",
        "-i", str(master_wav),
    ]
    if uhd_4k:
        cmd += ["-vf", "scale=3840:2160:flags=lanczos,unsharp=3:3:0.55:3:3:0.0"]
    cmd += [
        "-c:v", "libx264",
        "-preset", "fast" if uhd_4k else "medium",
        "-crf", "18" if uhd_4k else "19",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k",
        "-shortest", "-movflags", "+faststart",
        str(out_mp4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None

    samples: list[tuple[str, np.ndarray]] = []
    g_frame = 0
    try:
        for entry in timeline:
            beat = entry["beat"]
            n_f = entry["n_frames"]
            dur = entry["dur"]
            rms_arr = entry["rms"]
            for lf in range(n_f):
                local_t = lf / float(fps)
                rms_val = rms_arr[lf] if lf < len(rms_arr) else 0.0
                rgb = engine.render_frame_rgb(
                    beat=beat,
                    frame_idx=g_frame,
                    local_t=local_t,
                    dur=dur,
                    rms_val=rms_val,
                    W=W,
                    H=H,
                )
                proc.stdin.write(rgb.tobytes())
                if g_frame in sample_map:
                    samples.append((sample_map[g_frame], rgb))
                g_frame += 1
    finally:
        proc.stdin.close()
        ret = proc.wait()
        if ret != 0:
            raise RuntimeError(f"FFmpeg video encode failed with exit code {ret}")

    build_contact_sheet(samples, qa_sheet_jpg)
    return total_frames


# ---------------------------------------------------------------------------
# 8. EXPORT VERTICAL 9:16 VIRAL CLIFFHANGER HOOK SHORT (4K UHD)
# ---------------------------------------------------------------------------
def export_vertical_short(
    src_mp4: Path,
    out_short: Path,
    hook_dur_sec: float,
    hook_header: str,
    work_dir: Path,
    uhd_4k: bool = False,
) -> None:
    import skia

    W, H = (2160, 3840) if uhd_4k else (1080, 1920)
    sc = 2 if uhd_4k else 1
    surf = skia.Surface(W, H)
    c2 = surf.getCanvas()
    c2.drawRect(skia.Rect.MakeXYWH(0, 0, W, H), engine.fill_paint(engine.rgba(20, 22, 38)))
    cx, cy = W / 2.0, H / 2.0
    for i in range(18):
        a0 = math.radians(i * 20)
        a1 = a0 + math.radians(10)
        p = skia.Path()
        p.moveTo(cx, cy)
        p.lineTo(cx + math.cos(a0) * 1400 * sc, cy + math.sin(a0) * 1400 * sc)
        p.lineTo(cx + math.cos(a1) * 1400 * sc, cy + math.sin(a1) * 1400 * sc)
        p.close()
        c2.drawPath(p, engine.fill_paint(engine.rgba(32, 36, 64)))

    c2.drawRRect(
        skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(48 * sc, 220 * sc, W - 96 * sc, 178 * sc), 26 * sc, 26 * sc),
        engine.fill_paint(engine.rgba(220, 38, 38)),
    )
    c2.drawRRect(
        skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(48 * sc, 220 * sc, W - 96 * sc, 178 * sc), 26 * sc, 26 * sc),
        engine.stroke_paint(engine.INK, 8.0 * sc),
    )
    engine.draw_outlined_text(
        c2, hook_header.upper()[:28], W / 2, 336 * sc, 68 * sc, engine.rgba(254, 240, 138), engine.INK, 12.0 * sc, align="center"
    )
    c2.drawRect(skia.Rect.MakeXYWH(0, 514 * sc, W, 796 * sc), engine.fill_paint(engine.rgba(254, 240, 138)))
    c2.drawRect(skia.Rect.MakeXYWH(0, 522 * sc, W, 780 * sc), engine.fill_paint(engine.INK))
    engine.draw_outlined_text(
        c2, "FULL STORY ON CHANNEL!!", W / 2, 1415 * sc, 56 * sc, engine.rgba(254, 240, 138), engine.INK, 10.0 * sc, align="center"
    )
    engine.draw_outlined_text(
        c2, "COMMENT 'SAMOSA'  |  SUBSCRIBE", W / 2, 1495 * sc, 36 * sc, engine.WHITE, engine.INK, 7.0 * sc, align="center"
    )
    bg_png = work_dir / "short_frame_bg.png"
    surf.makeImageSnapshot().save(str(bg_png), skia.kPNG)

    if uhd_4k:
        filt = "[1:v]crop=3040:2160:400:0,scale=2160:1536:flags=lanczos[fg];[0:v][fg]overlay=0:1056:shortest=1[v]"
    else:
        filt = "[1:v]crop=1520:1080:200:0,scale=1080:768:flags=lanczos[fg];[0:v][fg]overlay=0:528:shortest=1[v]"

    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error",
            "-loop", "1", "-i", str(bg_png),
            "-t", f"{hook_dur_sec:.2f}", "-i", str(src_mp4),
            "-filter_complex", filt,
            "-map", "[v]", "-map", "1:a",
            "-c:v", "libx264", "-preset", "fast" if uhd_4k else "medium",
            "-crf", "18" if uhd_4k else "19", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
            str(out_short),
        ],
        check=True,
    )


# ---------------------------------------------------------------------------
# 9. MEASURED FFPROBE + EBUR128 QA VERIFIER
# ---------------------------------------------------------------------------
def measure_video_qa(mp4_path: Path, timeline: list[dict[str, Any]], uhd_4k: bool = False) -> dict[str, Any]:
    probe = json.loads(
        subprocess.check_output(
            [
                "ffprobe", "-v", "error",
                "-show_entries", "format=duration,size,bit_rate:stream=codec_type,codec_name,width,height,pix_fmt,r_frame_rate,sample_rate,channels",
                "-of", "json", str(mp4_path),
            ],
            text=True,
        )
    )
    v_stream = next((s for s in probe.get("streams", []) if s.get("codec_type") == "video"), {})
    a_stream = next((s for s in probe.get("streams", []) if s.get("codec_type") == "audio"), {})
    fmt = probe.get("format", {})

    ebur = subprocess.run(
        ["ffmpeg", "-nostats", "-i", str(mp4_path), "-filter_complex", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True, text=True, check=False,
    )
    stderr = ebur.stderr
    m_i = re.findall(r"I:\s*(-?\d+\.\d+)\s*LUFS", stderr)
    m_lra = re.findall(r"LRA:\s*(-?\d+\.\d+)\s*LU", stderr)
    m_tp = re.findall(r"Peak:\s*(-?\d+\.\d+)\s*dBFS", stderr)
    lufs = float(m_i[-1]) if m_i else None
    lra = float(m_lra[-1]) if m_lra else None
    true_peak = float(m_tp[-1]) if m_tp else None

    durs = [item["dur"] for item in timeline]
    avg_beat = round(sum(durs) / max(1, len(durs)), 2)
    max_beat = round(max(durs), 2) if durs else 0.0
    min_beat = round(min(durs), 2) if durs else 0.0
    unique_shots = sorted({str(item["beat"].get("shot", "two_shot")) for item in timeline})
    unique_chars = sorted({str(item["beat"].get("speaker", "bantu")) for item in timeline})
    sfx_count = sum(1 for item in timeline if str(item["beat"].get("sfx") or "none").lower() != "none")
    bgm_cuts = sum(1 for item in timeline if item["beat"].get("bgm_cut"))

    exp_w, exp_h = (3840, 2160) if uhd_4k else (1920, 1080)
    checks = {
        "resolution_valid": v_stream.get("width") == exp_w and v_stream.get("height") == exp_h,
        "pix_fmt_yuv420p": v_stream.get("pix_fmt") == "yuv420p",
        "audio_lufs_in_range": lufs is not None and (-16.2 <= lufs <= -13.0),
        "true_peak_safe": true_peak is not None and (true_peak <= -1.0),
        "multi_character_cast": len(unique_chars) >= 4,
        "cohesive_3act_length": len(timeline) >= 18 and float(fmt.get("duration", 0.0)) >= 55.0,
        "no_truncated_beats": min_beat >= 1.35,
        "shot_variety_ge_6": len(unique_shots) >= 6,
        "fast_cut_cadence": avg_beat <= 4.6,
    }

    return {
        "file": str(mp4_path),
        "passed": all(checks.values()),
        "checks": checks,
        "video": {
            "codec": v_stream.get("codec_name"),
            "width": v_stream.get("width"),
            "height": v_stream.get("height"),
            "pix_fmt": v_stream.get("pix_fmt"),
            "fps": v_stream.get("r_frame_rate"),
            "duration_sec": round(float(fmt.get("duration", 0.0)), 2),
            "size_mb": round(int(fmt.get("size", 0)) / (1024 * 1024), 2),
        },
        "audio": {
            "codec": a_stream.get("codec_name"),
            "sample_rate": a_stream.get("sample_rate"),
            "channels": a_stream.get("channels"),
            "integrated_lufs": lufs,
            "lra_lu": lra,
            "true_peak_dbtp": true_peak,
        },
        "comedy_craft": {
            "total_beats": len(timeline),
            "avg_beat_sec": avg_beat,
            "min_beat_sec": min_beat,
            "max_beat_sec": max_beat,
            "unique_speakers": unique_chars,
            "unique_shots": unique_shots,
            "sfx_hits": sfx_count,
            "bgm_cut_punchlines": bgm_cuts,
        },
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Desi 2D Toonz Studio V2 — Cohesive 3-Act 2D Comedy Producer")
    ap.add_argument("--demo", choices=["school_van_chaos", "bijli_bill"], help="Render flagship 24-beat 3-act episode")
    ap.add_argument("--script", type=Path, help="Path to custom episode JSON script")
    ap.add_argument("--topic", type=str, help="Auto-write a cohesive 3-act Hinglish episode script via LLM")
    ap.add_argument("--out", type=Path, required=True, help="Output directory")
    ap.add_argument("--fps", type=int, default=24, help="Frame rate (default: 24)")
    ap.add_argument("--tts", choices=["auto", "gemini", "edge"], default="auto", help="Multi-character TTS backend")
    ap.add_argument("--4k", dest="uhd_4k", action="store_true", help="Export 3840x2160 4K UHD 16:9 + 2160x3840 4K 9:16 Short")
    ap.add_argument("--audio-only", action="store_true", help="Synthesize & verify master audio + per-beat durations before rendering video")
    ap.add_argument("--no-short", action="store_true", help="Skip exporting 9:16 vertical hook Short")
    args = ap.parse_args()

    t0 = time.time()
    out_dir = args.out.resolve()
    work_dir = out_dir / "_work"
    out_dir.mkdir(parents=True, exist_ok=True)
    work_dir.mkdir(parents=True, exist_ok=True)

    if args.script:
        ep = json.loads(args.script.read_text(encoding="utf-8"))
    elif args.topic:
        print(f"[1/6] Generating 3-act Hinglish comedy script for topic: {args.topic}")
        ep = generate_script_from_topic(args.topic)
    else:
        ep = build_demo_school_van_chaos()

    ep_json_path = out_dir / "episode.json"
    ep_json_path.write_text(json.dumps(ep, ensure_ascii=False, indent=2), encoding="utf-8")

    beats: list[dict[str, Any]] = ep["beats"]
    print(f"[1/6] Loaded 3-Act episode '{ep.get('title')}' ({len(beats)} connected beats)")

    print("[2/6] Synthesizing 6-character Hindi studio voices...")
    wav_paths = asyncio.run(synth_all_voices(beats, work_dir, tts_mode=args.tts))

    print("[3/6] Mixing audio master (voices + 9 comic SFX + ducked BGM + smooth ending resolve)...")
    timeline, master_wav, total_sec = assemble_audio_and_timeline(beats, wav_paths, args.fps, work_dir)
    durs = [round(it["dur"], 2) for it in timeline]
    print(f"      Master audio ready: {total_sec:.2f}s across {len(timeline)} beats | min={min(durs)}s avg={round(sum(durs)/len(durs),2)}s max={max(durs)}s")
    if args.audio_only:
        for it in timeline:
            print(f"      B{it['idx']:02d} ({it['beat']['speaker']:10s}): {it['dur']:.2f}s | {it['beat']['tts'][:48]}")
        return 0

    out_mp4 = out_dir / "episode_16x9.mp4"
    qa_sheet = out_dir / "qa_sheet.jpg"
    res_lbl = "3840x2160 4K UHD" if args.uhd_4k else "1920x1080"
    print(f"[4/6] Rendering {res_lbl} @ {args.fps}fps Skia V2 unified-rig animation -> {out_mp4.name} ...")
    n_frames = render_episode_video(timeline, master_wav, out_mp4, qa_sheet, fps=args.fps, uhd_4k=args.uhd_4k)
    print(f"      Rendered {n_frames} frames + full 24-beat storyboard sheet {qa_sheet.name}")

    th = ep.get("thumbnail") or {}
    thumb_jpg = out_dir / "thumbnail.jpg"
    engine.render_comic_thumbnail(
        out_path=thumb_jpg,
        title_lines=th.get("title_lines") or ["SCHOOL VAN", "SAMOSA", "KAAND!!"],
        hero_char=th.get("hero_char", "bantu"),
        villain_left=th.get("villain_left", "mummy"),
        villain_right=th.get("villain_right", "shukla_sir"),
        bg=th.get("bg", "street_van"),
    )
    print(f"[5/6] Rendered clean non-overlapping 1280x720 thumbnail -> {thumb_jpg.name}")

    out_short = out_dir / "short_9x16.mp4"
    if not args.no_short:
        max_b = min(len(timeline), int(ep.get("short_max_beats", 14)))
        hook_dur = min(48.0, timeline[max_b - 1]["end"])
        export_vertical_short(
            src_mp4=out_mp4,
            out_short=out_short,
            hook_dur_sec=hook_dur,
            hook_header=str(ep.get("short_hook_header") or "7 AM SCHOOL VAN KAAND!!"),
            work_dir=work_dir,
            uhd_4k=args.uhd_4k,
        )
        short_lbl = "2160x3840 4K" if args.uhd_4k else "1080x1920"
        print(f"      Exported cliffhanger {short_lbl} Short ({hook_dur:.1f}s) -> {out_short.name}")

    print("[6/6] Running FFprobe + EBUR128 loudness QA...")
    qa = measure_video_qa(out_mp4, timeline, uhd_4k=args.uhd_4k)
    qa["elapsed_sec"] = round(time.time() - t0, 1)
    qa["artifacts"] = {
        "episode_16x9": str(out_mp4),
        "short_9x16": str(out_short) if out_short.exists() else None,
        "thumbnail": str(thumb_jpg),
        "qa_sheet": str(qa_sheet),
        "script": str(ep_json_path),
    }
    qa_path = out_dir / "qa_report.json"
    qa_path.write_text(json.dumps(qa, indent=2), encoding="utf-8")

    print(json.dumps(qa, indent=2))
    return 0 if qa["passed"] else 2


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Desi 2D Toonz Studio — End-to-End Multi-Voice 2D Comedy Episode Producer & QA Verifier.

Generates broadcast-ready @Hardtoonz22-grade 2D Indian comedy episodes (100% original IP):
  - 6 Distinct Multi-Character Hindi/Hinglish Studio Voices:
      * Gemini 2.5 Flash Native Studio TTS per character (Puck, Fenrir, Aoede, Zephyr, Charon, Orus)
      * Automatic character-consistent fallback to formant-sculpted neural Hindi (edge-tts + FFmpeg EQ/pitch)
  - Real 24fps audio-RMS lip-sync envelopes synced to every syllable (6 mouth visemes)
  - 9 Procedural copyright-free cartoon SFX (thunder, horn, pop, whoosh, boom, boing, slap, ding, scratch)
  - Playful 118 BPM pizzicato/marimba comedy BGM ducked under dialogue + hard `bgm_cut` dead-silence punchlines
  - Direct Skia C++ -> FFmpeg H.264 yuv420p streaming renderer (`3840x2160` 4K UHD / `1920x1080` 16:9 + `2160x3840` 4K 9:16 Short)
  - High-CTR `1280x720` comic thumbnail + 4x4 visual QA contact sheet (`qa_sheet.jpg`)
  - Real FFprobe + FFmpeg `ebur128` loudness/true-peak verification (`qa_report.json`)

Usage:
  python produce_episode.py --demo school_van_chaos --4k --out "D:\\Harmis-Autonomous-OS\\Drive_Vault\\HardToonz_2D_Channel\\ep01_school_van_chaos"
  python produce_episode.py --demo bijli_bill --out "D:\\Harmis-Autonomous-OS\\DesiToonz_Studio\\ep01_bijli_bill"
  python produce_episode.py --topic "Indian Exam Result Day" --4k --out out_dir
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

# Ensure sibling desi_toonz_engine imports cleanly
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
# 1. MULTI-CHARACTER VOICE PROFILES (6 UNMISTAKABLE INDIAN CARTOON VOICES)
# ---------------------------------------------------------------------------
VOICE_PROFILES: dict[str, dict[str, Any]] = {
    "bantu": {
        "gemini_voice": "Puck",
        "persona": "energetic, witty 17-year-old Indian teen comedy narrator speaking fast, sarcastic native Hindi/Hinglish (HardToonz / RG Bucket List comic timing)",
        "voice": "hi-IN-MadhurNeural",
        "rate": "+13%",
        "pitch": "+4Hz",
        "pitch_mult": 1.03,
        "eq": "equalizer=f=2800:t=q:w=1.4:g=2.5,highpass=f=100",
    },
    "papa": {
        "gemini_voice": "Fenrir",
        "persona": "booming, dramatic, exasperated middle-class Indian father speaking native Hindi with authoritative comic anger and punchy timing",
        "voice": "hi-IN-MadhurNeural",
        "rate": "+5%",
        "pitch": "-12Hz",
        "pitch_mult": 0.88,
        "eq": "equalizer=f=185:t=q:w=1.2:g=4.5,equalizer=f=1100:t=q:w=1.6:g=2.0,highpass=f=75",
    },
    "mummy": {
        "gemini_voice": "Aoede",
        "persona": "sharp, rapid-fire, dramatic Indian mother scolding in authentic expressive native Hindi",
        "voice": "hi-IN-SwaraNeural",
        "rate": "+12%",
        "pitch": "+6Hz",
        "pitch_mult": 1.02,
        "eq": "equalizer=f=2400:t=q:w=1.5:g=2.5,highpass=f=120",
    },
    "chintu": {
        "gemini_voice": "Zephyr",
        "persona": "hyper, chaotic, cheeky Indian school best friend speaking fast mischievous native Hindi",
        "voice": "hi-IN-MadhurNeural",
        "rate": "+16%",
        "pitch": "+14Hz",
        "pitch_mult": 1.13,
        "eq": "equalizer=f=3200:t=q:w=1.5:g=3.0,highpass=f=140",
    },
    "shukla_sir": {
        "gemini_voice": "Charon",
        "persona": "strict, stern, deadpan Indian school teacher speaking crisp authoritative native Hindi",
        "voice": "hi-IN-MadhurNeural",
        "rate": "+1%",
        "pitch": "-8Hz",
        "pitch_mult": 0.93,
        "eq": "equalizer=f=1450:t=q:w=2.0:g=5.0,highpass=f=110",
    },
    "bhaiya_ji": {
        "gemini_voice": "Orus",
        "persona": "gruff, loud, street-smart North Indian school-van driver Bhaiya Ji speaking rustic funny native Hindi",
        "voice": "hi-IN-MadhurNeural",
        "rate": "+7%",
        "pitch": "-10Hz",
        "pitch_mult": 0.89,
        "eq": "equalizer=f=175:t=q:w=1.3:g=4.5,equalizer=f=2100:t=q:w=1.6:g=2.5,highpass=f=85",
    },
}


# ---------------------------------------------------------------------------
# 2A. FLAGSHIP @HARDTOONZ22-DNA EPISODE (`school_van_chaos`)
#     6 Characters, 6 Animated Indian Worlds, All 10 Signature Shots, 9 SFX!
# ---------------------------------------------------------------------------
def build_demo_school_van_chaos() -> dict[str, Any]:
    return {
        "title": "Scary Indian Morning & School Van Chaos!! | Desi 2D Comedy",
        "short_hook_header": "7 AM INDIAN SCHOOL VAN!!",
        "short_max_beats": 12,
        "thumbnail": {
            "title_lines": ["7 AM", "SCHOOL VAN", "PAPA KA", "TAANDAV!!"],
            "hero_char": "bantu",
            "villain_left": "mummy",
            "villain_right": "bhaiya_ji",
            "bg": "school_van",
        },
        "beats": [
            # BEAT 0: @Hardtoonz22 39M-view Thriller Genre Fake-Out Hook (-7.5° Dutch Storm + Rain + Lightning + Frog!)
            {
                "speaker": "bantu",
                "listener": "shukla_sir",
                "bg": "stormy_school",
                "shot": "dutch_storm_hook",
                "expr": "shock",
                "pose": "panic",
                "shake": True,
                "sfx": "thunder",
                "callout": "6:55 AM — MAUT KA GATE!!",
                "tts": "सुबह के सात बजे... काले बादल, बिजली की गड़गड़ाहट, और मौत का वो लोहे वाला गेट — यानी मेरा स्कूल!",
                "subtitle": "Subah ke 7 baje... kaale baadal, bijli ki gadgadahat, aur maut ka gate — mera SCHOOL!",
            },
            # BEAT 1: @Hardtoonz22 38M-view Rotating Ceiling-Fan Shadow Morning Attack!
            {
                "speaker": "mummy",
                "listener": "bantu",
                "bg": "bedroom_morning",
                "shot": "punch_closeup",
                "expr": "angry",
                "listener_expr": "shock",
                "pose": "rant",
                "shake": True,
                "speedlines": True,
                "flash": True,
                "sfx": "slap",
                "callout": "FAN OFF ATTACK!!",
                "tts": "उठ जा कुंभकरण! सात बज गए, मैंने कमरे का पंखा बंद कर दिया है!",
                "subtitle": "Uth ja Kumbhkaran! 7 baj gaye, maine kamre ka pankha band kar diya hai!",
            },
            # BEAT 2: @Hardtoonz22 38M-view Frame 11 Psychedelic Hypnotic Panic Rings!
            {
                "speaker": "bantu",
                "listener": "mummy",
                "bg": "bedroom_morning",
                "shot": "psychedelic_panic",
                "expr": "shock",
                "pose": "panic",
                "shake": True,
                "sfx": "boing",
                "callout": "42 DEGREE GARMI?!",
                "tts": "मम्मी पंखा मत बंद करो! एक मिनट में मेरी आत्मा पसीने से पिघल रही है!",
                "subtitle": "Mummy pankha mat band karo! Meri aatma paseene se pighal rahi hai!",
            },
            # BEAT 3: 4th-Wall Host Cut-In + Dead-Silence BGM Drop!
            {
                "speaker": "bantu",
                "listener": "mummy",
                "bg": "bedroom_morning",
                "shot": "host_cutin",
                "expr": "deadpan",
                "listener_expr": "angry",
                "pose": "shrug",
                "listener_pose": "point",
                "sfx": "scratch",
                "bgm_cut": True,
                "callout": "INDIAN ALARM SYSTEM",
                "tts": "सच्ची बताऊँ? इंडियन घरों में अलार्म घड़ी नहीं, सीधा मम्मी का पंखा-बंद टॉर्चर चलता है!",
                "subtitle": "Indian gharon mein alarm nahi, seedha Mummy ka pankha-band torture chalta hai!",
            },
            # BEAT 4: Over-The-Shoulder Papa Roar in Living Room!
            {
                "speaker": "papa",
                "listener": "bantu",
                "bg": "living_room",
                "shot": "ots_reverse",
                "expr": "angry",
                "listener_expr": "shock",
                "pose": "point",
                "shake": True,
                "sfx": "boom",
                "tts": "नीचे वैन वाला दस मिनट से हॉर्न बजा के पूरे मोहल्ले का बीपी बढ़ा रहा है!",
                "subtitle": "Neeche van wala 10 minute se horn baja ke mohalle ka BP badha raha hai!",
            },
            # BEAT 5: Animated Yellow MAGIC School Van + Flat Tire + Bhaiya Ji Mustache!
            {
                "speaker": "bhaiya_ji",
                "listener": "bantu",
                "bg": "school_van",
                "shot": "wide_room",
                "cast": ["bantu", "chintu", "bhaiya_ji"],
                "expr": "angry",
                "listener_expr": "shock",
                "pose": "rant",
                "listener_pose": "panic",
                "sfx": "horn",
                "callout": "PEE-POO!! PEE-POO!!",
                "tts": "अबे बंटू जल्दी कूद के बैठ! मेरी वैन में पहले से अठारह बच्चे ठूँस रखे हैं!",
                "subtitle": "Abey Bantu jaldi baith! Meri van mein pehle se 18 bacche thoons rakhe hain!",
            },
            # BEAT 6: Chintu on CNG Cylinder Banter!
            {
                "speaker": "chintu",
                "listener": "bantu",
                "bg": "school_van",
                "shot": "two_shot",
                "speaker_side": "right",
                "expr": "shock",
                "listener_expr": "deadpan",
                "pose": "panic",
                "listener_pose": "shrug",
                "sfx": "pop",
                "tts": "भाई जल्दी आ! भैया जी ने मुझे सीएनजी सिलेंडर पे बिठाया है, साँस भी किस्तों में आ रही है!",
                "subtitle": "Bhai jaldi aa! Bhaiya Ji ne mujhe CNG cylinder pe bithaya hai!",
            },
            # BEAT 7: @Hardtoonz22 39M-view Frame 14 Extreme 3.85x Macro Face Closeup!
            {
                "speaker": "bhaiya_ji",
                "listener": "chintu",
                "bg": "school_van",
                "shot": "extreme_macro_face",
                "expr": "smug",
                "pose": "point",
                "shake": True,
                "sfx": "scratch",
                "bgm_cut": True,
                "callout": "VIP CNG SEAT!!",
                "tts": "ओए हीरो! तेरे पापा पचास रुपये कम देते हैं, उस हिसाब से सीएनजी सिलेंडर वीआईपी सोफ़ा है!",
                "subtitle": "Oye hero! Tere Papa 50 rupaye kam dete hain — CNG cylinder VIP sofa hai!",
            },
            # BEAT 8: Full-Screen Comic Prop Inspection Card!
            {
                "speaker": "bantu",
                "listener": "bhaiya_ji",
                "bg": "school_van",
                "shot": "insert_prop_gag",
                "expr": "shock",
                "sfx": "slap",
                "prop": {
                    "kind": "bill",
                    "headline": "DESI SCHOOL VAN PHYSICS",
                    "big_value": "18 KIDS / 6 SEATS!",
                    "lines": [
                        "AC = KHIDKI KHOL LO BETA",
                        "FRONT TIRE = HAMESHA PUNCTURE",
                        "BRAKES = BHAGWAN BHAROSE",
                    ],
                    "stamp": "NASA SHOCKED!!",
                },
                "tts": "छह सीट में अठारह बच्चे और पंचर टायर — नासा वाले ये फ़िज़िक्स देख लें तो इस्तीफ़ा दे दें!",
                "subtitle": "6 seat mein 18 bacche aur puncture tire — NASA wale dekh ke isteefa de dein!",
            },
            # BEAT 9: 3-Panel Slanted Diagonal Confrontation (Lauki Tiffin Betrayal)!
            {
                "speaker": "bantu",
                "listener": "mummy",
                "bg": "living_room",
                "shot": "split_diagonal",
                "expr": "shock",
                "listener_expr": "angry",
                "pose": "panic",
                "shake": True,
                "sfx": "boom",
                "callout": "TIFFIN BETRAYAL!!",
                "tts": "ऊपर से मम्मी ने बैग में फिर लौकी की सब्ज़ी पैक कर दी, वो भी पॉलीथिन लपेट के!",
                "subtitle": "Upar se Mummy ne phir lauki ki sabzi pack kar di — polythene lapet ke!",
            },
            # BEAT 10: Mummy Savage Roast Strays Hit Papa!
            {
                "speaker": "mummy",
                "listener": "papa",
                "bg": "living_room",
                "shot": "two_shot",
                "speaker_side": "left",
                "expr": "angry",
                "listener_expr": "shock",
                "pose": "point",
                "listener_pose": "panic",
                "sfx": "whoosh",
                "tts": "चुपचाप लौकी खा लेना! दिमाग़ बढ़ेगा, वरना पापा की तरह सुबह-सुबह तोंद खुजाता फिरेगा!",
                "subtitle": "Chupchap lauki kha lena! Warna Papa ki tarah subah-subah tond khujata phirega!",
            },
            # BEAT 11: Papa Caught in Crossfire + Dead-Silence Punchline!
            {
                "speaker": "papa",
                "listener": "mummy",
                "bg": "living_room",
                "shot": "punch_closeup",
                "expr": "shock",
                "pose": "rant",
                "shake": True,
                "speedlines": True,
                "flash": True,
                "sfx": "scratch",
                "bgm_cut": True,
                "callout": "MUJHE KYU TODA?!",
                "tts": "हैं?! बीच में मेरी बेइज़्ज़ती क्यों हुई?! मैंने कौन सी लौकी चोरी की है?!",
                "subtitle": "Hain?! Beech mein meri beizzati kyu hui?! Maine kya bigada hai?!",
            },
            # BEAT 12: Classroom Arrival — Shukla Sir Explosion!
            {
                "speaker": "shukla_sir",
                "listener": "bantu",
                "bg": "classroom",
                "shot": "wide_room",
                "cast": ["bantu", "chintu", "shukla_sir"],
                "expr": "angry",
                "listener_expr": "shock",
                "pose": "point",
                "listener_pose": "panic",
                "sfx": "slap",
                "callout": "8:20 AM — LATE!!",
                "tts": "बंटू और चिंटू! आठ बज के बीस मिनट! स्कूल पढ़ने आए हो या बारात में नागिन डांस करने?!",
                "subtitle": "Bantu aur Chintu! 8:20 AM! Padhne aaye ho ya baraat mein naagin dance karne?!",
            },
            # BEAT 13: Bantu's Fake Heroic Van-Push Excuse!
            {
                "speaker": "bantu",
                "listener": "shukla_sir",
                "bg": "classroom",
                "shot": "two_shot",
                "speaker_side": "left",
                "expr": "deadpan",
                "listener_expr": "angry",
                "pose": "think",
                "listener_pose": "point",
                "sfx": "boing",
                "bgm_cut": True,
                "tts": "सर वैन पंचर हो गई थी, हम दोनों ही तो पीछे से धक्का मार के वैन स्कूल तक लाए हैं!",
                "subtitle": "Sir van puncture thi — hum dono hi dhakka maar ke van school tak laaye hain!",
            },
            # BEAT 14: Chintu Instant Best-Friend Betrayal in Extreme Macro Face!
            {
                "speaker": "chintu",
                "listener": "shukla_sir",
                "bg": "classroom",
                "shot": "extreme_macro_face",
                "expr": "happy",
                "pose": "point",
                "shake": True,
                "sfx": "ding",
                "bgm_cut": True,
                "callout": "DOST KA DHOKHA!!",
                "tts": "फ़ेंक रहा है सर! रास्ते में हलवाई की दुकान पे खड़ा हो के समोसे की चटनी माँग रहा था!",
                "subtitle": "Fenk raha hai Sir! Halwai ki dukaan pe samose ki chutney maang raha tha!",
            },
            # BEAT 15: Round-Table Cast Finale + High-Velocity Comment Trigger!
            {
                "speaker": "bantu",
                "listener": "chintu",
                "bg": "round_table",
                "shot": "wide_room",
                "cast": ["bantu", "chintu", "papa", "bhaiya_ji"],
                "expr": "happy",
                "listener_expr": "smug",
                "pose": "point",
                "listener_pose": "shrug",
                "sfx": "pop",
                "callout": "COMMENT 'VAN' FOR PART 2!",
                "tts": "अगर तुम्हारा दोस्त भी टीचर के सामने ऐसे ही पलट जाता है, तो कमेंट में वैन लिखो और पार्ट टू के लिए सब्सक्राइब ठोको!",
                "subtitle": "Tumhara dost bhi aise hi palat jata hai? Comment mein VAN likho & SUBSCRIBE thoko!",
            },
        ],
    }


# ---------------------------------------------------------------------------
# 2B. BUILT-IN PILOT SCRIPT (`bijli_bill`)
# ---------------------------------------------------------------------------
def build_demo_bijli_bill() -> dict[str, Any]:
    return {
        "title": "Indian Ghar Ka Bijli Bill!! | Middle Class Comedy",
        "short_hook_header": "BIJLI BILL: RS. 14,850!!",
        "short_max_beats": 12,
        "thumbnail": {
            "title_lines": ["BIJLI BILL", "14,850!!", "PAPA KA", "GUSSE KA ATOM"],
            "hero_char": "bantu",
            "villain_left": "mummy",
            "villain_right": "papa",
            "bg": "living_room",
        },
        "beats": [
            {
                "speaker": "papa",
                "listener": "bantu",
                "bg": "living_room",
                "shot": "punch_closeup",
                "expr": "angry",
                "listener_expr": "shock",
                "pose": "rant",
                "shake": True,
                "speedlines": True,
                "flash": True,
                "sfx": "boom",
                "callout": "EMERGENCY!!",
                "tts": "बंटू! ये बिजली का बिल है या मेरी किडनी का कोटेशन?!",
                "subtitle": "Bantu! Ye bijli ka bill hai ya meri kidney ka quotation?!",
            },
            {
                "speaker": "papa",
                "listener": "bantu",
                "bg": "living_room",
                "shot": "insert_prop_gag",
                "expr": "angry",
                "pose": "point",
                "shake": True,
                "sfx": "slap",
                "prop": {
                    "kind": "bill",
                    "headline": "DESI POWER SUPPLY BILL",
                    "big_value": "Rs. 14,850!!",
                    "lines": [
                        "AC ON = 24 HOURS NONSTOP",
                        "TUBE LIGHT = HAR KAMRE MEIN",
                        "PAPA KA BP = 240+ CRITICAL",
                    ],
                    "stamp": "KHATAM!!",
                },
                "tts": "चौदह हज़ार आठ सौ पचास रुपये! हमारे घर में पावर प्लांट चल रहा है क्या?!",
                "subtitle": "Chaudah hazaar aath sau pachas rupaye! Ghar mein power plant hai kya?!",
            },
            {
                "speaker": "bantu",
                "listener": "papa",
                "bg": "living_room",
                "shot": "host_cutin",
                "expr": "deadpan",
                "listener_expr": "angry",
                "pose": "shrug",
                "listener_pose": "rant",
                "sfx": "scratch",
                "bgm_cut": True,
                "callout": "MERA NAAM BANTU HAI",
                "tts": "रुको! इससे पहले कि चप्पल मिसाइल लॉन्च हो, बता दूँ कि हर मिडिल क्लास घर में ये सीन महीने की पाँच तारीख को फिक्स है।",
                "subtitle": "Ruko! Chappal missile launch hone se pehle suno — ye har middle-class ghar ka scene hai!",
            },
            {
                "speaker": "mummy",
                "listener": "bantu",
                "bg": "living_room",
                "shot": "wide_room",
                "cast": ["mummy", "bantu", "papa"],
                "expr": "angry",
                "listener_expr": "shock",
                "pose": "point",
                "listener_pose": "panic",
                "sfx": "whoosh",
                "tts": "अरे मैं सुबह से चिल्ला रही हूँ! रात को दो बजे तक इसका ए सी सोलह डिग्री पे चल रहा था!",
                "subtitle": "Subah se chilla rahi hoon! Raat 2 baje tak iska AC 16 degree pe chal raha tha!",
            },
            {
                "speaker": "bantu",
                "listener": "mummy",
                "bg": "living_room",
                "shot": "two_shot",
                "speaker_side": "left",
                "expr": "shock",
                "listener_expr": "angry",
                "pose": "panic",
                "listener_pose": "point",
                "sfx": "boing",
                "tts": "मम्मी सोलह डिग्री पे तो सिर्फ़ कंबल ओढ़ने का मज़ा आता है! गर्मी में इंसान पिघल जाए क्या?!",
                "subtitle": "Mummy 16 degree pe hi toh kambal odhne ka maza aata hai! Garmi mein pighal jaun kya?!",
            },
            {
                "speaker": "papa",
                "listener": "bantu",
                "bg": "living_room",
                "shot": "ots_reverse",
                "expr": "angry",
                "listener_expr": "shock",
                "pose": "point",
                "sfx": "pop",
                "tts": "कंबल ओढ़ने के लिए सोलह डिग्री?! अरे लद्दाख भेज दूँ तुझे?! और बाथरूम का गीज़र जुलाई में कौन चालू रखता है?!",
                "subtitle": "Kambal ke liye 16 degree?! Ladakh bhej doon?! Aur July mein geyser kaun on rakhta hai?!",
            },
            {
                "speaker": "bantu",
                "listener": "papa",
                "bg": "living_room",
                "shot": "split_diagonal",
                "expr": "shock",
                "listener_expr": "angry",
                "pose": "panic",
                "sfx": "boom",
                "shake": True,
                "callout": "CAUGHT RED HANDED!",
                "tts": "वो... वो तो चिंटू आया था ना! उसने बोला था गुनगुने पानी से दिमाग तेज़ होता है!",
                "subtitle": "Wo... wo toh Chintu aaya tha! Usne bola gungune paani se dimag tez hota hai!",
            },
            {
                "speaker": "chintu",
                "listener": "bantu",
                "bg": "living_room",
                "shot": "two_shot",
                "speaker_side": "right",
                "expr": "smug",
                "listener_expr": "shock",
                "pose": "shrug",
                "listener_pose": "panic",
                "sfx": "pop",
                "tts": "अबे ओए झूठे! मैं तो सिर्फ़ अपना फ़ोन चार्ज करने आया था... और तुम्हारे वाई फाई से सौ जी बी गेम डाउनलोड किया!",
                "subtitle": "Abey jhoothe! Main sirf phone charge karne aaya tha... aur WiFi se 100GB game download kiya!",
            },
            {
                "speaker": "papa",
                "listener": "chintu",
                "bg": "living_room",
                "shot": "punch_closeup",
                "expr": "shock",
                "pose": "panic",
                "shake": True,
                "speedlines": True,
                "flash": True,
                "sfx": "boom",
                "bgm_cut": True,
                "callout": "100 GB GAME?!",
                "tts": "सौ जी बी?! मतलब मेरा वाई फाई भी, मेरी बिजली भी, और मेरा खून भी सब फ्री का चल रहा है?!",
                "subtitle": "100 GB?! Mera WiFi, meri bijli, aur mera khoon — sab FREE ka chal raha hai?!",
            },
            {
                "speaker": "mummy",
                "listener": "papa",
                "bg": "living_room",
                "shot": "two_shot",
                "speaker_side": "left",
                "expr": "deadpan",
                "listener_expr": "angry",
                "pose": "think",
                "listener_pose": "rant",
                "sfx": "ding",
                "tts": "वैसे जी, कल शाम को आप खुद तीन घंटे टीवी के सामने खर्राटे मार रहे थे, पंखा और ए सी दोनों चालू करके!",
                "subtitle": "Waise ji, kal shaam aap khud 3 ghante TV ke saamne kharrate maar rahe the — AC aur fan dono on!",
            },
            {
                "speaker": "papa",
                "listener": "mummy",
                "bg": "living_room",
                "shot": "ots_reverse",
                "expr": "smug",
                "listener_expr": "deadpan",
                "pose": "point",
                "sfx": "scratch",
                "bgm_cut": True,
                "tts": "अरे वो मैं सो नहीं रहा था! मैं आँख बंद करके न्यूज़ सुन रहा था! देश की इकॉनमी समझ रहा था!",
                "subtitle": "Are main so nahi raha tha! Aankh band karke news sun raha tha — desh ki economy!",
            },
            {
                "speaker": "bantu",
                "listener": "chintu",
                "bg": "living_room",
                "shot": "host_cutin",
                "expr": "happy",
                "listener_expr": "smug",
                "pose": "point",
                "sfx": "whoosh",
                "callout": "CLASSIC PAPA LOGIC",
                "tts": "देखा?! पापा रिमोट दबाते ही आँख बंद करें तो वो मेडिटेशन, और मैं पाँच मिनट पंखा छोड़ दूँ तो सीधा देशद्रोह!",
                "subtitle": "Dekha?! Papa aankh band karein toh meditation, main fan chhod doon toh seedha crime!",
            },
            {
                "speaker": "shukla_sir",
                "listener": "bantu",
                "bg": "classroom",
                "shot": "wide_room",
                "cast": ["bantu", "chintu", "shukla_sir"],
                "expr": "angry",
                "listener_expr": "deadpan",
                "pose": "point",
                "listener_pose": "think",
                "sfx": "slap",
                "tts": "बंटू खड़े हो जाओ! बताओ अगर एक हज़ार वॉट का ए सी दस घंटे चले तो कितनी यूनिट बिजली खाएगा?!",
                "subtitle": "Bantu khade ho jao! 1000-watt ka AC 10 ghante chale toh kitni unit bijli khayega?!",
            },
            {
                "speaker": "bantu",
                "listener": "shukla_sir",
                "bg": "classroom",
                "shot": "two_shot",
                "speaker_side": "left",
                "expr": "deadpan",
                "listener_expr": "angry",
                "pose": "think",
                "listener_pose": "point",
                "sfx": "boing",
                "bgm_cut": True,
                "tts": "सर यूनिट का तो पता नहीं, पर उस हिसाब से मेरे पापा की पाँच उड़ती चप्पलें पक्की जाएँगी!",
                "subtitle": "Sir unit ka pata nahi, par Papa ki 5 udti chappalein pakki jayengi!",
            },
            {
                "speaker": "mummy",
                "listener": "papa",
                "bg": "living_room",
                "shot": "split_diagonal",
                "expr": "angry",
                "listener_expr": "shock",
                "pose": "rant",
                "sfx": "slap",
                "shake": True,
                "callout": "TWIST!!",
                "tts": "रुको! ये बिल तो हमारे घर का नहीं, शर्मा जी के घर का है! पोस्टमैन ग़लत लिफ़ाफ़ा डाल गया!",
                "subtitle": "RUKO! Ye bill hamara nahi, SHARMA JI ke ghar ka hai! Postman galat lifafa daal gaya!",
            },
            {
                "speaker": "bantu",
                "listener": "chintu",
                "bg": "round_table",
                "shot": "wide_room",
                "cast": ["bantu", "chintu", "papa"],
                "expr": "happy",
                "listener_expr": "happy",
                "pose": "point",
                "listener_pose": "shrug",
                "sfx": "pop",
                "callout": "COMMENT YOUR BILL!",
                "tts": "अगर तुम्हारे पापा भी लाइट ऑन देखते ही सी आई डी बन जाते हैं, तो कमेंट में बिल लिखो और सब्सक्राइब ठोको!",
                "subtitle": "Tumhare Papa bhi light dekh kar CID bante hain? Comment mein BILL likho & SUBSCRIBE thoko!",
            },
        ],
    }


# ---------------------------------------------------------------------------
# 3. FREE MULTI-PROVIDER LLM SCRIPT GENERATOR (`--topic "..."`)
# ---------------------------------------------------------------------------
def generate_script_from_topic(topic: str) -> dict[str, Any]:
    """Use Harmis multi-model LLM router (`chat_json`) to draft a 16-beat @Hardtoonz22-style Hinglish episode."""
    _load_harmis_env()
    if r"C:\GAMES\project harmis" not in sys.path:
        sys.path.insert(0, r"C:\GAMES\project harmis")

    prompt = f"""Write a hilarious, rapid-fire 16-beat Indian 2D comedy animation episode JSON in @Hardtoonz22 style (100% original IP) about: "{topic}".
Characters allowed ONLY: "bantu", "papa", "mummy", "chintu", "shukla_sir", "bhaiya_ji".
Backgrounds allowed ONLY: "stormy_school", "bedroom_morning", "school_van", "living_room", "classroom", "round_table".
Shots allowed ONLY: "dutch_storm_hook", "psychedelic_panic", "extreme_macro_face", "split_diagonal", "host_cutin", "punch_closeup", "ots_reverse", "wide_room", "two_shot", "insert_prop_gag".
Expressions ONLY: "normal", "deadpan", "angry", "shock", "happy", "smug".
Poses ONLY: "idle", "point", "shrug", "rant", "think", "panic".
SFX ONLY: "none", "thunder", "horn", "pop", "whoosh", "boom", "boing", "slap", "ding", "scratch".

Return STRICT valid JSON with keys:
{{
  "title": "...",
  "short_hook_header": "SHORT CAPS HOOK",
  "short_max_beats": 12,
  "thumbnail": {{"title_lines": ["LINE1","LINE2","LINE3","LINE4"], "hero_char":"bantu", "villain_left":"mummy", "villain_right":"papa", "bg":"school_van"}},
  "beats": [
    {{"speaker":"bantu","listener":"papa","bg":"stormy_school","shot":"dutch_storm_hook","expr":"shock","listener_expr":"angry","pose":"panic","shake":true,"sfx":"thunder","callout":"SHORT POP","tts":"Natural Devanagari Hindi dialogue 10-15 words","subtitle":"Crisp Hinglish Latin dialogue"}}
  ]
}}
Rules:
1. Beat 0 MUST open with `dutch_storm_hook` or `punch_closeup` chaotic fake-out conflict (zero intro!).
2. Include at least 1 `psychedelic_panic`, 1 `extreme_macro_face`, 1 `split_diagonal`, 1 `host_cutin`, 1 `insert_prop_gag`, and 4 `bgm_cut: true` deadpan punchlines.
3. Keep each beat 9-15 Devanagari words so every beat runs 1.4s-2.4s.
4. End on `round_table` with a 1-keyword comment + subscribe CTA. Output ONLY JSON."""

    from harmis.llm_router import chat_json  # type: ignore

    raw_parsed = chat_json(prompt, temperature=0.8)
    data = raw_parsed[0] if isinstance(raw_parsed, list) and raw_parsed else raw_parsed
    if not isinstance(data, dict) or not isinstance(data.get("beats"), list) or len(data["beats"]) < 4:
        raise ValueError("Generated episode JSON has too few beats")
    return data


# ---------------------------------------------------------------------------
# 4. STUDIO MULTI-CHARACTER HINDI TTS (GEMINI 2.5 NATIVE PER-CHAR + NEURAL FALLBACK)
# ---------------------------------------------------------------------------
def _split_multi_line_wav(wav_path: Path, lines: list[str], out_paths: list[Path]) -> bool:
    """Split a single-character studio multi-take WAV into exact K beat WAVs by finding RMS silence valleys."""
    clip = read_wav_mono_float(wav_path)
    total_s = len(clip) / float(SAMPLE_RATE)
    k = len(lines)
    if k == 1:
        if total_s < 0.45:
            return False
        subprocess.run(
            [
                "ffmpeg", "-y", "-v", "error", "-i", str(wav_path),
                "-af", (
                    "silenceremove=start_periods=1:start_duration=0.015:start_threshold=-42dB,"
                    "areverse,silenceremove=start_periods=1:start_duration=0.015:start_threshold=-42dB,areverse,"
                    "atempo=1.08,acompressor=threshold=-18dB:ratio=3.2:attack=8:release=90:makeup=2,alimiter=limit=0.92"
                ),
                "-ac", "1", "-ar", str(SAMPLE_RATE), "-c:a", "pcm_s16le", str(out_paths[0]),
            ],
            check=True,
        )
        return out_paths[0].exists() and out_paths[0].stat().st_size > 1200

    # Compute 10ms RMS envelope for silence valley hunting
    hop = SAMPLE_RATE // 100  # 480 samples = 10ms
    n_frames = len(clip) // hop
    if n_frames < k * 35:
        return False
    framed = clip[: n_frames * hop].reshape(n_frames, hop)
    rms_10ms = np.sqrt(np.mean(framed * framed, axis=1))
    # Smooth with 90ms window so micro-glottal stops aren't mistaken for inter-take pauses
    ker = np.ones(9, dtype=np.float32) / 9.0
    sm = np.convolve(rms_10ms, ker, mode="same")

    # First find all genuine >220ms deep silence islands (< 0.012 RMS) inside interior
    is_sil = sm < max(0.010, float(np.percentile(sm, 22)) * 0.75)
    runs: list[tuple[float, float, float]] = []  # (mid_sec, dur_sec, min_rms)
    i = 8
    while i < n_frames - 8:
        if is_sil[i]:
            j = i
            while j < n_frames - 8 and is_sil[j]:
                j += 1
            dur_r = (j - i) * 0.01
            if dur_r >= 0.22:
                mid_s = ((i + j) * 0.5) * 0.01
                runs.append((mid_s, dur_r, float(np.min(sm[i:j]))))
            i = j
        else:
            i += 1

    # Estimate proportional cumulative cut targets from Devanagari character lengths
    wts = [max(8.0, float(len(re.sub(r"\s+", "", ln))) + 10.0) for ln in lines]
    tw = sum(wts)
    cuts = [0.0]
    acc = 0.0
    for idx in range(k - 1):
        acc += wts[idx]
        est_s = total_s * (acc / tw)
        lo_s = max(cuts[-1] + 0.65, est_s - 1.65)
        hi_s = min(total_s - 0.65, est_s + 1.65)
        # Prefer the longest silence island inside [lo_s, hi_s] closest to est_s
        cands = [r for r in runs if lo_s <= r[0] <= hi_s]
        if cands:
            best = max(cands, key=lambda r: r[1] - 0.18 * abs(r[0] - est_s))
            cuts.append(round(best[0], 3))
        else:
            f0 = max(1, int(lo_s * 100))
            f1 = min(n_frames - 1, int(hi_s * 100))
            if f1 > f0 + 4:
                best_f = f0 + int(np.argmin(sm[f0:f1]))
                cuts.append(round(best_f * 0.01, 3))
            else:
                cuts.append(round(est_s, 3))
    cuts.append(round(total_s, 3))

    for idx in range(k):
        s0, s1 = cuts[idx], cuts[idx + 1]
        if s1 - s0 < 0.40:
            return False
        subprocess.run(
            [
                "ffmpeg", "-y", "-v", "error", "-i", str(wav_path),
                "-af", (
                    f"atrim={s0:.3f}:{s1:.3f},asetpts=PTS-STARTPTS,"
                    "silenceremove=start_periods=1:start_duration=0.015:start_threshold=-42dB:"
                    "stop_periods=-1:stop_duration=0.22:stop_threshold=-40dB:stop_silence=0.06,"
                    "areverse,silenceremove=start_periods=1:start_duration=0.015:start_threshold=-42dB,areverse,"
                    "atempo=1.08,acompressor=threshold=-18dB:ratio=3.2:attack=8:release=90:makeup=2,alimiter=limit=0.92"
                ),
                "-ac", "1", "-ar", str(SAMPLE_RATE), "-c:a", "pcm_s16le", str(out_paths[idx]),
            ],
            check=True,
        )
        if not out_paths[idx].exists() or out_paths[idx].stat().st_size < 1200:
            return False
    return True


def _try_gemini_character_batch(
    sp: str,
    beat_indices: list[int],
    lines: list[str],
    tts_dir: Path,
) -> dict[int, Path] | None:
    """Synthesize ALL lines of character `sp` in ONE Gemini 2.5 Native Studio TTS request (saves 70% quota & guarantees timbre consistency!)."""
    key = os.getenv("GEMINI_API_KEY", "").strip()
    if not key:
        return None
    prof = VOICE_PROFILES.get(sp, VOICE_PROFILES["bantu"])
    voice_name = str(prof.get("gemini_voice", "Puck"))
    persona = str(prof.get("persona", "expressive Indian comedy voice actor"))

    joined = "\n\n... ... ...\n\n".join(ln.strip() for ln in lines)
    prompt = (
        f"Perform the following Hindi comedy animation lines in character as: {persona}.\n"
        "Authentic native Indian accent, high comic energy, punchy emphasis on funny words, ZERO robotic tone.\n"
        "IMPORTANT: Whenever you see '... ... ...', pause in complete silence for a full 1.0 second before speaking the next line. "
        "Do NOT add extra words, labels, or translations:\n\n"
        f"{joined}"
    )

    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-preview-tts:generateContent?key={key}"
    body = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice_name}}},
        },
    }
    for attempt in range(2):
        try:
            r = requests.post(url, json=body, timeout=(8, 95))
            if r.status_code == 429 and attempt == 0:
                time.sleep(6.0)
                continue
            if not r.ok:
                print(f"      [tts] Gemini ({sp}/{voice_name}) HTTP {r.status_code} -> using sculpted neural Hindi profile")
                return None
            part = r.json()["candidates"][0]["content"]["parts"][0]["inlineData"]
            pcm = base64.b64decode(part["data"])
            raw_char_wav = tts_dir / f"gemini_raw_{sp}.wav"
            with wave.open(str(raw_char_wav), "wb") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(24000)
                wf.writeframes(pcm)
            out_paths = [tts_dir / f"beat_{b_idx:03d}_{sp}.wav" for b_idx in beat_indices]
            if _split_multi_line_wav(raw_char_wav, lines, out_paths):
                print(f"      [tts] Gemini 2.5 Studio voice '{voice_name}' -> '{sp}' ({len(lines)} beats)")
                return dict(zip(beat_indices, out_paths))
            return None
        except Exception as exc:
            print(f"      [tts] Gemini ({sp}) fallback ({str(exc)[:80]})")
            return None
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

    # 1. Try Gemini 2.5 Studio Voice per character (1 studio batch per speaker -> consistent character timbre!)
    if tts_mode in ("auto", "gemini") and os.getenv("GEMINI_API_KEY"):
        by_speaker: dict[str, list[tuple[int, str]]] = {}
        for idx, beat in enumerate(beats):
            sp = str(beat.get("speaker", "bantu"))
            spoken = str(beat.get("tts") or beat.get("subtitle") or beat.get("text") or "अरे सुनो!").strip()
            by_speaker.setdefault(sp, []).append((idx, spoken))

        for sp_idx, (sp, items) in enumerate(by_speaker.items()):
            if sp_idx > 0:
                time.sleep(1.2)
            b_indices = [it[0] for it in items]
            b_lines = [it[1] for it in items]
            got = _try_gemini_character_batch(sp, b_indices, b_lines, tts_dir)
            if got:
                resolved.update(got)

    # 2. Synthesize any remaining characters cleanly via formant-sculpted neural Hindi profiles
    missing = [(i, b) for i, b in enumerate(beats) if i not in resolved]
    if missing:
        sem = asyncio.Semaphore(4)

        async def _worker(idx: int, beat: dict[str, Any]) -> tuple[int, Path]:
            sp = str(beat.get("speaker", "bantu"))
            prof = VOICE_PROFILES.get(sp, VOICE_PROFILES["bantu"])
            spoken = str(beat.get("tts") or beat.get("subtitle") or beat.get("text") or "अरे सुनो!").strip()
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
                "silenceremove=start_periods=1:start_duration=0.01:start_threshold=-44dB,"
                "areverse,silenceremove=start_periods=1:start_duration=0.01:start_threshold=-44dB,areverse"
            )
            filters.append("acompressor=threshold=-18dB:ratio=3.2:attack=8:release=90:makeup=2")
            filters.append("alimiter=limit=0.92")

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
    clipped = np.clip(stereo, -0.99, 0.99)
    pcm = (clipped * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


# ---------------------------------------------------------------------------
# 5. PROCEDURAL COPYRIGHT-FREE CARTOON SFX (9 STEMS) + COMEDY PIZZICATO BGM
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
        k = np.hanning(181).astype(np.float32)
        k /= k.sum()
        rumble = np.convolve(rumble_raw, k, mode="same") * 3.2
        sub = 0.55 * np.sin(2.0 * np.pi * (44.0 + 28.0 * np.exp(-t * 4.5)) * t)
        env = np.minimum(1.0, t / 0.004) * np.exp(-t * 2.7)
        return (0.76 * np.tanh(1.6 * (0.55 * crack + rumble + sub)) * env).astype(np.float32)

    if kind == "horn":
        # Classic Indian school-van twin-tone "PEE-POO!" brass air-horn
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
        k = np.hanning(31).astype(np.float32)
        k /= k.sum()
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
        sig = 0.55 * np.sin(phase) + 0.22 * np.sin(2.0 * phase)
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
    """Playful, quirky, 100% copyright-free plucked pizzicato + marimba comedy bed (118 BPM)."""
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
# 6. BUILD MASTER TIMELINE (VOICE + SFX + DUCKED BGM + PER-FRAME RMS LIP-SYNC)
# ---------------------------------------------------------------------------
def assemble_audio_and_timeline(
    beats: list[dict[str, Any]],
    wav_paths: list[Path],
    fps: int,
    work_dir: Path,
) -> tuple[list[dict[str, Any]], Path, float]:
    timeline: list[dict[str, Any]] = []
    cursor_sec = 0.08  # immediate cold-open snap

    voice_clips: list[np.ndarray] = []
    for idx, (beat, wp) in enumerate(zip(beats, wav_paths)):
        clip = read_wav_mono_float(wp)
        dur = max(0.75, len(clip) / SAMPLE_RATE)
        gap = 0.14 if beat.get("bgm_cut") else 0.07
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

    total_sec = cursor_sec + 0.28
    n_total = int(math.ceil(total_sec * SAMPLE_RATE))

    voice_bus = np.zeros(n_total, dtype=np.float32)
    sfx_bus = np.zeros(n_total, dtype=np.float32)
    bgm_env = np.ones(n_total, dtype=np.float32)

    for entry, clip in zip(timeline, voice_clips):
        b = entry["beat"]
        p0 = int(round(entry["start"] * SAMPLE_RATE))
        p1 = min(n_total, p0 + len(clip))
        voice_bus[p0:p1] += clip[: p1 - p0]

        if b.get("bgm_cut"):
            e1 = min(n_total, int(round(entry["end"] * SAMPLE_RATE)))
            bgm_env[p0:e1] = 0.0

        sfx_name = str(b.get("sfx") or "none").lower()
        if sfx_name != "none":
            sfx_wave = synth_sfx(sfx_name, SAMPLE_RATE)
            sp0 = max(0, p0 - int(0.02 * SAMPLE_RATE))
            sp1 = min(n_total, sp0 + len(sfx_wave))
            sfx_bus[sp0:sp1] += sfx_wave[: sp1 - sp0] * 0.62

    smooth_k = np.ones(int(0.015 * SAMPLE_RATE), dtype=np.float32)
    smooth_k /= smooth_k.sum()
    bgm_env = np.convolve(bgm_env, smooth_k, mode="same")

    fade_n = min(int(0.28 * SAMPLE_RATE), n_total)
    bgm_env[-fade_n:] *= np.linspace(1.0, 0.0, fade_n, dtype=np.float32)

    bgm_bus = synth_comedy_bgm(total_sec, SAMPLE_RATE) * bgm_env * 0.13

    left = voice_bus * 0.92 + sfx_bus * 0.85 + bgm_bus * 0.95
    right = voice_bus * 0.92 + sfx_bus * 0.78 + bgm_bus * 1.05
    stereo = np.stack([left, right], axis=1)

    raw_mix = work_dir / "master_raw.wav"
    master_wav = work_dir / "master_audio.wav"
    write_wav_stereo_float(raw_mix, stereo, SAMPLE_RATE)

    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error", "-i", str(raw_mix),
            "-af", "loudnorm=I=-14.8:TP=-1.5:LRA=5.0",
            "-ar", str(SAMPLE_RATE), "-ac", "2", "-c:a", "pcm_s16le", str(master_wav),
        ],
        check=True,
    )
    return timeline, master_wav, total_sec


# ---------------------------------------------------------------------------
# 7. STREAM SKIA FRAMES DIRECTLY INTO FFMPEG (1080p OR 4K UHD) + CONTACT SHEET
# ---------------------------------------------------------------------------
def build_contact_sheet(samples: list[tuple[str, np.ndarray]], out_jpg: Path) -> None:
    cols, rows = 4, 4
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
        draw.rectangle([c * tw + 6, r * th + 6, c * tw + 350, r * th + 34], fill=(12, 12, 18))
        draw.text((c * tw + 12, r * th + 10), label[:38], fill=(254, 240, 138), font=font)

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
    sample_indices = (
        set(int(round(i * (total_frames - 1) / 15.0)) for i in range(16))
        if total_frames >= 16
        else set(range(total_frames))
    )

    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(fps),
        "-i", "pipe:0",
        "-i", str(master_wav),
    ]
    if uhd_4k:
        cmd += ["-vf", "scale=3840:2160:flags=lanczos,unsharp=3:3:0.60:3:3:0.0"]
    cmd += [
        "-c:v", "libx264",
        "-preset", "superfast",
        "-threads", "4",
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
    t_ren = time.time()
    try:
        for entry in timeline:
            beat = entry["beat"]
            n_f = entry["n_frames"]
            dur = entry["dur"]
            rms_arr = entry["rms"]
            last_buf: bytes | None = None
            last_rgba: np.ndarray | None = None
            for lf in range(n_f):
                local_t = lf / float(fps)
                rms_val = rms_arr[lf] if lf < len(rms_arr) else 0.0
                # Classic 2D animation 'on twos' (12 distinct cel drawings/sec -> 24fps output),
                # while keeping full 24fps on camera-shake / impact-flash entry frames!
                need_full_24 = (local_t < 0.28) or (lf == 0) or (g_frame in sample_indices)
                if need_full_24 or (lf % 2 == 0) or (last_buf is None):
                    rgba = engine.render_frame_rgba(
                        beat=beat,
                        frame_idx=g_frame,
                        local_t=local_t,
                        dur=dur,
                        rms_val=rms_val,
                        W=W,
                        H=H,
                    )
                    last_rgba = rgba
                    last_buf = memoryview(rgba).tobytes()
                proc.stdin.write(last_buf)
                if g_frame in sample_indices and last_rgba is not None:
                    t_sec = g_frame / float(fps)
                    lbl = f"B{entry['idx']:02d} {t_sec:4.1f}s | {beat.get('shot','two_shot')} ({beat.get('speaker','')})"
                    samples.append((lbl, last_rgba[:, :, :3].copy()))
                g_frame += 1
                if g_frame % 300 == 0 or g_frame == total_frames:
                    dt = max(0.01, time.time() - t_ren)
                    print(f"      [render] {g_frame}/{total_frames} frames ({g_frame/dt:.1f} fps)", flush=True)
    finally:
        proc.stdin.close()
        ret = proc.wait()
        if ret != 0:
            raise RuntimeError(f"FFmpeg video encode failed with exit code {ret}")

    build_contact_sheet(samples, qa_sheet_jpg)
    return total_frames


# ---------------------------------------------------------------------------
# 8. EXPORT VERTICAL 9:16 VIRAL HOOK SHORT (1080x1920 OR 2160x3840 4K UHD)
# ---------------------------------------------------------------------------
def export_vertical_short(
    src_mp4: Path,
    out_short: Path,
    hook_dur_sec: float,
    hook_header: str,
    work_dir: Path,
    uhd_4k: bool = False,
) -> None:
    """Create a punchy vertical Short (1080x1920 or 2160x3840 4K UHD) with zero face-cropping comic layout."""
    import skia

    W, H = (2160, 3840) if uhd_4k else (1080, 1920)
    sc = 2 if uhd_4k else 1
    surf = skia.Surface(W, H)
    c2 = surf.getCanvas()
    c2.drawRect(skia.Rect.MakeXYWH(0, 0, W, H), engine.fill_paint(engine.rgba(22, 24, 42)))
    cx, cy = W / 2.0, H / 2.0
    for i in range(18):
        a0 = math.radians(i * 20)
        a1 = a0 + math.radians(10)
        p = skia.Path()
        p.moveTo(cx, cy)
        p.lineTo(cx + math.cos(a0) * 1400 * sc, cy + math.sin(a0) * 1400 * sc)
        p.lineTo(cx + math.cos(a1) * 1400 * sc, cy + math.sin(a1) * 1400 * sc)
        p.close()
        c2.drawPath(p, engine.fill_paint(engine.rgba(34, 38, 68)))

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
        c2, "WAIT FOR THE TWIST!!", W / 2, 1415 * sc, 58 * sc, engine.rgba(254, 240, 138), engine.INK, 10.0 * sc, align="center"
    )
    engine.draw_outlined_text(
        c2, "DESI TOONZ 2D  |  COMMENT 'VAN'", W / 2, 1495 * sc, 36 * sc, engine.WHITE, engine.INK, 7.0 * sc, align="center"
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
# 9. MEASURED FFPROBE + EBUR128 QA VERIFIER (NO SELF-CERTIFICATION!)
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
        capture_output=True,
        text=True,
        check=False,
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
    unique_shots = sorted({str(item["beat"].get("shot", "two_shot")) for item in timeline})
    unique_chars = sorted({str(item["beat"].get("speaker", "bantu")) for item in timeline})
    sfx_count = sum(1 for item in timeline if str(item["beat"].get("sfx") or "none").lower() != "none")
    bgm_cuts = sum(1 for item in timeline if item["beat"].get("bgm_cut"))

    exp_w, exp_h = (3840, 2160) if uhd_4k else (1920, 1080)
    checks = {
        "resolution_valid": v_stream.get("width") == exp_w and v_stream.get("height") == exp_h,
        "pix_fmt_yuv420p": v_stream.get("pix_fmt") == "yuv420p",
        "audio_lufs_in_range": lufs is not None and (-16.5 <= lufs <= -13.2),
        "true_peak_safe": true_peak is not None and (true_peak <= -1.0),
        "multi_character_cast": len(unique_chars) >= 3,
        "shot_variety_ge_5": len(unique_shots) >= 5,
        "fast_cut_cadence": avg_beat <= 4.2,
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
            "max_beat_sec": max_beat,
            "unique_speakers": unique_chars,
            "unique_shots": unique_shots,
            "sfx_hits": sfx_count,
            "bgm_cut_punchlines": bgm_cuts,
        },
    }


# ---------------------------------------------------------------------------
# 10. MAIN CLI ENTRYPOINT
# ---------------------------------------------------------------------------
def main() -> int:
    ap = argparse.ArgumentParser(description="Desi 2D Toonz Studio — @Hardtoonz22-Grade Multi-Character 2D Comedy Producer")
    ap.add_argument("--demo", choices=["school_van_chaos", "bijli_bill"], help="Render a built-in flagship HardToonz-style episode")
    ap.add_argument("--script", type=Path, help="Path to custom episode JSON script")
    ap.add_argument("--topic", type=str, help="Auto-write a new Hinglish episode script about this topic via free LLM")
    ap.add_argument("--out", type=Path, required=True, help="Output directory")
    ap.add_argument("--fps", type=int, default=24, help="Frame rate (default: 24)")
    ap.add_argument("--tts", choices=["auto", "gemini", "edge"], default="auto", help="Multi-character TTS backend")
    ap.add_argument("--4k", dest="uhd_4k", action="store_true", help="Export 3840x2160 4K UHD 16:9 + 2160x3840 4K 9:16 Short")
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
        print(f"[1/6] Generating multi-character Hinglish comedy script for topic: {args.topic}")
        ep = generate_script_from_topic(args.topic)
    elif args.demo == "bijli_bill":
        ep = build_demo_bijli_bill()
    else:
        ep = build_demo_school_van_chaos()

    ep_json_path = out_dir / "episode.json"
    ep_json_path.write_text(json.dumps(ep, ensure_ascii=False, indent=2), encoding="utf-8")

    beats: list[dict[str, Any]] = ep["beats"]
    print(f"[1/6] Loaded episode '{ep.get('title', 'Desi Toonz Episode')}' ({len(beats)} beats)")

    print("[2/6] Synthesizing 6-character Hindi/Hinglish studio voices...")
    wav_paths = asyncio.run(synth_all_voices(beats, work_dir, tts_mode=args.tts))

    print("[3/6] Mixing audio master (voices + 9 comic SFX stems + ducked 118-BPM BGM + bgm_cut silence)...")
    timeline, master_wav, total_sec = assemble_audio_and_timeline(beats, wav_paths, args.fps, work_dir)
    print(f"      Master audio ready: {total_sec:.2f}s across {len(timeline)} beats")

    out_mp4 = out_dir / "episode_16x9.mp4"
    qa_sheet = out_dir / "qa_sheet.jpg"
    res_lbl = "3840x2160 4K UHD" if args.uhd_4k else "1920x1080"
    print(f"[4/6] Rendering {res_lbl} @ {args.fps}fps Skia C++ 2D animation -> {out_mp4.name} ...")
    n_frames = render_episode_video(timeline, master_wav, out_mp4, qa_sheet, fps=args.fps, uhd_4k=args.uhd_4k)
    print(f"      Rendered {n_frames} frames + contact sheet {qa_sheet.name}")

    th = ep.get("thumbnail") or {}
    thumb_jpg = out_dir / "thumbnail.jpg"
    engine.render_comic_thumbnail(
        out_path=thumb_jpg,
        title_lines=th.get("title_lines") or ["DESI 2D", "COMEDY", "EPISODE"],
        hero_char=th.get("hero_char", "bantu"),
        villain_left=th.get("villain_left", "mummy"),
        villain_right=th.get("villain_right", "papa"),
        bg=th.get("bg", "living_room"),
    )
    print(f"[5/6] Rendered high-CTR 1280x720 thumbnail -> {thumb_jpg.name}")

    out_short = out_dir / "short_9x16.mp4"
    if not args.no_short:
        max_b = min(len(timeline), int(ep.get("short_max_beats", 12)))
        hook_dur = min(38.0, timeline[max_b - 1]["end"])
        export_vertical_short(
            src_mp4=out_mp4,
            out_short=out_short,
            hook_dur_sec=hook_dur,
            hook_header=str(ep.get("short_hook_header") or "DESI COMEDY!!"),
            work_dir=work_dir,
            uhd_4k=args.uhd_4k,
        )
        short_lbl = "2160x3840 4K" if args.uhd_4k else "1080x1920"
        print(f"      Exported vertical {short_lbl} hook Short ({hook_dur:.1f}s) -> {out_short.name}")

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

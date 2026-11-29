#!/usr/bin/env python3
"""Unified Master YouTube OAuth + Multi-Chat Auto-Upload Hub (Port 8765).

Consolidates ALL 6 pending project queues behind ONE clean local server:
  - neuralvortex : @neuralvortex_ai (Chats #1 OpusDirector 5-Day Pack, #3 Harmis, #5 V3 Realistic, #6 in1)
  - livecut      : @LiveCutVerdict  (Chat #4 Stream Clip Factory - 10 rendered Shorts)
  - us1          : Ancient Human Lab (Chat #2 Paint History Ancient Teeth Doc + Chat #6 us1)
  - us5          : AI Systems Lab    (Chat #6 us5 Long-Form + 4 Shorts)

Uses ONLY official Google OAuth 2.0 (PKCE, offline refresh_token) and YouTube Data API v3.
Saves tokens to every relevant repo secrets/ folder automatically and starts uploading immediately.
"""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import hashlib
import html
import http.server
import json
import os
import secrets
import shutil
import sqlite3
import sys
import threading
import time
import traceback
import urllib.parse
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import requests
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload

HARMIS_ROOT = Path(r"C:\GAMES\project harmis")
CLIP_ROOT = Path(r"D:\stream-clip-factory")
VIRAL_ROOT = Path(r"D:\viral-ai-factory")
OPUS_ROOT = Path(r"C:\Users\kurve\.gemini\antigravity\brain\0eb9c71c-1c87-40b7-99ea-eed722d37974\scratch")
C3_SCRATCH = Path(r"C:\Users\kurve\.gemini\antigravity\brain\c574cf4b-e33b-4172-aa00-d96e1b9fc640\scratch")

RECEIPTS_PATH = HARMIS_ROOT / "output" / "master_upload_receipts.json"
STATUS_PATH = HARMIS_ROOT / "output" / "master_hub_status.json"

PORT = int(os.getenv("MASTER_HUB_PORT", "8765"))
REDIRECT_URI = f"http://localhost:{PORT}/"
SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.force-ssl",
    "https://www.googleapis.com/auth/youtube.readonly",
]

def get_tz(name: str) -> dt.tzinfo:
    try:
        return ZoneInfo(name)
    except Exception:
        if "Kolkata" in name:
            return dt.timezone(dt.timedelta(hours=5, minutes=30))
        if "New_York" in name:
            return dt.timezone(dt.timedelta(hours=-5))
        return dt.timezone.utc

IST = get_tz("Asia/Kolkata")
EST = get_tz("America/New_York")

# Load .env cleanly
def load_env(path: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    if not path.exists():
        return out
    for raw in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        s = raw.strip()
        if not s or s.startswith("#") or "=" not in s:
            continue
        k, v = s.split("=", 1)
        out[k.strip()] = v.strip().strip('"').strip("'")
    return out


ENV = load_env(HARMIS_ROOT / ".env")
CLIENT_ID = os.getenv("YOUTUBE_CLIENT_ID") or ENV.get("YOUTUBE_CLIENT_ID", "")
CLIENT_SECRET = os.getenv("YOUTUBE_CLIENT_SECRET") or ENV.get("YOUTUBE_CLIENT_SECRET", "")

SLOTS: dict[str, dict[str, Any]] = {
    "neuralvortex": {
        "label": "NeuralVortex AI (@neuralvortex_ai / viral dude)",
        "chats": "Chats #1 (5-Day OpusDirector) + #3 (Harmis) + #5 (V3 Realistic) + #6 (in1)",
        "tz": "Asia/Kolkata",
        "token_targets": [
            HARMIS_ROOT / "secrets" / "youtube_token.json",
            HARMIS_ROOT / "secrets" / "yt_in1_neuralvortex_ai.json",
            VIRAL_ROOT / "secrets" / "youtube_token.json",
        ],
        "meta_target": HARMIS_ROOT / "channels" / "in1_neuralvortex_ai" / "connected_channel.json",
        "slots_local": ["09:00", "12:30", "17:30", "19:30", "21:00"],
        "default_lang": "hi",
        "default_cat": "28",
        "initial_wave": 5,
    },
    "livecut": {
        "label": "LiveCut Verdict (@LiveCutVerdict)",
        "chats": "Chat #4 (Stream Clip Factory — 10 Rendered Gaming Shorts)",
        "tz": "Asia/Kolkata",
        "token_targets": [
            CLIP_ROOT / "secrets" / "youtube_token.json",
        ],
        "meta_target": CLIP_ROOT / "secrets" / "connected_channel.json",
        "slots_local": ["08:00", "10:00", "12:00", "14:00", "16:00", "18:00", "19:30", "21:00", "22:30", "23:45"],
        "default_lang": "hi",
        "default_cat": "24",
        "initial_wave": 2,
    },
    "us1": {
        "label": "Ancient Human Lab (us1 — Paint History & Ancient Body)",
        "chats": "Chat #2 (Ancient Humans Perfect Teeth Doc) + Chat #6 (us1 Shorts)",
        "tz": "America/New_York",
        "token_targets": [
            HARMIS_ROOT / "secrets" / "yt_ch1_ancient_body.json",
        ],
        "meta_target": HARMIS_ROOT / "channels" / "ch1_ancient_body" / "connected_channel.json",
        "slots_local": ["08:00", "11:00", "12:30", "16:00", "19:30"],
        "default_lang": "en",
        "default_cat": "27",
        "initial_wave": 2,
    },
    "us5": {
        "label": "AI Systems Lab (us5 — US High-RPM AI/SaaS)",
        "chats": "Chat #6 (us5 Flagship Long-Form + 4 Shorts)",
        "tz": "America/New_York",
        "token_targets": [
            HARMIS_ROOT / "secrets" / "yt_ch5_ai_saas_lab.json",
        ],
        "meta_target": HARMIS_ROOT / "channels" / "ch5_ai_saas_lab" / "connected_channel.json",
        "slots_local": ["09:00", "12:00", "14:00", "17:00", "20:00"],
        "default_lang": "en",
        "default_cat": "28",
        "initial_wave": 2,
    },
}

LOCK = threading.Lock()
PKCE_STORE: dict[str, dict[str, str]] = {}
LIVE_LOGS: list[str] = []
ACTIVE_JOBS: dict[str, str] = {}


def log_msg(msg: str) -> None:
    ts = dt.datetime.now(IST).strftime("%H:%M:%S")
    line = f"[{ts}] {msg}"
    print(line, flush=True)
    with LOCK:
        LIVE_LOGS.append(line)
        if len(LIVE_LOGS) > 200:
            del LIVE_LOGS[:-200]


def load_receipts() -> dict[str, Any]:
    if RECEIPTS_PATH.exists():
        try:
            return json.loads(RECEIPTS_PATH.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"uploads": {}}


def save_receipt(key: str, data: dict[str, Any]) -> None:
    with LOCK:
        rec = load_receipts()
        rec.setdefault("uploads", {})[key] = data
        RECEIPTS_PATH.parent.mkdir(parents=True, exist_ok=True)
        RECEIPTS_PATH.write_text(json.dumps(rec, indent=2, ensure_ascii=False), encoding="utf-8")


def write_status_snapshot() -> None:
    snap: dict[str, Any] = {
        "updated_at": dt.datetime.now(IST).isoformat(),
        "port": PORT,
        "slots": {},
        "receipts_count": len(load_receipts().get("uploads", {})),
    }
    for sid, cfg in SLOTS.items():
        tok = cfg["token_targets"][0]
        connected = tok.exists() and tok.stat().st_size > 40
        meta = {}
        if cfg["meta_target"].exists():
            try:
                meta = json.loads(cfg["meta_target"].read_text(encoding="utf-8"))
            except Exception:
                pass
        q = build_queue_for_slot(sid)
        rec = load_receipts().get("uploads", {})
        done = sum(1 for item in q if item["key"] in rec)
        snap["slots"][sid] = {
            "label": cfg["label"],
            "connected": connected,
            "channel_title": meta.get("youtube_title", ""),
            "channel_id": meta.get("youtube_channel_id", ""),
            "queue_total": len(q),
            "uploaded": done,
            "pending": len(q) - done,
            "job": ACTIVE_JOBS.get(sid, "idle"),
        }
    STATUS_PATH.parent.mkdir(parents=True, exist_ok=True)
    STATUS_PATH.write_text(json.dumps(snap, indent=2, ensure_ascii=False), encoding="utf-8")


def clean_text(s: str, max_len: int = 5000) -> str:
    return str(s or "").replace("<", "(").replace(">", ")").strip()[:max_len]


def build_queue_for_slot(slot_id: str) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []

    if slot_id == "neuralvortex":
        # 1. Chat #1 OpusDirector Day 1 (BUILD) — Top priority!
        opus_dirs = [
            ("opus_day1_build", OPUS_ROOT / "opus_website_reel"),
            ("opus_day2_voice", OPUS_ROOT / "opus_voicestudio_reel"),
            ("opus_day3_notes", OPUS_ROOT / "opus_notebooklm_reel"),
            ("opus_day4_agent", OPUS_ROOT / "opus_agent_reel"),
            ("opus_day5_student", OPUS_ROOT / "opus_student_reel"),
        ]
        # Place Day 1 first, then Chat #5 V3 Realistic second, then Days 2-5
        def load_opus(key: str, d: Path) -> dict[str, Any] | None:
            mp4 = d / "video.mp4"
            sj = d / "script.json"
            if not mp4.exists():
                return None
            meta = json.loads(sj.read_text(encoding="utf-8")) if sj.exists() else {}
            kw = str(meta.get("keyword", "FREE")).upper()
            opus_pdfs = {
                "BUILD": "free-ai-website-kit.pdf",
                "VOICE": "voicestudio-free-kit.pdf",
                "NOTES": "notebooklm-study-kit.pdf",
                "AGENT": "free-ai-agent-kit.pdf",
                "STUDENT": "student-free-stack-2026.pdf",
            }
            pdf_link = f"https://neuralvortex-ai.github.io/vault/guides/{opus_pdfs.get(kw, 'mirror-prompts-playbook.pdf')}"
            raw_desc = meta.get("yt_description") or meta.get("ig_caption") or ""
            if pdf_link not in raw_desc:
                raw_desc = f"{raw_desc.strip()}\n\n📄 Free 4-Page PDF Setup Kit: {pdf_link}\n📲 Follow Instagram: https://www.instagram.com/neuralvortex_ai/"
            return {
                "key": f"nv:{key}",
                "slug": d.name,
                "cta_keyword": kw,
                "link": pdf_link,
                "ig_caption": meta.get("ig_caption") or raw_desc[:2000],
                "source": f"Chat #1 OpusDirector ({kw})",
                "mp4": str(mp4),
                "thumb": str(d / "cover.jpg") if (d / "cover.jpg").exists() else None,
                "title": clean_text(meta.get("yt_title") or f"{key} #shorts", 100),
                "description": clean_text(raw_desc, 4900),
                "tags": list(meta.get("yt_tags") or ["free ai tools", "tech shorts hindi", "neuralvortex ai", "shorts"]),
                "comment": f"🔥 Free 4-Page PDF Setup Kit: {pdf_link} — Comment \"{kw}\" below & on Instagram @neuralvortex_ai! 👇🚀",
                "is_short": True,
                "category_id": "28",
                "lang": "hi",
            }

        first = load_opus(*opus_dirs[0])
        if first:
            items.append(first)

        # Chat #5 V3 Realistic Video
        v3_mp4 = VIRAL_ROOT / "UPLOAD_READY" / "01_V3_REALISTIC_Google_AI_Tools_HD.mp4"
        if v3_mp4.exists():
            v3_link = "https://neuralvortex-ai.github.io/vault/guides/google-ai-plus-students.pdf"
            v3_desc = (
                "Google ke 4 OFFICIAL & 100% FREE AI tools jo ₹10,000/mo ke AI subscriptions replace karte hain — ₹0 cost, zero credit card!\n\n"
                "🔗 Official Links:\n"
                "1. Google AI Studio: https://aistudio.google.com\n"
                "2. NotebookLM: https://notebooklm.google.com\n"
                "3. Google Labs: https://labs.google\n"
                "4. Gemini CLI: https://github.com/google-gemini/gemini-cli\n\n"
                f"📄 Free 4-Page PDF Setup Kit: {v3_link}\n"
                "💬 Comment 'GOOGLE' for the direct blueprint!\n"
                "#GoogleAI #FreeAITools #AIHindi #GeminiCLI #NotebookLM #shorts"
            )
            items.append({
                "key": "nv:viral_v3_google_ai",
                "slug": "01_V3_REALISTIC_Google_AI_Tools_HD",
                "cta_keyword": "GOOGLE",
                "link": v3_link,
                "ig_caption": v3_desc,
                "source": "Chat #5 Viral AI Factory (V3 Realistic)",
                "mp4": str(v3_mp4),
                "thumb": str(VIRAL_ROOT / "UPLOAD_READY" / "01_Cover_9x16.jpg") if (VIRAL_ROOT / "UPLOAD_READY" / "01_Cover_9x16.jpg").exists() else None,
                "title": "₹10,000/Month AI Bill → ₹0?! 🤯 4 Secret FREE Google AI Tools #shorts",
                "description": v3_desc,
                "tags": ["Free Google AI Tools", "Google AI Tools 2026", "Free AI Tools Hindi", "Google AI Studio", "NotebookLM", "Gemini CLI", "NeuralVortex AI", "shorts"],
                "comment": f"🔥 Official FREE links + PDF Kit: {v3_link} — Comment 'GOOGLE' below! 👇🚀",
                "is_short": True,
                "category_id": "28",
                "lang": "hi",
            })

        # Chat #1 OpusDirector Days 2-5
        for k, d in opus_dirs[1:]:
            it = load_opus(k, d)
            if it:
                items.append(it)

        # Chat #3 Studio Editorial, CinemaLong 16:9 Documentary & Harmis Shorts (all with rich SEO metadata)
        vault_base = "https://neuralvortex-ai.github.io/vault/"
        harmis_catalog = [
            ("2026-11-22_deepfake-heist-documentary", False, "DEEPFAKE", f"{vault_base}guides/deepfake-heist-defense.pdf"),
            ("2026-11-22_deepfake-heist-reel", True, "DEEPFAKE", f"{vault_base}guides/deepfake-heist-defense.pdf"),
            ("2026-11-22_mirror-prompt-editorial", True, "AI", f"{vault_base}guides/mirror-prompts-playbook.pdf"),
            ("2026-11-22_upi-scam-shield-editorial", True, "SCAM", f"{vault_base}guides/upi-scam-shield.pdf"),
            ("2026-11-24_ai-voice-clone-scam-editorial", True, "SAFE", f"{vault_base}guides/ai-voice-scam-shield.pdf"),
            ("2026-11-25_free-student-stack-editorial", True, "FREE", f"{vault_base}guides/student-free-stack-2026.pdf"),
            ("2026-11-26_whatsapp-sanchar-shield-editorial", True, "HACK", f"{vault_base}guides/phone-sim-shield-2026.pdf"),
            ("2026-11-20_student-pack-story", True, "STUDENT", f"{vault_base}guides/github-student-pack.pdf"),
            ("2026-11-21_digital-arrest-scam", True, "ANYTHING", f"{vault_base}guides/digital-arrest-scam.pdf"),
            ("2026-11-21_google-ai-plus-students", True, "GOOGLE", f"{vault_base}guides/google-ai-plus-students.pdf"),
            ("2026-11-21_android-theft-protection", True, "ANDROID", f"{vault_base}guides/android-theft-protection.pdf"),
            ("2026-11-21_yuva-ai-certificate", True, "YUVA", f"{vault_base}guides/yuva-ai-certificate.pdf"),
            ("2026-11-21_oracle-free-tier-halved", True, "ORACLE", f"{vault_base}guides/oracle-free-tier-2026.pdf"),
        ]
        for slug, is_short_flag, default_kw, guide_link in harmis_catalog:
            d = HARMIS_ROOT / "output" / slug
            mp4 = d / "video.mp4"
            if not mp4.exists():
                continue
            sj = d / "script.json"
            meta = json.loads(sj.read_text(encoding="utf-8-sig")) if sj.exists() else {}
            kw = str(meta.get("keyword") or default_kw).upper()
            title = meta.get("yt_title") or meta.get("title") or slug.replace("-", " ").title()
            if is_short_flag and "#shorts" not in title.lower():
                title = title[:91] + " #shorts"
            raw_desc = meta.get("yt_description") or meta.get("ig_caption") or title
            if guide_link not in raw_desc:
                raw_desc = (
                    f"{raw_desc.strip()}\n\n"
                    f"📄 Free Step-by-Step PDF Guide: {guide_link}\n"
                    f"📲 Daily Free AI Tools & Blueprints: https://www.instagram.com/neuralvortex_ai/\n"
                    f"💬 Comment \"{kw}\" for the direct setup kit!"
                )
            items.append({
                "key": f"nv:harmis_{slug}",
                "slug": slug,
                "cta_keyword": kw,
                "link": guide_link,
                "ig_caption": meta.get("ig_caption") or raw_desc[:2000],
                "source": f"Project Harmis ({slug})",
                "mp4": str(mp4),
                "thumb": str(d / "cover.jpg") if (d / "cover.jpg").exists() else None,
                "title": clean_text(title, 100),
                "description": clean_text(raw_desc, 4900),
                "tags": list(meta.get("tags") or meta.get("yt_tags") or ["free ai tools", "tech hindi", "neuralvortex ai", "shorts"]),
                "comment": f"🔥 Free Step-by-Step PDF Guide: {guide_link} — Comment \"{kw}\" below or on Instagram @neuralvortex_ai! 👇🚀",
                "is_short": is_short_flag,
                "category_id": "28",
                "lang": "hi",
            })

        # Chat #6 Network in1 Offline Ollama Builder Short
        in1_ollama = HARMIS_ROOT / "output" / "network" / "in1_neuralvortex_ai" / "shorts" / "2026-11-22_s4_laptop-par-100-free-offline-ai-age"
        if (in1_ollama / "video.mp4").exists() and (in1_ollama / "meta.json").exists():
            m_in1 = json.loads((in1_ollama / "meta.json").read_text(encoding="utf-8"))
            in1_pdf = f"{vault_base}guides/in1_s4_laptop-par-100-free-offline-ai-age.pdf"
            items.append({
                "key": "nv:in1_offline_ollama",
                "slug": in1_ollama.name,
                "cta_keyword": "AI",
                "link": in1_pdf,
                "ig_caption": m_in1.get("ig_caption") or m_in1.get("description") or "",
                "source": "Network in1 (Offline Ollama)",
                "mp4": str(in1_ollama / "video.mp4"),
                "thumb": str(in1_ollama / "cover_9x16.jpg") if (in1_ollama / "cover_9x16.jpg").exists() else None,
                "title": clean_text(m_in1.get("title") or "Bina Internet 100% FREE Offline AI Apne Laptop Par! (Ollama) #shorts", 100),
                "description": clean_text((m_in1.get("description") or "") + f"\n\n📄 Free Guide: {in1_pdf}", 4900),
                "tags": list(m_in1.get("tags") or ["ollama hindi", "offline ai laptop", "free ai tools", "neuralvortex ai", "shorts"]),
                "comment": f"🔥 Offline AI Setup PDF Guide: {in1_pdf} — Comment \"AI\" if you want more local AI builds! 👇🚀",
                "is_short": True,
                "category_id": "28",
                "lang": "hi",
            })

    elif slot_id == "livecut":
        # Chat #4 Stream Clip Factory (read from clips.db + UPLOAD_READY)
        db_path = CLIP_ROOT / "clips.db"
        seen_paths: set[str] = set()
        if db_path.exists():
            conn = sqlite3.connect(str(db_path))
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                "SELECT * FROM clips WHERE status != 'uploaded' ORDER BY viral_score DESC, id ASC"
            ).fetchall()
            conn.close()
            for r in rows:
                uid = r["clip_uid"]
                ur_dir = CLIP_ROOT / "UPLOAD_READY" / uid
                mp4 = ur_dir / "short.mp4"
                if not mp4.exists():
                    mp4 = Path(r["mp4_path"] or "")
                if not mp4.exists() or mp4.stat().st_size < 100_000:
                    continue
                meta_p = ur_dir / "meta.json"
                meta = json.loads(meta_p.read_text(encoding="utf-8")) if meta_p.exists() else {}
                title = meta.get("youtube_title") or r["title"] or f"{r['creator_name']} Viral Moment #Shorts"
                desc = meta.get("description") or f"{title}\n\nOriginal Creator: {r['creator_name']}\nTransformative commentary & highlight edit.\n#Shorts #IndianGaming #LiveCutVerdict"
                tags = list(meta.get("tags") or ["indian gaming", "shorts", "livecut verdict", r["creator_id"]])
                thumb = ur_dir / "thumb_16x9.jpg"
                if not thumb.exists():
                    thumb = ur_dir / "cover_9x16.jpg"
                seen_paths.add(str(mp4.resolve()))
                items.append({
                    "key": f"lc:{uid}",
                    "clip_uid": uid,
                    "source": f"Chat #4 Stream Clip Factory ({r['creator_name']})",
                    "mp4": str(mp4),
                    "thumb": str(thumb) if thumb.exists() else None,
                    "title": clean_text(title, 100),
                    "description": clean_text(desc, 4900),
                    "tags": [t[:40] for t in tags[:20]],
                    "comment": f"🔥 Rate this {r['creator_name']} moment 1-10 in comments! Subscribe @LiveCutVerdict for daily best live moments!",
                    "is_short": True,
                    "category_id": str(meta.get("category_id") or "24"),
                    "lang": "hi",
                })

    elif slot_id == "us1":
        # Chat #2 Paint History Flagship Documentary FIRST!
        ph_dir = HARMIS_ROOT / "output" / "paint_history" / "2026-11-22_en_why-ancient-humans-had-perfect-teeth"
        mp4 = ph_dir / "video.mp4"
        if mp4.exists():
            meta = json.loads((ph_dir / "meta.json").read_text(encoding="utf-8"))
            items.append({
                "key": "us1:paint_history_ancient_teeth",
                "source": "Chat #2 Paint History Documentary (Ancient Teeth)",
                "mp4": str(mp4),
                "thumb": str(ph_dir / "thumbnail.jpg") if (ph_dir / "thumbnail.jpg").exists() else None,
                "srt": str(ph_dir / "captions.srt") if (ph_dir / "captions.srt").exists() else None,
                "title": clean_text(meta["yt_title"], 100),
                "description": clean_text(meta["yt_description"], 4900),
                "tags": list(meta.get("yt_tags") or []),
                "comment": meta.get("pinned_comment", ""),
                "is_short": False,
                "category_id": "27",
                "lang": "en",
            })
        # Chat #6 us1 Day-1 Shorts from day1_first3_manifest.json
        man = HARMIS_ROOT / "output" / "network" / "day1_first3_manifest.json"
        if man.exists():
            for entry in json.loads(man.read_text(encoding="utf-8")):
                if entry.get("alias") == "us1" and entry.get("qa_passed"):
                    ed = Path(entry["dir"])
                    mp = ed / "video.mp4"
                    mp_meta = ed / "meta.json"
                    if mp.exists() and mp_meta.exists():
                        m = json.loads(mp_meta.read_text(encoding="utf-8"))
                        items.append({
                            "key": f"us1:net_{ed.name}",
                            "source": f"Chat #6 Network us1 ({entry.get('kind')})",
                            "mp4": str(mp),
                            "thumb": str(ed / "thumbnail.jpg") if (ed / "thumbnail.jpg").exists() else None,
                            "title": clean_text(m.get("title") or ed.name, 100),
                            "description": clean_text(m.get("description") or "", 4900),
                            "tags": list(m.get("tags") or ["ancient humans", "human evolution", "shorts"]),
                            "comment": "",
                            "is_short": bool(m.get("is_short", str(entry.get("kind", "")).startswith("short"))),
                            "category_id": str(m.get("category_id") or "27"),
                            "lang": "en",
                        })

    elif slot_id == "us5":
        man = HARMIS_ROOT / "output" / "network" / "day1_first3_manifest.json"
        if man.exists():
            for entry in json.loads(man.read_text(encoding="utf-8")):
                if entry.get("alias") == "us5" and entry.get("qa_passed"):
                    ed = Path(entry["dir"])
                    mp = ed / "video.mp4"
                    mp_meta = ed / "meta.json"
                    if mp.exists() and mp_meta.exists():
                        m = json.loads(mp_meta.read_text(encoding="utf-8"))
                        items.append({
                            "key": f"us5:net_{ed.name}",
                            "source": f"Chat #6 Network us5 ({entry.get('kind')})",
                            "mp4": str(mp),
                            "thumb": str(ed / "thumbnail.jpg") if (ed / "thumbnail.jpg").exists() else None,
                            "title": clean_text(m.get("title") or ed.name, 100),
                            "description": clean_text(m.get("description") or "", 4900),
                            "tags": list(m.get("tags") or ["ai tools", "saas", "cloudflare", "tech"]),
                            "comment": "",
                            "is_short": bool(m.get("is_short", str(entry.get("kind", "")).startswith("short"))),
                            "category_id": str(m.get("category_id") or "28"),
                            "lang": "en",
                        })

    return items


def next_publish_slots_utc(tz_name: str, slots_local: list[str], count: int) -> list[str]:
    tz = get_tz(tz_name)
    now = dt.datetime.now(tz)
    out: list[str] = []
    for day_off in range(0, 14):
        d = (now + dt.timedelta(days=day_off)).date()
        for hhmm in slots_local:
            hh, mm = map(int, hhmm.split(":"))
            cand = dt.datetime(d.year, d.month, d.day, hh, mm, tzinfo=tz)
            if cand > now + dt.timedelta(minutes=20):
                out.append(cand.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z"))
                if len(out) >= count:
                    return out
    return out


def make_oauth_url(slot_id: str) -> str:
    verifier = base64.urlsafe_b64encode(secrets.token_bytes(32)).rstrip(b"=").decode("ascii")
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode("ascii")).digest()).rstrip(b"=").decode("ascii")
    nonce = secrets.token_urlsafe(12)
    state = f"{slot_id}:{nonce}"
    with LOCK:
        PKCE_STORE[state] = {"slot_id": slot_id, "verifier": verifier}
    params = {
        "client_id": CLIENT_ID,
        "redirect_uri": REDIRECT_URI,
        "response_type": "code",
        "scope": " ".join(SCOPES),
        "access_type": "offline",
        "prompt": "select_account consent",
        "state": state,
        "code_challenge": challenge,
        "code_challenge_method": "S256",
    }
    return "https://accounts.google.com/o/oauth2/auth?" + urllib.parse.urlencode(params)


def exchange_code_and_save(slot_id: str, code: str, verifier: str) -> dict[str, Any]:
    r = requests.post(
        "https://oauth2.googleapis.com/token",
        data={
            "code": code,
            "client_id": CLIENT_ID,
            "client_secret": CLIENT_SECRET,
            "redirect_uri": REDIRECT_URI,
            "grant_type": "authorization_code",
            "code_verifier": verifier,
        },
        timeout=30,
    )
    if not r.ok:
        raise RuntimeError(f"Token exchange failed ({r.status_code}): {r.text}")
    tok_resp = r.json()
    expiry = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(seconds=int(tok_resp.get("expires_in", 3600)))).strftime("%Y-%m-%dT%H:%M:%SZ")
    authorized_json = {
        "token": tok_resp["access_token"],
        "refresh_token": tok_resp.get("refresh_token", ""),
        "token_uri": "https://oauth2.googleapis.com/token",
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
        "scopes": SCOPES,
        "universe_domain": "googleapis.com",
        "account": "",
        "expiry": expiry,
    }

    cfg = SLOTS[slot_id]
    payload = json.dumps(authorized_json, indent=2)
    for target in cfg["token_targets"]:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(payload, encoding="utf-8")
        log_msg(f"[{slot_id}] Saved token -> {target}")

    # Verify channel via YouTube API
    creds = Credentials.from_authorized_user_info(authorized_json, SCOPES)
    yt = build("youtube", "v3", credentials=creds)
    resp = yt.channels().list(part="snippet,statistics", mine=True).execute()
    items = resp.get("items") or []
    ch_info: dict[str, Any] = {
        "slot_id": slot_id,
        "authorized_at": dt.datetime.now(dt.timezone.utc).isoformat(),
    }
    if items:
        it = items[0]
        ch_info.update({
            "youtube_channel_id": it["id"],
            "youtube_title": it["snippet"].get("title", ""),
            "custom_url": it["snippet"].get("customUrl", ""),
            "subscribers": it.get("statistics", {}).get("subscriberCount", "0"),
            "videos": it.get("statistics", {}).get("videoCount", "0"),
        })
    cfg["meta_target"].parent.mkdir(parents=True, exist_ok=True)
    cfg["meta_target"].write_text(json.dumps(ch_info, indent=2), encoding="utf-8")
    log_msg(f"[{slot_id}] Connected YouTube channel: {ch_info.get('youtube_title')} ({ch_info.get('youtube_channel_id')})")
    write_status_snapshot()
    return ch_info


def get_yt_service_for_slot(slot_id: str):
    tok_path = SLOTS[slot_id]["token_targets"][0]
    if not tok_path.exists():
        raise FileNotFoundError(f"Token missing for {slot_id}: {tok_path}")
    creds = Credentials.from_authorized_user_file(str(tok_path), SCOPES)
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
        refreshed = creds.to_json()
        for t in SLOTS[slot_id]["token_targets"]:
            t.parent.mkdir(parents=True, exist_ok=True)
            t.write_text(refreshed, encoding="utf-8")
    return build("youtube", "v3", credentials=creds)


def run_upload_wave(slot_id: str, limit: int = 2) -> list[dict[str, Any]]:
    with LOCK:
        if ACTIVE_JOBS.get(slot_id) == "running":
            log_msg(f"[{slot_id}] Upload job already running, skipping duplicate trigger.")
            return []
        ACTIVE_JOBS[slot_id] = "running"
    write_status_snapshot()

    results: list[dict[str, Any]] = []
    try:
        cfg = SLOTS[slot_id]
        yt = get_yt_service_for_slot(slot_id)
        queue = build_queue_for_slot(slot_id)
        receipts = load_receipts().get("uploads", {})
        pending = [it for it in queue if it["key"] not in receipts]
        if not pending:
            log_msg(f"[{slot_id}] All {len(queue)} queued videos are already uploaded!")
            return []

        batch = pending[:limit]
        sched_slots = next_publish_slots_utc(cfg["tz"], cfg["slots_local"], len(batch))
        already_has_live = any(k.startswith(f"{slot_id[:2]}:") or (slot_id == "neuralvortex" and k.startswith("nv:")) or (slot_id == "livecut" and k.startswith("lc:")) or k.startswith(f"{slot_id}:") for k in receipts)

        for idx, item in enumerate(batch):
            mp4 = Path(item["mp4"])
            if not mp4.exists():
                log_msg(f"[{slot_id}] SKIP missing file: {mp4}")
                continue
            publish_now = (idx == 0 and not already_has_live)
            status_obj: dict[str, Any] = {
                "privacyStatus": "public" if publish_now else "private",
                "selfDeclaredMadeForKids": False,
            }
            publish_at = None
            if not publish_now:
                publish_at = sched_slots[min(idx, len(sched_slots) - 1)]
                status_obj["publishAt"] = publish_at

            body = {
                "snippet": {
                    "title": item["title"][:100],
                    "description": item["description"][:4900],
                    "tags": [str(t)[:40] for t in (item.get("tags") or [])[:20]],
                    "categoryId": str(item.get("category_id") or cfg["default_cat"]),
                    "defaultLanguage": item.get("lang") or cfg["default_lang"],
                    "defaultAudioLanguage": item.get("lang") or cfg["default_lang"],
                },
                "status": status_obj,
            }
            log_msg(f"[{slot_id}] Uploading ({idx+1}/{len(batch)}) [{'PUBLIC NOW' if publish_now else f'SCHEDULED {publish_at}'}]: {item['title']}")
            req = yt.videos().insert(
                part="snippet,status",
                body=body,
                media_body=MediaFileUpload(str(mp4), mimetype="video/mp4", chunksize=8 * 1024 * 1024, resumable=True),
            )
            resp = None
            while resp is None:
                _, resp = req.next_chunk()
            vid = resp["id"]
            actual_privacy = resp.get("status", {}).get("privacyStatus", status_obj["privacyStatus"])
            url = f"https://youtube.com/shorts/{vid}" if item.get("is_short") else f"https://www.youtube.com/watch?v={vid}"
            log_msg(f"[{slot_id}] UPLOADED OK -> {url} (actual_privacy={actual_privacy})")

            # Custom thumbnail (best-effort)
            thumb_ok = False
            if item.get("thumb") and Path(item["thumb"]).exists():
                try:
                    yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(item["thumb"])).execute()
                    thumb_ok = True
                except Exception as te:
                    log_msg(f"[{slot_id}] Thumbnail skipped: {str(te)[:120]}")

            # First CTA comment (best-effort, only if public)
            comment_ok = False
            if item.get("comment") and actual_privacy == "public":
                try:
                    yt.commentThreads().insert(
                        part="snippet",
                        body={"snippet": {"videoId": vid, "topLevelComment": {"snippet": {"textOriginal": item["comment"]}}}},
                    ).execute()
                    comment_ok = True
                except Exception as ce:
                    log_msg(f"[{slot_id}] First comment skipped: {str(ce)[:120]}")

            rec_entry = {
                "slot_id": slot_id,
                "key": item["key"],
                "source": item["source"],
                "title": item["title"],
                "video_id": vid,
                "url": url,
                "studio_url": f"https://studio.youtube.com/video/{vid}/edit",
                "requested_privacy": status_obj["privacyStatus"],
                "actual_privacy": actual_privacy,
                "publish_at": publish_at,
                "thumbnail_set": thumb_ok,
                "comment_posted": comment_ok,
                "uploaded_at": dt.datetime.now(IST).isoformat(),
            }
            save_receipt(item["key"], rec_entry)
            results.append(rec_entry)

            # Update clips.db if livecut
            if slot_id == "livecut" and item.get("clip_uid"):
                try:
                    conn = sqlite3.connect(str(CLIP_ROOT / "clips.db"))
                    conn.execute(
                        "UPDATE clips SET youtube_video_id=?, scheduled_publish_at=?, status='uploaded' WHERE clip_uid=?",
                        (vid, publish_at or "public_now", item["clip_uid"]),
                    )
                    conn.commit()
                    conn.close()
                except Exception as dbe:
                    log_msg(f"[{slot_id}] clips.db update warn: {dbe}")

            # Log to Project Harmis production_log.db (both videos AND posts tables for Comment Bot!)
            if slot_id == "neuralvortex":
                try:
                    conn = sqlite3.connect(str(HARMIS_ROOT / "production_log.db"))
                    conn.execute(
                        "INSERT INTO videos (title, platform, status, timestamp) VALUES (?, 'youtube', ?, ?)",
                        (item["title"], actual_privacy, dt.datetime.now(IST).strftime("%Y-%m-%d %H:%M:%S")),
                    )
                    slug_val = item.get("slug") or item["key"].split(":", 1)[-1]
                    kw_val = item.get("cta_keyword") or "AI"
                    link_val = item.get("link") or "https://neuralvortex-ai.github.io/vault/"
                    dm_val = f"🎁 {item['title']}\n\n🔗 Free PDF Guide: {{link}}\nFollow @neuralvortex_ai for daily free AI tools 🚀"
                    conn.execute(
                        "INSERT INTO posts (slug, platform, remote_id, cta_keyword, dm_message, link, meta) VALUES (?, 'youtube', ?, ?, ?, ?, ?)",
                        (slug_val, vid, kw_val, dm_val, link_val, json.dumps({"title": item["title"], "publish_at": publish_at})),
                    )
                    conn.commit()
                    conn.close()
                except Exception as dbe:
                    log_msg(f"[neuralvortex] production_log.db warn: {dbe}")

    except HttpError as he:
        err_str = str(he)
        if "quotaExceeded" in err_str:
            log_msg(f"[{slot_id}] Daily YouTube API quota (10,000 units = 6 uploads/day) reached. Remaining videos stay queued for tomorrow's auto-run!")
        else:
            log_msg(f"[{slot_id}] YouTube API HttpError: {err_str[:300]}")
    except Exception as e:
        log_msg(f"[{slot_id}] Upload error: {e}")
        traceback.print_exc(limit=3)
    finally:
        with LOCK:
            ACTIVE_JOBS[slot_id] = "idle"
        write_status_snapshot()
    return results


def render_dashboard_html() -> str:
    receipts = load_receipts().get("uploads", {})
    cards = []
    for sid, cfg in SLOTS.items():
        tok = cfg["token_targets"][0]
        connected = tok.exists() and tok.stat().st_size > 40
        meta = {}
        if cfg["meta_target"].exists():
            try:
                meta = json.loads(cfg["meta_target"].read_text(encoding="utf-8"))
            except Exception:
                pass
        q = build_queue_for_slot(sid)
        done = sum(1 for it in q if it["key"] in receipts)
        badge = f'<span style="color:#16a34a;font-weight:700">CONNECTED ({html.escape(meta.get("youtube_title") or "Authorized")})</span>' if connected else '<span style="color:#dc2626;font-weight:700">NEEDS 1-CLICK ALLOW</span>'
        job_state = ACTIVE_JOBS.get(sid, "idle")
        action_btn = (
            f'<a href="/upload/{sid}?limit=2" style="background:#2563eb;color:#fff;padding:10px 16px;border-radius:8px;text-decoration:none;font-weight:600;margin-right:8px">Upload Next 2 Now</a>'
            f'<a href="/upload/{sid}?limit=6" style="background:#0f766e;color:#fff;padding:10px 16px;border-radius:8px;text-decoration:none;font-weight:600;margin-right:8px">Upload Full Wave (6)</a>'
            f'<a href="/auth/{sid}?pop=1" style="background:#475569;color:#fff;padding:10px 14px;border-radius:8px;text-decoration:none;font-size:13px">Re-Connect Channel</a>'
        ) if connected else (
            f'<a href="/auth/{sid}?pop=1" style="background:#dc2626;color:#fff;padding:12px 20px;border-radius:8px;text-decoration:none;font-weight:700;display:inline-block">1-Click Connect & Auto-Upload Now &rarr;</a>'
        )
        cards.append(f"""
        <div style="border:1px solid #e2e8f0;border-radius:12px;padding:18px;margin-bottom:16px;background:#fff">
          <div style="display:flex;justify-content:space-between;align-items:center">
            <h2 style="margin:0;font-size:18px">{html.escape(cfg['label'])}</h2>
            <div>{badge}</div>
          </div>
          <p style="color:#475569;margin:6px 0 10px 0;font-size:14px">{html.escape(cfg['chats'])}</p>
          <p style="margin:0 0 14px 0;font-size:14px"><b>Queue:</b> {done}/{len(q)} uploaded | <b>Pending:</b> {len(q)-done} | <b>Job:</b> {html.escape(job_state)}</p>
          <div>{action_btn}</div>
        </div>
        """)

    # Instagram Trial Reels & Auto-DM Status Card
    fresh_env = load_env(HARMIS_ROOT / ".env")
    ig_connected = bool(fresh_env.get("IG_USER_ID") and fresh_env.get("IG_ACCESS_TOKEN"))
    ig_badge = '<span style="color:#16a34a;font-weight:700">CONNECTED (Trial Reels + 30m Auto-DM Active)</span>' if ig_connected else '<span style="color:#d97706;font-weight:700">WEB LIVE (3 Reels Posted) — Paste Graph Token for Auto Trial Reels + Auto-DM</span>'
    ig_controls = (
        '<a href="/upload-ig" style="background:#db2777;color:#fff;padding:10px 16px;border-radius:8px;text-decoration:none;font-weight:600;display:inline-block">Publish Next Trial Reel Now &rarr;</a>'
    ) if ig_connected else (
        '<form method="POST" action="/auth-ig" style="display:flex;gap:8px;flex-wrap:wrap;margin-top:8px">'
        '<input name="ig_user_id" placeholder="IG_USER_ID (e.g. 1784...)" required style="padding:8px 10px;border:1px solid #cbd5e1;border-radius:6px;width:210px">'
        '<input name="ig_access_token" type="password" placeholder="60-Day Long-Lived IG_ACCESS_TOKEN" required style="padding:8px 10px;border:1px solid #cbd5e1;border-radius:6px;flex:1;min-width:240px">'
        '<button type="submit" style="background:#db2777;color:#fff;border:none;padding:8px 16px;border-radius:6px;font-weight:700;cursor:pointer">Save &amp; Auto-Publish Trial Reel</button>'
        '</form>'
    )
    cards.append(f"""
        <div style="border:1px solid #fbcfe8;border-radius:12px;padding:18px;margin-bottom:16px;background:#fff1f2">
          <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px">
            <h2 style="margin:0;font-size:18px">Instagram Trial Reels &amp; Auto-DM (@neuralvortex_ai)</h2>
            <div>{ig_badge}</div>
          </div>
          <p style="color:#475569;margin:6px 0 10px 0;font-size:14px">Already Live: Student Pack (Df-MTKxuGHo), Digital Arrest (DgCP0jyOIGP), Mirror Prompts (DgCZbyVODBQ) | Pending Queue: 16 Reels (Trial Mode SS_PERFORMANCE)</p>
          <div>{ig_controls}</div>
        </div>
    """)

    rec_rows = []
    for k, r in reversed(list(receipts.items())):
        rec_rows.append(
            f"<tr><td>{html.escape(r.get('slot_id',''))}</td>"
            f"<td>{html.escape(r.get('title',''))}</td>"
            f"<td><a href='{html.escape(r.get('url',''))}' target='_blank'>{html.escape(r.get('url',''))}</a></td>"
            f"<td>{html.escape(r.get('actual_privacy',''))}</td>"
            f"<td>{html.escape(str(r.get('publish_at') or 'NOW'))}</td></tr>"
        )
    logs_html = "<br>".join(html.escape(l) for l in LIVE_LOGS[-30:])

    return f"""<!doctype html>
<html><head><meta charset="utf-8"><title>Master YouTube Upload Hub (All 6 Chats)</title>
<meta http-equiv="refresh" content="8">
<style>body{{font-family:system-ui,sans-serif;background:#f8fafc;color:#0f172a;max-width:960px;margin:24px auto;padding:0 16px}}
table{{width:100%;border-collapse:collapse;background:#fff;border-radius:10px;overflow:hidden}}
th,td{{padding:10px;border-bottom:1px solid #e2e8f0;text-align:left;font-size:13px}}</style>
</head><body>
<h1>Master YouTube OAuth & Auto-Upload Hub (All 6 Chats Unified)</h1>
<p style="color:#334155">1-Click Connect saves your official Google OAuth refresh token across <b>all repos</b> and starts uploading immediately (2 flagship videos per channel first so all channels go live within Google's free 6-uploads/day quota). Local n8n is also live at <a href="http://localhost:5678" target="_blank">http://localhost:5678</a>.</p>
{''.join(cards)}
<h3>Uploaded Videos ({len(receipts)})</h3>
<table><tr><th>Slot</th><th>Title</th><th>Live Link</th><th>Privacy</th><th>Schedule</th></tr>{''.join(rec_rows) or '<tr><td colspan=5>No videos uploaded yet — click 1-Click Connect above!</td></tr>'}</table>
<h3>Live Activity Log</h3>
<div style="background:#0f172a;color:#e2e8f0;padding:14px;border-radius:10px;font-family:monospace;font-size:12px;line-height:1.5">{logs_html or 'Waiting for 1-click OAuth Allow...'}</div>
</body></html>"""


class HubHandler(http.server.BaseHTTPRequestHandler):
    def log_message(self, format: str, *args: Any) -> None:
        pass

    def _send(self, code: int, body: str, content_type: str = "text/html; charset=utf-8") -> None:
        raw = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"
        qs = urllib.parse.parse_qs(parsed.query)

        if path == "/" and ("code" not in qs and "error" not in qs):
            self._send(200, render_dashboard_html())
            return

        if path == "/status":
            write_status_snapshot()
            self._send(200, STATUS_PATH.read_text(encoding="utf-8"), "application/json")
            return

        if path.startswith("/auth/"):
            slot_id = path.split("/auth/", 1)[1].strip()
            if slot_id not in SLOTS:
                self._send(404, f"Unknown slot: {slot_id}")
                return
            url = make_oauth_url(slot_id)
            ua = (self.headers.get("User-Agent") or "").lower()
            if "electron" in ua or (qs.get("pop") or [""])[0] == "1":
                log_msg(f"[{slot_id}] Popping Google OAuth in real desktop Chrome (IDE webview blocks accounts.google.com)...")
                try:
                    chrome_paths = [
                        Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
                        Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
                    ]
                    chrome_exe = next((p for p in chrome_paths if p.exists()), None)
                    if chrome_exe:
                        import subprocess as _sp
                        _sp.Popen([str(chrome_exe), url])
                    else:
                        os.startfile(url)  # type: ignore[attr-defined]
                except Exception as pop_err:
                    log_msg(f"[{slot_id}] Browser pop warn: {pop_err}")
                self._send(
                    200,
                    f"<html><head><meta http-equiv='refresh' content='6;url=/'></head>"
                    f"<body style='font-family:system-ui;padding:32px;max-width:680px;margin:auto'>"
                    f"<h2 style='color:#2563eb'>Opened Google Sign-In in Your Real Chrome Browser!</h2>"
                    f"<p>Antigravity's built-in tab blocks <code>accounts.google.com</code>, so we just opened <b>Google Chrome</b> on your Windows taskbar.</p>"
                    f"<ol style='line-height:1.8'><li>Switch to the <b>Google Chrome</b> window that just opened.</li>"
                    f"<li>Pick your <b>{html.escape(SLOTS[slot_id]['label'])}</b> Google account.</li>"
                    f"<li>If Google shows <i>'Google hasn't verified this app'</i>, click <b>Continue</b> &rarr; <b>Select all / Continue</b>.</li></ol>"
                    f"<p>Copy-paste link if Chrome didn't come to front:<br>"
                    f"<input value='{html.escape(url)}' readonly onclick='this.select()' style='width:100%;padding:8px;margin-top:6px;font-size:12px'></p>"
                    f"<p><a href='/'>&larr; Back to Live Hub Dashboard (auto-refreshes)</a></p></body></html>",
                )
                return
            log_msg(f"[{slot_id}] Redirecting user to Google OAuth consent (redirect_uri={REDIRECT_URI})...")
            self.send_response(302)
            self.send_header("Location", url)
            self.end_headers()
            return

        if path in ("/", "/callback") and ("code" in qs or "error" in qs):
            if "error" in qs:
                err = qs["error"][0]
                log_msg(f"OAuth error returned by Google: {err}")
                self._send(400, f"<h2>Google OAuth Error: {html.escape(err)}</h2><p><a href='/'>Back to Hub</a></p>")
                return
            code = (qs.get("code") or [""])[0]
            state = (qs.get("state") or [""])[0]
            with LOCK:
                info = PKCE_STORE.pop(state, None)
            if not code or not info:
                self._send(400, "<h2>Invalid or expired OAuth state.</h2><p><a href='/'>Try again from Hub</a></p>")
                return
            slot_id = info["slot_id"]
            try:
                ch_info = exchange_code_and_save(slot_id, code, info["verifier"])
                def _bg_cloud_sync_and_upload(sid: str, wn: int) -> None:
                    try:
                        sys.path.insert(0, str(HARMIS_ROOT))
                        from harmis.network.auth import sync_github_secrets
                        sync_github_secrets(repo="nkur0016/harmis-viral-factory")
                    except Exception as se:
                        log_msg(f"[{sid}] GitHub secret auto-sync note: {se}")
                    run_upload_wave(sid, wn)
                wave_n = SLOTS[slot_id]["initial_wave"]
                threading.Thread(target=_bg_cloud_sync_and_upload, args=(slot_id, wave_n), daemon=True).start()
                self._send(
                    200,
                    f"<html><head><meta http-equiv='refresh' content='3;url=/'></head><body style='font-family:system-ui;padding:32px'>"
                    f"<h2 style='color:#16a34a'>Connected: {html.escape(ch_info.get('youtube_title') or slot_id)}!</h2>"
                    f"<p>Token saved across all project repos! Auto-uploading the first {wave_n} flagship videos right now...</p>"
                    f"<p><a href='/'>View Live Upload Progress &rarr;</a></p></body></html>",
                )
            except Exception as e:
                log_msg(f"[{slot_id}] OAuth exchange failed: {e}")
                self._send(500, f"<h2>Token Exchange Error</h2><pre>{html.escape(str(e))}</pre><p><a href='/'>Back</a></p>")
            return

        if path.startswith("/upload/"):
            slot_id = path.split("/upload/", 1)[1].strip()
            if slot_id not in SLOTS:
                self._send(404, f"Unknown slot: {slot_id}")
                return
            limit = int((qs.get("limit") or ["2"])[0])
            threading.Thread(target=run_upload_wave, args=(slot_id, limit), daemon=True).start()
            self.send_response(302)
            self.send_header("Location", "/")
            self.end_headers()
            return

        if path == "/upload-ig":
            threading.Thread(target=_run_ig_trial_wave_if_ready, daemon=True).start()
            self.send_response(302)
            self.send_header("Location", "/")
            self.end_headers()
            return

        self._send(404, "Not found")

    def do_POST(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"
        length = int(self.headers.get("Content-Length") or "0")
        raw_body = self.rfile.read(length).decode("utf-8", errors="ignore")
        form = urllib.parse.parse_qs(raw_body)

        if path == "/auth-ig":
            uid = (form.get("ig_user_id") or [""])[0].strip()
            tok = (form.get("ig_access_token") or [""])[0].strip()
            if not (uid and tok):
                self._send(400, "<h2>Missing IG_USER_ID or IG_ACCESS_TOKEN</h2><p><a href='/'>Back</a></p>")
                return
            vr = requests.get(
                "https://graph.facebook.com/v21.0/" + uid,
                params={"fields": "username,followers_count,media_count", "access_token": tok},
                timeout=30,
            )
            if not vr.ok:
                self._send(400, f"<h2>Instagram Token Verification Failed</h2><pre>{html.escape(vr.text[:300])}</pre><p><a href='/'>Back</a></p>")
                return
            prof = vr.json()
            env_p = HARMIS_ROOT / ".env"
            env_txt = env_p.read_text(encoding="utf-8", errors="ignore") if env_p.exists() else ""
            import re as _re
            for k_name, k_val in (("IG_USER_ID", uid), ("IG_ACCESS_TOKEN", tok)):
                if _re.search(rf"^{k_name}=", env_txt, _re.M):
                    env_txt = _re.sub(rf"^{k_name}=.*$", f"{k_name}={k_val}", env_txt, flags=_re.M)
                else:
                    env_txt = env_txt.rstrip() + f"\n{k_name}={k_val}\n"
            env_p.write_text(env_txt, encoding="utf-8")
            ig_sec = HARMIS_ROOT / "secrets" / "ig_in1_neuralvortex_ai.json"
            ig_sec.parent.mkdir(parents=True, exist_ok=True)
            ig_sec.write_text(json.dumps({"ig_user_id": uid, "access_token": tok, "username": prof.get("username", "")}, indent=2), encoding="utf-8")
            log_msg(f"[instagram] Connected @{prof.get('username')} ({prof.get('followers_count', 0)} followers)! Starting Trial Reel upload...")
            threading.Thread(target=_run_ig_trial_wave_if_ready, daemon=True).start()
            self.send_response(302)
            self.send_header("Location", "/")
            self.end_headers()
            return

        self._send(404, "Not found")


import socket


class DualStackHTTPServer(http.server.ThreadingHTTPServer):
    address_family = socket.AF_INET6

    def server_bind(self) -> None:
        self.socket.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 0)
        super().server_bind()


def _mirror_discovered_tokens() -> list[str]:
    """Detect if any external script or .bat saved a YouTube token and mirror it across matching repos."""
    triggered: list[str] = []
    for sid, cfg in SLOTS.items():
        existing = next((p for p in cfg["token_targets"] if p.exists() and p.stat().st_size > 40), None)
        if not existing:
            continue
        raw = existing.read_text(encoding="utf-8", errors="ignore")
        for t in cfg["token_targets"]:
            if not t.exists() or t.stat().st_size < 40:
                t.parent.mkdir(parents=True, exist_ok=True)
                t.write_text(raw, encoding="utf-8")
                log_msg(f"[auto-watcher] Mirrored {sid} token -> {t}")
        triggered.append(sid)
    return triggered


def _run_ig_trial_wave_if_ready() -> None:
    """If IG_USER_ID + IG_ACCESS_TOKEN exist in .env, auto-publish next pending Reel as Trial Reel."""
    fresh_env = load_env(HARMIS_ROOT / ".env")
    uid = (os.getenv("IG_USER_ID") or fresh_env.get("IG_USER_ID") or "").strip()
    tok = (os.getenv("IG_ACCESS_TOKEN") or fresh_env.get("IG_ACCESS_TOKEN") or "").strip()
    if not (uid and tok):
        return
    already_ig_slugs: set[str] = {
        "2026-11-20_student-pack-story",
        "2026-11-21_digital-arrest-scam",
        "2026-11-22_mirror-prompt-editorial",
    }
    try:
        conn = sqlite3.connect(str(HARMIS_ROOT / "production_log.db"))
        for (sl,) in conn.execute("SELECT slug FROM posts WHERE platform='instagram'").fetchall():
            if sl:
                already_ig_slugs.add(str(sl))
        conn.close()
    except Exception:
        pass

    receipts = load_receipts().get("uploads", {})
    q = build_queue_for_slot("neuralvortex")
    for item in q:
        ig_key = f"ig:{item['key']}"
        slug_val = str(item.get("slug") or item["key"].split(":", 1)[-1])
        if ig_key in receipts or slug_val in already_ig_slugs or not item.get("is_short", True):
            continue
        mp4 = Path(item["mp4"])
        if not mp4.exists():
            continue
        try:
            sys.path.insert(0, str(HARMIS_ROOT))
            os.environ["IG_USER_ID"] = uid
            os.environ["IG_ACCESS_TOKEN"] = tok
            from harmis import instagram_api
            log_msg(f"[auto-watcher] Publishing IG Trial Reel: {item['title']}")
            cap = item.get("ig_caption") or item.get("description") or item["title"]
            mid = instagram_api.publish_reel(
                mp4, cap,
                share_to_feed=True, trial=True, graduation_strategy="SS_PERFORMANCE",
            )
            save_receipt(ig_key, {
                "slot_id": "instagram_trial",
                "title": item["title"],
                "media_id": mid,
                "url": "https://www.instagram.com/neuralvortex_ai/",
                "actual_privacy": "trial_reel",
                "publish_at": "NOW",
                "uploaded_at": dt.datetime.now(IST).isoformat(),
            })
            try:
                conn = sqlite3.connect(str(HARMIS_ROOT / "production_log.db"))
                conn.execute(
                    "INSERT INTO videos (title, platform, status, timestamp) VALUES (?, 'instagram', 'published', ?)",
                    (item["title"], dt.datetime.now(IST).strftime("%Y-%m-%d %H:%M:%S")),
                )
                kw_val = item.get("cta_keyword") or "AI"
                link_val = item.get("link") or "https://neuralvortex-ai.github.io/vault/"
                dm_val = f"🎁 {item['title']}\n\n🔗 Free PDF Guide: {{link}}\nFollow @neuralvortex_ai for daily free AI tools 🚀"
                conn.execute(
                    "INSERT INTO posts (slug, platform, remote_id, cta_keyword, dm_message, link, meta) VALUES (?, 'instagram', ?, ?, ?, ?, ?)",
                    (slug_val, str(mid), kw_val, dm_val, link_val, json.dumps({"title": item["title"], "trial": True})),
                )
                conn.commit()
                conn.close()
            except Exception as dbe:
                log_msg(f"[auto-watcher] IG DB log warn: {dbe}")
            log_msg(f"[auto-watcher] IG Trial Reel LIVE: media_id={mid}")
        except Exception as e:
            log_msg(f"[auto-watcher] IG publish warn: {str(e)[:200]}")
        break


def credential_auto_watcher() -> None:
    """Background loop: auto-triggers uploads the instant ANY token or Zernio/Upload-Post/IG key appears."""
    auto_triggered_today: set[str] = set()
    while True:
        try:
            today = dt.datetime.now(IST).strftime("%Y-%m-%d")
            ready_slots = _mirror_discovered_tokens()
            for sid in ready_slots:
                marker = f"{today}:{sid}"
                if marker not in auto_triggered_today:
                    auto_triggered_today.add(marker)
                    log_msg(f"[auto-watcher] Token detected for '{sid}'! Auto-starting wave...")
                    threading.Thread(target=run_upload_wave, args=(sid, SLOTS[sid]["initial_wave"]), daemon=True).start()

            fresh_env = load_env(HARMIS_ROOT / ".env")
            if fresh_env.get("ZERNIO_API_KEY") or fresh_env.get("UPLOAD_POST_API_KEY"):
                zmarker = f"{today}:unified_api"
                if zmarker not in auto_triggered_today:
                    auto_triggered_today.add(zmarker)
                    log_msg("[auto-watcher] Zernio/Upload-Post key detected in .env! Launching unified publisher...")
                    import subprocess
                    subprocess.Popen(
                        [sys.executable, str(HARMIS_ROOT / "tools" / "zernio_uploadpost_publisher.py"), "--publish", "--limit", "2"],
                        cwd=str(HARMIS_ROOT),
                    )
            if f"{today}:ig_trial" not in auto_triggered_today and fresh_env.get("IG_USER_ID") and fresh_env.get("IG_ACCESS_TOKEN"):
                auto_triggered_today.add(f"{today}:ig_trial")
                threading.Thread(target=_run_ig_trial_wave_if_ready, daemon=True).start()
        except Exception as e:
            log_msg(f"[auto-watcher] loop warn: {str(e)[:160]}")
        time.sleep(30)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-queue", action="store_true", help="Upload pending videos for all already-connected channels (for daily cron)")
    parser.add_argument("--limit", type=int, default=2, help="Max videos per connected channel when running --run-queue")
    args = parser.parse_args()

    if not CLIENT_ID or not CLIENT_SECRET:
        print("ERROR: YOUTUBE_CLIENT_ID / YOUTUBE_CLIENT_SECRET missing in C:\\GAMES\\project harmis\\.env", file=sys.stderr)
        return 1

    if args.run_queue:
        _mirror_discovered_tokens()
        for sid, cfg in SLOTS.items():
            if cfg["token_targets"][0].exists():
                run_upload_wave(sid, limit=args.limit)
        _run_ig_trial_wave_if_ready()
        return 0

    write_status_snapshot()
    threading.Thread(target=credential_auto_watcher, daemon=True).start()
    log_msg(f"Master YouTube Hub (Dual-Stack IPv4+IPv6 + Auto-Watcher) starting on http://localhost:{PORT}/")
    for sid in SLOTS:
        q = build_queue_for_slot(sid)
        log_msg(f"  Slot '{sid}': {len(q)} ready videos queued | Auth URL: http://localhost:{PORT}/auth/{sid}")
    try:
        server: http.server.ThreadingHTTPServer = DualStackHTTPServer(("::", PORT), HubHandler)
    except OSError:
        server = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), HubHandler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

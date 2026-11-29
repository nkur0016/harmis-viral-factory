#!/usr/bin/env python3
"""Unified 11-Channel Master YouTube OAuth + QA + Auto-Upload Hub (Port 8765).

Covers ALL 10 Multi-Region Network Channels (in1..in5 + us1..us5) + @LiveCutVerdict (livecut):
  India (6):
    - in1 (alias: neuralvortex) : NeuralVortex AI (@neuralvortex_ai)
    - in2 : Cyber Shield India
    - in3 : Paisa Blueprint
    - in4 : Bharat Itihas Lab
    - in5 : 3D Vigyan Lab
    - livecut : LiveCut Verdict (@LiveCutVerdict, D:\\stream-clip-factory)
  US High-RPM (5):
    - us1 : Ancient Human Lab (Paint History Docs + ch1_ancient_body)
    - us2 : The Evidence Wall
    - us3 : Blueprint Unpacked
    - us4 : Abyss & Cosmos
    - us5 : AI Systems Lab

Features:
  - Dual-Stack IPv4 + IPv6 listener (http://localhost:8765/ & http://127.0.0.1:8765/)
  - Root loopback Desktop OAuth redirect_uri (http://localhost:8765/)
  - Per-channel / per-region optional GCP OAuth client support (YOUTUBE_CLIENT_ID_<ALIAS/REGION>)
  - Persistent daily_auto_runs.json (never double-fires wave on restart)
  - Graceful handling of BOTH YouTube `quotaExceeded` and per-channel `uploadLimitExceeded`
  - 30-second Background Credential Auto-Watcher (YouTube tokens + Zernio/Upload-Post + IG Trial Reels)
  - Live QA report integration (D:\\Harmis-Autonomous-OS\\ALL_11CH_QA_REPORT.json)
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
import socket
import sqlite3
import subprocess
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
VAULT_ROOT = Path(r"D:\Harmis-Autonomous-OS")
OPUS_ROOT = Path(r"C:\Users\kurve\.gemini\antigravity\brain\0eb9c71c-1c87-40b7-99ea-eed722d37974\scratch")

RECEIPTS_PATH = HARMIS_ROOT / "output" / "master_upload_receipts.json"
STATUS_PATH = HARMIS_ROOT / "output" / "master_hub_status.json"
DAILY_RUNS_PATH = HARMIS_ROOT / "output" / "daily_auto_runs.json"
QA_REPORT_PATH = VAULT_ROOT / "ALL_11CH_QA_REPORT.json"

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


def oauth_client_for_slot(slot_id: str, region: str) -> tuple[str, str]:
    fresh = load_env(HARMIS_ROOT / ".env")
    for suffix in (slot_id.upper(), region.upper()):
        cid = os.getenv(f"YOUTUBE_CLIENT_ID_{suffix}") or fresh.get(f"YOUTUBE_CLIENT_ID_{suffix}", "")
        csec = os.getenv(f"YOUTUBE_CLIENT_SECRET_{suffix}") or fresh.get(f"YOUTUBE_CLIENT_SECRET_{suffix}", "")
        if cid and csec:
            return cid, csec
    return (
        os.getenv("YOUTUBE_CLIENT_ID") or fresh.get("YOUTUBE_CLIENT_ID", CLIENT_ID),
        os.getenv("YOUTUBE_CLIENT_SECRET") or fresh.get("YOUTUBE_CLIENT_SECRET", CLIENT_SECRET),
    )


def load_slots() -> dict[str, dict[str, Any]]:
    slots: dict[str, dict[str, Any]] = {}
    reg_path = HARMIS_ROOT / "channels" / "registry.json"
    registry = json.loads(reg_path.read_text(encoding="utf-8")) if reg_path.exists() else []
    # Put India slots first, then LiveCut, then US slots
    ordered = [c for c in registry if c.get("region") == "IN"] + [c for c in registry if c.get("region") != "IN"]

    for ch in ordered:
        alias = ch["alias"]
        cid = ch["id"]
        reg = ch.get("region", "US")
        tok_targets = [HARMIS_ROOT / ch["token_file"]]
        if alias == "in1":
            tok_targets = [
                HARMIS_ROOT / "secrets" / "youtube_token.json",
                HARMIS_ROOT / "secrets" / "yt_in1_neuralvortex_ai.json",
                VIRAL_ROOT / "secrets" / "youtube_token.json",
            ]
        slots[alias] = {
            "slot_id": alias,
            "channel_id": cid,
            "region": reg,
            "label": f"{ch['name']} ({alias.upper()} · {reg})",
            "niche": ch.get("niche", ""),
            "handles": ", ".join(ch.get("handles") or []),
            "tz": ch.get("timezone", "Asia/Kolkata" if reg == "IN" else "America/New_York"),
            "token_targets": tok_targets,
            "meta_target": HARMIS_ROOT / "channels" / cid / "connected_channel.json",
            "brand_dir": HARMIS_ROOT / "channels" / cid,
            "slots_local": ch.get("publish_slots_local") or (["09:00", "12:30", "17:30", "19:30", "21:00"] if reg == "IN" else ["08:00", "11:00", "14:00", "17:00", "20:00"]),
            "default_lang": ch.get("language", "hi" if reg == "IN" else "en"),
            "default_cat": str(ch.get("category_id") or ("28" if "ai" in cid or "vigyan" in cid else "27")),
            "initial_wave": 2,
        }

    # Add 11th channel: @LiveCutVerdict (Stream Clip Factory)
    slots["livecut"] = {
        "slot_id": "livecut",
        "channel_id": "livecut_verdict",
        "region": "IN",
        "label": "LiveCut Verdict (@LiveCutVerdict · IN)",
        "niche": "Viral Indian & Global Gaming Livestream Highlights (Stream Clip Factory)",
        "handles": "@LiveCutVerdict",
        "tz": "Asia/Kolkata",
        "token_targets": [CLIP_ROOT / "secrets" / "youtube_token.json"],
        "meta_target": CLIP_ROOT / "secrets" / "connected_channel.json",
        "brand_dir": CLIP_ROOT / "brand",
        "slots_local": ["08:00", "10:00", "12:00", "14:00", "16:00", "18:00", "19:30", "21:00", "22:30", "23:45"],
        "default_lang": "hi",
        "default_cat": "24",
        "initial_wave": 2,
    }
    return slots


SLOTS = load_slots()
SLOT_ALIASES = {"neuralvortex": "in1"}

LOCK = threading.Lock()
PKCE_STORE: dict[str, dict[str, str]] = {}
LIVE_LOGS: list[str] = []
ACTIVE_JOBS: dict[str, str] = {}
PAUSED_TODAY: dict[str, str] = {}
BRAND_STATE: dict[str, str] = {}


def _is_duplicate_channel_id(slot_id: str, yt_channel_id: str) -> str | None:
    if not yt_channel_id:
        return None
    for other_sid, other_cfg in SLOTS.items():
        if other_sid == slot_id:
            continue
        mp = other_cfg["meta_target"]
        if mp.exists():
            try:
                om = json.loads(mp.read_text(encoding="utf-8"))
                if om.get("youtube_channel_id") == yt_channel_id:
                    return other_sid
            except Exception:
                pass
    return None


def run_branding_apply(slot_id: str, force: bool = False) -> dict[str, Any]:
    slot_id = canonical_slot(slot_id)
    try:
        mp = SLOTS[slot_id]["meta_target"]
        if not force and mp.exists():
            m = json.loads(mp.read_text(encoding="utf-8"))
            dup = _is_duplicate_channel_id(slot_id, m.get("youtube_channel_id", ""))
            if dup:
                msg = f"Skipped auto-branding: same YouTube channel already linked to '{dup}'"
                BRAND_STATE[slot_id] = msg
                log_msg(f"[{slot_id}] {msg}")
                return {"slot": slot_id, "ok": False, "skipped": msg}
        sys.path.insert(0, str(HARMIS_ROOT / "tools"))
        import apply_channel_branding
        res = apply_channel_branding.apply_branding_to_slot(slot_id)
        if res.get("ok"):
            BRAND_STATE[slot_id] = f"Banner={res.get('banner_applied')} · Bio={res.get('description_len')}ch · {res.get('country')}"
            log_msg(f"[{slot_id}] VIRAL BRANDING APPLIED -> {BRAND_STATE[slot_id]}")
        else:
            BRAND_STATE[slot_id] = str(res.get("error") or res.get("skipped") or "branding_warn")
            log_msg(f"[{slot_id}] Branding note: {BRAND_STATE[slot_id]}")
        return res
    except Exception as e:
        BRAND_STATE[slot_id] = f"err: {str(e)[:90]}"
        log_msg(f"[{slot_id}] Branding error: {e}")
        return {"slot": slot_id, "ok": False, "error": str(e)}


def canonical_slot(slot_id: str) -> str:
    return SLOT_ALIASES.get(slot_id.strip().lower(), slot_id.strip().lower())


def log_msg(msg: str) -> None:
    ts = dt.datetime.now(IST).strftime("%H:%M:%S")
    line = f"[{ts}] {msg}"
    print(line, flush=True)
    with LOCK:
        LIVE_LOGS.append(line)
        if len(LIVE_LOGS) > 250:
            del LIVE_LOGS[:-250]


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


def load_daily_runs() -> dict[str, list[str]]:
    if DAILY_RUNS_PATH.exists():
        try:
            return json.loads(DAILY_RUNS_PATH.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {}


def mark_daily_run(slot_id: str) -> None:
    today = dt.datetime.now(IST).strftime("%Y-%m-%d")
    with LOCK:
        d = load_daily_runs()
        lst = d.setdefault(today, [])
        if slot_id not in lst:
            lst.append(slot_id)
        DAILY_RUNS_PATH.parent.mkdir(parents=True, exist_ok=True)
        DAILY_RUNS_PATH.write_text(json.dumps(d, indent=2), encoding="utf-8")


def has_daily_run_today(slot_id: str) -> bool:
    today = dt.datetime.now(IST).strftime("%Y-%m-%d")
    return slot_id in load_daily_runs().get(today, [])


def load_qa_summary() -> dict[str, Any]:
    if QA_REPORT_PATH.exists():
        try:
            return json.loads(QA_REPORT_PATH.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {}


def clean_text(s: str, max_len: int = 5000) -> str:
    return str(s or "").replace("->", "\u2192").replace("<", "(").replace(">", ")").strip()[:max_len]


def _scan_network_channel_dir(slot_id: str, ch_dir_name: str, default_cat: str, default_lang: str) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    base = HARMIS_ROOT / "output" / "network" / ch_dir_name
    if not base.exists():
        return items
    mp4s = []
    for mp4 in sorted(base.rglob("video.mp4")):
        if "chunks" in mp4.parts or any(p.startswith("chapter_") for p in mp4.parts):
            continue
        if mp4.stat().st_size < 100_000:
            continue
        mp4s.append(mp4)
    # Sort: Shorts first or newest first cleanly; keep Long-Form high priority for US channels
    mp4s.sort(key=lambda p: (0 if ("shorts" not in p.parts and slot_id.startswith("us")) else 1, p.parent.name))
    for mp4 in mp4s:
        ed = mp4.parent
        is_short = "shorts" in mp4.parts
        meta_p = ed / "meta.json"
        meta = json.loads(meta_p.read_text(encoding="utf-8")) if meta_p.exists() else {}
        qa_p = ed / "qa_report.json"
        if qa_p.exists():
            try:
                if json.loads(qa_p.read_text(encoding="utf-8")).get("passed") is False:
                    continue
            except Exception:
                pass
        raw_title = meta.get("title") or meta.get("yt_title") or ed.name.replace("-", " ").title()
        if is_short and "#shorts" not in raw_title.lower():
            raw_title = raw_title[:91] + " #shorts"
        desc = meta.get("description") or meta.get("yt_description") or f"{raw_title}\n\n#shorts"
        thumb = ed / "thumbnail.jpg"
        if not thumb.exists():
            thumb = ed / "cover.jpg"
        items.append({
            "key": f"{slot_id}:net_{ed.name}",
            "source": f"10-Ch Network ({slot_id}/{'short' if is_short else 'long'})",
            "mp4": str(mp4),
            "thumb": str(thumb) if thumb.exists() else None,
            "title": clean_text(raw_title, 100),
            "description": clean_text(desc, 4900),
            "tags": list(meta.get("tags") or meta.get("yt_tags") or [slot_id, "shorts" if is_short else "documentary"]),
            "comment": meta.get("pinned_comment") or meta.get("first_comment") or "",
            "is_short": bool(meta.get("is_short", is_short)),
            "category_id": str(meta.get("category_id") or default_cat),
            "lang": str(meta.get("lang") or default_lang),
        })
    return items


CYBER_SLUGS = {
    "2026-11-21_digital-arrest-scam",
    "2026-11-21_android-theft-protection",
    "2026-11-22_upi-scam-shield-editorial",
    "2026-11-24_ai-voice-clone-scam-editorial",
    "2026-11-26_whatsapp-sanchar-shield-editorial",
}


def build_queue_for_slot(slot_id: str) -> list[dict[str, Any]]:
    slot_id = canonical_slot(slot_id)
    if slot_id not in SLOTS:
        return []
    cfg = SLOTS[slot_id]
    items: list[dict[str, Any]] = []
    seen_mp4s: set[str] = set()

    def add_unique(it: dict[str, Any]) -> None:
        rp = str(Path(it["mp4"]).resolve()).lower()
        if rp not in seen_mp4s:
            seen_mp4s.add(rp)
            items.append(it)

    if slot_id == "in1":
        # 1. OpusDirector 5-Day Pack (preserves existing receipt keys nv:opus_*)
        opus_dirs = [
            ("opus_day1_build", OPUS_ROOT / "opus_website_reel"),
            ("opus_day2_voice", OPUS_ROOT / "opus_voicestudio_reel"),
            ("opus_day3_notes", OPUS_ROOT / "opus_notebooklm_reel"),
            ("opus_day4_agent", OPUS_ROOT / "opus_agent_reel"),
            ("opus_day5_student", OPUS_ROOT / "opus_student_reel"),
        ]

        def load_opus(k: str, d: Path) -> dict[str, Any] | None:
            mp4 = d / "video.mp4"
            if not mp4.exists():
                return None
            sj = d / "script.json"
            meta = json.loads(sj.read_text(encoding="utf-8")) if sj.exists() else {}
            kw = meta.get("keyword", "FREE")
            return {
                "key": f"nv:{k}",
                "source": f"OpusDirector ({kw})",
                "mp4": str(mp4),
                "thumb": str(d / "cover.jpg") if (d / "cover.jpg").exists() else None,
                "title": clean_text(meta.get("yt_title") or f"{k} #shorts", 100),
                "description": clean_text(meta.get("yt_description") or meta.get("ig_caption") or "", 4900),
                "tags": list(meta.get("yt_tags") or ["free ai tools", "tech shorts hindi", "neuralvortex ai", "shorts"]),
                "comment": f'🔥 Comment "{kw}" below & on Instagram @neuralvortex_ai for the FREE 4-page PDF Kit! 👇🚀',
                "is_short": True,
                "category_id": "28",
                "lang": "hi",
            }

        first = load_opus(*opus_dirs[0])
        if first:
            add_unique(first)

        v4_mp4 = VIRAL_ROOT / "UPLOAD_READY" / "01_V4_HUMAN_VOICE_Google_AI_Tools_HD.mp4"
        if v4_mp4.exists():
            add_unique({
                "key": "nv:viral_v4_google_ai",
                "source": "Viral AI Factory (V4 Real Human Voice)",
                "mp4": str(v4_mp4),
                "thumb": str(VIRAL_ROOT / "UPLOAD_READY" / "01_V4_Cover_9x16.jpg") if (VIRAL_ROOT / "UPLOAD_READY" / "01_V4_Cover_9x16.jpg").exists() else None,
                "title": "₹10,000/Month AI Bill → ₹0?! 🤯 4 Secret FREE Google AI Tools #shorts",
                "description": (
                    "Google ke 4 OFFICIAL & 100% FREE AI tools jo ₹10,000/mo ke AI subscriptions replace karte hain — ₹0 cost!\n\n"
                    "📄 Free 4-Page PDF Guide: https://nkur0016.github.io/vault/guides/google-free-ai-tools-2026.pdf\n"
                    "1. Google AI Studio: https://aistudio.google.com\n2. NotebookLM: https://notebooklm.google.com\n"
                    "3. Google Labs: https://labs.google\n4. Gemini CLI: https://github.com/google-gemini/gemini-cli\n\n"
                    "#GoogleAI #FreeAITools #AIHindi #GeminiCLI #NotebookLM #shorts"
                ),
                "tags": ["Free Google AI Tools", "Free AI Tools Hindi", "Google AI Studio", "NotebookLM", "Gemini CLI", "shorts"],
                "comment": "📌 PINNED BACKUP: 1. aistudio.google.com | 2. notebooklm.google.com | 3. labs.google | 4. github.com/google-gemini/gemini-cli — Free PDF: https://nkur0016.github.io/vault/guides/google-free-ai-tools-2026.pdf — Subscribe & Comment 'GOOGLE'! 👇🔥",
                "is_short": True,
                "category_id": "28",
                "lang": "hi",
            })

        for k, d in opus_dirs[1:]:
            it = load_opus(k, d)
            if it:
                add_unique(it)

        # Harmis AI/Tech core videos (non-cyber)
        ho = HARMIS_ROOT / "output"
        for d in sorted(ho.iterdir()):
            if not d.is_dir() or d.name in ("network", "paint_history", "test_render") or d.name in CYBER_SLUGS:
                continue
            mp4 = d / "video.mp4"
            if not mp4.exists() or mp4.stat().st_size < 500_000:
                continue
            if "github-student-pack" in d.name and d.name != "2026-11-20_student-pack-story":
                continue
            sj = d / "script.json"
            meta = json.loads(sj.read_text(encoding="utf-8")) if sj.exists() else {}
            is_doc = "documentary" in d.name
            title = meta.get("yt_title") or meta.get("title") or d.name.replace("-", " ").title()
            if not is_doc and "#shorts" not in title.lower():
                title = title[:91] + " #shorts"
            desc = meta.get("yt_description") or meta.get("caption") or f"{title}\n\nSubscribe @neuralvortex_ai for daily free AI tools! #shorts"
            add_unique({
                "key": f"nv:harmis_{d.name}",
                "source": f"Harmis Core ({d.name})",
                "mp4": str(mp4),
                "thumb": str(d / "cover.jpg") if (d / "cover.jpg").exists() else None,
                "title": clean_text(title, 100),
                "description": clean_text(desc, 4900),
                "tags": list(meta.get("tags") or meta.get("yt_tags") or ["free ai tools", "tech hindi", "neuralvortex ai", "shorts"]),
                "comment": "",
                "is_short": not is_doc,
                "category_id": "28",
                "lang": "hi",
            })

        for it in _scan_network_channel_dir("in1", "in1_neuralvortex_ai", "28", "hi"):
            add_unique(it)

    elif slot_id == "in2":
        # Fresh in2_cyber_shield network Shorts FIRST + Harmis Cyber Shield editorial reels!
        for it in _scan_network_channel_dir("in2", "in2_cyber_shield", "28", "hi"):
            add_unique(it)
        for slug in sorted(CYBER_SLUGS):
            d = HARMIS_ROOT / "output" / slug
            mp4 = d / "video.mp4"
            if not mp4.exists() or mp4.stat().st_size < 500_000:
                continue
            sj = d / "script.json"
            meta = json.loads(sj.read_text(encoding="utf-8")) if sj.exists() else {}
            title = meta.get("yt_title") or meta.get("title") or slug.replace("-", " ").title()
            if "#shorts" not in title.lower():
                title = title[:91] + " #shorts"
            desc = meta.get("yt_description") or meta.get("caption") or f"{title}\n\nCyber Helpline: 1930 | cybercrime.gov.in #CyberSafety #India #shorts"
            add_unique({
                "key": f"in2:core_{slug}",
                "source": f"Cyber Shield Core ({slug})",
                "mp4": str(mp4),
                "thumb": str(d / "cover.jpg") if (d / "cover.jpg").exists() else None,
                "title": clean_text(title, 100),
                "description": clean_text(desc, 4900),
                "tags": list(meta.get("tags") or ["cyber safety india", "upi scam", "digital arrest", "scam alert hindi", "shorts"]),
                "comment": "🚨 National Cybercrime Helpline: 1930 | cybercrime.gov.in — Share this with family to keep them safe!",
                "is_short": True,
                "category_id": "28",
                "lang": "hi",
            })

    elif slot_id == "livecut":
        db_path = CLIP_ROOT / "clips.db"
        if db_path.exists():
            conn = sqlite3.connect(str(db_path))
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                "SELECT * FROM clips WHERE status != 'uploaded' ORDER BY viral_score DESC, id DESC"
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
                desc = meta.get("description") or f"{title}\n\nOriginal Creator: {r['creator_name']}\nTransformative highlight edit.\n#Shorts #IndianGaming #LiveCutVerdict"
                tags = list(meta.get("tags") or ["indian gaming", "shorts", "livecut verdict", r["creator_id"]])
                thumb = ur_dir / "thumb_16x9.jpg"
                if not thumb.exists():
                    thumb = ur_dir / "cover_9x16.jpg"
                add_unique({
                    "key": f"lc:{uid}",
                    "clip_uid": uid,
                    "source": f"Stream Clip Factory ({r['creator_name']})",
                    "mp4": str(mp4),
                    "thumb": str(thumb) if thumb.exists() else None,
                    "title": clean_text(title, 100),
                    "description": clean_text(desc, 4900),
                    "tags": [t[:40] for t in tags[:20]],
                    "comment": f"🔥 Rate this {r['creator_name']} moment 1-10! Subscribe @LiveCutVerdict for daily viral live clips!",
                    "is_short": True,
                    "category_id": str(meta.get("category_id") or "24"),
                    "lang": "hi",
                })
        # Also pick up any extra UPLOAD_READY dirs not in active DB query
        ur_root = CLIP_ROOT / "UPLOAD_READY"
        if ur_root.exists():
            for d in sorted(ur_root.iterdir(), reverse=True):
                mp4 = d / "short.mp4"
                if not d.is_dir() or not mp4.exists() or mp4.stat().st_size < 100_000:
                    continue
                meta_p = d / "meta.json"
                meta = json.loads(meta_p.read_text(encoding="utf-8")) if meta_p.exists() else {}
                title = meta.get("youtube_title") or d.name.replace("_", " ")[:90] + " #Shorts"
                add_unique({
                    "key": f"lc:{d.name}",
                    "clip_uid": d.name,
                    "source": "Stream Clip Factory (UPLOAD_READY)",
                    "mp4": str(mp4),
                    "thumb": str(d / "cover_9x16.jpg") if (d / "cover_9x16.jpg").exists() else None,
                    "title": clean_text(title, 100),
                    "description": clean_text(meta.get("description") or f"{title}\n\n#Shorts #LiveCutVerdict", 4900),
                    "tags": list(meta.get("tags") or ["indian gaming", "shorts", "livecut verdict"])[:20],
                    "comment": "🔥 Subscribe @LiveCutVerdict for daily top live moments!",
                    "is_short": True,
                    "category_id": str(meta.get("category_id") or "24"),
                    "lang": "hi",
                })

    elif slot_id == "us1":
        # Paint History full documentaries FIRST (skip _preview)
        ph_root = HARMIS_ROOT / "output" / "paint_history"
        if ph_root.exists():
            for d in sorted(ph_root.iterdir()):
                if not d.is_dir() or d.name.endswith("_preview"):
                    continue
                mp4 = d / "video.mp4"
                mp_meta = d / "meta.json"
                if mp4.exists() and mp4.stat().st_size > 1_000_000 and mp_meta.exists():
                    meta = json.loads(mp_meta.read_text(encoding="utf-8"))
                    key = "us1:paint_history_ancient_teeth" if "perfect-teeth" in d.name else f"us1:paint_{d.name}"
                    add_unique({
                        "key": key,
                        "source": f"Paint History Doc ({d.name})",
                        "mp4": str(mp4),
                        "thumb": str(d / "thumbnail.jpg") if (d / "thumbnail.jpg").exists() else None,
                        "title": clean_text(meta.get("yt_title") or d.name, 100),
                        "description": clean_text(meta.get("yt_description") or "", 4900),
                        "tags": list(meta.get("yt_tags") or ["ancient humans", "human evolution"]),
                        "comment": meta.get("pinned_comment", ""),
                        "is_short": False,
                        "category_id": "27",
                        "lang": "en",
                    })
        for it in _scan_network_channel_dir("us1", "ch1_ancient_body", "27", "en"):
            add_unique(it)

    else:
        for it in _scan_network_channel_dir(slot_id, cfg["channel_id"], cfg["default_cat"], cfg["default_lang"]):
            add_unique(it)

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
    slot_id = canonical_slot(slot_id)
    cfg = SLOTS[slot_id]
    cid, _ = oauth_client_for_slot(slot_id, cfg["region"])
    verifier = base64.urlsafe_b64encode(secrets.token_bytes(32)).rstrip(b"=").decode("ascii")
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode("ascii")).digest()).rstrip(b"=").decode("ascii")
    nonce = secrets.token_urlsafe(12)
    state = f"{slot_id}:{nonce}"
    with LOCK:
        PKCE_STORE[state] = {"slot_id": slot_id, "verifier": verifier}
    params = {
        "client_id": cid,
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
    slot_id = canonical_slot(slot_id)
    cfg = SLOTS[slot_id]
    cid, csec = oauth_client_for_slot(slot_id, cfg["region"])
    r = requests.post(
        "https://oauth2.googleapis.com/token",
        data={
            "code": code,
            "client_id": cid,
            "client_secret": csec,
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
        "client_id": cid,
        "client_secret": csec,
        "scopes": SCOPES,
        "universe_domain": "googleapis.com",
        "account": "",
        "expiry": expiry,
    }
    payload = json.dumps(authorized_json, indent=2)
    for target in cfg["token_targets"]:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(payload, encoding="utf-8")
        log_msg(f"[{slot_id}] Saved token -> {target}")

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
    slot_id = canonical_slot(slot_id)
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


def write_status_snapshot() -> None:
    qa = load_qa_summary()
    qa_channels = qa.get("channels") or {}
    rec = load_receipts().get("uploads", {})
    snap: dict[str, Any] = {
        "updated_at": dt.datetime.now(IST).isoformat(),
        "port": PORT,
        "total_channels": len(SLOTS),
        "connected_channels": 0,
        "receipts_count": len(rec),
        "slots": {},
    }
    for sid, cfg in SLOTS.items():
        tok = cfg["token_targets"][0]
        connected = tok.exists() and tok.stat().st_size > 40
        if connected:
            snap["connected_channels"] += 1
        meta = {}
        if cfg["meta_target"].exists():
            try:
                meta = json.loads(cfg["meta_target"].read_text(encoding="utf-8"))
            except Exception:
                pass
        q = build_queue_for_slot(sid)
        done = sum(1 for item in q if item["key"] in rec)
        qa_c = qa_channels.get(sid) or {}
        snap["slots"][sid] = {
            "label": cfg["label"],
            "region": cfg["region"],
            "connected": connected,
            "channel_title": meta.get("youtube_title", ""),
            "custom_url": meta.get("custom_url", ""),
            "channel_id": meta.get("youtube_channel_id", ""),
            "queue_total": len(q),
            "uploaded": done,
            "pending": len(q) - done,
            "qa_passed": qa_c.get("passed", 0),
            "qa_checked": qa_c.get("checked", 0),
            "job": PAUSED_TODAY.get(sid) or ACTIVE_JOBS.get(sid, "idle"),
        }
    STATUS_PATH.parent.mkdir(parents=True, exist_ok=True)
    STATUS_PATH.write_text(json.dumps(snap, indent=2, ensure_ascii=False), encoding="utf-8")


def run_upload_wave(slot_id: str, limit: int = 2) -> list[dict[str, Any]]:
    slot_id = canonical_slot(slot_id)
    with LOCK:
        if ACTIVE_JOBS.get(slot_id) == "running":
            log_msg(f"[{slot_id}] Upload job already running, skipping duplicate trigger.")
            return []
        ACTIVE_JOBS[slot_id] = "running"
    mark_daily_run(slot_id)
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
        already_has_live = any(
            (r.get("slot_id") in (slot_id, "neuralvortex" if slot_id == "in1" else slot_id))
            for r in receipts.values()
        )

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

            thumb_ok = False
            if item.get("thumb") and Path(item["thumb"]).exists():
                try:
                    yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(item["thumb"])).execute()
                    thumb_ok = True
                except Exception as te:
                    log_msg(f"[{slot_id}] Thumbnail skipped: {str(te)[:110]}")

            comment_ok = False
            if item.get("comment") and actual_privacy == "public":
                try:
                    yt.commentThreads().insert(
                        part="snippet",
                        body={"snippet": {"videoId": vid, "topLevelComment": {"snippet": {"textOriginal": item["comment"]}}}},
                    ).execute()
                    comment_ok = True
                except Exception as ce:
                    log_msg(f"[{slot_id}] First comment skipped: {str(ce)[:110]}")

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

            if slot_id == "in1":
                try:
                    conn = sqlite3.connect(str(HARMIS_ROOT / "production_log.db"))
                    conn.execute(
                        "INSERT INTO videos (title, platform, status, timestamp) VALUES (?, 'youtube', ?, ?)",
                        (item["title"], actual_privacy, dt.datetime.now(IST).strftime("%Y-%m-%d %H:%M:%S")),
                    )
                    conn.commit()
                    conn.close()
                except Exception:
                    pass

    except HttpError as he:
        err_str = str(he)
        if "uploadLimitExceeded" in err_str:
            PAUSED_TODAY[slot_id] = "24h YouTube channel limit reached (resumes tomorrow)"
            log_msg(f"[{slot_id}] 24h YouTube channel upload limit reached. Paused cleanly until tomorrow (other channels unaffected)!")
        elif "quotaExceeded" in err_str:
            PAUSED_TODAY[slot_id] = "GCP daily quota reached (resumes tomorrow)"
            log_msg(f"[{slot_id}] GCP daily API quota (10,000 units) reached. Remaining videos auto-resume tomorrow!")
        else:
            log_msg(f"[{slot_id}] YouTube API HttpError: {err_str[:280]}")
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
    qa = load_qa_summary()
    qa_channels = qa.get("channels") or {}

    def render_section(title: str, slot_ids: list[str]) -> str:
        cards = []
        for sid in slot_ids:
            cfg = SLOTS[sid]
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
            qa_c = qa_channels.get(sid) or {}
            qa_badge = (
                f'<span style="background:#dcfce7;color:#166534;padding:2px 8px;border-radius:999px;font-size:12px;font-weight:600">QA PASS {qa_c.get("passed",0)}/{qa_c.get("checked",0)}</span>'
                if qa_c.get("checked", 0) > 0
                else '<span style="background:#f1f5f9;color:#475569;padding:2px 8px;border-radius:999px;font-size:12px">QA Pending</span>'
            )
            ch_label = meta.get("custom_url") or meta.get("youtube_title") or "Authorized"
            status_badge = (
                f'<span style="color:#16a34a;font-weight:700">CONNECTED ({html.escape(ch_label)})</span>'
                if connected
                else '<span style="color:#dc2626;font-weight:700">1-CLICK CONNECT NEEDED</span>'
            )
            job_state = PAUSED_TODAY.get(sid) or ACTIVE_JOBS.get(sid, "idle")
            brand_note = BRAND_STATE.get(sid, "")
            action_btn = (
                f'<a href="/upload/{sid}?limit=2" style="background:#2563eb;color:#fff;padding:8px 14px;border-radius:8px;text-decoration:none;font-weight:600;margin-right:8px;font-size:13px">Upload Next 2</a>'
                f'<a href="/upload/{sid}?limit=5" style="background:#0f766e;color:#fff;padding:8px 14px;border-radius:8px;text-decoration:none;font-weight:600;margin-right:8px;font-size:13px">Upload Wave (5)</a>'
                f'<a href="/brand/{sid}" style="background:#7c3aed;color:#fff;padding:8px 14px;border-radius:8px;text-decoration:none;font-weight:600;margin-right:8px;font-size:13px">Apply Viral Banner &amp; Bio</a>'
                f'<a href="/auth/{sid}" style="background:#475569;color:#fff;padding:8px 12px;border-radius:8px;text-decoration:none;font-size:12px">Switch Account</a>'
            ) if connected else (
                f'<a href="/auth/{sid}" style="background:#dc2626;color:#fff;padding:10px 18px;border-radius:8px;text-decoration:none;font-weight:700;display:inline-block;font-size:13px">1-Click Connect, Brand &amp; Auto-Upload &rarr;</a>'
            )
            brand_line = f' | <b>Branding:</b> {html.escape(brand_note)}' if brand_note else ''
            cards.append(f"""
            <div style="border:1px solid #e2e8f0;border-radius:12px;padding:15px;margin-bottom:12px;background:#fff">
              <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap">
                <h3 style="margin:0;font-size:16px">{html.escape(cfg['label'])} {qa_badge}</h3>
                <div style="font-size:13px">{status_badge}</div>
              </div>
              <p style="color:#475569;margin:5px 0 8px 0;font-size:13px">{html.escape(cfg['niche'])} · Handles: <code>{html.escape(cfg['handles'])}</code></p>
              <p style="margin:0 0 11px 0;font-size:13px"><b>Ready Queue:</b> {len(q)} videos | <b>Uploaded:</b> {done} | <b>Pending:</b> {len(q)-done} | <b>State:</b> {html.escape(job_state)}{brand_line}</p>
              <div>{action_btn}</div>
            </div>
            """)
        return f"<h2 style='margin:22px 0 10px 0;font-size:18px;color:#0f172a'>{html.escape(title)}</h2>" + "".join(cards)

    in_slots = [k for k, v in SLOTS.items() if v["region"] == "IN"]
    us_slots = [k for k, v in SLOTS.items() if v["region"] != "IN"]
    connected_cnt = sum(1 for c in SLOTS.values() if c["token_targets"][0].exists() and c["token_targets"][0].stat().st_size > 40)

    rec_rows = []
    for k, r in reversed(list(receipts.items())):
        rec_rows.append(
            f"<tr><td>{html.escape(r.get('slot_id',''))}</td>"
            f"<td>{html.escape(r.get('title',''))}</td>"
            f"<td><a href='{html.escape(r.get('url',''))}' target='_blank'>{html.escape(r.get('url',''))}</a></td>"
            f"<td>{html.escape(r.get('actual_privacy',''))}</td>"
            f"<td>{html.escape(str(r.get('publish_at') or 'PUBLIC NOW'))}</td></tr>"
        )
    logs_html = "<br>".join(html.escape(l) for l in LIVE_LOGS[-35:])

    fresh_env = load_env(HARMIS_ROOT / ".env")
    ig_connected = bool(fresh_env.get("IG_ACCESS_TOKEN") and fresh_env.get("IG_USER_ID"))
    verify_tok_file = HARMIS_ROOT / "secrets" / "ig_webhook_verify.txt"
    ig_verify_tok = verify_tok_file.read_text(encoding="utf-8").strip() if verify_tok_file.exists() else "Auto-generated on sync"
    ig_badge = (
        '<span style="color:#16a34a;font-weight:700">24/7 CLOUD LIVE (@neuralvortex_ai)</span>'
        if ig_connected
        else '<span style="color:#dc2626;font-weight:700">PASTE TOKEN ONCE TO ACTIVATE 24/7 AUTO-DM</span>'
    )
    ig_card_html = f"""
    <div style="border:2px solid #6366f1;border-radius:14px;padding:16px;margin:14px 0 20px 0;background:#eef2ff">
      <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px">
        <h2 style="margin:0;font-size:17px;color:#1e1b4b">Instagram 24/7 Cloud Auto-Comment + Follow-Gated Auto-DM (Zero Laptop)</h2>
        <div>{ig_badge}</div>
      </div>
      <p style="margin:6px 0 10px 0;font-size:13px;color:#312e81">
        Cloudflare Edge Worker: <code>https://neuralvortex-ig-bot.nkur-harmis.workers.dev/</code> (2-Min Cron LIVE + &lt;1s Webhook Ready · Verify Token: <code>{html.escape(ig_verify_tok)}</code>)
      </p>
      <form method="POST" action="/connect-instagram" style="display:flex;gap:8px;flex-wrap:wrap;align-items:center">
        <input name="ig_token" type="password" placeholder="Paste Instagram Graph Access Token (IG... or EAA...) — User ID auto-detected!" required style="flex:1;min-width:280px;padding:9px 12px;border-radius:8px;border:1px solid #818cf8;font-size:13px">
        <input name="ig_user_id" type="text" placeholder="Optional IG_USER_ID (auto-discovered if blank)" style="width:230px;padding:9px 12px;border-radius:8px;border:1px solid #cbd5e1;font-size:13px">
        <button type="submit" style="background:#4f46e5;color:#fff;padding:9px 18px;border:0;border-radius:8px;font-weight:700;cursor:pointer;font-size:13px">Activate 24/7 Cloud IG + Sync All &rarr;</button>
        <a href="https://developers.facebook.com/tools/explorer/" target="_blank" style="background:#fff;color:#312e81;border:1px solid #818cf8;padding:8px 12px;border-radius:8px;text-decoration:none;font-size:12px;font-weight:600">Open Meta Token Explorer &nearr;</a>
      </form>
    </div>
    """

    return f"""<!doctype html>
<html><head><meta charset="utf-8"><title>Harmis 11-Channel Master Auto-Upload Hub</title>
<meta http-equiv="refresh" content="25">
<style>body{{font-family:system-ui,sans-serif;background:#f8fafc;color:#0f172a;max-width:1040px;margin:20px auto;padding:0 16px}}
table{{width:100%;border-collapse:collapse;background:#fff;border-radius:10px;overflow:hidden;border:1px solid #e2e8f0}}
th,td{{padding:9px 10px;border-bottom:1px solid #e2e8f0;text-align:left;font-size:13px}}
th{{background:#f1f5f9}}</style>
</head><body>
<h1 style="margin-bottom:6px">Harmis 11-Channel Master Auto-Upload &amp; 24/7 Cloud Auto-Reply Hub</h1>
<p style="color:#334155;margin-top:0;font-size:14px">
  <b>Connected YouTube:</b> {connected_cnt}/{len(SLOTS)} channels · <b>Cloudflare 24/7 Bot:</b> <a href="https://neuralvortex-ig-bot.nkur-harmis.workers.dev/health" target="_blank">LIVE (Every 2 Min)</a> · <b>Public PDF Vault:</b> <a href="https://nkur0016.github.io/vault/" target="_blank">LIVE</a> · <b>Cost:</b> ₹0 Forever
</p>
{ig_card_html}
{render_section("India High-Velocity Channels (6 Channels — Shorts + IG Trial Reels + Auto-DM)", in_slots)}
{render_section("US Tier-1 High-RPM Channels (5 Channels — Long-Form + Shorts)", us_slots)}
<h3>Uploaded & Scheduled YouTube Videos ({len(receipts)})</h3>
<table><tr><th>Slot</th><th>Title</th><th>Live Link</th><th>Privacy</th><th>Schedule</th></tr>{''.join(rec_rows) or '<tr><td colspan=5>Click 1-Click Connect on any channel above to start auto-uploading!</td></tr>'}</table>
<h3>Live Activity Log</h3>
<div style="background:#0f172a;color:#e2e8f0;padding:14px;border-radius:10px;font-family:monospace;font-size:12px;line-height:1.5">{logs_html or 'Auto-watcher active...'}</div>
</body></html>"""


def _sync_cloud_and_github_async() -> None:
    """Push newly connected YouTube/Instagram tokens to BOTH Cloudflare 24/7 Worker and GitHub Encrypted Secrets."""
    try:
        subprocess.run(
            [sys.executable, str(HARMIS_ROOT / "tools" / "sync_cloud_worker.py"), "--skip-vault-git"],
            cwd=str(HARMIS_ROOT),
            timeout=60,
            check=False,
        )
        log_msg("[cloud-sync] Synced tokens & video mappings to Cloudflare 24/7 Worker!")
    except Exception as e:
        log_msg(f"[cloud-sync] Cloudflare sync warn: {e}")
    try:
        sys.path.insert(0, str(HARMIS_ROOT))
        from harmis.network.auth import sync_github_secrets
        sync_github_secrets(repo="nkur0016/harmis-viral-factory")
        log_msg("[cloud-sync] Synced tokens & secrets to GitHub Actions (nkur0016/harmis-viral-factory)!")
    except Exception as e:
        log_msg(f"[cloud-sync] GitHub secrets sync warn: {e}")


def _discover_ig_identity(token: str, explicit_uid: str = "") -> tuple[str, str]:
    """Auto-discover numeric Instagram Professional user_id and username from either IG Login or FB Graph token."""
    token = token.strip()
    if explicit_uid.strip():
        uid = explicit_uid.strip()
        host = "https://graph.instagram.com" if token.startswith("IG") else "https://graph.facebook.com"
        r = requests.get(f"{host}/v21.0/{uid}", params={"fields": "id,username", "access_token": token}, timeout=20)
        uname = r.json().get("username", "neuralvortex_ai") if r.ok else "neuralvortex_ai"
        return uid, uname

    if token.startswith("IG"):
        r = requests.get("https://graph.instagram.com/v21.0/me", params={"fields": "id,user_id,username", "access_token": token}, timeout=20)
        if r.ok:
            d = r.json()
            return str(d.get("user_id") or d.get("id") or ""), str(d.get("username") or "neuralvortex_ai")

    r_pages = requests.get(
        "https://graph.facebook.com/v21.0/me/accounts",
        params={"fields": "name,instagram_business_account{id,username}", "access_token": token},
        timeout=20,
    )
    if r_pages.ok:
        for page in r_pages.json().get("data") or []:
            iba = page.get("instagram_business_account") or {}
            if iba.get("id"):
                return str(iba["id"]), str(iba.get("username") or "neuralvortex_ai")

    r_me = requests.get("https://graph.facebook.com/v21.0/me", params={"fields": "id,name", "access_token": token}, timeout=20)
    if r_me.ok and r_me.json().get("id"):
        return str(r_me.json()["id"]), "neuralvortex_ai"
    raise RuntimeError("Could not auto-detect IG_USER_ID from token; please enter numeric IG_USER_ID alongside the token.")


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
            slot_id = canonical_slot(path.split("/auth/", 1)[1].strip())
            if slot_id not in SLOTS:
                self._send(404, f"Unknown slot: {slot_id}")
                return
            url = make_oauth_url(slot_id)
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
                wave_n = SLOTS[slot_id]["initial_wave"]
                def _post_connect() -> None:
                    _sync_cloud_and_github_async()
                    run_branding_apply(slot_id, force=False)
                    run_upload_wave(slot_id, wave_n)
                threading.Thread(target=_post_connect, daemon=True).start()
                self._send(
                    200,
                    f"<html><head><meta http-equiv='refresh' content='3;url=/'></head><body style='font-family:system-ui;padding:32px'>"
                    f"<h2 style='color:#16a34a'>Connected: {html.escape(ch_info.get('youtube_title') or slot_id)}!</h2>"
                    f"<p>Token saved permanently! Auto-applying Viral Banner &amp; SEO Bio + uploading first {wave_n} QA-verified videos right now...</p>"
                    f"<p><a href='/'>View Live 11-Channel Dashboard &rarr;</a></p></body></html>",
                )
            except Exception as e:
                log_msg(f"[{slot_id}] OAuth exchange failed: {e}")
                self._send(500, f"<h2>Token Exchange Error</h2><pre>{html.escape(str(e))}</pre><p><a href='/'>Back</a></p>")
            return

        if path.startswith("/brand/"):
            slot_id = canonical_slot(path.split("/brand/", 1)[1].strip())
            if slot_id not in SLOTS:
                self._send(404, f"Unknown slot: {slot_id}")
                return
            threading.Thread(target=run_branding_apply, args=(slot_id, True), daemon=True).start()
            self.send_response(302)
            self.send_header("Location", "/")
            self.end_headers()
            return

        if path.startswith("/upload/"):
            slot_id = canonical_slot(path.split("/upload/", 1)[1].strip())
            if slot_id not in SLOTS:
                self._send(404, f"Unknown slot: {slot_id}")
                return
            limit = int((qs.get("limit") or ["2"])[0])
            PAUSED_TODAY.pop(slot_id, None)
            threading.Thread(target=run_upload_wave, args=(slot_id, limit), daemon=True).start()
            self.send_response(302)
            self.send_header("Location", "/")
            self.end_headers()
            return

        self._send(404, "Not found")

    def do_POST(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"
        length = int(self.headers.get("Content-Length") or "0")
        raw_body = self.rfile.read(length).decode("utf-8", errors="replace") if length > 0 else ""
        form = urllib.parse.parse_qs(raw_body)

        if path == "/connect-instagram":
            tok = (form.get("ig_token") or [""])[0].strip()
            explicit_uid = (form.get("ig_user_id") or [""])[0].strip()
            if not tok:
                self._send(400, "<h2>Missing Instagram token</h2><p><a href='/'>Back</a></p>")
                return
            try:
                # Exchange for 60-day long-lived token automatically if applicable
                if tok.startswith("IG"):
                    ex = requests.get(
                        "https://graph.instagram.com/refresh_access_token",
                        params={"grant_type": "ig_refresh_token", "access_token": tok},
                        timeout=20,
                    )
                    if ex.ok and ex.json().get("access_token"):
                        tok = ex.json()["access_token"]

                uid, uname = _discover_ig_identity(tok, explicit_uid)
                env_path = HARMIS_ROOT / ".env"
                env_txt = env_path.read_text(encoding="utf-8") if env_path.exists() else ""
                for k, v in (("IG_USER_ID", uid), ("IG_ACCESS_TOKEN", tok)):
                    if re.search(rf"^{k}=", env_txt, flags=re.M):
                        env_txt = re.sub(rf"^{k}=.*$", f"{k}={v}", env_txt, flags=re.M)
                    else:
                        env_txt = env_txt.rstrip() + f"\n{k}={v}\n"
                env_path.write_text(env_txt, encoding="utf-8")

                ig_sec_file = HARMIS_ROOT / "secrets" / "ig_in1_neuralvortex_ai.json"
                ig_sec_file.parent.mkdir(parents=True, exist_ok=True)
                ig_sec_file.write_text(
                    json.dumps({"ig_user_id": uid, "access_token": tok, "username": uname}, indent=2),
                    encoding="utf-8",
                )
                log_msg(f"[instagram] Connected @{uname} ({uid}) -> syncing to Cloudflare 24/7 Worker + GitHub Secrets!")

                def _after_ig() -> None:
                    _sync_cloud_and_github_async()
                    _run_ig_trial_wave_if_ready()

                threading.Thread(target=_after_ig, daemon=True).start()
                self._send(
                    200,
                    f"<html><head><meta http-equiv='refresh' content='3;url=/'></head><body style='font-family:system-ui;padding:32px'>"
                    f"<h2 style='color:#16a34a'>Instagram Connected: @{html.escape(uname)} ({html.escape(uid)})!</h2>"
                    f"<p>Synced to Cloudflare 24/7 Auto-Comment + Follow-Gated Auto-DM Worker &amp; GitHub Actions! Launching Trial Reel wave...</p>"
                    f"<p><a href='/'>Back to Hub &rarr;</a></p></body></html>",
                )
            except Exception as e:
                self._send(400, f"<h2>Instagram Token Error</h2><pre>{html.escape(str(e))}</pre><p><a href='/'>Back</a></p>")
            return

        self._send(404, "Not found")


class DualStackHTTPServer(http.server.ThreadingHTTPServer):
    address_family = socket.AF_INET6

    def server_bind(self) -> None:
        self.socket.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 0)
        super().server_bind()


def _mirror_discovered_tokens() -> list[str]:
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
    fresh_env = load_env(HARMIS_ROOT / ".env")
    uid = (os.getenv("IG_USER_ID") or fresh_env.get("IG_USER_ID") or "").strip()
    tok = (os.getenv("IG_ACCESS_TOKEN") or fresh_env.get("IG_ACCESS_TOKEN") or "").strip()
    if not (uid and tok):
        return
    receipts = load_receipts().get("uploads", {})
    q = build_queue_for_slot("in1")
    for item in q:
        ig_key = f"ig:{item['key']}"
        if ig_key in receipts or not item.get("is_short", True):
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
            mid = instagram_api.publish_reel(
                mp4, item.get("description") or item["title"],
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
            log_msg(f"[auto-watcher] IG Trial Reel LIVE: media_id={mid}")
        except Exception as e:
            log_msg(f"[auto-watcher] IG publish warn: {str(e)[:200]}")
        break


def credential_auto_watcher() -> None:
    while True:
        try:
            ready_slots = _mirror_discovered_tokens()
            for sid in ready_slots:
                if not has_daily_run_today(sid) and sid not in PAUSED_TODAY:
                    log_msg(f"[auto-watcher] New daily auto-wave for '{sid}'...")
                    threading.Thread(target=run_upload_wave, args=(sid, SLOTS[sid]["initial_wave"]), daemon=True).start()

            fresh_env = load_env(HARMIS_ROOT / ".env")
            if (fresh_env.get("ZERNIO_API_KEY") or fresh_env.get("UPLOAD_POST_API_KEY")) and not has_daily_run_today("unified_api"):
                mark_daily_run("unified_api")
                log_msg("[auto-watcher] Zernio/Upload-Post key detected! Launching unified publisher...")
                subprocess.Popen(
                    [sys.executable, str(HARMIS_ROOT / "tools" / "zernio_uploadpost_publisher.py"), "--publish", "--limit", "2"],
                    cwd=str(HARMIS_ROOT),
                )
            if fresh_env.get("IG_USER_ID") and fresh_env.get("IG_ACCESS_TOKEN") and not has_daily_run_today("ig_trial"):
                mark_daily_run("ig_trial")
                threading.Thread(target=_run_ig_trial_wave_if_ready, daemon=True).start()
        except Exception as e:
            log_msg(f"[auto-watcher] loop warn: {str(e)[:160]}")
        time.sleep(30)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-queue", action="store_true", help="Upload pending videos for all connected channels (daily cron)")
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

    # Mark in1 as already ran today if it already has uploads today so restart doesn't hit uploadLimitExceeded again
    today_prefix = dt.datetime.now(IST).strftime("%Y-%m-%d")
    rec = load_receipts().get("uploads", {})
    for r in rec.values():
        if str(r.get("uploaded_at", "")).startswith(today_prefix):
            s = canonical_slot(str(r.get("slot_id", "")))
            if s in SLOTS:
                mark_daily_run(s)

    write_status_snapshot()
    threading.Thread(target=credential_auto_watcher, daemon=True).start()
    log_msg(f"Harmis 11-Channel Master Hub (Dual-Stack + Auto-Watcher) starting on http://localhost:{PORT}/")
    for sid in SLOTS:
        q = build_queue_for_slot(sid)
        log_msg(f"  Slot '{sid:7s}' ({SLOTS[sid]['region']}): {len(q):2d} ready videos | http://localhost:{PORT}/auth/{sid}")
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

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
import hmac
import html
import http.server
import json
import os
import re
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

_CACHED_DASHBOARD_KEY = ""


def _load_dashboard_key() -> str:
    global _CACHED_DASHBOARD_KEY
    env_key = (os.getenv("HARMIS_DASHBOARD_KEY") or load_env(HARMIS_ROOT / ".env").get("HARMIS_DASHBOARD_KEY") or "").strip()
    if env_key:
        _CACHED_DASHBOARD_KEY = env_key
        return env_key
    link_file = VAULT_ROOT / "Drive_Vault" / "LIVE_MOBILE_LINK.txt"
    if link_file.exists():
        try:
            raw_b = link_file.read_bytes()
            txt = raw_b.decode("utf-16", errors="ignore") if b"\x00" in raw_b[:40] else raw_b.decode("utf-8", errors="ignore")
            m = re.search(r"PASSWORD\s*/\s*KEY:\s*([A-Za-z0-9_-]+)", txt) or re.search(r"[?&]key=([A-Za-z0-9_-]+)", txt)
            if m:
                _CACHED_DASHBOARD_KEY = m.group(1).strip()
                return _CACHED_DASHBOARD_KEY
        except Exception:
            pass
    return _CACHED_DASHBOARD_KEY


def _extract_host_without_port(raw_host: str) -> str:
    val = (raw_host or "").lower().strip()
    if val.startswith("["):
        return val.split("]", 1)[0].lstrip("[")
    return val.split(":", 1)[0]


def _is_local_host(host: str) -> bool:
    if host in ("localhost", "127.0.0.1", "::1", "::ffff:127.0.0.1", ""):
        return True
    if host.startswith("192.168.") or host.startswith("10."):
        return True
    parts = host.split(".")
    if host.startswith("172.") and len(parts) >= 2 and parts[1].isdigit():
        return 16 <= int(parts[1]) <= 31
    return False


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


ACTIVE_FIVE_ORDER = ("us1", "us5", "in2", "in4", "in1", "in3", "livecut")
PKCE_PATH = HARMIS_ROOT / "secrets" / "oauth_pkce_state.json"
LOCKED_IG_EMAIL = "nkur0012@gmail.com"
IG_SLOT_DEFAULTS: dict[str, dict[str, Any]] = {
    "in1": {
        "handle": "neuralvortex_ai",
        "backups": ["@NeuralVortexHindi", "@NeuralVortexLab"],
        "keyword": "AI",
        "email_alias": "nkur0012+in1@gmail.com",
        "bio": "Free AI Tools • 60-Sec Workflows • Zero SaaS Bill ⚡ Comment keyword on any Reel for Free PDF Guide 👇",
    },
    "livecut": {
        "handle": "livecutverdict",
        "backups": [],
        "keyword": "CLIP",
        "email_alias": "nkur0012+livecut@gmail.com",
        "bio": "Daily Viral Livestream Moments • Instant Verdict 🎮 Gaming & Creator Highlights Daily 🔥",
    },
    "in3": {
        "handle": "paisablueprintin",
        "backups": ["@BharatBusinessLab", "@DesiBizCase"],
        "keyword": "CASE",
        "email_alias": "nkur0012+in3@gmail.com",
        "bio": "Indian Brand Secrets • Business Models • Smart Money 🇮🇳 Comment CASE for Breakdown Vault 👇",
    },
    "us1": {
        "handle": "ancienthumanlab",
        "backups": ["@PrehistoricBodyLab", "@HumanOriginLab"],
        "keyword": "BODY",
        "email_alias": "nkur0012+us1@gmail.com",
        "bio": "Prehistoric Biology • Evolution • Ancient Human Secrets 🧬 300,000 Years of Human Engineering",
    },
    "in2": {
        "handle": "cybershieldin",
        "backups": ["@DigitalSurakshaLab", "@ScamAlertHinglish"],
        "keyword": "SAFE",
        "email_alias": "nkur0012+in2@gmail.com",
        "bio": "UPI, AI Voice & Digital Scam Protection in 45 Sec 🛡️ Comment SAFE for Free Shield Kit 👇",
    },
    "us5": {
        "handle": "aisystemslabhq",
        "backups": ["@AISystemsLab"],
        "keyword": "SYSTEM",
        "email_alias": "nkur0012+us5@gmail.com",
        "bio": "Local AI Agents • Zero-Cost Developer Stacks • Automated Workflows 🤖 New deep breakdown daily",
    },
    "in4": {
        "handle": "bharatitihaslab",
        "backups": ["@UntoldEvidenceLab"],
        "keyword": "ITIHAS",
        "email_alias": "nkur0012+in4@gmail.com",
        "bio": "Declassified Indian History • Intelligence & Economic Turning Points 🇮🇳 New Documentary Daily",
    },
}


def _get_ig_slot_status(slot_id: str, fresh_env: dict[str, str] | None = None) -> dict[str, Any]:
    """Return safe, token-free Instagram status and defaults for a channel slot."""
    sid_low = str(slot_id or "").strip().lower()
    sid = "in1" if sid_low == "neuralvortex" else sid_low
    fresh = fresh_env if fresh_env is not None else load_env(HARMIS_ROOT / ".env")
    defaults = IG_SLOT_DEFAULTS.get(sid) or {
        "handle": sid,
        "backups": [],
        "keyword": "AI",
        "email_alias": LOCKED_IG_EMAIL,
        "bio": "",
    }
    sfx = sid.upper()
    uid = (fresh.get(f"IG_USER_ID_{sfx}") or "").strip()
    tok = (fresh.get(f"IG_ACCESS_TOKEN_{sfx}") or "").strip()
    hdl = (fresh.get(f"IG_HANDLE_{sfx}") or "").strip().lstrip("@")
    source = "env" if (uid and tok) else "none"

    if sid == "in1" and not (uid and tok):
        p_uid = (fresh.get("IG_USER_ID") or "").strip()
        p_tok = (fresh.get("IG_ACCESS_TOKEN") or "").strip()
        p_hdl = (fresh.get("IG_HANDLE") or "").strip().lstrip("@")
        if p_uid and p_tok:
            uid, tok = p_uid, p_tok
            hdl = hdl or p_hdl
            source = "env"

    if not (uid and tok) and sid in SLOTS:
        sec_path = HARMIS_ROOT / "secrets" / f"ig_{SLOTS[sid]['channel_id']}.json"
        if sec_path.exists():
            try:
                sec = json.loads(sec_path.read_text(encoding="utf-8"))
                s_uid = str(sec.get("ig_user_id") or sec.get("user_id") or "").strip()
                s_tok = str(sec.get("access_token") or sec.get("token") or "").strip()
                s_hdl = str(sec.get("username") or sec.get("handle") or "").strip().lstrip("@")
                if s_uid and s_tok:
                    uid, tok = s_uid, s_tok
                    hdl = hdl or s_hdl
                    source = "secret_json"
            except Exception:
                pass

    return {
        "connected": bool(uid and tok),
        "handle": (hdl or str(defaults["handle"])).lstrip("@"),
        "user_id": uid,
        "keyword": str(defaults["keyword"]),
        "bio": str(defaults["bio"]),
        "email_alias": str(defaults["email_alias"]),
        "backups": list(defaults.get("backups") or []),
        "source": source,
    }


def load_slots() -> dict[str, dict[str, Any]]:
    slots: dict[str, dict[str, Any]] = {}
    reg_path = HARMIS_ROOT / "channels" / "registry.json"
    st_path = HARMIS_ROOT / "channels" / "standalone_registry.json"
    registry = json.loads(reg_path.read_text(encoding="utf-8")) if reg_path.exists() else []
    standalone_reg = json.loads(st_path.read_text(encoding="utf-8")) if st_path.exists() else []

    all_entries: list[tuple[dict[str, Any], str]] = [
        (c, "active" if c.get("alias") in ACTIVE_FIVE_ORDER else "standalone")
        for c in registry
    ]
    seen_aliases = {c.get("alias") for c in registry}
    for sc in standalone_reg:
        if sc.get("alias") not in seen_aliases:
            all_entries.append((sc, "active" if sc.get("alias") in ACTIVE_FIVE_ORDER else "standalone"))
            seen_aliases.add(sc.get("alias"))

    raw_slots: dict[str, dict[str, Any]] = {}
    for ch, mode in all_entries:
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
        raw_slots[alias] = {
            "slot_id": alias,
            "channel_id": cid,
            "mode": mode,
            "region": reg,
            "label": f"{ch['name']} ({alias.upper()} · {reg})",
            "niche": ch.get("niche", ""),
            "handles": ", ".join(ch.get("handles") or []),
            "tz": ch.get("timezone", "Asia/Kolkata" if reg == "IN" else "America/New_York"),
            "token_targets": tok_targets,
            "meta_target": HARMIS_ROOT / "channels" / cid / "connected_channel.json",
            "brand_dir": HARMIS_ROOT / "channels" / cid,
            "slots_local": ch.get("publish_slots_local") or (["12:30", "19:30"] if reg == "IN" else ["08:00", "11:30"]),
            "default_lang": ch.get("language", "hi" if reg == "IN" else "en"),
            "default_cat": str(ch.get("category_id") or ("28" if "ai" in cid or "vigyan" in cid else "27")),
            "initial_wave": 3,
        }

    # Active Flagship Gaming Clip Channel: @LiveCutVerdict (Stream Clip Factory)
    raw_slots["livecut"] = {
        "slot_id": "livecut",
        "channel_id": "livecut_verdict",
        "mode": "active",
        "region": "IN",
        "label": "LiveCut Verdict (@LiveCutVerdict · IN)",
        "niche": "Viral Indian & Global Gaming Livestream Highlights (Stream Clip Factory)",
        "handles": "@LiveCutVerdict",
        "tz": "Asia/Kolkata",
        "token_targets": [CLIP_ROOT / "secrets" / "youtube_token.json"],
        "meta_target": CLIP_ROOT / "secrets" / "connected_channel.json",
        "brand_dir": CLIP_ROOT / "brand",
        "slots_local": ["08:30", "12:15", "16:30", "19:30", "21:15", "22:45"],
        "default_lang": "hi",
        "default_cat": "24",
        "initial_wave": 3,
    }

    # Order: Active Flagship Channels first in exact priority order, followed by Standalone Vault channels
    for a in ACTIVE_FIVE_ORDER:
        if a in raw_slots:
            raw_slots[a]["mode"] = "active"
            slots[a] = raw_slots[a]
    for a, v in raw_slots.items():
        if a not in slots:
            v["mode"] = "standalone"
            slots[a] = v
    return slots


SLOTS = load_slots()
SLOT_ALIASES = {"neuralvortex": "in1"}

LOCK = threading.RLock()


def _load_pkce_store() -> dict[str, dict[str, str]]:
    if PKCE_PATH.exists():
        try:
            return json.loads(PKCE_PATH.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {}


def _save_pkce_store() -> None:
    try:
        PKCE_PATH.parent.mkdir(parents=True, exist_ok=True)
        PKCE_PATH.write_text(json.dumps(PKCE_STORE, indent=2), encoding="utf-8")
    except Exception:
        pass


def _load_persisted_brand_state() -> dict[str, str]:
    audit_p = VAULT_ROOT / "Drive_Vault" / "YouTube_15_Settings_Audit.json"
    out: dict[str, str] = {}
    if audit_p.exists():
        try:
            doc = json.loads(audit_p.read_text(encoding="utf-8"))
            for acc in doc.get("accounts") or []:
                s = str(acc.get("slot") or "")
                st15 = acc.get("settings") or {}
                wm_ok = (st15.get("11_branding_watermark_entire_video") or {}).get("applied", True)
                tr = st15.get("09_channel_trailer_video_id") or "Ready"
                out[s] = f"All 15 Settings OK · Watermark={wm_ok} · Trailer={tr}"
        except Exception:
            pass
    return out


PKCE_STORE: dict[str, dict[str, str]] = _load_pkce_store()
LIVE_LOGS: list[str] = []
ACTIVE_JOBS: dict[str, str] = {}
PAUSED_TODAY: dict[str, str] = {}
BRAND_STATE: dict[str, str] = _load_persisted_brand_state()
GCP_OAUTH_AUDIENCE_URL = "https://console.cloud.google.com/auth/audience?project=255554522680"
TOKEN_HEALTH: dict[str, dict[str, Any]] = {}
_TOKEN_HEALTH_LAST_REFRESH: float = 0.0
_TOKEN_HEALTH_TTL_SEC = 900.0


def _open_urls_in_desktop_chrome(urls: list[str]) -> bool:
    """Open OAuth consent URLs in real Windows Chrome (embedded IDE webviews block accounts.google.com)."""
    clean_urls = [u for u in urls if u]
    if not clean_urls:
        return False
    chrome_cands = [
        Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
        Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
        Path(os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe")),
        Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    ]
    exe = next((p for p in chrome_cands if p.exists()), None)
    try:
        if exe:
            subprocess.Popen([str(exe), *clean_urls])
            return True
        import webbrowser
        for u in clean_urls:
            webbrowser.open_new_tab(u)
        return True
    except Exception as exc:
        log_msg(f"[chrome-launch] warn: {exc}")
        return False


def check_slot_token_health(slot_id: str, force: bool = False) -> dict[str, Any]:
    slot_id = canonical_slot(slot_id)
    cfg = SLOTS.get(slot_id)
    if not cfg:
        return {"exists": False, "ok": False, "expired": False, "reason": "Unknown slot", "checked_at": time.time()}
    tok_path = cfg["token_targets"][0]
    if not tok_path.exists() or tok_path.stat().st_size <= 40:
        res = {"exists": False, "ok": False, "expired": False, "reason": "Not connected", "checked_at": time.time()}
        TOKEN_HEALTH[slot_id] = res
        return res
    cached = TOKEN_HEALTH.get(slot_id)
    if not force and cached and (time.time() - float(cached.get("checked_at") or 0)) < _TOKEN_HEALTH_TTL_SEC:
        return cached
    try:
        creds = Credentials.from_authorized_user_file(str(tok_path), SCOPES)
        exp = getattr(creds, "expiry", None)
        exp_naive = exp.replace(tzinfo=None) if exp is not None and exp.tzinfo is not None else exp
        now_naive = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)
        needs_refresh = bool(
            (not creds.valid)
            or creds.expired
            or (exp_naive is not None and exp_naive <= now_naive + dt.timedelta(seconds=120))
        )
        if needs_refresh and creds.refresh_token:
            creds.refresh(Request())
            refreshed = creds.to_json()
            for t in cfg["token_targets"]:
                t.parent.mkdir(parents=True, exist_ok=True)
                t.write_text(refreshed, encoding="utf-8")
        elif not creds.valid and not creds.refresh_token:
            raise RuntimeError("invalid_grant: Missing refresh_token")
        res = {"exists": True, "ok": True, "expired": False, "reason": "", "checked_at": time.time()}
        TOKEN_HEALTH[slot_id] = res
        if PAUSED_TODAY.get(slot_id, "").startswith("7-Day OAuth Expired"):
            PAUSED_TODAY.pop(slot_id, None)
        return res
    except Exception as exc:
        err_l = str(exc).lower()
        if "invalid_grant" in err_l or "expired" in err_l or "revoked" in err_l:
            reason = "7-Day OAuth Expired (invalid_grant)"
            res = {"exists": True, "ok": False, "expired": True, "reason": reason, "checked_at": time.time()}
            TOKEN_HEALTH[slot_id] = res
            PAUSED_TODAY[slot_id] = "7-Day OAuth Expired — Click 1-Click Re-Auth YT"
            return res
        res = {"exists": True, "ok": True, "expired": False, "reason": f"network_check_skipped: {str(exc)[:80]}", "checked_at": time.time()}
        TOKEN_HEALTH[slot_id] = res
        return res


def refresh_all_token_health(force: bool = False) -> None:
    global _TOKEN_HEALTH_LAST_REFRESH
    ordered = [s for s in ACTIVE_FIVE_ORDER if s in SLOTS] + [s for s in SLOTS if s not in ACTIVE_FIVE_ORDER]
    expired_list: list[str] = []
    for sid in ordered:
        st = check_slot_token_health(sid, force=force)
        if st.get("expired"):
            expired_list.append(sid)
    _TOKEN_HEALTH_LAST_REFRESH = time.time()
    if expired_list:
        log_msg(f"[oauth-health] Expired 7-day tokens: {', '.join(s.upper() for s in expired_list)} (click 1-Click Re-Auth YT)")
    else:
        log_msg("[oauth-health] All existing YouTube OAuth tokens healthy!")
    write_status_snapshot()


def _is_duplicate_channel_id(slot_id: str, yt_channel_id: str) -> str | None:
    if not yt_channel_id:
        return None
    my_mode = (SLOTS.get(slot_id) or {}).get("mode", "standalone")
    for other_sid, other_cfg in SLOTS.items():
        if other_sid == slot_id:
            continue
        # Active 5 slots only check against other active slots, never parked standalone metadata
        if my_mode == "active" and other_cfg.get("mode") != "active":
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
        import apply_15_youtube_settings
        bm = json.loads((HARMIS_ROOT / "channels" / "viral_branding_master.json").read_text(encoding="utf-8"))
        res = apply_15_youtube_settings.apply_all_15_to_primary_slot(slot_id, bm, [])
        st15 = res.get("settings") or {}
        wm_ok = (st15.get("11_branding_watermark_entire_video") or {}).get("applied", False)
        BRAND_STATE[slot_id] = f"All 15 Settings OK · Watermark={wm_ok} · Trailer={st15.get('09_channel_trailer_video_id')}"
        log_msg(f"[{slot_id}] ALL 15 YOUTUBE SETTINGS APPLIED -> {BRAND_STATE[slot_id]}")
        return {"slot": slot_id, "ok": True, **res}
    except Exception as e:
        BRAND_STATE[slot_id] = f"err: {str(e)[:90]}"
        log_msg(f"[{slot_id}] Branding error: {e}")
        return {"slot": slot_id, "ok": False, "error": str(e)}


def canonical_slot(slot_id: str) -> str:
    return SLOT_ALIASES.get(slot_id.strip().lower(), slot_id.strip().lower())


def log_msg(msg: str) -> None:
    ts = dt.datetime.now(IST).strftime("%H:%M:%S")
    line = f"[{ts}] {msg}"
    try:
        print(line, flush=True)
    except UnicodeEncodeError:
        print(line.encode("ascii", errors="replace").decode("ascii"), flush=True)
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
    candidates = list(base.glob("*/video.mp4")) + list((base / "shorts").glob("*/video.mp4"))
    for mp4 in sorted(candidates):
        if "chunks" in mp4.parts or any(p.startswith("chapter_") for p in mp4.parts):
            continue
        if mp4.stat().st_size < 100_000:
            continue
        mp4s.append(mp4)
    # Sort newest first cleanly; keep Long-Form high priority for US channels
    mp4s.sort(key=lambda p: (0 if ("shorts" not in p.parts and slot_id.startswith("us")) else 1, p.parent.name), reverse=False)
    if not slot_id.startswith("us"):
        mp4s.sort(key=lambda p: p.parent.name, reverse=True)
    for mp4 in mp4s:
        ed = mp4.parent
        # Drop wrong-type generic RSS breaking4k dumps (Wordle, gaming news, stale politics) from Cyber Shield (`in2`)
        if slot_id == "in2" and "breaking4k_" in ed.name.lower():
            cyber_terms = ("scam", "cyber", "fraud", "upi", "hack", "phish", "whatsapp", "otp", "deepfake", "arrest", "password")
            if not any(ct in ed.name.lower() for ct in cyber_terms):
                continue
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
            thumb = ed / "cover_9x16.jpg"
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


_QUEUE_CACHE: dict[str, tuple[float, list[dict[str, Any]]]] = {}
_QUEUE_REFRESHING: set[str] = set()
_QUEUE_CACHE_TTL_SEC = 600.0


def build_queue_for_slot(slot_id: str, force_refresh: bool = False) -> list[dict[str, Any]]:
    slot_id = canonical_slot(slot_id)
    if slot_id not in SLOTS:
        return []
    now_mono = time.monotonic()
    cached = _QUEUE_CACHE.get(slot_id)
    if not force_refresh and cached is not None:
        if (now_mono - cached[0]) >= _QUEUE_CACHE_TTL_SEC and slot_id not in _QUEUE_REFRESHING:
            _QUEUE_REFRESHING.add(slot_id)
            def _bg_refresh(s: str = slot_id) -> None:
                try:
                    build_queue_for_slot(s, force_refresh=True)
                finally:
                    _QUEUE_REFRESHING.discard(s)
            threading.Thread(target=_bg_refresh, daemon=True).start()
        return list(cached[1])
    cfg = SLOTS[slot_id]
    items: list[dict[str, Any]] = []
    seen_mp4s: set[str] = set()

    def add_unique(it: dict[str, Any]) -> None:
        rp = os.path.normcase(os.path.abspath(str(it["mp4"])))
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

        v5_pack = [
            (
                "nv:viral_v5_opus_google_ai",
                "01_BEST_V5_OPUS_Google_AI_Tools_HD.mp4",
                "01_BEST_V5_Cover_9x16.jpg",
                "₹10,000/Month AI Bill → ₹0?! 🤯 4 Secret FREE Google AI Tools #shorts",
                "Google ke 4 OFFICIAL & 100% FREE AI tools jo ₹10,000/mo ke AI subscriptions replace karte hain — ₹0 cost!\n\n📄 Free 4-Page PDF Guide: https://nkur0016.github.io/vault/guides/google-free-ai-tools-2026.pdf\n1. aistudio.google.com | 2. notebooklm.google.com | 3. labs.google | 4. github.com/google-gemini/gemini-cli\n\n#GoogleAI #FreeAITools #AIHindi #shorts",
                "📌 PINNED BACKUP: 1. aistudio.google.com | 2. notebooklm.google.com | 3. labs.google | 4. github.com/google-gemini/gemini-cli — Free PDF: https://nkur0016.github.io/vault/guides/google-free-ai-tools-2026.pdf — Subscribe & Comment 'GOOGLE'! 👇🔥",
            ),
            (
                "nv:viral_v5_opus_claude_mcp",
                "02_BEST_V5_OPUS_Claude_MCP_HD.mp4",
                "02_BEST_V5_Claude_MCP_Cover_9x16.jpg",
                "Free Claude + MCP Setup Jo Poora Project Khud Code Kare (₹0) #shorts",
                "Connect free Claude Desktop directly to your local project files, GitHub repos & live docs via Open-Source MCP Servers at ₹0!\n\n📄 Free 4-Page PDF Setup Kit: https://nkur0016.github.io/vault/guides/claude-mcp-free-stack-2026.pdf\n1. https://modelcontextprotocol.io | 2. https://github.com/modelcontextprotocol/servers\n\n#ClaudeAI #MCP #FreeAITools #CodingHindi #shorts",
                "📌 PINNED BACKUP: 1. https://modelcontextprotocol.io | 2. https://github.com/modelcontextprotocol/servers — Free 4-Page Config PDF: https://nkur0016.github.io/vault/guides/claude-mcp-free-stack-2026.pdf — Subscribe & Comment 'CODE'! 👇🔥",
            ),
            (
                "nv:viral_v5_opus_3d_motion",
                "03_BEST_V5_OPUS_3D_Motion_Web_HD.mp4",
                "03_BEST_V5_3D_Motion_Cover_9x16.jpg",
                "₹25,000 Wali 3D Animated Agency Website 5 Min Mein FREE (GSAP + AI) #shorts",
                "Build 60fps 3D animated agency websites using 100% Free GSAP ScrollTrigger + Google AI Studio + Vercel/Cloudflare Pages at ₹0!\n\n📄 Free 4-Page Motion Prompt PDF: https://nkur0016.github.io/vault/guides/free-3d-web-motion-stack-2026.pdf\n1. https://gsap.com | 2. https://aistudio.google.com | 3. https://vercel.com\n\n#GSAP #WebDesign #FreeAITools #NoCode #shorts",
                "📌 PINNED BACKUP: 1. https://gsap.com | 2. https://aistudio.google.com | 3. https://vercel.com — Free 4-Page Motion Prompt PDF: https://nkur0016.github.io/vault/guides/free-3d-web-motion-stack-2026.pdf — Subscribe & Comment 'DESIGN'! 👇🔥",
            ),
            (
                "nv:viral_v5_opus_deep_research",
                "04_BEST_V5_OPUS_Deep_Research_HD.mp4",
                "04_BEST_V5_Deep_Research_Cover_9x16.jpg",
                "10 Ghante Ki Deep Research 2 Min Mein FREE (Zero Fake Citations) #shorts",
                "Combine Google Scholar + DeepSeek R1 + NotebookLM for 100% page-cited, hallucination-free thesis & startup research at ₹0!\n\n📄 Free 4-Page Research PDF Kit: https://nkur0016.github.io/vault/guides/perplexity-deepseek-research-kit-2026.pdf\n1. https://scholar.google.com | 2. https://www.deepseek.com | 3. https://notebooklm.google.com\n\n#DeepSeek #NotebookLM #StudyHacks #FreeAITools #shorts",
                "📌 PINNED BACKUP: 1. https://scholar.google.com | 2. https://www.deepseek.com | 3. https://notebooklm.google.com — Free 4-Page PDF: https://nkur0016.github.io/vault/guides/perplexity-deepseek-research-kit-2026.pdf — Subscribe & Comment 'RESEARCH'! 👇🔥",
            ),
        ]
        for v_key, v_fn, c_fn, v_title, v_desc, v_comm in v5_pack:
            vp = VIRAL_ROOT / "UPLOAD_READY" / v_fn
            cp = VIRAL_ROOT / "UPLOAD_READY" / c_fn
            if vp.exists():
                add_unique({
                    "key": v_key,
                    "source": "Viral AI Factory (V5 OpusDirector Pack)",
                    "mp4": str(vp),
                    "thumb": str(cp) if cp.exists() else None,
                    "title": v_title,
                    "description": v_desc,
                    "tags": ["Free AI Tools", "Free AI Tools Hindi", "NeuralVortex AI", "Tech Shorts Hindi", "shorts"],
                    "comment": v_comm,
                    "is_short": True,
                    "category_id": "28",
                    "lang": "hi",
                })

        for k, d in opus_dirs[1:]:
            it = load_opus(k, d)
            if it:
                add_unique(it)

        # Harmis AI/Tech core videos (non-cyber, including Long-Form masterclasses & documentaries)
        ho = HARMIS_ROOT / "output"
        for d in sorted(ho.iterdir()):
            if not d.is_dir() or d.name in ("network", "paint_history", "test_render") or d.name in CYBER_SLUGS:
                continue
            mp4 = d / "video.mp4" if (d / "video.mp4").exists() else (d / "longform.mp4")
            if not mp4.exists() or mp4.stat().st_size < 500_000:
                continue
            if "github-student-pack" in d.name and d.name != "2026-11-20_student-pack-story":
                continue
            sj = d / "script.json" if (d / "script.json").exists() else (d / "meta.json")
            meta = json.loads(sj.read_text(encoding="utf-8")) if sj.exists() else {}
            is_doc = ("documentary" in d.name) or ("masterclass" in d.name) or (mp4.name == "longform.mp4")
            title = meta.get("yt_title") or meta.get("title") or d.name.replace("-", " ").title()
            if not is_doc and "#shorts" not in title.lower():
                title = title[:91] + " #shorts"
            desc = meta.get("yt_description") or meta.get("caption") or f"{title}\n\nSubscribe @neuralvortex_ai for daily free AI tools! #shorts"
            thumb_p = d / "cover.jpg" if (d / "cover.jpg").exists() else (d / "bg_01.png")
            add_unique({
                "key": f"nv:harmis_{d.name}",
                "source": f"Harmis Core ({d.name})",
                "mp4": str(mp4),
                "thumb": str(thumb_p) if thumb_p.exists() else None,
                "title": clean_text(title, 100),
                "description": clean_text(desc, 4900),
                "tags": list(meta.get("tags") or meta.get("yt_tags") or ["free ai tools", "tech hindi", "neuralvortex ai", "masterclass" if is_doc else "shorts"]),
                "comment": "🔥 Free 4-Page PDF Guides & Official Tool Links Vault: https://nkur0016.github.io/vault/ — Comment 'AI', 'STUDENT' or 'SAFE' & Subscribe @neuralvortex_ai! 🚀" if is_doc else "",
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
        # Also pick up recent extra UPLOAD_READY dirs not in active DB query (capped to 45 newest for fast <10ms scan)
        ur_root = CLIP_ROOT / "UPLOAD_READY"
        if ur_root.exists():
            for d in sorted(ur_root.iterdir(), reverse=True)[:45]:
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

    elif slot_id == "in4":
        for it in _scan_network_channel_dir("in4", "in4_bharat_itihas", cfg["default_cat"], cfg["default_lang"]):
            add_unique(it)
        untold_items = _scan_network_channel_dir("in4", "untold_evidence_lab", cfg["default_cat"], cfg["default_lang"])
        untold_items.sort(key=lambda it: (0 if str(it.get("key") or "").endswith("_part1") else (1 if str(it.get("key") or "").endswith("_part2") else 2)))
        untold_items.sort(key=lambda it: re.sub(r"_part[12]$", "", str(it.get("key") or "")), reverse=True)
        for it in untold_items:
            if str(it.get("key", "")).startswith("in4:net_"):
                it["key"] = it["key"].replace("in4:net_", "in4:untold_", 1)
            add_unique(it)

    else:
        for it in _scan_network_channel_dir(slot_id, cfg["channel_id"], cfg["default_cat"], cfg["default_lang"]):
            add_unique(it)

    # Deduplicate same livestream moment (`creator_videoid_timestamp`) on `livecut` & skip titles already live on slot
    rec_uploads = load_receipts().get("uploads", {})
    live_titles_tokens: list[set[str]] = []
    stop_w = {"the", "and", "for", "with", "this", "that", "from", "why", "how", "what", "when", "shorts", "short", "live", "india", "indian", "free", "mein", "kaise"}
    for rk, rv in rec_uploads.items():
        if canonical_slot(str(rv.get("slot_id") or "")) == slot_id and (rk.startswith("live:") or rv.get("video_id")):
            toks = {w for w in re.findall(r"[a-z0-9]{3,}", str(rv.get("title") or "").lower()) if w not in stop_w}
            if len(toks) >= 3:
                live_titles_tokens.append(toks)

    seen_moments: set[str] = set()
    filtered_items: list[dict[str, Any]] = []
    for it in items:
        if it["key"] in rec_uploads:
            filtered_items.append(it)
            continue
        if slot_id == "livecut":
            m_mom = re.match(r"^lc:\d{8}_([a-z0-9]+_[A-Za-z0-9_-]{11}_\d+)_", it["key"])
            if m_mom:
                mom_id = m_mom.group(1)
                if mom_id in seen_moments:
                    continue
                seen_moments.add(mom_id)
        cand_toks = {w for w in re.findall(r"[a-z0-9]{3,}", str(it.get("title") or "").lower()) if w not in stop_w}
        if len(cand_toks) >= 3 and any(len(cand_toks & lt) >= 3 for lt in live_titles_tokens):
            continue
        filtered_items.append(it)

    _QUEUE_CACHE[slot_id] = (time.monotonic(), list(filtered_items))
    return filtered_items


def next_publish_slots_utc(tz_name: str, slots_local: list[str], count: int, taken_utc: set[str] | None = None) -> list[str]:
    tz = get_tz(tz_name)
    now = dt.datetime.now(tz)
    taken = {t[:16] for t in (taken_utc or set()) if t}
    out: list[str] = []
    for day_off in range(0, 21):
        d = (now + dt.timedelta(days=day_off)).date()
        for hhmm in slots_local:
            hh, mm = map(int, hhmm.split(":"))
            cand = dt.datetime(d.year, d.month, d.day, hh, mm, tzinfo=tz)
            if cand > now + dt.timedelta(minutes=20):
                iso_utc = cand.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
                if iso_utc[:16] not in taken:
                    taken.add(iso_utc[:16])
                    out.append(iso_utc)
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
        _save_pkce_store()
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
    creds = Credentials.from_authorized_user_info(authorized_json, SCOPES)
    yt = build("youtube", "v3", credentials=creds)
    prev_meta: dict[str, Any] = {}
    if cfg["meta_target"].exists():
        try:
            prev_meta = json.loads(cfg["meta_target"].read_text(encoding="utf-8"))
        except Exception:
            prev_meta = {}
    picked_cid = ""
    picked_title = cfg["label"].split("(")[0].strip()
    custom_url = ""
    subs_cnt = "0"
    vids_cnt = "0"
    quota_deferred = False
    try:
        resp = yt.channels().list(part="snippet,statistics", mine=True).execute()
        items = resp.get("items") or []
        if not items:
            raise RuntimeError(
                "This Google account does not have a YouTube channel yet! "
                "Open https://www.youtube.com/channel_switcher -> click 'Create a channel' first."
            )
        it = items[0]
        picked_cid = it["id"]
        picked_title = it["snippet"].get("title", "") or picked_title
        custom_url = it["snippet"].get("customUrl", "")
        subs_cnt = it.get("statistics", {}).get("subscriberCount", "0")
        vids_cnt = it.get("statistics", {}).get("videoCount", "0")
    except HttpError as he:
        if "quotaExceeded" in str(he):
            quota_deferred = True
            picked_cid = str(prev_meta.get("youtube_channel_id") or "").strip()
            picked_title = str(prev_meta.get("youtube_title") or picked_title).strip()
            custom_url = str(prev_meta.get("custom_url") or "").strip()
            subs_cnt = str(prev_meta.get("subscribers") or "0")
            vids_cnt = str(prev_meta.get("videos") or "0")
            log_msg(f"[{slot_id}] OAuth token exchanged OK (quotaExceeded during metadata check; preserving cid={picked_cid} and saving token!)")
        else:
            raise

    shared_with = _is_duplicate_channel_id(slot_id, picked_cid) if picked_cid else None
    if shared_with:
        log_msg(f"[{slot_id}] Linking slot '{slot_id}' onto approved account '{picked_title}' ({picked_cid}) in Multi-Niche Playlist Mode!")

    for target in cfg["token_targets"]:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(payload, encoding="utf-8")
        log_msg(f"[{slot_id}] Saved token -> {target}")

    playlist_id = str(prev_meta.get("playlist_id") or "").strip()
    if not quota_deferred:
        try:
            playlist_id = ensure_slot_playlist(yt, slot_id)
        except Exception as ple:
            log_msg(f"[{slot_id}] Playlist setup note: {str(ple)[:100]}")

    ch_info: dict[str, Any] = {
        "slot_id": slot_id,
        "authorized_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "youtube_channel_id": picked_cid,
        "youtube_title": picked_title,
        "custom_url": custom_url,
        "subscribers": subs_cnt,
        "videos": vids_cnt,
        "shared_account_mode": bool(shared_with),
        "playlist_id": playlist_id,
        "quota_metadata_pending": quota_deferred,
    }
    cfg["meta_target"].parent.mkdir(parents=True, exist_ok=True)
    cfg["meta_target"].write_text(json.dumps(ch_info, indent=2), encoding="utf-8")
    try:
        sys.path.insert(0, str(HARMIS_ROOT))
        from harmis.env_channel_sync import sync_channels_to_dotenv
        sync_channels_to_dotenv()
    except Exception as env_e:
        log_msg(f"[{slot_id}] .env auto-sync warn: {env_e}")
    log_msg(f"[{slot_id}] Connected YouTube channel: {ch_info.get('youtube_title')} ({ch_info.get('youtube_channel_id')})")
    TOKEN_HEALTH[slot_id] = {"exists": True, "ok": True, "expired": False, "reason": "", "checked_at": time.time()}
    PAUSED_TODAY.pop(slot_id, None)

    # Mirror valid token into D:\yt_empire\secrets and any sibling slot mapped to the same channel_id
    yt_emp_sec = Path(r"D:\yt_empire\secrets")
    if yt_emp_sec.exists():
        for target in cfg["token_targets"]:
            try:
                (yt_emp_sec / target.name).write_text(payload, encoding="utf-8")
            except Exception:
                pass
    if picked_cid:
        for sib_sid, sib_cfg in SLOTS.items():
            if sib_sid == slot_id or not sib_cfg["meta_target"].exists():
                continue
            try:
                sib_meta = json.loads(sib_cfg["meta_target"].read_text(encoding="utf-8"))
                if str(sib_meta.get("youtube_channel_id") or "").strip() == picked_cid:
                    for st_path in sib_cfg["token_targets"]:
                        st_path.parent.mkdir(parents=True, exist_ok=True)
                        st_path.write_text(payload, encoding="utf-8")
                        if yt_emp_sec.exists():
                            try:
                                (yt_emp_sec / st_path.name).write_text(payload, encoding="utf-8")
                            except Exception:
                                pass
                    TOKEN_HEALTH[sib_sid] = {"exists": True, "ok": True, "expired": False, "reason": "", "checked_at": time.time()}
                    PAUSED_TODAY.pop(sib_sid, None)
                    log_msg(f"[{slot_id}] Auto-mirrored fresh token -> sibling slot '{sib_sid}' ({picked_cid})")
            except Exception:
                pass

    write_status_snapshot()
    return ch_info


def ensure_slot_playlist(yt: Any, slot_id: str) -> str:
    """Ensure a dedicated Niche Series Playlist exists on the connected YouTube account for `slot_id`."""
    slot_id = canonical_slot(slot_id)
    cfg = SLOTS[slot_id]
    mp = cfg["meta_target"]
    meta: dict[str, Any] = {}
    cached_pid = ""
    if mp.exists():
        try:
            meta = json.loads(mp.read_text(encoding="utf-8"))
            cached_pid = str(meta.get("playlist_id") or "").strip()
        except Exception:
            meta = {}
    bm_path = HARMIS_ROOT / "channels" / "viral_branding_master.json"
    bm = json.loads(bm_path.read_text(encoding="utf-8")).get(slot_id, {}) if bm_path.exists() else {}
    pl_title = f"{bm.get('name') or cfg['label'].split('(')[0].strip()} — Official Series"
    pl_desc = (bm.get("tagline") or cfg["niche"] or pl_title)[:450]

    existing = yt.playlists().list(part="snippet", mine=True, maxResults=50).execute().get("items") or []
    existing_ids = {str(pl["id"]) for pl in existing if pl.get("id")}
    chosen_pid = ""
    if cached_pid and cached_pid in existing_ids:
        chosen_pid = cached_pid
    else:
        for pl in existing:
            if (pl.get("snippet") or {}).get("title", "").strip().lower() == pl_title.lower():
                chosen_pid = str(pl["id"])
                break
        if not chosen_pid:
            created = yt.playlists().insert(
                part="snippet,status",
                body={
                    "snippet": {"title": pl_title[:140], "description": pl_desc},
                    "status": {"privacyStatus": "public"},
                },
            ).execute()
            chosen_pid = str(created["id"])

    if chosen_pid and mp.exists() and chosen_pid != cached_pid:
        try:
            meta["playlist_id"] = chosen_pid
            mp.write_text(json.dumps(meta, indent=2), encoding="utf-8")
            log_msg(f"[{slot_id}] Synced verified playlist_id -> {chosen_pid}")
        except Exception:
            pass
    return chosen_pid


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
    fresh_env = load_env(HARMIS_ROOT / ".env")
    active_ids = [k for k, v in SLOTS.items() if v.get("mode") == "active"]
    standalone_ids = [k for k, v in SLOTS.items() if v.get("mode") != "active"]
    snap: dict[str, Any] = {
        "updated_at": dt.datetime.now(IST).isoformat(),
        "port": PORT,
        "active_total": len(active_ids),
        "active_connected": 0,
        "active_expired": 0,
        "ig_active_total": len(active_ids),
        "ig_active_connected": 0,
        "ig_email_locked": LOCKED_IG_EMAIL,
        "standalone_total": len(standalone_ids),
        "total_channels": len(SLOTS),
        "connected_channels": 0,
        "receipts_count": len(rec),
        "slots": {},
    }
    for sid, cfg in SLOTS.items():
        tok = cfg["token_targets"][0]
        token_exists = tok.exists() and tok.stat().st_size > 40
        th = TOKEN_HEALTH.get(sid) or {}
        token_expired = bool(token_exists and th.get("expired"))
        connected = bool(token_exists and not token_expired)
        ig_st = _get_ig_slot_status(sid, fresh_env)
        if connected:
            snap["connected_channels"] += 1
            if cfg.get("mode") == "active":
                snap["active_connected"] += 1
        elif token_expired and cfg.get("mode") == "active":
            snap["active_expired"] += 1
        if cfg.get("mode") == "active" and ig_st["connected"]:
            snap["ig_active_connected"] += 1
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
            "mode": cfg.get("mode", "active"),
            "region": cfg["region"],
            "connected": connected,
            "token_expired": token_expired,
            "token_reason": str(th.get("reason") or ""),
            "channel_title": meta.get("youtube_title", ""),
            "custom_url": meta.get("custom_url", ""),
            "channel_id": meta.get("youtube_channel_id", ""),
            "ig_connected": ig_st["connected"],
            "ig_handle": ig_st["handle"],
            "ig_user_id": ig_st["user_id"],
            "ig_keyword": ig_st["keyword"],
            "ig_email_alias": ig_st["email_alias"],
            "queue_total": len(q),
            "uploaded": done,
            "pending": len(q) - done,
            "qa_passed": qa_c.get("passed", 0),
            "qa_checked": qa_c.get("checked", 0),
            "job": PAUSED_TODAY.get(sid) or ACTIVE_JOBS.get(sid, "idle"),
        }
    STATUS_PATH.parent.mkdir(parents=True, exist_ok=True)
    STATUS_PATH.write_text(json.dumps(snap, indent=2, ensure_ascii=False), encoding="utf-8")


def _ensure_youtube_safe_mp4(mp4: Path, slot_id: str) -> Path:
    """Return a < 480 MB faststart MP4 copy if `mp4` is oversized so YouTube never stalls at dur=P0D."""
    try:
        size_bytes = mp4.stat().st_size
    except OSError:
        return mp4
    if size_bytes <= 480 * 1024 * 1024:
        return mp4
    for cand_name in ("video_clean_yt.mp4", f"{mp4.stem}_faststart.mp4"):
        cand = mp4.with_name(cand_name)
        if cand.exists() and 1_000_000 < cand.stat().st_size <= 480 * 1024 * 1024:
            log_msg(f"[{slot_id}] Using clean faststart MP4 ({cand.stat().st_size // (1024 * 1024)} MB): {cand.name}")
            return cand
    out_clean = mp4.with_name(f"{mp4.stem}_faststart.mp4")
    log_msg(f"[{slot_id}] Source MP4 is {size_bytes // (1024 * 1024)} MB (>480 MB) -> creating +faststart copy to prevent dur=P0D stall...")
    try:
        subprocess.run(
            [
                "ffmpeg", "-y", "-v", "error", "-i", str(mp4),
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p",
                "-maxrate", "4500k", "-bufsize", "9M",
                "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart",
                str(out_clean),
            ],
            check=True,
        )
        if out_clean.exists() and out_clean.stat().st_size > 1_000_000:
            log_msg(f"[{slot_id}] Faststart MP4 ready ({out_clean.stat().st_size // (1024 * 1024)} MB): {out_clean.name}")
            return out_clean
    except Exception as fe:
        log_msg(f"[{slot_id}] Faststart transcode warn (using original MP4): {str(fe)[:140]}")
    return mp4


def _validate_mp4_before_upload(mp4: Path, slot_id: str) -> tuple[bool, str]:
    """Verify via ffprobe that `mp4` has playable duration >= 10s, HD/SD video stream, and audio."""
    try:
        pr = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,width,height", "-of", "json", str(mp4)],
            capture_output=True, text=True, timeout=15, check=True,
        )
        info = json.loads(pr.stdout or "{}")
        dur = float((info.get("format") or {}).get("duration") or 0.0)
        streams = info.get("streams") or []
        v_streams = [s for s in streams if s.get("codec_type") == "video"]
        a_streams = [s for s in streams if s.get("codec_type") == "audio"]
        if dur < 10.0:
            return False, f"duration {dur:.1f}s < 10s"
        if not v_streams:
            return False, "missing video stream"
        vw = int(v_streams[0].get("width") or 0)
        vh = int(v_streams[0].get("height") or 0)
        if vw < 360 or vh < 360:
            return False, f"resolution {vw}x{vh} < 360px"
        if not a_streams:
            return False, "missing audio stream"
        return True, f"{vw}x{vh} {dur:.1f}s"
    except Exception as exc:
        return False, f"ffprobe failed: {str(exc)[:100]}"


def _auto_heal_audio_if_needed(mp4: Path, slot_id: str) -> Path:
    """Remaster audio to -14.2 LUFS / -2.2 dBTP if qa_audio/audio_report.json flagged FAIL."""
    aud_rep = mp4.parent / "qa_audio" / "audio_report.json"
    if not aud_rep.exists():
        return mp4
    try:
        rep = json.loads(aud_rep.read_text(encoding="utf-8"))
        if str(rep.get("verdict") or "").upper() != "FAIL":
            return mp4
        fails_txt = " ".join(str(x).lower() for x in (rep.get("fails") or []))
        if "lufs" not in fails_txt and "peak" not in fails_txt:
            return mp4
        healed = mp4.with_name(f"{mp4.stem}_lufs14.mp4")
        if healed.exists() and healed.stat().st_size > 500_000:
            return healed
        log_msg(f"[{slot_id}] Auto-healing failed audio LUFS/TruePeak on {mp4.name} -> -14.2 LUFS / -2.2 dBTP...")
        subprocess.run(
            [
                "ffmpeg", "-y", "-v", "error", "-i", str(mp4),
                "-c:v", "copy",
                "-af", "loudnorm=I=-14.2:TP=-2.2:LRA=7,alimiter=limit=0.7499:attack=5:release=50",
                "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart",
                str(healed),
            ],
            check=True,
            timeout=120,
        )
        if healed.exists() and healed.stat().st_size > 500_000:
            return healed
    except Exception as exc:
        log_msg(f"[{slot_id}] Audio self-heal note: {str(exc)[:120]}")
    return mp4


MAX_YOUTUBE_SAFE_DAILY_UPLOADS = 3


def run_upload_wave(slot_id: str, limit: int = 2, target_mp4: str | None = None) -> list[dict[str, Any]]:
    slot_id = canonical_slot(slot_id)
    limit = max(1, min(int(limit), MAX_YOUTUBE_SAFE_DAILY_UPLOADS))
    with LOCK:
        if ACTIVE_JOBS.get(slot_id) == "running":
            log_msg(f"[{slot_id}] Upload job already running, skipping duplicate trigger.")
            return []
        ACTIVE_JOBS[slot_id] = "running"
    write_status_snapshot()

    results: list[dict[str, Any]] = []
    try:
        cfg = SLOTS[slot_id]
        receipts = load_receipts().get("uploads", {})
        today_ist = dt.datetime.now(IST).strftime("%Y-%m-%d")
        uploaded_today_count = sum(
            1
            for rk, r in receipts.items()
            if not rk.startswith("live:")
            and canonical_slot(str(r.get("slot_id") or "")) == slot_id
            and str(r.get("uploaded_at") or "").startswith(today_ist)
            and not r.get("skipped_duplicate_of")
        )
        remaining_safe = MAX_YOUTUBE_SAFE_DAILY_UPLOADS - uploaded_today_count
        if remaining_safe <= 0:
            msg = f"YouTube Safe Daily Limit ({MAX_YOUTUBE_SAFE_DAILY_UPLOADS}/day) reached for {slot_id} — protects impressions & notifications!"
            PAUSED_TODAY[slot_id] = msg
            log_msg(f"[{slot_id}] {msg}")
            mark_daily_run(slot_id)
            return []
        limit = min(limit, remaining_safe)
        yt = get_yt_service_for_slot(slot_id)
        queue = build_queue_for_slot(slot_id, force_refresh=True)
        pending = [it for it in queue if it["key"] not in receipts]
        if not pending:
            log_msg(f"[{slot_id}] All {len(queue)} queued videos are already uploaded!")
            return []

        # Balance daily 3-video cadence per channel: 1st Short -> Flagship Long-Form -> 2nd Short
        uploaded_today_shorts = sum(
            1
            for rk, r in receipts.items()
            if not rk.startswith("live:")
            and canonical_slot(str(r.get("slot_id") or "")) == slot_id
            and str(r.get("uploaded_at") or "").startswith(today_ist)
            and not r.get("skipped_duplicate_of")
            and "/shorts/" in str(r.get("url") or "").lower()
        )
        uploaded_today_longs = max(0, uploaded_today_count - uploaded_today_shorts)
        prefer_long_next = (uploaded_today_shorts >= 1) and (uploaded_today_longs == 0)
        if target_mp4:
            norm_tgt = os.path.normcase(os.path.abspath(target_mp4))
            exact = [it for it in pending if os.path.normcase(os.path.abspath(str(it["mp4"]))) == norm_tgt]
            if exact:
                pending = exact
        pending.sort(
            key=lambda it: (
                0 if (
                    "_m1s" in str(it.get("key") or "")
                    or "_m1l" in str(it.get("key") or "")
                    or "_m1s" in str(it.get("mp4") or "")
                    or "_m1l" in str(it.get("mp4") or "")
                ) else 1,
                0 if (bool(it.get("is_short", True)) is not prefer_long_next) else 1,
            )
        )
        batch = pending[:limit]
        taken_for_slot = {
            r.get("publish_at", "")
            for r in receipts.values()
            if r.get("slot_id") in (slot_id, "neuralvortex" if slot_id == "in1" else slot_id) and r.get("publish_at")
        }
        sched_slots = next_publish_slots_utc(cfg["tz"], cfg["slots_local"], len(batch), taken_utc=taken_for_slot)
        already_has_live = any(
            (r.get("slot_id") in (slot_id, "neuralvortex" if slot_id == "in1" else slot_id))
            for r in receipts.values()
        )

        for idx, item in enumerate(batch):
            mp4 = Path(item["mp4"])
            if not mp4.exists():
                log_msg(f"[{slot_id}] SKIP missing file: {mp4}")
                continue
            mp4_ok, mp4_info = _validate_mp4_before_upload(mp4, slot_id)
            if not mp4_ok:
                log_msg(f"[{slot_id}] SKIP corrupt/invalid MP4 ({mp4_info}): {mp4.name}")
                continue
            try:
                from autonomous_yt_guardian import is_off_niche, enrich_video_seo
            except Exception:
                is_off_niche = None
                enrich_video_seo = None
            if is_off_niche is not None:
                off_flag, off_why = is_off_niche(slot_id, item["title"], str(item.get("description") or ""))
                if off_flag:
                    log_msg(f"[{slot_id}] [BLOCKED OFF-NICHE] '{item['title']}' ({off_why})")
                    continue
            try:
                sys.path.insert(0, str(HARMIS_ROOT))
                from harmis.account_dedup_guard import find_duplicate_on_account, record_in_ledger
                dup = find_duplicate_on_account(
                    yt,
                    item["title"],
                    is_short=bool(item.get("is_short", True)),
                    allow_companion_pair=True,
                )
                if dup:
                    log_msg(
                        f"[{slot_id}] BLOCKED DUPLICATE STORY ON {dup['channel_id']}: "
                        f"'{item['title']}' overlaps '{dup['existing_title']}' ({dup['existing_video_id']}, shared={dup['shared_tokens']})"
                    )
                    save_receipt(item["key"], {
                        "slot_id": slot_id,
                        "key": item["key"],
                        "title": item["title"],
                        "skipped_duplicate_of": dup["existing_video_id"],
                        "uploaded_at": dt.datetime.now(IST).isoformat(),
                    })
                    continue
            except Exception as dedup_e:
                log_msg(f"[{slot_id}] dedup check note: {str(dedup_e)[:100]}")
            publish_now = (idx == 0 and not already_has_live)
            status_obj: dict[str, Any] = {
                "privacyStatus": "public" if publish_now else "private",
                "selfDeclaredMadeForKids": False,
            }
            publish_at = None
            if not publish_now:
                publish_at = sched_slots[min(idx, len(sched_slots) - 1)]
                status_obj["publishAt"] = publish_at

            # Setting #12 & #13 (gjbhKYSvqf8): Default Category + Pre-Filled Default Video Description Footer
            cfg_15_path = HARMIS_ROOT / "channels" / "channel_15_settings_config.json"
            s15 = (json.loads(cfg_15_path.read_text(encoding="utf-8")).get(slot_id) or {}) if cfg_15_path.exists() else {}
            footer = str(s15.get("default_description_footer") or "")
            raw_desc = str(item.get("description") or "")
            raw_tags = [str(t)[:40] for t in (item.get("tags") or [])]
            if enrich_video_seo is not None:
                raw_desc, raw_tags, _ = enrich_video_seo(
                    slot_id,
                    item["title"],
                    raw_desc,
                    raw_tags,
                    bool(item.get("is_short", True)),
                )
            if footer and "nkur0012@gmail.com" not in raw_desc:
                full_desc = (raw_desc[: (4900 - len(footer))].rstrip() + footer)[:4900]
            else:
                full_desc = raw_desc[:4900]

            body = {
                "snippet": {
                    "title": item["title"][:100],
                    "description": full_desc,
                    "tags": raw_tags[:20],
                    "categoryId": str(item.get("category_id") or s15.get("default_category_id") or cfg["default_cat"]),
                    "defaultLanguage": item.get("lang") or cfg["default_lang"],
                    "defaultAudioLanguage": item.get("lang") or cfg["default_lang"],
                },
                "status": status_obj,
            }
            upload_mp4 = _auto_heal_audio_if_needed(_ensure_youtube_safe_mp4(mp4, slot_id), slot_id)
            log_msg(f"[{slot_id}] Uploading ({idx+1}/{len(batch)}) [{'PUBLIC NOW' if publish_now else f'SCHEDULED {publish_at}'}]: {item['title']}")
            req = yt.videos().insert(
                part="snippet,status",
                body=body,
                media_body=MediaFileUpload(str(upload_mp4), mimetype="video/mp4", chunksize=8 * 1024 * 1024, resumable=True),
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

            playlist_added = False
            try:
                pl_id = ensure_slot_playlist(yt, slot_id)
                if pl_id:
                    yt.playlistItems().insert(
                        part="snippet",
                        body={"snippet": {"playlistId": pl_id, "resourceId": {"kind": "youtube#video", "videoId": vid}}},
                    ).execute()
                    playlist_added = True
            except Exception as ple:
                log_msg(f"[{slot_id}] Playlist add skipped: {str(ple)[:95]}")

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
                "playlist_added": playlist_added,
                "uploaded_at": dt.datetime.now(IST).isoformat(),
            }
            save_receipt(item["key"], rec_entry)
            try:
                from harmis.account_dedup_guard import list_account_videos, record_in_ledger
                ch_live_id, _, _ = list_account_videos(yt, max_results=5)
                record_in_ledger(ch_live_id, vid, item["title"], bool(item.get("is_short", True)), actual_privacy)
            except Exception:
                pass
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

            try:
                sys.path.insert(0, str(HARMIS_ROOT))
                from harmis.yt_ig_autosync_bridge import on_youtube_uploaded
                sync_res = on_youtube_uploaded(
                    slot_alias=slot_id,
                    channel_id=cfg["channel_id"],
                    yt_video_id=vid,
                    yt_url=url,
                    mp4_path=mp4,
                    title=item["title"],
                    description=item.get("description") or "",
                    notify_telegram=True,
                )
                rec_entry["cta_keyword"] = sync_res.get("cta_keyword")
                rec_entry["instagram_mirror"] = sync_res.get("instagram")
                save_receipt(item["key"], rec_entry)
                ig_m = sync_res.get("instagram") or {}
                if ig_m.get("ok"):
                    log_msg(f"[{slot_id}] AUTO-MIRRORED TO INSTAGRAM OK -> media_id={ig_m.get('media_id')} (Keyword={sync_res.get('cta_keyword')})")
                else:
                    log_msg(f"[{slot_id}] Registered <5s Auto-Reply (Keyword={sync_res.get('cta_keyword')}) + Queued IG Reel for auto-drain!")
            except Exception as sync_err:
                log_msg(f"[{slot_id}] YT->IG auto-sync warn: {sync_err}")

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
        err_l = str(e).lower()
        if "invalid_grant" in err_l or "token has been expired" in err_l or "revoked" in err_l:
            TOKEN_HEALTH[slot_id] = {"exists": True, "ok": False, "expired": True, "reason": "7-Day OAuth Expired (invalid_grant)", "checked_at": time.time()}
            PAUSED_TODAY[slot_id] = "7-Day OAuth Expired — Click 1-Click Re-Auth YT"
        log_msg(f"[{slot_id}] Upload error: {e}")
        traceback.print_exc(limit=3)
    finally:
        if results:
            mark_daily_run(slot_id)
        with LOCK:
            ACTIVE_JOBS[slot_id] = "idle"
        write_status_snapshot()
    if results:
        mark_daily_run(slot_id)
        threading.Thread(target=_sync_cloud_and_github_async, daemon=True).start()
    return results


_DASHBOARD_CSS = r"""
body{font-family:system-ui,-apple-system,sans-serif;background:#f8fafc;color:#0f172a;max-width:1180px;margin:20px auto;padding:0 16px}
table{width:100%;border-collapse:collapse;background:#fff;border-radius:10px;overflow:hidden;border:1px solid #e2e8f0}
th,td{padding:9px 10px;border-bottom:1px solid #e2e8f0;text-align:left;font-size:13px}
th{background:#f1f5f9}
.top-bar{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;margin-bottom:12px}
.filter-bar{display:flex;flex-wrap:wrap;gap:6px;align-items:center}
.filter-btn{background:#fff;color:#334155;border:1px solid #cbd5e1;padding:7px 13px;border-radius:999px;font-weight:700;font-size:12px;cursor:pointer}
.filter-btn.active{background:#0f172a;color:#fff;border-color:#0f172a}
.stat-row{display:flex;flex-wrap:wrap;gap:8px;margin:8px 0 14px 0}
.stat-pill{background:#fff;border:1px solid #cbd5e1;padding:6px 12px;border-radius:999px;font-size:12px;font-weight:700;color:#0f172a}
.dual-grid{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:12px}
.dual-grid.single-col{grid-template-columns:1fr}
.pane-box{background:#f8fafc;border:1px solid #e2e8f0;border-radius:10px;padding:12px}
.ig-pane-box{background:#faf5ff;border:1px solid #d8b4fe;border-radius:10px;padding:12px}
.btn-row{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin-top:8px}
.mini-btn{background:#f1f5f9;color:#0f172a;border:1px solid #94a3b8;padding:6px 10px;border-radius:7px;font-weight:700;font-size:12px;cursor:pointer;text-decoration:none;display:inline-block}
.ig-form{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin-top:10px}
.ig-form input[type="password"],.ig-form input[type="text"]{padding:7px 10px;border-radius:7px;border:1px solid #c084fc;font-size:12px;background:#fff}
@media (max-width:820px){.dual-grid{grid-template-columns:1fr}}
"""

_DASHBOARD_JS = r"""
<script>
const BASE_PREFIX = location.pathname.startsWith('/laptop') ? '/laptop' : '';
let autoRefreshEnabled = true;

function copyText(btn, text, okLabel) {
  const orig = btn.dataset.orig || btn.innerText;
  btn.dataset.orig = orig;
  const markCopied = () => {
    btn.innerText = okLabel || 'Copied \u2713';
    setTimeout(() => { btn.innerText = orig; }, 1800);
  };
  if (navigator.clipboard && navigator.clipboard.writeText) {
    navigator.clipboard.writeText(text).then(markCopied).catch(() => fallbackCopy(text, markCopied));
  } else {
    fallbackCopy(text, markCopied);
  }
}

function fallbackCopy(text, done) {
  const ta = document.createElement('textarea');
  ta.value = text;
  ta.style.position = 'fixed';
  ta.style.opacity = '0';
  document.body.appendChild(ta);
  ta.select();
  try { document.execCommand('copy'); } catch (e) {}
  document.body.removeChild(ta);
  done();
}

function setView(mode) {
  const ytPanes = document.querySelectorAll('.yt-pane');
  const igPanes = document.querySelectorAll('.ig-pane');
  const grids = document.querySelectorAll('.dual-grid');
  ytPanes.forEach(el => { el.style.display = (mode === 'ig') ? 'none' : ''; });
  igPanes.forEach(el => { el.style.display = (mode === 'yt') ? 'none' : ''; });
  grids.forEach(el => { el.classList.toggle('single-col', mode !== 'all'); });
  ['all', 'yt', 'ig'].forEach(m => {
    const b = document.getElementById('view-btn-' + m);
    if (b) b.classList.toggle('active', m === mode);
  });
  try { sessionStorage.setItem('harmis_hub_view', mode); } catch (e) {}
}

function toggleAutoRefresh() {
  autoRefreshEnabled = !autoRefreshEnabled;
  const b = document.getElementById('auto-refresh-btn');
  if (b) b.innerText = autoRefreshEnabled ? 'Auto-Refresh: ON (45s)' : 'Auto-Refresh: Paused';
}

async function loadCloudBotStatus() {
  const pill = document.getElementById('cloud-bot-pill');
  if (!pill) return;
  try {
    const r = await fetch(BASE_PREFIX + '/cloud-bot-status');
    const d = await r.json();
    if (d && d.ok) {
      const m = String(d.service || '').match(/v\d+\.\d+/);
      const ver = m ? m[0] : 'v4.5';
      pill.style.background = '#dcfce7';
      pill.style.borderColor = '#4ade80';
      pill.style.color = '#166534';
      pill.innerText = `24/7 Cloud Bot (${ver}): LIVE \u00b7 ${d.yt_channels_synced || 0} YT / ${d.ig_accounts_synced || 0} IG`;
    } else {
      pill.style.background = '#fef3c7';
      pill.style.color = '#92400e';
      pill.innerText = '24/7 Cloud Bot: Offline/Check';
    }
  } catch (e) {
    pill.style.background = '#fee2e2';
    pill.style.color = '#991b1b';
    pill.innerText = '24/7 Cloud Bot: Unreachable';
  }
}

setInterval(() => {
  if (!autoRefreshEnabled) return;
  const ae = document.activeElement;
  if (ae && ['INPUT', 'TEXTAREA', 'SELECT'].includes(ae.tagName)) return;
  const hasDraftToken = Array.from(document.querySelectorAll('input[name="ig_token"]')).some(i => i.value.trim().length > 0);
  if (hasDraftToken) return;
  location.reload();
}, 45000);

window.addEventListener('DOMContentLoaded', () => {
  loadCloudBotStatus();
  try {
    const saved = sessionStorage.getItem('harmis_hub_view');
    if (saved && ['all', 'yt', 'ig'].includes(saved)) setView(saved);
  } catch (e) {}
});
</script>
"""


def render_dashboard_html(msg: str = "") -> str:
    receipts = load_receipts().get("uploads", {})
    qa = load_qa_summary()
    qa_channels = qa.get("channels") or {}
    brand_master_p = HARMIS_ROOT / "channels" / "viral_branding_master.json"
    brand_master = json.loads(brand_master_p.read_text(encoding="utf-8")) if brand_master_p.exists() else {}
    fresh_env = load_env(HARMIS_ROOT / ".env")

    ig_q_path = VAULT_ROOT / "Drive_Vault" / "Instagram_Reels_Guides" / "pending_ig_mirror_queue.json"
    ig_q_items: list[dict[str, Any]] = []
    if ig_q_path.exists():
        try:
            loaded_q = json.loads(ig_q_path.read_text(encoding="utf-8"))
            if isinstance(loaded_q, list):
                ig_q_items = loaded_q
        except Exception:
            ig_q_items = []
    ig_q_cnt = len(ig_q_items)
    ig_q_by_slot: dict[str, int] = {}
    for q_it in ig_q_items:
        q_sid = canonical_slot(str(q_it.get("slot") or q_it.get("slot_id") or ""))
        if q_sid:
            ig_q_by_slot[q_sid] = ig_q_by_slot.get(q_sid, 0) + 1

    ig_statuses = {sid: _get_ig_slot_status(sid, fresh_env) for sid in SLOTS}

    def render_section(title: str, slot_ids: list[str]) -> str:
        cards = []
        for sid in slot_ids:
            cfg = SLOTS[sid]
            bcfg = brand_master.get(sid) or {}
            b_name = bcfg.get("name") or cfg["label"]
            b_handle = (bcfg.get("handles") or [cfg["handles"]])[0]
            b_tagline = bcfg.get("tagline") or cfg["niche"]
            b_accent = bcfg.get("accent") or "#2563eb"
            tok = cfg["token_targets"][0]
            token_exists = tok.exists() and tok.stat().st_size > 40
            th = TOKEN_HEALTH.get(sid) or {}
            token_expired = bool(token_exists and th.get("expired"))
            connected = bool(token_exists and not token_expired)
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
            yt_cid = meta.get("youtube_channel_id") or ""
            dup_of = _is_duplicate_channel_id(sid, yt_cid) if (connected and yt_cid) else None
            pl_id = meta.get("playlist_id") or ""
            pl_badge = (
                f' <a href="https://www.youtube.com/playlist?list={html.escape(pl_id)}" target="_blank" style="background:#dbeafe;color:#1e40af;padding:2px 8px;border-radius:999px;font-size:11px;font-weight:700;text-decoration:none">PLAYLIST LIVE &nearr;</a>'
                if pl_id
                else ""
            )
            dup_badge = (
                f' <span style="background:#fef3c7;color:#92400e;padding:2px 8px;border-radius:999px;font-size:11px;font-weight:700">SHARED WITH {html.escape(dup_of.upper())}</span>'
                if dup_of
                else ""
            )
            if token_expired:
                yt_status_badge = f'<span style="background:#fee2e2;color:#991b1b;border:1px solid #fca5a5;padding:3px 9px;border-radius:999px;font-size:11px;font-weight:800">YT: 7-DAY OAUTH EXPIRED — RE-AUTH NEEDED ({html.escape(ch_label)})</span>'
            elif connected:
                yt_status_badge = f'<span style="background:#dcfce7;color:#166534;padding:3px 9px;border-radius:999px;font-size:11px;font-weight:700">YT: CONNECTED ({html.escape(ch_label)})</span>{pl_badge}{dup_badge}'
            else:
                yt_status_badge = '<span style="background:#fee2e2;color:#991b1b;padding:3px 9px;border-radius:999px;font-size:11px;font-weight:700">YT: CONNECT NEEDED</span>'
            ig_st = ig_statuses.get(sid) or _get_ig_slot_status(sid, fresh_env)
            ig_h = ig_st["handle"]
            ig_connected_slot = bool(ig_st["connected"])
            ig_status_badge = (
                f'<span style="background:#f3e8ff;color:#6b21a8;border:1px solid #c084fc;padding:3px 9px;border-radius:999px;font-size:11px;font-weight:700">IG: CONNECTED (@{html.escape(ig_h)})</span>'
                if ig_connected_slot
                else f'<span style="background:#fef3c7;color:#92400e;border:1px solid #fcd34d;padding:3px 9px;border-radius:999px;font-size:11px;font-weight:700">IG: SETUP NEEDED (@{html.escape(ig_h)})</span>'
            )
            job_state = PAUSED_TODAY.get(sid) or ACTIVE_JOBS.get(sid, "idle")
            brand_note = BRAND_STATE.get(sid, "")
            studio_profile_url = (
                f"https://studio.youtube.com/channel/{yt_cid}/editing"
                if yt_cid
                else "https://studio.youtube.com/"
            )
            if token_expired:
                action_btn = (
                    f'<a href="/auth/{sid}" style="background:#dc2626;color:#fff;padding:8px 12px;border-radius:8px;text-decoration:none;font-weight:700;font-size:12px">1-Click Re-Auth YT &rarr;</a>'
                    f'<a href="{studio_profile_url}" target="_blank" style="background:#ea580c;color:#fff;padding:7px 10px;border-radius:8px;text-decoration:none;font-weight:600;font-size:12px">Studio &nearr;</a>'
                    f'<a href="/open-kit/{sid}" style="background:#0f172a;color:#fff;padding:7px 10px;border-radius:8px;text-decoration:none;font-weight:600;font-size:12px">Avatar</a>'
                )
            elif connected:
                action_btn = (
                    f'<a href="/upload/{sid}?limit=2" style="background:#2563eb;color:#fff;padding:7px 11px;border-radius:8px;text-decoration:none;font-weight:600;font-size:12px">Upload Next 2</a>'
                    f'<a href="/upload/{sid}?limit=3" style="background:#0f766e;color:#fff;padding:7px 11px;border-radius:8px;text-decoration:none;font-weight:600;font-size:12px">Safe Daily Max (3)</a>'
                    f'<a href="/brand/{sid}" style="background:#7c3aed;color:#fff;padding:7px 11px;border-radius:8px;text-decoration:none;font-weight:600;font-size:12px">15 YT Settings</a>'
                    f'<a href="{studio_profile_url}" target="_blank" style="background:#ea580c;color:#fff;padding:7px 10px;border-radius:8px;text-decoration:none;font-weight:600;font-size:12px">Studio &nearr;</a>'
                    f'<a href="/open-kit/{sid}" style="background:#0f172a;color:#fff;padding:7px 10px;border-radius:8px;text-decoration:none;font-weight:600;font-size:12px">Avatar</a>'
                    f'<a href="/auth/{sid}" style="background:#475569;color:#fff;padding:7px 10px;border-radius:8px;text-decoration:none;font-size:12px">Switch YT</a>'
                )
            else:
                action_btn = (
                    f'<button type="button" class="mini-btn" onclick="copyText(this, {html.escape(json.dumps(b_name))}, \'Copied Name \u2713\')">Copy Name</button>'
                    f'<button type="button" class="mini-btn" onclick="copyText(this, {html.escape(json.dumps(b_handle.lstrip("@")))}, \'Copied Handle \u2713\')">Copy Handle</button>'
                    f'<a href="https://www.youtube.com/channel_switcher" target="_blank" style="background:#1e293b;color:#fff;padding:8px 11px;border-radius:8px;text-decoration:none;font-weight:700;font-size:12px">+ Create YT &nearr;</a>'
                    f'<a href="/auth/{sid}" style="background:#dc2626;color:#fff;padding:8px 12px;border-radius:8px;text-decoration:none;font-weight:700;font-size:12px">1-Click Connect YT &rarr;</a>'
                    f'<a href="/open-kit/{sid}" style="background:#0f766e;color:#fff;padding:8px 10px;border-radius:8px;text-decoration:none;font-weight:600;font-size:12px">Avatar &amp; Kit</a>'
                )
            brand_line = f' | <b>Branding:</b> {html.escape(brand_note)}' if brand_note else ''

            if cfg.get("mode") == "active":
                backups_list = ", ".join(ig_st.get("backups") or [])
                backups_line = f' · <b>Backups:</b> {html.escape(backups_list)}' if backups_list else ""
                slot_q_cnt = ig_q_by_slot.get(sid, 0)
                ig_uid_txt = f' · <b>UID:</b> <code>{html.escape(ig_st["user_id"])}</code>' if ig_st["user_id"] else ""
                ig_ext_link = (
                    f'<a href="https://www.instagram.com/{html.escape(ig_h)}/" target="_blank" style="background:#7e22ce;color:#fff;padding:6px 10px;border-radius:7px;text-decoration:none;font-weight:700;font-size:12px">Open IG Profile &nearr;</a>'
                    if ig_connected_slot
                    else '<a href="https://www.instagram.com/accounts/emailsignup/" target="_blank" style="background:#7e22ce;color:#fff;padding:6px 10px;border-radius:7px;text-decoration:none;font-weight:700;font-size:12px">Create on IG &nearr;</a>'
                )
                ig_submit_label = f"Update {sid.upper()} IG Token" if ig_connected_slot else f"Connect {sid.upper()} IG &amp; Sync &rarr;"
                ig_disconnect_form = (
                    f'<form method="POST" action="/disconnect-instagram" style="display:inline;margin-left:auto" onsubmit="return confirm(\'Disconnect Instagram for {html.escape(sid.upper())}?\');">'
                    f'<input type="hidden" name="ig_slot" value="{html.escape(sid)}">'
                    f'<button type="submit" style="background:#fff;color:#b91c1c;border:1px solid #fca5a5;padding:7px 10px;border-radius:7px;font-weight:700;font-size:11px;cursor:pointer">Disconnect</button>'
                    f'</form>'
                ) if ig_connected_slot else ""
                body_html = f"""
                <div class="dual-grid">
                  <div class="pane-box yt-pane">
                    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px">
                      <b style="color:#1e293b;font-size:13px">YouTube ({html.escape(ch_label)})</b>
                      <span style="font-size:11px;color:#475569"><b>State:</b> {html.escape(job_state)}</span>
                    </div>
                    <p style="color:#334155;margin:0 0 6px 0;font-size:12px"><b>Handle:</b> <code>{html.escape(b_handle)}</code> · {html.escape(b_tagline)}</p>
                    <p style="margin:0;font-size:12px;color:#0f172a"><b>Ready:</b> {len(q)} | <b>Uploaded:</b> {done} | <b>Pending:</b> {len(q)-done}{brand_line}</p>
                    <div class="btn-row">{action_btn}</div>
                  </div>
                  <div class="ig-pane-box ig-pane">
                    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;gap:6px;flex-wrap:wrap">
                      <b style="color:#581c87;font-size:13px">Instagram (@{html.escape(ig_h)})</b>
                      <span style="font-size:11px;color:#6b21a8;font-weight:700">Keyword: <code>{html.escape(ig_st['keyword'])}</code> · Queued Reels: {slot_q_cnt}</span>
                    </div>
                    <p style="margin:0 0 6px 0;font-size:12px;color:#3b0764"><b>Email (Locked):</b> <code>{html.escape(LOCKED_IG_EMAIL)}</code> / <code>{html.escape(ig_st['email_alias'])}</code>{ig_uid_txt}{backups_line}</p>
                    <div class="btn-row">
                      <button type="button" class="mini-btn" onclick="copyText(this, {html.escape(json.dumps('@' + ig_h))}, 'Copied Handle \u2713')">Copy Handle</button>
                      <button type="button" class="mini-btn" onclick="copyText(this, {html.escape(json.dumps(ig_st['bio']))}, 'Copied Bio \u2713')">Copy Bio</button>
                      <button type="button" class="mini-btn" onclick="copyText(this, {html.escape(json.dumps(ig_st['email_alias']))}, 'Copied Email \u2713')">Copy Email</button>
                      <a href="/open-kit/{sid}" class="mini-btn">Open Avatar</a>
                      {ig_ext_link}
                    </div>
                    <form method="POST" action="/connect-instagram" class="ig-form">
                      <input type="hidden" name="ig_slot" value="{html.escape(sid)}">
                      <input name="ig_token" type="password" placeholder="Paste IG... or EAA... Meta Graph Token" required style="flex:1;min-width:170px">
                      <input name="ig_user_id" type="text" placeholder="Optional IG User ID" style="width:130px">
                      <button type="submit" style="background:#6d28d9;color:#fff;padding:7px 12px;border:0;border-radius:7px;font-weight:700;cursor:pointer;font-size:12px">{ig_submit_label}</button>
                    </form>
                    {f'<div style="display:flex;margin-top:6px">{ig_disconnect_form}</div>' if ig_disconnect_form else ''}
                  </div>
                </div>
                """
            else:
                body_html = f"""
                <div style="margin-top:8px">
                  <p style="color:#334155;margin:4px 0;font-size:12px"><b>Handle:</b> <code>{html.escape(b_handle)}</code> · {html.escape(b_tagline)}</p>
                  <p style="margin:0;font-size:12px;color:#0f172a"><b>Ready Queue:</b> {len(q)} videos | <b>Uploaded:</b> {done} | <b>Pending:</b> {len(q)-done} | <b>State:</b> {html.escape(job_state)}{brand_line}</p>
                  <div class="btn-row">{action_btn}</div>
                </div>
                """

            header_badges = f"{yt_status_badge} {ig_status_badge}" if cfg.get("mode") == "active" else yt_status_badge
            cards.append(f"""
            <div style="border:1px solid #cbd5e1;border-left:5px solid {html.escape(b_accent)};border-radius:12px;padding:14px;margin-bottom:14px;background:#fff">
              <div style="display:flex;gap:14px;align-items:center;flex-wrap:wrap">
                <img src="/asset/{sid}/avatar.png" alt="{html.escape(b_name)}" style="width:64px;height:64px;border-radius:50%;object-fit:cover;border:3px solid {html.escape(b_accent)};flex-shrink:0;background:#0f172a">
                <div style="flex:1;min-width:250px">
                  <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap">
                    <h3 style="margin:0;font-size:16px">{html.escape(b_name)} <span style="color:#64748b;font-weight:500;font-size:13px">({sid.upper()} · {cfg['region']})</span> {qa_badge}</h3>
                    <div style="display:flex;flex-wrap:wrap;gap:6px;align-items:center">{header_badges}</div>
                  </div>
                </div>
                <img src="/asset/{sid}/banner.png" alt="Banner" style="width:190px;height:62px;object-fit:cover;border-radius:8px;border:1px solid #cbd5e1;flex-shrink:0;background:#0f172a">
              </div>
              {body_html}
            </div>
            """)
        return f"<h2 style='margin:22px 0 10px 0;font-size:18px;color:#0f172a'>{html.escape(title)}</h2>" + "".join(cards)

    active_slots = [k for k, v in SLOTS.items() if v.get("mode") == "active"]
    standalone_slots = [k for k, v in SLOTS.items() if v.get("mode") != "active"]
    expired_active = [
        sid for sid in active_slots
        if SLOTS[sid]["token_targets"][0].exists()
        and SLOTS[sid]["token_targets"][0].stat().st_size > 40
        and bool((TOKEN_HEALTH.get(sid) or {}).get("expired"))
    ]
    pending_active = [
        sid for sid in active_slots
        if not (SLOTS[sid]["token_targets"][0].exists() and SLOTS[sid]["token_targets"][0].stat().st_size > 40)
    ]
    active_connected = sum(
        1 for sid in active_slots
        if sid not in expired_active and sid not in pending_active
    )
    need_auth_active = expired_active + pending_active
    ig_active_connected = sum(1 for sid in active_slots if ig_statuses[sid]["connected"])

    rec_rows = []
    for k, r in reversed(list(receipts.items())):
        kw_lbl = r.get("cta_keyword") or ("CLIP" if r.get("slot_id") == "livecut" else "CASE" if r.get("slot_id") == "in3" else "BODY" if r.get("slot_id") == "us1" else "SAFE" if r.get("slot_id") == "in2" else "AI")
        ig_m = r.get("instagram_mirror") or {}
        ig_lbl = (
            f'<span style="color:#16a34a;font-weight:700">LIVE ({html.escape(str(ig_m.get("media_id","")))})</span>'
            if ig_m.get("ok")
            else '<span style="color:#d97706;font-weight:600">Queued (Auto-Drain)</span>'
        )
        rec_rows.append(
            f"<tr><td><b>{html.escape(r.get('slot_id','').upper())}</b></td>"
            f"<td>{html.escape(r.get('title',''))}</td>"
            f"<td><a href='{html.escape(r.get('url',''))}' target='_blank'>{html.escape(r.get('url',''))}</a></td>"
            f"<td><code>{html.escape(str(kw_lbl))}</code></td>"
            f"<td>{ig_lbl}</td>"
            f"<td>{html.escape(r.get('actual_privacy',''))}</td>"
            f"<td>{html.escape(str(r.get('publish_at') or 'PUBLIC NOW'))}</td></tr>"
        )
    logs_html = "<br>".join(html.escape(l) for l in LIVE_LOGS[-35:])
    dash_key = _load_dashboard_key()
    mobile_cloud_url = (
        f"https://harmis-cloud-hub.nkur-harmis.workers.dev/?key={urllib.parse.quote(dash_key)}"
        if dash_key
        else "https://harmis-cloud-hub.nkur-harmis.workers.dev/"
    )
    mobile_laptop_url = (
        f"https://harmis-cloud-hub.nkur-harmis.workers.dev/laptop?key={urllib.parse.quote(dash_key)}"
        if dash_key
        else "https://harmis-cloud-hub.nkur-harmis.workers.dev/laptop"
    )
    live_link_file = VAULT_ROOT / "Drive_Vault" / "LIVE_MOBILE_LINK.txt"
    tunnel_url = ""
    if live_link_file.exists():
        m_tun = re.search(r"https://[a-z0-9-]+\.trycloudflare\.com[^\s]*", live_link_file.read_text(encoding="utf-8", errors="ignore"))
        if m_tun:
            tunnel_url = m_tun.group(0)

    verify_tok_file = HARMIS_ROOT / "secrets" / "ig_webhook_verify.txt"
    ig_verify_tok = verify_tok_file.read_text(encoding="utf-8").strip() if verify_tok_file.exists() else "harmis_ig_webhook_8d11c456a517d9d1"

    notice_map = {
        "sync_started": "Cloud Sync started in background — syncing YouTube + Instagram tokens & video mappings to Cloudflare v4.5!",
        "drain_started": "IG Reel Mirror drain started in background — queued vertical Reels will publish cleanly.",
    }
    if msg.startswith("ig_connected_"):
        notice_txt = f"Instagram connected for {msg.split('ig_connected_', 1)[1].upper()}! Synced to .env & Cloudflare 24/7 Worker."
    elif msg.startswith("ig_disconnected_"):
        notice_txt = f"Instagram disconnected for {msg.split('ig_disconnected_', 1)[1].upper()} and removed from local .env + Cloud sync queued."
    elif msg.startswith("opened_chrome_"):
        notice_txt = "Real Desktop Chrome mein Google OAuth / Publish App tabs khul gaye hain — Chrome window mein Allow dabayein!"
    elif msg in notice_map:
        notice_txt = notice_map[msg]
    else:
        notice_txt = msg

    notice_html = (
        f'<div id="flash-notice" style="background:#dcfce7;border:1px solid #4ade80;color:#166534;padding:10px 14px;border-radius:10px;margin:0 0 12px 0;display:flex;justify-content:space-between;align-items:center;font-size:13px;font-weight:700">'
        f'<span>&#9989; {html.escape(notice_txt)}</span>'
        f'<button type="button" onclick="this.parentElement.remove()" style="background:transparent;border:0;font-weight:800;cursor:pointer;color:#166534;font-size:15px">&times;</button>'
        f'</div>'
    ) if notice_txt else ""

    ig_strip_html = f"""
    <div style="border:2px solid #7e22ce;border-radius:14px;padding:15px 18px;margin:14px 0 18px 0;background:#faf5ff">
      <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px">
        <h2 style="margin:0;font-size:17px;color:#3b0764">Instagram Control &amp; Shared Webhook (<code>{html.escape(LOCKED_IG_EMAIL)}</code> ONLY)</h2>
        <span style="background:#f3e8ff;color:#6b21a8;padding:4px 10px;border-radius:999px;font-size:12px;font-weight:800">Active IG: {ig_active_connected}/{len(active_slots)} Connected</span>
      </div>
      <p style="margin:6px 0 8px 0;font-size:12.5px;color:#4c1d95;line-height:1.5">
        <b>Method 1 (Recommended — IG App Accounts Center):</b> 1st account (<code>@neuralvortex_ai</code>) <code>{html.escape(LOCKED_IG_EMAIL)}</code> se login/signup karein &rarr; Profile &rarr; <code>@username</code> &rarr; <b>Add Instagram account</b> se baaki 4 accounts add karein.<br>
        <b>Method 2 (Web Signup +alias):</b> Agar web alag email text maange, toh <code>nkur0012+in1@gmail.com</code>, <code>nkur0012+livecut@gmail.com</code>, <code>nkur0012+in3@gmail.com</code>, <code>nkur0012+us1@gmail.com</code>, <code>nkur0012+in2@gmail.com</code> use karein — sabhi OTP isi <code>{html.escape(LOCKED_IG_EMAIL)}</code> inbox mein aayenge.
      </p>
      <div class="btn-row">
        <button type="button" class="mini-btn" onclick="copyText(this, 'https://neuralvortex-ig-bot.nkur-harmis.workers.dev/', 'Copied Webhook \u2713')">Copy Webhook URL</button>
        <button type="button" class="mini-btn" onclick="copyText(this, {html.escape(json.dumps(ig_verify_tok))}, 'Copied Token \u2713')">Copy Verify Token</button>
        <button type="button" class="mini-btn" onclick="copyText(this, 'https://nkur0016.github.io/vault/', 'Copied Link \u2713')">Copy Bio Website</button>
        <a href="https://developers.facebook.com/apps/" target="_blank" style="background:#4c1d95;color:#fff;padding:7px 11px;border-radius:7px;text-decoration:none;font-weight:700;font-size:12px">Meta Developer Apps &nearr;</a>
        <a href="https://developers.facebook.com/tools/explorer/" target="_blank" style="background:#fff;color:#4c1d95;border:1px solid #c084fc;padding:6px 10px;border-radius:7px;text-decoration:none;font-weight:700;font-size:12px">Meta Token Explorer &nearr;</a>
        <a href="https://neuralvortex-ig-bot.nkur-harmis.workers.dev/setup" target="_blank" style="background:#fff;color:#4c1d95;border:1px solid #c084fc;padding:6px 10px;border-radius:7px;text-decoration:none;font-weight:700;font-size:12px">Cloud Bot /setup &nearr;</a>
      </div>
      <details style="margin-top:10px;background:#fff;border:1px solid #e9d5ff;border-radius:9px;padding:8px 12px">
        <summary style="cursor:pointer;font-size:12px;font-weight:700;color:#581c87">Optional: Mirror 1 Primary IG Account to All 5 Channels (<code>all_mirror</code> Fallback)</summary>
        <form method="POST" action="/connect-instagram" class="ig-form">
          <input type="hidden" name="ig_slot" value="all_mirror">
          <input name="ig_token" type="password" placeholder="Paste Primary IG... or EAA... Token for all_mirror" required style="flex:1;min-width:220px">
          <input name="ig_user_id" type="text" placeholder="Optional IG_USER_ID" style="width:170px">
          <button type="submit" style="background:#4f46e5;color:#fff;padding:7px 14px;border:0;border-radius:7px;font-weight:700;cursor:pointer;font-size:12px">Connect all_mirror &rarr;</button>
        </form>
      </details>
    </div>
    """

    js_open_pending = ";".join(f"window.open('/auth/{s}', '_blank')" for s in need_auth_active)
    multi_redirect_btn = (
        f'<button type="button" onclick="{js_open_pending}" style="background:#dc2626;color:#fff;padding:9px 16px;border:0;border-radius:9px;font-weight:800;cursor:pointer;font-size:12.5px;margin-top:6px">Re-Auth / Connect All {len(need_auth_active)} Pending YT Channels &nearr;</button>'
        if need_auth_active
        else '<span style="color:#15803d;font-weight:800">ALL 5 ACTIVE YOUTUBE CHANNELS CONNECTED &amp; VERIFIED!</span>'
    )
    reauth_btns = "".join(
        f'<a href="/auth/{html.escape(sid)}" style="background:#dc2626;color:#fff;padding:8px 13px;border-radius:8px;text-decoration:none;font-weight:800;font-size:12px">1-Click Re-Auth {html.escape(sid.upper())} &rarr;</a>'
        for sid in need_auth_active
    )
    reauth_banner_html = (
        f"""<div id="oauth-reauth-banner" style="background:#fef2f2;border:2px solid #ef4444;border-radius:14px;padding:15px 18px;margin:12px 0 16px 0">
          <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px">
            <h2 style="margin:0;font-size:16.5px;color:#991b1b">&#9888;&#65039; Action Required: {len(need_auth_active)} YouTube Channel(s) Need 1-Click OAuth Re-Auth ({', '.join(s.upper() for s in need_auth_active)})</h2>
            <span style="background:#fee2e2;color:#991b1b;padding:3px 10px;border-radius:999px;font-size:11.5px;font-weight:800">Google Testing-Mode 7-Day Token Limit</span>
          </div>
          <p style="margin:6px 0 10px 0;font-size:12.5px;color:#7f1d1d;line-height:1.5">
            Google OAuth App Testing mode har 7 din mein tokens expire kar deta hai. <b>Note:</b> Embedded IDE browser Google login block karta hai — neeche green button se <b>Real Chrome</b> kholein, pehle <b>PUBLISH APP</b> dabayein aur phir har channel par <b>Allow</b> karein:
          </p>
          <div class="btn-row">
            <a href="/open-chrome-auth/all" style="background:#16a34a;color:#fff;padding:8px 14px;border-radius:8px;text-decoration:none;font-weight:800;font-size:12px">Open All Re-Auth + Publish App in Real Chrome &nearr;</a>
            {reauth_btns}
            <a href="{html.escape(GCP_OAUTH_AUDIENCE_URL)}" target="_blank" style="background:#0f172a;color:#fff;padding:8px 14px;border-radius:8px;text-decoration:none;font-weight:800;font-size:12px">Fix Forever: Google Cloud Audience &rarr; Click PUBLISH APP &nearr;</a>
          </div>
        </div>"""
        if need_auth_active
        else ""
    )
    expired_stat_pill = (
        f'<span class="stat-pill" style="background:#fee2e2;border-color:#fca5a5;color:#991b1b">{len(expired_active)} OAuth Expired</span>'
        if expired_active
        else ""
    )

    standalone_html = f"""
    <details style="margin:24px 0;background:#f1f5f9;border:1px solid #cbd5e1;border-radius:12px;padding:14px 16px">
      <summary style="cursor:pointer;font-weight:700;font-size:15px;color:#334155">
        Standalone Channels Vault ({len(standalone_slots)} Pre-Built Channels &mdash; Parked Ready)
      </summary>
      <p style="font-size:13px;color:#475569;margin:8px 0 12px 0">
        Ye sabhi {len(standalone_slots)} standalone channels vault mein safe hain aur active 5-channel quota ko touch nahi karte.
      </p>
      {render_section("Standalone Ready-to-Deploy Channels", standalone_slots)}
    </details>
    """

    slot_vid_counts = {sid: 0 for sid in active_slots}
    for r in receipts.values():
        rs = canonical_slot(str(r.get("slot_id") or ""))
        if rs in slot_vid_counts:
            slot_vid_counts[rs] += 1
    slot_counts_html = " &middot; ".join(
        f"<code>{sid.upper()}</code>: {slot_vid_counts[sid]}" for sid in active_slots
    )
    hf_live = bool(fresh_env.get("HF_TOKEN") or fresh_env.get("HUGGINGFACE_HUB_TOKEN"))
    hf_badge_html = (
        '<b style="color:#16a34a">CONNECTED (nkur0012 &middot; ZeroGPU Spaces LIVE)</b>'
        if hf_live
        else '<span style="color:#d97706">Optional HF_TOKEN not set</span>'
    )

    return f"""<!doctype html>
<html><head><meta charset="utf-8"><title>Harmis Unified YouTube + Instagram 5-Channel Hub (+ {len(standalone_slots)} Standalone)</title>
<style>{_DASHBOARD_CSS}</style>
{_DASHBOARD_JS}
</head><body>
{notice_html}
<div class="top-bar">
  <div>
    <h1 style="margin:0 0 4px 0;font-size:22px">Harmis Unified YouTube + Instagram 5-Channel Hub</h1>
    <div style="font-size:13px;color:#475569">Manage <b>YouTube + Instagram</b> dono ek hi page par ({len(standalone_slots)} Standalone Vault channels included)</div>
  </div>
  <div class="filter-bar">
    <button type="button" id="view-btn-all" class="filter-btn active" onclick="setView('all')">All (YT + IG)</button>
    <button type="button" id="view-btn-yt" class="filter-btn" onclick="setView('yt')">YouTube Only</button>
    <button type="button" id="view-btn-ig" class="filter-btn" onclick="setView('ig')">Instagram Only</button>
    <button type="button" id="auto-refresh-btn" class="mini-btn" onclick="toggleAutoRefresh()">Auto-Refresh: ON (45s)</button>
    <button type="button" class="mini-btn" onclick="location.reload()">Refresh</button>
  </div>
</div>

<div class="stat-row">
  <span class="stat-pill" style="background:#dcfce7;border-color:#86efac;color:#166534">YouTube: {active_connected}/{len(active_slots)} Active</span>
  {expired_stat_pill}
  <span class="stat-pill" style="background:#f3e8ff;border-color:#d8b4fe;color:#6b21a8">Instagram: {ig_active_connected}/{len(active_slots)} Connected</span>
  <span class="stat-pill">IG Email: <code>{html.escape(LOCKED_IG_EMAIL)}</code> ONLY</span>
  <span class="stat-pill">Queued IG Reels: {ig_q_cnt}</span>
  <span id="cloud-bot-pill" class="stat-pill" style="background:#eff6ff;border-color:#93c5fd;color:#1e3a8a">24/7 Cloud Bot: Checking...</span>
</div>

<div style="display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-bottom:14px">
  <form method="POST" action="/sync-cloud-now" style="display:inline"><button type="submit" style="background:#0f172a;color:#fff;padding:8px 13px;border:0;border-radius:8px;font-weight:700;cursor:pointer;font-size:12px">Sync YT + IG to Cloud Now</button></form>
  <form method="POST" action="/drain-ig-reels" style="display:inline"><button type="submit" style="background:#7e22ce;color:#fff;padding:8px 13px;border:0;border-radius:8px;font-weight:700;cursor:pointer;font-size:12px">Drain Queued IG Reels ({ig_q_cnt})</button></form>
  <a href="/push-telegram" style="background:#0284c7;color:#fff;padding:8px 13px;border-radius:8px;text-decoration:none;font-weight:700;font-size:12px">Send Live Update to Telegram</a>
  <a href="/open-kit/all" style="background:#fff;color:#0f172a;border:1px solid #cbd5e1;padding:7px 12px;border-radius:8px;text-decoration:none;font-weight:700;font-size:12px">Brand Kits Folder</a>
  <a href="https://harmis-cloud-hub.nkur-harmis.workers.dev/" target="_blank" style="background:#fff;color:#1d4ed8;border:1px solid #93c5fd;padding:7px 12px;border-radius:8px;text-decoration:none;font-weight:700;font-size:12px">Cloud Hub &nearr;</a>
  <a href="https://nkur0016.github.io/vault/" target="_blank" style="background:#fff;color:#0f766e;border:1px solid #5eead4;padding:7px 12px;border-radius:8px;text-decoration:none;font-weight:700;font-size:12px">PDF Vault &nearr;</a>
</div>

<div style="background:#eff6ff;border:1px solid #93c5fd;border-radius:12px;padding:12px 16px;margin:0 0 14px 0;font-size:12.5px;line-height:1.55">
  <b>LIVE SYSTEM ({dt.datetime.now(IST).strftime('%d %b %I:%M %p IST')}):</b>
  <b>YT Videos Tracked:</b> {len(receipts)} ({slot_counts_html}) &middot;
  <b>HF Cloud GPU:</b> {hf_badge_html} &middot;
  <b>Mobile Proxy:</b> <a href="{html.escape(mobile_laptop_url)}" target="_blank">Cloud /laptop &nearr;</a> &middot;
  <b>Cloud Hub:</b> <a href="{html.escape(mobile_cloud_url)}" target="_blank">24/7 Cloud Hub &nearr;</a>
  {f'&middot; <b>Tunnel:</b> <code>{html.escape(tunnel_url.split("?")[0])}</code>' if tunnel_url else ''}
  <div style="margin-top:6px">{multi_redirect_btn}</div>
</div>

{reauth_banner_html}
{ig_strip_html}
{render_section(f"Active {len(active_slots)} Flagship Channels (YouTube + Instagram Managed Together)", active_slots)}
{standalone_html}
<h3>Uploaded &amp; Scheduled YouTube Videos ({len(receipts)})</h3>
<table><tr><th>Slot</th><th>Title</th><th>Live Link</th><th>&lt;5s Keyword</th><th>IG Mirror</th><th>Privacy</th><th>Schedule</th></tr>{''.join(rec_rows) or '<tr><td colspan=7>Click 1-Click Connect on any channel above to start auto-uploading!</td></tr>'}</table>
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


ALLOWED_REMOTE_USERS = {"nkur0012@gmail.com", "nkur0012", "nehaal", "admin"}


def _session_token_for_key(expected_key: str) -> str:
    return hmac.new(expected_key.encode("utf-8"), b"harmis-hub-v1", hashlib.sha256).hexdigest()


def _parse_cookie_val(cookie_hdr: str, name: str) -> str:
    for part in (cookie_hdr or "").split(";"):
        if "=" not in part:
            continue
        k, v = part.split("=", 1)
        if k.strip() == name:
            return urllib.parse.unquote(v.strip())
    return ""


def render_remote_login_html(error_msg: str = "") -> str:
    err_block = (
        f'<div style="background:#3b0a0a;border:1px solid #ef4444;color:#fecaca;padding:10px 12px;border-radius:10px;font-size:13px;margin-bottom:14px">{html.escape(error_msg)}</div>'
        if error_msg
        else ""
    )
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Harmis 5-Channel Hub — Remote Sign In</title>
<style>
  body{{margin:0;font-family:system-ui,-apple-system,sans-serif;background:#070a1c;color:#eef2ff;display:grid;place-items:center;min-height:100vh;padding:20px}}
  form{{width:100%;max-width:400px;background:#11163a;border:1px solid #2b3270;border-radius:18px;padding:26px;box-shadow:0 20px 50px rgba(0,0,0,.45)}}
  h1{{margin:0 0 6px;font-size:21px}}
  p{{margin:0 0 16px;color:#94a3b8;font-size:13.5px;line-height:1.5}}
  label{{display:block;font-size:12px;font-weight:700;color:#cbd5e1;margin:0 0 5px}}
  input{{width:100%;box-sizing:border-box;padding:12px;border-radius:11px;border:1px solid #334155;background:#0b102c;color:#fff;font-size:15px;margin-bottom:13px}}
  button{{width:100%;padding:13px;border-radius:12px;border:0;background:linear-gradient(90deg,#10b981,#22d3ee);color:#04120c;font-weight:800;font-size:15px;cursor:pointer;margin-top:4px}}
  .cloud-link{{display:block;text-align:center;margin-top:14px;color:#38bdf8;font-size:13px;text-decoration:none;font-weight:600}}
</style>
</head>
<body>
  <form method="POST" action="/login">
    <h1>🔐 Harmis 5-Channel Live Hub</h1>
    <p>Sign in from any mobile phone, 4G/5G network, or PC browser. Stays unlocked for 30 days.</p>
    {err_block}
    <label for="username">Username / Email</label>
    <input id="username" name="username" type="text" value="nkur0012@gmail.com" placeholder="nkur0012@gmail.com" required autocomplete="username">
    <label for="password">Password / Access Key</label>
    <input id="password" name="password" type="password" placeholder="Enter your Harmis Password" required autocomplete="current-password">
    <button type="submit">Sign In &amp; Open Live Hub &rarr;</button>
    <a class="cloud-link" href="https://harmis-cloud-hub.nkur-harmis.workers.dev/">☁️ Switch to 24/7 Cloud Control Center &nearr;</a>
  </form>
</body>
</html>"""


class HubHandler(http.server.BaseHTTPRequestHandler):
    def log_message(self, format: str, *args: Any) -> None:
        pass

    def _is_local_direct(self) -> bool:
        cf_ip = (self.headers.get("CF-Connecting-IP") or "").strip()
        cf_ray = (self.headers.get("CF-Ray") or "").strip()
        xf_host = (self.headers.get("X-Forwarded-Host") or "").strip()
        host = _extract_host_without_port(self.headers.get("Host") or "")
        return bool(not cf_ip and not cf_ray and not xf_host and _is_local_host(host) and not host.endswith(".trycloudflare.com"))

    def _is_authorized(self) -> bool:
        if self._is_local_direct():
            return True
        expected = _load_dashboard_key()
        if not expected:
            return False
        provided_hdr = (self.headers.get("X-Harmis-Proxy-Key") or "").strip()
        if provided_hdr and hmac.compare_digest(provided_hdr, expected):
            return True
        parsed = urllib.parse.urlparse(self.path)
        qs = urllib.parse.parse_qs(parsed.query)
        q_key = (qs.get("key") or [""])[0].strip()
        if q_key and hmac.compare_digest(q_key, expected):
            return True
        sess_cookie = _parse_cookie_val(self.headers.get("Cookie") or "", "harmis_hub_session")
        if sess_cookie and hmac.compare_digest(sess_cookie, _session_token_for_key(expected)):
            return True
        return False

    def _send(self, code: int, body: str, content_type: str = "text/html; charset=utf-8", extra_headers: dict[str, str] | None = None) -> None:
        raw = body.encode("utf-8")
        try:
            self.send_response(code)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(raw)))
            if extra_headers:
                for hk, hv in extra_headers.items():
                    self.send_header(hk, hv)
            self.end_headers()
            self.wfile.write(raw)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, OSError):
            pass

    def do_GET(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"
        qs = urllib.parse.parse_qs(parsed.query)

        if path == "/logout":
            self.send_response(302)
            self.send_header("Location", "/login")
            self.send_header("Set-Cookie", "harmis_hub_session=; Path=/; Max-Age=0; HttpOnly; SameSite=Lax")
            self.end_headers()
            return

        if path == "/login" and not self._is_authorized():
            self._send(200, render_remote_login_html())
            return

        if not self._is_authorized():
            if path.startswith("/status") or path.startswith("/cloud-bot-status"):
                self._send(401, json.dumps({"ok": False, "error": "unauthorized"}), "application/json; charset=utf-8")
            else:
                self._send(401, render_remote_login_html())
            return

        extra_hdrs: dict[str, str] = {}
        q_key = (qs.get("key") or [""])[0].strip()
        expected_k = _load_dashboard_key()
        if q_key and expected_k and hmac.compare_digest(q_key, expected_k):
            extra_hdrs["Set-Cookie"] = (
                f"harmis_hub_session={_session_token_for_key(expected_k)}; Path=/; Max-Age=2592000; HttpOnly; SameSite=Lax"
            )

        if path in ("/", "/login") and ("code" not in qs and "error" not in qs):
            msg_val = (qs.get("msg") or [""])[0]
            self._send(200, render_dashboard_html(msg=msg_val), extra_headers=extra_hdrs)
            return

        if path == "/status":
            if STATUS_PATH.exists():
                age_sec = time.time() - STATUS_PATH.stat().st_mtime
                if age_sec > 45.0:
                    threading.Thread(target=write_status_snapshot, daemon=True).start()
                self._send(200, STATUS_PATH.read_text(encoding="utf-8"), "application/json")
                return
            write_status_snapshot()
            self._send(200, STATUS_PATH.read_text(encoding="utf-8"), "application/json")
            return

        if path == "/cloud-bot-status":
            try:
                resp = requests.get("https://neuralvortex-ig-bot.nkur-harmis.workers.dev/", timeout=6)
                payload = resp.text if resp.ok else json.dumps({"ok": False, "status": resp.status_code})
            except Exception as exc:
                payload = json.dumps({"ok": False, "error": str(exc)[:180]})
            self._send(200, payload, "application/json; charset=utf-8")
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
                if state not in PKCE_STORE:
                    PKCE_STORE.update(_load_pkce_store())
                info = PKCE_STORE.pop(state, None)
                _save_pkce_store()
            if not code or not info:
                self._send(400, "<h2>Invalid or expired OAuth state.</h2><p><a href='/'>Try again from Hub</a></p>")
                return
            slot_id = info["slot_id"]
            try:
                ch_info = exchange_code_and_save(slot_id, code, info["verifier"])
                wave_n = SLOTS[slot_id]["initial_wave"]
                def _post_connect() -> None:
                    _sync_cloud_and_github_async()
                    if ch_info.get("quota_metadata_pending"):
                        log_msg(f"[{slot_id}] Token saved & synced! YouTube API quota resets at 13:30 IST — Guardian + Queue Drainer will auto-run after reset.")
                        return
                    try:
                        subprocess.run(
                            [sys.executable, str(HARMIS_ROOT / "tools" / "autonomous_yt_guardian.py"), "--slots", slot_id, "--apply", "--max-writes", "15"],
                            cwd=str(HARMIS_ROOT),
                            check=False,
                            timeout=120,
                        )
                    except Exception as audit_err:
                        log_msg(f"[{slot_id}] Post-connect guardian note: {audit_err}")
                    run_branding_apply(slot_id, force=False)
                    run_upload_wave(slot_id, wave_n)
                threading.Thread(target=_post_connect, daemon=True).start()
                self._send(
                    200,
                    f"<html><head><meta http-equiv='refresh' content='3;url=/'></head><body style='font-family:system-ui;padding:32px'>"
                    f"<h2 style='color:#16a34a'>Connected: {html.escape(ch_info.get('youtube_title') or slot_id)}!</h2>"
                    f"<p>Token saved permanently! Auto-applying Viral Banner &amp; SEO Bio + uploading first {wave_n} QA-verified videos right now...</p>"
                    f"<p><a href='/'>View Live 5-Channel Active Dashboard &rarr;</a></p></body></html>",
                )
            except Exception as e:
                err_txt = str(e)
                log_msg(f"[{slot_id}] OAuth exchange note: {err_txt}")
                bm_p = HARMIS_ROOT / "channels" / "viral_branding_master.json"
                bm = json.loads(bm_p.read_text(encoding="utf-8")).get(slot_id, {}) if bm_p.exists() else {}
                c_name = bm.get("name") or SLOTS[slot_id]["label"]
                c_handle = ((bm.get("handles") or ["@channel"])[0]).lstrip("@")
                self._send(
                    200,
                    f"<html><body style='font-family:system-ui;max-width:680px;margin:40px auto;padding:24px;border:2px solid #f59e0b;border-radius:14px;background:#fffbeb'>"
                    f"<h2 style='margin-top:0;color:#b45309'>Step Needed on Selected Gmail Account ({html.escape(slot_id.upper())})</h2>"
                    f"<p style='font-size:14px;line-height:1.5'>{html.escape(err_txt)}</p>"
                    f"<div style='display:flex;gap:8px;flex-wrap:wrap;margin:16px 0'>"
                    f"<button onclick='navigator.clipboard.writeText({html.escape(json.dumps(c_name))});this.innerText=\"Copied Name ✓\"' style='padding:10px 14px;border-radius:8px;border:1px solid #94a3b8;font-weight:700;cursor:pointer'>Copy Name: {html.escape(c_name)}</button>"
                    f"<button onclick='navigator.clipboard.writeText({html.escape(json.dumps(c_handle))});this.innerText=\"Copied Handle ✓\"' style='padding:10px 14px;border-radius:8px;border:1px solid #94a3b8;font-weight:700;cursor:pointer'>Copy Handle: @{html.escape(c_handle)}</button>"
                    f"<a href='https://www.youtube.com/channel_switcher' target='_blank' style='background:#0f172a;color:#fff;padding:10px 16px;border-radius:8px;text-decoration:none;font-weight:700'>1. Open YouTube Channel Switcher &nearr;</a>"
                    f"<a href='/auth/{html.escape(slot_id)}' style='background:#dc2626;color:#fff;padding:10px 16px;border-radius:8px;text-decoration:none;font-weight:700'>2. Retry Multi-Gmail Connect &rarr;</a>"
                    f"</div><p><a href='/'>&larr; Back to 5-Channel Hub</a></p></body></html>",
                )
            return

        if path.startswith("/asset/"):
            parts = path.split("/")
            if len(parts) == 4:
                slot_id = canonical_slot(parts[2])
                fname = parts[3]
                if slot_id in SLOTS and fname in ("avatar.png", "banner.png"):
                    real_name = "avatar_800x800.png" if fname == "avatar.png" else "banner_2560x1440.png"
                    fp = SLOTS[slot_id]["brand_dir"] / real_name
                    if fp.exists():
                        raw = fp.read_bytes()
                        try:
                            self.send_response(200)
                            self.send_header("Content-Type", "image/png")
                            self.send_header("Cache-Control", "public, max-age=300")
                            self.send_header("Content-Length", str(len(raw)))
                            self.end_headers()
                            self.wfile.write(raw)
                        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, OSError):
                            pass
                        return
            self._send(404, "Asset not found")
            return

        if path.startswith("/open-kit/"):
            slot_id = canonical_slot(path.split("/open-kit/", 1)[1].strip())
            try:
                if slot_id == "all":
                    subprocess.Popen(["explorer.exe", str(VAULT_ROOT / "CHANNEL_BRAND_KITS")])
                elif slot_id in SLOTS:
                    av = SLOTS[slot_id]["brand_dir"] / "avatar_800x800.png"
                    if av.exists():
                        subprocess.Popen(["explorer.exe", f"/select,{av}"])
                    else:
                        subprocess.Popen(["explorer.exe", str(SLOTS[slot_id]["brand_dir"])])
            except Exception as oe:
                log_msg(f"[open-kit] warn: {oe}")
            self.send_response(302)
            self.send_header("Location", "/")
            self.end_headers()
            return

        if path.startswith("/open-chrome-auth/"):
            if not self._is_local_direct():
                self._send(403, "Desktop Chrome launcher is only available from local host.")
                return
            target = path.split("/open-chrome-auth/", 1)[1].strip().lower()
            urls_to_open: list[str] = []
            if target == "all":
                urls_to_open.append(GCP_OAUTH_AUDIENCE_URL)
                for sid in ACTIVE_FIVE_ORDER:
                    if sid not in SLOTS:
                        continue
                    tok = SLOTS[sid]["token_targets"][0]
                    t_exists = tok.exists() and tok.stat().st_size > 40
                    t_exp = bool((TOKEN_HEALTH.get(sid) or {}).get("expired"))
                    if (not t_exists) or t_exp:
                        urls_to_open.append(f"http://localhost:{PORT}/auth/{sid}")
                # Ensure livecut / any active_slot outside ACTIVE_FIVE_ORDER is checked cleanly
                for sid, cfg in SLOTS.items():
                    if cfg.get("mode") == "active" and f"http://localhost:{PORT}/auth/{sid}" not in urls_to_open:
                        tok = cfg["token_targets"][0]
                        if (not tok.exists() or tok.stat().st_size <= 40) or bool((TOKEN_HEALTH.get(sid) or {}).get("expired")):
                            urls_to_open.append(f"http://localhost:{PORT}/auth/{sid}")
            elif target == "gcp":
                urls_to_open.append(GCP_OAUTH_AUDIENCE_URL)
            else:
                sid = canonical_slot(target)
                if sid in SLOTS:
                    urls_to_open.append(f"http://localhost:{PORT}/auth/{sid}")
            _open_urls_in_desktop_chrome(urls_to_open)
            self.send_response(302)
            self.send_header("Location", f"/?msg=opened_chrome_{urllib.parse.quote(target or 'all')}")
            self.end_headers()
            return

        if path == "/push-telegram":
            def _push_tg() -> None:
                try:
                    sys.path.insert(0, str(HARMIS_ROOT))
                    from harmis import store
                    rec = load_receipts().get("uploads", {})
                    latest = list(rec.values())[-6:]
                    links = "\n".join(f"• [{r.get('slot_id','').upper()}] {r.get('url','')}" for r in reversed(latest))
                    dash_key = _load_dashboard_key()
                    cloud_link = (
                        f"https://harmis-cloud-hub.nkur-harmis.workers.dev/?key={urllib.parse.quote(dash_key)}"
                        if dash_key
                        else "https://harmis-cloud-hub.nkur-harmis.workers.dev/"
                    )
                    laptop_link = (
                        f"https://harmis-cloud-hub.nkur-harmis.workers.dev/laptop?key={urllib.parse.quote(dash_key)}"
                        if dash_key
                        else "https://harmis-cloud-hub.nkur-harmis.workers.dev/laptop"
                    )
                    store.telegram(
                        f"📲 Harmis Live Status Update ({dt.datetime.now(IST).strftime('%d %b %I:%M %p IST')})\n"
                        f"✅ Total YouTube Uploaded/Scheduled: {len(rec)} videos\n"
                        f"⚡ <5s Auto-Reply + Auto-DM: ACTIVE (28 mappings)\n"
                        f"📱 24/7 Cloud Hub (Laptop OFF Ready): {cloud_link}\n"
                        f"💻 Live Laptop :8765 Proxy: {laptop_link}\n\n"
                        f"🎬 Latest Uploads:\n{links}"
                    )
                    log_msg("[telegram] Sent live status update to @hnehalbot!")
                except Exception as te:
                    log_msg(f"[telegram] warn: {te}")
            threading.Thread(target=_push_tg, daemon=True).start()
            self.send_response(302)
            self.send_header("Location", "/")
            self.end_headers()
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

        if path == "/login":
            uname = (form.get("username") or ["nkur0012@gmail.com"])[0].strip().lower()
            pw = (form.get("password") or form.get("key") or [""])[0].strip()
            expected_k = _load_dashboard_key()
            if (not uname or uname in ALLOWED_REMOTE_USERS) and expected_k and hmac.compare_digest(pw, expected_k):
                tok_val = _session_token_for_key(expected_k)
                self.send_response(303)
                self.send_header("Location", "/")
                self.send_header(
                    "Set-Cookie",
                    f"harmis_hub_session={tok_val}; Path=/; Max-Age=2592000; HttpOnly; SameSite=Lax",
                )
                self.end_headers()
                return
            self._send(401, render_remote_login_html("Invalid Username or Password. Please try again."))
            return

        if not self._is_authorized():
            self._send(401, render_remote_login_html("Session expired — please sign in."))
            return

        if path == "/sync-cloud-now":
            threading.Thread(target=_sync_cloud_and_github_async, daemon=True).start()
            self.send_response(302)
            self.send_header("Location", "/?msg=sync_started")
            self.end_headers()
            return

        if path == "/drain-ig-reels":
            def _drain_bg() -> None:
                try:
                    sys.path.insert(0, str(HARMIS_ROOT))
                    from harmis.yt_ig_autosync_bridge import drain_pending_ig_mirrors
                    d_res = drain_pending_ig_mirrors(max_items=6)
                    log_msg(f"[instagram] Manual drain YT->IG Reels: {d_res}")
                except Exception as de:
                    log_msg(f"[instagram] Manual drain warn: {de}")
            threading.Thread(target=_drain_bg, daemon=True).start()
            self.send_response(302)
            self.send_header("Location", "/?msg=drain_started")
            self.end_headers()
            return

        if path == "/disconnect-instagram":
            raw_slot = (form.get("ig_slot") or [""])[0].strip().lower()
            target_sid = canonical_slot(raw_slot)
            if target_sid not in SLOTS:
                self._send(400, f"<h2>Unknown Instagram slot: {html.escape(raw_slot)}</h2><p><a href='/'>Back</a></p>")
                return
            env_path = HARMIS_ROOT / ".env"
            env_txt = env_path.read_text(encoding="utf-8") if env_path.exists() else ""
            sfx = target_sid.upper()
            drop_keys = [f"IG_USER_ID_{sfx}", f"IG_ACCESS_TOKEN_{sfx}", f"IG_HANDLE_{sfx}"]
            if target_sid == "in1":
                drop_keys.extend(["IG_USER_ID", "IG_ACCESS_TOKEN", "IG_HANDLE"])
            for k in drop_keys:
                env_txt = re.sub(rf"^{k}=.*\r?\n?", "", env_txt, flags=re.M)
            if target_sid == "in1":
                if re.search(r"^IG_MIRROR_ALL_TO_PRIMARY=", env_txt, flags=re.M):
                    env_txt = re.sub(r"^IG_MIRROR_ALL_TO_PRIMARY=.*$", "IG_MIRROR_ALL_TO_PRIMARY=false", env_txt, flags=re.M)
                else:
                    env_txt = env_txt.rstrip() + "\nIG_MIRROR_ALL_TO_PRIMARY=false\n"
            env_path.write_text(env_txt, encoding="utf-8")
            sec_fp = HARMIS_ROOT / "secrets" / f"ig_{SLOTS[target_sid]['channel_id']}.json"
            if sec_fp.exists():
                sec_fp.unlink()
            try:
                sys.path.insert(0, str(HARMIS_ROOT))
                from harmis.env_channel_sync import sync_channels_to_dotenv
                sync_channels_to_dotenv()
            except Exception as se:
                log_msg(f"[instagram] .env sync warn: {se}")
            log_msg(f"[instagram] Disconnected [{target_sid}] -> syncing removal to Cloudflare 24/7 Worker...")
            threading.Thread(target=_sync_cloud_and_github_async, daemon=True).start()
            self.send_response(302)
            self.send_header("Location", f"/?msg=ig_disconnected_{urllib.parse.quote(target_sid)}")
            self.end_headers()
            return

        if path == "/connect-instagram":
            tok = (form.get("ig_token") or [""])[0].strip()
            explicit_uid = (form.get("ig_user_id") or [""])[0].strip()
            ig_slot = (form.get("ig_slot") or ["all_mirror"])[0].strip().lower()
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

                target_sid = "in1" if ig_slot == "all_mirror" else canonical_slot(ig_slot)
                target_cid = SLOTS.get(target_sid, SLOTS["in1"])["channel_id"]

                kv_updates: list[tuple[str, str]] = [
                    (f"IG_USER_ID_{target_sid.upper()}", uid),
                    (f"IG_ACCESS_TOKEN_{target_sid.upper()}", tok),
                    (f"IG_HANDLE_{target_sid.upper()}", f"@{uname.lstrip('@')}"),
                ]
                if ig_slot in ("all_mirror", "in1"):
                    kv_updates.extend([("IG_USER_ID", uid), ("IG_ACCESS_TOKEN", tok)])
                if ig_slot == "all_mirror":
                    kv_updates.append(("IG_MIRROR_ALL_TO_PRIMARY", "true"))
                else:
                    kv_updates.append(("IG_MIRROR_ALL_TO_PRIMARY", "false"))

                for k, v in kv_updates:
                    if re.search(rf"^{k}=", env_txt, flags=re.M):
                        env_txt = re.sub(rf"^{k}=.*$", f"{k}={v}", env_txt, flags=re.M)
                    else:
                        env_txt = env_txt.rstrip() + f"\n{k}={v}\n"
                env_path.write_text(env_txt, encoding="utf-8")

                ig_sec_file = HARMIS_ROOT / "secrets" / f"ig_{target_cid}.json"
                ig_sec_file.parent.mkdir(parents=True, exist_ok=True)
                ig_sec_file.write_text(
                    json.dumps({"ig_user_id": uid, "access_token": tok, "username": uname, "slot": target_sid}, indent=2),
                    encoding="utf-8",
                )
                try:
                    sys.path.insert(0, str(HARMIS_ROOT))
                    from harmis.env_channel_sync import sync_channels_to_dotenv
                    sync_channels_to_dotenv()
                except Exception as se:
                    log_msg(f"[instagram] .env sync warn: {se}")

                log_msg(f"[instagram] Connected @{uname} ({uid}) for [{ig_slot}] -> syncing to .env + Cloudflare 24/7 Worker + GitHub Secrets!")

                def _after_ig() -> None:
                    _sync_cloud_and_github_async()
                    try:
                        sys.path.insert(0, str(HARMIS_ROOT))
                        from harmis.yt_ig_autosync_bridge import drain_pending_ig_mirrors
                        d_res = drain_pending_ig_mirrors(max_items=6)
                        log_msg(f"[instagram] Drained pending YT->IG Reels: {d_res}")
                    except Exception as de:
                        log_msg(f"[instagram] Drain warn: {de}")
                    _run_ig_trial_wave_if_ready()

                threading.Thread(target=_after_ig, daemon=True).start()
                self._send(
                    200,
                    f"<html><head><meta http-equiv='refresh' content='2;url=/?msg=ig_connected_{urllib.parse.quote(target_sid)}'></head><body style='font-family:system-ui;padding:32px'>"
                    f"<h2 style='color:#16a34a'>Instagram Connected: @{html.escape(uname)} ({html.escape(uid)}) [{html.escape(ig_slot.upper())}]!</h2>"
                    f"<p>Updated <code>.env</code> + Synced to Cloudflare &lt;5s Auto-Comment + Follow-Gated Auto-DM Worker + Draining queued YT&rarr;IG Reels now...</p>"
                    f"<p><a href='/'>Back to Hub &rarr;</a></p></body></html>",
                )
            except Exception as e:
                self._send(400, f"<h2>Instagram Token Error</h2><pre>{html.escape(str(e))}</pre><p><a href='/'>Back</a></p>")
            return

        self._send(404, "Not found")


class DualStackHTTPServer(http.server.ThreadingHTTPServer):
    address_family = socket.AF_INET6
    allow_reuse_address = False

    def server_bind(self) -> None:
        self.socket.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 0)
        super().server_bind()

    def handle_error(self, request: Any, client_address: Any) -> None:
        exc = sys.exc_info()[1]
        if isinstance(exc, (BrokenPipeError, ConnectionResetError, ConnectionAbortedError)):
            return
        log_msg(f"[http-warn] {client_address}: {exc}")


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
    _last_pt_day: str | None = None
    while True:
        try:
            cur_pt_day = dt.datetime.now(dt.timezone(dt.timedelta(hours=-8))).strftime("%Y-%m-%d")
            if _last_pt_day is not None and cur_pt_day != _last_pt_day:
                if PAUSED_TODAY:
                    PAUSED_TODAY.clear()
                    log_msg(f"[auto-watcher] Pacific quota day rolled over ({_last_pt_day} -> {cur_pt_day}) -> cleared PAUSED_TODAY!")
            _last_pt_day = cur_pt_day

            if time.time() - _TOKEN_HEALTH_LAST_REFRESH > _TOKEN_HEALTH_TTL_SEC:
                refresh_all_token_health(force=True)
            ready_slots = _mirror_discovered_tokens()
            rec_uploads = load_receipts().get("uploads", {})
            for sid in ready_slots:
                if SLOTS[sid].get("mode") != "active" and sid != "untold":
                    continue
                if (TOKEN_HEALTH.get(sid) or {}).get("expired"):
                    continue
                if not has_daily_run_today(sid) and sid not in PAUSED_TODAY:
                    q_pending = [it for it in build_queue_for_slot(sid) if it["key"] not in rec_uploads]
                    if not q_pending:
                        continue
                    log_msg(f"[auto-watcher] New daily auto-wave for '{sid}' ({len(q_pending)} pending)...")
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
            # Once per Pacific YouTube API quota day (resets 1:30 PM IST), auto-sync any deferred 5-channel video/playlist/section items
            pt_day = cur_pt_day
            sync_key = f"profile_15_sync_{pt_day}"
            if not has_daily_run_today(sync_key) and dt.datetime.now(IST).hour >= 14:
                mark_daily_run(sync_key)
                subprocess.Popen(
                    [sys.executable, str(HARMIS_ROOT / "tools" / "sync_5ch_profiles_and_videos.py"), "--live-api"],
                    cwd=str(HARMIS_ROOT),
                )
            ist_day = dt.datetime.now(IST).strftime("%Y-%m-%d")
            guard_key = f"guardian_{ist_day}"
            if not has_daily_run_today(guard_key) and dt.datetime.now(IST).hour >= 15:
                mark_daily_run(guard_key)
                subprocess.Popen(
                    [sys.executable, str(HARMIS_ROOT / "tools" / "autonomous_yt_guardian.py"), "--apply", "--max-writes", "16"],
                    cwd=str(HARMIS_ROOT),
                )
            try:
                sys.path.insert(0, str(HARMIS_ROOT))
                from harmis.yt_ig_autosync_bridge import drain_pending_ig_mirrors
                drain_pending_ig_mirrors(max_items=2)
            except Exception:
                pass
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
        refresh_all_token_health(force=True)
        healthy_active = [
            sid for sid, cfg in SLOTS.items()
            if (cfg.get("mode") == "active" or sid == "untold")
            and cfg["token_targets"][0].exists()
            and not (TOKEN_HEALTH.get(sid) or {}).get("expired")
        ]
        if not healthy_active:
            log_msg("[run-queue] No healthy active OAuth channels ready; skipping queue drain.")
            return 0
        for _ in range(max(1, int(args.limit))):
            for sid in healthy_active:
                if PAUSED_TODAY.get(sid):
                    continue
                if any("GCP daily quota" in str(v) for v in PAUSED_TODAY.values()):
                    break
                run_upload_wave(sid, limit=1)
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

    def _warm_caches_bg() -> None:
        for sid in SLOTS:
            try:
                q = build_queue_for_slot(sid, force_refresh=True)
                log_msg(f"  Slot '{sid:7s}' ({SLOTS[sid]['region']}): {len(q):2d} ready videos | http://localhost:{PORT}/auth/{sid}")
            except Exception as we:
                log_msg(f"  Slot '{sid}' warm warn: {we}")
        refresh_all_token_health(force=True)

    threading.Thread(target=_warm_caches_bg, daemon=True).start()
    threading.Thread(target=credential_auto_watcher, daemon=True).start()
    log_msg(f"Harmis 11-Channel Master Hub (Dual-Stack + Auto-Watcher) starting on http://localhost:{PORT}/")
    try:
        server: http.server.ThreadingHTTPServer = DualStackHTTPServer(("::", PORT), HubHandler)
        log_msg(f"LISTENING OK (Dual-Stack IPv4+IPv6) on http://localhost:{PORT}/")
    except OSError as bind_err:
        log_msg(f"Dual-Stack bind note ({bind_err}), falling back to 127.0.0.1:{PORT}...")
        server = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), HubHandler)
        log_msg(f"LISTENING OK (IPv4) on http://127.0.0.1:{PORT}/")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    except Exception as srv_err:
        log_msg(f"SERVER FATAL: {srv_err}")
        traceback.print_exc()
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""SQLite log + Telegram mobile notifications (text, photos, videos, PDFs)."""
import json
import os
import sqlite3
from pathlib import Path

import requests

from .config import DB_PATH, TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID


def db():
    c = sqlite3.connect(DB_PATH)
    c.executescript("""
    CREATE TABLE IF NOT EXISTS videos (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT, platform TEXT,
        status TEXT, timestamp DATETIME DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE IF NOT EXISTS posts (id INTEGER PRIMARY KEY AUTOINCREMENT, slug TEXT, platform TEXT,
        remote_id TEXT, cta_keyword TEXT, dm_message TEXT, link TEXT, meta TEXT,
        created DATETIME DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE IF NOT EXISTS replied (comment_id TEXT PRIMARY KEY, platform TEXT, reply TEXT, dm INTEGER,
        created DATETIME DEFAULT CURRENT_TIMESTAMP);
    """)
    return c


def log_post(slug, platform, remote_id, script, link=""):
    with db() as c:
        c.execute("INSERT INTO posts(slug,platform,remote_id,cta_keyword,dm_message,link,meta) VALUES(?,?,?,?,?,?,?)",
                  (slug, platform, remote_id, script.get("cta_keyword"), script.get("dm_message"), link,
                   json.dumps({"title": script.get("yt_title")}, ensure_ascii=False)))
        c.execute("INSERT INTO videos(title,platform,status) VALUES(?,?,?)",
                  (script.get("yt_title"), platform, "published"))


def _tg_creds(chat_id=None):
    token = (os.getenv("TELEGRAM_BOT_TOKEN") or TELEGRAM_BOT_TOKEN or "").strip()
    cid = str(chat_id or os.getenv("TELEGRAM_CHAT_ID") or TELEGRAM_CHAT_ID or "").strip()
    return token, cid


def discover_telegram_chat_id() -> str | None:
    """Return the latest numeric chat_id that sent /start or a message to the configured bot."""
    token, _ = _tg_creds()
    if not token:
        return None
    try:
        r = requests.get(f"https://api.telegram.org/bot{token}/getUpdates", timeout=15)
        if not r.ok:
            return None
        for upd in reversed(r.json().get("result", [])):
            msg = upd.get("message") or upd.get("channel_post") or (upd.get("callback_query") or {}).get("message") or {}
            chat = msg.get("chat") or {}
            if chat.get("id") is not None:
                return str(chat["id"])
    except Exception:
        return None
    return None


def telegram(text, file=None, chat_id=None, parse_mode=None, reply_markup=None) -> bool:
    """Send a Telegram push notification (message, image, video, or PDF document) to mobile."""
    token, cid = _tg_creds(chat_id=chat_id)
    if not (token and cid):
        print("[tg]", text)
        return False
    if not cid.lstrip("-").isdigit():
        # Placeholder chat_id in .env: try discovering live chat_id from recent /start if possible
        discovered = discover_telegram_chat_id()
        if discovered:
            cid = discovered
        else:
            print("[tg] skipped: TELEGRAM_CHAT_ID is not numeric yet (tap /start on your Telegram bot first)")
            return False

    base = f"https://api.telegram.org/bot{token}"
    try:
        if file:
            p = Path(file)
            if not p.exists():
                print(f"[tg] file not found: {p}; sending text only")
                file = None
        if file:
            p = Path(file)
            ext = p.suffix.lower()
            data = {"chat_id": cid, "caption": str(text)[:1000]}
            if parse_mode:
                data["parse_mode"] = parse_mode
            if reply_markup:
                data["reply_markup"] = json.dumps(reply_markup)
            if ext in (".jpg", ".jpeg", ".png", ".webp"):
                endpoint, field = "sendPhoto", "photo"
            elif ext in (".mp4", ".mov", ".m4v"):
                endpoint, field = "sendVideo", "video"
            else:
                endpoint, field = "sendDocument", "document"
            with open(p, "rb") as f:
                resp = requests.post(f"{base}/{endpoint}", data=data, files={field: f}, timeout=300)
        else:
            payload = {"chat_id": cid, "text": str(text)[:4000]}
            if parse_mode:
                payload["parse_mode"] = parse_mode
            if reply_markup:
                payload["reply_markup"] = reply_markup
            resp = requests.post(f"{base}/sendMessage", json=payload, timeout=30)
        ok = resp.ok and bool(resp.json().get("ok"))
        if not ok:
            print(f"[tg] API error {resp.status_code}: {resp.text[:200]}")
        return ok
    except Exception as e:
        print("[tg] failed:", e)
        return False

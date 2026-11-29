"""Multi-Channel Auto-Comment Replies + Video-Specific Auto-DM Funnel (Instagram + YouTube).

Upgraded v3.0:
- Covers ALL linked YouTube channels (`secrets/youtube_token.json`, `secrets/yt_*.json`, `D:\\stream-clip-factory\\secrets\\youtube_token.json`)
- Covers ALL linked Instagram accounts (`IG_USER_ID`/`IG_ACCESS_TOKEN` + `secrets/ig_*.json`)
- Automatically resolves the EXACT per-video details (steps, tools, links, PDF guides) promised in that
  specific video via `video_detail_resolver` + live YouTube description / Instagram caption caching.
- Responds to BOTH explicit CTA keywords AND natural viewer requests ("link dedo", "details", "kaise", "pdf", etc.).
- Uses Multi-Model LLM Failover (`llm_router`) with deterministic zero-downtime fallback.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import random
import re
import sys
import time
from pathlib import Path
from typing import Any

# Prevent Windows Task Scheduler cp1252 crashes when printing ₹ / Hinglish / emojis
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        try:
            _stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

import requests
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

from . import store
from .config import (
    DRIVE_VAULT_DIR,
    IG_ACCESS_TOKEN,
    IG_GRAPH,
    IG_USER_ID,
    SECRETS_DIR,
)
from .video_detail_resolver import (
    build_and_save_catalog,
    resolve_for_video,
    viewer_wants_details,
)

REPLY_SYSTEM = """You reply to comments on an Indian/Global AI, Tech & Creator channel's Reels & YouTube videos.
Write ONE natural reply (Hinglish in Roman script if comment/video is Hindi/Hinglish, clean English if English), max 28 words.
Be warm, helpful, specific to the video's exact topic/details provided below.
If the viewer asks a question covered in the video details, give the concise answer + point to the link/guide.
Never promise guaranteed money, never share personal info, never argue. Max 1 emoji.
If the comment is spam, hateful, sexual or a scam link, output exactly: SKIP"""

SPAM = re.compile(r"(http://|https://|www\.|t\.me/|whatsapp\.com|crypto\s*pump|earn\s*\$|dm\s+me\s+for|telegram\s*@)", re.I)

YT_SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.force-ssl",
]

IG_PUBLIC_ACKS = [
    "Pehle @neuralvortex_ai ko Follow kar lo, phir DM/Message Requests check karo — is video ka exact link bhej diya hai 📩🔥",
    "Sent! @neuralvortex_ai ko Follow karte hi aapke DM mein is video ka step-by-step guide mil jayega ✅",
    "Follow karke DM check karo — is video ke exact links aur PDF bhej diye hain 🚀",
    "Bhej diya! @neuralvortex_ai ko Follow kar lena aur inbox kholo, poora blueprint wahan hai 🔥📩",
]


def _ensure_cache_table() -> None:
    with store.db() as c:
        c.execute(
            """CREATE TABLE IF NOT EXISTS video_context_cache (
                platform TEXT,
                remote_id TEXT,
                title TEXT,
                description TEXT,
                updated DATETIME DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (platform, remote_id)
            )"""
        )


def _done(cid: str) -> bool:
    with store.db() as c:
        return c.execute("SELECT 1 FROM replied WHERE comment_id=?", (cid,)).fetchone() is not None


def _mark(cid: str, platform: str, reply_txt: str | None, dm: bool, account_label: str = "", video_id: str = "") -> None:
    with store.db() as c:
        c.execute(
            "INSERT OR IGNORE INTO replied(comment_id,platform,reply,dm) VALUES(?,?,?,?)",
            (cid, platform, reply_txt or "", int(dm)),
        )
    # Mirror structured audit entry to D:\ Drive Vault
    try:
        log_dir = DRIVE_VAULT_DIR / "logs"
        log_dir.mkdir(parents=True, exist_ok=True)
        entry = {
            "ts": dt.datetime.now(dt.timezone.utc).isoformat(),
            "platform": platform,
            "account": account_label,
            "video_id": video_id,
            "comment_id": cid,
            "reply": reply_txt,
            "dm_sent": bool(dm),
        }
        with open(log_dir / "comment_dm_log.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    except OSError:
        pass


def _post_meta(platform: str, remote_id: str | None):
    if not remote_id:
        return None
    with store.db() as c:
        return c.execute(
            "SELECT cta_keyword, dm_message, link, meta FROM posts WHERE platform=? AND remote_id=?",
            (platform, remote_id),
        ).fetchone()


def _get_cached_video_context(platform: str, remote_id: str) -> tuple[str, str] | None:
    _ensure_cache_table()
    with store.db() as c:
        row = c.execute(
            "SELECT title, description FROM video_context_cache WHERE platform=? AND remote_id=?",
            (platform, remote_id),
        ).fetchone()
    return (row[0] or "", row[1] or "") if row else None


def _save_cached_video_context(platform: str, remote_id: str, title: str, description: str) -> None:
    _ensure_cache_table()
    with store.db() as c:
        c.execute(
            "INSERT OR REPLACE INTO video_context_cache(platform, remote_id, title, description) VALUES(?,?,?,?)",
            (platform, remote_id, title[:300], description[:4000]),
        )


def craft_reply(comment: str, video_title: str = "", video_details: str = "", video_link: str = "") -> str | None:
    if not comment or SPAM.search(comment):
        return None
    prompt = (
        f"Video Title: {video_title}\n"
        f"Video Specific Details: {video_details}\n"
        f"Resource Link: {video_link}\n"
        f"Viewer Comment: {comment}\n"
        f"Reply:"
    )
    try:
        from .llm_router import chat_text
        r = chat_text(prompt, system=REPLY_SYSTEM, temperature=0.7, max_tokens=120)
    except Exception:
        try:
            from .script_gen import ask
            r = ask(prompt, REPLY_SYSTEM, 0.7)
        except Exception:
            r = ""
    r = (r or "").strip().strip('"')
    if not r:
        # Zero-downtime deterministic fallback when all LLMs are offline/rate-limited
        if video_link:
            return f"Thanks for watching! Is video ka step-by-step guide yahan hai: {video_link} 🔥"[:280]
        return "Bohat shukriya! Aise hi practical videos roz aa rahe hain, stay tuned 🔥"
    return None if r.upper().startswith("SKIP") else r[:280]


def discover_ig_accounts() -> list[dict[str, str]]:
    """Collect primary .env Instagram account + all per-channel `secrets/ig_*.json` accounts."""
    accounts: list[dict[str, str]] = []
    seen_ids: set[str] = set()
    if IG_USER_ID and IG_ACCESS_TOKEN:
        seen_ids.add(str(IG_USER_ID))
        accounts.append({"label": "primary_ig", "user_id": str(IG_USER_ID), "token": str(IG_ACCESS_TOKEN)})
    if SECRETS_DIR.exists():
        for fp in sorted(SECRETS_DIR.glob("ig_*.json")):
            try:
                d = json.loads(fp.read_text(encoding="utf-8"))
                uid = str(d.get("ig_user_id") or d.get("user_id") or "").strip()
                tok = str(d.get("access_token") or d.get("token") or "").strip()
                if uid and tok and uid not in seen_ids:
                    seen_ids.add(uid)
                    accounts.append({"label": fp.stem, "user_id": uid, "token": tok})
            except Exception:
                continue
    return accounts


def discover_yt_token_files() -> list[tuple[str, Path]]:
    """Collect all authorized YouTube OAuth token files across Harmis (10 channels) & Stream Clip Factory."""
    candidates: list[tuple[str, Path]] = []
    seen_refresh: set[str] = set()
    paths: list[tuple[str, Path]] = [("primary_yt", SECRETS_DIR / "youtube_token.json")]
    if SECRETS_DIR.exists():
        for fp in sorted(SECRETS_DIR.glob("yt_*.json")):
            paths.append((fp.stem, fp))
    livecut_tok = Path(r"D:\stream-clip-factory\secrets\youtube_token.json")
    paths.append(("livecut_yt", livecut_tok))

    for label, fp in paths:
        if not fp.exists():
            continue
        try:
            raw = json.loads(fp.read_text(encoding="utf-8"))
            rt = str(raw.get("refresh_token") or raw.get("token") or fp)
            if rt in seen_refresh:
                continue
            seen_refresh.add(rt)
            candidates.append((label, fp))
        except Exception:
            continue
    return candidates


def _ig_get(token: str, path: str, **params) -> dict[str, Any]:
    params["access_token"] = token
    r = requests.get(f"https://graph.facebook.com/{IG_GRAPH}/{path}", params=params, timeout=45)
    r.raise_for_status()
    return r.json()


def _ig_post(token: str, path: str, json_body: dict | None = None, **form_data) -> dict[str, Any]:
    url = f"https://graph.facebook.com/{IG_GRAPH}/{path}"
    if json_body is not None:
        r = requests.post(url, params={"access_token": token}, json=json_body, timeout=45)
    else:
        form_data["access_token"] = token
        r = requests.post(url, data=form_data, timeout=45)
    if not r.ok:
        raise RuntimeError(f"IG API {r.status_code}: {r.text[:240]}")
    return r.json()


def run_instagram_account(acc: dict[str, str], catalog: dict[str, Any], max_replies: int = 20, dry_run: bool = False) -> int:
    uid, tok, label = acc["user_id"], acc["token"], acc["label"]
    n = 0
    media_list = _ig_get(tok, f"{uid}/media", fields="id,caption,timestamp,permalink", limit=15).get("data", [])
    for m in media_list:
        mid = str(m["id"])
        caption = str(m.get("caption") or "")
        title_line = caption.splitlines()[0][:120] if caption else ""
        _save_cached_video_context("instagram", mid, title_line, caption)
        db_row = _post_meta("instagram", mid)

        comments = _ig_get(tok, f"{mid}/comments", fields="id,text,username,timestamp,replies{id,username}").get("data", [])
        for c in comments:
            if n >= max_replies:
                return n
            cid = str(c["id"])
            ctext = str(c.get("text") or "").strip()
            if not ctext or _done(cid):
                continue
            # Skip if already replied on Instagram
            existing_replies = (c.get("replies") or {}).get("data") or []
            if existing_replies:
                _mark(cid, "instagram", "[already_replied]", False, account_label=label, video_id=mid)
                continue

            resolved = resolve_for_video(
                title=title_line,
                description_or_caption=caption,
                comment_text=ctext,
                db_row=db_row,
                catalog=catalog,
            )
            wants = bool(resolved.get("has_guide")) and viewer_wants_details(ctext, resolved["cta_keyword"])
            dm_sent = False

            if wants:
                if dry_run:
                    print(f"[DRY-RUN IG:{label}] DM to @{c.get('username')}: {resolved['dm_text'][:120]}")
                    dm_sent = True
                    pub_reply = random.choice(IG_PUBLIC_ACKS)
                else:
                    try:
                        _ig_post(
                            tok,
                            f"{uid}/messages",
                            json_body={"recipient": {"comment_id": cid}, "message": {"text": resolved["dm_text"]}},
                        )
                        dm_sent = True
                        pub_reply = random.choice(IG_PUBLIC_ACKS)
                    except Exception as e:
                        print(f"[ig:{label}] Private DM fallback to public detail reply:", e)
                        pub_reply = f"Guide & steps Link-in-Bio ({resolved['title'][:45]}) mein live hain 🔥"
            else:
                pub_reply = craft_reply(ctext, resolved["title"], resolved["details"], resolved["link"])

            if pub_reply:
                uname = f"@{c.get('username')} " if c.get("username") else ""
                if not dry_run:
                    _ig_post(tok, f"{cid}/replies", message=f"{uname}{pub_reply}".strip())
            if not dry_run:
                _mark(cid, "instagram", pub_reply, dm_sent, account_label=label, video_id=mid)
                time.sleep(random.uniform(6, 16))
            n += 1
    return n


def _yt_service_from_file(fp: Path):
    creds = Credentials.from_authorized_user_file(str(fp), YT_SCOPES)
    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
        fp.write_text(creds.to_json(), encoding="utf-8")
    return build("youtube", "v3", credentials=creds)


def _fetch_yt_video_context(yt, video_id: str) -> tuple[str, str]:
    if not video_id:
        return "", ""
    cached = _get_cached_video_context("youtube", video_id)
    if cached:
        return cached
    try:
        r = yt.videos().list(part="snippet", id=video_id).execute()
        items = r.get("items") or []
        if items:
            sn = items[0].get("snippet") or {}
            title = str(sn.get("title") or "")
            desc = str(sn.get("description") or "")
            _save_cached_video_context("youtube", video_id, title, desc)
            return title, desc
    except Exception:
        pass
    return "", ""


def ensure_youtube_starter_comments(yt, my_cid: str, catalog: dict[str, Any], dry_run: bool = False) -> int:
    """Post starter CTA + direct PDF guide comment once any scheduled Harmis YouTube video flips to public."""
    with store.db() as c:
        c.execute(
            """CREATE TABLE IF NOT EXISTS starter_comments (
                video_id TEXT PRIMARY KEY,
                comment_id TEXT,
                created DATETIME DEFAULT CURRENT_TIMESTAMP
            )"""
        )
        done_vids = {r[0] for r in c.execute("SELECT video_id FROM starter_comments").fetchall()}
        rows = c.execute(
            "SELECT DISTINCT remote_id, cta_keyword, dm_message, link, meta FROM posts WHERE platform='youtube' AND remote_id IS NOT NULL"
        ).fetchall()

    pending = [r for r in rows if r[0] and r[0] not in done_vids]
    if not pending:
        return 0

    vid_map = {str(r[0]): r for r in pending[:45]}
    try:
        v_resp = yt.videos().list(part="snippet,status", id=",".join(vid_map.keys())).execute()
    except Exception:
        return 0

    posted = 0
    for item in v_resp.get("items") or []:
        vid = str(item["id"])
        st = item.get("status") or {}
        if st.get("privacyStatus") != "public":
            continue
        sn = item.get("snippet") or {}
        v_title = str(sn.get("title") or "")
        v_desc = str(sn.get("description") or "")

        # Check if our channel already posted a top-level comment on this video
        already_has_own = False
        try:
            existing = (
                yt.commentThreads()
                .list(part="snippet", videoId=vid, maxResults=20, textFormat="plainText")
                .execute()
                .get("items", [])
            )
            for th in existing:
                top_sn = th["snippet"]["topLevelComment"]["snippet"]
                if (top_sn.get("authorChannelId") or {}).get("value") == my_cid:
                    already_has_own = True
                    break
        except Exception:
            continue

        if already_has_own:
            if not dry_run:
                with store.db() as c:
                    c.execute("INSERT OR IGNORE INTO starter_comments(video_id, comment_id) VALUES(?, ?)", (vid, "existing"))
            continue

        row = vid_map[vid]
        resolved = resolve_for_video(
            title=v_title,
            description_or_caption=v_desc,
            comment_text="",
            db_row=(row[1], row[2], row[3], row[4]),
            catalog=catalog,
        )
        if not resolved.get("has_guide") or not resolved.get("link"):
            continue
        kw = resolved["cta_keyword"] or "GUIDE"
        link = resolved["link"]
        starter_txt = (
            f'🔥 Free Step-by-Step Guide (PDF): {link}\n'
            f'💬 Pehle Subscribe karo aur neeche "{kw}" comment karo (ya Instagram @neuralvortex_ai par Follow karke "{kw}" DM karo) — poora blueprint turant mil jayega! 🚀'
        )
        if dry_run:
            print(f"[DRY-RUN YT-STARTER] {vid} ({v_title[:40]}): {starter_txt}")
            posted += 1
        else:
            try:
                ins = (
                    yt.commentThreads()
                    .insert(
                        part="snippet",
                        body={"snippet": {"videoId": vid, "topLevelComment": {"snippet": {"textOriginal": starter_txt}}}},
                    )
                    .execute()
                )
                with store.db() as c:
                    c.execute("INSERT OR IGNORE INTO starter_comments(video_id, comment_id) VALUES(?, ?)", (vid, str(ins.get("id", ""))))
                posted += 1
                time.sleep(random.uniform(2, 5))
            except Exception as e:
                print(f"[youtube:starter:{vid}] skipped: {e}")
    return posted


def run_youtube_channel(label: str, token_file: Path, catalog: dict[str, Any], max_replies: int = 20, dry_run: bool = False) -> int:
    yt = _yt_service_from_file(token_file)
    ch_resp = yt.channels().list(part="id,snippet", mine=True).execute()
    items = ch_resp.get("items") or []
    if not items:
        return 0
    my_cid = items[0]["id"]

    ensure_youtube_starter_comments(yt, my_cid, catalog, dry_run=dry_run)

    threads = (
        yt.commentThreads()
        .list(
            part="snippet,replies",
            allThreadsRelatedToChannelId=my_cid,
            maxResults=40,
            order="time",
            textFormat="plainText",
        )
        .execute()
        .get("items", [])
    )

    n = 0
    for it in threads:
        if n >= max_replies:
            break
        sn = it["snippet"]
        top = sn["topLevelComment"]
        cid = str(top["id"])
        author_cid = (top["snippet"].get("authorChannelId") or {}).get("value")
        # Never reply to our own pinned/channel comments!
        if author_cid == my_cid:
            continue
        if sn.get("totalReplyCount", 0) > 0 or _done(cid):
            continue

        ctext = str(top["snippet"].get("textDisplay") or "").strip()
        vid = str(sn.get("videoId") or "")
        v_title, v_desc = _fetch_yt_video_context(yt, vid)
        db_row = _post_meta("youtube", vid)

        resolved = resolve_for_video(
            title=v_title,
            description_or_caption=v_desc,
            comment_text=ctext,
            db_row=db_row,
            catalog=catalog,
        )

        if resolved.get("has_guide") and viewer_wants_details(ctext, resolved["cta_keyword"]):
            reply_txt = resolved["yt_reply"]
        else:
            reply_txt = craft_reply(ctext, resolved["title"], resolved["details"], resolved["link"] if resolved.get("has_guide") else "")

        if reply_txt:
            if dry_run:
                print(f"[DRY-RUN YT:{label}] Video='{v_title[:45]}' | Reply='{reply_txt}'")
            else:
                yt.comments().insert(
                    part="snippet",
                    body={"snippet": {"parentId": cid, "textOriginal": reply_txt}},
                ).execute()
                _mark(cid, "youtube", reply_txt, False, account_label=label, video_id=vid)
                time.sleep(random.uniform(5, 14))
            n += 1
    return n


def run_all(max_per_account: int = 20, dry_run: bool = False, notify_always: bool = False) -> dict[str, Any]:
    catalog = build_and_save_catalog()
    report: dict[str, Any] = {
        "catalog_entries": catalog["count"],
        "instagram_accounts": 0,
        "youtube_channels": 0,
        "instagram_replies": 0,
        "youtube_replies": 0,
        "errors": [],
    }

    ig_accs = discover_ig_accounts()
    report["instagram_accounts"] = len(ig_accs)
    for acc in ig_accs:
        try:
            k = run_instagram_account(acc, catalog, max_replies=max_per_account, dry_run=dry_run)
            report["instagram_replies"] += k
            print(f"[instagram:{acc['label']}] processed {k} comment/DM(s)")
        except Exception as e:
            err = f"ig:{acc['label']}: {e}"
            report["errors"].append(err)
            print(f"[instagram:{acc['label']}] skipped: {e}")

    yt_toks = discover_yt_token_files()
    report["youtube_channels"] = len(yt_toks)
    for label, fp in yt_toks:
        try:
            k = run_youtube_channel(label, fp, catalog, max_replies=max_per_account, dry_run=dry_run)
            report["youtube_replies"] += k
            print(f"[youtube:{label}] replied {k} comment(s)")
        except Exception as e:
            err = f"yt:{label}: {e}"
            report["errors"].append(err)
            print(f"[youtube:{label}] skipped: {e}")

    total = report["instagram_replies"] + report["youtube_replies"]
    if total > 0 or notify_always:
        store.telegram(
            f"💬 Auto-Comment & Auto-DM Report\n"
            f"• Instagram Replies/DMs: {report['instagram_replies']} ({report['instagram_accounts']} acc)\n"
            f"• YouTube Replies: {report['youtube_replies']} ({report['youtube_channels']} ch)\n"
            f"• Indexed Video Detail Packs: {report['catalog_entries']}"
        )
    return report


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser(description="Multi-channel YouTube & Instagram video-specific comment/DM bot")
    ap.add_argument("--dry-run", action="store_true", help="Preview replies without posting")
    ap.add_argument("--max", type=int, default=20, help="Max replies per channel/account per run")
    ap.add_argument("--notify", action="store_true", help="Send Telegram summary even when 0 new comments")
    args = ap.parse_args()
    res = run_all(max_per_account=args.max, dry_run=args.dry_run, notify_always=args.notify)
    print(json.dumps(res, indent=2, ensure_ascii=False))

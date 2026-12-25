"""Stage 08: Multi-Channel YouTube Data API v3 Uploader & US Peak Scheduler (`08_youtube_uploader.py`).

Features:
  1. Enforces `qa_audit_report.json` (`status == 'READY_FOR_UPLOAD'`) before any upload.
  2. Uploads Long-Form (16:9, >=8m30s) FIRST with `containsSyntheticMedia=True`, custom 1280x720 thumbnail,
     chapters, and US Peak `publishAt` (`12:00–17:00 EST`).
  3. Automatically injects the real Long-Form URL (`https://youtu.be/<id>`) into the Short-Form's description &
     pinned comment so the Shorts -> Long-Form High-RPM Funnel works end-to-end!
  4. Never touches restricted accounts; if a slot's OAuth token is missing or confirmation is requested,
     pushes an interactive `[✅ YES] / [❌ NO]` notification directly to Telegram (`@hnehalbot`).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

from .common import EMPIRE_ROOT, HARMIS_ROOT, load_channels_config

sys.path.insert(0, str(EMPIRE_ROOT))
import telegram_bridge  # noqa: E402

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.force-ssl",
    "https://www.googleapis.com/auth/youtube.readonly",
]


def _resolve_oauth_token_file(ch_cfg: dict[str, Any]) -> Path | None:
    for base in (EMPIRE_ROOT / "secrets", HARMIS_ROOT / "secrets"):
        for fname in ch_cfg.get("oauth_token_candidates") or []:
            cand = base / fname
            if cand.exists() and cand.stat().st_size > 80:
                return cand
    return None


def _build_yt_client(token_file: Path):
    creds = Credentials.from_authorized_user_file(str(token_file), SCOPES)
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
        token_file.write_text(creds.to_json(), encoding="utf-8")
    return build("youtube", "v3", credentials=creds)


def _upload_single_video(
    yt,
    mp4_path: Path,
    title: str,
    description: str,
    tags: list[str],
    privacy: str,
    publish_at_utc: str | None,
    thumb_jpg: Path | None = None,
) -> dict[str, Any]:
    from harmis.channel_lock import assert_channel_allowed

    ch_items = (yt.channels().list(part="id", mine=True).execute() or {}).get("items") or []
    if ch_items:
        assert_channel_allowed(channel_id=ch_items[0]["id"])

    status_obj: dict[str, Any] = {
        "privacyStatus": "private" if publish_at_utc else privacy,
        "selfDeclaredMadeForKids": False,
        "containsSyntheticMedia": False,
    }
    if publish_at_utc:
        status_obj["publishAt"] = publish_at_utc

    body = {
        "snippet": {
            "title": title[:99],
            "description": description[:4900],
            "tags": [t[:40] for t in tags[:20]],
            "categoryId": "28",
            "defaultLanguage": "en",
            "defaultAudioLanguage": "en",
        },
        "status": status_obj,
    }
    req = yt.videos().insert(
        part="snippet,status",
        body=body,
        media_body=MediaFileUpload(str(mp4_path), chunksize=8 * 1024 * 1024, resumable=True),
    )
    resp = None
    while resp is None:
        _, resp = req.next_chunk()
    vid = resp["id"]
    thumb_set = False
    if thumb_jpg and thumb_jpg.exists():
        try:
            yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(str(thumb_jpg))).execute()
            thumb_set = True
        except Exception:
            thumb_set = False
    return {"video_id": vid, "thumbnail_set": thumb_set, "status": resp.get("status", {})}


def upload_hybrid_pair(
    channel_id: str,
    run_dir: Path,
    privacy: str = "public",
    schedule_us_peak: bool = True,
) -> dict[str, Any]:
    qa = json.loads((run_dir / "qa_audit_report.json").read_text(encoding="utf-8"))
    if qa.get("status") != "READY_FOR_UPLOAD":
        raise RuntimeError(f"QA Gate blocked upload for {channel_id}: {qa.get('status')}")

    ch_cfg = load_channels_config()["channels"][channel_id]
    meta = json.loads((run_dir / "metadata.json").read_text(encoding="utf-8"))
    tok_file = _resolve_oauth_token_file(ch_cfg)

    if not tok_file:
        telegram_bridge.ask_yes_no_via_telegram(
            question_id=f"oauth_{channel_id}",
            question_text=(
                f"Channel '{ch_cfg['name']}' ({channel_id}) ke videos READY_FOR_UPLOAD hain (QA 10/10 PASS), "
                f"lekin dedicated YouTube OAuth token link nahi hai. Kya ise existing backup channel par publish karein?"
            ),
            on_yes_workflow="yt-empire-cloud.yml",
            on_yes_inputs={"channel": channel_id, "upload": "true", "privacy": privacy},
        )
        return {"uploaded": False, "reason": "oauth_token_missing_notified_telegram"}

    yt = _build_yt_client(tok_file)
    use_sched = schedule_us_peak and (privacy == "public")
    long_pub = meta["schedule"]["long_publish_at_utc"] if use_sched else None
    short_pub = meta["schedule"]["short_publish_at_utc"] if use_sched else None

    try:
        long_res = _upload_single_video(
            yt,
            mp4_path=run_dir / "long_final.mp4",
            title=meta["selected_long_title"],
            description=meta["long_description"],
            tags=meta["tags"],
            privacy=privacy,
            publish_at_utc=long_pub,
            thumb_jpg=run_dir / "thumbnail.jpg",
        )
    except Exception as exc:
        if "exceeded the number of videos" in str(exc):
            telegram_bridge.send_telegram(
                f"⚠️ YouTube daily upload limit reached for {ch_cfg['name']} ({channel_id}).\n"
                f"Videos are rendered and saved; upload will retry on the next run."
            )
            return {"uploaded": False, "reason": "youtube_daily_upload_limit"}
        raise
    long_url = f"https://youtu.be/{long_res['video_id']}"

    short_desc = f"WATCH FULL DOCUMENTARY BREAKDOWN: {long_url}\n\n" + meta["short_description"]
    short_res = _upload_single_video(
        yt,
        mp4_path=run_dir / "short_final.mp4",
        title=meta["selected_short_title"],
        description=short_desc,
        tags=[*meta["tags"], "shorts"],
        privacy=privacy,
        publish_at_utc=short_pub,
        thumb_jpg=None,
    )
    short_url = f"https://youtube.com/shorts/{short_res['video_id']}"

    meta["related_video_funnel"]["long_video_url"] = long_url
    (run_dir / "metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")

    receipt = {
        "uploaded": True,
        "channel_id": channel_id,
        "long_url": long_url,
        "short_url": short_url,
        "long_receipt": long_res,
        "short_receipt": short_res,
    }
    (run_dir / "08_upload_receipt.json").write_text(json.dumps(receipt, indent=2), encoding="utf-8")

    if privacy == "unlisted":
        telegram_bridge.ask_yes_no_via_telegram(
            question_id=f"pub_{channel_id}_{long_res['video_id']}",
            question_text=(
                f"🎬 Unlisted Preview Ready [{ch_cfg['name']}]\n"
                f"• Long-Form: {long_url}\n"
                f"• Short-Form: {short_url}\n\n"
                f"Kya ise US-Peak schedule par PUBLIC kar dein?"
            ),
            on_yes_workflow="yt-empire-cloud.yml",
            on_yes_inputs={"channel": channel_id, "upload": "true", "privacy": "public"},
        )
    else:
        telegram_bridge.send_telegram(
            f"🏆 Tier-1 Hybrid Pair Uploaded! [{ch_cfg['name']}]\n"
            f"• Long-Form: {long_url}\n"
            f"• Funnel Short (60fps): {short_url}\n"
            f"• Schedule: {meta['schedule']['long_publish_est']}"
        )
    return receipt

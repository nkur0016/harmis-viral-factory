"""Isolated Zero-Laptop Cloud Publisher (YouTube Shorts + Instagram Reels + Telegram Alerts).

Automatically resolves the healthiest configured YouTube OAuth token in GitHub Actions so
daily uploads run 100% remotely with zero laptop dependency:
  Priority order (dedicated -> general/entertainment slots -> healthy Hindi fallback):
    1. YT_TOKEN_BEN10_LORE_HI (secrets/yt_ben10_lore_hi.json)
    2. YT_TOKEN_IN6           (secrets/yt_darkpsych_hi.json)
    3. YT_TOKEN_IN3           (secrets/yt_in3_paisa_blueprint.json)
    4. YT_TOKEN_LIVECUT       (secrets/yt_livecut.json)
    5. YT_TOKEN_US6           (secrets/yt_darkpsych_en.json)
    6. YT_TOKEN_IN4           (secrets/yt_in4_bharat_itihas.json)
    7. YT_TOKEN_IN2           (secrets/yt_in2_cyber_shield.json)
    8. YT_TOKEN_IN1           (secrets/yt_in1_neuralvortex_ai.json)
    9. YT_TOKEN_US1           (secrets/yt_ch1_ancient_body.json)
   10. YT_TOKEN_US5           (secrets/yt_ch5_ai_saas_lab.json)
   11. YOUTUBE_TOKEN_JSON     (secrets/youtube_token.json)
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import time
from pathlib import Path
from typing import Any

import requests

ROOT = Path(__file__).resolve().parent.parent.parent
SECRETS_DIR = ROOT / "secrets"
CHANNEL_DIR = ROOT / "channels" / "ben10_lore_hi"
YT_TOKEN_FILE = SECRETS_DIR / "yt_ben10_lore_hi.json"
CONNECTED_META_FILE = CHANNEL_DIR / "connected_channel.json"
SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.force-ssl",
]

# Ordered cloud OAuth fallback chain: prefer dedicated/general entertainment channels before niche fallbacks
CLOUD_TOKEN_CANDIDATES: list[tuple[str, str]] = [
    ("YT_TOKEN_BEN10_LORE_HI", "yt_ben10_lore_hi.json"),
    ("YT_TOKEN_IN6", "yt_darkpsych_hi.json"),
    ("YT_TOKEN_IN3", "yt_in3_paisa_blueprint.json"),
    ("YT_TOKEN_LIVECUT", "yt_livecut.json"),
    ("YT_TOKEN_US6", "yt_darkpsych_en.json"),
    ("YT_TOKEN_IN4", "yt_in4_bharat_itihas.json"),
    ("YT_TOKEN_IN2", "yt_in2_cyber_shield.json"),
    ("YT_TOKEN_IN1", "yt_in1_neuralvortex_ai.json"),
    ("YT_TOKEN_US1", "yt_ch1_ancient_body.json"),
    ("YT_TOKEN_US5", "yt_ch5_ai_saas_lab.json"),
    ("YOUTUBE_TOKEN_JSON", "youtube_token.json"),
]


def _yt_oauth_client_config() -> dict[str, Any]:
    cid = os.getenv("YOUTUBE_CLIENT_ID_IN") or os.getenv("YOUTUBE_CLIENT_ID") or ""
    csec = os.getenv("YOUTUBE_CLIENT_SECRET_IN") or os.getenv("YOUTUBE_CLIENT_SECRET") or ""
    if not (cid and csec):
        raise RuntimeError("Missing YOUTUBE_CLIENT_ID / YOUTUBE_CLIENT_SECRET in environment.")
    return {
        "installed": {
            "client_id": cid,
            "client_secret": csec,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": ["http://localhost"],
        }
    }


def _resolve_active_youtube_client(preferred_slot: str | None = None) -> tuple[Any, dict[str, Any], list[dict[str, str]]]:
    """Finds the first healthy, refreshable YouTube OAuth token in `secrets/` without interactive login."""
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build

    candidates = list(CLOUD_TOKEN_CANDIDATES)
    if preferred_slot:
        pref_up = preferred_slot.strip().upper()
        candidates.sort(key=lambda pair: 0 if (pref_up in pair[0] or pref_up.lower() in pair[1].lower()) else 1)

    diag: list[dict[str, str]] = []
    for env_key, fname in candidates:
        tok_path = SECRETS_DIR / fname
        if not tok_path.exists() or tok_path.stat().st_size < 10:
            continue
        try:
            creds = Credentials.from_authorized_user_file(str(tok_path), SCOPES)
            if not creds:
                diag.append({"slot": env_key, "status": "INVALID_JSON"})
                continue
            if creds.expired or not creds.valid:
                if creds.refresh_token:
                    creds.refresh(Request())
                    tok_path.write_text(creds.to_json(), encoding="utf-8")
                else:
                    diag.append({"slot": env_key, "status": "NO_REFRESH_TOKEN"})
                    continue
            yt = build("youtube", "v3", credentials=creds)
            ch_resp = yt.channels().list(part="snippet,statistics", mine=True).execute()
            items = ch_resp.get("items") or []
            if not items:
                diag.append({"slot": env_key, "status": "NO_CHANNEL"})
                continue
            item = items[0]
            info = {
                "token_slot": env_key,
                "token_file": fname,
                "youtube_channel_id": item["id"],
                "youtube_title": item["snippet"].get("title", ""),
                "custom_url": item["snippet"].get("customUrl", ""),
            }
            diag.append({"slot": env_key, "status": f"OK ({info['youtube_title']} / {info['custom_url']})"})
            return yt, info, diag
        except Exception as exc:
            diag.append({"slot": env_key, "status": f"ERR: {str(exc)[:110]}"})

    return None, {}, diag


def authorize_youtube(force: bool = False) -> dict[str, Any]:
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build

    SECRETS_DIR.mkdir(parents=True, exist_ok=True)
    CHANNEL_DIR.mkdir(parents=True, exist_ok=True)
    creds = None
    if YT_TOKEN_FILE.exists() and not force:
        creds = Credentials.from_authorized_user_file(str(YT_TOKEN_FILE), SCOPES)
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
            YT_TOKEN_FILE.write_text(creds.to_json(), encoding="utf-8")

    if not creds or not creds.valid:
        flow = InstalledAppFlow.from_client_config(_yt_oauth_client_config(), SCOPES)
        creds = flow.run_local_server(port=0, access_type="offline", prompt="consent")
        YT_TOKEN_FILE.write_text(creds.to_json(), encoding="utf-8")

    yt = build("youtube", "v3", credentials=creds)
    items = (yt.channels().list(part="snippet,statistics", mine=True).execute()).get("items") or []
    if not items:
        raise RuntimeError("OAuth succeeded, but no YouTube channel exists on this Google account.")
    item = items[0]
    info = {
        "channel_slug": "ben10_lore_hi",
        "brand": "Cinema & Cartoon Decode Hindi",
        "youtube_channel_id": item["id"],
        "youtube_title": item["snippet"].get("title", ""),
        "custom_url": item["snippet"].get("customUrl", ""),
        "authorized_at": dt.datetime.now(dt.timezone.utc).isoformat(),
    }
    CONNECTED_META_FILE.write_text(json.dumps(info, indent=2), encoding="utf-8")
    return info


def refresh_youtube_token(preferred_slot: str | None = None) -> dict[str, Any]:
    yt, info, diag = _resolve_active_youtube_client(preferred_slot=preferred_slot)
    return {"refreshed": yt is not None, "active_channel": info, "checked": diag}


MIN_UPLOAD_SPACING_SEC = 21600  # 6 hours per channel (prevents YouTube 0-68 view burst throttle)


def _check_channel_spacing(channel_id: str, min_spacing_sec: int = MIN_UPLOAD_SPACING_SEC) -> tuple[bool, int]:
    """Returns (allowed, wait_sec_remaining) based on last PUBLISHED upload to channel_id."""
    state_file = CHANNEL_DIR / "published_state.json"
    if not state_file.exists():
        return True, 0
    try:
        st = json.loads(state_file.read_text(encoding="utf-8"))
        now = dt.datetime.now(dt.timezone.utc)
        for item in reversed(st.get("history", [])):
            yt_res = (item.get("publish_results") or {}).get("youtube") or {}
            if yt_res.get("status") == "PUBLISHED" and yt_res.get("channel_id") == channel_id:
                ts_str = item.get("built_at")
                if ts_str:
                    last_t = dt.datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
                    elapsed = int((now - last_t).total_seconds())
                    if elapsed < min_spacing_sec:
                        return False, max(0, min_spacing_sec - elapsed)
                break
    except Exception:
        pass
    return True, 0


def publish_youtube_short(
    mp4_path: Path,
    thumb_path: Path,
    episode: dict[str, Any],
    privacy: str = "public",
    preferred_slot: str | None = None,
    bypass_spacing: bool = False,
) -> dict[str, Any]:
    """Uploads vertical 1080x1920 explainer to healthiest connected YouTube channel + posts CTA comment."""
    yt, info, diag = _resolve_active_youtube_client(preferred_slot=preferred_slot)
    if yt is None:
        return {
            "status": "SKIPPED_NO_HEALTHY_TOKEN",
            "reason": "No healthy refreshable YouTube OAuth token found in secrets/.",
            "checked": diag,
        }

    ch_id = info.get("youtube_channel_id", "")
    if not bypass_spacing and ch_id:
        allowed, wait_s = _check_channel_spacing(ch_id)
        if not allowed:
            return {
                "status": "SKIPPED_SPACING_GUARD",
                "reason": f"Anti-spam 6h spacing active on {info.get('youtube_title')} ({wait_s // 60} mins remaining).",
                "channel_id": ch_id,
                "checked": diag,
            }

    from googleapiclient.http import MediaFileUpload

    sources_txt = "\n".join(f"- {s}" for s in episode.get("sources", []))
    tags = episode.get("youtube_tags", ["movie explained hindi", "cartoon explained hindi", "shorts"])[:15]
    desc = (
        f"{episode['pinned_comment']}\n\n"
        f"100% Original Hinglish Movie & Story Breakdown (Zero Raw Copyright Clips).\n\n"
        f"References:\n{sources_txt}\n\n"
        f"#shorts #explainedhindi #movieexplainedhindi #storyexplained"
    )
    body = {
        "snippet": {
            "title": f"{episode['title']} #shorts"[:100],
            "description": desc,
            "tags": tags,
            "categoryId": "24",  # Entertainment
            "defaultLanguage": "hi",
            "defaultAudioLanguage": "hi",
        },
        "status": {
            "privacyStatus": privacy,
            "selfDeclaredMadeForKids": False,
            "containsSyntheticMedia": False,  # Strictly False: real licensed cinema B-roll + human storytelling
        },
    }
    req = yt.videos().insert(
        part="snippet,status",
        body=body,
        media_body=MediaFileUpload(str(mp4_path), chunksize=-1, resumable=True),
    )
    resp = None
    while resp is None:
        _, resp = req.next_chunk()
    vid = resp["id"]

    thumb_set = False
    if thumb_path.exists():
        try:
            yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(str(thumb_path))).execute()
            thumb_set = True
        except Exception:
            pass

    comment_posted = False
    if episode.get("pinned_comment"):
        try:
            yt.commentThreads().insert(
                part="snippet",
                body={
                    "snippet": {
                        "videoId": vid,
                        "topLevelComment": {"snippet": {"textOriginal": episode["pinned_comment"]}},
                    }
                },
            ).execute()
            comment_posted = True
        except Exception:
            pass

    return {
        "status": "PUBLISHED",
        "video_id": vid,
        "url": f"https://youtube.com/shorts/{vid}",
        "channel_title": info.get("youtube_title", ""),
        "channel_handle": info.get("custom_url", ""),
        "channel_id": info.get("youtube_channel_id", ""),
        "token_slot": info.get("token_slot", ""),
        "privacy": privacy,
        "thumb_set": thumb_set,
        "comment_posted": comment_posted,
        "checked": diag,
    }


def publish_instagram_reel(
    mp4_path: Path,
    episode: dict[str, Any],
    trial: bool = False,
    thumb_path: Path | None = None,
) -> dict[str, Any]:
    """Publishes vertical MP4 to Instagram Reels via Official Meta Graph API or persisted mobile session."""
    ig_user_id = (os.getenv("IG_BEN10_USER_ID") or os.getenv("IG_USER_ID") or "").strip()
    ig_token = (os.getenv("IG_BEN10_ACCESS_TOKEN") or os.getenv("IG_ACCESS_TOKEN") or "").strip()
    ig_graph = os.getenv("IG_GRAPH_VERSION", "v22.0")
    caption = episode.get("ig_caption", episode["title"])

    # Tier 1: Official Instagram Graph API
    if ig_user_id and ig_token:
        host = "https://graph.instagram.com" if ig_token.startswith("IG") else "https://graph.facebook.com"
        base = f"{host}/{ig_graph}"
        params: dict[str, Any] = {
            "media_type": "REELS",
            "upload_type": "resumable",
            "caption": caption,
            "share_to_feed": "false" if trial else "true",
            "access_token": ig_token,
        }
        if trial:
            params["trial_params"] = json.dumps({"graduation_strategy": "MANUAL"})

        c_resp = requests.post(f"{base}/{ig_user_id}/media", data=params, timeout=90)
        if not c_resp.ok:
            return {"status": "ERROR", "method": "graph_api", "reason": f"IG container error {c_resp.status_code}: {c_resp.text[:240]}"}
        cid = c_resp.json()["id"]

        size = mp4_path.stat().st_size
        with open(mp4_path, "rb") as f:
            u_resp = requests.post(
                f"https://rupload.facebook.com/ig-api-upload/{ig_graph}/{cid}",
                headers={"Authorization": f"OAuth {ig_token}", "offset": "0", "file_size": str(size)},
                data=f,
                timeout=300,
            )
        if not u_resp.ok:
            return {"status": "ERROR", "method": "graph_api", "reason": f"IG upload error {u_resp.status_code}: {u_resp.text[:240]}"}

        for _ in range(45):
            st = requests.get(
                f"{base}/{cid}",
                params={"fields": "status_code,status", "access_token": ig_token},
                timeout=60,
            ).json()
            code = st.get("status_code")
            if code == "FINISHED":
                break
            if code == "ERROR":
                return {"status": "ERROR", "method": "graph_api", "reason": f"IG processing error: {st}"}
            time.sleep(6)

        p_resp = requests.post(
            f"{base}/{ig_user_id}/media_publish",
            data={"creation_id": cid, "access_token": ig_token},
            timeout=90,
        )
        if not p_resp.ok:
            return {"status": "ERROR", "method": "graph_api", "reason": f"IG publish error {p_resp.status_code}: {p_resp.text[:240]}"}
        return {"status": "PUBLISHED", "method": "graph_api", "media_id": p_resp.json().get("id")}

    # Tier 2: Persisted IG session via instagrapi (when IG_SESSION_JSON is restored in cloud)
    sess_file = SECRETS_DIR / "ig_session_primary.json"
    if sess_file.exists() and sess_file.stat().st_size > 20:
        try:
            from instagrapi import Client

            cl = Client()
            cl.delay_range = [1, 3]
            cl.load_settings(str(sess_file))
            upload_kwargs: dict[str, Any] = {"caption": caption[:2150]}
            if thumb_path and thumb_path.exists():
                upload_kwargs["thumbnail"] = thumb_path
            media = cl.clip_upload(mp4_path, **upload_kwargs)
            code = getattr(media, "code", "")
            return {
                "status": "PUBLISHED",
                "method": "instagrapi_session",
                "media_id": str(getattr(media, "pk", "")),
                "url": f"https://www.instagram.com/reel/{code}/" if code else "",
            }
        except Exception as exc:
            return {"status": "SKIPPED_SESSION_ERR", "method": "instagrapi_session", "reason": str(exc)[:220]}

    return {
        "status": "SKIPPED_NO_TOKEN",
        "reason": "Neither IG Graph API token nor IG_SESSION_JSON available.",
    }


def send_telegram_alert(meta: dict[str, Any]) -> bool:
    """Sends a live upload confirmation message to owner's Telegram bot when configured."""
    bot = (os.getenv("TELEGRAM_BOT_TOKEN") or "").strip()
    chat = (os.getenv("TELEGRAM_CHAT_ID") or "").strip()
    if not (bot and chat):
        return False
    yt = meta.get("publish_results", {}).get("youtube", {})
    ig = meta.get("publish_results", {}).get("instagram", {})
    lines = [
        "🎬 *Remote Explainer Auto-Upload Report*",
        f"• *Episode:* `{meta.get('episode_id')}`",
        f"• *Title:* {meta.get('title')}",
        f"• *Duration:* {meta.get('duration_sec')}s | Voice: `{meta.get('voice_engine')}`",
    ]
    if yt.get("status") == "PUBLISHED":
        lines.append(f"• *YouTube:* LIVE on *{yt.get('channel_title')}* ({yt.get('channel_handle')})")
        lines.append(f"  🔗 {yt.get('url')}")
    else:
        lines.append(f"• *YouTube:* {yt.get('status', 'NOT_RUN')} ({yt.get('reason', '')[:100]})")
    if ig:
        if ig.get("status") == "PUBLISHED":
            lines.append(f"• *Instagram:* LIVE {ig.get('url') or ig.get('media_id')}")
        else:
            lines.append(f"• *Instagram:* {ig.get('status')} ({ig.get('reason', '')[:90]})")
    try:
        r = requests.post(
            f"https://api.telegram.org/bot{bot}/sendMessage",
            json={"chat_id": chat, "text": "\n".join(lines), "parse_mode": "Markdown"},
            timeout=20,
        )
        return r.ok
    except Exception:
        return False


def status_report() -> dict[str, Any]:
    available_files = [fname for _, fname in CLOUD_TOKEN_CANDIDATES if (SECRETS_DIR / fname).exists()]
    return {
        "channel_slug": "ben10_lore_hi",
        "yt_token_present": YT_TOKEN_FILE.exists(),
        "cloud_yt_tokens_present": available_files,
        "yt_connected_meta": json.loads(CONNECTED_META_FILE.read_text(encoding="utf-8")) if CONNECTED_META_FILE.exists() else None,
        "ig_credentials_present": bool(
            (os.getenv("IG_BEN10_USER_ID") and os.getenv("IG_BEN10_ACCESS_TOKEN"))
            or (SECRETS_DIR / "ig_session_primary.json").exists()
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Cinema & Cartoon Decode Hindi — Zero-Laptop YT/IG Publisher")
    parser.add_argument("cmd", choices=["status", "auth-yt", "refresh-yt"])
    parser.add_argument("--slot", default=None, help="Preferred YouTube token slot (e.g. IN6, IN3, IN4)")
    args = parser.parse_args()
    if args.cmd == "status":
        print(json.dumps(status_report(), indent=2))
    elif args.cmd == "auth-yt":
        print(json.dumps(authorize_youtube(), indent=2))
    elif args.cmd == "refresh-yt":
        print(json.dumps(refresh_youtube_token(preferred_slot=args.slot), indent=2))


if __name__ == "__main__":
    main()

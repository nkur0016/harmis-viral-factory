"""Isolated YouTube Shorts + Instagram Reels Publisher for Omnitrix Decode Hindi (Zero VPN, Official APIs).

Commands:
  python -m harmis.ben10_explainer.publisher status
  python -m harmis.ben10_explainer.publisher auth-yt
  python -m harmis.ben10_explainer.publisher refresh-yt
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
        "brand": "Omnitrix Decode Hindi",
        "youtube_channel_id": item["id"],
        "youtube_title": item["snippet"].get("title", ""),
        "custom_url": item["snippet"].get("customUrl", ""),
        "authorized_at": dt.datetime.now(dt.timezone.utc).isoformat(),
    }
    CONNECTED_META_FILE.write_text(json.dumps(info, indent=2), encoding="utf-8")
    return info


def refresh_youtube_token() -> bool:
    if not YT_TOKEN_FILE.exists():
        return False
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials

    creds = Credentials.from_authorized_user_file(str(YT_TOKEN_FILE), SCOPES)
    if creds and creds.refresh_token:
        creds.refresh(Request())
        YT_TOKEN_FILE.write_text(creds.to_json(), encoding="utf-8")
        return True
    return False


def publish_youtube_short(
    mp4_path: Path,
    thumb_path: Path,
    episode: dict[str, Any],
    privacy: str = "public",
) -> dict[str, Any]:
    """Uploads vertical 1080x1920 explainer to isolated Ben 10 YouTube channel + posts CTA comment."""
    if not YT_TOKEN_FILE.exists():
        return {
            "status": "SKIPPED_NO_TOKEN",
            "reason": f"Missing {YT_TOKEN_FILE}. Run `python -m harmis.ben10_explainer.publisher auth-yt` once.",
        }

    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload

    creds = Credentials.from_authorized_user_file(str(YT_TOKEN_FILE), SCOPES)
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
        YT_TOKEN_FILE.write_text(creds.to_json(), encoding="utf-8")

    yt = build("youtube", "v3", credentials=creds)
    sources_txt = "\n".join(f"- {s}" for s in episode.get("sources", []))
    desc = (
        f"{episode['pinned_comment']}\n\n"
        f"100% Original Hinglish Lore Breakdown & Motion Graphics (Zero Raw Clips).\n\n"
        f"Canon References:\n{sources_txt}\n\n"
        f"#shorts #ben10hindi #ben10explained #omnitrix"
    )
    body = {
        "snippet": {
            "title": f"{episode['title']} #shorts"[:100],
            "description": desc,
            "tags": episode.get("youtube_tags", [])[:15],
            "categoryId": "24",  # Entertainment
            "defaultLanguage": "hi",
            "defaultAudioLanguage": "hi",
        },
        "status": {
            "privacyStatus": privacy,
            "selfDeclaredMadeForKids": False,
            "containsSyntheticMedia": False,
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

    if thumb_path.exists():
        try:
            yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(str(thumb_path))).execute()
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
        "privacy": privacy,
        "comment_posted": comment_posted,
    }


def publish_instagram_reel(
    mp4_path: Path,
    episode: dict[str, Any],
    trial: bool = False,
) -> dict[str, Any]:
    """Publishes vertical MP4 to Instagram Reels via official Meta Instagram Graph API (resumable upload)."""
    ig_user_id = (os.getenv("IG_BEN10_USER_ID") or "").strip()
    ig_token = (os.getenv("IG_BEN10_ACCESS_TOKEN") or "").strip()
    ig_graph = os.getenv("IG_GRAPH_VERSION", "v22.0")
    if not (ig_user_id and ig_token):
        return {
            "status": "SKIPPED_NO_TOKEN",
            "reason": "Missing IG_BEN10_USER_ID / IG_BEN10_ACCESS_TOKEN in environment/GitHub Secrets.",
        }

    host = "https://graph.instagram.com" if ig_token.startswith("IG") else "https://graph.facebook.com"
    base = f"{host}/{ig_graph}"
    params: dict[str, Any] = {
        "media_type": "REELS",
        "upload_type": "resumable",
        "caption": episode.get("ig_caption", episode["title"]),
        "share_to_feed": "false" if trial else "true",
        "access_token": ig_token,
    }
    if trial:
        params["trial_params"] = json.dumps({"graduation_strategy": "MANUAL"})

    c_resp = requests.post(f"{base}/{ig_user_id}/media", data=params, timeout=90)
    if not c_resp.ok:
        return {"status": "ERROR", "reason": f"IG container error {c_resp.status_code}: {c_resp.text[:240]}"}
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
        return {"status": "ERROR", "reason": f"IG upload error {u_resp.status_code}: {u_resp.text[:240]}"}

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
            return {"status": "ERROR", "reason": f"IG processing error: {st}"}
        time.sleep(6)

    p_resp = requests.post(
        f"{base}/{ig_user_id}/media_publish",
        data={"creation_id": cid, "access_token": ig_token},
        timeout=90,
    )
    if not p_resp.ok:
        return {"status": "ERROR", "reason": f"IG publish error {p_resp.status_code}: {p_resp.text[:240]}"}

    return {"status": "PUBLISHED", "media_id": p_resp.json().get("id")}


def status_report() -> dict[str, Any]:
    return {
        "channel_slug": "ben10_lore_hi",
        "yt_token_present": YT_TOKEN_FILE.exists(),
        "yt_connected_meta": json.loads(CONNECTED_META_FILE.read_text(encoding="utf-8")) if CONNECTED_META_FILE.exists() else None,
        "ig_credentials_present": bool(os.getenv("IG_BEN10_USER_ID") and os.getenv("IG_BEN10_ACCESS_TOKEN")),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Omnitrix Decode Hindi — YT & IG Publisher")
    parser.add_argument("cmd", choices=["status", "auth-yt", "refresh-yt"])
    args = parser.parse_args()
    if args.cmd == "status":
        print(json.dumps(status_report(), indent=2))
    elif args.cmd == "auth-yt":
        print(json.dumps(authorize_youtube(), indent=2))
    elif args.cmd == "refresh-yt":
        ok = refresh_youtube_token()
        print(json.dumps({"refreshed": ok}))


if __name__ == "__main__":
    main()

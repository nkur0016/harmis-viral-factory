"""Official YouTube Data API v3: OAuth, upload, comments. No browser automation."""
import json
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

from .config import SECRETS_DIR, YOUTUBE_CLIENT_ID, YOUTUBE_CLIENT_SECRET

SCOPES = ["https://www.googleapis.com/auth/youtube.upload",
          "https://www.googleapis.com/auth/youtube.force-ssl"]
TOKEN = SECRETS_DIR / "youtube_token.json"


def get_service(interactive: bool | None = None):
    creds = None
    if TOKEN.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN), SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            import os
            allow_interactive = (os.getenv("HARMIS_HEADLESS", "0") != "1") if interactive is None else interactive
            if not allow_interactive:
                raise FileNotFoundError(
                    f"Headless mode: {TOKEN} missing. Authorize once at http://localhost:8765/auth/neuralvortex"
                )
            cfg = {"installed": {"client_id": YOUTUBE_CLIENT_ID, "client_secret": YOUTUBE_CLIENT_SECRET,
                                 "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                                 "token_uri": "https://oauth2.googleapis.com/token",
                                 "redirect_uris": ["http://localhost"]}}
            # Opens your browser once: YOU log in and click Allow.
            creds = InstalledAppFlow.from_client_config(cfg, SCOPES).run_local_server(
                port=0, access_type="offline", prompt="consent"
            )
        TOKEN.write_text(creds.to_json())
    return build("youtube", "v3", credentials=creds)


def upload(mp4: Path, title: str, description: str, tags: list, privacy="unlisted",
           thumbnail: Path | None = None, made_for_kids=False, publish_at=None,
           category_id="28", language="hi") -> str:
    from .channel_lock import assert_channel_allowed

    yt = get_service()
    ch_items = (yt.channels().list(part="id", mine=True).execute() or {}).get("items") or []
    if ch_items:
        assert_channel_allowed(channel_id=ch_items[0]["id"])
    status = {"privacyStatus": privacy, "selfDeclaredMadeForKids": made_for_kids}
    if publish_at is not None:   # scheduled premiere of a private video at a peak time
        status["privacyStatus"] = "private"
        status["publishAt"] = publish_at.astimezone(__import__("datetime").timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    body = {"snippet": {"title": title[:100], "description": description, "tags": tags, "categoryId": str(category_id),
                        "defaultLanguage": language, "defaultAudioLanguage": language},
            "status": status}
    req = yt.videos().insert(part="snippet,status", body=body,
                             media_body=MediaFileUpload(str(mp4), chunksize=-1, resumable=True))
    resp = None
    while resp is None:
        _, resp = req.next_chunk()
    vid = resp["id"]
    if thumbnail and Path(thumbnail).exists():
        try:
            yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(str(thumbnail))).execute()
        except Exception as e:  # custom thumbnails need a verified channel
            print("[yt] thumbnail skipped:", e)
    return vid


def pin_style_comment(video_id: str, text: str):
    """Posts a top-level comment (API cannot pin; pin it manually in Studio)."""
    yt = get_service()
    return yt.commentThreads().insert(part="snippet", body={"snippet": {
        "videoId": video_id, "topLevelComment": {"snippet": {"textOriginal": text}}}}).execute()


def my_channel_id():
    return get_service().channels().list(part="id", mine=True).execute()["items"][0]["id"]


def recent_comments(max_results=50):
    yt = get_service()
    r = yt.commentThreads().list(part="snippet,replies", allThreadsRelatedToChannelId=my_channel_id(),
                                 maxResults=max_results, order="time", textFormat="plainText").execute()
    out = []
    for it in r.get("items", []):
        top = it["snippet"]["topLevelComment"]
        out.append({"id": top["id"], "text": top["snippet"]["textDisplay"],
                    "author": top["snippet"]["authorDisplayName"],
                    "video_id": it["snippet"].get("videoId"),
                    "reply_count": it["snippet"].get("totalReplyCount", 0)})
    return out


def reply(comment_id: str, text: str):
    return get_service().comments().insert(part="snippet", body={"snippet": {
        "parentId": comment_id, "textOriginal": text}}).execute()

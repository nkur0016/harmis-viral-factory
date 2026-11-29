"""Autonomously upload our 5-day QA-verified OpusDirector pack to YouTube ('viral dude' channel):
  - Day 1 (BUILD): PUBLIC immediately + starter comment
  - Days 2-5 (VOICE, NOTES, AGENT, STUDENT): scheduled into peak IST slots (or public if requested)
Also syncs authorized youtube_token.json into project harmis secrets for 24/7 Windows Task Scheduler autonomy.
"""
import datetime as dt
import json
import pathlib
import shutil
import sys

ROOT = pathlib.Path(r"C:\GAMES\project harmis")
sys.path.insert(0, str(ROOT))

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from harmis import store


def main():
    src_tok = pathlib.Path(r"D:\viral-ai-factory\secrets\youtube_token.json")
    dst_tok = ROOT / "secrets" / "youtube_token.json"
    dst_tok.parent.mkdir(parents=True, exist_ok=True)
    if src_tok.exists() and not dst_tok.exists():
        shutil.copy2(src_tok, dst_tok)
        print("SYNCED youtube_token.json ->", dst_tok, flush=True)

    creds = Credentials.from_authorized_user_file(str(dst_tok))
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
        dst_tok.write_text(creds.to_json(), encoding="utf-8")
    yt = build("youtube", "v3", credentials=creds)

    ch = yt.channels().list(part="id,snippet", mine=True).execute()["items"][0]
    print(f"CONNECTED YOUTUBE CHANNEL: {ch['snippet']['title']} ({ch['id']})", flush=True)

    IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
    now = dt.datetime.now(IST)
    out_root = ROOT / "output"

    day2_slot = (
        dt.datetime(now.year, now.month, now.day, 20, 30, tzinfo=IST)
        if now.hour < 20
        else (now + dt.timedelta(days=1)).replace(hour=12, minute=30, second=0, microsecond=0)
    )
    packs = [
        ("2026-11-29_free-ai-website-build", "public", None),
        ("2026-11-29_voicestudio-open-source", "private", day2_slot),
        ("2026-11-29_notebooklm-podcast-notes", "private", (now + dt.timedelta(days=1)).replace(hour=19, minute=0, second=0, microsecond=0)),
        ("2026-11-29_free-n8n-ai-agent", "private", (now + dt.timedelta(days=2)).replace(hour=19, minute=0, second=0, microsecond=0)),
        ("2026-11-29_student-pro-stack", "private", (now + dt.timedelta(days=3)).replace(hour=19, minute=0, second=0, microsecond=0)),
    ]

    for slug, priv, pub_at in packs:
        folder = out_root / slug
        sf = folder / "script.json"
        s = json.loads(sf.read_text(encoding="utf-8"))
        if s.get("youtube_id"):
            print("ALREADY_UPLOADED:", slug, s["youtube_id"], flush=True)
            continue
        status = {"privacyStatus": priv, "selfDeclaredMadeForKids": False}
        if pub_at is not None:
            status["privacyStatus"] = "private"
            status["publishAt"] = pub_at.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
        body = {
            "snippet": {
                "title": s["yt_title"][:100],
                "description": s["yt_description"],
                "tags": s.get("yt_tags", []),
                "categoryId": "28",
                "defaultLanguage": "hi",
                "defaultAudioLanguage": "hi",
            },
            "status": status,
        }
        print(f"UPLOADING {slug} | privacy={priv} | publishAt={status.get('publishAt')}", flush=True)
        req = yt.videos().insert(
            part="snippet,status",
            body=body,
            media_body=MediaFileUpload(str(folder / "video.mp4"), chunksize=-1, resumable=True),
        )
        resp = None
        while resp is None:
            _, resp = req.next_chunk()
        vid = resp["id"]
        chk = yt.videos().list(part="status", id=vid).execute()["items"][0]["status"]
        actual_priv = chk.get("privacyStatus")
        print(
            f"UPLOADED_OK: {slug} -> https://youtube.com/shorts/{vid} | "
            f"actual_privacy={actual_priv} | uploadStatus={chk.get('uploadStatus')} | publishAt={chk.get('publishAt')}",
            flush=True,
        )
        if actual_priv == "public":
            try:
                kw = s.get("keyword", "BUILD")
                yt.commentThreads().insert(
                    part="snippet",
                    body={
                        "snippet": {
                            "videoId": vid,
                            "topLevelComment": {
                                "snippet": {
                                    "textOriginal": f'Comment "{kw}" for the Free 4-Page Step-by-Step Starter Kit PDF 🚀 Subscribe for daily ₹0 AI workflows!'
                                }
                            },
                        }
                    },
                ).execute()
                print("STARTER_COMMENT_POSTED:", vid, flush=True)
            except Exception as ce:
                print("STARTER_COMMENT_SKIP:", ce, flush=True)
        store.log_post(slug, "youtube", vid, s, f"https://youtube.com/shorts/{vid}")
        s["youtube_id"] = vid
        s["youtube_privacy"] = actual_priv
        s["publish_at"] = (pub_at or now).isoformat()
        s["status"] = "scheduled"
        sf.write_text(json.dumps(s, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()

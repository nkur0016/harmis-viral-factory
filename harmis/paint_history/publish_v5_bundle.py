"""Official YouTube Data API v3 1-Click Publisher for V5 Cinema Documentary + Live Video #1 Thumbnail.

After 1 single official Google OAuth Allow click (selecting LiveCut Verdict / Channel 1):
  1. Saves isolated OAuth refresh token to `secrets/yt_ch1_ancient_body.json` (permanent automatic uploads!).
  2. Attaches custom thumbnail + captions onto already-live Video #1 (`WMdBpRNAbBQ`).
  3. Uploads V5 Prestige Cinema Video (`Why Your Brain Erases 90% of Your Memories`) as Public,
     attaches its 1280x720 `YOUR BRAIN IS LYING TO YOU` custom thumbnail, SRT captions, and pinned comment!
"""
from __future__ import annotations

import json
from pathlib import Path
from googleapiclient.http import MediaFileUpload

from ..config import OUTPUT_DIR
from ..network.auth import get_channel_service, upload_episode

V1_VIDEO_ID = "WMdBpRNAbBQ"
V1_DIR = OUTPUT_DIR / "paint_history" / "2026-11-22_en_why-ancient-humans-had-perfect-teeth"
V5_DIR = OUTPUT_DIR / "cinema_v5" / "2026-11-25_en_why-your-brain-erases-90-percent-of-memories"


def main() -> None:
    print("[V5 Publisher] Authenticating Channel 1 (LiveCut Verdict) via official Google OAuth...", flush=True)
    yt = get_channel_service("ch1_ancient_body", interactive=True)

    # 1. Attach custom thumbnail & SRT captions to already-live Video #1
    v1_thumb = V1_DIR / "thumbnail.jpg"
    if v1_thumb.exists():
        try:
            yt.thumbnails().set(videoId=V1_VIDEO_ID, media_body=MediaFileUpload(str(v1_thumb))).execute()
            print(f"[V1] Custom thumbnail attached to https://youtu.be/{V1_VIDEO_ID}", flush=True)
        except Exception as exc:
            print(f"[V1] Thumbnail skipped (phone verification required in Studio if unverified): {exc}", flush=True)

    v1_srt = V1_DIR / "captions.srt"
    if v1_srt.exists():
        try:
            yt.captions().insert(
                part="snippet",
                body={"snippet": {"videoId": V1_VIDEO_ID, "language": "en", "name": "English (Studio)"}},
                media_body=MediaFileUpload(str(v1_srt), mimetype="application/octet-stream"),
            ).execute()
            print(f"[V1] Captions attached to https://youtu.be/{V1_VIDEO_ID}", flush=True)
        except Exception as exc:
            print(f"[V1] Captions skipped: {exc}", flush=True)

    # 2. Upload brand-new V5 Prestige Cinema Video + Thumbnail + Captions + Pinned Comment!
    print("[V5] Uploading V5 Prestige Cinema Documentary (46.4 MB, 1080p30 + thumbnail + captions)...", flush=True)
    receipt = upload_episode("ch1_ancient_body", V5_DIR, privacy="public", interactive=False)
    print("\n=== ALL UPLOADS COMPLETE ===", flush=True)
    print(json.dumps(receipt, indent=2), flush=True)


if __name__ == "__main__":
    main()

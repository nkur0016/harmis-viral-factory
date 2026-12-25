#!/usr/bin/env python3
"""Zero-Laptop Cloud YouTube Shorts Uploader for Custom 3D Studio Shorts.

Runs inside GitHub Actions with restored `secrets/yt_*.json` OAuth tokens.
Enforces strict Zero-'AI' metadata rules, YPP-safe disclosures, and 6-hour anti-spam spacing.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from googleapiclient.http import MediaFileUpload
from harmis.ben10_explainer.publisher import (
    _check_channel_spacing,
    _resolve_active_youtube_client,
)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mp4", required=True, help="Path to 9:16 MP4 file")
    ap.add_argument("--thumb", default="", help="Optional path to cover JPG")
    ap.add_argument("--title", required=True, help="Clean Hindi/Hinglish title (no 'AI')")
    ap.add_argument("--description", required=True, help="Clean description (no 'AI')")
    ap.add_argument("--tags", default="kutte bike ke peeche kyu bhagte hai,dogs chase bike at night hindi,3d animation hindi,facts in hindi,science facts hindi,shorts")
    ap.add_argument("--comment", default="क्या आपके साथ भी रात को गली में ऐसा हुआ है? 😂 कमेंट में बताओ!")
    ap.add_argument("--slot", default="US1", help="Preferred YouTube token slot (US1 or IN1 only)")
    ap.add_argument("--privacy", default="public", choices=["public", "unlisted", "private"])
    ap.add_argument("--category", default="28", help="YouTube categoryId (27=Education, 28=Science & Tech)")
    ap.add_argument("--bypass-spacing", action="store_true")
    ap.add_argument("--out-json", default="/tmp/custom_short_upload_receipt.json")
    args = ap.parse_args()

    mp4_path = Path(args.mp4).resolve()
    if not mp4_path.exists():
        raise FileNotFoundError(f"MP4 not found: {mp4_path}")

    # Hard guard: zero 'AI' standalone word in title/description/tags
    for label, text in [("title", args.title), ("description", args.description), ("tags", args.tags)]:
        tokens = [tok.strip("#.,!?():;\"'").upper() for tok in text.replace("\n", " ").split()]
        if "AI" in tokens:
            raise ValueError(f"Policy violation: standalone 'AI' found in {label}!")

    yt, info, diag = _resolve_active_youtube_client(preferred_slot=args.slot)
    if yt is None:
        receipt = {
            "status": "FAILED_NO_HEALTHY_TOKEN",
            "checked": diag,
        }
        print(json.dumps(receipt, ensure_ascii=False, indent=2))
        return 1

    from harmis.channel_lock import assert_channel_allowed

    ch_id = info.get("youtube_channel_id", "")
    assert_channel_allowed(channel_id=ch_id)
    if not args.bypass_spacing and ch_id:
        allowed, wait_s = _check_channel_spacing(ch_id)
        if not allowed:
            receipt = {
                "status": "SKIPPED_SPACING_GUARD",
                "wait_minutes": wait_s // 60,
                "channel": info,
                "checked": diag,
            }
            print(json.dumps(receipt, ensure_ascii=False, indent=2))
            return 2

    tag_list = [t.strip() for t in args.tags.split(",") if t.strip()][:15]
    body = {
        "snippet": {
            "title": args.title.strip()[:100],
            "description": args.description.strip(),
            "tags": tag_list,
            "categoryId": str(args.category),
            "defaultLanguage": "hi",
            "defaultAudioLanguage": "hi",
        },
        "status": {
            "privacyStatus": args.privacy,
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

    thumb_set = False
    if args.thumb:
        tp = Path(args.thumb)
        if tp.exists():
            try:
                yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(str(tp))).execute()
                thumb_set = True
            except Exception:
                pass

    comment_posted = False
    if args.comment.strip():
        try:
            yt.commentThreads().insert(
                part="snippet",
                body={
                    "snippet": {
                        "videoId": vid,
                        "topLevelComment": {"snippet": {"textOriginal": args.comment.strip()}},
                    }
                },
            ).execute()
            comment_posted = True
        except Exception:
            pass

    receipt = {
        "status": "PUBLISHED",
        "video_id": vid,
        "shorts_url": f"https://youtube.com/shorts/{vid}",
        "watch_url": f"https://youtu.be/{vid}",
        "title": args.title.strip(),
        "channel_title": info.get("youtube_title", ""),
        "channel_handle": info.get("custom_url", ""),
        "channel_id": ch_id,
        "token_slot": info.get("token_slot", ""),
        "privacy": args.privacy,
        "thumb_set": thumb_set,
        "comment_posted": comment_posted,
    }
    Path(args.out_json).write_text(json.dumps(receipt, ensure_ascii=False, indent=2), encoding="utf-8")
    print("=== CUSTOM_SHORT_UPLOAD_RECEIPT_START ===")
    print(json.dumps(receipt, ensure_ascii=False, indent=2))
    print("=== CUSTOM_SHORT_UPLOAD_RECEIPT_END ===")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

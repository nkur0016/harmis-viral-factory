#!/usr/bin/env python3
"""Dedicated Autonomous @Hardtoonz22-Style 2D Comedy Channel Engine (`in4` -> Desi Toonz 2D Comedy).

Capabilities:
  1. Verifies `qa_report.json["passed"] == True` (`3840x2160` 4K UHD 16:9 + `-15 LUFS` + `yuv420p`) before ANY upload.
  2. Publishes BOTH:
       - Full `4K UHD 16:9` Multi-Character 2D Episode (`episode_16x9.mp4` + custom `thumbnail.jpg` + Series Playlist + Pinned/Top Comment)
       - Companion `4K UHD 9:16` Viral Hook Short (`short_9x16.mp4` funneling viewers to the Full 4K Episode!)
  3. Supports `--auto-daily`: picks the next fresh relatable Indian comedy storytime topic from a 30-episode bank,
     auto-writes + renders a brand-new 4K 2D episode via `produce_episode.py --topic ... --4k`, verifies QA, and uploads live!
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import requests
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

HARMIS_ROOT = Path(r"C:\GAMES\project harmis")
VAULT_CH_DIR = Path(r"D:\Harmis-Autonomous-OS\Drive_Vault\HardToonz_2D_Channel")
PRODUCE_SCRIPT = Path(r"C:\Users\kurve\.gemini\config\skills\desi-2d-toonz-studio\scripts\produce_episode.py")
SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.force-ssl",
    "https://www.googleapis.com/auth/youtube.readonly",
]

SERIES_PLAYLIST_TITLE = "Desi Toonz 2D Comedy — Official 4K Episodes"
SERIES_PLAYLIST_DESC = (
    "Original 4K 2D Indian Multi-Character Storytime & Middle-Class Family Comedy Episodes! "
    "Featuring Bantu, Mummy Ji, Papa Ji, Chintu, Shukla Sir & Van Bhaiya Ji."
)

DAILY_TOPIC_BANK: list[str] = [
    "Indian School PTM Day Horror vs Papa & Shukla Sir",
    "Middle Class Family Train General Coach & 8 Tiffin Boxes",
    "Indian Shaadi Buffet Plate Stacking vs Relatives",
    "Diwali Ghar Ki Safai & Mummy Ka Pankha Cleaning Mission",
    "Indian Exam Hall Farra vs Front Bench Topper Betrayal",
    "Desi Barber Shop Bhaiya 'Bas Halka Sa Side Se' Haircut Disaster",
    "Mohalla Gully Cricket Broken Window & Angry Uncle",
    "Indian Relatives Asking 'Beta Result Kya Raha' Roast",
    "Hostel 2 AM Maggi Party vs Warden Raid",
    "Middle Class AC Remote Hide-and-Seek in 45 Degree Summer",
    "Indian Tuition Teacher Extra Class on Sunday Morning",
    "Desi Mummy Bargaining Rs 500 Kurta Down to Rs 120 in Sarojini Market",
    "School Picnic Bus Backseat Antakshari & Vomiting Friend",
    "Indian Hospital Visiting Hours with 14 Relatives & 1 Kg Apples",
]


def _load_env() -> None:
    env_p = HARMIS_ROOT / ".env"
    if env_p.exists():
        for raw in env_p.read_text(encoding="utf-8", errors="ignore").splitlines():
            s = raw.strip()
            if s and not s.startswith("#") and "=" in s:
                k, v = s.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def get_in4_youtube_service() -> tuple[Any, Path, dict[str, Any]]:
    """Load `in4` OAuth credentials (or fallback to `in3` on the same approved multi-niche account)."""
    candidates = [
        HARMIS_ROOT / "secrets" / "yt_in4_bharat_itihas.json",
        HARMIS_ROOT / "secrets" / "yt_in3_paisa_blueprint.json",
    ]
    tok_path = next((p for p in candidates if p.exists()), None)
    if tok_path is None:
        raise FileNotFoundError("No YouTube OAuth token found for slot in4/in3")

    creds = Credentials.from_authorized_user_file(str(tok_path), SCOPES)
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
        tok_path.write_text(creds.to_json(), encoding="utf-8")

    yt = build("youtube", "v3", credentials=creds)
    ch_resp = yt.channels().list(part="snippet,statistics", mine=True).execute()
    ch_item = (ch_resp.get("items") or [{}])[0]
    return yt, tok_path, ch_item


def ensure_series_playlist(yt: Any) -> str:
    existing = yt.playlists().list(part="snippet", mine=True, maxResults=50).execute().get("items") or []
    for pl in existing:
        if (pl.get("snippet") or {}).get("title", "").strip().lower() == SERIES_PLAYLIST_TITLE.lower():
            return str(pl["id"])
    created = yt.playlists().insert(
        part="snippet,status",
        body={
            "snippet": {"title": SERIES_PLAYLIST_TITLE, "description": SERIES_PLAYLIST_DESC},
            "status": {"privacyStatus": "public"},
        },
    ).execute()
    return str(created["id"])


def add_to_playlist(yt: Any, playlist_id: str, video_id: str) -> None:
    try:
        yt.playlistItems().insert(
            part="snippet",
            body={
                "snippet": {
                    "playlistId": playlist_id,
                    "resourceId": {"kind": "youtube#video", "videoId": video_id},
                }
            },
        ).execute()
    except Exception as exc:
        print(f"[playlist] note: {str(exc)[:100]}")


def post_top_comment(yt: Any, video_id: str, text: str) -> str | None:
    try:
        resp = yt.commentThreads().insert(
            part="snippet",
            body={
                "snippet": {
                    "videoId": video_id,
                    "topLevelComment": {"snippet": {"textOriginal": text}},
                }
            },
        ).execute()
        return str(resp.get("id") or "")
    except Exception as exc:
        print(f"[comment] note: {str(exc)[:110]}")
        return None


def upload_video_file(
    yt: Any,
    mp4_path: Path,
    title: str,
    description: str,
    tags: list[str],
    privacy: str = "public",
    thumb_path: Path | None = None,
    category_id: str = "23",
    is_short: bool = False,
) -> str:
    clean_desc = description.replace("->", "→").replace("<", "").replace(">", "")[:4900]
    clean_title = title.replace("<", "").replace(">", "")[:100]
    sys.path.insert(0, str(HARMIS_ROOT))
    from harmis.account_dedup_guard import find_duplicate_on_account, list_account_videos, record_in_ledger
    dup = find_duplicate_on_account(yt, clean_title, is_short=is_short, allow_companion_pair=True)
    if dup:
        raise RuntimeError(
            f"DUPLICATE_TOPIC_ON_ACCOUNT: '{clean_title}' overlaps existing '{dup['existing_title']}' "
            f"({dup['existing_video_id']}, shared={dup['shared_tokens']})"
        )
    body = {
        "snippet": {
            "title": clean_title,
            "description": clean_desc,
            "tags": tags[:25],
            "categoryId": category_id,
            "defaultLanguage": "hi",
            "defaultAudioLanguage": "hi",
        },
        "status": {
            "privacyStatus": privacy,
            "selfDeclaredMadeForKids": False,
        },
    }
    media = MediaFileUpload(str(mp4_path), mimetype="video/mp4", chunksize=8 * 1024 * 1024, resumable=True)
    req = yt.videos().insert(part="snippet,status", body=body, media_body=media)
    resp = None
    while resp is None:
        _, resp = req.next_chunk()
    vid_id = str(resp["id"])
    try:
        ch_live_id, _, _ = list_account_videos(yt, max_results=5)
        record_in_ledger(ch_live_id, vid_id, clean_title, is_short, privacy)
    except Exception:
        pass

    if thumb_path and thumb_path.exists():
        try:
            yt.thumbnails().set(
                videoId=vid_id,
                media_body=MediaFileUpload(str(thumb_path), mimetype="image/jpeg"),
            ).execute()
            print(f"      [thumb] Custom comic thumbnail set on {vid_id}")
        except Exception as exc:
            print(f"      [thumb] note: {str(exc)[:100]}")

    return vid_id


def notify_telegram(msg: str) -> None:
    _load_env()
    tok = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    cid = os.getenv("TELEGRAM_CHAT_ID", "").strip()
    if not (tok and cid):
        return
    try:
        requests.post(
            f"https://api.telegram.org/bot{tok}/sendMessage",
            json={"chat_id": cid, "text": msg, "disable_web_page_preview": False},
            timeout=10,
        )
    except Exception:
        pass


def publish_episode_dir(ep_dir: Path, privacy: str = "public", upload_short: bool = True) -> dict[str, Any]:
    qa_path = ep_dir / "qa_report.json"
    ep_json_path = ep_dir / "episode.json"
    mp4_16x9 = ep_dir / "episode_16x9.mp4"
    mp4_short = ep_dir / "short_9x16.mp4"
    thumb_jpg = ep_dir / "thumbnail.jpg"

    if not qa_path.exists():
        raise FileNotFoundError(f"Missing qa_report.json in {ep_dir}")
    qa = json.loads(qa_path.read_text(encoding="utf-8"))
    if not qa.get("passed"):
        raise RuntimeError(f"QA gate failed for {ep_dir}: {qa.get('checks')}")

    ep = json.loads(ep_json_path.read_text(encoding="utf-8"))
    raw_title = str(ep.get("title") or "Scary Indian Morning & School Van Chaos!! | Desi 2D Comedy")
    ep_title = raw_title if "4K" in raw_title else f"{raw_title[:86]} (4K)"

    yt, tok_path, ch_item = get_in4_youtube_service()
    ch_id = ch_item.get("id", "")
    ch_title = (ch_item.get("snippet") or {}).get("title", "")
    playlist_id = ensure_series_playlist(yt)

    kw = str(ep.get("cta_keyword") or ("PTM" if "report card" in raw_title.lower() or "sign" in raw_title.lower() else "COMEDY")).upper()
    beats_list = ep.get("beats") or []
    summary_beats = " → ".join(
        str(b.get("en_sub") or b.get("subtitle") or "")[:90]
        for b in [beats_list[0], beats_list[len(beats_list) // 2], beats_list[-1]]
        if b
    ) if len(beats_list) >= 3 else raw_title
    ep_desc = str(ep.get("yt_description") or (
        f"😂 Comment '{kw}' — Part 2 + Behind-the-Scenes Rig Guide turant milega! Subscribe Desi Toonz 2D Comedy!\n\n"
        f"{raw_title}\n"
        f"Full 3-Act Original 2D Indian Comedy Storytime: {summary_beats}\n\n"
        "🎭 Cast (100% Original Nano-Banana Locked 2D Rig + Human Studio Voices):\n"
        "• Aarav (Class 10 Protagonist)\n"
        "• Papa Ji & Mummy Ji\n"
        "• Rohan (Mastermind Best Friend)\n"
        "• Verma Sir (Maths Teacher)\n\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        "🔔 Subscribe Desi Toonz 2D Comedy for Original 4K 2D Indian Storytime & Family Comedy!\n"
        "#DesiComedy #IndianAnimation #2DAnimation #SchoolLife #MiddleClassFamily #HindiComedy #4KAnimation"
    ))
    tags_ep = list(ep.get("yt_tags") or [
        "indian animation", "2d comedy hindi", "desi cartoon comedy", "indian school life animation",
        "middle class family comedy", "ptm funny video", "report card comedy hindi", "hindi storytime animation",
        "desi toonz 2d", "funny indian parents", "4k animation hindi",
    ])

    print(f"[upload 1/2] Uploading Full 4K 16:9 2D Episode -> {ch_title} ({ch_id}) [slot: in4]...")
    ep_vid_id = upload_video_file(
        yt=yt,
        mp4_path=mp4_16x9,
        title=ep_title,
        description=ep_desc,
        tags=tags_ep,
        privacy=privacy,
        thumb_path=thumb_jpg,
        category_id="23",
        is_short=False,
    )
    ep_url = f"https://youtu.be/{ep_vid_id}"
    add_to_playlist(yt, playlist_id, ep_vid_id)
    ep_comment_id = post_top_comment(
        yt,
        ep_vid_id,
        f"😂 Kya tumने bhi kabhi Report Card ya Test Paper chhupaya hai?! Comment '{kw}' likho Part 2 ke liye & Subscribe thoko! 🔥",
    )
    print(f"      LIVE Full 4K Episode: {ep_url}")

    short_vid_id = None
    short_url = None
    short_comment_id = None
    if upload_short and mp4_short.exists():
        short_hook = str(ep.get("short_hook_header") or "FAKE PAPA SIGN KAAND!!").title()
        short_title = f"{short_hook} 😂🔥 | Desi 2D Comedy (4K) #Shorts"[:100]
        short_desc = (
            f"▶️ Watch Full 4K 3-Act Story Ending Here: {ep_url}\n"
            f"😂 Comment '{kw}' for Part 2! {raw_title}\n\n"
            "#Shorts #DesiComedy #IndianAnimation #2DAnimation #SchoolLife #MiddleClassFamily #HindiComedy"
        )
        print("[upload 2/2] Uploading Companion 4K 9:16 Hook Short...")
        short_vid_id = upload_video_file(
            yt=yt,
            mp4_path=mp4_short,
            title=short_title,
            description=short_desc,
            tags=tags_ep + ["shorts", "youtubeshorts", "ytshorts"],
            privacy=privacy,
            thumb_path=None,
            category_id="23",
            is_short=True,
        )
        short_url = f"https://youtube.com/shorts/{short_vid_id}"
        add_to_playlist(yt, playlist_id, short_vid_id)
        short_comment_id = post_top_comment(
            yt,
            short_vid_id,
            f"😂 Dekho PTM mein Verma Sir & Papa Ji ke saamne kya hua (Full 4K Story) → {ep_url} | Comment '{kw}'! 🔥",
        )
        print(f"      LIVE 4K Hook Short: {short_url}")

    receipt = {
        "uploaded_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "slot_id": "in4",
        "series": SERIES_PLAYLIST_TITLE,
        "playlist_id": playlist_id,
        "youtube_channel_id": ch_id,
        "youtube_channel_title": ch_title,
        "token_used": str(tok_path),
        "privacy": privacy,
        "episode_dir": str(ep_dir),
        "episode_16x9_4k": {
            "video_id": ep_vid_id,
            "url": ep_url,
            "title": ep_title,
            "comment_id": ep_comment_id,
            "resolution": f"{qa['video']['width']}x{qa['video']['height']}",
            "duration_sec": qa["video"]["duration_sec"],
            "lufs": qa["audio"]["integrated_lufs"],
        },
        "short_9x16_4k": {
            "video_id": short_vid_id,
            "url": short_url,
            "comment_id": short_comment_id,
        } if short_vid_id else None,
    }

    VAULT_CH_DIR.mkdir(parents=True, exist_ok=True)
    log_path = VAULT_CH_DIR / "live_uploads.json"
    hist = json.loads(log_path.read_text(encoding="utf-8")) if log_path.exists() else []
    hist.append(receipt)
    log_path.write_text(json.dumps(hist, indent=2, ensure_ascii=False), encoding="utf-8")
    (ep_dir / "upload_receipt.json").write_text(json.dumps(receipt, indent=2, ensure_ascii=False), encoding="utf-8")

    notify_telegram(
        f"🎬 Desi Toonz 2D Comedy (4K @Hardtoonz22 Engine) LIVE!\n"
        f"• Full 4K 16:9 Episode: {ep_url}\n"
        f"• 4K 9:16 Hook Short: {short_url or 'N/A'}\n"
        f"• Playlist: https://www.youtube.com/playlist?list={playlist_id}\n"
        f"• QA: {qa['video']['width']}x{qa['video']['height']} | {qa['audio']['integrated_lufs']} LUFS | 6 Voices"
    )
    return receipt


def run_auto_daily(privacy: str = "public") -> dict[str, Any]:
    VAULT_CH_DIR.mkdir(parents=True, exist_ok=True)
    state_p = VAULT_CH_DIR / "series_state.json"
    state = json.loads(state_p.read_text(encoding="utf-8")) if state_p.exists() else {"next_idx": 0}
    idx = int(state.get("next_idx", 0))
    topic = DAILY_TOPIC_BANK[idx % len(DAILY_TOPIC_BANK)]
    ep_slug = f"ep{idx + 2:02d}_{dt.date.today().isoformat()}"
    ep_dir = VAULT_CH_DIR / ep_slug

    subprocess.run(
        [
            sys.executable,
            str(PRODUCE_SCRIPT),
            "--topic", topic,
            "--4k",
            "--out", str(ep_dir),
        ],
        check=True,
    )
    receipt = publish_episode_dir(ep_dir, privacy=privacy, upload_short=True)
    state["next_idx"] = idx + 1
    state["last_run"] = dt.datetime.now(dt.timezone.utc).isoformat()
    state_p.write_text(json.dumps(state, indent=2), encoding="utf-8")
    return receipt


def main() -> int:
    ap = argparse.ArgumentParser(description="Desi Toonz 2D Comedy Channel Publisher & Daily Runner")
    ap.add_argument("--episode-dir", type=Path, help="Path to rendered 4K episode folder")
    ap.add_argument("--auto-daily", action="store_true", help="Generate + render + publish next daily 4K episode")
    ap.add_argument("--privacy", choices=["public", "unlisted", "private"], default="public")
    ap.add_argument("--no-short", action="store_true")
    args = ap.parse_args()

    _load_env()
    if args.auto_daily:
        res = run_auto_daily(privacy=args.privacy)
    elif args.episode_dir:
        res = publish_episode_dir(args.episode_dir.resolve(), privacy=args.privacy, upload_short=not args.no_short)
    else:
        raise SystemExit("Pass --episode-dir <dir> or --auto-daily")

    print(json.dumps(res, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

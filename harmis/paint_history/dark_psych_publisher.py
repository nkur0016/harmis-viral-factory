"""Isolated Dual-Channel (Hindi + English) YouTube Publisher for DarkPsych2D Long-Form + Shorts.

Strict channel isolation:
  - Hindi Channel   -> `secrets/yt_darkpsych_hi.json` (`channels/darkpsych_hi/connected_channel.json`)
  - English Channel -> `secrets/yt_darkpsych_en.json` (`channels/darkpsych_en/connected_channel.json`)

Commands:
  python -m harmis.paint_history.dark_psych_publisher status
  python -m harmis.paint_history.dark_psych_publisher dry-run
  python -m harmis.paint_history.dark_psych_publisher auth [hi|en|both]
  python -m harmis.paint_history.dark_psych_publisher publish [hi|en|both] [--privacy public|unlisted|private] [--dir <custom_dir>]
  python -m harmis.paint_history.dark_psych_publisher refresh
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import subprocess
import sys
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

from ..config import OUTPUT_DIR, ROOT, SECRETS_DIR
from ..network.auth import (
    SCOPES,
    _oauth_client_config,
    _run_resilient_oauth_server,
    _sanitize_yt_text,
)

OUT_BASE = OUTPUT_DIR / "rea_darkpsych"
CHANNELS_ROOT = ROOT / "channels"

CHANNEL_CFG = {
    "hi": {
        "id": "darkpsych_hi",
        "brand": "MindDecode Hindi",
        "region": "IN",
        "language": "hi",
        "default_dir": OUT_BASE / "hindi_master",
        "token": SECRETS_DIR / "yt_darkpsych_hi.json",
        "meta": CHANNELS_ROOT / "darkpsych_hi" / "connected_channel.json",
    },
    "en": {
        "id": "darkpsych_en",
        "brand": "MindDecode 2D",
        "region": "US",
        "language": "en",
        "default_dir": OUT_BASE / "english_master",
        "token": SECRETS_DIR / "yt_darkpsych_en.json",
        "meta": CHANNELS_ROOT / "darkpsych_en" / "connected_channel.json",
    },
}


def authorize_lang(lang: str, force: bool = False) -> dict:
    cfg = CHANNEL_CFG[lang]
    SECRETS_DIR.mkdir(parents=True, exist_ok=True)
    cfg["meta"].parent.mkdir(parents=True, exist_ok=True)
    tok = cfg["token"]
    creds = None
    if tok.exists() and not force:
        creds = Credentials.from_authorized_user_file(str(tok), SCOPES)
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
            tok.write_text(creds.to_json(), encoding="utf-8")

    if not creds or not creds.valid:
        print(f"\n[DarkPsych OAuth] Connecting {lang.upper()} channel: {cfg['brand']} ({cfg['id']})", flush=True)
        print("[DarkPsych OAuth] Pick the exact YouTube channel in Chrome and click Allow.", flush=True)
        flow = InstalledAppFlow.from_client_config(_oauth_client_config(cfg["region"]), SCOPES)
        creds = _run_resilient_oauth_server(
            flow,
            port=int(os.getenv("YOUTUBE_OAUTH_PORT", "0") or "0"),
            open_browser=os.getenv("YOUTUBE_OAUTH_NO_BROWSER", "0") != "1",
            success_message=f"Connected '{cfg['brand']}' ({lang.upper()})! You can close this tab.",
        )
        tok.write_text(creds.to_json(), encoding="utf-8")

    yt = build("youtube", "v3", credentials=creds)
    items = (yt.channels().list(part="snippet,statistics", mine=True).execute()).get("items") or []
    if not items:
        raise SystemExit(
            f"OAuth succeeded for {lang.upper()}, but no YouTube channel exists on this Google account yet. "
            "Create one at https://www.youtube.com/create_channel and re-run."
        )
    item = items[0]
    info = {
        "lang": lang,
        "slot_id": cfg["id"],
        "brand": cfg["brand"],
        "youtube_channel_id": item["id"],
        "youtube_title": item["snippet"].get("title", ""),
        "custom_url": item["snippet"].get("customUrl", ""),
        "subscribers": item.get("statistics", {}).get("subscriberCount", "0"),
        "authorized_at": dt.datetime.now(dt.timezone.utc).isoformat(),
    }
    cfg["meta"].write_text(json.dumps(info, indent=2), encoding="utf-8")
    print(f"[DarkPsych OAuth] LINKED {lang.upper()} -> {info['youtube_title']} ({info['youtube_channel_id']})", flush=True)
    return info


def get_service(lang: str, interactive: bool = False):
    cfg = CHANNEL_CFG[lang]
    tok = cfg["token"]
    if not tok.exists():
        if interactive:
            authorize_lang(lang)
        else:
            raise FileNotFoundError(
                f"{lang.upper()} channel OAuth token missing ({tok}). "
                f"Run once: python -m harmis.paint_history.dark_psych_publisher auth {lang}"
            )
    creds = Credentials.from_authorized_user_file(str(tok), SCOPES)
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
        tok.write_text(creds.to_json(), encoding="utf-8")
    elif not creds.valid:
        if interactive:
            authorize_lang(lang, force=True)
            creds = Credentials.from_authorized_user_file(str(tok), SCOPES)
        else:
            raise RuntimeError(f"Token invalid for {lang}; re-run auth {lang} --force")
    return build("youtube", "v3", credentials=creds)


def _upload_one(
    yt,
    lang: str,
    mp4: Path,
    meta: dict,
    thumb: Path | None,
    srt: Path | None,
    privacy: str,
    related_url: str | None = None,
) -> dict:
    title = _sanitize_yt_text(meta.get("title") or mp4.stem)[:100]
    desc = _sanitize_yt_text(meta.get("description") or "")
    if related_url and related_url not in desc:
        desc = f"WATCH FULL 2D BREAKDOWN: {related_url}\n\n" + desc
    tags = [str(t)[:40] for t in (meta.get("tags") or [])[:25]]
    is_short = bool(meta.get("is_short"))

    body = {
        "snippet": {
            "title": title,
            "description": desc[:4900],
            "tags": tags,
            "categoryId": str(meta.get("category_id", "27")),
            "defaultLanguage": lang,
            "defaultAudioLanguage": lang,
        },
        "status": {
            "privacyStatus": privacy,
            "selfDeclaredMadeForKids": False,
        },
    }
    req = yt.videos().insert(
        part="snippet,status",
        body=body,
        media_body=MediaFileUpload(str(mp4), chunksize=8 * 1024 * 1024, resumable=True),
    )
    resp = None
    while resp is None:
        prog, resp = req.next_chunk()
        if prog:
            print(f"[publish:{lang}:{'short' if is_short else 'long'}] {int(prog.progress() * 100)}%", flush=True)

    vid = resp["id"]
    actual_privacy = resp.get("status", {}).get("privacyStatus", privacy)
    url = f"https://youtube.com/shorts/{vid}" if is_short else f"https://youtu.be/{vid}"
    print(f"[publish:{lang}] LIVE ({actual_privacy}): {url}", flush=True)

    thumb_ok = False
    if thumb and thumb.exists() and not is_short:
        try:
            yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(str(thumb))).execute()
            thumb_ok = True
        except Exception as exc:
            print(f"[publish:{lang}] Thumbnail skipped: {exc}", flush=True)

    cap_ok = False
    if srt and srt.exists():
        try:
            yt.captions().insert(
                part="snippet",
                body={"snippet": {"videoId": vid, "language": lang, "name": "Studio Captions"}},
                media_body=MediaFileUpload(str(srt), mimetype="application/octet-stream"),
            ).execute()
            cap_ok = True
        except Exception as exc:
            print(f"[publish:{lang}] Captions skipped: {exc}", flush=True)

    comment_ok = False
    pin = str(meta.get("pinned_comment", "")).strip()
    if related_url and pin and related_url not in pin:
        pin = f"{pin}\nFull 2D Video: {related_url}"
    if pin and actual_privacy != "private":
        try:
            yt.commentThreads().insert(
                part="snippet",
                body={"snippet": {"videoId": vid, "topLevelComment": {"snippet": {"textOriginal": pin}}}},
            ).execute()
            comment_ok = True
        except Exception as exc:
            print(f"[publish:{lang}] Top comment skipped: {exc}", flush=True)

    return {
        "lang": lang,
        "video_id": vid,
        "url": url,
        "is_short": is_short,
        "privacy": actual_privacy,
        "thumbnail_set": thumb_ok,
        "captions_set": cap_ok,
        "comment_posted": comment_ok,
        "uploaded_at": dt.datetime.now(dt.timezone.utc).isoformat(),
    }


def publish_lang(lang: str, work_dir: Path | None = None, privacy: str = "public", interactive: bool = True) -> dict:
    cfg = CHANNEL_CFG[lang]
    wdir = Path(work_dir) if work_dir else cfg["default_dir"]
    yt = get_service(lang, interactive=interactive)

    long_mp4 = wdir / "video.mp4"
    long_meta = json.loads((wdir / "meta.json").read_text(encoding="utf-8"))
    long_receipt = _upload_one(
        yt, lang, long_mp4, long_meta,
        thumb=wdir / "thumbnail.jpg",
        srt=wdir / "captions.srt",
        privacy=privacy,
    )
    (wdir / "upload_receipt.json").write_text(json.dumps(long_receipt, indent=2), encoding="utf-8")

    short_receipt = None
    short_mp4 = wdir / "short_9x16.mp4"
    short_meta_f = wdir / "short_meta.json"
    if short_mp4.exists() and short_meta_f.exists():
        short_meta = json.loads(short_meta_f.read_text(encoding="utf-8"))
        short_receipt = _upload_one(
            yt, lang, short_mp4, short_meta,
            thumb=None,
            srt=wdir / "short_captions.srt",
            privacy=privacy,
            related_url=long_receipt["url"],
        )
        (wdir / "short_upload_receipt.json").write_text(json.dumps(short_receipt, indent=2), encoding="utf-8")

    try:
        from .. import store as _store
        lines = [
            f"DarkPsych2D Published [{lang.upper()} | {cfg['brand']}]",
            f"16:9 Full: {long_receipt['url']} (thumb={long_receipt['thumbnail_set']}, srt={long_receipt['captions_set']})",
        ]
        if short_receipt:
            lines.append(f"9:16 Short: {short_receipt['url']}")
        _store.telegram("\n".join(lines))
    except Exception as exc:
        print(f"[publish:{lang}] Telegram notify skipped: {exc}", flush=True)

    return {"long": long_receipt, "short": short_receipt}


def _probe_video(mp4: Path) -> dict:
    r = subprocess.run(
        [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration,size",
            "-show_entries", "stream=codec_type,codec_name,width,height,sample_rate",
            "-of", "json", str(mp4),
        ],
        capture_output=True, text=True, check=True,
    )
    data = json.loads(r.stdout)
    v = next((s for s in data["streams"] if s["codec_type"] == "video"), {})
    a = next((s for s in data["streams"] if s["codec_type"] == "audio"), {})
    return {
        "w": int(v.get("width", 0)),
        "h": int(v.get("height", 0)),
        "vcodec": v.get("codec_name"),
        "acodec": a.get("codec_name"),
        "sr": int(a.get("sample_rate", 0)),
        "dur": round(float(data["format"]["duration"]), 2),
        "mb": round(int(data["format"]["size"]) / 1e6, 2),
    }


def dry_run_verify() -> bool:
    ok_all = True
    print("\n=== DARKPSYCH DUAL-LANGUAGE UPLOAD PRE-FLIGHT QA ===")
    for lang, cfg in CHANNEL_CFG.items():
        wdir = cfg["default_dir"]
        print(f"\n[{lang.upper()} | {cfg['brand']}] -> {wdir}")
        checks = [
            ("16:9 Video", wdir / "video.mp4", (1920, 1080)),
            ("9:16 Short", wdir / "short_9x16.mp4", (1080, 1920)),
        ]
        for label, fp, (ew, eh) in checks:
            if not fp.exists():
                print(f"  [FAIL] {label} missing: {fp}")
                ok_all = False
                continue
            info = _probe_video(fp)
            valid = (info["w"] == ew and info["h"] == eh and info["vcodec"] == "h264" and info["acodec"] == "aac" and info["dur"] >= 20.0)
            tag = "PASS" if valid else "FAIL"
            if not valid:
                ok_all = False
            print(f"  [{tag}] {label}: {info['w']}x{info['h']} {info['vcodec']}/{info['acodec']} {info['sr']}Hz | {info['dur']}s | {info['mb']} MB")

        for req_name in ("thumbnail.jpg", "cover_9x16.jpg", "captions.srt", "short_captions.srt", "meta.json", "short_meta.json"):
            fp = wdir / req_name
            if not fp.exists() or fp.stat().st_size == 0:
                print(f"  [FAIL] Missing/empty: {req_name}")
                ok_all = False
            else:
                print(f"  [PASS] {req_name} ({fp.stat().st_size:,} bytes)")

        for mf in ("meta.json", "short_meta.json"):
            fp = wdir / mf
            if fp.exists():
                m = json.loads(fp.read_text(encoding="utf-8"))
                tlen = len(m.get("title", ""))
                bad_chars = "<" in m.get("description", "") or ">" in m.get("description", "")
                if tlen > 100 or bad_chars:
                    print(f"  [FAIL] {mf}: title_len={tlen}, has_angle_brackets={bad_chars}")
                    ok_all = False
                else:
                    print(f"  [PASS] {mf}: title_len={tlen} <= 100, YouTube-safe text")

        bdir = CHANNELS_ROOT / cfg["id"]
        for bk in ("avatar_800x800.png", "banner_2560x1440.png", "channel_setup.md", "topics_30day.json"):
            fp = bdir / bk
            if not fp.exists() or fp.stat().st_size == 0:
                print(f"  [FAIL] Brand kit missing: {bk}")
                ok_all = False
            else:
                print(f"  [PASS] Brand kit {bk} ({fp.stat().st_size:,} bytes)")

        tok_state = "LINKED" if cfg["token"].exists() else "PENDING ONE-TIME OAUTH ALLOW"
        print(f"  [AUTH] {cfg['token'].name}: {tok_state}")

    print("\nPRE-FLIGHT RESULT:", "ALL MEDIA & METADATA 100% READY!" if ok_all else "ISSUES DETECTED!")
    return ok_all


def print_status() -> None:
    print("\n=== DARKPSYCH 2D DUAL-CHANNEL STATUS ===")
    for lang, cfg in CHANNEL_CFG.items():
        linked = cfg["token"].exists()
        ch_info = json.loads(cfg["meta"].read_text(encoding="utf-8")) if cfg["meta"].exists() else {}
        long_ok = (cfg["default_dir"] / "video.mp4").exists()
        short_ok = (cfg["default_dir"] / "short_9x16.mp4").exists()
        print(
            f"  [{lang.upper()}] {cfg['brand']:16s} | OAuth={'LINKED' if linked else 'PENDING':7s} "
            f"| YT={ch_info.get('youtube_title', '—')} | 16:9={'OK' if long_ok else 'NO'} | 9:16={'OK' if short_ok else 'NO'}"
        )


def refresh_tokens() -> None:
    for lang, cfg in CHANNEL_CFG.items():
        tok = cfg["token"]
        if not tok.exists():
            print(f"[refresh:{lang}] pending OAuth link")
            continue
        creds = Credentials.from_authorized_user_file(str(tok), SCOPES)
        creds.refresh(Request())
        tok.write_text(creds.to_json(), encoding="utf-8")
        print(f"[refresh:{lang}] OK")


def main() -> None:
    ap = argparse.ArgumentParser(description="DarkPsych2D Dual-Language Isolated YouTube Publisher")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status")
    sub.add_parser("dry-run")
    sub.add_parser("refresh")

    p_auth = sub.add_parser("auth")
    p_auth.add_argument("target", choices=["hi", "en", "both"], default="both", nargs="?")
    p_auth.add_argument("--force", action="store_true")

    p_pub = sub.add_parser("publish")
    p_pub.add_argument("target", choices=["hi", "en", "both"], default="both", nargs="?")
    p_pub.add_argument("--privacy", choices=["public", "unlisted", "private"], default="public")
    p_pub.add_argument("--dir", default="")
    p_pub.add_argument("--non-interactive", action="store_true")

    args = ap.parse_args()
    if args.cmd == "status":
        print_status()
    elif args.cmd == "dry-run":
        sys.exit(0 if dry_run_verify() else 1)
    elif args.cmd == "refresh":
        refresh_tokens()
    elif args.cmd == "auth":
        targets = ["hi", "en"] if args.target == "both" else [args.target]
        for lg in targets:
            authorize_lang(lg, force=args.force)
    elif args.cmd == "publish":
        targets = ["hi", "en"] if args.target == "both" else [args.target]
        for lg in targets:
            publish_lang(
                lg,
                work_dir=Path(args.dir) if args.dir else None,
                privacy=args.privacy,
                interactive=not args.non_interactive,
            )


if __name__ == "__main__":
    main()

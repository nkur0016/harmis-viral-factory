#!/usr/bin/env python3
"""Unified Zero-OAuth-Headache Social Auto-Publisher (Zernio + Upload-Post + Blotato).

Publishes ALL ready videos across ALL 6 Antigravity chats directly to:
  - YouTube Shorts & Long-Form (PUBLIC immediately — no GCP Console / no Private-lock audit!)
  - Instagram Reels (directly — no Meta Developer App / no browser file-upload needed!)

Supported Free/Unified Backends (set ANY ONE key in C:\\GAMES\\project harmis\\.env):
  1. ZERNIO_API_KEY       (https://zernio.com — FREE FOREVER: 2 accounts YT+IG, unlimited posts, local MP4 via presign!)
  2. UPLOAD_POST_API_KEY  (https://www.upload-post.com — Free tier, direct local MP4 multipart to YT+IG!)
     + UPLOAD_POST_USER   (profile name configured in Upload-Post dashboard, default: neuralvortex)

Usage:
  python tools\\zernio_uploadpost_publisher.py --check
  python tools\\zernio_uploadpost_publisher.py --publish --limit 2 --platforms youtube,instagram
  python tools\\zernio_uploadpost_publisher.py --publish --slot livecut --limit 5 --platforms youtube
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
from pathlib import Path
from typing import Any

import requests

ROOT = Path(r"C:\GAMES\project harmis")
sys.path.insert(0, str(ROOT / "tools"))

from master_youtube_hub import (  # noqa: E402
    IST,
    SLOTS,
    build_queue_for_slot,
    load_env,
    load_receipts,
    next_publish_slots_utc,
    save_receipt,
)

ENV = load_env(ROOT / ".env")
ZERNIO_BASE = "https://zernio.com/api/v1"
UPLOAD_POST_URL = "https://api.upload-post.com/api/upload"


def get_env(k: str, default: str = "") -> str:
    return (os.getenv(k) or ENV.get(k) or default).strip()


# =============================================================================
# BACKEND 1: ZERNIO (formerly Late.dev) — FREE FOREVER (2 accounts, unlimited)
# =============================================================================
def zernio_headers(api_key: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}


def zernio_list_accounts(api_key: str) -> list[dict[str, Any]]:
    r = requests.get(f"{ZERNIO_BASE}/accounts", headers=zernio_headers(api_key), timeout=30)
    if not r.ok:
        raise RuntimeError(f"Zernio /accounts HTTP {r.status_code}: {r.text[:300]}")
    data = r.json()
    if isinstance(data, list):
        return data
    return data.get("accounts") or data.get("data") or []


def zernio_upload_local_mp4(api_key: str, mp4_path: Path) -> str:
    size = mp4_path.stat().st_size
    presign_r = requests.post(
        f"{ZERNIO_BASE}/media/presign",
        headers=zernio_headers(api_key),
        json={"filename": mp4_path.name, "contentType": "video/mp4", "size": size},
        timeout=30,
    )
    if not presign_r.ok:
        raise RuntimeError(f"Zernio /media/presign HTTP {presign_r.status_code}: {presign_r.text[:300]}")
    p = presign_r.json()
    upload_url = p.get("uploadUrl") or p.get("upload_url")
    public_url = p.get("publicUrl") or p.get("public_url") or p.get("url")
    if not upload_url or not public_url:
        raise RuntimeError(f"Unexpected Zernio presign response: {p}")

    with open(mp4_path, "rb") as f:
        put_r = requests.put(upload_url, headers={"Content-Type": "video/mp4"}, data=f, timeout=600)
    if not put_r.ok:
        raise RuntimeError(f"Zernio R2 PUT failed HTTP {put_r.status_code}: {put_r.text[:200]}")
    return public_url


def zernio_publish_item(
    api_key: str,
    item: dict[str, Any],
    accounts: list[dict[str, Any]],
    platforms: list[str],
    scheduled_for: str | None = None,
) -> dict[str, Any]:
    mp4 = Path(item["mp4"])
    print(f"[Zernio] Uploading {mp4.name} ({mp4.stat().st_size // (1024*1024)} MB) via presigned URL...", flush=True)
    public_url = zernio_upload_local_mp4(api_key, mp4)

    plat_entries: list[dict[str, Any]] = []
    for pname in platforms:
        matched = next(
            (a for a in accounts if str(a.get("platform", "")).lower() == pname.lower()),
            None,
        )
        if not matched:
            print(f"[Zernio] WARN: No connected '{pname}' account found in Zernio dashboard; skipping {pname}.")
            continue
        acc_id = matched.get("_id") or matched.get("id") or matched.get("accountId")
        entry: dict[str, Any] = {"platform": pname.lower(), "accountId": acc_id}
        if pname.lower() == "youtube":
            entry["platformSpecificData"] = {
                "title": item["title"][:100],
                "visibility": "public",
                "madeForKids": False,
            }
        plat_entries.append(entry)

    if not plat_entries:
        raise RuntimeError("No matching connected social accounts found in Zernio! Connect YouTube / Instagram on zernio.com first.")

    payload: dict[str, Any] = {
        "content": (item.get("description") or item["title"])[:2150],
        "mediaItems": [{"type": "video", "url": public_url}],
        "platforms": plat_entries,
    }
    if scheduled_for:
        payload["scheduledFor"] = scheduled_for
    else:
        payload["publishNow"] = True

    r = requests.post(f"{ZERNIO_BASE}/posts", headers=zernio_headers(api_key), json=payload, timeout=120)
    if not r.ok:
        raise RuntimeError(f"Zernio /posts HTTP {r.status_code}: {r.text[:400]}")
    return r.json()


# =============================================================================
# BACKEND 2: UPLOAD-POST — Direct Local MP4 Multipart to YouTube + Instagram
# =============================================================================
def upload_post_publish_item(
    api_key: str,
    profile_user: str,
    item: dict[str, Any],
    platforms: list[str],
    scheduled_for: str | None = None,
) -> dict[str, Any]:
    mp4 = Path(item["mp4"])
    print(f"[Upload-Post] Multipart uploading {mp4.name} to {platforms} as user='{profile_user}'...", flush=True)
    data: list[tuple[str, str]] = [
        ("title", item["title"][:100]),
        ("description", (item.get("description") or item["title"])[:4900]),
        ("user", profile_user),
    ]
    for p in platforms:
        data.append(("platform[]", p.lower()))
    if scheduled_for:
        data.append(("scheduled_date", scheduled_for))

    with open(mp4, "rb") as f:
        r = requests.post(
            UPLOAD_POST_URL,
            headers={"Authorization": f"Apikey {api_key}"},
            data=data,
            files={"video": (mp4.name, f, "video/mp4")},
            timeout=600,
        )
    if not r.ok:
        raise RuntimeError(f"Upload-Post HTTP {r.status_code}: {r.text[:400]}")
    return r.json()


def main() -> int:
    parser = argparse.ArgumentParser(description="Publish ready videos across all 6 chats via Zernio or Upload-Post")
    parser.add_argument("--check", action="store_true", help="Check configured keys and connected accounts")
    parser.add_argument("--publish", action="store_true", help="Publish queued videos now")
    parser.add_argument("--slot", default="neuralvortex", choices=list(SLOTS.keys()))
    parser.add_argument("--platforms", default="youtube,instagram", help="Comma-separated: youtube,instagram")
    parser.add_argument("--limit", type=int, default=2)
    parser.add_argument("--backend", default="auto", choices=["auto", "zernio", "uploadpost"])
    args = parser.parse_args()

    zernio_key = get_env("ZERNIO_API_KEY")
    up_key = get_env("UPLOAD_POST_API_KEY")
    up_user = get_env("UPLOAD_POST_USER", "neuralvortex")

    backend = args.backend
    if backend == "auto":
        if zernio_key:
            backend = "zernio"
        elif up_key:
            backend = "uploadpost"
        else:
            backend = "none"

    if args.check or backend == "none":
        print(f"ZERNIO_API_KEY:      {'SET' if zernio_key else 'MISSING'}")
        print(f"UPLOAD_POST_API_KEY: {'SET' if up_key else 'MISSING'} (user={up_user})")
        if zernio_key:
            try:
                accs = zernio_list_accounts(zernio_key)
                print(f"Zernio Connected Accounts ({len(accs)}):")
                for a in accs:
                    print(f"  - {a.get('platform')}: {a.get('username') or a.get('displayName')} (id={a.get('_id') or a.get('id')})")
            except Exception as e:
                print(f"Zernio check error: {e}")
        if backend == "none":
            print("\nAdd ZERNIO_API_KEY=sk_... (FREE forever at https://zernio.com) or UPLOAD_POST_API_KEY=... to C:\\GAMES\\project harmis\\.env")
            return 1
        if args.check:
            return 0

    if not args.publish:
        return 0

    platforms = [p.strip().lower() for p in args.platforms.split(",") if p.strip()]
    queue = build_queue_for_slot(args.slot)
    receipts = load_receipts().get("uploads", {})
    pending = [it for it in queue if it["key"] not in receipts][: args.limit]
    if not pending:
        print(f"All items in slot '{args.slot}' already uploaded!")
        return 0

    cfg = SLOTS[args.slot]
    sched_slots = next_publish_slots_utc(cfg["tz"], cfg["slots_local"], len(pending))
    accounts = zernio_list_accounts(zernio_key) if backend == "zernio" else []

    for idx, item in enumerate(pending):
        sched = None if idx == 0 else sched_slots[idx]
        if backend == "zernio":
            resp = zernio_publish_item(zernio_key, item, accounts, platforms, scheduled_for=sched)
        else:
            resp = upload_post_publish_item(up_key, up_user, item, platforms, scheduled_for=sched)
        print(f"[OK] Published ({idx+1}/{len(pending)}) {item['title']} -> {json.dumps(resp)[:260]}", flush=True)
        save_receipt(
            item["key"],
            {
                "slot_id": args.slot,
                "backend": backend,
                "platforms": platforms,
                "title": item["title"],
                "scheduled_for": sched or "NOW",
                "response": resp,
                "uploaded_at": dt.datetime.now(IST).isoformat(),
            },
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

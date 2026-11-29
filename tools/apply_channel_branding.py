#!/usr/bin/env python3
"""Automatically apply Viral Channel Banner, Description, SEO Keywords, and Country via YouTube Data API v3.

Usage:
  python tools\\apply_channel_branding.py all          # Apply to ALL connected channels
  python tools\\apply_channel_branding.py in1 in3      # Apply to specific slot(s)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from googleapiclient.http import MediaFileUpload

ROOT = Path(r"C:\GAMES\project harmis")
sys.path.insert(0, str(ROOT / "tools"))

from master_youtube_hub import SLOTS, canonical_slot, get_yt_service_for_slot  # noqa: E402

MASTER_JSON = ROOT / "channels" / "viral_branding_master.json"


def apply_branding_to_slot(slot_id: str) -> dict[str, Any]:
    slot_id = canonical_slot(slot_id)
    master = json.loads(MASTER_JSON.read_text(encoding="utf-8"))
    if slot_id not in SLOTS or slot_id not in master:
        return {"slot": slot_id, "ok": False, "error": "Unknown slot"}

    cfg = SLOTS[slot_id]
    brand = master[slot_id]
    tok = cfg["token_targets"][0]
    if not tok.exists() or tok.stat().st_size < 40:
        return {"slot": slot_id, "ok": False, "skipped": "not_connected_yet"}

    yt = get_yt_service_for_slot(slot_id)
    ch_resp = yt.channels().list(part="id,snippet,brandingSettings", mine=True).execute()
    items = ch_resp.get("items") or []
    if not items:
        return {"slot": slot_id, "ok": False, "error": "No YouTube channel found on token"}

    ch = items[0]
    cid = ch["id"]
    ch_title = ch["snippet"].get("title", "")

    # 1. Upload 2560x1440 Viral Channel Banner via official channelBanners.insert
    banner_dir = Path(r"D:\stream-clip-factory\brand") if slot_id == "livecut" else (ROOT / "channels" / brand["id"])
    banner_path = banner_dir / "banner_2560x1440.png"
    banner_url = None
    banner_err = None
    if banner_path.exists():
        try:
            bres = yt.channelBanners().insert(
                media_body=MediaFileUpload(str(banner_path), mimetype="image/png")
            ).execute()
            banner_url = bres.get("url")
        except Exception as e:
            banner_err = str(e)[:180]

    # 2. Apply Description + SEO Keywords + Country + Banner via channels.update(part="brandingSettings")
    existing_bs = ch.get("brandingSettings") or {}
    ch_settings = dict(existing_bs.get("channel") or {})
    ch_settings["description"] = brand["description"][:1000]
    ch_settings["keywords"] = brand["keywords"]
    ch_settings["country"] = brand["country"]
    # Preserve existing title so we don't fail on Brand Account title validation
    if ch_title and not ch_settings.get("title"):
        ch_settings["title"] = ch_title

    new_bs: dict[str, Any] = {"channel": ch_settings}
    if banner_url:
        new_bs["image"] = {"bannerExternalUrl": banner_url}

    yt.channels().update(
        part="brandingSettings",
        body={"id": cid, "brandingSettings": new_bs},
    ).execute()

    return {
        "slot": slot_id,
        "ok": True,
        "channel_id": cid,
        "channel_title": ch_title,
        "banner_applied": bool(banner_url),
        "banner_err": banner_err,
        "description_len": len(ch_settings["description"]),
        "country": ch_settings["country"],
    }


def main() -> int:
    targets = sys.argv[1:] or ["all"]
    if "all" in targets:
        slot_list = list(SLOTS.keys())
    else:
        slot_list = [canonical_slot(t) for t in targets]

    # Avoid applying conflicting branding twice to the same YouTube channel ID!
    seen_cids: set[str] = set()
    out = []
    for sid in slot_list:
        cfg = SLOTS.get(sid)
        if not cfg:
            continue
        meta_p = cfg["meta_target"]
        if meta_p.exists():
            try:
                m = json.loads(meta_p.read_text(encoding="utf-8"))
                ycid = m.get("youtube_channel_id", "")
                if ycid and ycid in seen_cids:
                    res = {"slot": sid, "ok": False, "skipped": f"duplicate_channel_id_{ycid}"}
                    print(json.dumps(res, ensure_ascii=False), flush=True)
                    out.append(res)
                    continue
                if ycid:
                    seen_cids.add(ycid)
            except Exception:
                pass
        res = apply_branding_to_slot(sid)
        print(json.dumps(res, ensure_ascii=False), flush=True)
        out.append(res)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

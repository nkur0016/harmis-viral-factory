#!/usr/bin/env python3
"""Local 3-Videos/Day Per-Channel Wave Runner (`C:\\GAMES\\project harmis\\tools\\daily_3per_channel_runner.py`).

Bypasses GitHub Actions' private-repo monthly limit cleanly on local hardware (GTX 1650 + Three.js/Blender):
  - Checks how many videos each of the 5 active channels published in the last 20h (2 quota units/channel).
  - First drains any staged un-uploaded local renders (`publish_ready_batch`).
  - Produces & publishes ONLY missing slots up to 3 videos/day per channel (`1 Long-Form + 2 Shorts`).
  - Automatically sets `HARMIS_4K_UHD=0` when free physical RAM < 2.5 GB so 1080p renders stay OOM-safe.
"""
from __future__ import annotations

import argparse
import ctypes
import datetime as dt
import json
import os
from pathlib import Path
import sys
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv
load_dotenv(ROOT / ".env", override=False)


def _avail_ram_gb() -> float:
    if sys.platform != "win32":
        return 8.0
    try:
        class _MS(ctypes.Structure):
            _fields_ = [
                ("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
            ]
        ms = _MS()
        ms.dwLength = ctypes.sizeof(_MS)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(ms)):
            return round(ms.ullAvailPhys / (1024 ** 3), 2)
    except Exception:
        pass
    return 1.5


def count_recent_uploads(ch_id: str, hours: int = 20) -> tuple[int, bool, str]:
    """Return (recent_count, auth_ok, note) using minimal 2-unit YouTube API calls."""
    from harmis.network.auth import get_channel_service
    try:
        yt = get_channel_service(ch_id, interactive=False)
        ch_resp = yt.channels().list(part="contentDetails", mine=True).execute()
        items = ch_resp.get("items") or []
        if not items:
            return 0, False, "no_channel"
        up_pl = items[0]["contentDetails"]["relatedPlaylists"]["uploads"]
        pl_resp = yt.playlistItems().list(part="snippet", playlistId=up_pl, maxResults=8).execute()
        cutoff = dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=hours)
        cnt = 0
        for it in pl_resp.get("items", []):
            pub = (it.get("snippet") or {}).get("publishedAt", "")
            if pub and dt.datetime.fromisoformat(pub.replace("Z", "+00:00")) >= cutoff:
                cnt += 1
        return cnt, True, "ok"
    except Exception as exc:
        return 0, False, f"{type(exc).__name__}: {str(exc)[:140]}"


def main() -> int:
    parser = argparse.ArgumentParser(description="Enforce 3 videos/day across all active YouTube channels.")
    parser.add_argument("--target", default="all", help="Channel alias or 'all'")
    parser.add_argument("--daily-target", type=int, default=3)
    parser.add_argument("--privacy", default="public", choices=("public", "unlisted", "private"))
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--no-upload", action="store_true")
    parser.add_argument("--check-only", action="store_true", help="Inspect counts and staged batches without rendering.")
    args = parser.parse_args()

    ram_gb = _avail_ram_gb()
    if ram_gb < 2.5 and "HARMIS_4K_UHD" not in os.environ:
        os.environ["HARMIS_4K_UHD"] = "0"
    print(f"[daily3] Free RAM={ram_gb:.2f} GB | HARMIS_4K_UHD={os.environ.get('HARMIS_4K_UHD', '1')}", flush=True)

    from harmis.network.channels import resolve_targets, save_registry
    from harmis.network.orchestrator import publish_ready_batch, run_daily_wave

    save_registry()
    channels = resolve_targets(args.target)
    report: dict[str, Any] = {"checked_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(), "channels": {}}

    for ch in channels:
        alias = ch["alias"]
        ch_id = ch["id"]
        recent, auth_ok, note = count_recent_uploads(ch_id)
        entry: dict[str, Any] = {
            "brand": ch["name"],
            "recent_20h": recent,
            "target": args.daily_target,
            "auth_ok": auth_ok,
            "note": note,
            "actions": [],
        }
        print(f"[daily3:{alias}] {ch['name']} -> recent_20h={recent}/{args.daily_target} | auth_ok={auth_ok} ({note})", flush=True)

        if not args.check_only:
            if auth_ok and not args.no_upload:
                flushed = publish_ready_batch(alias, privacy=args.privacy, schedule_staggered=True, post_instagram=True)
                if flushed and flushed[0].get("uploaded"):
                    entry["actions"].append({"flushed_staged": len(flushed[0]["uploaded"])})
                    recent += len(flushed[0]["uploaded"])

            if recent < args.daily_target:
                missing = args.daily_target - recent
                shorts_needed = min(int(ch.get("shorts_per_day", 2)), missing)
                skip_long = missing <= int(ch.get("shorts_per_day", 2))
                res = run_daily_wave(
                    target=alias,
                    no_upload=(args.no_upload or not auth_ok),
                    privacy=args.privacy,
                    workers=args.workers,
                    shorts_override=shorts_needed,
                    skip_long=skip_long,
                    schedule_staggered=True,
                    post_instagram=True,
                )
                entry["actions"].append({"wave_result": res})
            else:
                entry["actions"].append("already_at_3_target")

        report["channels"][alias] = entry

    log_dir = ROOT / "output" / "network"
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / f"daily3_status_{dt.date.today().isoformat()}.json"
    log_file.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[daily3] Status saved -> {log_file}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Comprehensive A-to-Z Video, Audio, Metadata & Brand-Kit QA Analyzer across ALL 11 Channels."""
from __future__ import annotations

import datetime as dt
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

ROOT = Path(r"C:\GAMES\project harmis")
VAULT = Path(r"D:\Harmis-Autonomous-OS")
VAULT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(ROOT / "tools"))

from master_youtube_hub import IST, SLOTS, build_queue_for_slot, load_receipts  # noqa: E402


def probe_video(mp4: Path) -> dict[str, Any]:
    res: dict[str, Any] = {"ok": False, "issues": [], "size_mb": round(mp4.stat().st_size / (1024 * 1024), 2)}
    if mp4.stat().st_size < 200_000:
        res["issues"].append("file_too_small")
        return res
    try:
        p = subprocess.run(
            ["ffprobe", "-v", "error", "-print_format", "json", "-show_streams", "-show_format", str(mp4)],
            capture_output=True, text=True, timeout=20,
        )
        if p.returncode != 0:
            res["issues"].append("ffprobe_failed")
            return res
        info = json.loads(p.stdout)
        streams = info.get("streams") or []
        v = next((s for s in streams if s.get("codec_type") == "video"), None)
        a = next((s for s in streams if s.get("codec_type") == "audio"), None)
        dur = float((info.get("format") or {}).get("duration") or 0)
        res["duration_s"] = round(dur, 2)
        if not v:
            res["issues"].append("no_video_stream")
            return res
        w, h = int(v.get("width") or 0), int(v.get("height") or 0)
        res["resolution"] = f"{w}x{h}"
        res["vcodec"] = v.get("codec_name", "")
        if dur < 8.0:
            res["issues"].append(f"short_duration_{dur:.1f}s")
        if w < 720 or h < 720:
            res["issues"].append(f"low_res_{w}x{h}")
        if not a:
            res["issues"].append("no_audio_stream")
        else:
            res["acodec"] = a.get("codec_name", "")
            # Fast audio-only loudness check (-vn skips video decode -> 30x faster!)
            ap = subprocess.run(
                ["ffmpeg", "-v", "info", "-vn", "-t", "30", "-i", str(mp4), "-af", "volumedetect", "-f", "null", "NUL"],
                capture_output=True, text=True, timeout=20,
            )
            m_mean = re.search(r"mean_volume:\s*([-\d.]+)\s*dB", ap.stderr)
            m_max = re.search(r"max_volume:\s*([-\d.]+)\s*dB", ap.stderr)
            if m_mean:
                mv = float(m_mean.group(1))
                res["mean_db"] = mv
                if mv < -42.0:
                    res["issues"].append(f"nearly_silent_{mv}dB")
            if m_max:
                res["max_db"] = float(m_max.group(1))
        res["ok"] = len(res["issues"]) == 0
    except Exception as e:
        res["issues"].append(f"probe_exc:{str(e)[:60]}")
    return res


def run_qa() -> dict[str, Any]:
    receipts = load_receipts().get("uploads", {})
    report: dict[str, Any] = {
        "generated_at": dt.datetime.now(IST).isoformat(),
        "total_channels": len(SLOTS),
        "channels_with_videos": 0,
        "total_checked": 0,
        "total_passed": 0,
        "total_flagged": 0,
        "channels": {},
    }

    for sid, cfg in SLOTS.items():
        q = build_queue_for_slot(sid)
        bdir = cfg["brand_dir"]
        brand_ok = (
            (bdir / "avatar_800x800.png").exists() and (bdir / "banner_2560x1440.png").exists()
            if sid != "livecut"
            else bdir.exists()
        )
        # Analyze up to top 8 queued videos per channel (keeps total runtime fast & complete across all 11 channels)
        checked_items = []
        passed = 0
        flagged = 0
        for item in q[:8]:
            mp4 = Path(item["mp4"])
            pr = probe_video(mp4) if mp4.exists() else {"ok": False, "issues": ["missing_mp4"]}
            if not item.get("title"):
                pr["issues"].append("missing_title")
                pr["ok"] = False
            if pr["ok"]:
                passed += 1
            else:
                flagged += 1
            checked_items.append({
                "key": item["key"],
                "title": item["title"],
                "is_short": item.get("is_short", True),
                "uploaded": item["key"] in receipts,
                **pr,
            })

        if len(q) > 0:
            report["channels_with_videos"] += 1
        report["total_checked"] += len(checked_items)
        report["total_passed"] += passed
        report["total_flagged"] += flagged
        report["channels"][sid] = {
            "label": cfg["label"],
            "region": cfg["region"],
            "brand_kit_ready": brand_ok,
            "connected": cfg["token_targets"][0].exists() and cfg["token_targets"][0].stat().st_size > 40,
            "total_queued": len(q),
            "checked": len(checked_items),
            "passed": passed,
            "flagged": flagged,
            "items": checked_items,
        }
        print(f"[QA] {sid:7s} | queued={len(q):2d} | checked={len(checked_items)} | PASS={passed} | FLAG={flagged} | brand={brand_ok}", flush=True)

    (VAULT / "ALL_11CH_QA_REPORT.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    md = [
        f"# All 11 Channels — A-to-Z Video, Audio & Brand QA Report\n",
        f"Generated: `{report['generated_at']}` | Channels Ready: **{report['channels_with_videos']}/{report['total_channels']}** | Audited Videos: **{report['total_passed']}/{report['total_checked']} PASS** (`{report['total_flagged']}` flagged)\n",
        "| Slot | Channel | Region | Brand Kit | Queued Videos | QA Checked | QA Pass | YouTube Auth |",
        "| :--- | :--- | :---: | :---: | ---: | ---: | ---: | :---: |",
    ]
    for sid, c in report["channels"].items():
        md.append(
            f"| `{sid}` | {c['label']} | {c['region']} | {'✅' if c['brand_kit_ready'] else '⚠️'} | "
            f"**{c['total_queued']}** | {c['checked']} | **{c['passed']}** | {'✅ LIVE' if c['connected'] else '1-Click Ready'} |"
        )
    (VAULT / "ALL_11CH_QA_REPORT.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    r = run_qa()
    print(f"\nDONE QA: {r['channels_with_videos']}/{r['total_channels']} channels ready, {r['total_passed']}/{r['total_checked']} PASS, {r['total_flagged']} flagged.")

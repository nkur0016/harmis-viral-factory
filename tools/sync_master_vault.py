#!/usr/bin/env python3
"""Scan ALL 6+ projects and build a unified zero-duplication Master Video Index in D:\\Harmis-Autonomous-OS."""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path
from typing import Any

VAULT = Path(r"D:\Harmis-Autonomous-OS")
VAULT.mkdir(parents=True, exist_ok=True)


def scan_all() -> dict[str, Any]:
    groups: dict[str, list[dict[str, Any]]] = {
        "opus_director_5day_flagship": [],
        "stream_clip_factory_livecut": [],
        "viral_ai_factory": [],
        "paint_history_longform": [],
        "network_10ch_multi_region": [],
        "harmis_core_editorial": [],
    }

    # 1. OpusDirector 5-Day Pack
    opus_root = Path(r"C:\Users\kurve\.gemini\antigravity\brain\0eb9c71c-1c87-40b7-99ea-eed722d37974\scratch")
    for name in ["opus_website_reel", "opus_voicestudio_reel", "opus_notebooklm_reel", "opus_agent_reel", "opus_student_reel"]:
        d = opus_root / name
        mp4 = d / "video.mp4"
        if mp4.exists() and mp4.stat().st_size > 100_000:
            meta = json.loads((d / "script.json").read_text(encoding="utf-8")) if (d / "script.json").exists() else {}
            groups["opus_director_5day_flagship"].append({
                "id": name,
                "channel_target": "@neuralvortex_ai (YT Shorts + IG Trial Reel)",
                "keyword": meta.get("keyword", ""),
                "title": meta.get("yt_title", name),
                "mp4": str(mp4),
                "size_mb": round(mp4.stat().st_size / (1024 * 1024), 2),
                "ig_trial_first": True,
            })

    # 2. Stream Clip Factory
    scf = Path(r"D:\stream-clip-factory\UPLOAD_READY")
    if scf.exists():
        for d in sorted(scf.iterdir()):
            mp4 = d / "short.mp4"
            if d.is_dir() and mp4.exists() and mp4.stat().st_size > 100_000:
                meta = json.loads((d / "meta.json").read_text(encoding="utf-8")) if (d / "meta.json").exists() else {}
                groups["stream_clip_factory_livecut"].append({
                    "id": d.name,
                    "channel_target": "@LiveCutVerdict (YT Shorts)",
                    "title": meta.get("youtube_title", d.name),
                    "mp4": str(mp4),
                    "size_mb": round(mp4.stat().st_size / (1024 * 1024), 2),
                })

    # 3. Viral AI Factory
    vaf = Path(r"D:\viral-ai-factory\UPLOAD_READY")
    if vaf.exists():
        for mp4 in sorted(vaf.glob("*.mp4")):
            if mp4.stat().st_size > 100_000:
                groups["viral_ai_factory"].append({
                    "id": mp4.stem,
                    "channel_target": "@neuralvortex_ai (YT Shorts + IG Trial Reel)",
                    "title": mp4.stem.replace("_", " "),
                    "mp4": str(mp4),
                    "size_mb": round(mp4.stat().st_size / (1024 * 1024), 2),
                    "ig_trial_first": True,
                })

    # 4. Paint History Long-Form
    ph = Path(r"C:\GAMES\project harmis\output\paint_history")
    if ph.exists():
        for d in sorted(ph.iterdir()):
            mp4 = d / "video.mp4"
            if d.is_dir() and mp4.exists() and mp4.stat().st_size > 100_000:
                meta = json.loads((d / "meta.json").read_text(encoding="utf-8")) if (d / "meta.json").exists() else {}
                groups["paint_history_longform"].append({
                    "id": d.name,
                    "channel_target": "us1 / Ancient Human Lab (YT Long-Form)",
                    "title": meta.get("yt_title", d.name),
                    "mp4": str(mp4),
                    "size_mb": round(mp4.stat().st_size / (1024 * 1024), 2),
                })

    # 5. 10-Channel Network
    net = Path(r"C:\GAMES\project harmis\output\network")
    if net.exists():
        for mp4 in sorted(net.rglob("video.mp4")):
            if "chunks" in str(mp4) or "chapter_" in str(mp4):
                continue
            if mp4.stat().st_size > 100_000:
                rel = mp4.relative_to(net)
                ch = rel.parts[0]
                meta_p = mp4.parent / "meta.json"
                meta = json.loads(meta_p.read_text(encoding="utf-8")) if meta_p.exists() else {}
                groups["network_10ch_multi_region"].append({
                    "id": mp4.parent.name,
                    "channel_target": ch,
                    "title": meta.get("title", mp4.parent.name),
                    "mp4": str(mp4),
                    "size_mb": round(mp4.stat().st_size / (1024 * 1024), 2),
                    "ig_trial_first": ch.startswith("in"),
                })

    # 6. Project Harmis Core
    ho = Path(r"C:\GAMES\project harmis\output")
    if ho.exists():
        for d in sorted(ho.iterdir()):
            if not d.is_dir() or d.name in ("network", "paint_history", "test_render"):
                continue
            for cand in ("video.mp4", "longform.mp4"):
                mp4 = d / cand
                if mp4.exists() and mp4.stat().st_size > 100_000:
                    groups["harmis_core_editorial"].append({
                        "id": f"{d.name}/{cand}",
                        "channel_target": "@neuralvortex_ai",
                        "title": d.name,
                        "mp4": str(mp4),
                        "size_mb": round(mp4.stat().st_size / (1024 * 1024), 2),
                        "ig_trial_first": cand == "video.mp4",
                    })

    total = sum(len(v) for v in groups.values())
    payload = {
        "generated_at": dt.datetime.now(dt.timezone(dt.timedelta(hours=5, minutes=30))).isoformat(),
        "total_ready_videos": total,
        "counts": {k: len(v) for k, v in groups.items()},
        "groups": groups,
    }
    (VAULT / "MASTER_VIDEO_INDEX.json").write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    md = [
        f"# Harmis Autonomous OS — Master Video Inventory ({total} Ready Videos)\n",
        f"Updated: `{payload['generated_at']}` | Total cost: `₹0` | IG Policy: **Trial Reels First (`>1k views` graduation)**\n",
        "## Summary by Pipeline",
        "| Pipeline | Ready MP4s | Target |",
        "| :--- | ---: | :--- |",
    ]
    for k, v in groups.items():
        tgt = v[0]["channel_target"] if v else "-"
        md.append(f"| `{k}` | **{len(v)}** | {tgt} |")
    md.append("\n## Auto-Publish Services")
    md.append("- Master Dual-Stack Hub + Auto-Watcher: `http://localhost:8765/` (`C:\\GAMES\\project harmis\\tools\\master_youtube_hub.py`)")
    md.append("- Local Self-Hosted n8n: `http://localhost:5678/` (`C:\\GAMES\\project harmis\\tools\\n8n22.ps1`)")
    md.append("- Zero-GCP Unified API Publisher (Zernio / Upload-Post): `C:\\GAMES\\project harmis\\tools\\zernio_uploadpost_publisher.py`")
    (VAULT / "MASTER_AUTOPUBLISH_MANIFEST.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    return payload


if __name__ == "__main__":
    res = scan_all()
    print(json.dumps({"total_ready_videos": res["total_ready_videos"], "counts": res["counts"]}, indent=2))

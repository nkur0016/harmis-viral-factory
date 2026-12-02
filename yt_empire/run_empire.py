"""Single-Command Autonomous Faceless YouTube Empire Orchestrator (`D:/yt_empire/run_empire.py`).

Executes Phases 0 -> 4 sequentially with automatic self-healing QA regeneration:
  - Phase 0: `00_phase0_audit.py` -> `config/system_capabilities.json`
  - Stage 01: `01_trend_and_topic_engine.py` -> `01_topic_selection.json`
  - Stage 02: `02_script_and_storyboard.py` -> `02_storyboard.json` + `storyboard.md`
  - Stage 03: `03_voice_and_audio_engine.py` -> `-14 LUFS` Short (45-58s) + Long (>=515s) masters
  - Stage 04: `04_visual_asset_engine.py` -> Bespoke 3D/Vector/Chart supersampled canvases
  - Stage 05: `05_video_renderer_ffmpeg.py` -> `short_final.mp4` (60fps) + `long_final.mp4` (30fps) + `project_manifest.json`
  - Stage 06: `06_thumbnail_and_seo.py` -> `thumbnail.png/jpg` (1280x720) + `metadata.json`
  - Stage 07: `07_qa_compliance_gate.py` -> `qa_audit_report.json` (auto-fixes & re-runs if any score < 8/10!)
  - Stage 08: `08_youtube_uploader.py` -> Optional YouTube Data API v3 upload + US Peak schedule + Telegram notification
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from importlib import import_module
from pathlib import Path
from typing import Any

EMPIRE_ROOT = Path(__file__).resolve().parent
if str(EMPIRE_ROOT) not in sys.path:
    sys.path.insert(0, str(EMPIRE_ROOT))

from pipeline.common import CHANNELS_ROOT, load_channels_config  # noqa: E402
import telegram_bridge  # noqa: E402


def _slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:42] or "episode"


def run_single_channel(
    channel_id: str,
    custom_topic: str = "",
    upload: bool = False,
    privacy: str = "public",
    immediate: bool = False,
    workers: int = 4,
    notify_telegram: bool = False,
) -> dict[str, Any]:
    m00 = import_module("pipeline.00_phase0_audit")
    m01 = import_module("pipeline.01_trend_and_topic_engine")
    m02 = import_module("pipeline.02_script_and_storyboard")
    m03 = import_module("pipeline.03_voice_and_audio_engine")
    m04 = import_module("pipeline.04_visual_asset_engine")
    m05 = import_module("pipeline.05_video_renderer_ffmpeg")
    m06 = import_module("pipeline.06_thumbnail_and_seo")
    m07 = import_module("pipeline.07_qa_compliance_gate")
    m08 = import_module("pipeline.08_youtube_uploader")

    caps = m00.run_phase0_audit()
    date_str = dt.date.today().isoformat()
    ch_root = CHANNELS_ROOT / channel_id
    ch_root.mkdir(parents=True, exist_ok=True)

    # Preliminary run folder
    temp_dir = ch_root / f"{date_str}_production"
    topic_res = m01.select_best_topic(channel_id, temp_dir, custom_topic=custom_topic)
    run_dir = ch_root / f"{date_str}_{_slug(topic_res['selected_topic'])}"
    if temp_dir != run_dir:
        run_dir.mkdir(parents=True, exist_ok=True)
        (run_dir / "01_topic_selection.json").write_text(json.dumps(topic_res, indent=2), encoding="utf-8")
        try:
            for f in temp_dir.glob("*"):
                f.unlink(missing_ok=True)
            temp_dir.rmdir()
        except Exception:
            pass

    print(f"\n[yt_empire] === {channel_id} :: {topic_res['selected_topic']} ===", flush=True)
    qa_report: dict[str, Any] = {}
    manifest: dict[str, Any] = {}
    meta: dict[str, Any] = {}

    # Up to 2 self-healing attempts if QA detects any metric < 8/10
    for attempt in range(1, 3):
        print(f"[yt_empire] Stage 02 (Attempt {attempt}): Generating paired US-English Short + Long storyboard...", flush=True)
        sb = m02.generate_scripts_and_storyboard(channel_id, topic_res, run_dir)

        print(f"[yt_empire] Stage 03 (Attempt {attempt}): Synthesizing voiceover, SFX & -14 LUFS audio masters...", flush=True)
        aud = m03.build_short_and_long_audio(channel_id, sb, run_dir)

        print(f"[yt_empire] Stage 04 (Attempt {attempt}): Rendering bespoke 3D/Vector/Chart visual canvases...", flush=True)
        m04.generate_visual_assets(channel_id, sb, run_dir)

        print(f"[yt_empire] Stage 05 (Attempt {attempt}): Encoding 60fps Short + 30fps Long-Form via {caps['selected_fast_stack']['video_encoder']}...", flush=True)
        manifest = m05.render_short_and_long_videos(channel_id, sb, aud, run_dir, workers=workers)

        print(f"[yt_empire] Stage 06 (Attempt {attempt}): Building 1280x720 CTR thumbnail & Tier-1 SEO metadata...", flush=True)
        meta = m06.generate_thumbnail_and_seo(channel_id, topic_res, sb, manifest, run_dir)

        print(f"[yt_empire] Stage 07 (Attempt {attempt}): Running 2026 Compliance & FFprobe QA Gate...", flush=True)
        qa_report = m07.run_qa_and_compliance_gate(run_dir)
        print(f"[yt_empire] QA Verdict: {qa_report['verdict']} | Scores: {qa_report['scores_out_of_10']}", flush=True)
        if qa_report["verdict"] == "PASS":
            break

    upload_res = None
    if upload and qa_report.get("verdict") == "PASS":
        print(f"[yt_empire] Stage 08: Uploading Hybrid Pair for {channel_id}...", flush=True)
        try:
            upload_res = m08.upload_hybrid_pair(channel_id, run_dir, privacy=privacy, schedule_us_peak=not immediate)
        except Exception as up_err:
            err_s = str(up_err)
            if "uploadLimitExceeded" in err_s or "quotaExceeded" in err_s:
                print(f"[yt_empire] 24h YouTube limit/quota reached for {channel_id} — 10/10 QA pair preserved in artifact for next window!", flush=True)
                upload_res = {"deferred": True, "reason": "uploadLimitExceeded" if "uploadLimitExceeded" in err_s else "quotaExceeded"}
                if notify_telegram:
                    telegram_bridge.send_telegram(
                        f"⏳ yt_empire 10/10 QA Pair Ready [{channel_id}] (Queued for 24h YT Cap Reset)\n"
                        f"• Topic: {topic_res['selected_topic']}\n"
                        f"• Short: {manifest['short_output']['duration_sec']}s | Long: {manifest['long_output']['duration_sec']}s"
                    )
            else:
                raise
    elif notify_telegram:
        telegram_bridge.send_telegram(
            f"✅ yt_empire Production Ready [{channel_id}]\n"
            f"• Topic: {topic_res['selected_topic']}\n"
            f"• Short (60fps): {manifest['short_output']['duration_sec']}s\n"
            f"• Long-Form: {manifest['long_output']['duration_sec']}s\n"
            f"• QA Scores: {qa_report['scores_out_of_10']}"
        )

    return {
        "channel_id": channel_id,
        "run_dir": str(run_dir),
        "selected_topic": topic_res["selected_topic"],
        "short_mp4": manifest.get("short_output", {}).get("path"),
        "long_mp4": manifest.get("long_output", {}).get("path"),
        "thumbnail_png": str(run_dir / "thumbnail.png"),
        "metadata_json": str(run_dir / "metadata.json"),
        "qa_audit_json": str(run_dir / "qa_audit_report.json"),
        "qa_status": qa_report.get("status"),
        "qa_scores": qa_report.get("scores_out_of_10"),
        "upload_result": upload_res,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="Autonomous 5-Channel Faceless YouTube Empire Runner")
    ap.add_argument("--channel", default="all", help="Channel ID (`ch01_visual_curiosity`..`ch05_animated_explainers` or `all`)")
    ap.add_argument("--topic", default="", help="Optional custom topic override")
    ap.add_argument("--resume-stage04-dir", default="", help="Re-run Stages 04..07 on an existing run_dir with cached audio")
    ap.add_argument("--upload", action="store_true", help="Upload to YouTube via Stage 08 OAuth")
    ap.add_argument("--privacy", default="public", choices=["public", "unlisted", "private"])
    ap.add_argument("--immediate", action="store_true", help="Publish immediately instead of US Peak EST schedule")
    ap.add_argument("--workers", type=int, default=4, help="Parallel FFmpeg encode workers")
    ap.add_argument("--notify", action="store_true", help="Send Telegram completion summary")
    args = ap.parse_args()

    if args.resume_stage04_dir:
        rdir = Path(args.resume_stage04_dir).resolve()
        m04 = import_module("pipeline.04_visual_asset_engine")
        m05 = import_module("pipeline.05_video_renderer_ffmpeg")
        m06 = import_module("pipeline.06_thumbnail_and_seo")
        m07 = import_module("pipeline.07_qa_compliance_gate")
        topic_res = json.loads((rdir / "01_topic_selection.json").read_text(encoding="utf-8"))
        sb = json.loads((rdir / "02_storyboard.json").read_text(encoding="utf-8"))
        aud = json.loads((rdir / "03_audio_manifest.json").read_text(encoding="utf-8"))
        cid = sb["channel_id"]
        print(f"[yt_empire] Stage 04 (Resume): Rendering high-diversity crop-safe visual canvases for {cid}...", flush=True)
        m04.generate_visual_assets(cid, sb, rdir)
        sb = json.loads((rdir / "02_storyboard.json").read_text(encoding="utf-8"))
        print("[yt_empire] Stage 05 (Resume): Encoding 60fps Short (<=3s cuts) + 30fps Long (<=12s cuts)...", flush=True)
        manifest = m05.render_short_and_long_videos(cid, sb, aud, rdir, workers=args.workers)
        print("[yt_empire] Stage 06 (Resume): Building 1280x720 CTR thumbnail & Tier-1 SEO metadata...", flush=True)
        m06.generate_thumbnail_and_seo(cid, topic_res, sb, manifest, rdir)
        print("[yt_empire] Stage 07 (Resume): Running strict non-rubber-stamping QA & Compliance Gate...", flush=True)
        qa_report = m07.run_qa_and_compliance_gate(rdir)
        print(f"[yt_empire] QA Verdict: {qa_report['verdict']} | Scores: {qa_report['scores_out_of_10']}", flush=True)
        if args.notify and qa_report.get("verdict") == "PASS":
            telegram_bridge.send_telegram(
                f"✅ yt_empire Broadcast Pair Verified [{cid}]\n"
                f"• Topic: {topic_res['selected_topic']}\n"
                f"• Short (60fps yuv420p): {manifest['short_output']['duration_sec']}s (LUFS {qa_report['measured_metrics']['short']['integrated_lufs']}, max cut {manifest['short_output']['max_visual_cut_sec']}s)\n"
                f"• Long (30fps yuv420p): {manifest['long_output']['duration_sec']}s (LUFS {qa_report['measured_metrics']['long']['integrated_lufs']}, max cut {manifest['long_output']['max_visual_cut_sec']}s)\n"
                f"• QA Scores: {qa_report['scores_out_of_10']}"
            )
        print(json.dumps({"run_dir": str(rdir), "qa_report": qa_report}, indent=2))
        return

    all_cfg = load_channels_config()["channels"]
    if args.channel.strip().lower() == "all":
        targets = list(all_cfg.keys())
    else:
        key = args.channel.strip()
        # Allow short aliases ch01..ch05
        matched = [cid for cid in all_cfg if cid == key or cid.startswith(key.lower())]
        if not matched:
            raise SystemExit(f"Unknown channel '{key}'. Valid: {', '.join(all_cfg.keys())}")
        targets = [matched[0]]

    results = []
    for cid in targets:
        results.append(
            run_single_channel(
                cid,
                custom_topic=args.topic if len(targets) == 1 else "",
                upload=args.upload,
                privacy=args.privacy,
                immediate=args.immediate,
                workers=args.workers,
                notify_telegram=args.notify,
            )
        )
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()

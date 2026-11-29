"""CLI Entry Point for the 10-Channel Multi-Region Viral Media Network (50 Videos/Day).

Examples:
  python -m harmis.network setup-brands
  python -m harmis.network status
  python -m harmis.network auth all                     # Connect all 10 YouTube accounts via Chrome OAuth
  python -m harmis.network auth us                      # Connect 5 US accounts only
  python -m harmis.network auth in1                     # Connect single account (us1..us5, in1..in5)
  python -m harmis.network auth-ig in1                  # Connect Instagram Creator Graph token for in1
  python -m harmis.network sync-gh                      # Push linked tokens to GitHub Encrypted Secrets
  python -m harmis.network daily all                    # Full 50-video daily wave (5 US Hybrid + 5 IN Auto-DM)
  python -m harmis.network daily in1 --shorts-count 1 --preview --no-upload
  python -m harmis.network short us5 --preview          # Render 1 standalone multi-skill 9:16 Short
  python -m harmis.network run us1 --minutes 10         # Render 16:9 US flagship documentary
  python -m harmis.network qa <output_dir>              # Run automated Anti-Slop QA audit
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from .auth import sync_github_secrets, upload_episode
from .orchestrator import (
    auth_ig_target,
    auth_target,
    print_status,
    publish_ready_batch,
    run_channels,
    run_daily_wave,
)


def main() -> None:
    ap = argparse.ArgumentParser(description="10-Channel Multi-Region Viral Media Network (50 Videos/Day)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("setup-brands", help="Generate avatars, banners, setup guides & 150 topics for all 10 channels")
    p_st = sub.add_parser("status", help="Show YouTube OAuth & Instagram Graph connection status for all 10 channels")
    p_st.add_argument("--notify", action="store_true", help="Also push network status summary to Telegram mobile")

    p_auth = sub.add_parser("auth", help="Connect YouTube channels via official Google OAuth (select account + Allow)")
    p_auth.add_argument("target", help="Channel ID, alias (us1..us5, in1..in5), region (us, in), or all")
    p_auth.add_argument("--force", action="store_true", help="Re-authorize and switch linked Brand Channel")

    p_ig = sub.add_parser("auth-ig", help="Connect Instagram Professional/Creator account via official Graph API token")
    p_ig.add_argument("target", help="Channel ID, alias (us1..in5), region (us, in), or all")
    p_ig.add_argument("--user-id", default=None, help="Optional numeric IG_USER_ID (single channel only)")
    p_ig.add_argument("--token", default=None, help="Optional long-lived IG_ACCESS_TOKEN (single channel only)")

    p_gh = sub.add_parser("sync-gh", help="Push linked YT/IG tokens into GitHub Actions Encrypted Secrets via gh CLI")
    p_gh.add_argument("--repo", default=None, help="Optional owner/repo (defaults to current git repo)")

    p_daily = sub.add_parser("daily", help="Run daily 5-video regional wave (US: 1 Long + 4 Shorts, IN: 5 Shorts + IG Trial + PDF)")
    p_daily.add_argument("target", nargs="?", default="all", help="all, us, in, or channel alias (us1..in5)")
    p_daily.add_argument("--preview", action="store_true", help="Fast short preview render")
    p_daily.add_argument("--no-upload", action="store_true", help="Render & QA locally without uploading")
    p_daily.add_argument("--privacy", default="public", choices=["public", "unlisted", "private"])
    p_daily.add_argument("--workers", type=int, default=4, help="Parallel render workers (default: 4)")
    p_daily.add_argument("--shorts-count", type=int, default=None, help="Override shorts count per channel")
    p_daily.add_argument("--skip-long", action="store_true", help="Skip 16:9 long-form on US channels")
    p_daily.add_argument("--immediate", action="store_true", help="Upload immediately instead of staggered regional slots")
    p_daily.add_argument("--no-instagram", action="store_true", help="Skip Instagram Trial Reel publishing")

    p_short = sub.add_parser("short", help="Render a single standalone multi-skill 9:16 Short/Reel + PDF + QA")
    p_short.add_argument("channel", help="Channel ID or alias (us1..in5)")
    p_short.add_argument("--topic", default=None, help="Optional custom topic override")
    p_short.add_argument("--slot-index", type=int, default=0, help="Hook rotation slot index (0-4)")
    p_short.add_argument("--preview", action="store_true", help="Fast 4-beat preview (~18s)")
    p_short.add_argument("--workers", type=int, default=4, help="Parallel Playwright workers")
    p_short.add_argument("--upload", action="store_true", help="Upload immediately to YouTube if channel OAuth token exists")
    p_short.add_argument("--privacy", default="public", choices=["public", "unlisted", "private"])
    p_short.add_argument("--notify", action="store_true", help="Send Telegram notification & QA sheet preview to mobile")

    p_run = sub.add_parser("run", help="Produce (and optionally upload) a 16:9 interactive documentary episode")
    p_run.add_argument("target", help="Channel ID, alias (us1..us5), region, or all")
    p_run.add_argument("--minutes", type=float, default=10.0, help="Target runtime in minutes (default: 10)")
    p_run.add_argument("--preview", action="store_true", help="Fast 1-chapter (~75s) visual preview build")
    p_run.add_argument("--topic", default=None, help="Optional custom topic override")
    p_run.add_argument("--no-upload", action="store_true", help="Render locally without uploading")
    p_run.add_argument("--privacy", default="public", choices=["public", "unlisted", "private"])
    p_run.add_argument("--workers", type=int, default=4, help="Parallel Skia render workers (default: 4)")
    p_run.add_argument("--burn-captions", action="store_true", help="Burn stylized captions into video frames")

    p_up = sub.add_parser("upload", help="Upload an already-rendered episode/short folder to a specific channel")
    p_up.add_argument("channel", help="Channel ID or alias (us1..in5)")
    p_up.add_argument("episode_dir", help="Path containing video.mp4 and meta.json")
    p_up.add_argument("--privacy", default="public", choices=["public", "unlisted", "private"])
    p_up.add_argument("--interactive", action="store_true", help="Trigger OAuth browser login if channel not linked yet")

    p_qa = sub.add_parser("qa", help="Run automated Anti-Slop QA gate on a rendered video folder")
    p_qa.add_argument("work_dir", help="Path containing video.mp4")

    p_pub = sub.add_parser("publish-ready", help="Upload & schedule all pre-rendered QA-passed videos for target channels")
    p_pub.add_argument("target", nargs="?", default="all", help="all, us, in, or comma-separated aliases (e.g. in1,us5,us1)")
    p_pub.add_argument("--date", default=None, help="Optional YYYY-MM-DD date tag (default: today)")
    p_pub.add_argument("--privacy", default="public", choices=["public", "unlisted", "private"])
    p_pub.add_argument("--immediate", action="store_true", help="Publish immediately instead of regional peak slots")
    p_pub.add_argument("--no-instagram", action="store_true", help="Skip Instagram Trial Reel publishing")

    args = ap.parse_args()
    if args.cmd == "setup-brands":
        from .brand_kit import build_all_brand_kits
        build_all_brand_kits()
        print_status()
    elif args.cmd == "status":
        print_status()
        if getattr(args, "notify", False):
            from .. import store as _store
            from .auth import network_status
            rows = network_status()
            linked = [f"{r['alias']}({r['brand']})" for r in rows if r["connected"]]
            pending = [r["alias"] for r in rows if not r["connected"]]
            _store.telegram(
                f"📊 Harmis 24/7 Cloud Network Status\n"
                f"• YouTube Linked ({len(linked)}/10): {', '.join(linked) if linked else 'Pending 1-Click Allow'}\n"
                f"• Pending Slots: {', '.join(pending) if pending else 'None'}"
            )
    elif args.cmd == "auth":
        auth_target(args.target, force=args.force)
    elif args.cmd == "auth-ig":
        auth_ig_target(args.target, ig_user_id=args.user_id, access_token=args.token)
    elif args.cmd == "sync-gh":
        sync_github_secrets(repo=args.repo)
    elif args.cmd == "daily":
        report = run_daily_wave(
            target=args.target,
            preview=args.preview,
            no_upload=args.no_upload,
            privacy=args.privacy,
            workers=args.workers,
            shorts_override=args.shorts_count,
            skip_long=args.skip_long,
            schedule_staggered=not args.immediate,
            post_instagram=not args.no_instagram,
        )
        print(json.dumps(report, indent=2, ensure_ascii=False))
    elif args.cmd == "short":
        from .shorts_producer import produce_short
        out = produce_short(
            args.channel,
            topic=args.topic,
            slot_index=args.slot_index,
            workers=args.workers,
            preview_max_sec=18.0 if args.preview else None,
        )
        print("SHORT_READY:", out)
        qa_f = Path(out) / "qa_report.json"
        qa_ok = json.loads(qa_f.read_text(encoding="utf-8")).get("passed", True) if qa_f.exists() else True
        rec = None
        if args.upload and qa_ok:
            try:
                rec = upload_episode(args.channel, Path(out), privacy=args.privacy, interactive=False)
                print("SHORT_UPLOADED:", json.dumps(rec, indent=2, ensure_ascii=False))
            except Exception as exc:
                print("SHORT_UPLOAD_SKIPPED:", exc)
        if args.notify:
            from .. import store as _store

            meta_f = Path(out) / "meta.json"
            meta = json.loads(meta_f.read_text(encoding="utf-8")) if meta_f.exists() else {}
            qa_img = Path(out) / "qa_sheet.jpg"
            caption = (
                f"🎬 Custom Short Ready [{args.channel.upper()}]\n"
                f"Title: {meta.get('title', args.topic or Path(out).name)[:95]}\n"
                f"QA Passed: {qa_ok}"
                + (f"\nYouTube: {rec['url']} ({rec.get('actual_privacy', args.privacy)})" if rec else "\nUpload: pending/skipped")
            )
            _store.telegram(caption, file=qa_img if qa_img.exists() else None)
    elif args.cmd == "run":
        mins = 1.2 if args.preview else args.minutes
        run_channels(
            args.target,
            minutes=mins,
            topic=args.topic,
            no_upload=args.no_upload,
            privacy=args.privacy,
            workers=args.workers,
            burn_captions=args.burn_captions,
        )
    elif args.cmd == "upload":
        upload_episode(args.channel, Path(args.episode_dir), privacy=args.privacy, interactive=args.interactive)
    elif args.cmd == "qa":
        from .shorts_producer import run_video_qa
        rep = run_video_qa(Path(args.work_dir))
        print(json.dumps(rep, indent=2))
    elif args.cmd == "publish-ready":
        rep = publish_ready_batch(
            target=args.target,
            date_tag=args.date,
            privacy=args.privacy,
            schedule_staggered=not args.immediate,
            post_instagram=not args.no_instagram,
        )
        print(json.dumps(rep, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

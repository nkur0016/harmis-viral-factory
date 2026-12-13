"""5-Channel Flagship Viral Network Orchestrator (3 Videos/Channel/Day = 15 Videos/Day: 1 Long + 2 Shorts).

Daily Wave Strategy (3/Day/Channel):
- Every active channel publishes 1 Flagship 16:9 3D Cinema Documentary + 2 Distinct Staggered 9:16 3D Shorts
- Shorts automatically cross-link the day's Flagship Long-Form URL in description + pinned comment!
- Quota-safe failover: when YouTube Data API hits quotaExceeded/uploadLimitExceeded, automatically tries
  Zernio/Upload-Post/Chrome CDP Studio overflow and leaves local `video.mp4` staged for 14:00 IST reset drain.
"""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

from .auth import (
    authorize_channel,
    authorize_instagram,
    compute_slot_publish_utc,
    network_status,
    publish_channel_reel,
    sync_github_secrets,
    upload_episode,
)
from .channels import (
    get_channel,
    mark_topic_done,
    next_batch_topics,
    output_root_for,
    resolve_targets,
    shorts_output_root_for,
)


def _quota_overflow_publish(ch: dict, work_dir: Path, privacy: str, exc: Exception) -> dict | None:
    """When YouTube API hits quotaExceeded/uploadLimitExceeded, try 0-quota CDP Studio or Zernio/UploadPost."""
    err_l = str(exc or "").lower()
    if not any(k in err_l for k in ("quotaexceeded", "uploadlimitexceeded", "dailylimitexceeded", "exceeded")):
        return None
    try:
        from ..config import ROOT
        from ..hybrid_publisher import find_chrome_cdp_endpoint, upload_via_chrome_cdp_studio
        if find_chrome_cdp_endpoint():
            meta_f = work_dir / "meta.json"
            meta = json.loads(meta_f.read_text(encoding="utf-8")) if meta_f.exists() else {}
            conn_f = ROOT / "channels" / ch["id"] / "connected_channel.json"
            yt_cid = None
            if conn_f.exists():
                try:
                    yt_cid = json.loads(conn_f.read_text(encoding="utf-8")).get("youtube_channel_id")
                except Exception:
                    pass
            res = upload_via_chrome_cdp_studio(
                mp4_path=work_dir / "video.mp4",
                title=str(meta.get("title") or work_dir.name)[:100],
                description=str(meta.get("description") or ""),
                visibility=privacy.upper(),
                channel_id=yt_cid,
            )
            (work_dir / "upload_receipt.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
            print(f"[overflow:{ch['alias']}] Published via 0-quota Chrome CDP Studio: {res.get('url')}", flush=True)
            return res
    except Exception as ov_exc:
        print(f"[overflow:{ch['alias']}] 0-quota overflow skipped ({str(ov_exc)[:110]})", flush=True)
    return None


def print_status(notify: bool = False) -> None:
    rows = network_status()
    n_total = len(rows)
    daily_target = sum(int(c.get("long_per_day", 1)) + int(c.get("shorts_per_day", 2)) for c in resolve_targets("all"))
    print(f"\n=== {n_total}-CHANNEL FLAGSHIP NETWORK STATUS (3 VIDEOS/DAY: 1 LONG + 2 SHORTS = {daily_target}/DAY) ===")
    print(f"{'SLOT':<5} {'REG':<4} {'ALIAS':<6} {'BRAND':<20} {'DAILY':<7} {'YT OAUTH':<9} {'IG GRAPH':<9} {'LINKED CHANNEL / IG'}")
    print("-" * 116)
    yt_linked = 0
    ig_linked = 0
    for r in rows:
        yt_st = "LINKED" if r["connected"] else "PENDING"
        ig_st = "LINKED" if r["ig_connected"] else "PENDING"
        if r["connected"]:
            yt_linked += 1
        if r["ig_connected"]:
            ig_linked += 1
        linked_info = []
        if r["connected"]:
            linked_info.append(f"YT:{r['youtube_title']}")
        if r["ig_connected"]:
            linked_info.append(f"IG:{r['ig_username']}")
        info_str = " | ".join(linked_info) if linked_info else f"Run: python -m harmis.network auth {r['alias']}"
        print(
            f"{r['slot']:<5} {r['region']:<4} {r['alias']:<6} {r['brand']:<20} "
            f"{r['format']:<7} {yt_st:<9} {ig_st:<9} {info_str}"
        )
    print("-" * 116)
    print(f"Summary: YouTube {yt_linked}/{n_total} linked | Instagram {ig_linked}/{n_total} linked | Daily Target: {daily_target} best videos/day (1 Long + 1 Short per channel)\n")
    if notify:
        from .. import store
        linked = [f"{r['alias']}({r['youtube_title'].strip() or r['brand']})" for r in rows if r["connected"]]
        pending = [r["alias"] for r in rows if not r["connected"]]
        msg = (
            f"📊 Harmis 5-Channel Network Status (2 Best Videos/Day)\n"
            f"YouTube Linked ({len(linked)}/{n_total}): {', '.join(linked) if linked else 'none'}\n"
            f"Pending OAuth: {', '.join(pending) if pending else 'none'}"
        )
        store.telegram(msg)


def auth_target(target: str, force: bool = False) -> None:
    channels = resolve_targets(target)
    print(f"\n[OAuth Wizard] Connecting {len(channels)} YouTube channel slot(s) via official Google OAuth...")
    for ch in channels:
        authorize_channel(ch["id"], force=force)
    print_status()


def auth_ig_target(target: str, ig_user_id: str | None = None, access_token: str | None = None) -> None:
    channels = resolve_targets(target)
    for ch in channels:
        authorize_instagram(
            ch["id"],
            ig_user_id=ig_user_id if len(channels) == 1 else None,
            access_token=access_token if len(channels) == 1 else None,
        )
    print_status()


def run_channels(
    target: str,
    minutes: float = 10.0,
    topic: str | None = None,
    no_upload: bool = False,
    privacy: str = "public",
    workers: int = 4,
    burn_captions: bool = False,
) -> list[dict]:
    """Produce & optionally upload 16:9 interactive Skia documentaries for target channel(s)."""
    from .skia_producer import produce_episode
    channels = resolve_targets(target)
    results = []
    for ch in channels:
        work_dir = produce_episode(
            ch["id"],
            topic=topic if len(channels) == 1 else None,
            minutes=minutes,
            workers=workers,
            burn_captions=burn_captions,
        )
        res = {"channel_id": ch["id"], "alias": ch["alias"], "work_dir": str(work_dir), "uploaded": False}
        if not no_upload:
            try:
                receipt = upload_episode(ch["id"], work_dir, privacy=privacy, interactive=False)
                res["uploaded"] = True
                res["url"] = receipt["url"]
            except FileNotFoundError as exc:
                print(f"[orchestrator] {exc}")
                res["error"] = str(exc)
        results.append(res)
    return results


def generate_staggered_slots(count: int, base_slots: list[str] | None = None) -> list[str]:
    """Generate `count` distinct HH:MM publish slots between 06:00 and 23:30 local time (supports 15+ videos/day/channel)."""
    if count <= 0:
        return ["09:00"]
    if base_slots and count <= len(base_slots):
        return list(base_slots[:count])
    start_min = 6 * 60       # 06:00
    end_min = 23 * 60 + 30   # 23:30
    if count == 1:
        return ["18:00"]
    step = (end_min - start_min) / float(count - 1)
    out: list[str] = []
    for i in range(count):
        m_total = int(round(start_min + i * step))
        m_rounded = (m_total // 5) * 5
        hh, mm = divmod(min(m_rounded, 23 * 60 + 55), 60)
        out.append(f"{hh:02d}:{mm:02d}")
    return out


def _enqueue_autofix_on_quota(
    ch: dict,
    work_dir: Path,
    err: Exception,
    privacy: str,
    publish_at: dt.datetime | None,
) -> dict | None:
    """Enqueue quota/limit-blocked uploads cleanly into yt_autofix_uploader for post-reset drain."""
    low = str(err or "").lower()
    if not any(tok in low for tok in ("quotaexceeded", "dailylimitexceeded", "uploadlimitexceeded", "exceeded the number of videos")):
        return None
    try:
        import importlib.util

        autofix_fp = Path(__file__).resolve().parent.parent.parent / "tools" / "yt_autofix_uploader.py"
        if not autofix_fp.exists():
            return None
        spec = importlib.util.spec_from_file_location("yt_autofix_uploader", str(autofix_fp))
        if spec is None or spec.loader is None:
            return None
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)

        meta = json.loads((work_dir / "meta.json").read_text(encoding="utf-8"))
        mp4 = work_dir / "video.mp4"
        thumb = work_dir / "thumbnail.jpg"
        job = {
            "job_id": f"{ch['alias']}_{work_dir.name[:44]}",
            "slot": ch["alias"],
            "mp4_path": str(mp4),
            "thumb_path": str(thumb) if thumb.exists() and not meta.get("is_short") else None,
            "title": str(meta.get("title") or work_dir.name)[:100],
            "description": str(meta.get("description") or "")[:4950],
            "tags": list(meta.get("tags") or ch.get("keywords") or [])[:15],
            "category_id": str(meta.get("category_id") or ch.get("category_id") or "28"),
            "default_lang": ch.get("language", "en"),
            "privacy": "unlisted",
            "receipt_path": str(work_dir / "upload_receipt.json"),
            "metadata": {
                "intended_privacy": privacy,
                "publish_at_utc": publish_at.astimezone(dt.timezone.utc).isoformat() if publish_at else None,
                "queued_reason": str(err)[:220],
            },
        }
        res = mod.enqueue_job(job)
        print(f"[autofix:{ch['alias']}] Queued '{job['job_id']}' for automatic post-reset drain", flush=True)
        return res
    except Exception as q_exc:
        print(f"[autofix:{ch['alias']}] Queue warn: {q_exc}", flush=True)
        return None


def run_daily_wave(
    target: str = "all",
    preview: bool = False,
    no_upload: bool = False,
    privacy: str = "public",
    workers: int = 4,
    shorts_override: int | None = None,
    skip_long: bool = False,
    schedule_staggered: bool = True,
    post_instagram: bool = True,
) -> list[dict]:
    """Execute the full regional daily wave (5 videos/channel: US Hybrid 1L+4S, India 5S+TrialReels+AutoDM)."""
    from .shorts_producer import produce_short
    from .skia_producer import produce_episode
    channels = resolve_targets(target)
    summary: list[dict] = []

    for ch in channels:
        ch_report = {
            "channel_id": ch["id"],
            "alias": ch["alias"],
            "region": ch["region"],
            "long_form": None,
            "shorts": [],
        }
        slots = list(ch["publish_slots_local"])
        long_url: str | None = None

        # 1. US/IN Flagship Long-Form Documentary (reuse completed render across midnight-spanning wave)
        recent_days = [(dt.date.today() - dt.timedelta(days=1)).isoformat(), dt.date.today().isoformat()]
        do_long = (ch["long_per_day"] > 0) and (not skip_long)
        if do_long:
            from .skia_producer import produce_episode
            existing_long = next(
                (
                    d
                    for day_tag in reversed(recent_days)
                    for d in sorted(output_root_for(ch["id"]).glob(f"{day_tag}_*"))
                    if d.is_dir() and d.name != "shorts" and (d / "video.mp4").exists() and (d / "meta.json").exists() and (d / "video.mp4").stat().st_size > 200_000
                ),
                None,
            )
            if existing_long is not None and not preview:
                print(f"[daily:{ch['alias']}] Reusing today's completed Long-Form: {existing_long}", flush=True)
                long_dir = existing_long
            else:
                long_mins = 1.2 if preview else float(ch.get("long_minutes", 10.0))
                long_dir = produce_episode(
                    ch["id"],
                    minutes=long_mins,
                    workers=workers,
                    burn_captions=False,
                )
            lf_entry = {"work_dir": str(long_dir), "uploaded": False}
            lf_rcpt = long_dir / "upload_receipt.json"
            if lf_rcpt.exists():
                rec = json.loads(lf_rcpt.read_text(encoding="utf-8"))
                lf_entry["uploaded"] = True
                lf_entry["url"] = rec.get("url")
                long_url = rec.get("url")
            elif not no_upload:
                try:
                    pub_utc = compute_slot_publish_utc(ch, slots[1]) if schedule_staggered else None
                    rec = upload_episode(ch["id"], long_dir, privacy=privacy, publish_at=pub_utc)
                    lf_entry["uploaded"] = True
                    lf_entry["url"] = rec["url"]
                    lf_entry["publish_at_utc"] = rec.get("publish_at_utc")
                    long_url = rec["url"]
                    lf_ig = rec.get("instagram_mirror") or {}
                    if lf_ig.get("ok"):
                        lf_entry["ig_uploaded"] = True
                        lf_entry["ig_url"] = lf_ig.get("url")
                except Exception as exc:
                    ov = _quota_overflow_publish(ch, long_dir, privacy, exc)
                    if ov and ov.get("ok"):
                        lf_entry["uploaded"] = True
                        lf_entry["url"] = ov.get("url")
                        long_url = ov.get("url")
                    else:
                        print(f"[daily:{ch['alias']}] Long-form upload skipped: {exc}")
                        lf_entry["error"] = str(exc)
                        if _enqueue_autofix_on_quota(ch, long_dir, exc, privacy=privacy, publish_at=pub_utc):
                            lf_entry["queued_autofix"] = True
            ch_report["long_form"] = lf_entry

        # 2. Best Daily Viral Short / Instagram Trial Reel (1 Short/day cross-linking the Long-Form)
        n_shorts = shorts_override if shorts_override is not None else int(ch["shorts_per_day"])
        base_short_slots = [slots[0], *slots[2:]] if do_long and len(slots) >= 2 else slots
        short_slots = generate_staggered_slots(n_shorts, base_short_slots)
        batch = next_batch_topics(ch["id"], n_shorts)

        from .shorts_producer import produce_short
        recent_days_s = [(dt.date.today() - dt.timedelta(days=1)).isoformat(), dt.date.today().isoformat()]
        existing_shorts = [
            d
            for day_tag in reversed(recent_days_s)
            for d in sorted(shorts_output_root_for(ch["id"]).glob(f"{day_tag}_s*"))
            if d.is_dir() and (d / "video.mp4").exists() and (d / "meta.json").exists() and (d / "qa_report.json").exists()
        ][:n_shorts]
        for idx, (s_topic, from_q) in enumerate(batch):
            if idx < len(existing_shorts) and not preview:
                s_dir = existing_shorts[idx]
                s_topic = json.loads((s_dir / "meta.json").read_text(encoding="utf-8")).get("topic", s_topic)
                print(f"[daily:{ch['alias']}] Reusing today's completed Short #{idx+1}: {s_dir}", flush=True)
            else:
                s_dir = produce_short(
                    ch["id"],
                    topic=s_topic,
                    slot_index=idx,
                    workers=workers,
                    preview_max_sec=18.0 if preview else None,
                )
                if from_q:
                    mark_topic_done(ch["id"], s_topic)

            qa_file = s_dir / "qa_report.json"
            qa_ok = json.loads(qa_file.read_text(encoding="utf-8")).get("passed", False) if qa_file.exists() else False
            s_entry = {
                "slot": idx + 1,
                "topic": s_topic,
                "work_dir": str(s_dir),
                "qa_passed": qa_ok,
                "yt_uploaded": False,
                "ig_uploaded": False,
            }

            s_rcpt = s_dir / "upload_receipt.json"
            if s_rcpt.exists():
                rec = json.loads(s_rcpt.read_text(encoding="utf-8"))
                s_entry["yt_uploaded"] = True
                s_entry["yt_url"] = rec.get("url")
                s_entry["publish_at_utc"] = rec.get("publish_at_utc")
            elif not no_upload and qa_ok:
                # YouTube Short scheduled at staggered regional peak slot
                try:
                    slot_hhmm = short_slots[idx % len(short_slots)]
                    pub_utc = compute_slot_publish_utc(ch, slot_hhmm) if schedule_staggered else None
                    rec = upload_episode(
                        ch["id"],
                        s_dir,
                        privacy=privacy,
                        publish_at=pub_utc,
                        related_video_url=long_url,
                    )
                    s_entry["yt_uploaded"] = True
                    s_entry["yt_url"] = rec["url"]
                    s_entry["publish_at_utc"] = rec.get("publish_at_utc")
                    ig_mir = rec.get("instagram_mirror") or {}
                    if ig_mir.get("ok"):
                        s_entry["ig_uploaded"] = True
                        s_entry["ig_media_id"] = ig_mir.get("media_id")
                        s_entry["trial_reel"] = ig_mir.get("trial_reel", True)
                except Exception as exc:
                    ov = _quota_overflow_publish(ch, s_dir, privacy, exc)
                    if ov and ov.get("ok"):
                        s_entry["yt_uploaded"] = True
                        s_entry["yt_url"] = ov.get("url")
                    else:
                        print(f"[daily:{ch['alias']}] YT Short #{idx+1} upload skipped: {exc}")
                        s_entry["yt_error"] = str(exc)
                        if _enqueue_autofix_on_quota(ch, s_dir, exc, privacy=privacy, publish_at=pub_utc):
                            s_entry["queued_autofix"] = True

                # Instagram Trial Reel fallback if YT upload didn't already auto-mirror it
                if post_instagram and not s_entry["ig_uploaded"]:
                    meta = json.loads((s_dir / "meta.json").read_text(encoding="utf-8"))
                    try:
                        ig_rec = publish_channel_reel(
                            ch["id"],
                            s_dir / "video.mp4",
                            caption=meta.get("ig_caption", meta["title"]),
                            first_comment=meta.get("ig_first_comment", ""),
                            trial=True,
                        )
                        s_entry["ig_uploaded"] = True
                        s_entry["ig_media_id"] = ig_rec["media_id"]
                        s_entry["trial_reel"] = ig_rec["trial_reel"]
                    except FileNotFoundError:
                        pass  # IG not linked for this slot yet
                    except Exception as exc:
                        print(f"[daily:{ch['alias']}] IG Reel #{idx+1} skipped: {exc}")
                        s_entry["ig_error"] = str(exc)
            elif not qa_ok:
                print(f"[daily:{ch['alias']}] BLOCKED upload for Short #{idx+1}: QA gate failed (see {qa_file})")

            ch_report["shorts"].append(s_entry)

        summary.append(ch_report)
        try:
            from .. import store as _store

            yt_links = []
            if ch_report["long_form"] and ch_report["long_form"].get("url"):
                yt_links.append(f"• Long: {ch_report['long_form']['url']}")
            for s in ch_report["shorts"]:
                if s.get("yt_url"):
                    yt_links.append(f"• Short #{s['slot']}: {s['yt_url']}")
            qa_ok_n = sum(1 for s in ch_report["shorts"] if s.get("qa_passed"))
            ig_ok_n = sum(1 for s in ch_report["shorts"] if s.get("ig_uploaded")) + (
                1 if (ch_report["long_form"] or {}).get("ig_uploaded") else 0
            )
            errs = []
            if ch_report["long_form"] and ch_report["long_form"].get("error"):
                errs.append(f"Long: {ch_report['long_form']['error'][:80]}")
            for s in ch_report["shorts"]:
                if s.get("yt_error"):
                    errs.append(f"S{s['slot']}: {s['yt_error'][:80]}")
            lines = [
                f"☁️ Cloud Wave Complete [{ch['alias'].upper()} | {ch['name']}]",
                f"Shorts QA Passed: {qa_ok_n}/{len(ch_report['shorts'])} | YT Uploaded: {len(yt_links)} | IG Reels: {ig_ok_n}",
            ]
            if yt_links:
                lines.append("\n".join(yt_links))
            elif no_upload:
                lines.append("Mode: render-only (--no-upload; link YouTube OAuth token to auto-publish)")
            if errs:
                lines.append("Notes: " + " | ".join(errs[:3]))
            _store.telegram("\n".join(lines))
        except Exception as exc:
            print(f"[daily:{ch['alias']}] Telegram summary skipped: {exc}")

    return summary


def publish_ready_batch(
    target: str = "all",
    date_tag: str | None = None,
    privacy: str = "public",
    schedule_staggered: bool = True,
    post_instagram: bool = True,
) -> list[dict]:
    """Upload & schedule all pre-rendered QA-passed videos (without upload_receipt.json yet) for target channels."""
    channels = resolve_targets(target)
    if date_tag:
        date_tags = [date_tag]
    else:
        today_d = dt.date.today()
        # Scan both yesterday and today so midnight-spanning batch renders are all discovered cleanly
        date_tags = [(today_d - dt.timedelta(days=1)).isoformat(), today_d.isoformat()]
    results = []

    def _collect_dirs(root_dir: Path) -> list[Path]:
        seen: dict[str, Path] = {}
        for tag in date_tags:
            for d in sorted(root_dir.glob(f"{tag}_*")):
                seen[str(d)] = d
        return [seen[k] for k in sorted(seen)]

    for ch in channels:
        ch_res = {"alias": ch["alias"], "channel_id": ch["id"], "uploaded": [], "skipped": []}
        slots = list(ch["publish_slots_local"])
        long_url: str | None = None

        # 1. Check 16:9 long-form outputs first so Shorts can link to it
        out_root = output_root_for(ch["id"])
        for d in _collect_dirs(out_root):
            if not d.is_dir() or d.name == "shorts":
                continue
            if not (d / "video.mp4").exists() or not (d / "meta.json").exists():
                continue
            rcpt = d / "upload_receipt.json"
            if rcpt.exists():
                long_url = json.loads(rcpt.read_text(encoding="utf-8")).get("url")
                ch_res["skipped"].append({"dir": str(d), "reason": "already_uploaded"})
                continue
            try:
                pub_utc = compute_slot_publish_utc(ch, slots[1]) if schedule_staggered and len(slots) > 1 else None
                rec = upload_episode(ch["id"], d, privacy=privacy, publish_at=pub_utc)
                long_url = rec["url"]
                ch_res["uploaded"].append(rec)
            except Exception as exc:
                ch_res["skipped"].append({"dir": str(d), "reason": str(exc)})

        # 2. Check 9:16 Shorts outputs
        s_root = shorts_output_root_for(ch["id"])
        short_slots = [slots[0], *slots[2:]] if ch["long_per_day"] and len(slots) >= 2 else slots
        slot_cursor = 0
        for d in _collect_dirs(s_root):
            if not d.is_dir() or not (d / "video.mp4").exists() or not (d / "meta.json").exists():
                continue
            qa_f = d / "qa_report.json"
            if qa_f.exists() and not json.loads(qa_f.read_text(encoding="utf-8")).get("passed", False):
                ch_res["skipped"].append({"dir": str(d), "reason": "qa_failed"})
                continue
            if (d / "upload_receipt.json").exists():
                ch_res["skipped"].append({"dir": str(d), "reason": "already_uploaded"})
                continue
            try:
                slot_hhmm = short_slots[slot_cursor % len(short_slots)]
                slot_cursor += 1
                pub_utc = compute_slot_publish_utc(ch, slot_hhmm) if schedule_staggered else None
                rec = upload_episode(ch["id"], d, privacy=privacy, publish_at=pub_utc, related_video_url=long_url)
                ch_res["uploaded"].append(rec)
            except Exception as exc:
                ch_res["skipped"].append({"dir": str(d), "reason": str(exc)})

            if post_instagram and not (d / "ig_receipt.json").exists():
                meta = json.loads((d / "meta.json").read_text(encoding="utf-8"))
                try:
                    ig_rec = publish_channel_reel(
                        ch["id"],
                        d / "video.mp4",
                        caption=meta.get("ig_caption", meta["title"]),
                        first_comment=meta.get("ig_first_comment", ""),
                        trial=True,
                    )
                    (d / "ig_receipt.json").write_text(json.dumps(ig_rec, indent=2), encoding="utf-8")
                    ch_res["uploaded"].append(ig_rec)
                except FileNotFoundError:
                    pass
                except Exception as exc:
                    ch_res["skipped"].append({"dir": str(d), "ig_reason": str(exc)})

        results.append(ch_res)
    return results

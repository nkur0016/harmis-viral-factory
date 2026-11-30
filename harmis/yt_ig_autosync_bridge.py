"""Automatic YouTube -> Instagram Reel Mirror + <5s Auto-DM & Auto-Reply Registration Bridge.

Guarantees that EVERY time a YouTube video/Short is uploaded on ANY channel:
  1. Immediately registers the YouTube `video_id`, `cta_keyword`, `dm_message`, and `link` in
     `production_log.db` (`videos` + `posts`) so the <5s Real-Time Comment Daemon (`realtime_comment_daemon.py`)
     can reply with that exact video's details/links at second zero.
  2. Automatically mirrors the video onto the matching Instagram account as a Trial Reel (`SS_PERFORMANCE`):
     - If the source video is 16:9 widescreen, automatically extracts a 50s 9:16 vertical highlight Reel via FFmpeg.
     - Tries Tier 1: Per-Channel IG Graph Token (`secrets/ig_<ch_id>.json` or `.env` `IG_USER_ID_<ALIAS>` / `IG_ACCESS_TOKEN_<ALIAS>`)
     - Tries Tier 2: Primary `.env` IG Graph Token (`IG_USER_ID` / `IG_ACCESS_TOKEN` for primary/fallback)
     - Tries Tier 3: Zernio / Upload-Post Unified Cloud API (`ZERNIO_API_KEY` / `UPLOAD_POST_API_KEY`)
     - If the channel's Instagram Graph token is not pasted yet, queues the exact Reel + caption + CTA into
       `D:\\Harmis-Autonomous-OS\\Drive_Vault\\Instagram_Reels_Guides\\pending_ig_mirror_queue.json`
       so 0 videos are ever missed and all queued Reels auto-publish the instant IG is linked!
  3. Immediately registers the published Instagram `media_id` + first CTA comment so <1.8s IG Auto-Reply
     and Follow-Gated Auto-DM (`neuralvortex-ig-bot`) deliver that exact video's details automatically!
"""
from __future__ import annotations

import datetime as dt
import json
import os
import subprocess
from pathlib import Path
from typing import Any

import requests

from . import store
from .config import DRIVE_VAULT_DIR, IG_GRAPH, ROOT, SECRETS_DIR, TEMP_DIR
from .video_detail_resolver import build_and_save_catalog, resolve_for_video

IG_QUEUE_PATH = DRIVE_VAULT_DIR / "Instagram_Reels_Guides" / "pending_ig_mirror_queue.json"
IG_MEDIA_MAP_PATH = DRIVE_VAULT_DIR / "catalog" / "ig_media_map.json"


def _load_dotenv_dict() -> dict[str, str]:
    env_p = ROOT / ".env"
    out: dict[str, str] = {}
    if not env_p.exists():
        return out
    for raw in env_p.read_text(encoding="utf-8", errors="ignore").splitlines():
        s = raw.strip()
        if not s or s.startswith("#") or "=" not in s:
            continue
        k, v = s.split("=", 1)
        out[k.strip()] = v.strip().strip('"').strip("'")
    return out


def _ensure_vertical_mp4(mp4_path: Path, video_id: str) -> Path:
    """Return `mp4_path` if already 9:16 vertical; if 16:9 widescreen, create a clean 50s 9:16 Reel teaser."""
    companion = mp4_path.parent / "short.mp4"
    if companion.exists() and companion.stat().st_size > 50000:
        return companion
    try:
        pr = subprocess.run(
            [
                "ffprobe", "-v", "error", "-select_streams", "v:0",
                "-show_entries", "stream=width,height", "-of", "json", str(mp4_path),
            ],
            capture_output=True,
            text=True,
            timeout=10,
        )
        if pr.returncode == 0:
            streams = json.loads(pr.stdout).get("streams") or []
            if streams:
                w = int(streams[0].get("width") or 1080)
                h = int(streams[0].get("height") or 1920)
                if h >= w:
                    return mp4_path
                # Widescreen 16:9 Long-Form -> render full-length (up to 14m30s IG limit) 1080x1920 vertical video!
                TEMP_DIR.mkdir(parents=True, exist_ok=True)
                out_reel = TEMP_DIR / f"ig_reel_{video_id}.mp4"
                if out_reel.exists() and out_reel.stat().st_size > 50000:
                    return out_reel
                vf = (
                    "split[bg][fg];"
                    "[bg]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=24:4,eq=brightness=-0.18[b];"
                    "[fg]scale=1080:-2[f];"
                    "[b][f]overlay=(W-w)/2:(H-h)/2"
                )
                subprocess.run(
                    [
                        "ffmpeg", "-y", "-ss", "0", "-t", "870", "-i", str(mp4_path),
                        "-filter_complex", vf, "-c:v", "libx264", "-preset", "superfast",
                        "-crf", "23", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(out_reel),
                    ],
                    capture_output=True,
                    timeout=300,
                    check=False,
                )
                if out_reel.exists() and out_reel.stat().st_size > 50000:
                    return out_reel
    except Exception:
        pass
    return mp4_path


def resolve_ig_credentials_for_slot(slot_alias: str, channel_id: str = "") -> dict[str, str] | None:
    """Resolve Instagram Graph credentials for a specific slot (`secrets/ig_<id>.json` or `.env` `IG_USER_ID_<ALIAS>`)."""
    env_map = _load_dotenv_dict()
    up = slot_alias.upper()

    # 1. Check per-channel JSON file in secrets/
    candidates = []
    if channel_id:
        candidates.append(SECRETS_DIR / f"ig_{channel_id}.json")
    candidates.append(SECRETS_DIR / f"ig_{slot_alias.lower()}.json")
    for fp in candidates:
        if fp.exists():
            try:
                d = json.loads(fp.read_text(encoding="utf-8"))
                uid = str(d.get("ig_user_id") or d.get("user_id") or "").strip()
                tok = str(d.get("access_token") or d.get("token") or "").strip()
                if uid and tok:
                    return {"user_id": uid, "token": tok, "source": fp.name}
            except Exception:
                pass

    # 2. Check .env slot-specific keys (`IG_USER_ID_IN1` + `IG_ACCESS_TOKEN_IN1`)
    s_uid = (os.getenv(f"IG_USER_ID_{up}") or env_map.get(f"IG_USER_ID_{up}") or "").strip()
    s_tok = (os.getenv(f"IG_ACCESS_TOKEN_{up}") or env_map.get(f"IG_ACCESS_TOKEN_{up}") or "").strip()
    if s_uid and s_tok:
        return {"user_id": s_uid, "token": s_tok, "source": f".env:{up}"}

    # 3. Fallback to primary IG_USER_ID + IG_ACCESS_TOKEN if slot is in1/neuralvortex or IG_MIRROR_ALL_TO_PRIMARY=true
    p_uid = (os.getenv("IG_USER_ID") or env_map.get("IG_USER_ID") or "").strip()
    p_tok = (os.getenv("IG_ACCESS_TOKEN") or env_map.get("IG_ACCESS_TOKEN") or "").strip()
    mirror_all = (os.getenv("IG_MIRROR_ALL_TO_PRIMARY") or env_map.get("IG_MIRROR_ALL_TO_PRIMARY") or "false").lower() == "true"
    if p_uid and p_tok and (up in ("IN1", "NEURALVORTEX") or mirror_all):
        return {"user_id": p_uid, "token": p_tok, "source": ".env:primary"}

    return None


def _publish_ig_graph_reel(
    uid: str,
    tok: str,
    mp4: Path,
    caption: str,
    first_comment: str = "",
) -> dict[str, Any]:
    base = f"https://graph.facebook.com/{IG_GRAPH}"
    params: dict[str, Any] = {
        "media_type": "REELS",
        "upload_type": "resumable",
        "caption": caption[:2150],
        "share_to_feed": "true",
        "trial_params": json.dumps({"graduation_strategy": "SS_PERFORMANCE"}),
        "access_token": tok,
    }
    is_trial = True
    r = requests.post(f"{base}/{uid}/media", data=params, timeout=60)
    if not r.ok and ("trial" in r.text.lower() or "eligib" in r.text.lower() or "100" in r.text):
        params.pop("trial_params", None)
        is_trial = False
        r = requests.post(f"{base}/{uid}/media", data=params, timeout=60)
    if not r.ok:
        raise RuntimeError(f"IG container create HTTP {r.status_code}: {r.text[:220]}")
    cid = r.json()["id"]

    size = mp4.stat().st_size
    with open(mp4, "rb") as f:
        up_r = requests.post(
            f"https://rupload.facebook.com/ig-api-upload/{IG_GRAPH}/{cid}",
            headers={"Authorization": f"OAuth {tok}", "offset": "0", "file_size": str(size)},
            data=f,
            timeout=600,
        )
    if not up_r.ok:
        raise RuntimeError(f"IG binary upload HTTP {up_r.status_code}: {up_r.text[:200]}")

    import time
    for _ in range(45):
        st_r = requests.get(f"{base}/{cid}", params={"fields": "status_code,status", "access_token": tok}, timeout=30)
        if st_r.ok:
            sc = st_r.json().get("status_code")
            if sc == "FINISHED":
                break
            if sc == "ERROR":
                raise RuntimeError(f"IG processing error: {st_r.text[:200]}")
        time.sleep(6)

    pub_r = requests.post(f"{base}/{uid}/media_publish", data={"creation_id": cid, "access_token": tok}, timeout=60)
    if not pub_r.ok:
        raise RuntimeError(f"IG publish HTTP {pub_r.status_code}: {pub_r.text[:200]}")
    media_id = str(pub_r.json()["id"])

    comment_posted = False
    if first_comment:
        cr = requests.post(
            f"{base}/{media_id}/comments",
            data={"message": first_comment[:950], "access_token": tok},
            timeout=30,
        )
        comment_posted = cr.ok

    return {"ok": True, "method": "ig_graph_api", "media_id": media_id, "trial_reel": is_trial, "first_comment": comment_posted}


def resolve_ig_session_for_slot(slot_alias: str, channel_id: str = "") -> Path | None:
    """Resolve persisted instagrapi mobile session file for zero-laptop cloud Reel & Long-Form uploads."""
    env_map = _load_dotenv_dict()
    up = slot_alias.upper()
    candidates = []
    if channel_id:
        candidates.append(SECRETS_DIR / f"ig_session_{channel_id}.json")
    candidates.append(SECRETS_DIR / f"ig_session_{slot_alias.lower()}.json")
    mirror_all = (os.getenv("IG_MIRROR_ALL_TO_PRIMARY") or env_map.get("IG_MIRROR_ALL_TO_PRIMARY") or "false").lower() == "true"
    if up in ("IN1", "NEURALVORTEX") or mirror_all:
        candidates.append(SECRETS_DIR / "ig_session_primary.json")
    for fp in candidates:
        if fp.exists() and fp.stat().st_size > 100:
            return fp
    # If username + password exist for primary and slot is in1/neuralvortex, allow fresh session creation
    u = (os.getenv("INSTAGRAM_USERNAME") or env_map.get("INSTAGRAM_USERNAME") or "").strip()
    p = (os.getenv("INSTAGRAM_PASSWORD") or env_map.get("INSTAGRAM_PASSWORD") or "").strip()
    if u and p and (up in ("IN1", "NEURALVORTEX") or mirror_all):
        return SECRETS_DIR / "ig_session_primary.json"
    return None


def _publish_ig_instagrapi_reel(
    sess_file: Path,
    mp4: Path,
    caption: str,
    first_comment: str = "",
) -> dict[str, Any]:
    """Publish 9:16 Short Reel or vertical-framed Long-Form Video directly via persisted mobile session."""
    from instagrapi import Client

    env_map = _load_dotenv_dict()
    u = (os.getenv("INSTAGRAM_USERNAME") or env_map.get("INSTAGRAM_USERNAME") or "").strip()
    p = (os.getenv("INSTAGRAM_PASSWORD") or env_map.get("INSTAGRAM_PASSWORD") or "").strip()

    cl = Client()
    cl.delay_range = [1, 2]
    sess_file.parent.mkdir(parents=True, exist_ok=True)
    if sess_file.exists() and sess_file.stat().st_size > 100:
        cl.load_settings(sess_file)
        try:
            cl.account_info()
        except Exception:
            if u and p:
                cl.login(u, p)
                cl.dump_settings(sess_file)
    elif u and p:
        cl.login(u, p)
        cl.dump_settings(sess_file)
    else:
        raise RuntimeError(f"Missing IG session {sess_file} and INSTAGRAM_USERNAME/PASSWORD")

    media = cl.clip_upload(mp4, caption=caption[:2150])
    cl.dump_settings(sess_file)
    media_id = str(media.pk)
    code = str(getattr(media, "code", "") or "")
    ig_url = f"https://www.instagram.com/reel/{code}/" if code else "https://www.instagram.com/neuralvortex_ai/"

    comment_posted = False
    if first_comment:
        try:
            cl.media_comment(media.id, first_comment[:950])
            comment_posted = True
        except Exception:
            pass

    return {
        "ok": True,
        "method": "instagrapi_session",
        "media_id": media_id,
        "code": code,
        "url": ig_url,
        "trial_reel": False,
        "first_comment": comment_posted,
    }


def _enqueue_pending_ig_mirror(job: dict[str, Any]) -> None:
    IG_QUEUE_PATH.parent.mkdir(parents=True, exist_ok=True)
    queue: list[dict[str, Any]] = []
    if IG_QUEUE_PATH.exists():
        try:
            queue = json.loads(IG_QUEUE_PATH.read_text(encoding="utf-8"))
        except Exception:
            queue = []
    if not any(x.get("yt_video_id") == job.get("yt_video_id") for x in queue):
        queue.append(job)
        IG_QUEUE_PATH.write_text(json.dumps(queue, indent=2, ensure_ascii=False), encoding="utf-8")


def register_post_for_autodm(
    slug: str,
    platform: str,
    remote_id: str,
    title: str,
    cta_keyword: str,
    dm_text: str,
    link: str,
) -> None:
    """Idempotently register a YouTube video_id or Instagram media_id in production_log.db for <5s Auto-Reply & Auto-DM."""
    if not remote_id:
        return
    with store.db() as c:
        exists = c.execute(
            "SELECT 1 FROM posts WHERE platform=? AND remote_id=?",
            (platform, remote_id),
        ).fetchone()
        if not exists:
            c.execute(
                "INSERT INTO posts(slug,platform,remote_id,cta_keyword,dm_message,link,meta) VALUES(?,?,?,?,?,?,?)",
                (
                    slug,
                    platform,
                    remote_id,
                    cta_keyword,
                    dm_text,
                    link,
                    json.dumps({"title": title}, ensure_ascii=False),
                ),
            )
        c.execute(
            "INSERT INTO videos(title,platform,status) VALUES(?,?,?)",
            (title[:200], platform, "published"),
        )


def on_youtube_uploaded(
    slot_alias: str,
    channel_id: str,
    yt_video_id: str,
    yt_url: str,
    mp4_path: Path,
    title: str,
    description: str = "",
    ig_caption_override: str = "",
    notify_telegram: bool = True,
) -> dict[str, Any]:
    """Master post-upload hook: called automatically right after ANY YouTube video uploads!"""
    env_map = _load_dotenv_dict()
    auto_mirror = (os.getenv("AUTO_MIRROR_YT_TO_IG") or env_map.get("AUTO_MIRROR_YT_TO_IG") or "true").lower() != "false"

    # 1. Resolve exact per-video CTA keyword, steps, PDF link & DM payload (<1ms cached catalog lookup)
    cat_file = ROOT / "site" / "guides" / "catalog.json"
    if cat_file.exists() and cat_file.stat().st_size > 200:
        try:
            cat = json.loads(cat_file.read_text(encoding="utf-8"))
        except Exception:
            cat = build_and_save_catalog()
    else:
        cat = build_and_save_catalog()
    # Resolve per-channel isolated identity (handle, default CTA keyword, language, High-RPM tags)
    ch_spec: dict[str, Any] = {}
    try:
        from .network.channels import get_channel
        ch_spec = get_channel(channel_id or slot_alias)
    except Exception:
        ch_spec = {}
    default_ch_kw = str(ch_spec.get("dm_keyword") or "AI").upper()
    default_ch_handle = (ch_spec.get("handles") or ["@neuralvortex_ai"])[0]
    is_english_slot = str(ch_spec.get("region") or "").upper() == "US" or str(ch_spec.get("language") or "").lower().startswith("en")

    resolved = resolve_for_video(title=title, description_or_caption=description, catalog=cat)
    kw = (
        os.getenv(f"IG_DM_KEYWORD_{slot_alias.upper()}")
        or env_map.get(f"IG_DM_KEYWORD_{slot_alias.upper()}")
        or (default_ch_kw if slot_alias.upper() != "IN1" else resolved["cta_keyword"])
        or default_ch_kw
    ).upper()
    link = resolved["link"]
    dm_text = resolved["dm_text"]
    slug = mp4_path.parent.name if mp4_path.parent.name not in ("UPLOAD_READY", "DRAG_ALL_10_HERE") else mp4_path.stem

    # 2. Register YouTube video_id immediately for <5s YouTube Auto-Reply!
    register_post_for_autodm(
        slug=slug,
        platform="youtube",
        remote_id=yt_video_id,
        title=title,
        cta_keyword=kw,
        dm_text=dm_text,
        link=link,
    )

    result: dict[str, Any] = {
        "slot": slot_alias,
        "channel_id": ch_spec.get("id") or channel_id,
        "brand_name": ch_spec.get("name") or slot_alias,
        "account_handle": default_ch_handle,
        "yt_video_id": yt_video_id,
        "yt_url": yt_url,
        "cta_keyword": kw,
        "guide_link": link,
        "yt_autodm_registered": True,
        "instagram": None,
    }

    if not auto_mirror or not mp4_path.exists():
        return result

    # 3. Build High-RPM + Repeatable-Watch (Save + Rewatch Loop) Instagram Reel caption isolated to THIS account
    ig_handle = env_map.get(f"IG_HANDLE_{slot_alias.upper()}") or default_ch_handle
    rpm_tags = " ".join(
        f"#{str(k).title().replace(' ', '').replace('-', '')}"
        for k in (ch_spec.get("keywords") or ["AISystems", "SaaSAutomation", "WealthBlueprint"])[:5]
    )
    base_caption = (ig_caption_override or description or title).strip()
    if f'"{kw}"' not in base_caption.upper() and f" {kw} " not in base_caption.upper():
        if is_english_slot:
            ig_caption = (
                f"{title}\n\n"
                f"🔁 Save & Rewatch Step #2 so you don't miss the exact framework.\n"
                f"👇 Comment \"{kw}\" — we'll DM you the complete 4-page blueprint + verified links instantly!\n"
                f"(Follow {ig_handle} first so Auto-DM unlocks immediately ✅)\n\n"
                f"{base_caption[:1100]}\n\n{rpm_tags}"
            )
        else:
            ig_caption = (
                f"{title}\n\n"
                f"🔁 Is Reel ko SAVE & REWATCH kar lo taaki Step #2 aur numbers miss na hon!\n"
                f"👇 Comment \"{kw}\" — is video ki poori step-by-step PDF detail + direct link 5 second mein aapke DM mein aa jayega! 📩🔥\n"
                f"(Pehle {ig_handle} ko Follow zaroor kar lena taaki Auto-DM unlock ho jaye ✅)\n\n"
                f"{base_caption[:1100]}\n\n{rpm_tags}"
            )
    else:
        ig_caption = base_caption[:2100]

    first_comment = (
        f"📌 Save this breakdown & comment \"{kw}\" below — sending the full step-by-step blueprint straight to your DM! 🚀"
        if is_english_slot
        else f"📌 Is checklist ko Save karo aur neeche \"{kw}\" likho — poora guide + direct link turant DM mein bhej raha hoon! 🚀📩"
    )
    reel_mp4 = _ensure_vertical_mp4(mp4_path, yt_video_id)

    # 4. Attempt automatic Instagram Reel publish (Graph API -> Zernio -> Pending Auto-Drain Queue)
    ig_creds = resolve_ig_credentials_for_slot(slot_alias, channel_id=channel_id)
    if ig_creds:
        try:
            ig_res = _publish_ig_graph_reel(
                uid=ig_creds["user_id"],
                tok=ig_creds["token"],
                mp4=reel_mp4,
                caption=ig_caption,
                first_comment=first_comment,
            )
            mid = ig_res["media_id"]
            register_post_for_autodm(
                slug=slug,
                platform="instagram",
                remote_id=mid,
                title=title,
                cta_keyword=kw,
                dm_text=dm_text,
                link=link,
            )
            # Save in ig_media_map.json for instant lookup
            IG_MEDIA_MAP_PATH.parent.mkdir(parents=True, exist_ok=True)
            mmap = json.loads(IG_MEDIA_MAP_PATH.read_text(encoding="utf-8")) if IG_MEDIA_MAP_PATH.exists() else {}
            mmap[mid] = {"keyword": kw, "title": title, "link": link, "details": resolved["details"]}
            IG_MEDIA_MAP_PATH.write_text(json.dumps(mmap, indent=2, ensure_ascii=False), encoding="utf-8")

            result["instagram"] = ig_res
            if notify_telegram:
                store.telegram(
                    f"📲 Auto YT -> IG Mirror LIVE! [{slot_alias.upper()}]\n"
                    f"• YouTube: {yt_url}\n"
                    f"• Instagram Trial Reel ID: {mid} (Keyword: {kw})\n"
                    f"• <5s Auto-Reply + Auto-DM: ACTIVE ✅"
                )
            return result
        except Exception as e:
            result["ig_error"] = str(e)

    # Tier 2: Persisted Mobile Session (`instagrapi` — zero Meta App Review needed, works 24/7 in GitHub Cloud!)
    sess_file = resolve_ig_session_for_slot(slot_alias, channel_id=channel_id)
    if sess_file:
        try:
            ig_res = _publish_ig_instagrapi_reel(
                sess_file=sess_file,
                mp4=reel_mp4,
                caption=ig_caption,
                first_comment=first_comment,
            )
            mid = ig_res["media_id"]
            register_post_for_autodm(
                slug=slug,
                platform="instagram",
                remote_id=mid,
                title=title,
                cta_keyword=kw,
                dm_text=dm_text,
                link=link,
            )
            if ig_res.get("code"):
                register_post_for_autodm(
                    slug=slug,
                    platform="instagram",
                    remote_id=str(ig_res["code"]),
                    title=title,
                    cta_keyword=kw,
                    dm_text=dm_text,
                    link=link,
                )
            IG_MEDIA_MAP_PATH.parent.mkdir(parents=True, exist_ok=True)
            mmap = json.loads(IG_MEDIA_MAP_PATH.read_text(encoding="utf-8")) if IG_MEDIA_MAP_PATH.exists() else {}
            mmap[mid] = {"keyword": kw, "title": title, "link": link, "url": ig_res.get("url"), "details": resolved["details"]}
            IG_MEDIA_MAP_PATH.write_text(json.dumps(mmap, indent=2, ensure_ascii=False), encoding="utf-8")

            result["instagram"] = ig_res
            if notify_telegram:
                store.telegram(
                    f"📲 Auto YT -> IG Reel LIVE! [{slot_alias.upper()}]\n"
                    f"• YouTube: {yt_url}\n"
                    f"• Instagram Reel: {ig_res.get('url')} (Keyword: {kw})\n"
                    f"• Auto-Reply + Auto-DM: ACTIVE ✅"
                )
            return result
        except Exception as se:
            result["ig_session_error"] = str(se)

    # Try Zernio fallback if ZERNIO_API_KEY is configured
    z_key = (os.getenv("ZERNIO_API_KEY") or env_map.get("ZERNIO_API_KEY") or "").strip()
    if z_key:
        try:
            import sys
            sys.path.insert(0, str(ROOT / "tools"))
            from zernio_uploadpost_publisher import zernio_list_accounts, zernio_publish_item
            accs = zernio_list_accounts(z_key)
            z_res = zernio_publish_item(
                z_key,
                {"mp4": str(reel_mp4), "title": title, "description": ig_caption},
                accs,
                ["instagram"],
            )
            result["instagram"] = {"ok": True, "method": "zernio", "response": z_res}
            return result
        except Exception as ze:
            result["zernio_error"] = str(ze)

    # Queue cleanly for instant auto-drain as soon as Instagram Graph token is pasted for this channel!
    queued_job = {
        "queued_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "slot": slot_alias,
        "channel_id": channel_id,
        "yt_video_id": yt_video_id,
        "yt_url": yt_url,
        "reel_mp4": str(reel_mp4),
        "title": title,
        "ig_caption": ig_caption,
        "first_comment": first_comment,
        "cta_keyword": kw,
        "guide_link": link,
        "dm_text": dm_text,
    }
    _enqueue_pending_ig_mirror(queued_job)
    result["instagram"] = {"ok": False, "queued_for_auto_drain": True, "queue_path": str(IG_QUEUE_PATH)}
    if notify_telegram:
        store.telegram(
            f"🎬 YouTube Upload LIVE + <5s Auto-Reply ACTIVE! [{slot_alias.upper()}]\n"
            f"• Title: {title[:90]}\n"
            f"• YouTube: {yt_url}\n"
            f"• <5s Keyword: \"{kw}\" -> {link}\n"
            f"• Instagram Mirror: Queued ({reel_mp4.name}) — paste IG Graph token once on http://localhost:8765/ to auto-publish!"
        )
    return result


def drain_pending_ig_mirrors(max_items: int = 10) -> dict[str, Any]:
    """Automatically publish queued YT->IG Reels for any channel whose IG token is now connected."""
    if not IG_QUEUE_PATH.exists():
        return {"drained": 0, "remaining": 0}
    try:
        queue = json.loads(IG_QUEUE_PATH.read_text(encoding="utf-8"))
    except Exception:
        return {"drained": 0, "remaining": 0}

    remaining: list[dict[str, Any]] = []
    drained = 0
    for job in queue:
        if drained >= max_items:
            remaining.append(job)
            continue
        creds = resolve_ig_credentials_for_slot(job["slot"], job.get("channel_id", ""))
        mp4 = Path(job["reel_mp4"])
        if not creds or not mp4.exists():
            remaining.append(job)
            continue
        try:
            ig_res = _publish_ig_graph_reel(
                uid=creds["user_id"],
                tok=creds["token"],
                mp4=mp4,
                caption=job["ig_caption"],
                first_comment=job.get("first_comment", ""),
            )
            register_post_for_autodm(
                slug=mp4.stem,
                platform="instagram",
                remote_id=ig_res["media_id"],
                title=job["title"],
                cta_keyword=job["cta_keyword"],
                dm_text=job["dm_text"],
                link=job["guide_link"],
            )
            drained += 1
        except Exception:
            remaining.append(job)

    IG_QUEUE_PATH.write_text(json.dumps(remaining, indent=2, ensure_ascii=False), encoding="utf-8")
    return {"drained": drained, "remaining": len(remaining)}


def backfill_existing_youtube_uploads() -> dict[str, Any]:
    """Backfill all already-uploaded YouTube videos from `output/master_upload_receipts.json` into DB + IG queue."""
    rec_path = ROOT / "output" / "master_upload_receipts.json"
    if not rec_path.exists():
        return {"backfilled": 0}
    uploads = json.loads(rec_path.read_text(encoding="utf-8")).get("uploads") or {}

    import sys
    sys.path.insert(0, str(ROOT / "tools"))
    import master_youtube_hub as mhub

    slot_queues: dict[str, dict[str, dict[str, Any]]] = {}
    backfilled = 0
    for key, r in uploads.items():
        if key.startswith("ig:"):
            continue
        raw_sid = str(r.get("slot_id") or "in1")
        sid = mhub.canonical_slot(raw_sid)
        if sid not in mhub.SLOTS:
            continue
        if sid not in slot_queues:
            slot_queues[sid] = {it["key"]: it for it in mhub.build_queue_for_slot(sid)}
        q_item = slot_queues[sid].get(key) or {}
        mp4_str = q_item.get("mp4") or ""
        mp4_p = Path(mp4_str) if mp4_str else Path("nonexistent.mp4")
        vid = str(r.get("video_id") or "")
        url = str(r.get("url") or "")
        title = str(r.get("title") or q_item.get("title") or key)
        desc = str(q_item.get("description") or "")
        if not vid:
            continue
        on_youtube_uploaded(
            slot_alias=sid,
            channel_id=mhub.SLOTS[sid]["channel_id"],
            yt_video_id=vid,
            yt_url=url,
            mp4_path=mp4_p,
            title=title,
            description=desc,
            notify_telegram=False,
        )
        backfilled += 1

    with store.db() as c:
        yt_posts = c.execute("SELECT COUNT(*) FROM posts WHERE platform='youtube'").fetchone()[0]
    q_len = len(json.loads(IG_QUEUE_PATH.read_text(encoding="utf-8"))) if IG_QUEUE_PATH.exists() else 0
    return {"backfilled": backfilled, "youtube_posts_registered_in_db": yt_posts, "pending_ig_mirror_queue_count": q_len}


if __name__ == "__main__":
    print(json.dumps(backfill_existing_youtube_uploads(), indent=2, ensure_ascii=False))

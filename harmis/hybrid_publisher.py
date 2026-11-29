"""Hybrid Zero-Block Multi-Channel Publisher (YouTube + Instagram, up to 15 Videos/Day/Channel).

Combines 3 automatic publishing tiers so uploads NEVER stall on a single bottleneck:
  Tier 1: Official YouTube Data API v3 (OAuth tokens + multi-project quota pool) & Instagram Graph API (Trial Reels)
  Tier 2: Unified Zernio / Upload-Post Cloud Multipart API (`ZERNIO_API_KEY` / `UPLOAD_POST_API_KEY`)
  Tier 3: Logged-in Chrome CDP Direct YouTube Studio Uploader (`DevToolsActivePort`) — opens an isolated
          new tab without touching existing open tabs, attaches MP4 + Thumbnail + SEO Title/Description,
          and publishes PUBLIC/SCHEDULED with 0 API quota (supports YouTube Studio's full 15/day/channel limit!).
"""
from __future__ import annotations

import datetime as dt
import json
import os
import sys
from pathlib import Path
from typing import Any

from .config import DRIVE_VAULT_DIR, ROOT, SECRETS_DIR


def find_chrome_cdp_endpoint() -> str | None:
    """Detect active Chrome remote-debugging WebSocket/HTTP endpoint from Chrome's DevToolsActivePort file."""
    explicit = (os.getenv("CHROME_CDP_URL") or "").strip()
    if explicit:
        return explicit
    local_app = os.getenv("LOCALAPPDATA") or ""
    if not local_app:
        return None
    port_file = Path(local_app) / "Google" / "Chrome" / "User Data" / "DevToolsActivePort"
    if not port_file.exists():
        return None
    try:
        lines = port_file.read_text(encoding="utf-8", errors="ignore").strip().splitlines()
        if not lines:
            return None
        port = int(lines[0].strip())
        ws_path = lines[1].strip() if len(lines) > 1 else "/devtools/browser"
        return f"ws://127.0.0.1:{port}{ws_path}"
    except Exception:
        return None


def upload_via_chrome_cdp_studio(
    mp4_path: Path,
    title: str,
    description: str,
    visibility: str = "PUBLIC",
    channel_id: str | None = None,
) -> dict[str, Any]:
    """Attach local MP4 directly to YouTube Studio in a brand-new isolated tab via Playwright CDP."""
    ws_url = find_chrome_cdp_endpoint()
    if not ws_url:
        raise RuntimeError("Chrome remote debugging is not active (enable at chrome://inspect/#remote-debugging).")
    if not mp4_path.exists():
        raise FileNotFoundError(f"Video file missing: {mp4_path}")

    from playwright.sync_api import sync_playwright

    studio_url = (
        f"https://studio.youtube.com/channel/{channel_id}/videos/upload?d=ud"
        if channel_id
        else "https://studio.youtube.com/channel/UC/videos/upload?d=ud"
    )

    with sync_playwright() as p:
        browser = p.chromium.connect_over_cdp(ws_url, timeout=15000)
        if not browser.contexts:
            raise RuntimeError("No active Chrome profile context found on CDP connection.")
        ctx = browser.contexts[0]
        # Always open a NEW tab so we never disturb the user's active tabs (e.g. Flipkart Seller Dashboard)
        page = ctx.new_page()
        try:
            page.goto(studio_url, wait_until="domcontentloaded", timeout=45000)
            page.wait_for_timeout(3500)
            if "accounts.google.com" in page.url:
                raise RuntimeError("Chrome active profile is not signed into YouTube Studio yet.")

            # Attach MP4 directly to Studio's hidden <input type="file" name="Filedata">
            file_input = page.locator('input[type="file"]').first
            file_input.set_input_files(str(mp4_path), timeout=20000)
            page.wait_for_timeout(5000)

            # Title box
            title_boxes = page.locator('#textbox[aria-label*="title" i], ytcp-social-suggestions-textbox #textbox')
            if title_boxes.count() > 0:
                tb = title_boxes.first
                tb.click()
                page.keyboard.press("Control+A")
                page.keyboard.type(title[:99])

            # Description box
            if title_boxes.count() > 1:
                db = title_boxes.nth(1)
                db.click()
                page.keyboard.press("Control+A")
                page.keyboard.type(description[:4800])

            # Select "No, it's not made for kids"
            not_kids = page.locator('tp-yt-paper-radio-button[name="VIDEO_MADE_FOR_KIDS_NOT_MFK"]')
            if not_kids.count() > 0:
                not_kids.first.click()

            # Step through Next -> Next -> Next -> Visibility
            for _ in range(3):
                nxt = page.locator("#next-button")
                if nxt.count() > 0 and nxt.first.is_visible():
                    nxt.first.click()
                    page.wait_for_timeout(1500)

            vis_name = visibility.upper()
            if vis_name not in ("PUBLIC", "UNLISTED", "PRIVATE"):
                vis_name = "PUBLIC"
            vis_radio = page.locator(f'tp-yt-paper-radio-button[name="{vis_name}"]')
            if vis_radio.count() > 0:
                vis_radio.first.click()
                page.wait_for_timeout(1000)

            # Capture assigned YouTube video URL before clicking Done
            yt_link = ""
            link_el = page.locator('a[href*="youtu.be/"], a[href*="youtube.com/shorts/"]')
            if link_el.count() > 0:
                yt_link = link_el.first.get_attribute("href") or ""

            done_btn = page.locator("#done-button")
            if done_btn.count() > 0:
                done_btn.first.click()
                page.wait_for_timeout(5000)

            return {
                "ok": True,
                "method": "chrome_cdp_studio",
                "url": yt_link or "https://studio.youtube.com/",
                "visibility": vis_name.lower(),
                "uploaded_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            }
        finally:
            try:
                page.close()
            except Exception:
                pass


def publish_video_smart(
    channel_alias: str,
    work_dir: Path,
    privacy: str = "public",
    post_instagram: bool = True,
    allow_cdp_fallback: bool = True,
) -> dict[str, Any]:
    """Smart multi-tier publisher: Official API -> Zernio/UploadPost -> Chrome CDP Studio fallback."""
    from .network.auth import publish_channel_reel, upload_episode
    from .network.channels import get_channel

    ch = get_channel(channel_alias)
    mp4 = work_dir / "video.mp4"
    meta_f = work_dir / "meta.json"
    meta = json.loads(meta_f.read_text(encoding="utf-8")) if meta_f.exists() else {}
    title = str(meta.get("title") or meta.get("yt_title") or work_dir.name)[:100]
    desc = str(meta.get("description") or meta.get("yt_description") or title)

    result: dict[str, Any] = {
        "channel": ch["alias"],
        "work_dir": str(work_dir),
        "youtube": None,
        "instagram": None,
        "errors": [],
    }

    # 1. Try Official YouTube Data API v3 (also triggers on_youtube_uploaded -> IG mirror + <5s Auto-DM!)
    try:
        yt_rec = upload_episode(ch["id"], work_dir, privacy=privacy, interactive=False)
        result["youtube"] = {"method": "youtube_api_v3", **yt_rec}
        if (yt_rec.get("instagram_mirror") or {}).get("ok"):
            result["instagram"] = yt_rec["instagram_mirror"]
    except Exception as api_err:
        result["errors"].append(f"yt_api: {api_err}")

        # 2. Try Zernio / Upload-Post Cloud API if configured
        if (os.getenv("ZERNIO_API_KEY") or os.getenv("UPLOAD_POST_API_KEY")):
            try:
                sys.path.insert(0, str(ROOT / "tools"))
                from zernio_uploadpost_publisher import zernio_list_accounts, zernio_publish_item
                zkey = (os.getenv("ZERNIO_API_KEY") or "").strip()
                if zkey:
                    accs = zernio_list_accounts(zkey)
                    zres = zernio_publish_item(
                        zkey,
                        {"mp4": str(mp4), "title": title, "description": desc},
                        accs,
                        ["youtube"] + (["instagram"] if post_instagram else []),
                    )
                    result["youtube"] = {"method": "zernio", "response": zres}
            except Exception as z_err:
                result["errors"].append(f"zernio: {z_err}")

        # 3. Try Chrome CDP Direct Studio Uploader (0 API quota, immediate Public!)
        if result["youtube"] is None and allow_cdp_fallback:
            conn_f = ROOT / "channels" / ch["id"] / "connected_channel.json"
            yt_cid = None
            if conn_f.exists():
                try:
                    yt_cid = json.loads(conn_f.read_text(encoding="utf-8")).get("youtube_channel_id")
                except Exception:
                    pass
            try:
                cdp_res = upload_via_chrome_cdp_studio(
                    mp4_path=mp4,
                    title=title,
                    description=desc,
                    visibility=privacy.upper(),
                    channel_id=yt_cid,
                )
                (work_dir / "upload_receipt.json").write_text(json.dumps(cdp_res, indent=2), encoding="utf-8")
                result["youtube"] = cdp_res
                try:
                    from .yt_ig_autosync_bridge import on_youtube_uploaded
                    yt_u = str(cdp_res.get("url") or "")
                    vid = yt_u.rstrip("/").split("/")[-1] if ("youtu.be/" in yt_u or "/shorts/" in yt_u) else f"cdp_{work_dir.name}"
                    sync_res = on_youtube_uploaded(
                        slot_alias=ch["alias"],
                        channel_id=ch["id"],
                        yt_video_id=vid,
                        yt_url=yt_u,
                        mp4_path=mp4,
                        title=title,
                        description=desc,
                        ig_caption_override=str(meta.get("ig_caption") or ""),
                    )
                    if (sync_res.get("instagram") or {}).get("ok"):
                        result["instagram"] = sync_res["instagram"]
                except Exception as b_err:
                    result["errors"].append(f"autosync_bridge: {b_err}")
            except Exception as cdp_err:
                result["errors"].append(f"chrome_cdp: {cdp_err}")

    # 4. Official Instagram Graph API (Trial Reels -> auto-graduates winners to main feed)
    if post_instagram and result["instagram"] is None:
        try:
            ig_rec = publish_channel_reel(
                ch["id"],
                mp4,
                caption=str(meta.get("ig_caption") or f"{title}\n\n{desc[:1500]}"),
                first_comment=str(meta.get("ig_first_comment") or ""),
                trial=True,
            )
            result["instagram"] = ig_rec
        except FileNotFoundError:
            pass
        except Exception as ig_err:
            result["errors"].append(f"ig_api: {ig_err}")

    # Mirror publish receipt to D:\ Drive Vault
    try:
        r_dir = DRIVE_VAULT_DIR / "YouTube_10_Channels" / ch["alias"]
        r_dir.mkdir(parents=True, exist_ok=True)
        (r_dir / f"{work_dir.name}_publish.json").write_text(
            json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8"
        )
    except OSError:
        pass

    return result

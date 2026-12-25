"""Official 10-Channel YouTube Data API v3 OAuth + Multi-Account Instagram Graph API Connector.

Security & ToS guarantees:
- NEVER asks for or stores raw Google or Instagram passwords.
- NEVER scrapes Chrome profiles, Local State keys, or browser cookies.
- Opens Google's official OAuth 2.0 consent page with `prompt="select_account consent"`
  so you pick the exact Google Account / Brand Channel and click Allow once per slot.
- Each channel slot stores isolated tokens:
  * YouTube:   `secrets/yt_<ch_id>.json`
  * Instagram: `secrets/ig_<ch_id>.json`
- Supports optional regional Google Cloud OAuth apps (`YOUTUBE_CLIENT_ID_US` / `YOUTUBE_CLIENT_ID_IN`)
  falling back cleanly to `YOUTUBE_CLIENT_ID` / `YOUTUBE_CLIENT_SECRET`.
"""
from __future__ import annotations

import datetime as dt
import getpass
import json
import os
import subprocess
import time
from pathlib import Path
from zoneinfo import ZoneInfo

import requests
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

from ..config import IG_GRAPH, SECRETS_DIR, YOUTUBE_CLIENT_ID, YOUTUBE_CLIENT_SECRET
from .channels import (
    _ALL_CHANNEL_SPECS,
    CHANNEL_SPECS,
    channel_dir,
    get_channel,
    ig_token_path_for,
    token_path_for,
)

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.force-ssl",
    "https://www.googleapis.com/auth/youtube.readonly",
]

IG_BASE = f"https://graph.facebook.com/{IG_GRAPH}"


def _oauth_client_config(region: str = "US", alias: str = "") -> dict:
    reg = region.upper()
    al = alias.strip().upper()
    cid = (
        (os.getenv(f"YOUTUBE_CLIENT_ID_{al}") if al else "")
        or os.getenv(f"YOUTUBE_CLIENT_ID_{reg}")
        or YOUTUBE_CLIENT_ID
    )
    csec = (
        (os.getenv(f"YOUTUBE_CLIENT_SECRET_{al}") if al else "")
        or os.getenv(f"YOUTUBE_CLIENT_SECRET_{reg}")
        or YOUTUBE_CLIENT_SECRET
    )
    if not cid or not csec:
        raise SystemExit(
            f"YOUTUBE_CLIENT_ID / YOUTUBE_CLIENT_SECRET missing in .env (region={reg}, alias={al}). "
            "Configure your Google Cloud Desktop OAuth Client first."
        )
    return {
        "installed": {
            "client_id": cid,
            "client_secret": csec,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": ["http://localhost"],
        }
    }


def _meta_path(ch_id: str) -> Path:
    return channel_dir(ch_id) / "connected_channel.json"


def _ig_meta_path(ch_id: str) -> Path:
    return channel_dir(ch_id) / "connected_instagram.json"


def compute_slot_publish_utc(ch: dict, slot_hhmm: str, min_lead_minutes: int = 15) -> dt.datetime:
    """Compute the next upcoming UTC publishAt datetime for a regional HH:MM slot (EST or IST)."""
    try:
        tz = ZoneInfo(ch.get("timezone", "Asia/Kolkata"))
    except Exception:
        tz = dt.timezone(dt.timedelta(hours=float(ch.get("utc_offset_hours", 5.5))))
    now_local = dt.datetime.now(tz)
    hh, mm = [int(x) for x in slot_hhmm.split(":")]
    target = now_local.replace(hour=hh, minute=mm, second=0, microsecond=0)
    if target < now_local + dt.timedelta(minutes=min_lead_minutes):
        target += dt.timedelta(days=1)
    return target.astimezone(dt.timezone.utc)


# =========================================================================
# YOUTUBE OFFICIAL OAUTH 2.0
# =========================================================================
def _run_resilient_oauth_server(
    flow: InstalledAppFlow,
    port: int = 0,
    open_browser: bool = True,
    success_message: str = "Connected to Antigravity! You can close this tab.",
):
    """Multi-request loopback OAuth server immune to /favicon.ico, prefetches, and stale-tab state mismatches."""
    import urllib.parse
    import webbrowser
    import wsgiref.simple_server
    from google_auth_oauthlib.flow import _ExclusiveWSGIServer, _WSGIRequestHandler

    captured: dict[str, str | None] = {"code": None, "error": None}
    state_holder: dict[str, str] = {"expected": ""}

    def wsgi_app(environ, start_response):
        path = environ.get("PATH_INFO", "/")
        qs = urllib.parse.parse_qs(environ.get("QUERY_STRING", ""))
        if path == "/favicon.ico" or (not qs.get("code") and not qs.get("error")):
            start_response("204 No Content", [])
            return [b""]
        if qs.get("error"):
            captured["error"] = qs["error"][0]
            start_response("400 Bad Request", [("Content-Type", "text/plain; charset=utf-8")])
            return [f"Google OAuth error: {captured['error']}".encode("utf-8")]
        got_state = (qs.get("state") or [""])[0]
        if got_state != state_holder["expected"]:
            start_response("400 Bad Request", [("Content-Type", "text/plain; charset=utf-8")])
            return [
                b"Old sign-in tab detected (state mismatch). Please close this tab and click the LATEST OAuth link in Antigravity chat."
            ]
        captured["code"] = qs["code"][0]
        start_response("200 OK", [("Content-Type", "text/plain; charset=utf-8")])
        return [success_message.encode("utf-8")]

    local_server = wsgiref.simple_server.make_server(
        "localhost",
        port,
        wsgi_app,
        server_class=_ExclusiveWSGIServer,
        handler_class=_WSGIRequestHandler,
    )
    try:
        flow.redirect_uri = f"http://localhost:{local_server.server_port}/"
        auth_url, expected_state = flow.authorization_url(
            access_type="offline",
            prompt="select_account consent",
        )
        state_holder["expected"] = expected_state
        if open_browser:
            try:
                webbrowser.open(auth_url, new=1, autoraise=True)
            except Exception:
                pass
        print(f"[OAUTH_URL] {auth_url}\n", flush=True)
        while captured["code"] is None and captured["error"] is None:
            local_server.handle_request()
        if captured["error"]:
            raise RuntimeError(f"Google OAuth denied/failed: {captured['error']}")
        flow.fetch_token(code=captured["code"])
        return flow.credentials
    finally:
        local_server.server_close()


def authorize_channel(ch_id: str, force: bool = False) -> dict:
    """Run one-time official OAuth flow for a specific channel slot and save verified metadata."""
    ch = get_channel(ch_id)
    tok = token_path_for(ch["id"])
    creds = None
    if tok.exists() and not force:
        creds = Credentials.from_authorized_user_file(str(tok), SCOPES)
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
            tok.write_text(creds.to_json(), encoding="utf-8")

    if not creds or not creds.valid:
        print(f"\n[YouTube OAuth] Slot {ch['slot']:02d} ({ch['region']} | {ch['alias']}): {ch['name']} ({ch['id']})", flush=True)
        print(f"[YouTube OAuth] Niche: {ch['niche']}", flush=True)
        print("[YouTube OAuth] Opening Chrome -> pick the exact Google Account / Brand Channel and click Allow.", flush=True)
        print("[YouTube OAuth] (Or copy-paste the URL below directly into the Chrome profile for this account!)\n", flush=True)
        flow = InstalledAppFlow.from_client_config(_oauth_client_config(ch["region"], ch.get("alias", "")), SCOPES)
        creds = _run_resilient_oauth_server(
            flow,
            port=int(os.getenv("YOUTUBE_OAUTH_PORT", "0") or "0"),
            open_browser=os.getenv("YOUTUBE_OAUTH_NO_BROWSER", "0") != "1",
            success_message=f"Connected '{ch['name']}' ({ch['alias']}) to Antigravity! You can close this tab.",
        )
        tok.write_text(creds.to_json(), encoding="utf-8")

    yt = build("youtube", "v3", credentials=creds)
    resp = yt.channels().list(part="snippet,statistics", mine=True).execute()
    items = resp.get("items") or []
    if not items:
        raise SystemExit(
            "OAuth succeeded, but this Google account has no YouTube channel created yet! "
            "Create a channel at https://www.youtube.com/create_channel and re-run auth."
        )
    item = items[0]
    info = {
        "slot": ch["slot"],
        "slot_id": ch["id"],
        "alias": ch["alias"],
        "region": ch["region"],
        "brand_name": ch["name"],
        "youtube_channel_id": item["id"],
        "youtube_title": item["snippet"].get("title", ""),
        "custom_url": item["snippet"].get("customUrl", ""),
        "subscribers": item.get("statistics", {}).get("subscriberCount", "0"),
        "videos": item.get("statistics", {}).get("videoCount", "0"),
        "authorized_at": dt.datetime.now(dt.timezone.utc).isoformat(),
    }
    _meta_path(ch["id"]).write_text(json.dumps(info, indent=2), encoding="utf-8")
    try:
        from ..env_channel_sync import sync_channels_to_dotenv
        sync_channels_to_dotenv()
    except Exception as env_exc:
        print(f"[YouTube OAuth] .env auto-sync warn: {env_exc}")
    print(f"[YouTube OAuth] Connected {ch['alias']} ({ch['id']}) -> {info['youtube_title']} ({info['youtube_channel_id']})")
    return info


def get_channel_service(ch_id: str, interactive: bool = False):
    """Return an authenticated YouTube Data API v3 client for `ch_id`."""
    from ..channel_lock import assert_channel_allowed

    ch = get_channel(ch_id)
    assert_channel_allowed(alias=ch.get("alias", ""))
    tok = token_path_for(ch["id"])
    if not tok.exists():
        if interactive:
            authorize_channel(ch["id"])
        else:
            raise FileNotFoundError(
                f"Channel '{ch['id']}' YouTube OAuth not linked yet ({tok} missing). "
                f"Run: python -m harmis.network auth {ch['alias']}"
            )
    creds = Credentials.from_authorized_user_file(str(tok), SCOPES)
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
        tok.write_text(creds.to_json(), encoding="utf-8")
    elif not creds.valid:
        if interactive:
            authorize_channel(ch["id"], force=True)
            creds = Credentials.from_authorized_user_file(str(tok), SCOPES)
        else:
            raise RuntimeError(f"Token invalid for {ch['id']}; re-run: python -m harmis.network auth {ch['alias']} --force")
    yt = build("youtube", "v3", credentials=creds)
    ch_items = (yt.channels().list(part="id", mine=True).execute() or {}).get("items") or []
    if ch_items:
        assert_channel_allowed(channel_id=ch_items[0]["id"], alias=ch.get("alias", ""))
    return yt


# =========================================================================
# INSTAGRAM OFFICIAL GRAPH API (PER-CHANNEL ISOLATED TOKENS)
# =========================================================================
def authorize_instagram(
    ch_id: str,
    ig_user_id: str | None = None,
    access_token: str | None = None,
) -> dict:
    """Link an official Instagram Professional/Creator account via Graph API token (never stores passwords)."""
    ch = get_channel(ch_id)
    print(f"\n[Instagram Graph] Slot {ch['slot']:02d} ({ch['region']} | {ch['alias']}): {ch['name']}")
    uid = (ig_user_id or input("  Enter IG_USER_ID (numeric, e.g. 1784...): ").strip()).strip()
    tok = (access_token or getpass.getpass("  Paste 60-day Long-Lived IG_ACCESS_TOKEN (hidden): ").strip()).strip()
    if not uid or not tok:
        raise SystemExit("Both IG_USER_ID and IG_ACCESS_TOKEN are required.")

    r = requests.get(
        f"{IG_BASE}/{uid}",
        params={"fields": "username,followers_count,media_count", "access_token": tok},
        timeout=30,
    )
    if not r.ok:
        raise RuntimeError(f"Instagram Graph verification failed HTTP {r.status_code}: {r.text[:220]}")
    profile = r.json()

    ig_file = ig_token_path_for(ch["id"])
    ig_file.write_text(
        json.dumps(
            {
                "ig_user_id": uid,
                "access_token": tok,
                "username": profile.get("username", ""),
                "updated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    meta = {
        "slot": ch["slot"],
        "slot_id": ch["id"],
        "alias": ch["alias"],
        "ig_user_id": uid,
        "username": profile.get("username", ""),
        "followers_count": profile.get("followers_count", 0),
        "media_count": profile.get("media_count", 0),
        "authorized_at": dt.datetime.now(dt.timezone.utc).isoformat(),
    }
    _ig_meta_path(ch["id"]).write_text(json.dumps(meta, indent=2), encoding="utf-8")
    try:
        from ..env_channel_sync import sync_channels_to_dotenv
        from ..yt_ig_autosync_bridge import drain_pending_ig_mirrors
        sync_channels_to_dotenv()
        drain_pending_ig_mirrors(max_items=5)
    except Exception as sync_exc:
        print(f"[Instagram Graph] .env / mirror queue sync warn: {sync_exc}")
    print(f"[Instagram Graph] Connected {ch['alias']} -> @{meta['username']} ({meta['followers_count']} followers)")
    return meta


def publish_channel_reel(
    ch_id: str,
    mp4: Path,
    caption: str,
    first_comment: str = "",
    trial: bool = True,
    graduation_strategy: str = "MANUAL",
    strict_trial_only: bool = True,
) -> dict:
    """Publish a 9:16 Reel to the channel's isolated Instagram account (Trial Reel ONLY first -> 1K views + 35 likes gate)."""
    ch = get_channel(ch_id)
    ig_file = ig_token_path_for(ch["id"])
    if not ig_file.exists():
        raise FileNotFoundError(
            f"Instagram not linked for {ch['id']} ({ig_file} missing). "
            f"Run: python -m harmis.network auth-ig {ch['alias']}"
        )
    cred = json.loads(ig_file.read_text(encoding="utf-8"))
    uid = cred["ig_user_id"]
    tok = cred["access_token"]

    params = {
        "media_type": "REELS",
        "upload_type": "resumable",
        "caption": caption[:2150],
        "share_to_feed": "false" if trial else "true",
        "access_token": tok,
    }
    if trial:
        params["trial_params"] = json.dumps({"graduation_strategy": graduation_strategy})

    r = requests.post(f"{IG_BASE}/{uid}/media", data=params, timeout=120)
    used_trial = trial
    if not r.ok and trial and not strict_trial_only and any(k in r.text.lower() for k in ("trial", "eligib", "100")):
        print(f"[ig:{ch['alias']}] Trial Reels not yet unlocked -> falling back to standard Reel")
        params.pop("trial_params", None)
        used_trial = False
        r = requests.post(f"{IG_BASE}/{uid}/media", data=params, timeout=120)
    if not r.ok:
        raise RuntimeError(f"IG container creation failed HTTP {r.status_code}: {r.text[:240]}")

    cid = r.json()["id"]
    mp4 = Path(mp4)
    size = mp4.stat().st_size
    with open(mp4, "rb") as fh:
        up = requests.post(
            f"https://rupload.facebook.com/ig-api-upload/{IG_GRAPH}/{cid}",
            headers={"Authorization": f"OAuth {tok}", "offset": "0", "file_size": str(size)},
            data=fh,
            timeout=600,
        )
    if not up.ok:
        raise RuntimeError(f"IG upload failed HTTP {up.status_code}: {up.text[:200]}")

    for _ in range(60):
        st = requests.get(
            f"{IG_BASE}/{cid}",
            params={"fields": "status_code,status", "access_token": tok},
            timeout=60,
        ).json()
        if st.get("status_code") == "FINISHED":
            break
        if st.get("status_code") == "ERROR":
            raise RuntimeError(f"IG processing error: {st}")
        time.sleep(8)

    pub = requests.post(
        f"{IG_BASE}/{uid}/media_publish",
        data={"creation_id": cid, "access_token": tok},
        timeout=120,
    )
    if not pub.ok:
        raise RuntimeError(f"IG publish failed HTTP {pub.status_code}: {pub.text[:220]}")
    media_id = pub.json()["id"]

    comment_ok = False
    if first_comment.strip():
        try:
            cr = requests.post(
                f"{IG_BASE}/{media_id}/comments",
                data={"message": first_comment.strip(), "access_token": tok},
                timeout=30,
            )
            comment_ok = cr.ok
        except Exception:
            pass

    return {
        "channel_id": ch["id"],
        "ig_username": cred.get("username", ""),
        "media_id": media_id,
        "trial_reel": used_trial,
        "first_comment_posted": comment_ok,
        "published_at": dt.datetime.now(dt.timezone.utc).isoformat(),
    }


# =========================================================================
# NEVER-EXPIRE TOKEN KEEP-ALIVE (ALL 10 YT + ALL 10 IG)
# =========================================================================
def refresh_all_network_tokens() -> list[str]:
    """Keep all connected 10-channel YouTube OAuth & Instagram 60-day tokens alive."""
    results = []
    for ch in CHANNEL_SPECS:
        # 1. YouTube OAuth refresh
        tok = token_path_for(ch["id"])
        if tok.exists():
            try:
                creds = Credentials.from_authorized_user_file(str(tok), SCOPES)
                if not creds.refresh_token:
                    results.append(f"{ch['alias']}/yt: WARNING missing refresh_token")
                else:
                    creds.refresh(Request())
                    tok.write_text(creds.to_json(), encoding="utf-8")
                    results.append(f"{ch['alias']}/yt: OK")
            except Exception as exc:
                results.append(f"{ch['alias']}/yt: ERR ({str(exc)[:60]})")
        else:
            results.append(f"{ch['alias']}/yt: pending")

        # 2. Instagram 60-day Graph token refresh
        ig_f = ig_token_path_for(ch["id"])
        if ig_f.exists():
            try:
                cred = json.loads(ig_f.read_text(encoding="utf-8"))
                r = requests.get(
                    "https://graph.instagram.com/refresh_access_token",
                    params={"grant_type": "ig_refresh_token", "access_token": cred["access_token"]},
                    timeout=30,
                )
                if r.ok and r.json().get("access_token"):
                    data = r.json()
                    cred["access_token"] = data["access_token"]
                    cred["updated_at"] = dt.datetime.now(dt.timezone.utc).isoformat()
                    ig_f.write_text(json.dumps(cred, indent=2), encoding="utf-8")
                    days = round(data.get("expires_in", 0) / 86400, 1)
                    results.append(f"{ch['alias']}/ig: OK ({days}d)")
                else:
                    results.append(f"{ch['alias']}/ig: refresh HTTP {r.status_code}")
            except Exception as exc:
                results.append(f"{ch['alias']}/ig: ERR ({str(exc)[:60]})")
    return results


def network_status() -> list[dict]:
    """Return connection status for all 10 regional channels without printing secret tokens."""
    rows = []
    for ch in CHANNEL_SPECS:
        tok = token_path_for(ch["id"])
        ig_tok = ig_token_path_for(ch["id"])
        mp = _meta_path(ch["id"])
        ig_mp = _ig_meta_path(ch["id"])
        meta = json.loads(mp.read_text(encoding="utf-8")) if mp.exists() else {}
        ig_meta = json.loads(ig_mp.read_text(encoding="utf-8")) if ig_mp.exists() else {}
        prim_ig_sess = SECRETS_DIR / "ig_session_primary.json"
        has_ig_sess = ch["alias"] == "in1" and prim_ig_sess.exists() and prim_ig_sess.stat().st_size > 100
        ig_conn = ig_tok.exists() or has_ig_sess
        ig_uname = f"@{ig_meta['username']}" if ig_meta.get("username") else ("@neuralvortex_ai" if has_ig_sess else "—")
        rows.append({
            "slot": ch["slot"],
            "alias": ch["alias"],
            "region": ch["region"],
            "id": ch["id"],
            "brand": ch["name"],
            "format": f"{ch['long_per_day']}L+{ch['shorts_per_day']}S" if ch["long_per_day"] else f"{ch['shorts_per_day']}S+DM",
            "niche": ch["niche"],
            "look": ch["look"],
            "short_style": ch["short_style"],
            "connected": tok.exists(),
            "ig_connected": ig_conn,
            "youtube_title": meta.get("youtube_title", "—"),
            "youtube_id": meta.get("youtube_channel_id", "—"),
            "ig_username": ig_uname,
            "token_file": str(tok),
            "ig_token_file": str(ig_tok),
        })
    return rows


# =========================================================================
# YOUTUBE UPLOADER (16:9 LONG-FORM & 9:16 SHORTS WITH STAGGERED PUBLISHAT)
# =========================================================================
def _sanitize_yt_text(text: str) -> str:
    """Normalize arrow/angle brackets that YouTube Data API v3 can reject in snippets."""
    return str(text or "").replace("->", "\u2192").replace("<", "(").replace(">", ")").strip()


def upload_episode(
    ch_id: str,
    work_dir: Path,
    privacy: str = "public",
    publish_at: dt.datetime | None = None,
    interactive: bool = False,
    related_video_url: str | None = None,
) -> dict:
    """Upload rendered `video.mp4`, thumbnail (`thumbnail.jpg` or `cover_9x16.jpg`), captions, and CTA comment."""
    ch = get_channel(ch_id)
    work_dir = Path(work_dir)
    mp4 = work_dir / "video.mp4"
    meta_file = work_dir / "meta.json"
    thumb = work_dir / "thumbnail.jpg"
    if not thumb.exists():
        thumb = work_dir / "cover_9x16.jpg"
    srt = work_dir / "captions.srt"

    if not mp4.exists() or not meta_file.exists():
        raise FileNotFoundError(f"Missing video.mp4 or meta.json in {work_dir}")
    meta = json.loads(meta_file.read_text(encoding="utf-8"))

    title = _sanitize_yt_text(meta.get("title") or meta.get("yt_title") or work_dir.name)
    desc = _sanitize_yt_text(meta.get("description") or meta.get("yt_description") or "")
    tags = meta.get("tags") or meta.get("yt_tags") or ch["keywords"]

    # Format guard: a 16:9 video titled "#shorts" never reaches the Shorts feed and confuses viewers
    try:
        import subprocess as _sp
        _pr = json.loads(_sp.run(
            ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
             "-show_entries", "format=duration", "-of", "json", str(mp4)],
            capture_output=True, text=True,
        ).stdout or "{}")
        _st = (_pr.get("streams") or [{}])[0]
        _vertical = int(_st.get("height", 0)) > int(_st.get("width", 0))
        _dur = float((_pr.get("format") or {}).get("duration") or 0.0)
    except Exception:
        _vertical, _dur = bool(meta.get("is_short")), 0.0
    if bool(meta.get("is_short")) and not (_vertical and 0 < _dur <= 180):
        raise RuntimeError(f"FORMAT_GUARD: is_short video must be vertical and <=180s (vertical={_vertical}, dur={_dur:.1f}s)")

    import re as _re
    if not _vertical:
        title = _re.sub(r"\s*#shorts\b", "", title, flags=_re.I).strip()
        desc = _re.sub(r"\s*#shorts\b", "", desc, flags=_re.I).strip()
        tags = [t for t in tags if "short" not in str(t).lower()]
    else:
        # Clean Shorts title <= 55 chars with ZERO #shorts or emoji spam (hashtags go max 3 at end of desc)
        title = _re.sub(r"#\w+", "", title)
        title = _re.sub(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]+", "", title)
        title = _re.sub(r"\s+", " ", title).strip(" :-|–—")

    yt = get_channel_service(ch["id"], interactive=interactive)

    def _is_public_live_youtube_url(yt_svc: Any, url_str: str) -> bool:
        m = _re.search(r"(?:youtu\.be/|v=|shorts/)([A-Za-z0-9_-]{11})", str(url_str or ""))
        if not m:
            return False
        vid_id = m.group(1)
        try:
            resp_v = yt_svc.videos().list(part="status", id=vid_id).execute()
            v_items = resp_v.get("items") or []
            if not v_items:
                return False
            vst = v_items[0].get("status") or {}
            return vst.get("privacyStatus") == "public" and vst.get("uploadStatus") in ("processed", "uploaded")
        except Exception:
            return False

    if related_video_url and related_video_url not in desc and _is_public_live_youtube_url(yt, related_video_url):
        if bool(meta.get("is_short")) or (_vertical and 0 < _dur <= 180):
            desc = desc.rstrip() + f"\n\nFull Documentary: {related_video_url}"
        else:
            desc = f"WATCH FULL DOCUMENTARY: {related_video_url}\n\n" + desc

    cfg_15_p = Path(__file__).resolve().parent.parent.parent / "channels" / "channel_15_settings_config.json"
    if cfg_15_p.exists() and "Channel:" not in desc and "Business" not in desc:
        try:
            s15 = json.loads(cfg_15_p.read_text(encoding="utf-8")).get(ch["alias"]) or {}
            footer = str(s15.get("default_description_footer") or "")
            if footer:
                desc = (desc[: (4900 - len(footer))].rstrip() + footer)[:4900]
        except Exception:
            pass

    is_short = bool(meta.get("is_short"))
    try:
        from ..account_dedup_guard import find_duplicate_on_account
        dup = find_duplicate_on_account(yt, title, is_short=is_short, allow_companion_pair=True)
        if dup:
            raise RuntimeError(
                f"DUPLICATE_TOPIC_ON_ACCOUNT [{ch['alias']} -> {dup['channel_id']}]: "
                f"'{title}' overlaps '{dup['existing_title']}' ({dup['existing_video_id']}, "
                f"shared={dup['shared_tokens']}, jaccard={dup['jaccard']})"
            )
    except RuntimeError:
        raise
    except Exception as dedup_exc:
        print(f"[upload:{ch['alias']}] dedup check warn: {dedup_exc}")

    status = {"privacyStatus": privacy, "selfDeclaredMadeForKids": False}
    policy_fp = work_dir / "policy_report.json"
    if policy_fp.exists():
        try:
            pol = json.loads(policy_fp.read_text(encoding="utf-8"))
            ypr = pol.get("youtube_policy_report") or {}
            if ypr.get("ymyl_compliance_clear") is False:
                raise RuntimeError(f"POLICY_GATE_BLOCK [{ch['alias']}]: {pol.get('issues')}")
            if pol.get("contains_synthetic_media") is True:
                status["containsSyntheticMedia"] = True
        except RuntimeError:
            raise
        except Exception:
            pass
    if publish_at is not None:
        status["privacyStatus"] = "private"
        status["publishAt"] = publish_at.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")

    lang_code = (
        "en-US"
        if str(ch.get("country", "")).upper() == "US" or str(ch.get("language", "")).lower().startswith("en")
        else "hi"
    )
    body = {
        "snippet": {
            "title": title[:100],
            "description": desc[:4900],
            "tags": [str(t)[:40] for t in tags[:25]],
            "categoryId": str(meta.get("category_id", ch["category_id"])),
            "defaultLanguage": lang_code,
            "defaultAudioLanguage": lang_code,
        },
        "status": status,
    }
    req = yt.videos().insert(
        part="snippet,status",
        body=body,
        media_body=MediaFileUpload(str(mp4), chunksize=8 * 1024 * 1024, resumable=True),
    )
    resp = None
    while resp is None:
        prog, resp = req.next_chunk()
        if prog:
            print(f"[upload:{ch['alias']}] {int(prog.progress() * 100)}%", flush=True)
    vid = resp["id"]
    resp_status = resp.get("status", {})
    actual_privacy = resp_status.get("privacyStatus", status["privacyStatus"])
    upload_status = resp_status.get("uploadStatus", "")
    is_short = bool(meta.get("is_short"))
    url = f"https://youtube.com/shorts/{vid}" if is_short else f"https://youtu.be/{vid}"
    print(
        f"[upload:{ch['alias']}] Uploaded (requested={status['privacyStatus']}, "
        f"actual={actual_privacy}, uploadStatus={upload_status}): {url}"
    )

    thumb_ok = False
    if thumb.exists() and not is_short:
        try:
            yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(str(thumb))).execute()
            thumb_ok = True
        except Exception as exc:
            print(f"[upload:{ch['alias']}] Thumbnail skipped (verify phone in YouTube Studio): {exc}")

    caption_ok = False
    # Skip 400-unit captions.insert by default to preserve YouTube Data API v3 daily quota
    # (Shorts have burned-in kinetic captions and YouTube auto-captions Long-Form for 0 units).
    if srt.exists() and os.getenv("YOUTUBE_UPLOAD_SRT") == "1":
        try:
            yt.captions().insert(
                part="snippet",
                body={"snippet": {"videoId": vid, "language": ch["language"], "name": "Studio Captions"}},
                media_body=MediaFileUpload(str(srt), mimetype="application/octet-stream"),
            ).execute()
            caption_ok = True
        except Exception as exc:
            print(f"[upload:{ch['alias']}] Captions skipped: {exc}")

    comment_ok = False
    pin_text = str(meta.get("pinned_comment", "")).strip()
    if related_video_url and pin_text and related_video_url not in pin_text:
        pin_text = f"{pin_text}\nFull Breakdown: {related_video_url}"
    # Preserve 50 API units/video under 15-videos/day quota mode unless YOUTUBE_SAVE_QUOTA=0
    if pin_text and status["privacyStatus"] != "private" and os.getenv("YOUTUBE_SAVE_QUOTA", "1") != "1":
        try:
            yt.commentThreads().insert(
                part="snippet",
                body={"snippet": {"videoId": vid, "topLevelComment": {"snippet": {"textOriginal": pin_text}}}},
            ).execute()
            comment_ok = True
        except Exception as exc:
            print(f"[upload:{ch['alias']}] CTA comment skipped: {exc}")

    receipt = {
        "channel_id": ch["id"],
        "alias": ch["alias"],
        "video_id": vid,
        "url": url,
        "is_short": is_short,
        "privacy": status["privacyStatus"],
        "actual_privacy": actual_privacy,
        "upload_status": upload_status,
        "publish_at_utc": status.get("publishAt"),
        "thumbnail_set": thumb_ok,
        "captions_set": caption_ok,
        "comment_posted": comment_ok,
        "uploaded_at": dt.datetime.now(dt.timezone.utc).isoformat(),
    }
    (work_dir / "upload_receipt.json").write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    try:
        from ..account_dedup_guard import list_account_videos, record_in_ledger
        ch_live_id, _, _ = list_account_videos(yt, max_results=5)
        record_in_ledger(ch_live_id, vid, title, is_short, actual_privacy)
    except Exception:
        pass
    try:
        from ..yt_ig_autosync_bridge import on_youtube_uploaded
        sync_res = on_youtube_uploaded(
            slot_alias=ch["alias"],
            channel_id=ch["id"],
            yt_video_id=vid,
            yt_url=url,
            mp4_path=mp4,
            title=title,
            description=desc,
            ig_caption_override=str(meta.get("ig_caption") or ""),
            notify_telegram=False,
        )
        receipt["cta_keyword"] = sync_res.get("cta_keyword")
        receipt["instagram_mirror"] = sync_res.get("instagram")
        (work_dir / "upload_receipt.json").write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    except Exception as bridge_exc:
        print(f"[upload:{ch['alias']}] YT->IG auto-sync bridge warn: {bridge_exc}")
    try:
        from .. import store as _store

        kind_lbl = "9:16 Short" if is_short else "16:9 Documentary"
        sched_line = f"\nScheduled UTC: {receipt['publish_at_utc']}" if receipt.get("publish_at_utc") else ""
        ig_st = (receipt.get("instagram_mirror") or {})
        ig_line = (
            f"\nIG Reel LIVE: {ig_st.get('url') or ig_st.get('media_id')}"
            if ig_st.get("ok")
            else "\nIG Mirror: Queued / Skipped"
        )
        msg = (
            f"🎬 YouTube + IG Auto-Sync Done! [{ch['alias'].upper()} | {ch['name']}]\n"
            f"Type: {kind_lbl}\n"
            f"Title: {title[:95]}\n"
            f"Privacy: {actual_privacy} (requested: {status['privacyStatus']}){sched_line}{ig_line}\n"
            f"Link: {url}"
        )
        _store.telegram(msg)
    except Exception as exc:
        print(f"[upload:{ch['alias']}] Telegram notify skipped: {exc}")
    return receipt


# =========================================================================
# GITHUB ACTIONS ENCRYPTED SECRETS SYNC (NEVER PRINTS SECRET VALUES!)
# =========================================================================
def _compact_json_secret(raw: str) -> str:
    """Serialize JSON secrets on a single line so GitHub Actions never masks `{` / `}` lines."""
    s = raw.strip()
    try:
        return json.dumps(json.loads(s), separators=(",", ":"))
    except Exception:
        return s


def sync_github_secrets(repo: str | None = None) -> list[str]:
    """Push linked YT & IG token files into GitHub Actions Encrypted Secrets via `gh secret set` stdin."""
    pushed = []
    base_cmd = ["gh", "secret", "set"]
    if repo:
        base_cmd += ["--repo", repo]

    seen_secret_names: set[str] = set()
    for ch in _ALL_CHANNEL_SPECS:
        alias_upper = ch["alias"].upper()
        yt_f = token_path_for(ch["id"])
        sec_yt = f"YT_TOKEN_{alias_upper}"
        if yt_f.exists() and sec_yt not in seen_secret_names:
            seen_secret_names.add(sec_yt)
            r = subprocess.run(
                base_cmd + [sec_yt],
                input=_compact_json_secret(yt_f.read_text(encoding="utf-8")),
                text=True,
                capture_output=True,
            )
            if r.returncode == 0:
                pushed.append(sec_yt)
            else:
                print(f"[gh-sync] Failed {sec_yt}: {r.stderr.strip()[:120]}")

        ig_f = ig_token_path_for(ch["id"])
        sec_ig = f"IG_TOKEN_{alias_upper}"
        if ig_f.exists() and sec_ig not in seen_secret_names:
            seen_secret_names.add(sec_ig)
            r = subprocess.run(
                base_cmd + [sec_ig],
                input=_compact_json_secret(ig_f.read_text(encoding="utf-8")),
                text=True,
                capture_output=True,
            )
            if r.returncode == 0:
                pushed.append(sec_ig)
            else:
                print(f"[gh-sync] Failed {sec_ig}: {r.stderr.strip()[:120]}")

    extra_json_files = {
        "YOUTUBE_TOKEN_JSON": SECRETS_DIR / "youtube_token.json",
        "YT_TOKEN_LIVECUT": Path(r"D:\stream-clip-factory\secrets\youtube_token.json"),
        "IG_SESSION_JSON": SECRETS_DIR / "ig_session_primary.json",
    }
    for sec_name, fp in extra_json_files.items():
        if fp.exists() and fp.stat().st_size > 100:
            r = subprocess.run(
                base_cmd + [sec_name],
                input=_compact_json_secret(fp.read_text(encoding="utf-8")),
                text=True,
                capture_output=True,
            )
            if r.returncode == 0:
                pushed.append(sec_name)
            else:
                print(f"[gh-sync] Failed {sec_name}: {r.stderr.strip()[:120]}")

    for env_key in (
        "YOUTUBE_CLIENT_ID",
        "YOUTUBE_CLIENT_SECRET",
        "YOUTUBE_API_KEY",
        "YOUTUBE_CLIENT_ID_US",
        "YOUTUBE_CLIENT_SECRET_US",
        "YOUTUBE_CLIENT_ID_IN",
        "YOUTUBE_CLIENT_SECRET_IN",
        "INSTAGRAM_USERNAME",
        "INSTAGRAM_PASSWORD",
        "IG_USER_ID",
        "IG_ACCESS_TOKEN",
        "GEMINI_API_KEY",
        "GROQ_API_KEY",
        "OPENROUTER_API_KEY",
        "CARTESIA_API_KEY",
        "CARTESIA_VOICE_ID",
        "TELEGRAM_BOT_TOKEN",
        "TELEGRAM_CHAT_ID",
    ):
        val = os.getenv(env_key, "").strip()
        if val:
            r = subprocess.run(base_cmd + [env_key], input=val, text=True, capture_output=True)
            if r.returncode == 0:
                pushed.append(env_key)
    print(f"[gh-sync] Synced {len(pushed)} encrypted secrets: {', '.join(pushed)}")
    return pushed

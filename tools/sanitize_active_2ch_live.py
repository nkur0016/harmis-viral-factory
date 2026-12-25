#!/usr/bin/env python3
"""Cloud Live Metadata & Spam-Footprint Sanitizer for ONLY the 2 active channels.

Runs via workflow_dispatch on GitHub Actions using YT_TOKEN_US1 and YT_TOKEN_IN1 only.
Outputs ONLY non-secret summary JSON (zero tokens, zero client secrets).
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
from pathlib import Path
from typing import Any

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

REPORT_OUT = Path("output/sanitizer_live_report.json")
YT_LINK_RE = re.compile(
    r"https?://(?:www\.|m\.)?(?:youtube\.com/(?:watch\?[^\s]*v=|shorts/)|youtu\.be/)([A-Za-z0-9_-]{11})",
    re.I,
)
DIVIDER_RE = re.compile(r"[━─═▬■▪]{3,}")
WRONG_CH1_HANDLE_RE = re.compile(r"@AncientHumanLab(?!-d6r)\b", re.I)

CH1_ID = "UCxrDLzcim9lzFuFF_F3Bjbw"
CH1_BIO = "Ancient Human Lab (@AncientHumanLab-d6r) — Human biology, survival physiology, and evolutionary anatomy."
CH1_BANNED = ("instagram.com/neuralvortex_ai", "nkur0016.github.io/vault", "nkur0012@gmail.com")
CH1_OLD_FOOTER_RE = re.compile(
    r"(?:channel\s*:\s*ancient\s+human\s+lab|business(?:\s*&\s*academic)?\s+inquiries\s*:|contact\.ancienthuman(?:lab)?@proton\.me)",
    re.I,
)

CH2_ID = "UC1KiVEq_2by7V091FpUNBbA"
CH2_CONTACT = "Channel: NeuralVortex AI (@neuralvortex_ai) | Inquiries: contact.neuralvortexai@proton.me"
CH2_BANNED = ("nkur0016.github.io/vault", "nkur0012@gmail.com", "@ancienthumanlab", "ancient human lab")
CH2_OLD_EMAIL_RE = re.compile(r"contact\.neuralvortex@proton\.me", re.I)


def _check_links(yt: Any, video_ids: set[str]) -> dict[str, bool]:
    avail: dict[str, bool] = {vid: False for vid in video_ids}
    ids = sorted(video_ids)
    for i in range(0, len(ids), 50):
        resp = yt.videos().list(part="status", id=",".join(ids[i : i + 50])).execute()
        for it in resp.get("items") or []:
            st = it.get("status") or {}
            avail[it["id"]] = st.get("privacyStatus") == "public" and st.get("uploadStatus") not in ("rejected", "failed")
    return avail


def _fetch_public_videos(yt: Any, ch: dict[str, Any]) -> tuple[int, list[dict[str, Any]]]:
    uploads_pl = ((ch.get("contentDetails") or {}).get("relatedPlaylists") or {}).get("uploads")
    all_ids: list[str] = []
    if uploads_pl:
        pt = None
        while True:
            pl = yt.playlistItems().list(part="contentDetails", playlistId=uploads_pl, maxResults=50, pageToken=pt).execute()
            all_ids.extend(it["contentDetails"]["videoId"] for it in pl.get("items") or [])
            pt = pl.get("nextPageToken")
            if not pt:
                break
    vids: list[dict[str, Any]] = []
    for i in range(0, len(all_ids), 50):
        resp = yt.videos().list(part="snippet,status", id=",".join(all_ids[i : i + 50])).execute()
        vids.extend(resp.get("items") or [])
    pub = [v for v in vids if (v.get("status") or {}).get("privacyStatus") == "public"]
    return len(vids), pub


def _build_service(token_path: Path, expected_cid: str) -> tuple[Any | None, dict[str, Any] | None, dict[str, Any]]:
    if not token_path.exists() or token_path.stat().st_size < 20:
        return None, None, {"oauth_status": "FAIL_MISSING_SECRET"}
    try:
        raw = json.loads(token_path.read_text(encoding="utf-8"))
        raw.setdefault("token_uri", "https://oauth2.googleapis.com/token")
        if not raw.get("client_id") or not raw.get("client_secret"):
            raw["client_id"] = raw.get("client_id") or os.getenv("YOUTUBE_CLIENT_ID", "")
            raw["client_secret"] = raw.get("client_secret") or os.getenv("YOUTUBE_CLIENT_SECRET", "")
        creds = Credentials.from_authorized_user_info(raw)
        if not creds.refresh_token:
            return None, None, {"oauth_status": "FAIL_NO_REFRESH_TOKEN"}
        creds.refresh(Request())
        yt = build("youtube", "v3", credentials=creds, cache_discovery=False)
        items = (yt.channels().list(part="id,snippet,brandingSettings,contentDetails", mine=True).execute() or {}).get("items") or []
        if not items:
            return None, None, {"oauth_status": "FAIL_NO_CHANNEL"}
        ch = items[0]
        if ch["id"] != expected_cid:
            return None, None, {"oauth_status": "FAIL_CHANNEL_MISMATCH", "got_channel_id": ch["id"]}
        return yt, ch, {"oauth_status": "PASS", "channel_id": ch["id"], "channel_title": (ch.get("snippet") or {}).get("title", "")}
    except Exception as exc:
        return None, None, {"oauth_status": "FAIL_REFRESH_ERROR", "error": str(exc)[:220]}


def _sanitize_ch1(yt: Any, ch: dict[str, Any]) -> dict[str, Any]:
    total, pub = _fetch_public_videos(yt, ch)
    linked: set[str] = set()
    for v in pub:
        linked.update(YT_LINK_RE.findall((v.get("snippet") or {}).get("description", "")))
    link_ok = _check_links(yt, linked) if linked else {}

    res: dict[str, Any] = {
        "channel_id": CH1_ID,
        "handle": "@AncientHumanLab-d6r",
        "oauth_status": "PASS",
        "total_uploads_found": total,
        "public_videos_scanned": len(pub),
        "linked_youtube_ids_checked": len(linked),
        "unavailable_linked_ids": sorted(k for k, ok in link_ok.items() if not ok),
        "videos_cleaned": 0,
        "videos_already_clean": 0,
        "broken_links_removed": 0,
        "banned_lines_removed": 0,
        "divider_lines_removed": 0,
        "handle_fixes": 0,
        "old_footer_removed": 0,
        "channel_branding_updated": False,
        "updated_video_ids": [],
        "errors": [],
    }

    bs_ch = dict(((ch.get("brandingSettings") or {}).get("channel") or {}))
    if (
        str(bs_ch.get("description") or "").strip() != CH1_BIO
        or str(bs_ch.get("defaultLanguage") or "").strip() != "en-US"
        or str(bs_ch.get("country") or "").strip() != "US"
    ):
        try:
            bs_ch["description"] = CH1_BIO
            bs_ch["defaultLanguage"] = "en-US"
            bs_ch["country"] = "US"
            yt.channels().update(part="brandingSettings", body={"id": CH1_ID, "brandingSettings": {"channel": bs_ch}}).execute()
            res["channel_branding_updated"] = True
        except Exception as exc:
            res["errors"].append(f"branding:{str(exc)[:140]}")

    for v in pub:
        vid = v["id"]
        sn = dict(v.get("snippet") or {})
        cur_desc = sn.get("description", "")
        cur_cat = str(sn.get("categoryId") or "")
        cur_lang = str(sn.get("defaultLanguage") or "")
        cur_alang = str(sn.get("defaultAudioLanguage") or "")

        kept: list[str] = []
        bl = bv = dv = hf = of = 0
        for raw_ln in cur_desc.splitlines():
            ln = raw_ln.strip()
            low = ln.lower()
            if any(b in low for b in CH1_BANNED):
                bv += 1
                continue
            if DIVIDER_RE.search(ln):
                cleaned_ln = DIVIDER_RE.sub("", raw_ln).strip()
                dv += 1
                if not cleaned_ln:
                    continue
                raw_ln = cleaned_ln
            if CH1_OLD_FOOTER_RE.search(raw_ln):
                of += 1
                continue
            ms = YT_LINK_RE.findall(raw_ln)
            if ms and any(not link_ok.get(m, False) for m in ms):
                bl += 1
                continue
            if WRONG_CH1_HANDLE_RE.search(raw_ln):
                raw_ln = WRONG_CH1_HANDLE_RE.sub("@AncientHumanLab-d6r", raw_ln)
                hf += 1
            if raw_ln.strip() == CH1_BIO:
                continue
            kept.append(raw_ln.rstrip())

        body = re.sub(r"\n{3,}", "\n\n", "\n".join(kept)).strip()
        new_desc = (f"{body}\n\n{CH1_BIO}" if body else CH1_BIO)[:4950]
        new_cat = cur_cat if cur_cat in ("27", "28") else "28"

        if (
            new_desc.strip() == cur_desc.strip()
            and new_cat == cur_cat
            and cur_lang == "en-US"
            and cur_alang == "en-US"
        ):
            res["videos_already_clean"] += 1
            continue

        body_sn: dict[str, Any] = {
            "title": sn.get("title", "")[:100],
            "description": new_desc,
            "categoryId": new_cat,
            "defaultLanguage": "en-US",
            "defaultAudioLanguage": "en-US",
        }
        if sn.get("tags"):
            body_sn["tags"] = sn["tags"]
        try:
            yt.videos().update(part="snippet", body={"id": vid, "snippet": body_sn}).execute()
            res["videos_cleaned"] += 1
            res["broken_links_removed"] += bl
            res["banned_lines_removed"] += bv
            res["divider_lines_removed"] += dv
            res["handle_fixes"] += hf
            res["old_footer_removed"] += of
            res["updated_video_ids"].append(vid)
        except Exception as exc:
            res["errors"].append(f"{vid}:{str(exc)[:140]}")
    return res


def _sanitize_ch2(yt: Any, ch: dict[str, Any]) -> dict[str, Any]:
    total, pub = _fetch_public_videos(yt, ch)
    linked: set[str] = set()
    for v in pub:
        linked.update(YT_LINK_RE.findall((v.get("snippet") or {}).get("description", "")))
    link_ok = _check_links(yt, linked) if linked else {}

    res: dict[str, Any] = {
        "channel_id": CH2_ID,
        "handle": "@neuralvortex_ai",
        "oauth_status": "PASS",
        "total_uploads_found": total,
        "public_videos_scanned": len(pub),
        "linked_youtube_ids_checked": len(linked),
        "unavailable_linked_ids": sorted(k for k, ok in link_ok.items() if not ok),
        "videos_cleaned": 0,
        "videos_already_clean": 0,
        "broken_links_removed": 0,
        "banned_lines_removed": 0,
        "divider_lines_removed": 0,
        "email_normalized": 0,
        "channel_branding_updated": False,
        "updated_video_ids": [],
        "errors": [],
    }

    bs_ch = dict(((ch.get("brandingSettings") or {}).get("channel") or {}))
    cur_about = str(bs_ch.get("description") or "")
    if any(b in cur_about.lower() for b in CH2_BANNED) or DIVIDER_RE.search(cur_about) or str(bs_ch.get("defaultLanguage") or "") != "hi":
        clean_about = cur_about.replace("contact.neuralvortex@proton.me", "contact.neuralvortexai@proton.me")
        clean_about = "\n".join(
            ln for ln in clean_about.splitlines()
            if not any(b in ln.lower() for b in CH2_BANNED) and not DIVIDER_RE.search(ln)
        ).strip()
        if "contact.neuralvortexai@proton.me" not in clean_about:
            clean_about = f"{clean_about}\n\n• Handle: @neuralvortex_ai\n• Inquiries: contact.neuralvortexai@proton.me".strip()
        try:
            bs_ch["description"] = clean_about[:990]
            bs_ch["defaultLanguage"] = "hi"
            bs_ch["country"] = "IN"
            yt.channels().update(part="brandingSettings", body={"id": CH2_ID, "brandingSettings": {"channel": bs_ch}}).execute()
            res["channel_branding_updated"] = True
        except Exception as exc:
            res["errors"].append(f"branding:{str(exc)[:140]}")

    for v in pub:
        vid = v["id"]
        sn = dict(v.get("snippet") or {})
        cur_desc = sn.get("description", "")
        cur_cat = str(sn.get("categoryId") or "")
        cur_alang = str(sn.get("defaultAudioLanguage") or "")
        cur_lang = str(sn.get("defaultLanguage") or "")

        kept: list[str] = []
        bl = bv = dv = en = 0
        for raw_ln in cur_desc.splitlines():
            ln = raw_ln.strip()
            low = ln.lower()
            if any(b in low for b in CH2_BANNED):
                bv += 1
                continue
            if DIVIDER_RE.search(ln):
                cleaned_ln = DIVIDER_RE.sub("", raw_ln).strip()
                dv += 1
                if not cleaned_ln:
                    continue
                raw_ln = cleaned_ln
            ms = YT_LINK_RE.findall(raw_ln)
            if ms and any(not link_ok.get(m, False) for m in ms):
                bl += 1
                continue
            if CH2_OLD_EMAIL_RE.search(raw_ln):
                raw_ln = CH2_OLD_EMAIL_RE.sub("contact.neuralvortexai@proton.me", raw_ln)
                en += 1
            if raw_ln.strip() == CH2_CONTACT or ("contact.neuralvortexai@proton.me" in raw_ln.lower() and "@neuralvortex_ai" in raw_ln.lower()):
                continue
            kept.append(raw_ln.rstrip())

        body = re.sub(r"\n{3,}", "\n\n", "\n".join(kept)).strip()
        new_desc = (f"{body}\n\n{CH2_CONTACT}" if body else CH2_CONTACT)[:4950]

        if new_desc.strip() == cur_desc.strip() and cur_cat == "28" and cur_alang == "hi" and cur_lang == "hi":
            res["videos_already_clean"] += 1
            continue

        body_sn: dict[str, Any] = {
            "title": sn.get("title", "")[:100],
            "description": new_desc,
            "categoryId": "28",
            "defaultLanguage": "hi",
            "defaultAudioLanguage": "hi",
        }
        if sn.get("tags"):
            body_sn["tags"] = sn["tags"]
        try:
            yt.videos().update(part="snippet", body={"id": vid, "snippet": body_sn}).execute()
            res["videos_cleaned"] += 1
            res["broken_links_removed"] += bl
            res["banned_lines_removed"] += bv
            res["divider_lines_removed"] += dv
            res["email_normalized"] += en
            res["updated_video_ids"].append(vid)
        except Exception as exc:
            res["errors"].append(f"{vid}:{str(exc)[:140]}")
    return res


def main() -> int:
    REPORT_OUT.parent.mkdir(parents=True, exist_ok=True)
    report: dict[str, Any] = {"ran_at_utc": dt.datetime.now(dt.timezone.utc).isoformat()}

    yt1, ch1, auth1 = _build_service(Path("secrets/yt_ch1_ancient_body.json"), CH1_ID)
    report["ch1_ancient_human_lab"] = _sanitize_ch1(yt1, ch1) if (yt1 and ch1) else {"channel_id": CH1_ID, **auth1}

    yt2, ch2, auth2 = _build_service(Path("secrets/yt_in1_neuralvortex_ai.json"), CH2_ID)
    report["ch2_neuralvortex_ai"] = _sanitize_ch2(yt2, ch2) if (yt2 and ch2) else {"channel_id": CH2_ID, **auth2}

    REPORT_OUT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("=== SANITIZER_REPORT_START ===")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    print("=== SANITIZER_REPORT_END ===")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

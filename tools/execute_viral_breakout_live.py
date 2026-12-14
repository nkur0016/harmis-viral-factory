#!/usr/bin/env python3
"""24/7 Cloud Live YouTube Global-Wave Channel Configurator, Video Repair & v2.1 Flagship Uploader.

Runs in Global Cross-Channel Waves to allocate GCP daily quota optimally across ALL channels:
  Wave 0: `refresh_token`-deduplicated channel discovery + 50-video listing (~2 units/channel).
  Wave 1: Global Phase A — All channels' Keywords (<=480c), About, Country, Lang, Trailer, MadeForKids=False.
  Wave 2: Global Phase B1 — Unlist ALL toxic/off-niche/duplicate/archive public videos across ALL channels.
  Wave 3: Global Phase C — Upload/schedule (>=6h spacing!) all 6 v2.1 Flagship Shorts (`containsSyntheticMedia=True`),
          then post pinned comments on immediate Public uploads.
  Wave 4: Global Phase B2 — Round-robin remaining metadata repairs across all channels (severe leaks first).
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import re
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import requests
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload

ROOT = Path(__file__).resolve().parent.parent
SECRETS_DIR = ROOT / "secrets"
CONFIG_DIR = ROOT / "config"
REPORT_PATH = ROOT / "output" / "viral_breakout_live_report.json"

MIN_UPLOAD_SPACING_SEC = 21600  # 6 hours strict upload separation
EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")


def _redact(text: str) -> str:
    return EMAIL_RE.sub("[REDACTED_EMAIL]", text or "")


def _classify_err(err_text: str) -> str:
    low = (err_text or "").lower()
    if "quotaexceeded" in low:
        return "quotaExceeded"
    if "invalid_grant" in low or "expired" in low or "revoked" in low:
        return "invalid_grant"
    if "uploadlimitexceeded" in low:
        return "uploadLimitExceeded"
    return "api_error"


def _load_dotenv_if_present() -> None:
    env_p = ROOT / ".env"
    if not env_p.exists():
        return
    for ln in env_p.read_text(encoding="utf-8", errors="ignore").splitlines():
        s = ln.strip()
        if not s or s.startswith("#") or "=" not in s:
            continue
        k, v = s.split("=", 1)
        k = k.strip()
        v = v.strip().strip('"').strip("'")
        if k and v and k not in os.environ:
            os.environ[k] = v


def _parse_iso_dur_sec(dur: str) -> int:
    m = re.match(r"^PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?$", str(dur or ""))
    if not m:
        return 0
    return int(m.group(1) or 0) * 3600 + int(m.group(2) or 0) * 60 + int(m.group(3) or 0)


def _norm_title(title: str) -> str:
    t = re.sub(r"#shorts?\b", "", str(title or "").lower())
    t = re.sub(r"\(part\s*\d+/\d+\)", "", t, flags=re.I)
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


def _parse_dt(s: str | None) -> dt.datetime | None:
    if not s:
        return None
    try:
        return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
    except Exception:
        return None


def _next_peak_utc(tz_name: str, peak_slots: list[str], earliest_utc: dt.datetime) -> dt.datetime:
    try:
        tz = ZoneInfo(tz_name)
    except Exception:
        tz = dt.timezone.utc
    earliest_local = earliest_utc.astimezone(tz)
    cands: list[dt.datetime] = []
    for day_off in (0, 1, 2, 3):
        for hhmm in (peak_slots or ["13:00", "20:00"]):
            try:
                hh, mm = [int(x) for x in hhmm.split(":")]
            except Exception:
                continue
            cand = (earliest_local + dt.timedelta(days=day_off)).replace(hour=hh, minute=mm, second=0, microsecond=0)
            if cand >= earliest_local:
                cands.append(cand.astimezone(dt.timezone.utc))
    return min(cands) if cands else (earliest_utc + dt.timedelta(minutes=30))


def _token_priority(tok_path: Path, scopes: list[str] | tuple[str, ...] | None) -> tuple[int, int]:
    sc_set = {str(s).lower() for s in (scopes or [])}
    has_upload = any("youtube.upload" in s for s in sc_set)
    has_ssl = any("youtube.force-ssl" in s or "youtube" == s.rsplit("/", 1)[-1] for s in sc_set)
    scope_score = (2 if has_upload else 0) + (2 if has_ssl else 0)
    name = tok_path.name.lower()
    if any(k in name for k in ("in1", "in2", "in3", "in4", "ch1_ancient", "ch5_ai_saas", "youtube_token")):
        file_score = 3
    elif "us2" in name or "us3" in name or "ch2" in name or "ch3" in name:
        file_score = 2
    else:
        file_score = 1
    return (scope_score, file_score)


def _discover_unique_channels() -> tuple[dict[str, dict[str, Any]], list[dict[str, str]], list[dict[str, str]]]:
    """Wave 0: Discovers unique channels deduplicated by refresh_token BEFORE calling channels.list()."""
    channels_by_id: dict[str, dict[str, Any]] = {}
    token_inventory: list[dict[str, str]] = []
    token_errors: list[dict[str, str]] = []
    if not SECRETS_DIR.exists():
        return channels_by_id, token_inventory, [{"token": "SECRETS_DIR", "gcp_proj": "", "reason": "missing", "error": "missing"}]

    tok_files = [
        p
        for p in sorted(SECRETS_DIR.glob("*.json"))
        if (p.name == "youtube_token.json" or p.name.startswith("yt_")) and p.stat().st_size > 20
    ]
    # Process canonical filenames first so duplicate refresh_tokens pick the best slot name
    tok_files.sort(key=lambda p: (-_token_priority(p, None)[1], p.name))

    seen_rtok_hashes: dict[str, str] = {}
    for tok_fp in tok_files:
        proj_tag = ""
        try:
            raw = json.loads(tok_fp.read_text(encoding="utf-8"))
            raw.setdefault("token_uri", "https://oauth2.googleapis.com/token")
            if not raw.get("client_id") or not raw.get("client_secret"):
                is_in = "_in" in tok_fp.name.lower()
                cid = (os.getenv("YOUTUBE_CLIENT_ID_IN") if is_in else os.getenv("YOUTUBE_CLIENT_ID_US")) or os.getenv("YOUTUBE_CLIENT_ID", "")
                csec = (os.getenv("YOUTUBE_CLIENT_SECRET_IN") if is_in else os.getenv("YOUTUBE_CLIENT_SECRET_US")) or os.getenv("YOUTUBE_CLIENT_SECRET", "")
                if cid and csec:
                    raw["client_id"] = cid
                    raw["client_secret"] = csec

            proj_tag = hashlib.sha256(str(raw.get("client_id", "")).encode("utf-8")).hexdigest()[:8]
            rtok = str(raw.get("refresh_token") or "")
            rtok_hash = hashlib.sha256(rtok.encode("utf-8")).hexdigest()[:12] if rtok else tok_fp.stem
            if rtok and rtok_hash in seen_rtok_hashes:
                token_inventory.append({
                    "token": tok_fp.stem,
                    "gcp_proj": proj_tag,
                    "status": "DEDUP_SKIPPED",
                    "duplicate_of": seen_rtok_hashes[rtok_hash],
                })
                continue

            creds = Credentials.from_authorized_user_info(raw)
            if creds.expired and creds.refresh_token:
                creds.refresh(Request())
                tok_fp.write_text(creds.to_json(), encoding="utf-8")

            seen_rtok_hashes[rtok_hash] = tok_fp.stem
            yt = build("youtube", "v3", credentials=creds, cache_discovery=False)
            ch_resp = yt.channels().list(
                part="id,snippet,status,brandingSettings,contentDetails,statistics",
                mine=True,
            ).execute()
            items = ch_resp.get("items") or []
            if not items:
                token_inventory.append({"token": tok_fp.stem, "gcp_proj": proj_tag, "status": "NO_CHANNEL"})
                continue
            ch = items[0]
            cid = ch["id"]
            token_inventory.append({
                "token": tok_fp.stem,
                "gcp_proj": proj_tag,
                "channel_id": cid,
                "channel_title": (ch.get("snippet") or {}).get("title", ""),
                "status": "OK",
            })
            prio = _token_priority(tok_fp, getattr(creds, "scopes", raw.get("scopes")))
            existing = channels_by_id.get(cid)
            if existing is None or prio > existing["prio"]:
                channels_by_id[cid] = {
                    "yt": yt,
                    "ch": ch,
                    "token_file": tok_fp.name,
                    "gcp_proj": proj_tag,
                    "prio": prio,
                    "alt_bundles": ([existing] if existing else []),
                }
            else:
                existing.setdefault("alt_bundles", []).append({
                    "yt": yt,
                    "ch": ch,
                    "token_file": tok_fp.name,
                    "gcp_proj": proj_tag,
                    "prio": prio,
                })
        except Exception as exc:
            err_s = _redact(str(exc))
            token_errors.append({
                "token": tok_fp.stem,
                "gcp_proj": proj_tag,
                "reason": _classify_err(err_s),
                "error": err_s[:160],
            })

    return channels_by_id, token_inventory, token_errors


def _match_owner_blueprint(ch: dict[str, Any], owner_cfg: dict[str, Any]) -> dict[str, Any] | None:
    cid = ch["id"]
    sn = ch.get("snippet") or {}
    handle = (sn.get("customUrl") or "").strip().lower()
    title = (sn.get("title") or "").strip().lower()

    for c in owner_cfg.get("channels", []):
        if c.get("channel_id") == cid:
            return c
        if handle and (c.get("handle") or "").strip().lower() == handle:
            return c

    bp_map = owner_cfg.get("channel_blueprints_by_name") or {}
    for k, bp in bp_map.items():
        if k in title or (bp.get("recommended_name") or "").strip().lower() == title:
            return bp
    return None


def _has_metadata_defect(title: str, desc: str, dur_sec: int, niche: str, is_archive: bool) -> list[str]:
    if is_archive:
        return ["ARCHIVE_CONSOLIDATE"]
    tl = (title or "").lower()
    dl = (desc or "").lower()
    defects: list[str] = []

    off_terms = (
        "desi 2d comedy", "bantu", "papa ji", "ishowspeed", "kai cenat", "payal",
        "khamosh raaton", "bjp", "congress", "ladakh", "car bomb", "mamata", "lalu",
    )
    if any(k in tl or k in dl for k in off_terms):
        defects.append("OFF_NICHE_OR_TOXIC")
    if niche == "ch03_fast_tech_ai" and any(k in tl for k in ("coaching classes", "usb cable", "airplane wings", "svalbard", "doomsday")):
        defects.append("OFF_NICHE_CH03_BLEED")
    if "#shorts" in tl and dur_sec > 75:
        defects.append("FORMAT_SHORTS_TAG_ON_LONGFORM")
    first_ln = (desc or "").splitlines()[0].strip().lower() if desc else ""
    if first_ln.startswith("watch full documentary") or "youtu.be/" in first_ln:
        defects.append("RAW_URL_IN_SHORTS_LINE1")
    for frag in (
        "hook id:", "every speck in the hubble", "messier 100", "messier 87",
        "act 2: investigating", "news.google.com/rss", "breaking update:",
        "audit your current setup", "apply the 3-step mechanism", "#aevytv", "studio tip:",
    ):
        if frag in dl or frag in tl:
            defects.append(f"LEAK:{frag}")
            break
    if "(part 1/" in tl or "(part 2/" in tl:
        defects.append("PART_SPLIT_SHORT")
    if "paisa blueprint" in dl and niche != "ch04_money_economics":
        defects.append("CROSS_CHANNEL_SUBSCRIBE_LEAK")
    return defects


def _fallback_clean_metadata(title: str, desc: str, bp: dict[str, Any]) -> tuple[str, str, list[str]]:
    t = re.sub(r"#\w+", "", title or "").strip()
    t = re.sub(r"\(Part\s*\d+/\d+\)", "", t, flags=re.I).strip(" :-|")
    words = t.split()
    if len(t) > 54:
        kept: list[str] = []
        for w in words:
            if len(" ".join(kept + [w])) <= 54:
                kept.append(w)
            else:
                break
        t = " ".join(kept).rstrip(":,-|(")
    if not t:
        t = "System Engineering & Case Breakdown"

    is_hi = bp.get("language_mode", "hinglish_in") == "hinglish_in"
    cta_kw = bp.get("cta_keyword", "VAULT")
    clean_bullets: list[str] = []
    bad = (
        "watch full documentary", "http://", "https://", "hook id:", "hubble",
        "messier", "act 2:", "news.google.com", "breaking update", "audit your",
        "apply the 3-step", "#aevytv", "━━━━", "subscribe ", "follow on instagram",
        "business & sponsorships", "business inquiries", "studio tip:", "auto-dm",
    )
    for ln in _redact(desc).splitlines():
        s = ln.strip(" -•*\t━─")
        low = s.lower()
        if 22 <= len(s) <= 145 and not s.startswith("#") and not any(b in low for b in bad):
            clean_bullets.append(s)
        if len(clean_bullets) >= 2:
            break
    while len(clean_bullets) < 2:
        clean_bullets.append(
            f"Verified mechanism & real-world breakdown: {t}"
            if not is_hi
            else f"Asali mechanism, data proof aur practical steps: {t}"
        )

    if is_hi:
        l1 = f"{t}: asali mechanism, data proof, aur step-by-step breakdown jo 99% log miss kar dete hain."
        cta = f"Free Companion Blueprint ({cta_kw}): Full checklist pinned comment / Vault par available hai."
        tags = ["free tools india", "explainer hindi", bp.get("recommended_name", "harmis").lower(), "case study hindi", "deep breakdown"]
        ht = "#CaseStudy #Explainer #VerifiedData"
    else:
        l1 = f"{t} — exact mechanism, primary source evidence, and the real variable behind how it works."
        cta = f"Free Research Sheet ({cta_kw}): Full checklist available via the channel Vault."
        tags = ["science explained", "system design", bp.get("recommended_name", "harmis").lower(), "case study", "engineering"]
        ht = "#ScienceExplained #CaseStudy #DeepDive"

    clean_desc = "\n".join([
        l1, "", "Key Takeaways:", f"• {clean_bullets[0]}", f"• {clean_bullets[1]}",
        "", cta, "", "Primary Sources & Vault:",
        "• Free Blueprints & Verified Docs — https://nkur0016.github.io/vault/",
        "", ht,
    ])
    return t[:95], clean_desc[:4800], tags


def _list_channel_videos(yt: Any, ch: dict[str, Any], max_items: int = 50) -> list[dict[str, Any]]:
    uploads_pl = ((ch.get("contentDetails") or {}).get("relatedPlaylists") or {}).get("uploads")
    if not uploads_pl:
        return []
    pl_resp = yt.playlistItems().list(part="contentDetails", playlistId=uploads_pl, maxResults=min(50, max_items)).execute()
    ids = [x["contentDetails"]["videoId"] for x in pl_resp.get("items", [])]
    if not ids:
        return []
    out: list[dict[str, Any]] = []
    for i in range(0, len(ids), 50):
        chunk = ids[i : i + 50]
        v_resp = yt.videos().list(part="snippet,status,statistics,contentDetails", id=",".join(chunk)).execute()
        out.extend(v_resp.get("items") or [])
    return out


def _apply_phase_a_channel_settings(
    yt: Any,
    ch: dict[str, Any],
    bp: dict[str, Any],
    trailer_vid: str | None,
) -> dict[str, Any]:
    cid = ch["id"]
    sn = ch.get("snippet") or {}
    st = ch.get("status") or {}
    bs = ch.get("brandingSettings") or {}
    ch_bs = dict(bs.get("channel") or {})
    res: dict[str, Any] = {
        "channel_id": cid,
        "live_title": sn.get("title", ""),
        "target_name": bp.get("recommended_name", sn.get("title", "")),
        "made_for_kids_ok": False,
        "branding_updated": False,
        "branding_skipped_already_clean": False,
        "title_renamed": False,
        "quota_hit": False,
        "errors": [],
    }

    try:
        if st.get("selfDeclaredMadeForKids") is not False:
            yt.channels().update(
                part="status",
                body={"id": cid, "status": {"selfDeclaredMadeForKids": False}},
            ).execute()
        res["made_for_kids_ok"] = True
    except HttpError as he:
        err_s = _redact(str(he))
        res["errors"].append(f"kids_status:{err_s[:140]}")
        if "quotaExceeded" in err_s:
            res["quota_hit"] = True
            return res
    except Exception as exc:
        res["errors"].append(f"kids_status:{_redact(str(exc))[:120]}")

    is_hi = bp.get("language_mode", "hinglish_in") == "hinglish_in"
    country = "IN" if is_hi else "US"
    def_lang = "hi" if is_hi else "en"
    target_kw = str(bp.get("recommended_channel_keywords") or ch_bs.get("keywords") or "")[:490]
    target_about = _redact(str(bp.get("recommended_about") or ch_bs.get("description") or ""))[:990]

    already_clean = (
        str(ch_bs.get("keywords") or "").strip() == target_kw.strip()
        and str(ch_bs.get("description") or "").strip() == target_about.strip()
        and str(ch_bs.get("country") or "").strip() == country
        and (not trailer_vid or str(ch_bs.get("unsubscribedTrailer") or "") == trailer_vid)
    )
    if already_clean:
        res["branding_updated"] = True
        res["branding_skipped_already_clean"] = True
        return res

    body_bs = {
        **ch_bs,
        "description": target_about,
        "keywords": target_kw,
        "country": country,
        "defaultLanguage": def_lang,
    }
    if trailer_vid:
        body_bs["unsubscribedTrailer"] = trailer_vid
    else:
        body_bs.pop("unsubscribedTrailer", None)

    live_title_low = (sn.get("title") or "").lower()
    want_rename = bp.get("recommended_name") and ("nehal" in live_title_low or "viral dude" in live_title_low)
    if want_rename:
        try_bs = {**body_bs, "title": bp["recommended_name"]}
        try:
            yt.channels().update(part="brandingSettings", body={"id": cid, "brandingSettings": {"channel": try_bs}}).execute()
            res["branding_updated"] = True
            res["title_renamed"] = True
            return res
        except HttpError as he:
            err_s = _redact(str(he))
            res["errors"].append(f"title_rename_fallback:{err_s[:110]}")
            if "quotaExceeded" in err_s:
                res["quota_hit"] = True
                return res
        except Exception as exc:
            res["errors"].append(f"title_rename_fallback:{_redact(str(exc))[:100]}")

    try:
        yt.channels().update(part="brandingSettings", body={"id": cid, "brandingSettings": {"channel": body_bs}}).execute()
        res["branding_updated"] = True
    except HttpError as he:
        err_s = _redact(str(he))
        res["errors"].append(f"branding:{err_s[:140]}")
        if "quotaExceeded" in err_s:
            res["quota_hit"] = True
    except Exception as exc:
        res["errors"].append(f"branding:{_redact(str(exc))[:140]}")

    return res


FORCE_UNLIST_IDS = {
    "ENDgVeUZp2Y",  # Dec 14 dark blob Short (75v)
    "0WlJ669qhDE",  # Dec 14 dark wireframe Short (1v)
    "93OQl5poOuo",  # Dec 14 low-retention Short
    "gerqiUxXpaE",  # Dec 14 dark wireframe Short (2v)
    "e2m53rIisl0",  # Dec 14 duplicate heart topic / repeated stock (294v)
    "GBDTwZ-WYSA",  # Dec 14 low-retention upload
}


def _plan_video_repairs(
    cid: str,
    vids: list[dict[str, Any]],
    bp: dict[str, Any],
    fix_by_vid: dict[str, dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], int]:
    is_archive = bp.get("status") == "CONSOLIDATE_REDIRECT"
    niche = bp.get("niche", "ch03_fast_tech_ai")
    default_cat = str(bp.get("youtube_category_id") or "28")

    best_by_norm: dict[tuple[str, bool], tuple[int, str]] = {}
    for v in vids:
        st = v.get("status") or {}
        if st.get("privacyStatus") != "public":
            continue
        sn = v.get("snippet") or {}
        dur_s = _parse_iso_dur_sec((v.get("contentDetails") or {}).get("duration", ""))
        nt = _norm_title(sn.get("title", ""))
        if not nt:
            continue
        dk = (nt, dur_s <= 65)
        views = int((v.get("statistics") or {}).get("viewCount", 0))
        if dk not in best_by_norm or views > best_by_norm[dk][0]:
            best_by_norm[dk] = (views, v["id"])

    unlist_jobs: list[dict[str, Any]] = []
    update_jobs: list[dict[str, Any]] = []
    skipped_clean = 0

    for v in vids:
        vid = v["id"]
        sn = dict(v.get("snippet") or {})
        st = dict(v.get("status") or {})
        cd = v.get("contentDetails") or {}
        cur_priv = st.get("privacyStatus", "")
        cur_title = sn.get("title", "")
        cur_desc = sn.get("description", "")
        cur_tags = list(sn.get("tags") or [])
        dur_s = _parse_iso_dur_sec(cd.get("duration", ""))
        nt = _norm_title(cur_title)
        dk = (nt, dur_s <= 65)

        is_broken = cd.get("duration") == "P0D" or st.get("uploadStatus") == "rejected"
        is_dup = bool(cur_priv == "public" and nt and dk in best_by_norm and best_by_norm[dk][1] != vid)
        fp_item = fix_by_vid.get(vid)
        dyn_defects = _has_metadata_defect(cur_title, cur_desc, dur_s, niche, is_archive)

        should_unlist = (
            is_archive
            or is_broken
            or is_dup
            or vid in FORCE_UNLIST_IDS
            or (fp_item is not None and fp_item.get("action") == "UNLIST_OR_PRIVATE_IMMEDIATELY")
            or any(d.startswith(("OFF_NICHE", "FORMAT_SHORTS_TAG")) for d in dyn_defects)
        )
        if should_unlist:
            if cur_priv == "public" or (cur_priv == "private" and st.get("publishAt")):
                unlist_jobs.append({"channel_id": cid, "id": vid})
            else:
                skipped_clean += 1
            continue

        if cur_priv != "public" and not st.get("publishAt"):
            skipped_clean += 1
            continue

        if fp_item and fp_item.get("action") == "UPDATE_METADATA_AND_PIN_COMMENT":
            tgt_title = fp_item["fixed_title"][:95]
            tgt_desc = _redact(fp_item["fixed_description"])[:4900]
            tgt_tags = [t.strip() for t in fp_item.get("fixed_tags", "").split(",") if t.strip()][:20]
        elif dyn_defects or len(cur_tags) < 3:
            tgt_title, tgt_desc, tgt_tags = _fallback_clean_metadata(cur_title, cur_desc, bp)
        else:
            skipped_clean += 1
            continue

        already_synced = (
            cur_title.strip() == tgt_title.strip()
            and cur_desc.strip() == tgt_desc.strip()
            and len(cur_tags) >= 3
            and not dyn_defects
        )
        if already_synced:
            skipped_clean += 1
            continue

        new_sn = {
            "title": tgt_title,
            "description": tgt_desc,
            "categoryId": str(sn.get("categoryId") or default_cat),
            "tags": tgt_tags or cur_tags[:20],
        }
        if sn.get("defaultLanguage"):
            new_sn["defaultLanguage"] = sn["defaultLanguage"]
        new_st = {"privacyStatus": cur_priv, "selfDeclaredMadeForKids": False}
        if st.get("publishAt") and cur_priv == "private":
            new_st["publishAt"] = st["publishAt"]

        update_jobs.append({
            "channel_id": cid,
            "id": vid,
            "priority": 2 if dyn_defects else 1,
            "snippet": new_sn,
            "status": new_st,
        })

    update_jobs.sort(key=lambda j: -j["priority"])
    return unlist_jobs, update_jobs, skipped_clean


def _upload_flagship_item(
    yt: Any,
    vids: list[dict[str, Any]],
    unlisted_now_ids: set[str],
    bp: dict[str, Any],
    item: dict[str, Any],
    now_utc: dt.datetime,
) -> dict[str, Any]:
    cid = item["target_channel_id"]
    item_id = item["item_id"]
    tgt_title = item["youtube_title"][:95]
    tgt_norm = _norm_title(tgt_title)
    tz_name = "Asia/Kolkata" if bp.get("language_mode", "hinglish_in") == "hinglish_in" else "America/New_York"
    local_slots = bp.get("prime_upload_slots_local") or (["13:00", "20:00"] if tz_name == "Asia/Kolkata" else ["09:00", "16:00"])

    latest_live_dt: dt.datetime | None = None
    existing_match: dict[str, Any] | None = None
    for v in vids:
        vid = v["id"]
        sn = v.get("snippet") or {}
        st = v.get("status") or {}
        if _norm_title(sn.get("title", "")) == tgt_norm:
            existing_match = v
        if vid in unlisted_now_ids:
            continue
        priv = st.get("privacyStatus", "")
        if priv == "public" or (priv == "private" and st.get("publishAt")):
            vdt = _parse_dt(st.get("publishAt") or sn.get("publishedAt"))
            if vdt and (latest_live_dt is None or vdt > latest_live_dt):
                latest_live_dt = vdt

    if existing_match:
        ex_st = existing_match.get("status") or {}
        if ex_st.get("privacyStatus") == "public" or ex_st.get("publishAt"):
            return {
                "item_id": item_id,
                "channel_id": cid,
                "channel_name": item.get("channel_name", ""),
                "status": "ALREADY_LIVE_OR_SCHEDULED",
                "video_id": existing_match["id"],
                "url": f"https://youtube.com/shorts/{existing_match['id']}",
            }

    mp4_path = ROOT / item["local_mp4_path"]
    if not mp4_path.exists():
        return {"item_id": item_id, "channel_id": cid, "status": "MISSING_MP4", "path": str(mp4_path)}

    if latest_live_dt is None or (now_utc - latest_live_dt).total_seconds() >= MIN_UPLOAD_SPACING_SEC:
        priv_status = "public"
        publish_at_iso = None
    else:
        earliest = max(now_utc + dt.timedelta(minutes=30), latest_live_dt + dt.timedelta(seconds=MIN_UPLOAD_SPACING_SEC))
        pub_dt = _next_peak_utc(tz_name, local_slots, earliest)
        priv_status = "private"
        publish_at_iso = pub_dt.strftime("%Y-%m-%dT%H:%M:%SZ")

    snippet = {
        "title": tgt_title,
        "description": _redact(item["youtube_description"])[:4900],
        "tags": item.get("tags_list", [])[:20],
        "categoryId": str(item.get("category_id") or "28"),
        "defaultLanguage": item.get("default_language", "en"),
        "defaultAudioLanguage": item.get("default_language", "en"),
    }
    status_body: dict[str, Any] = {
        "privacyStatus": priv_status,
        "selfDeclaredMadeForKids": False,
        "containsSyntheticMedia": True,
    }
    if publish_at_iso:
        status_body["publishAt"] = publish_at_iso

    try:
        req = yt.videos().insert(
            part="snippet,status",
            body={"snippet": snippet, "status": status_body},
            media_body=MediaFileUpload(str(mp4_path), mimetype="video/mp4", resumable=True, chunksize=4 * 1024 * 1024),
        )
        resp = req.execute()
        new_vid = resp["id"]
    except HttpError as he:
        err_s = _redact(str(he))
        return {
            "item_id": item_id,
            "channel_id": cid,
            "channel_name": item.get("channel_name", ""),
            "status": "UPLOAD_ERROR",
            "quota_hit": "quotaExceeded" in err_s,
            "error": err_s[:200],
        }
    except Exception as exc:
        return {"item_id": item_id, "channel_id": cid, "channel_name": item.get("channel_name", ""), "status": "UPLOAD_ERROR", "error": _redact(str(exc))[:200]}

    return {
        "item_id": item_id,
        "channel_id": cid,
        "channel_name": item.get("channel_name", ""),
        "status": "PUBLISHED_PUBLIC" if priv_status == "public" else "SCHEDULED_PRIME_6H",
        "video_id": new_vid,
        "url": f"https://youtube.com/shorts/{new_vid}",
        "publish_at": publish_at_iso or "IMMEDIATE_PUBLIC",
        "pinned_comment_pending": item.get("pinned_comment", "") if priv_status == "public" else "",
        "comment_posted": False,
    }


def main() -> int:
    _load_dotenv_if_present()
    now_utc = dt.datetime.now(dt.timezone.utc)
    owner_cfg = json.loads((CONFIG_DIR / "owner_channels.json").read_text(encoding="utf-8"))
    fix_pack = json.loads((CONFIG_DIR / "all_channels_fix_pack.json").read_text(encoding="utf-8"))
    wave_cfg = json.loads((CONFIG_DIR / "flagship_wave_v2_1.json").read_text(encoding="utf-8"))

    fix_by_vid: dict[str, dict[str, Any]] = {}
    for chp in fix_pack.get("channels", []):
        for vf in chp.get("videos", []):
            if vf.get("video_id"):
                fix_by_vid[vf["video_id"]] = vf

    wave_items = wave_cfg.get("items", [])

    # WAVE 0: refresh_token deduplicated discovery + 50-video listing per channel
    channels_by_id, token_inventory, token_errors = _discover_unique_channels()
    ch_state: dict[str, dict[str, Any]] = {}
    global_quota_hit = False

    for cid, bundle in channels_by_id.items():
        ch = bundle["ch"]
        bp = _match_owner_blueprint(ch, owner_cfg)
        if not bp:
            ch_state[cid] = {
                "channel_id": cid,
                "live_title": (ch.get("snippet") or {}).get("title", ""),
                "gcp_proj": bundle.get("gcp_proj"),
                "status": "NO_BLUEPRINT_MATCH",
            }
            continue

        attempts = [bundle, *bundle.get("alt_bundles", [])]
        vids = None
        active_cand = None
        last_err = ""
        for cand in attempts:
            try:
                vids = _list_channel_videos(cand["yt"], cand["ch"], max_items=50)
                active_cand = cand
                break
            except HttpError as he:
                last_err = _redact(str(he))[:180]
                if "quotaExceeded" in last_err:
                    global_quota_hit = True
                    continue
                break
            except Exception as exc:
                last_err = _redact(str(exc))[:180]
                break

        if vids is None or active_cand is None:
            ch_state[cid] = {
                "channel_id": cid,
                "handle": (ch.get("snippet") or {}).get("customUrl", ""),
                "gcp_proj": bundle.get("gcp_proj"),
                "status": "CHANNEL_LIST_QUOTA_OR_ERR",
                "error": last_err,
            }
            continue

        niche = bp.get("niche", "ch03_fast_tech_ai")
        is_archive = bp.get("status") == "CONSOLIDATE_REDIRECT"
        clean_pub = [
            v for v in vids
            if (v.get("status") or {}).get("privacyStatus") == "public"
            and v["id"] not in FORCE_UNLIST_IDS
            and not _has_metadata_defect(
                (v.get("snippet") or {}).get("title", ""),
                (v.get("snippet") or {}).get("description", ""),
                _parse_iso_dur_sec((v.get("contentDetails") or {}).get("duration", "")),
                niche,
                is_archive,
            )
        ]
        clean_pub.sort(key=lambda x: int((x.get("statistics") or {}).get("viewCount", 0)), reverse=True)
        trailer_vid = clean_pub[0]["id"] if clean_pub else None
        unlist_jobs, update_jobs, skipped_clean = _plan_video_repairs(cid, vids, bp, fix_by_vid=fix_by_vid)

        ch_state[cid] = {
            "channel_id": cid,
            "handle": (active_cand["ch"].get("snippet") or {}).get("customUrl", ""),
            "token_file": active_cand["token_file"],
            "gcp_proj": active_cand.get("gcp_proj"),
            "yt": active_cand["yt"],
            "ch": active_cand["ch"],
            "bp": bp,
            "is_archive": is_archive,
            "trailer_vid": trailer_vid,
            "vids": vids,
            "unlist_jobs": unlist_jobs,
            "update_jobs": update_jobs,
            "skipped_clean": skipped_clean,
            "unlisted_ids": [],
            "updated_ids": [],
            "errors": [],
            "phase_a": {},
            "phase_c_flagship": None,
        }

    active_cids = [cid for cid, st in ch_state.items() if "yt" in st]

    # WAVE 1: Global Channel Settings (all discovered channels FIRST ~300u)
    for cid in active_cids:
        if global_quota_hit:
            break
        st = ch_state[cid]
        pa = _apply_phase_a_channel_settings(st["yt"], st["ch"], st["bp"], trailer_vid=st["trailer_vid"])
        st["phase_a"] = pa
        if pa.get("quota_hit"):
            global_quota_hit = True

    # WAVE 2: Global Toxic / Off-Niche / Duplicate Unlisting across ALL channels
    for cid in active_cids:
        if global_quota_hit:
            break
        st = ch_state[cid]
        for job in st["unlist_jobs"]:
            vid = job["id"]
            try:
                st["yt"].videos().update(
                    part="status",
                    body={"id": vid, "status": {"privacyStatus": "unlisted", "selfDeclaredMadeForKids": False}},
                ).execute()
                st["unlisted_ids"].append(vid)
            except HttpError as he:
                txt = _redact(str(he))
                st["errors"].append(f"unlist:{vid}:{txt[:110]}")
                if "quotaExceeded" in txt:
                    global_quota_hit = True
                    break
            except Exception as exc:
                st["errors"].append(f"unlist:{vid}:{_redact(str(exc))[:110]}")

    # WAVE 3: Global Flagship v2.1 Shorts Uploads (1,600u each) — priority order!
    flagship_receipts: list[dict[str, Any]] = []
    for item in wave_items:
        cid = item["target_channel_id"]
        if cid not in ch_state or "yt" not in ch_state[cid] or ch_state[cid]["is_archive"]:
            continue
        st = ch_state[cid]
        if global_quota_hit:
            flagship_receipts.append({
                "item_id": item["item_id"],
                "channel_id": cid,
                "channel_name": item.get("channel_name", ""),
                "status": "DEFERRED_QUOTA_RESET",
            })
            continue
        res_c = _upload_flagship_item(
            st["yt"],
            st["vids"],
            unlisted_now_ids=set(st["unlisted_ids"]),
            bp=st["bp"],
            item=item,
            now_utc=now_utc,
        )
        st["phase_c_flagship"] = res_c
        flagship_receipts.append(res_c)
        if res_c.get("quota_hit"):
            global_quota_hit = True

    # Post Pinned Comments on newly PUBLISHED_PUBLIC Flagship Shorts (after all Wave 3 uploads finish)
    for res_c in flagship_receipts:
        if global_quota_hit or res_c.get("status") != "PUBLISHED_PUBLIC":
            res_c.pop("pinned_comment_pending", None)
            continue
        pc_text = res_c.pop("pinned_comment_pending", "")
        if not pc_text:
            continue
        cid = res_c["channel_id"]
        try:
            ch_state[cid]["yt"].commentThreads().insert(
                part="snippet",
                body={
                    "snippet": {
                        "videoId": res_c["video_id"],
                        "topLevelComment": {"snippet": {"textOriginal": pc_text[:900]}},
                    }
                },
            ).execute()
            res_c["comment_posted"] = True
        except Exception:
            res_c["comment_posted"] = False

    # WAVE 4: Round-Robin Video Metadata Repairs across ALL channels (severe leaks first)
    if not global_quota_hit and active_cids:
        max_len = max((len(ch_state[cid]["update_jobs"]) for cid in active_cids), default=0)
        for idx in range(max_len):
            if global_quota_hit:
                break
            for cid in active_cids:
                if global_quota_hit:
                    break
                st = ch_state[cid]
                if idx >= len(st["update_jobs"]):
                    continue
                job = st["update_jobs"][idx]
                vid = job["id"]
                try:
                    st["yt"].videos().update(
                        part="snippet,status",
                        body={"id": vid, "snippet": job["snippet"], "status": job["status"]},
                    ).execute()
                    st["updated_ids"].append(vid)
                except HttpError as he:
                    txt = _redact(str(he))
                    st["errors"].append(f"update:{vid}:{txt[:110]}")
                    if "quotaExceeded" in txt:
                        global_quota_hit = True
                        break
                except Exception as exc:
                    st["errors"].append(f"update:{vid}:{_redact(str(exc))[:110]}")

    channel_reports: list[dict[str, Any]] = []
    for cid, st in ch_state.items():
        if "yt" not in st:
            channel_reports.append(st)
            continue
        channel_reports.append({
            "channel_id": cid,
            "handle": st["handle"],
            "token_file": st["token_file"],
            "gcp_proj": st["gcp_proj"],
            "phase_a": st["phase_a"],
            "phase_b": {
                "scanned": len(st["vids"]),
                "unlisted_planned": len(st["unlist_jobs"]),
                "unlisted_count": len(st["unlisted_ids"]),
                "unlisted_ids": st["unlisted_ids"],
                "metadata_updates_planned": len(st["update_jobs"]),
                "metadata_updated_count": len(st["updated_ids"]),
                "metadata_updated_ids": st["updated_ids"],
                "remaining_updates_queued": max(0, len(st["update_jobs"]) - len(st["updated_ids"])),
                "skipped_clean": st["skipped_clean"],
                "errors": st["errors"],
            },
            "phase_c_flagship": st["phase_c_flagship"],
        })

    report = {
        "executed_at_utc": now_utc.isoformat(),
        "discovered_channels_count": len(channels_by_id),
        "global_quota_hit": global_quota_hit,
        "token_inventory": token_inventory,
        "token_errors": token_errors,
        "channels": channel_reports,
        "flagship_uploads": flagship_receipts,
    }
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    bt = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    tg_cid = os.getenv("TELEGRAM_CHAT_ID", "").strip()
    if bt and tg_cid:
        lines = [f"🚀 Harmis Global-Wave YouTube Exec (quota_hit={global_quota_hit})"]
        for cr in channel_reports:
            pa, pb = cr.get("phase_a", {}), cr.get("phase_b", {})
            if pa:
                lines.append(
                    f"• {pa.get('target_name', cr.get('channel_id'))}: kw={'OK' if pa.get('branding_updated') else 'ERR'} "
                    f"| unl={pb.get('unlisted_count', 0)}/{pb.get('unlisted_planned', 0)} "
                    f"| upd={pb.get('metadata_updated_count', 0)}/{pb.get('metadata_updates_planned', 0)}"
                )
            else:
                lines.append(f"• {cr.get('channel_id')}: {cr.get('status')}")
        for fu in flagship_receipts:
            lines.append(f"🎬 {fu.get('channel_name')}: {fu.get('status')} -> {fu.get('url', fu.get('error', ''))}")
        try:
            requests.post(f"https://api.telegram.org/bot{bt}/sendMessage", json={"chat_id": tg_cid, "text": "\n".join(lines)[:3800]}, timeout=10)
        except Exception:
            pass

    print("=== VIRAL_BREAKOUT_REPORT_JSON_START ===")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    print("=== VIRAL_BREAKOUT_REPORT_JSON_END ===")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

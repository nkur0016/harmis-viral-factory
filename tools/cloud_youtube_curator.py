#!/usr/bin/env python3
"""24/7 Zero-Laptop Cloud YouTube Auto-Curator (`tools/cloud_youtube_curator.py`).

Runs autonomously on GitHub Actions every 6 hours (and manually via CLI) to keep every
connected channel clean, niche-locked, and optimized for views even when the laptop is OFF:
  1. Instant Auto-Unlist Shield: broken P0D stubs, duplicates, and off-niche outliers -> Unlisted.
  2. Smart Auto-Public Promotion: valid processed unlisted videos -> Public (or next peak slot) up to 2/24h.
  3. 48h Low-View Re-Hook & 7-Day Dead-Weight Pruner: refreshes titles/tags once at 48h; prunes <15-view 7d flops.
  4. Winner Pattern Digest + Optional Telegram Summary (`--notify`).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import requests
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

STATE_FILE = ROOT / "output" / "cloud_curator_state.json"
REPORT_FILE = ROOT / "output" / "cloud_curator_report.json"

CURATOR_CHANNELS: dict[str, dict[str, Any]] = {
    "in1": {
        "name": "NeuralVortex AI",
        "token_paths": [ROOT / "secrets" / "yt_in1_neuralvortex_ai.json"],
        "tz": "Asia/Kolkata",
        "peak_slots": ["12:30", "19:30"],
        "off_niche": ("bjp", "congress", "ladakh", "car bomb", "mamata", "lalu", "cricket"),
        "tags": ["ai tools 2026", "free ai tools", "automation", "neuralvortex ai", "coding ai", "productivity ai", "hindi tech", "shorts"],
    },
    "in2": {
        "name": "Cyber Shield India",
        "token_paths": [ROOT / "secrets" / "yt_in2_cyber_shield.json"],
        "tz": "Asia/Kolkata",
        "peak_slots": ["13:30", "20:30"],
        "off_niche": ("bjp", "congress", "ladakh", "pakistan", "car bomb", "mamata", "lalu", "election", "wordle", "ex-cia", "recruited", "black hole"),
        "tags": ["cyber shield india", "upi scam alert", "digital arrest scam", "cyber safety hindi", "ai voice clone scam", "online fraud", "1930 helpline", "shorts"],
    },
    "in3": {
        "name": "Paisa Blueprint",
        "token_paths": [ROOT / "secrets" / "yt_in3_paisa_blueprint.json"],
        "tz": "Asia/Kolkata",
        "peak_slots": ["13:00", "20:00"],
        "off_niche": ("bjp", "congress", "ladakh", "car bomb", "svalbard", "doomsday"),
        "tags": ["paisa blueprint", "indian business model", "smart money hindi", "case study", "unit economics", "startup india", "finance shorts", "shorts"],
    },
    "in4": {
        "name": "Bharat Itihas Lab",
        "token_paths": [ROOT / "secrets" / "yt_in4_bharat_itihas.json"],
        "tz": "Asia/Kolkata",
        "peak_slots": ["09:15", "16:15", "21:45"],
        "off_niche": ("bjp", "congress", "ladakh", "upi scam", "valorant", "bgmi", "gta"),
        "tags": ["bharat itihas lab", "indian history", "ancient india engineering", "pokhran 1998", "indian history facts", "hindi documentary", "shorts"],
    },
    "us1": {
        "name": "Ancient Human Lab",
        "token_paths": [ROOT / "secrets" / "yt_ch1_ancient_body.json"],
        "tz": "America/New_York",
        "peak_slots": ["08:00", "11:30"],
        "off_niche": ("ocean cables", "black hole", "bjp", "congress", "upi scam", "digital arrest", "ex-cia", "ladakh"),
        "tags": ["ancient human lab", "human evolution", "prehistoric biology", "evolutionary medicine", "human body secrets", "science explained", "shorts"],
    },
    "us5": {
        "name": "AI Systems Lab",
        "token_paths": [ROOT / "secrets" / "yt_ch5_ai_saas_lab.json"],
        "tz": "America/New_York",
        "peak_slots": ["09:30", "13:00"],
        "off_niche": ("bjp", "congress", "pakistan", "ladakh", "upi scam", "mamata"),
        "tags": ["ai systems lab", "ai automation", "local llm", "ai agents 2026", "saas engineering", "open source ai", "tech shorts", "shorts"],
    },
    "livecut": {
        "name": "LiveCut Verdict",
        "token_paths": [ROOT / "secrets" / "yt_livecut.json", Path(r"D:\stream-clip-factory\secrets\youtube_token.json")],
        "tz": "Asia/Kolkata",
        "peak_slots": ["14:00", "20:00"],
        "off_niche": ("bjp", "congress", "upi scam", "digital arrest", "passports seized", "ladakh"),
        "tags": ["livecut verdict", "gaming clips", "carryminati", "mortal", "ishowspeed", "gta 6", "streamer reaction", "shorts"],
    },
}


def _load_state() -> dict[str, Any]:
    if STATE_FILE.exists():
        try:
            d = json.loads(STATE_FILE.read_text(encoding="utf-8"))
            if isinstance(d, dict):
                d.setdefault("rehooked_ids", {})
                d.setdefault("auto_unlisted_ids", {})
                return d
        except Exception:
            pass
    return {"rehooked_ids": {}, "auto_unlisted_ids": {}, "last_run_utc": None}


def _save_state(state: dict[str, Any]) -> None:
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")


def _parse_iso_duration_sec(dur: str) -> int:
    m = re.match(r"^PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?$", str(dur or ""))
    if not m:
        return 0
    return int(m.group(1) or 0) * 3600 + int(m.group(2) or 0) * 60 + int(m.group(3) or 0)


def _norm_title(title: str) -> str:
    t = re.sub(r"#shorts?", "", str(title or "").lower())
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


def _resolve_token_file(slot: str) -> Path | None:
    for fp in CURATOR_CHANNELS[slot]["token_paths"]:
        if fp.exists() and fp.stat().st_size > 20:
            return fp
    return None


def _next_peak_utc(tz_name: str, peak_slots: list[str], now_utc: dt.datetime) -> dt.datetime:
    tz = ZoneInfo(tz_name)
    now_local = now_utc.astimezone(tz)
    cands: list[dt.datetime] = []
    for day_off in (0, 1):
        for hhmm in peak_slots:
            hh, mm = [int(x) for x in hhmm.split(":")]
            cand = (now_local + dt.timedelta(days=day_off)).replace(hour=hh, minute=mm, second=0, microsecond=0)
            if cand >= now_local + dt.timedelta(minutes=25):
                cands.append(cand.astimezone(dt.timezone.utc))
    return min(cands) if cands else (now_utc + dt.timedelta(hours=2))


def _improve_hook_title(raw_title: str, is_short: bool) -> str:
    t = re.sub(r"\s+", " ", str(raw_title or "")).strip()
    t = re.sub(r"^(did you know|kya aap jaante hain|the terrifying truth behind)\s*[:\-]?\s*", "", t, flags=re.I).strip()
    if is_short:
        has_short_tag = bool(re.search(r"#shorts?\b", t, flags=re.I))
        if not has_short_tag:
            base = t[:60].rstrip(" :-|")
            t = f"{base} #shorts"
    elif len(t) > 74:
        t = t[:74].rstrip(" :-|")
    return t[:95]


def _apply_video_update(
    yt,
    video_obj: dict[str, Any],
    *,
    privacy: str | None = None,
    publish_at_utc: str | None = None,
    title: str | None = None,
    tags: list[str] | None = None,
    dry_run: bool = False,
) -> bool:
    if dry_run:
        return True
    sn = dict(video_obj.get("snippet") or {})
    st = dict(video_obj.get("status") or {})
    new_sn: dict[str, Any] = {
        "title": (title if title is not None else sn.get("title", ""))[:100],
        "description": (sn.get("description") or "")[:4950],
        "categoryId": str(sn.get("categoryId") or "27"),
    }
    final_tags = tags if tags is not None else (sn.get("tags") or [])
    if final_tags:
        new_sn["tags"] = final_tags[:30]
    if sn.get("defaultLanguage"):
        new_sn["defaultLanguage"] = sn["defaultLanguage"]
    if sn.get("defaultAudioLanguage"):
        new_sn["defaultAudioLanguage"] = sn["defaultAudioLanguage"]

    new_st: dict[str, Any] = {
        "privacyStatus": privacy or st.get("privacyStatus") or "unlisted",
        "selfDeclaredMadeForKids": False,
    }
    if publish_at_utc and new_st["privacyStatus"] == "private":
        new_st["publishAt"] = publish_at_utc
    if "embeddable" in st:
        new_st["embeddable"] = bool(st["embeddable"])
    if "publicStatsViewable" in st:
        new_st["publicStatsViewable"] = bool(st["publicStatsViewable"])

    yt.videos().update(part="snippet,status", body={"id": video_obj["id"], "snippet": new_sn, "status": new_st}).execute()
    return True


def run_curator(dry_run: bool = False, max_updates: int = 10, notify: bool = False) -> dict[str, Any]:
    now_utc = dt.datetime.now(dt.timezone.utc)
    state = _load_state()
    rehooked: dict[str, Any] = state.setdefault("rehooked_ids", {})
    auto_unlisted: dict[str, Any] = state.setdefault("auto_unlisted_ids", {})

    actions: list[dict[str, Any]] = []
    expired_slots: list[str] = []
    channel_summaries: dict[str, Any] = {}
    updates_used = 0

    for slot, cfg in CURATOR_CHANNELS.items():
        tok_fp = _resolve_token_file(slot)
        if not tok_fp:
            continue
        try:
            creds = Credentials.from_authorized_user_file(str(tok_fp))
            if creds.expired and creds.refresh_token:
                creds.refresh(Request())
                if not dry_run:
                    tok_fp.write_text(creds.to_json(), encoding="utf-8")
            yt = build("youtube", "v3", credentials=creds, cache_discovery=False)
            ch_resp = yt.channels().list(part="snippet,statistics,contentDetails", mine=True).execute()
            items = ch_resp.get("items") or []
            if not items:
                continue
            ch = items[0]
            uploads_pl = ch["contentDetails"]["relatedPlaylists"]["uploads"]
            pl_resp = yt.playlistItems().list(part="contentDetails", playlistId=uploads_pl, maxResults=50).execute()
            ids = [x["contentDetails"]["videoId"] for x in pl_resp.get("items", [])]
            vids = (
                yt.videos().list(part="snippet,status,statistics,contentDetails", id=",".join(ids)).execute().get("items", [])
                if ids
                else []
            )
        except Exception as exc:
            err_s = str(exc)
            if "invalid_grant" in err_s.lower() or "revoked" in err_s.lower() or "expired" in err_s.lower():
                expired_slots.append(slot)
                print(f"[{slot}] EXPIRED token: {err_s[:100]}")
            else:
                print(f"[{slot}] ERROR: {err_s[:140]}")
            continue

        # Normalize inventory metrics
        parsed: list[dict[str, Any]] = []
        recent_live_24h = 0
        best_by_norm: dict[tuple[str, bool], tuple[int, str]] = {}
        for v in vids:
            vid = v["id"]
            sn = v.get("snippet") or {}
            st = v.get("status") or {}
            sc = v.get("statistics") or {}
            cd = v.get("contentDetails") or {}
            pub_s = sn.get("publishedAt") or ""
            pub_dt = dt.datetime.fromisoformat(pub_s.replace("Z", "+00:00")) if pub_s else now_utc
            age_h = max(0.0, (now_utc - pub_dt).total_seconds() / 3600.0)
            priv = st.get("privacyStatus", "")
            publish_at = st.get("publishAt")
            eff_priv = "scheduled" if (priv == "private" and publish_at) else priv
            views = int(sc.get("viewCount", 0))
            likes = int(sc.get("likeCount", 0))
            dur = cd.get("duration", "")
            dur_sec = _parse_iso_duration_sec(dur)
            is_short_fmt = dur_sec <= 65
            ntitle = _norm_title(sn.get("title", ""))
            dup_key = (ntitle, is_short_fmt)
            if eff_priv in ("public", "scheduled") and age_h <= 24.0:
                recent_live_24h += 1
            if eff_priv == "public" and ntitle:
                prev = best_by_norm.get(dup_key)
                if prev is None or views > prev[0]:
                    best_by_norm[dup_key] = (views, vid)
            parsed.append({
                "raw": v, "id": vid, "title": sn.get("title", ""), "ntitle": ntitle, "dup_key": dup_key,
                "priv": priv, "eff_priv": eff_priv, "uploadStatus": st.get("uploadStatus", ""),
                "dur": dur, "dur_sec": dur_sec, "views": views, "likes": likes,
                "age_h": age_h, "tags": list(sn.get("tags") or []),
            })

        # Winner pattern summary
        top_v = max(parsed, key=lambda x: x["views"], default=None)
        channel_summaries[slot] = {
            "channel": ch["snippet"]["title"],
            "total_videos": len(parsed),
            "public": sum(1 for x in parsed if x["eff_priv"] == "public"),
            "scheduled": sum(1 for x in parsed if x["eff_priv"] == "scheduled"),
            "unlisted": sum(1 for x in parsed if x["eff_priv"] == "unlisted"),
            "top_winner": {"id": top_v["id"], "views": top_v["views"], "dur": top_v["dur"], "title": top_v["title"]} if top_v else None,
        }

        off_terms = tuple(cfg["off_niche"])
        promoted_here = 0

        for item in parsed:
            if updates_used >= max_updates:
                break
            vid = item["id"]
            tl = item["title"].lower()
            is_off_niche = any(term in tl for term in off_terms)
            is_broken = item["dur"] == "P0D" or (item["uploadStatus"] != "processed" and item["age_h"] >= 3.0)
            is_dup = bool(item["ntitle"] and item["dup_key"] in best_by_norm and best_by_norm[item["dup_key"]][1] != vid)

            # RULE 1: Instant Auto-Unlist Shield
            if item["eff_priv"] in ("public", "scheduled"):
                reason = "broken_p0d" if is_broken else ("off_niche" if is_off_niche else ("duplicate" if is_dup else ""))
                if reason:
                    if _apply_video_update(yt, item["raw"], privacy="unlisted", dry_run=dry_run):
                        updates_used += 1
                        if not dry_run:
                            auto_unlisted[vid] = {"reason": reason, "slot": slot, "ts": now_utc.isoformat()}
                        actions.append({"slot": slot, "id": vid, "action": "unlist", "reason": reason, "title": item["title"][:65]})
                    continue

            # RULE 2: Smart Auto-Public / Peak Promotion for valid unlisted videos
            if item["eff_priv"] == "unlisted":
                if (
                    not is_broken
                    and not is_off_niche
                    and not is_dup
                    and vid not in auto_unlisted
                    and item["uploadStatus"] == "processed"
                    and (recent_live_24h + promoted_here) < 2
                ):
                    now_loc = now_utc.astimezone(ZoneInfo(cfg["tz"]))
                    if 6 <= now_loc.hour <= 22:
                        ok = _apply_video_update(yt, item["raw"], privacy="public", dry_run=dry_run)
                        act_name = "promote_public"
                    else:
                        pub_iso = _next_peak_utc(cfg["tz"], cfg["peak_slots"], now_utc).strftime("%Y-%m-%dT%H:%M:%SZ")
                        ok = _apply_video_update(yt, item["raw"], privacy="private", publish_at_utc=pub_iso, dry_run=dry_run)
                        act_name = f"schedule_peak({pub_iso})"
                    if ok:
                        updates_used += 1
                        promoted_here += 1
                        actions.append({"slot": slot, "id": vid, "action": act_name, "title": item["title"][:65]})
                    continue

            # RULE 3A: 48h Low-Impression Re-Hook
            if (
                item["eff_priv"] == "public"
                and 48.0 <= item["age_h"] <= 168.0
                and item["views"] < 20
                and vid not in rehooked
                and not is_off_niche
                and not is_broken
            ):
                new_title = _improve_hook_title(item["title"], is_short=(item["dur_sec"] <= 62))
                merged_tags = item["tags"] + [t for t in cfg["tags"] if t.lower() not in {x.lower() for x in item["tags"]}]
                if _apply_video_update(yt, item["raw"], privacy="public", title=new_title, tags=merged_tags[:18], dry_run=dry_run):
                    updates_used += 1
                    if not dry_run:
                        rehooked[vid] = {"slot": slot, "old_views": item["views"], "ts": now_utc.isoformat()}
                    actions.append({"slot": slot, "id": vid, "action": "rehook_48h", "new_title": new_title})
                continue

            # RULE 3B: 7-Day Dead-Weight Pruner (<15 views, 0 likes after 7 days -> unlisted)
            if item["eff_priv"] == "public" and item["age_h"] > 168.0 and item["views"] < 15 and item["likes"] == 0:
                if _apply_video_update(yt, item["raw"], privacy="unlisted", dry_run=dry_run):
                    updates_used += 1
                    if not dry_run:
                        auto_unlisted[vid] = {"reason": "dead_7d_low_views", "slot": slot, "ts": now_utc.isoformat()}
                    actions.append({"slot": slot, "id": vid, "action": "prune_7d_unlist", "views": item["views"], "title": item["title"][:65]})

        print(f"[{slot}] {channel_summaries[slot]['channel']} -> pub={channel_summaries[slot]['public']} sched={channel_summaries[slot]['scheduled']} unl={channel_summaries[slot]['unlisted']} | total_actions_so_far={len(actions)}")

    if not dry_run:
        state["last_run_utc"] = now_utc.isoformat()
        _save_state(state)

    report = {
        "ran_at_utc": now_utc.isoformat(),
        "dry_run": dry_run,
        "updates_used": updates_used,
        "expired_slots": expired_slots,
        "actions": actions,
        "channels": channel_summaries,
    }
    REPORT_FILE.parent.mkdir(parents=True, exist_ok=True)
    REPORT_FILE.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    if notify and not dry_run and (actions or expired_slots):
        bt = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
        cid = os.getenv("TELEGRAM_CHAT_ID", "").strip()
        if bt and cid:
            lines = [f"🤖 24/7 Cloud Auto-Curator ({len(actions)} updates)"]
            for a in actions[:8]:
                lines.append(f"• [{a['slot']}] {a['action']}: {a.get('title') or a.get('new_title','')}")
            if expired_slots:
                lines.append(f"⚠️ Expired OAuth tokens: {', '.join(expired_slots)} — click /auth/<slot> after Publish App")
            try:
                requests.post(f"https://api.telegram.org/bot{bt}/sendMessage", json={"chat_id": cid, "text": "\n".join(lines)[:3800]}, timeout=10)
            except Exception:
                pass

    return report


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--max-updates", type=int, default=10)
    ap.add_argument("--notify", action="store_true")
    args = ap.parse_args()
    rep = run_curator(dry_run=args.dry_run, max_updates=args.max_updates, notify=args.notify)
    print(f"CURATOR_DONE dry_run={rep['dry_run']} updates={rep['updates_used']} expired={rep['expired_slots']} report={REPORT_FILE}")

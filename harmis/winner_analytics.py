"""30-Day Consistency Tracker & Winner Double-Down Engine (`harmis/winner_analytics.py`).

Implements Pillar 3 of the Autonomous High-RPM YouTube & Instagram Empire Playbook:
  1. 30-Day / 30-Video Anti-Flop Consistency Mindset: Tracks daily upload streaks (`day X / 30`) across all
     5 flagship channels so no channel is ever declared a flop prematurely during its 30-day calibration window.
  2. Own-Channel Winner Detection: Audits real views, likes, comments & daily view velocity across our own
     uploaded YouTube videos (`channels` + `playlistItems` + `videos.list` = 3 quota units) and local/IG receipts.
  3. Automatic 70% Winner Double-Down: Identifies the #1 highest-viewed video format/angle on each channel and
     injects 4 High-RPM, Repeatable-Watch sequel/variation topics at the TOP of `channels/<ch_id>/topics.txt`
     so the channel automatically scales whatever format audiences watch & rewatch most!
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import statistics
from pathlib import Path
from typing import Any

import requests
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials

from . import llm_router, store
from .config import DRIVE_VAULT_DIR, ROOT
from .network.channels import (
    CHANNELS_DIR,
    ensure_topics_file,
    output_root_for,
    resolve_targets,
    token_path_for,
)

BRAIN_DIR = DRIVE_VAULT_DIR / "Self_Upgrade_Brain"
WINNER_VAULT_PATH = BRAIN_DIR / "channel_streaks_and_winners.json"
REPO_STATE_PATH = CHANNELS_DIR / "winner_state.json"


def _load_prev_state() -> dict[str, Any]:
    for p in (WINNER_VAULT_PATH, REPO_STATE_PATH):
        if p.exists():
            try:
                return json.loads(p.read_text(encoding="utf-8"))
            except Exception:
                continue
    return {"channels": {}}


def _fetch_own_youtube_uploads(ch_id: str, max_videos: int = 30) -> list[dict[str, Any]]:
    """Fetch our own channel's recent uploads + view statistics using its isolated OAuth token (3 quota units)."""
    tok = token_path_for(ch_id)
    if not tok.exists():
        return []
    try:
        creds = Credentials.from_authorized_user_file(str(tok))
        if creds.expired and creds.refresh_token:
            creds.refresh(Request())
            tok.write_text(creds.to_json(), encoding="utf-8")
        hdr = {"Authorization": f"Bearer {creds.token}"}
        ch_r = requests.get(
            "https://www.googleapis.com/youtube/v3/channels",
            params={"part": "contentDetails,statistics,snippet", "mine": "true"},
            headers=hdr,
            timeout=15,
        )
        if not ch_r.ok or not ch_r.json().get("items"):
            return []
        ch_item = ch_r.json()["items"][0]
        up_pl = ch_item["contentDetails"]["relatedPlaylists"]["uploads"]
        pl_r = requests.get(
            "https://www.googleapis.com/youtube/v3/playlistItems",
            params={"part": "snippet", "playlistId": up_pl, "maxResults": min(50, max_videos)},
            headers=hdr,
            timeout=15,
        )
        if not pl_r.ok:
            return []
        vids = []
        for it in pl_r.json().get("items", []):
            vid = ((it.get("snippet") or {}).get("resourceId") or {}).get("videoId", "")
            if vid:
                vids.append(vid)
        if not vids:
            return []
        st_r = requests.get(
            "https://www.googleapis.com/youtube/v3/videos",
            params={"part": "snippet,statistics,status", "id": ",".join(vids[:45])},
            headers=hdr,
            timeout=15,
        )
        if not st_r.ok:
            return []
        now_utc = dt.datetime.now(dt.timezone.utc)
        out: list[dict[str, Any]] = []
        for v in st_r.json().get("items", []):
            sn = v.get("snippet") or {}
            st = v.get("statistics") or {}
            status = v.get("status") or {}
            views = int(st.get("viewCount") or 0)
            likes = int(st.get("likeCount") or 0)
            comments = int(st.get("commentCount") or 0)
            pub_s = sn.get("publishedAt") or ""
            days = 1.0
            pub_date = ""
            if pub_s:
                try:
                    pdt = dt.datetime.fromisoformat(pub_s.replace("Z", "+00:00"))
                    days = max(0.5, (now_utc - pdt).total_seconds() / 86400.0)
                    pub_date = pdt.date().isoformat()
                except Exception:
                    pass
            out.append({
                "video_id": v["id"],
                "url": f"https://youtu.be/{v['id']}",
                "title": sn.get("title", ""),
                "published_at": pub_s,
                "published_date": pub_date,
                "privacy": status.get("privacyStatus", ""),
                "views": views,
                "likes": likes,
                "comments": comments,
                "views_per_day": round(views / days, 1),
            })
        return out
    except Exception:
        return []


def _collect_local_receipt_dates(ch_id: str) -> set[str]:
    """Collect upload dates from local `upload_receipt.json` files as backup streak evidence."""
    dates: set[str] = set()
    out_root = output_root_for(ch_id)
    for rec_f in out_root.rglob("upload_receipt.json"):
        try:
            d = json.loads(rec_f.read_text(encoding="utf-8"))
            ts = str(d.get("uploaded_at") or "")[:10]
            if re.fullmatch(r"\d{4}-\d{2}-\d{2}", ts):
                dates.add(ts)
        except Exception:
            continue
    return dates


def _prepend_winner_topics(ch: dict, top_video: dict[str, Any], count: int = 3) -> list[str]:
    """Generate `count` High-RPM Repeatable-Watch sequel/variation topics from our #1 most-viewed video and prepend to `topics.txt`."""
    tf = ensure_topics_file(ch["id"])
    raw_lines = [ln.strip() for ln in tf.read_text(encoding="utf-8").splitlines() if ln.strip()]
    existing_norm = {re.sub(r"^\[DONE\]\s*", "", ln).strip().lower() for ln in raw_lines}

    lang_desc = (
        "Natural Roman Hinglish (Indian high-RPM audience)"
        if ch["region"] == "IN"
        else "Crisp US Tier-1 English"
    )
    prompt = f"""Our channel "{ch['name']}" ({ch['handles'][0]}, niche: {ch['niche']}) found its #1 TOP-VIEWED WINNER video:
WINNING VIDEO TITLE: "{top_video['title']}"
PERFORMANCE: {top_video['views']} views ({top_video['views_per_day']} views/day, {top_video.get('winner_multiplier', 1.0)}x channel median)

Following the 30-Video Winner Double-Down Rule:
Extract the exact winning topic angle + curiosity hook + High-RPM keyword from this winner (WITHOUT repeating the exact same video) and generate {count} fresh Part-2 / spin-off High-RPM, Repeatable-Watch ("repetitive watch content") video topics in {lang_desc}.
Avoid duplicating: {raw_lines[:12]}

Return STRICT JSON: {{"winner_pattern": "1-sentence summary", "double_down_topics": ["Topic 1", "Topic 2", "Topic 3"]}}"""

    new_topics: list[str] = []
    try:
        res = llm_router.chat_json(prompt, system="Return JSON with winner_pattern and double_down_topics.", temperature=0.6)
        for item in (res or {}).get("double_down_topics") or []:
            t = str(item).strip()
            if t and t.lower() not in existing_norm:
                new_topics.append(t)
                existing_norm.add(t.lower())
    except Exception:
        pass

    if not new_topics:
        return []

    # Prepend right at the TOP of unused topics so tomorrow's daily wave immediately doubles down on the winner!
    done_lines = [ln for ln in raw_lines if ln.startswith("[DONE]") or ln.startswith("#")]
    unused_lines = [ln for ln in raw_lines if not ln.startswith("[DONE]") and not ln.startswith("#")]
    merged = done_lines + new_topics[:count] + unused_lines
    tf.write_text("\n".join(merged) + "\n", encoding="utf-8")
    return new_topics[:count]


def run_winner_feedback_loop(target: str = "all", inject_topics: bool = True, notify: bool = False) -> dict[str, Any]:
    """Audit 30-day upload consistency + top-viewed winners across channels and prioritize winning formats."""
    prev = _load_prev_state()
    prev_channels = prev.get("channels") or {}
    now_utc = dt.datetime.now(dt.timezone.utc)
    cutoff_30d = (now_utc - dt.timedelta(days=30)).date().isoformat()

    report_channels: dict[str, Any] = {}
    for ch in resolve_targets(target):
        uploads = _fetch_own_youtube_uploads(ch["id"], max_videos=35)
        active_dates = {u["published_date"] for u in uploads if u.get("published_date") and u["published_date"] >= cutoff_30d}
        active_dates |= {d for d in _collect_local_receipt_dates(ch["id"]) if d >= cutoff_30d}

        prev_c = prev_channels.get(ch["alias"]) or {}
        # Merge previously recorded active dates within last 30d so cloud stateless runners preserve full 30d history
        for old_d in prev_c.get("active_dates_30d") or []:
            if old_d >= cutoff_30d:
                active_dates.add(old_d)

        videos_30d = max(len(uploads), int(prev_c.get("videos_uploaded_30d", 0)))
        days_completed = len(active_dates)
        phase = "WINNER_SCALE_MODE" if videos_30d >= 30 or days_completed >= 30 else f"30_DAY_MINDSET_DAY_{max(1, days_completed)}_OF_30"

        top_winner: dict[str, Any] | None = None
        injected: list[str] = []
        if uploads:
            med_views = statistics.median([max(1, u["views"]) for u in uploads])
            for u in uploads:
                u["winner_multiplier"] = round(u["views"] / max(1.0, med_views), 2)
            ranked = sorted(uploads, key=lambda x: (x["views"], x["views_per_day"], x["likes"]), reverse=True)
            best = ranked[0]
            top_winner = best
            last_scaled_vid = prev_c.get("last_scaled_winner_id")
            if inject_topics and best["views"] > 0 and best["video_id"] != last_scaled_vid:
                injected = _prepend_winner_topics(ch, best, count=3)

        report_channels[ch["alias"]] = {
            "channel_id": ch["id"],
            "brand_name": ch["name"],
            "account_handle": ch["handles"][0],
            "dm_keyword": ch["dm_keyword"],
            "phase": phase,
            "never_declare_flop_early": True,
            "days_active_in_30d": days_completed,
            "target_days": 30,
            "videos_uploaded_30d": videos_30d,
            "active_dates_30d": sorted(active_dates),
            "top_winner_video": top_winner,
            "last_scaled_winner_id": top_winner["video_id"] if (top_winner and (injected or prev_c.get("last_scaled_winner_id") == top_winner["video_id"])) else prev_c.get("last_scaled_winner_id"),
            "double_down_topics_injected": injected,
        }

    merged_all = {**prev_channels, **report_channels}
    full_state = {
        "updated_at_utc": now_utc.isoformat(),
        "policy": "30-Day / 30-Video Consistency + Automatic Top-Viewed Winner Double-Down (70% Winner Focus)",
        "channels": merged_all,
    }

    try:
        BRAIN_DIR.mkdir(parents=True, exist_ok=True)
        WINNER_VAULT_PATH.write_text(json.dumps(full_state, indent=2, ensure_ascii=False), encoding="utf-8")
    except OSError:
        pass
    REPO_STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPO_STATE_PATH.write_text(json.dumps(full_state, indent=2, ensure_ascii=False), encoding="utf-8")

    if notify:
        lines = ["🏆 30-Day Consistency & Winner Double-Down Report"]
        for alias, info in report_channels.items():
            w = info.get("top_winner_video")
            w_str = f"Top Winner: {w['views']} views ({w['title'][:42]}...)" if w else "Calibrating initial uploads"
            lines.append(f"• [{alias.upper()}] Day {info['days_active_in_30d']}/30 ({info['videos_uploaded_30d']} vids) — {w_str}")
        store.telegram("\n".join(lines))

    return full_state


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser(description="30-Day Consistency Tracker & Winner Double-Down Engine")
    ap.add_argument("--target", default="all", help="Channel alias or `all`")
    ap.add_argument("--sync", action="store_true", help="Run audit and inject winner follow-up topics")
    ap.add_argument("--notify", action="store_true", help="Send Telegram report")
    args = ap.parse_args()
    out = run_winner_feedback_loop(target=args.target, inject_topics=True, notify=args.notify)
    print(json.dumps(out, indent=2, ensure_ascii=False))

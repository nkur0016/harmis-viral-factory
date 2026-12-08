#!/usr/bin/env python3
"""Audit and manage YouTube video visibility (unlisted <-> public) across Harmis channels.

Promotes healthy processed unlisted videos to public so they can earn views,
demotes broken (P0D/PT0S/unprocessed), off-niche, or duplicate public videos to
unlisted, and never touches private/scheduled videos.

Always re-fetches videos.list(part="status") after applying updates to verify
persisted privacy states, and writes a JSON report to output/yt_video_audit_report.json.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
import time
from pathlib import Path
from typing import Any

from googleapiclient.errors import HttpError

HARMIS_ROOT = Path(r"C:\GAMES\project harmis")
TOOLS_DIR = HARMIS_ROOT / "tools"
REPORT_PATH = HARMIS_ROOT / "output" / "yt_video_audit_report.json"

DEFAULT_AUDIT_SLOTS = ("in1", "livecut", "in3", "us1", "in2", "us5")

if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from master_youtube_hub import SLOTS, canonical_slot, get_yt_service_for_slot  # noqa: E402

_ISO_DURATION_RE = re.compile(r"^P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?$")
_HASHTAG_RE = re.compile(r"#\w+", re.UNICODE)
_NON_WORD_RE = re.compile(r"[^\w\s]", re.UNICODE)

_POLITICS_KEYWORDS = (
    "congress",
    "bjp",
    "mamata",
    "banerjee",
    "rahul gandhi",
    "narendra modi",
    "modi govt",
    "ladakh",
    "galwan",
    "pakistan",
    "lok sabha",
    "vidhan sabha",
    "election",
    "chief minister",
    "prime minister",
    "parliament",
    "ceasefire",
    "airstrike",
    "border clash",
)

_SCAM_FINANCIAL_MISMATCH = (
    "online job scam",
    "job scams",
    "work from home scam",
    "upi scam",
    "apk scam",
    "loan app scam",
    "telegram scam",
)

_SLOT_OFF_NICHE_EXTRA: dict[str, tuple[str, ...]] = {
    "in1": _POLITICS_KEYWORDS + ("ancient human", "neanderthal", "bgmi", "valorant", "gta 5"),
    "in2": _POLITICS_KEYWORDS + ("bgmi", "valorant", "gta 5", "minecraft", "ipl match"),
    "in3": _POLITICS_KEYWORDS + ("bgmi", "valorant", "gta 5", "neanderthal"),
    "us1": _POLITICS_KEYWORDS + _SCAM_FINANCIAL_MISMATCH + ("bgmi", "valorant", "gta 5", "crypto airdrop", "ocean cables", "internet", "fiber optic"),
    "us5": _POLITICS_KEYWORDS + _SCAM_FINANCIAL_MISMATCH + ("ancient human", "neanderthal", "bgmi", "valorant"),
    "livecut": _POLITICS_KEYWORDS + _SCAM_FINANCIAL_MISMATCH,
}


def parse_iso8601_duration_seconds(duration: str) -> int:
    """Parse an ISO-8601 YouTube duration (e.g. 'PT9M26S', 'P0D') into total seconds."""
    raw = (duration or "").strip().upper()
    if not raw or raw in ("P0D", "PT0S"):
        return 0
    match = _ISO_DURATION_RE.match(raw)
    if not match:
        return 0
    days, hours, minutes, seconds = (int(g) if g else 0 for g in match.groups())
    return days * 86400 + hours * 3600 + minutes * 60 + seconds


def normalize_title_tokens(title: str) -> tuple[str, set[str]]:
    """Return normalized title string and core tokens for duplicate detection."""
    cleaned = _HASHTAG_RE.sub(" ", (title or "").lower())
    cleaned = _NON_WORD_RE.sub(" ", cleaned)
    tokens = [tok for tok in cleaned.split() if len(tok) >= 2]
    return " ".join(tokens), set(tokens)


def is_off_niche(slot_id: str, title: str, description: str) -> tuple[bool, str]:
    """Detect whether a video's text clearly violates the target channel's niche."""
    text = f"{title or ''}\n{description or ''}".lower()
    for kw in _SLOT_OFF_NICHE_EXTRA.get(slot_id, _POLITICS_KEYWORDS):
        pattern = rf"\b{re.escape(kw)}\b" if " " not in kw else re.escape(kw)
        if re.search(pattern, text):
            return True, f"off-niche keyword match: '{kw}'"
    return False, ""


def _are_titles_duplicate(norm_a: str, tok_a: set[str], norm_b: str, tok_b: set[str]) -> bool:
    if not norm_a or not norm_b:
        return False
    if norm_a == norm_b:
        return True
    if len(tok_a) >= 3 and len(tok_b) >= 3:
        union = tok_a | tok_b
        if union and (len(tok_a & tok_b) / len(union)) >= 0.85:
            return True
    return False


def mark_lower_view_duplicates(videos: list[dict[str, Any]]) -> None:
    """Annotate same-format duplicate videos (keeping the highest-view copy)."""
    if len(videos) < 2:
        return
    enriched = [
        (i, v, *normalize_title_tokens(v["title"]), v["duration_sec"] < 180)
        for i, v in enumerate(videos)
    ]
    used_indices: set[int] = set()
    for i, vi, norm_i, tok_i, short_i in enriched:
        if i in used_indices:
            continue
        cluster = [(i, vi)]
        for j, vj, norm_j, tok_j, short_j in enriched[i + 1 :]:
            if j in used_indices or short_i != short_j:
                continue
            if _are_titles_duplicate(norm_i, tok_i, norm_j, tok_j):
                cluster.append((j, vj))
        if len(cluster) <= 1:
            continue
        # Highest views wins; tie-break by processed + hd + newest published_at
        cluster.sort(
            key=lambda pair: (
                pair[1]["view_count"],
                1 if pair[1]["upload_status"] == "processed" else 0,
                1 if pair[1]["definition"] == "hd" else 0,
                pair[1]["published_at"],
            ),
            reverse=True,
        )
        winner_id = cluster[0][1]["video_id"]
        winner_views = cluster[0][1]["view_count"]
        for idx, _ in cluster:
            used_indices.add(idx)
        for _, loser in cluster[1:]:
            loser["is_duplicate"] = True
            loser["duplicate_of"] = f"{winner_id} ({winner_views} views)"


def classify_video(slot_id: str, video: dict[str, Any]) -> tuple[str, str]:
    """Return (target_privacy, reason) for a single video."""
    privacy = video["privacy_status"]
    if privacy == "private":
        return "private", "private/scheduled video untouched"

    broken_reasons: list[str] = []
    if video["duration_iso"] in ("P0D", "PT0S", "") or video["duration_sec"] < 10:
        broken_reasons.append(f"invalid duration {video['duration_iso'] or 'empty'}")
    if video["upload_status"] != "processed":
        broken_reasons.append(f"uploadStatus={video['upload_status']}")

    demote_reasons = list(broken_reasons)
    if video["off_niche"]:
        demote_reasons.append(video["off_niche_reason"])
    if video["is_duplicate"]:
        demote_reasons.append(f"lower-view duplicate of {video['duplicate_of']}")

    if privacy == "public":
        if demote_reasons:
            return "unlisted", "; ".join(demote_reasons)
        return "public", "healthy on-niche public video"

    if privacy == "unlisted":
        promote_blockers = list(demote_reasons)
        if video["definition"] != "hd":
            promote_blockers.append(f"definition={video['definition']} (not hd)")
        if len(video["title"].strip()) < 12:
            promote_blockers.append("title shorter than 12 chars")
        if not promote_blockers:
            return "public", "processed HD on-niche unlisted video promoted to public"
        return "unlisted", f"kept unlisted: {'; '.join(promote_blockers)}"

    return privacy, f"unrecognized privacy '{privacy}' left unchanged"


def _fetch_slot_videos(yt: Any, slot_id: str) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    ch_resp = yt.channels().list(part="snippet,contentDetails,statistics", mine=True).execute()
    items = ch_resp.get("items") or []
    if not items:
        raise RuntimeError(f"No YouTube channel returned for authenticated token of '{slot_id}'")
    ch = items[0]
    channel_meta = {
        "channel_id": ch["id"],
        "channel_title": (ch.get("snippet") or {}).get("title", ""),
        "subscriber_count": int(((ch.get("statistics") or {}).get("subscriberCount")) or 0),
        "video_count": int(((ch.get("statistics") or {}).get("videoCount")) or 0),
    }
    uploads_pl = (
        (ch.get("contentDetails") or {}).get("relatedPlaylists", {}).get("uploads")
    )
    if not uploads_pl:
        return channel_meta, []

    video_ids: list[str] = []
    page_token: str | None = None
    while True:
        pl_resp = (
            yt.playlistItems()
            .list(part="contentDetails", playlistId=uploads_pl, maxResults=50, pageToken=page_token)
            .execute()
        )
        for item in pl_resp.get("items") or []:
            vid = (item.get("contentDetails") or {}).get("videoId")
            if vid:
                video_ids.append(vid)
        page_token = pl_resp.get("nextPageToken")
        if not page_token:
            break

    videos: list[dict[str, Any]] = []
    for i in range(0, len(video_ids), 50):
        chunk = video_ids[i : i + 50]
        v_resp = (
            yt.videos()
            .list(part="snippet,status,statistics,contentDetails", id=",".join(chunk))
            .execute()
        )
        for v in v_resp.get("items") or []:
            snip = v.get("snippet") or {}
            st = v.get("status") or {}
            cd = v.get("contentDetails") or {}
            stats = v.get("statistics") or {}
            dur_iso = cd.get("duration") or ""
            title = snip.get("title") or ""
            desc = snip.get("description") or ""
            off_niche_flag, off_niche_why = is_off_niche(slot_id, title, desc)
            videos.append(
                {
                    "video_id": v["id"],
                    "title": title,
                    "published_at": snip.get("publishedAt") or "",
                    "privacy_status": st.get("privacyStatus") or "",
                    "publish_at": st.get("publishAt") or "",
                    "upload_status": st.get("uploadStatus") or "",
                    "made_for_kids": bool(st.get("selfDeclaredMadeForKids", False)),
                    "duration_iso": dur_iso,
                    "duration_sec": parse_iso8601_duration_seconds(dur_iso),
                    "definition": (cd.get("definition") or "").lower(),
                    "view_count": int(stats.get("viewCount") or 0),
                    "is_duplicate": False,
                    "duplicate_of": "",
                    "off_niche": off_niche_flag,
                    "off_niche_reason": off_niche_why,
                }
            )
    mark_lower_view_duplicates(videos)
    return channel_meta, videos


def _verify_updated_statuses(yt: Any, expected: dict[str, str]) -> dict[str, dict[str, Any]]:
    if not expected:
        return {}
    verified: dict[str, dict[str, Any]] = {}
    ids = list(expected.keys())
    # YouTube Data API v3 can lag 1-5s before reflecting a privacyStatus write in videos.list
    for attempt in range(4):
        if attempt > 0:
            time.sleep(2.5)
        for i in range(0, len(ids), 50):
            chunk = ids[i : i + 50]
            resp = yt.videos().list(part="status", id=",".join(chunk)).execute()
            for item in resp.get("items") or []:
                vid = item["id"]
                actual = ((item.get("status") or {}).get("privacyStatus")) or ""
                verified[vid] = {
                    "expected": expected[vid],
                    "actual": actual,
                    "verified": actual == expected[vid],
                }
        if len(verified) == len(expected) and all(v["verified"] for v in verified.values()):
            break
    return verified


def audit_slot(slot_id: str, apply: bool) -> dict[str, Any]:
    """Audit one slot and optionally apply & verify unlisted<->public transitions."""
    slot_id = canonical_slot(slot_id)
    entry: dict[str, Any] = {
        "slot_id": slot_id,
        "label": SLOTS.get(slot_id, {}).get("label", slot_id),
        "token_ok": False,
        "error": "",
        "channel": {},
        "summary": {
            "total": 0,
            "promoted_to_public": 0,
            "demoted_to_unlisted": 0,
            "unchanged": 0,
            "verified_updates": 0,
            "failed_verifications": 0,
        },
        "changes": [],
        "videos": [],
    }
    try:
        yt = get_yt_service_for_slot(slot_id)
        channel_meta, videos = _fetch_slot_videos(yt, slot_id)
    except Exception as exc:
        entry["error"] = f"{type(exc).__name__}: {exc}"
        return entry

    entry["token_ok"] = True
    entry["channel"] = channel_meta
    entry["summary"]["total"] = len(videos)

    planned_updates: list[tuple[dict[str, Any], str, str]] = []
    for v in videos:
        target, reason = classify_video(slot_id, v)
        v["target_privacy"] = target
        v["reason"] = reason
        v["action"] = (
            "promote_public"
            if target != v["privacy_status"] and target == "public"
            else "demote_unlisted"
            if target != v["privacy_status"] and target == "unlisted"
            else "keep"
        )
        v["applied"] = False
        v["verified_privacy"] = v["privacy_status"]
        if v["action"] != "keep":
            planned_updates.append((v, target, reason))
        else:
            entry["summary"]["unchanged"] += 1

    expected_after: dict[str, str] = {}
    for v, target, reason in planned_updates:
        old_privacy = v["privacy_status"]
        change_rec = {
            "video_id": v["video_id"],
            "title": v["title"],
            "from": old_privacy,
            "to": target,
            "reason": reason,
            "applied": False,
            "verified": False,
            "error": "",
        }
        if apply:
            try:
                yt.videos().update(
                    part="status",
                    body={
                        "id": v["video_id"],
                        "status": {
                            "privacyStatus": target,
                            "selfDeclaredMadeForKids": bool(v["made_for_kids"]),
                        },
                    },
                ).execute()
                v["applied"] = True
                change_rec["applied"] = True
                expected_after[v["video_id"]] = target
                if target == "public":
                    entry["summary"]["promoted_to_public"] += 1
                elif target == "unlisted":
                    entry["summary"]["demoted_to_unlisted"] += 1
            except HttpError as he:
                change_rec["error"] = f"HttpError: {he}"
        else:
            if target == "public":
                entry["summary"]["promoted_to_public"] += 1
            elif target == "unlisted":
                entry["summary"]["demoted_to_unlisted"] += 1
        entry["changes"].append(change_rec)

    if apply and expected_after:
        verified_map = _verify_updated_statuses(yt, expected_after)
        for v in videos:
            if v["video_id"] in verified_map:
                info = verified_map[v["video_id"]]
                v["verified_privacy"] = info["actual"]
        for chg in entry["changes"]:
            vid = chg["video_id"]
            if vid in verified_map:
                chg["verified"] = verified_map[vid]["verified"]
                chg["verified_privacy"] = verified_map[vid]["actual"]
                if chg["verified"]:
                    entry["summary"]["verified_updates"] += 1
                else:
                    entry["summary"]["failed_verifications"] += 1

    entry["videos"] = videos
    return entry


def main(argv: list[str] | None = None) -> int:
    valid_choices = ["all", *SLOTS.keys()]
    parser = argparse.ArgumentParser(
        description="Audit and manage unlisted<->public YouTube video visibility across Harmis channels."
    )
    parser.add_argument(
        "--slot",
        default="all",
        choices=valid_choices,
        help="Target channel slot alias or 'all' (in1, livecut, in3, us1, in2, us5).",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Apply recommended unlisted<->public changes via YouTube Data API (default is dry-run).",
    )
    args = parser.parse_args(argv)

    target_slots = list(DEFAULT_AUDIT_SLOTS) if args.slot == "all" else [canonical_slot(args.slot)]
    report: dict[str, Any] = {
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "mode": "apply" if args.apply else "dry_run",
        "requested_slot": args.slot,
        "slots": {},
    }

    for sid in target_slots:
        res = audit_slot(sid, apply=args.apply)
        report["slots"][sid] = res
        ch_title = res["channel"].get("channel_title") or sid
        if not res["token_ok"]:
            print(f"[{sid}] TOKEN ERROR: {res['error']}")
            continue
        sm = res["summary"]
        print(
            f"[{sid}] {ch_title} | total={sm['total']} | promote={sm['promoted_to_public']} "
            f"| demote={sm['demoted_to_unlisted']} | keep={sm['unchanged']} "
            f"| verified={sm['verified_updates']} failed={sm['failed_verifications']}"
        )
        for chg in res["changes"]:
            err_note = f" | ERROR: {chg['error'][:120]}" if chg.get("error") else ""
            print(
                f"  -> {chg['video_id']}: {chg['from']} -> {chg['to']} "
                f"(applied={chg['applied']}, verified={chg['verified']}) | {chg['reason']} | {chg['title'][:65]}{err_note}"
            )

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Saved audit report: {REPORT_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Account-level YouTube duplicate story/topic guard + cleanup tool.

Prevents multiple channel slots sharing the same Google/YouTube account
(e.g. `UCoi1bx98YVMCo_UbAWRHKYA` in Multi-Niche Playlist Mode) or repeated runs
from EVER uploading the same or overlapping story onto the same YouTube channel.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
from pathlib import Path
from typing import Any

LEDGER_PATH = Path(r"C:\GAMES\project harmis\output\account_topic_ledger.json")

STOPWORDS = {
    "a", "an", "the", "and", "or", "of", "to", "in", "on", "for", "with", "vs", "by", "from", "at",
    "is", "are", "was", "were", "how", "why", "what", "when", "who", "this", "that", "your", "my",
    "ka", "ki", "ke", "mein", "me", "se", "ko", "par", "pe", "ne", "hai", "hain", "tha", "thi", "ho",
    "aur", "bhi", "kya", "jab", "ek", "wala", "wali", "wale", "full", "episode", "ep", "part",
    "official", "video", "shorts", "short", "ytshorts", "youtubeshorts", "reel", "reels",
    "4k", "8k", "hd", "uhd", "2d", "3d", "desi", "toonz", "comedy", "indian", "hindi", "story",
    "storytime", "animation", "animated", "cartoon", "funny", "kaand", "chaos", "scary", "ai",
    "bharat", "itihas", "paisa", "blueprint", "neuralvortex",
}


def extract_topic_tokens(title: str) -> set[str]:
    cleaned = re.sub(r"#[A-Za-z0-9_]+", " ", str(title or "").lower())
    words = re.findall(r"[a-z0-9]+", cleaned)
    tokens: set[str] = set()
    for w in words:
        if w in STOPWORDS:
            continue
        if len(w) < 2 and not w.isdigit():
            continue
        # Normalize simple plurals so samosa/samose, routine/routines match
        if w.endswith("es") and len(w) > 5:
            w_norm = w[:-1]
        elif w.endswith("s") and len(w) > 4:
            w_norm = w[:-1]
        else:
            w_norm = w
        if w_norm == "samose":
            w_norm = "samosa"
        tokens.add(w_norm)
    return tokens


def topics_overlap(title_a: str, title_b: str) -> tuple[bool, float, set[str]]:
    ta = extract_topic_tokens(title_a)
    tb = extract_topic_tokens(title_b)
    if not ta or not tb:
        norm_a = re.sub(r"\W+", "", str(title_a or "").lower())
        norm_b = re.sub(r"\W+", "", str(title_b or "").lower())
        same = bool(norm_a and norm_a == norm_b)
        return same, (1.0 if same else 0.0), set()
    inter = ta & tb
    union = ta | tb
    jacc = len(inter) / max(1, len(union))
    # Any >= 2 shared specific story keywords OR >= 0.34 Jaccard overlap = same story!
    is_dup = (len(inter) >= 2) or (jacc >= 0.34)
    return is_dup, round(jacc, 3), inter


def _parse_iso_duration_sec(dur: str) -> int:
    m = re.match(r"^PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?$", str(dur or ""))
    if not m:
        return 0
    h = int(m.group(1) or 0)
    mi = int(m.group(2) or 0)
    s = int(m.group(3) or 0)
    return h * 3600 + mi * 60 + s


def _is_short_video(title: str, duration_sec: int) -> bool:
    if "#short" in str(title or "").lower():
        return True
    return 0 < duration_sec <= 62


def list_account_videos(yt: Any, max_results: int = 50) -> tuple[str, str, list[dict[str, Any]]]:
    ch_resp = yt.channels().list(part="snippet,contentDetails", mine=True).execute()
    items = ch_resp.get("items") or []
    if not items:
        return "", "", []
    ch = items[0]
    ch_id = str(ch["id"])
    ch_title = str((ch.get("snippet") or {}).get("title") or "")
    uploads_pl = str(((ch.get("contentDetails") or {}).get("relatedPlaylists") or {}).get("uploads") or "")
    if not uploads_pl:
        return ch_id, ch_title, []

    pl_items = yt.playlistItems().list(
        part="contentDetails", playlistId=uploads_pl, maxResults=min(50, max_results)
    ).execute().get("items") or []
    vid_ids = [str(x["contentDetails"]["videoId"]) for x in pl_items if x.get("contentDetails", {}).get("videoId")]
    if not vid_ids:
        return ch_id, ch_title, []

    vids_resp = yt.videos().list(
        part="snippet,status,contentDetails,statistics",
        id=",".join(vid_ids[:50]),
    ).execute().get("items") or []
    out: list[dict[str, Any]] = []
    for v in vids_resp:
        sn = v.get("snippet") or {}
        st = v.get("status") or {}
        cd = v.get("contentDetails") or {}
        stats = v.get("statistics") or {}
        dur_s = _parse_iso_duration_sec(str(cd.get("duration") or ""))
        title = str(sn.get("title") or "")
        out.append({
            "id": str(v["id"]),
            "title": title,
            "privacy": str(st.get("privacyStatus") or ""),
            "publish_at": st.get("publishAt"),
            "published_at": str(sn.get("publishedAt") or ""),
            "duration_sec": dur_s,
            "is_short": _is_short_video(title, dur_s),
            "views": int(stats.get("viewCount") or 0),
            "tokens": sorted(extract_topic_tokens(title)),
        })
    return ch_id, ch_title, out


def load_ledger() -> dict[str, list[dict[str, Any]]]:
    if LEDGER_PATH.exists():
        try:
            return json.loads(LEDGER_PATH.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {}


def record_in_ledger(channel_id: str, video_id: str, title: str, is_short: bool, privacy: str) -> None:
    if not channel_id:
        return
    data = load_ledger()
    arr = data.setdefault(channel_id, [])
    arr = [x for x in arr if x.get("video_id") != video_id]
    arr.append({
        "video_id": video_id,
        "title": title,
        "is_short": bool(is_short),
        "privacy": privacy,
        "tokens": sorted(extract_topic_tokens(title)),
        "recorded_at": dt.datetime.now(dt.timezone.utc).isoformat(),
    })
    data[channel_id] = arr[-200:]
    LEDGER_PATH.parent.mkdir(parents=True, exist_ok=True)
    LEDGER_PATH.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def find_duplicate_on_account(
    yt: Any,
    candidate_title: str,
    is_short: bool = False,
    allow_companion_pair: bool = True,
) -> dict[str, Any] | None:
    """Return existing video dict if `candidate_title` overlaps any active upload on `yt` account.

    If `allow_companion_pair=True`, a 9:16 Short companion is allowed alongside its 16:9 Full Episode
    (1 Long + 1 Short max per story), while blocking any second Long or second Short of that story!
    """
    ch_id, _, live_vids = list_account_videos(yt, max_results=50)
    for v in live_vids:
        # Ignore privatized archival duplicates unless they have a scheduled publishAt
        if v["privacy"] == "private" and not v.get("publish_at"):
            continue
        if allow_companion_pair and bool(v["is_short"]) != bool(is_short):
            continue
        dup, jacc, shared = topics_overlap(candidate_title, v["title"])
        if dup:
            return {
                "channel_id": ch_id,
                "existing_video_id": v["id"],
                "existing_title": v["title"],
                "existing_privacy": v["privacy"],
                "jaccard": jacc,
                "shared_tokens": sorted(shared),
            }

    # Fallback check against local ledger in case YouTube search/playlist index lags by a few seconds
    ledger = load_ledger().get(ch_id, [])
    for entry in ledger:
        if entry.get("privacy") == "private":
            continue
        if allow_companion_pair and bool(entry.get("is_short")) != bool(is_short):
            continue
        dup, jacc, shared = topics_overlap(candidate_title, str(entry.get("title") or ""))
        if dup:
            return {
                "channel_id": ch_id,
                "existing_video_id": entry.get("video_id"),
                "existing_title": entry.get("title"),
                "existing_privacy": entry.get("privacy"),
                "jaccard": jacc,
                "shared_tokens": sorted(shared),
            }
    return None


def set_video_private(yt: Any, video_id: str) -> bool:
    try:
        yt.videos().update(
            part="status",
            body={
                "id": video_id,
                "status": {
                    "privacyStatus": "private",
                    "selfDeclaredMadeForKids": False,
                },
            },
        ).execute()
        return True
    except Exception as exc:
        print(f"[dedup] Failed to privatize {video_id}: {exc}")
        return False


def audit_and_clean_account(yt: Any, dry_run: bool = False) -> dict[str, Any]:
    ch_id, ch_title, vids = list_account_videos(yt, max_results=50)
    # Sort so public & highest-view / newest quality version stays canonical first
    active = [v for v in vids if not (v["privacy"] == "private" and not v.get("publish_at"))]
    # Prefer public over unlisted, higher views, longer/4K recent render
    active.sort(
        key=lambda v: (
            0 if v["privacy"] == "public" else 1,
            -int(v["views"]),
            v["published_at"],
        )
    )
    kept: list[dict[str, Any]] = []
    privatized: list[dict[str, Any]] = []

    for v in active:
        matched_keeper = None
        for k in kept:
            if bool(k["is_short"]) != bool(v["is_short"]):
                continue
            dup, jacc, shared = topics_overlap(v["title"], k["title"])
            if dup:
                matched_keeper = (k, jacc, sorted(shared))
                break
        if matched_keeper is None:
            kept.append(v)
            record_in_ledger(ch_id, v["id"], v["title"], v["is_short"], v["privacy"])
        else:
            keeper, jacc, shared = matched_keeper
            ok = True if dry_run else set_video_private(yt, v["id"])
            if ok and not dry_run:
                record_in_ledger(ch_id, v["id"], v["title"], v["is_short"], "private")
            privatized.append({
                "duplicate_id": v["id"],
                "duplicate_title": v["title"],
                "was_privacy": v["privacy"],
                "kept_canonical_id": keeper["id"],
                "kept_canonical_title": keeper["title"],
                "shared_tokens": shared,
                "jaccard": jacc,
                "privatized": ok and not dry_run,
            })

    return {
        "channel_id": ch_id,
        "channel_title": ch_title,
        "total_scanned": len(vids),
        "kept_active_count": len(kept),
        "duplicates_found": len(privatized),
        "kept": [{"id": k["id"], "privacy": k["privacy"], "is_short": k["is_short"], "views": k["views"], "title": k["title"]} for k in kept],
        "privatized": privatized,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--token", type=Path, default=Path(r"C:\GAMES\project harmis\secrets\yt_in4_bharat_itihas.json"))
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build

    creds = Credentials.from_authorized_user_file(str(args.token))
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
        args.token.write_text(creds.to_json(), encoding="utf-8")
    yt = build("youtube", "v3", credentials=creds)
    report = audit_and_clean_account(yt, dry_run=args.dry_run)
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

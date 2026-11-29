"""Super-Viral Peak-Slot Instagram 9:16 Reel Scheduler & Auto-Drainer.

Runs automatically at India's 5 Super-Viral Peak IST Windows:
  08:30, 12:30, 17:30, 19:45, 21:30 IST

Behavior on each slot:
  1. Pops the next due 9:16 Reel from `pending_ig_mirror_queue.json` whose `scheduled_ist` <= now (+15m).
  2. Attempts zero-touch direct publish via `yt_ig_autosync_bridge` (Instagram Graph API Trial Reel -> Zernio/Upload-Post).
  3. Always mirrors receipt & delivers ready-to-share 9:16 MP4 + Cover + Caption to Telegram `@hnehalbot` if Graph token is not set yet,
     so zero viral peak windows are ever missed!
"""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

from . import store
from .config import DRIVE_VAULT_DIR, ROOT
from .yt_ig_autosync_bridge import drain_pending_ig_queue

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
PEAK_SLOTS = [(8, 30), (12, 30), (17, 30), (19, 45), (21, 30)]
QUEUE_FILE = DRIVE_VAULT_DIR / "Instagram_Reels_Guides" / "ig_super_viral_schedule.json"


def next_viral_slots_ist(count: int, start_now_first: bool = False) -> list[str]:
    now = dt.datetime.now(IST)
    out: list[str] = []
    if start_now_first and count > 0:
        out.append(now.strftime("%Y-%m-%dT%H:%M:%S+05:30"))
    for day_off in range(0, 14):
        d = (now + dt.timedelta(days=day_off)).date()
        for hh, mm in PEAK_SLOTS:
            cand = dt.datetime(d.year, d.month, d.day, hh, mm, tzinfo=IST)
            if cand > now + dt.timedelta(minutes=15):
                out.append(cand.strftime("%Y-%m-%dT%H:%M:%S+05:30"))
                if len(out) >= count:
                    return out
    return out


def run_due_slot() -> dict:
    """Drain any due scheduled 9:16 Reel via Graph API (if token present) + push due slot package to Telegram."""
    api_drain = {}
    try:
        api_drain = drain_pending_ig_queue(limit=2)
    except Exception as e:
        api_drain = {"error": str(e)[:120]}

    if not QUEUE_FILE.exists():
        return {"ok": True, "dispatched": 0, "api_drain": api_drain}

    items = json.loads(QUEUE_FILE.read_text(encoding="utf-8"))
    now = dt.datetime.now(IST)
    dispatched = 0
    for it in items:
        if it.get("status") in ("published", "dispatched"):
            continue
        sched = dt.datetime.fromisoformat(it["scheduled_ist"])
        if sched <= now + dt.timedelta(minutes=20):
            mp4 = Path(it["mp4"])
            msg = (
                f"🔥 [IG SUPER-VIRAL SLOT · {sched.strftime('%d %b %I:%M %p IST')}]\n"
                f"🎬 {it['title']}\n"
                f"🔑 Keyword: {it['keyword']}\n\n"
                f"📋 CAPTION:\n{it['caption'][:700]}\n\n"
                f"💬 STARTER COMMENT:\n{it['starter_comment']}"
            )
            ok = store.telegram(msg, file=mp4 if mp4.exists() else None)
            it["status"] = "dispatched" if ok else "pending"
            it["dispatched_at"] = now.isoformat()
            dispatched += 1
            break  # 1 Reel per viral peak window so spacing stays organic!

    QUEUE_FILE.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"ok": True, "dispatched": dispatched, "api_drain": api_drain}


if __name__ == "__main__":
    print(json.dumps(run_due_slot(), ensure_ascii=False, indent=2))

"""Super-Viral Peak-Slot Instagram 9:16 Reel Scheduler & Auto-Drainer.

Runs automatically at India's 5 Super-Viral Peak IST Windows:
  08:30, 12:30, 17:30, 19:45, 21:30 IST

Behavior on each slot:
  1. Pops the next due 9:16 Reel from `ig_super_viral_schedule.json` whose `scheduled_ist` <= now (+20m).
  2. Attempts zero-touch direct publish via `yt_ig_autosync_bridge` (Instagram Graph API Trial Reel -> Zernio/Upload-Post).
  3. Always mirrors receipt & delivers ready-to-share 9:16 MP4 + Cover + Caption to Telegram `@hnehalbot` when Graph token is not set yet,
     so zero viral peak windows are ever missed!
"""
from __future__ import annotations

import datetime as dt
import json
import shutil
import sys
from pathlib import Path

from . import store
from .config import DRIVE_VAULT_DIR, ROOT
from .yt_ig_autosync_bridge import drain_pending_ig_mirrors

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


def init_10_reel_schedule(stage_dir: Path | None = None) -> list[dict]:
    vault_ig = QUEUE_FILE.parent / "Ready_9x16_Reels"
    vault_ig.mkdir(parents=True, exist_ok=True)
    out_root = ROOT / "output"
    st = stage_dir or (out_root / "_ig_stage")

    candidates = [
        ("2026-11-29_voicestudio-open-source", (st / "reel2_ig.mp4") if (st / "reel2_ig.mp4").exists() else (out_root / "2026-11-29_voicestudio-open-source/video.mp4"), out_root / "2026-11-29_voicestudio-open-source/cover.jpg", out_root / "2026-11-29_voicestudio-open-source/script.json"),
        ("2026-11-29_notebooklm-podcast-notes", (st / "reel3_ig.mp4") if (st / "reel3_ig.mp4").exists() else (out_root / "2026-11-29_notebooklm-podcast-notes/video.mp4"), out_root / "2026-11-29_notebooklm-podcast-notes/cover.jpg", out_root / "2026-11-29_notebooklm-podcast-notes/script.json"),
        ("2026-11-29_free-n8n-ai-agent", (st / "reel4_ig.mp4") if (st / "reel4_ig.mp4").exists() else (out_root / "2026-11-29_free-n8n-ai-agent/video.mp4"), out_root / "2026-11-29_free-n8n-ai-agent/cover.jpg", out_root / "2026-11-29_free-n8n-ai-agent/script.json"),
        ("2026-11-29_student-pro-stack", (st / "reel5_ig.mp4") if (st / "reel5_ig.mp4").exists() else (out_root / "2026-11-29_student-pro-stack/video.mp4"), out_root / "2026-11-29_student-pro-stack/cover.jpg", out_root / "2026-11-29_student-pro-stack/script.json"),
        ("in3_quick-commerce-10min-math", out_root / "network/in3_paisa_blueprint/shorts/2026-11-29_s3_quick-commerce-10-minute-delivery/video.mp4", out_root / "network/in3_paisa_blueprint/shorts/2026-11-29_s3_quick-commerce-10-minute-delivery/cover_9x16.jpg", out_root / "network/in3_paisa_blueprint/shorts/2026-11-29_s3_quick-commerce-10-minute-delivery/meta.json"),
        ("2026-11-26_whatsapp-sanchar-shield-editorial", out_root / "2026-11-26_whatsapp-sanchar-shield-editorial/video.mp4", out_root / "2026-11-26_whatsapp-sanchar-shield-editorial/cover.jpg", out_root / "2026-11-26_whatsapp-sanchar-shield-editorial/script.json"),
        ("2026-11-25_free-student-stack-editorial", out_root / "2026-11-25_free-student-stack-editorial/video.mp4", out_root / "2026-11-25_free-student-stack-editorial/cover.jpg", out_root / "2026-11-25_free-student-stack-editorial/script.json"),
        ("2026-11-24_ai-voice-clone-scam-editorial", out_root / "2026-11-24_ai-voice-clone-scam-editorial/video.mp4", out_root / "2026-11-24_ai-voice-clone-scam-editorial/cover.jpg", out_root / "2026-11-24_ai-voice-clone-scam-editorial/script.json"),
        ("2026-11-22_upi-scam-shield-editorial", out_root / "2026-11-22_upi-scam-shield-editorial/video.mp4", out_root / "2026-11-22_upi-scam-shield-editorial/cover.jpg", out_root / "2026-11-22_upi-scam-shield-editorial/script.json"),
        ("2026-11-22_mirror-prompt-editorial", out_root / "2026-11-22_mirror-prompt-editorial/video.mp4", out_root / "2026-11-22_mirror-prompt-editorial/cover.jpg", out_root / "2026-11-22_mirror-prompt-editorial/script.json"),
    ]

    slots = next_viral_slots_ist(len(candidates), start_now_first=True)
    entries: list[dict] = []
    for idx, ((slug, mp4, cov, meta_p), slot_ist) in enumerate(zip(candidates, slots)):
        if not mp4.exists():
            continue
        d = json.loads(meta_p.read_text(encoding="utf-8")) if meta_p.exists() else {}
        dst_mp4 = vault_ig / f"{idx + 1:02d}_{slug}.mp4"
        dst_cov = vault_ig / f"{idx + 1:02d}_{slug}_cover.jpg"
        shutil.copy2(mp4, dst_mp4)
        if cov.exists():
            shutil.copy2(cov, dst_cov)
        kw = d.get("keyword") or d.get("dm_keyword") or "AI"
        title = d.get("yt_title") or d.get("title") or slug
        cap = d.get("ig_caption") or d.get("description") or title
        starter = d.get("ig_first_comment") or f'Comment "{kw}" & follow @neuralvortex_ai — Free 4-Page Step-by-Step PDF Kit seedha DM mein 🚀'
        entries.append({
            "slot_number": idx + 1,
            "slug": slug,
            "title": title,
            "keyword": kw,
            "scheduled_ist": slot_ist,
            "mp4": str(dst_mp4),
            "cover": str(dst_cov) if dst_cov.exists() else "",
            "caption": cap,
            "starter_comment": starter,
            "status": "scheduled",
        })
    QUEUE_FILE.write_text(json.dumps(entries, ensure_ascii=False, indent=2), encoding="utf-8")
    return entries


def run_due_slot() -> dict:
    """Drain any due scheduled 9:16 Reel via Graph API (if token present) + push due slot package to Telegram."""
    api_drain = {}
    try:
        api_drain = drain_pending_ig_mirrors()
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
                f"📋 CAPTION:\n{it['caption'][:650]}\n\n"
                f"💬 STARTER COMMENT:\n{it['starter_comment']}"
            )
            ok = store.telegram(msg, file=mp4 if mp4.exists() else None)
            it["status"] = "dispatched" if ok else "pending"
            it["dispatched_at"] = now.isoformat()
            dispatched += 1
            break

    QUEUE_FILE.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"ok": True, "dispatched": dispatched, "api_drain": api_drain}


if __name__ == "__main__":
    if "--init" in sys.argv:
        st_arg = Path(sys.argv[sys.argv.index("--init") + 1]) if len(sys.argv) > sys.argv.index("--init") + 1 else None
        made = init_10_reel_schedule(st_arg)
        print(json.dumps({"queued": len(made), "slots": [(x["slot_number"], x["scheduled_ist"], x["keyword"], x["slug"]) for x in made]}, ensure_ascii=False, indent=2))
    else:
        print(json.dumps(run_due_slot(), ensure_ascii=False, indent=2))

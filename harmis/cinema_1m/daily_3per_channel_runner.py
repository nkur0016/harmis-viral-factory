"""Guaranteed 3 Videos/Day/Channel 1M Cinema Automation Engine + 3-Gate QA + 3-Tier Quota Uploader."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

from .. import llm_router, store
from ..hybrid_publisher import find_chrome_cdp_endpoint, upload_via_chrome_cdp_studio
from ..network.channels import get_channel, next_topic
from .cinema_producer import produce_1m_cinema
from .niche_strategy_1m import CHANNEL_STRATEGIES, ensure_1m_topics_queued, get_channel_1m_strategy

VISUAL_CRITIC_PY = Path(
    r"C:\Users\kurve\.gemini\config\plugins\harmis-creator-os\skills\visual-self-critic\scripts\inspect_visuals.py"
)
AUDIO_READER_PY = Path(
    r"C:\Users\kurve\.gemini\config\plugins\harmis-creator-os\skills\audio-self-reader\scripts\read_audio.py"
)
VIDEO_QA_PY = Path(
    r"C:\Users\kurve\.gemini\config\plugins\harmis-creator-os\skills\video-qa\scripts\checks.py"
)
DAILY_LOG_PATH = Path(r"C:\GAMES\project harmis\output\daily_1m_factory_log.json")
PENDING_YT_QUEUE = Path(r"D:\yt_empire\config\pending_youtube_uploads.json")

WAVE_FORMATS = {
    1: ("short", 0),   # 07:30 IST — 9:16 1M Blender 3D Hook Short #1
    2: ("long", 0),    # 13:30 IST — 16:9 1M Blender 3D Documentary (~2.5-3.5m)
    3: ("short", 1),   # 19:30 IST — 9:16 1M Blender 3D Short #2
}


def verify_three_gate_qa(video_path: Path, is_short: bool) -> dict[str, Any]:
    """Run all 3 mandatory Harmis Creator OS v2 QA gates sequentially (`inspect_visuals`, `read_audio`, `checks.py`)."""
    qa_dir = video_path.parent / "_qa_3gate"
    qa_dir.mkdir(parents=True, exist_ok=True)

    vis_cmd = [sys.executable, str(VISUAL_CRITIC_PY)]
    if is_short:
        vis_cmd.append("--short")
    vis_cmd += ["--out", str(qa_dir), str(video_path)]
    r_vis = subprocess.run(vis_cmd, capture_output=True, text=True)

    r_aud = subprocess.run(
        [sys.executable, str(AUDIO_READER_PY), "--out", str(qa_dir), str(video_path)],
        capture_output=True,
        text=True,
    )
    r_chk = subprocess.run(
        [sys.executable, str(VIDEO_QA_PY), str(video_path)],
        capture_output=True,
        text=True,
    )

    vis_json = {}
    aud_json = {}
    try:
        m = re.search(r"\{[\s\S]*\}", r_vis.stdout)
        if m:
            vis_json = json.loads(m.group(0))
    except Exception:
        pass
    try:
        m = re.search(r"\{[\s\S]*\}", r_aud.stdout)
        if m:
            aud_json = json.loads(m.group(0))
    except Exception:
        pass

    passed = (
        r_vis.returncode == 0
        and vis_json.get("verdict") == "PASS"
        and r_aud.returncode == 0
        and aud_json.get("verdict") == "PASS"
        and r_chk.returncode == 0
    )
    return {
        "passed": passed,
        "qa_dir": str(qa_dir),
        "visual": vis_json,
        "audio": aud_json,
        "checks_stdout": r_chk.stdout.strip(),
        "checks_exit": r_chk.returncode,
    }


def _extract_meaningful_word(hook: str) -> str:
    stop = {"what", "when", "why", "your", "this", "that", "with", "from", "inside", "actually", "happens"}
    for w in re.findall(r"[A-Za-z]{4,}", hook):
        if w.lower() not in stop:
            return w.lower()
    words = re.findall(r"[A-Za-z]{4,}", hook)
    return words[-1].lower() if words else "truth"


def _normalize_short_beats(beats: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Enforce exact word counts (5..8 per line; 8..12 for beat 0) and seamless loop rules cleanly."""
    clean_beats: list[dict[str, Any]] = []
    for idx, b in enumerate(beats[:12]):
        txt = re.sub(r"\s+", " ", str(b.get("voice") or "")).strip()
        toks = txt.split()
        if idx == 0 and len(toks) < 8:
            toks = ["What", "actually", *toks][:8]
        if len(toks) > 8:
            toks = toks[:8]
        elif len(toks) < 5:
            toks = (toks + ["happens", "right", "now", "inside"])[:5]
        b2 = dict(b)
        b2["voice"] = " ".join(toks)
        clean_beats.append(b2)

    if len(clean_beats) >= 2:
        echo_w = _extract_meaningful_word(clean_beats[0]["voice"])
        last_txt = clean_beats[-1]["voice"].rstrip(".!?")
        if not any(last_txt.lower().endswith(" " + c) for c in ("why", "how", "that", "because", "when")):
            base_w = last_txt.split()[:5]
            if echo_w not in " ".join(base_w).lower():
                base_w.append(echo_w)
            clean_beats[-1]["voice"] = (" ".join(base_w[:7]) + " why").strip()
        else:
            clean_beats[-1]["voice"] = last_txt
    return clean_beats


def draft_1m_plan_via_llm(slot: str, topic: str, is_short: bool) -> dict[str, Any]:
    """Generate a high-retention 1M-grade Blender-3D Cinema plan for an upcoming topic via LLM router."""
    cfg = get_channel_1m_strategy(slot)
    ch = get_channel(slot)
    lang_note = "conversational Hinglish in Roman script (Latin letters only, zero Devanagari)" if cfg["lang"] == "hi" else "sharp punchy English"

    if is_short:
        prompt = (
            f"Create a 1M-view viral YouTube Short documentary script in {lang_note} for '{ch['name']}' "
            f"(Style benchmark: {cfg['benchmark']}).\n"
            f"Topic: {topic}\n\n"
            "STRICT RULES:\n"
            "- Return ONLY valid JSON with keys: title, thumb_words, hook_badge, description, tags, pinned_comment, "
            "ig_caption, ig_first_comment, mixkit_queries (array of 6 English visual search slugs like 'microchip', 'server-room'), "
            "sources (array of 2 real authoritative domain URLs like 'https://www.nih.gov/'), beats (array of exactly 11 objects).\n"
            "- Each beat has: voice, sfx (one of impact, whoosh, subdrop, tick, riser, shutter).\n"
            "- Beat 0 voice MUST be EXACTLY 8 words, start with immediate physical stakes (NO 'did you know', 'hey guys', 'today', 'welcome', 'in this video'), and include 'actually', 'why', 'wrong', 'secret', or 'never'.\n"
            "- Every beat voice MUST have 5 to 8 words MAX (never >8 words, no domain dots inside spoken lines).\n"
            "- Beat 10 (last beat) MUST end WITHOUT punctuation (. ! ?), echo a keyword (>3 letters) from Beat 0, and end with 'why' or 'how' or 'that' so Beat 10 reads grammatically straight back into Beat 0!\n"
            "- title: 35-52 chars curiosity gap + '#shorts', NOT all caps, NOT repeating thumb_words.\n"
            "- thumb_words: 2 to 3 bold uppercase impact words MAX.\n"
            "- hook_badge: 2 to 4 uppercase words for muted frame-0 scrollers."
        )
    else:
        prompt = (
            f"Create a 1M-view 2.5-to-3-minute YouTube Long-Form documentary script in {lang_note} for '{ch['name']}' "
            f"(Style benchmark: {cfg['benchmark']}).\n"
            f"Topic: {topic}\n\n"
            "STRICT RULES:\n"
            "- Return ONLY valid JSON with keys: title, thumb_words, hook_badge, description (include clickable 0:00 chapter timestamps), "
            "tags, pinned_comment, ig_caption, ig_first_comment, mixkit_queries (8 clean English slugs), sources (2 real authoritative URLs), "
            "beats (array of 18 objects totaling ~380-440 spoken words).\n"
            "- Structure beats across 4 chapters: Paradox Hook (beats 0-3), Investigation (4-9), Midpoint Escalation Twist (10-14), Open Bridge Finale (15-17).\n"
            "- Each beat has: voice (18-26 words natural documentary sentence), sfx (impact/whoosh/subdrop/tick/riser), "
            "and optional chapter_title on the first beat of chapters 1-4 (e.g. 'CHAPTER 01 — THE PARADOX').\n"
            "- title: 42-55 chars high-CTR mystery title (NO '#shorts', NO all caps).\n"
            "- thumb_words: 2-3 bold uppercase words different from title."
        )

    raw = llm_router.chat_json(prompt, system="You are an elite Zack D. Films / Fern 1M-view YouTube director.", temperature=0.55)
    beats = _normalize_short_beats(raw["beats"]) if is_short else list(raw["beats"])
    return {
        "topic": topic,
        "title": str(raw["title"]).strip(),
        "thumb_words": str(raw.get("thumb_words") or "HIDDEN TRUTH").strip().upper(),
        "hook_badge": str(raw.get("hook_badge") or "LOOK CLOSER").strip().upper(),
        "description": str(raw.get("description") or f"{topic}\n\n#Documentary").strip(),
        "tags": list(raw.get("tags") or ch.get("keywords", [])),
        "pinned_comment": str(raw.get("pinned_comment") or f"Comment {ch.get('dm_keyword', 'INFO')} below!").strip(),
        "ig_caption": str(raw.get("ig_caption") or raw["title"]).strip(),
        "ig_first_comment": str(raw.get("ig_first_comment") or "Watch till the loop!").strip(),
        "mixkit_queries": list(raw.get("mixkit_queries") or cfg["default_queries"]),
        "sources": list(raw.get("sources") or ["https://www.britannica.com/", "https://www.reuters.com/"]),
        "archetype": cfg["archetype"],
        "beats": beats,
    }


def _queue_overflow_item(slot: str, work_dir: Path, title: str, reason: str) -> None:
    PENDING_YT_QUEUE.parent.mkdir(parents=True, exist_ok=True)
    items = json.loads(PENDING_YT_QUEUE.read_text(encoding="utf-8")) if PENDING_YT_QUEUE.exists() else []
    meta = json.loads((work_dir / "meta.json").read_text(encoding="utf-8"))
    items.append({
        "slot": slot,
        "work_dir": str(work_dir),
        "mp4": meta["video"],
        "thumbnail": meta["thumbnail"],
        "title": title,
        "description": meta["description"],
        "reason": reason,
        "queued_at": dt.datetime.now(dt.timezone.utc).isoformat(),
    })
    PENDING_YT_QUEUE.write_text(json.dumps(items, indent=2, ensure_ascii=False), encoding="utf-8")


def _today_upload_count(slot: str) -> int:
    rec_f = Path(r"C:\GAMES\project harmis\output\master_upload_receipts.json")
    if not rec_f.exists():
        return 0
    ist = dt.timezone(dt.timedelta(hours=5, minutes=30))
    today_ist = dt.datetime.now(ist).strftime("%Y-%m-%d")
    data = json.loads(rec_f.read_text(encoding="utf-8")).get("uploads", {})
    return sum(
        1
        for k, r in data.items()
        if not str(k).startswith("live:")
        and str(r.get("slot_id") or "").lower() == slot
        and str(r.get("uploaded_at") or "").startswith(today_ist)
        and not r.get("skipped_duplicate_of")
    )


def _upload_quota_proof(slot: str, work_dir: Path, title: str, privacy: str = "private") -> dict[str, Any]:
    tools_dir = r"C:\GAMES\project harmis\tools"
    if tools_dir not in sys.path:
        sys.path.insert(0, tools_dir)
    import master_youtube_hub as hub

    try:
        res = hub.run_upload_wave(slot, limit=1, target_mp4=str(work_dir / "video.mp4"))
        if res:
            return {"tier": "api_v3", "ok": True, "receipt": res[0]}
    except Exception as exc:
        err_s = str(exc)
        if "quotaExceeded" in err_s:
            meta = json.loads((work_dir / "meta.json").read_text(encoding="utf-8"))
            if find_chrome_cdp_endpoint():
                ch = get_channel(slot)
                conn_f = Path(r"C:\GAMES\project harmis\channels") / ch["id"] / "connected_channel.json"
                cid = json.loads(conn_f.read_text(encoding="utf-8")).get("youtube_channel_id") if conn_f.exists() else None
                cdp = upload_via_chrome_cdp_studio(
                    mp4_path=Path(meta["video"]),
                    title=title,
                    description=meta["description"],
                    visibility=privacy.upper(),
                    channel_id=cid,
                )
                return {"tier": "chrome_cdp", "ok": True, "receipt": cdp}
            _queue_overflow_item(slot, work_dir, title, "quotaExceeded")
            return {"tier": "queued_after_reset", "ok": False, "error": err_s[:220]}
        return {"tier": "api_error", "ok": False, "error": err_s[:220]}
    return {"tier": "api_v3", "ok": False, "error": "no_upload_returned"}


def run_wave(wave: int, slots: list[str], do_upload: bool, dry_run: bool) -> list[dict[str, Any]]:
    mode_name, slot_index = WAVE_FORMATS[wave]
    is_short = mode_name == "short"
    reports: list[dict[str, Any]] = []

    tools_dir = r"C:\GAMES\project harmis\tools"
    if tools_dir not in sys.path:
        sys.path.insert(0, tools_dir)
    import master_youtube_hub as hub

    for slot in slots:
        slot = slot.strip().lower()
        cfg = get_channel_1m_strategy(slot)
        ensure_1m_topics_queued(slot)
        ch_id = cfg["channel_id"]

        # Verify slot OAuth health cleanly before spending compute
        try:
            hub.get_yt_service_for_slot(slot)
        except Exception as auth_exc:
            msg = f"[{slot}] Token expired/disconnected — skipped ({str(auth_exc)[:90]})"
            print(msg, flush=True)
            reports.append({"slot": slot, "status": "skipped_auth", "error": msg})
            continue

        already = _today_upload_count(slot)
        if already >= 3:
            print(f"[{slot}] Already reached 3/3 today ({already}/3) — skipping.", flush=True)
            reports.append({"slot": slot, "status": "already_3_of_3", "today_uploads": already})
            continue

        topic, _ = next_topic(ch_id)
        print(f"\n[wave {wave} | {slot}] Topic: {topic} | is_short={is_short}", flush=True)
        if dry_run:
            reports.append({"slot": slot, "status": "dry_run_ready", "topic": topic, "is_short": is_short})
            continue

        plan = draft_1m_plan_via_llm(slot, topic, is_short=is_short)
        work_dir = produce_1m_cinema(slot, plan=plan, is_short=is_short, slot_index=slot_index)
        qa = verify_three_gate_qa(work_dir / "video.mp4", is_short=is_short)
        rec: dict[str, Any] = {
            "slot": slot,
            "wave": wave,
            "topic": topic,
            "title": plan["title"],
            "work_dir": str(work_dir),
            "qa_passed": qa["passed"],
            "qa": qa,
        }
        if not qa["passed"]:
            print(f"[{slot}] BLOCKED UPLOAD — 3-Gate QA FAILED!", flush=True)
            rec["status"] = "qa_failed"
            reports.append(rec)
            continue

        if do_upload:
            rec["upload"] = _upload_quota_proof(slot, work_dir, plan["title"], privacy="private")
            rec["status"] = "scheduled" if rec["upload"].get("ok") else rec["upload"].get("tier")
        else:
            rec["status"] = "qa_passed_local"
        reports.append(rec)

    DAILY_LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    hist = json.loads(DAILY_LOG_PATH.read_text(encoding="utf-8")) if DAILY_LOG_PATH.exists() else []
    hist.append({"ts": dt.datetime.now(dt.timezone.utc).isoformat(), "wave": wave, "reports": reports})
    DAILY_LOG_PATH.write_text(json.dumps(hist[-30:], indent=2, ensure_ascii=False), encoding="utf-8")

    try:
        summary_lines = [f"{r['slot']}: {r.get('status')} ({r.get('title', '')[:42]})" for r in reports]
        store.telegram(f"🎬 Harmis 1M Wave {wave} Report\n" + "\n".join(summary_lines))
    except Exception:
        pass
    return reports


def main() -> int:
    ap = argparse.ArgumentParser(description="Harmis 1M Cinema 3/Day/Channel Runner")
    ap.add_argument("--wave", default="1", choices=["1", "2", "3", "all"])
    ap.add_argument("--slots", default=",".join(CHANNEL_STRATEGIES.keys()))
    ap.add_argument("--upload", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    slots = [s.strip().lower() for s in args.slots.split(",") if s.strip()]
    waves = [1, 2, 3] if args.wave == "all" else [int(args.wave)]
    all_rep: list[dict[str, Any]] = []
    for w in waves:
        all_rep.extend(run_wave(w, slots=slots, do_upload=args.upload, dry_run=args.dry_run))
    print(json.dumps(all_rep, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

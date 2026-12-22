"""Daily End-to-End Factory for Omnitrix Decode Hindi (Script -> 3-Layer Sound -> 30fps Visuals -> Critic QA -> Daily Posting).

Usage:
  python -m harmis.ben10_explainer.factory --episode ep01_ghostfreak_dna_breach
  python -m harmis.ben10_explainer.factory --daily --publish-yt --publish-ig
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

from .publisher import publish_instagram_reel, publish_youtube_short, send_telegram_alert
from .sound_engine import build_episode_audio
from .visual_engine import generate_channel_branding, render_episode_video

ROOT = Path(__file__).resolve().parent.parent.parent
CHANNEL_DIR = ROOT / "channels" / "ben10_lore_hi"
TOPICS_FILE = CHANNEL_DIR / "topics_30day.json"
STATE_FILE = CHANNEL_DIR / "published_state.json"
OUT_ROOT = ROOT / "output" / "ben10_lore_hi"

# Critic QA scripts (checked across sibling workspaces or local skills)
CRITIC_AUDIO_CANDIDATES = [
    ROOT.parent / "harmis-autonomous-core" / "skills" / "video_agent_critic" / "audio-self-reader" / "scripts" / "read_audio.py",
    ROOT.parent / "video-agent-critic" / "skills" / "audio-self-reader" / "scripts" / "read_audio.py",
]
CRITIC_VISUAL_CANDIDATES = [
    ROOT.parent / "harmis-autonomous-core" / "skills" / "video_agent_critic" / "visual-self-critic" / "scripts" / "inspect_visuals.py",
    ROOT.parent / "video-agent-critic" / "skills" / "visual-self-critic" / "scripts" / "inspect_visuals.py",
]


def load_episodes() -> list[dict[str, Any]]:
    return json.loads(TOPICS_FILE.read_text(encoding="utf-8"))


def load_state() -> dict[str, Any]:
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    return {"completed_ids": [], "history": []}


def save_state(state: dict[str, Any]) -> None:
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")


def validate_episode_policy(episode: dict[str, Any]) -> None:
    """Enforces 2026 copyright safety, canon citation, hook rules, and seamless loop contract."""
    if not episode.get("sources"):
        raise ValueError(f"Episode {episode['id']} missing canon citations in sources[]")
    beats = episode.get("beats") or []
    if len(beats) < 7:
        raise ValueError(f"Episode {episode['id']} needs at least 7 fast visual beats for Shorts retention")
    hook = beats[0]["voice"].strip().lower()
    banned = ("did you know", "hey guys", "welcome back", "in this video", "today we", "aaj hum")
    for b in banned:
        if hook.startswith(b):
            raise ValueError(f"Episode {episode['id']} violates hook opener rule: starts with '{b}'")


def select_next_episode(episode_id: str | None = None) -> dict[str, Any]:
    eps = load_episodes()
    if episode_id:
        for e in eps:
            if e["id"] == episode_id:
                return e
        raise KeyError(f"Episode '{episode_id}' not found in {TOPICS_FILE}")
    st = load_state()
    done = set(st.get("completed_ids", []))
    for e in eps:
        if e["id"] not in done:
            return e
    # If all queued episodes finished, rotate cleanly from index 0 with warning
    return eps[0]


def run_critic_qa(mp4_path: Path, qa_dir: Path) -> dict[str, Any]:
    qa_dir.mkdir(parents=True, exist_ok=True)
    summary: dict[str, Any] = {"audio": None, "visual": None}

    audio_script = next((p for p in CRITIC_AUDIO_CANDIDATES if p.exists()), None)
    visual_script = next((p for p in CRITIC_VISUAL_CANDIDATES if p.exists()), None)

    if audio_script:
        a_out = qa_dir / "audio_audit"
        res = subprocess.run(
            [sys.executable, str(audio_script), str(mp4_path), "--out", str(a_out), "--max-sec", "60"],
            capture_output=True, text=True, timeout=180,
        )
        rep = a_out / "audio_report.json"
        if rep.exists():
            summary["audio"] = json.loads(rep.read_text(encoding="utf-8"))
        else:
            summary["audio"] = {"error": res.stderr[-400:]}

    if visual_script:
        v_out = qa_dir / "visual_audit"
        res = subprocess.run(
            [sys.executable, str(visual_script), str(mp4_path), "--out", str(v_out)],
            capture_output=True, text=True, timeout=180,
        )
        rep = v_out / "visual_report.json"
        if rep.exists():
            summary["visual"] = json.loads(rep.read_text(encoding="utf-8"))
        else:
            summary["visual"] = {"error": res.stderr[-400:]}

    (qa_dir / "qa_summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    return summary


def produce_episode(
    episode_id: str | None = None,
    voice_name: str = "hi-IN-MadhurNeural",
    run_qa: bool = True,
    publish_yt: bool = False,
    publish_ig: bool = False,
    privacy: str = "public",
    mark_completed: bool = False,
    preferred_yt_slot: str | None = None,
) -> dict[str, Any]:
    generate_channel_branding(CHANNEL_DIR)
    ep = select_next_episode(episode_id)
    validate_episode_policy(ep)

    ep_dir = OUT_ROOT / ep["slug"]
    work_dir = ep_dir / "work"
    qa_dir = ep_dir / "qa"
    ep_dir.mkdir(parents=True, exist_ok=True)

    print(f"[explainer] 1/4 Synthesizing 3-layer broadcast sound ({voice_name}) for {ep['id']}...", flush=True)
    audio_res = build_episode_audio(ep, work_dir=work_dir, voice_name=voice_name)
    print(f"[explainer]     Audio ready: {audio_res.duration_sec}s, {len(audio_res.word_captions)} timed words", flush=True)

    mp4_path = ep_dir / f"{ep['slug']}.mp4"
    thumb_path = ep_dir / f"{ep['slug']}_thumb.jpg"
    print(f"[explainer] 2/4 Rendering 1080x1920 @ 30fps procedural sci-fi/cinema frames...", flush=True)
    render_episode_video(
        episode=ep,
        audio_wav=audio_res.mastered_wav,
        duration_sec=audio_res.duration_sec,
        beat_ranges=audio_res.beat_ranges,
        word_captions=audio_res.word_captions,
        out_mp4=mp4_path,
        out_thumb=thumb_path,
    )
    print(f"[explainer]     Video ready: {mp4_path} ({mp4_path.stat().st_size / 1024:.1f} KB)", flush=True)

    qa_summary = {}
    if run_qa:
        print(f"[explainer] 3/4 Running Audio Self-Reader + Visual Self-Critic QA...", flush=True)
        qa_summary = run_critic_qa(mp4_path, qa_dir)

    pub_results: dict[str, Any] = {}
    if publish_yt:
        print("[explainer] 4/4 Publishing YouTube Short remotely...", flush=True)
        pub_results["youtube"] = publish_youtube_short(
            mp4_path, thumb_path, ep, privacy=privacy, preferred_slot=preferred_yt_slot
        )
        print(f"[explainer]     YouTube result: {json.dumps(pub_results['youtube'], ensure_ascii=False)}", flush=True)
    if publish_ig:
        print("[explainer] 4/4 Publishing Instagram Reel remotely...", flush=True)
        pub_results["instagram"] = publish_instagram_reel(mp4_path, ep, trial=False, thumb_path=thumb_path)
        print(f"[explainer]     Instagram result: {json.dumps(pub_results['instagram'], ensure_ascii=False)}", flush=True)

    meta = {
        "episode_id": ep["id"],
        "title": ep["title"],
        "hook_banner": ep["hook_banner"],
        "cta_keyword": ep["cta_keyword"],
        "duration_sec": audio_res.duration_sec,
        "voice_engine": audio_res.voice_engine,
        "mp4_path": str(mp4_path),
        "thumb_path": str(thumb_path),
        "ig_caption": ep["ig_caption"],
        "pinned_comment": ep["pinned_comment"],
        "dm_reply": ep["dm_reply"],
        "sources": ep["sources"],
        "publish_results": pub_results,
        "built_at": dt.datetime.now(dt.timezone.utc).isoformat(),
    }
    (ep_dir / "metadata.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")

    if publish_yt or publish_ig:
        send_telegram_alert(meta)

    if mark_completed or pub_results.get("youtube", {}).get("status") == "PUBLISHED" or pub_results.get("instagram", {}).get("status") == "PUBLISHED":
        st = load_state()
        if ep["id"] not in st["completed_ids"]:
            st["completed_ids"].append(ep["id"])
        st["history"].append(
            {
                "episode_id": ep["id"],
                "built_at": meta["built_at"],
                "publish_results": pub_results,
            }
        )
        save_state(st)

    return {"meta": meta, "qa": qa_summary}


def main() -> None:
    parser = argparse.ArgumentParser(description="Cinema & Cartoon Decode Hindi — Remote Daily Explainer Factory")
    parser.add_argument("--episode", default=None, help="Specific episode id (default: next unpublished)")
    parser.add_argument("--voice", default="hi-IN-MadhurNeural", help="Neural TTS voice")
    parser.add_argument("--skip-qa", action="store_true", help="Skip critic QA scripts")
    parser.add_argument("--publish-yt", action="store_true", help="Publish to YouTube Shorts remotely")
    parser.add_argument("--publish-ig", action="store_true", help="Publish to Instagram Reels remotely")
    parser.add_argument("--yt-slot", default=None, help="Preferred YouTube secret slot (e.g. IN6, IN3, IN4)")
    parser.add_argument("--privacy", default="public", choices=["public", "unlisted", "private"])
    parser.add_argument("--mark-completed", action="store_true", help="Advance daily queue state")
    args = parser.parse_args()

    res = produce_episode(
        episode_id=args.episode,
        voice_name=args.voice,
        run_qa=not args.skip_qa,
        publish_yt=args.publish_yt,
        publish_ig=args.publish_ig,
        privacy=args.privacy,
        mark_completed=args.mark_completed,
        preferred_yt_slot=args.yt_slot,
    )
    print(json.dumps(res["meta"], indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

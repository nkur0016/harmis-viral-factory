"""End-to-end automated CLI & scheduler orchestrator for MS-Paint History Long-Form YouTube.

Usage:
  python -m harmis.paint_history plan [--topic "..."] [--lang en|hi] [--preview]
  python -m harmis.paint_history render [folder] [--voice ...] [--burn-captions]
  python -m harmis.paint_history publish [folder] [--immediate] [--privacy public|unlisted|private]
  python -m harmis.paint_history all [--topic "..."] [--lang en|hi] [--preview] [--no-upload]
"""
import argparse
import datetime as dt
import json
from pathlib import Path
from typing import Any

from ..config import OUTPUT_DIR, SECRETS_DIR
from .. import store
from . import art_engine, audio_engine, editor, scriptwriter, topics

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
PAINT_OUT = OUTPUT_DIR / "paint_history"
PAINT_OUT.mkdir(parents=True, exist_ok=True)


def _iter_scripts(status: str | None = None):
    for p in sorted(PAINT_OUT.glob("*/script.json")):
        data = json.loads(p.read_text(encoding="utf-8-sig"))
        st = data.get("status", "planned")
        if status is None or st == status:
            yield p, data


def _save_script(path: Path, data: dict[str, Any], **updates):
    data.update(updates)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def _next_publish_slot(lang: str) -> dt.datetime:
    """Pick the next open prime-time slot (18:30 IST / 09:00 EST for EN; 19:00 IST for HI), >=2h out."""
    now = dt.datetime.now(IST)
    taken = {
        s.get("publish_at")
        for _, s in _iter_scripts("scheduled")
        if s.get("publish_at")
    }
    hour, minute = (18, 30) if lang == "en" else (19, 0)
    d = now.date()
    for _ in range(30):
        cand = dt.datetime(d.year, d.month, d.day, hour, minute, tzinfo=IST)
        if cand > now + dt.timedelta(hours=2) and cand.isoformat() not in taken:
            return cand
        d += dt.timedelta(days=1)
    return now + dt.timedelta(hours=4)


def plan_video(topic: str | None = None, lang: str = "en", preview: bool = False) -> Path:
    chosen = topics.pick_topic(topic)
    day = dt.datetime.now(IST).date().isoformat()
    suffix = "_preview" if preview else ""
    slug = f"{day}_{lang}_{topics.slug_of(chosen)}{suffix}"
    folder = PAINT_OUT / slug
    folder.mkdir(parents=True, exist_ok=True)

    script = scriptwriter.generate_script(chosen, lang=lang, preview=preview)
    script["slug"] = slug
    script_path = folder / "script.json"
    _save_script(script_path, script, status="planned")

    # Only consume from queue on full (non-preview, non-custom-override) runs
    if not preview and not topic:
        topics.mark_used(chosen)

    print(f"[paint_pipeline] planned -> {folder}")
    store.telegram(f"📝 Paint-History planned ({lang.upper()}): {script['yt_title']}\nFolder: {folder.name}")
    return folder


def render_folder(folder: Path, voice: str | None = None, burn_captions: bool = False) -> Path:
    script_path = folder / "script.json"
    if not script_path.exists():
        raise FileNotFoundError(f"No script.json in {folder}")
    script = json.loads(script_path.read_text(encoding="utf-8-sig"))

    print(f"[paint_pipeline] === RENDERING: {script['yt_title']} ({folder.name}) ===")
    scene_paths = art_engine.generate_all_assets(script, folder)
    audio_info = audio_engine.build_audio(script, folder, voice_override=voice)
    mp4 = editor.assemble_video(script, audio_info, scene_paths, folder, burn_captions=burn_captions)
    _save_script(script_path, script, status="rendered", duration_s=audio_info["duration_s"])

    ch_txt = "\n".join(f"• {c['timestamp']} {c['title']}" for c in audio_info.get("chapters", []))
    store.telegram(
        f"🎬 Paint-History rendered ({audio_info['duration_s']}s):\n"
        f"{script['yt_title']}\nThumb: {script.get('thumb_text')}\n{ch_txt}"
    )
    return mp4


def render_all(folder: str | None = None, voice: str | None = None, burn_captions: bool = False) -> list[Path]:
    if folder:
        return [render_folder(Path(folder).resolve(), voice=voice, burn_captions=burn_captions)]
    rendered = []
    for p, _ in list(_iter_scripts("planned")):
        try:
            rendered.append(render_folder(p.parent, voice=voice, burn_captions=burn_captions))
        except Exception as e:
            print(f"[paint_pipeline] render failed for {p.parent.name}: {e}")
            store.telegram(f"⚠️ Paint-History render failed ({p.parent.name}): {e}")
    return rendered


def publish_folder(folder: Path, immediate: bool = False, privacy: str = "private") -> str | None:
    script_path = folder / "script.json"
    meta_path = folder / "meta.json"
    mp4 = folder / "video.mp4"
    thumb = folder / "thumbnail.jpg"
    if not (script_path.exists() and meta_path.exists() and mp4.exists()):
        raise FileNotFoundError(f"Missing rendered outputs in {folder}")

    token_file = SECRETS_DIR / "youtube_token.json"
    if not token_file.exists():
        msg = (
            f"⏸️ Paint-History ready locally ({folder.name}) — YouTube OAuth not authorized yet.\n"
            f'Run once: python -c "from harmis.youtube_api import get_service; get_service()"'
        )
        print(f"[paint_pipeline] {msg}")
        store.telegram(msg)
        return None

    from .. import youtube_api as yt

    script = json.loads(script_path.read_text(encoding="utf-8-sig"))
    meta = json.loads(meta_path.read_text(encoding="utf-8-sig"))
    lang = meta.get("lang", script.get("lang", "en"))

    publish_at = None if immediate else _next_publish_slot(lang)
    vid = yt.upload(
        mp4=mp4,
        title=meta["yt_title"],
        description=meta["yt_description"],
        tags=meta.get("yt_tags", []),
        privacy=privacy,
        thumbnail=thumb if thumb.exists() else None,
        made_for_kids=False,
        publish_at=publish_at,
        category_id="27",  # Education
        language=lang,
    )
    store.log_post(folder.name, "youtube_longform", vid, meta)
    if publish_at:
        _save_script(script_path, script, status="scheduled", publish_at=publish_at.isoformat(), youtube_id=vid)
        msg = f"📅 Paint-History scheduled ({publish_at:%d %b %H:%M} IST): https://youtu.be/{vid}\n{meta['yt_title']}"
    else:
        _save_script(script_path, script, status="published", youtube_id=vid)
        msg = f"🚀 Paint-History uploaded ({privacy}): https://youtu.be/{vid}\n{meta['yt_title']}"
    print(f"[paint_pipeline] {msg}")
    store.telegram(msg)
    return vid


def publish_all(folder: str | None = None, immediate: bool = False, privacy: str = "private") -> list[str]:
    if folder:
        vid = publish_folder(Path(folder).resolve(), immediate=immediate, privacy=privacy)
        return [vid] if vid else []
    vids = []
    for p, _ in list(_iter_scripts("rendered")):
        try:
            vid = publish_folder(p.parent, immediate=immediate, privacy=privacy)
            if vid:
                vids.append(vid)
        except Exception as e:
            print(f"[paint_pipeline] publish failed for {p.parent.name}: {e}")
            store.telegram(f"⚠️ Paint-History upload failed ({p.parent.name}): {e}")
    return vids


def main(argv: list[str] | None = None):
    ap = argparse.ArgumentParser(description="MS-Paint History Long-Form Faceless YouTube Pipeline")
    ap.add_argument("cmd", choices=["plan", "render", "publish", "all"], default="all", nargs="?")
    ap.add_argument("folder", nargs="?", default=None, help="Optional specific output folder for render/publish")
    ap.add_argument("--topic", default=None, help="Custom video topic (otherwise uses auto-replenishing queue)")
    ap.add_argument("--lang", choices=["en", "hi"], default="en", help="Narration language: en (default) or hi")
    ap.add_argument("--preview", action="store_true", help="Fast ~60-80s preview build (2 chapters, 3 hero scenes)")
    ap.add_argument("--voice", default=None, help="Optional edge-tts voice override")
    ap.add_argument("--burn-captions", action="store_true", help="Burn subtitles into video.mp4 (SRT always generated)")
    ap.add_argument("--no-upload", action="store_true", help="Skip YouTube upload during `all`")
    ap.add_argument("--immediate", action="store_true", help="Publish immediately instead of scheduling peak slot")
    ap.add_argument("--privacy", choices=["private", "unlisted", "public"], default="private")
    args = ap.parse_args(argv)

    if args.cmd == "plan":
        plan_video(topic=args.topic, lang=args.lang, preview=args.preview)
    elif args.cmd == "render":
        render_all(folder=args.folder, voice=args.voice, burn_captions=args.burn_captions)
    elif args.cmd == "publish":
        publish_all(folder=args.folder, immediate=args.immediate, privacy=args.privacy)
    elif args.cmd == "all":
        folder = plan_video(topic=args.topic, lang=args.lang, preview=args.preview)
        render_folder(folder, voice=args.voice, burn_captions=args.burn_captions)
        if not args.no_upload:
            publish_folder(folder, immediate=args.immediate, privacy=args.privacy)


if __name__ == "__main__":
    main()

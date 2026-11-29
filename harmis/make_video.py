"""Harmis CLI.
  python -m harmis.make_video make  --topic "..."            # script + render (+Telegram preview)
  python -m harmis.make_video make  --script output/x/script.json   # re-render an edited script
  python -m harmis.make_video publish --slug <slug> [--yt public|unlisted|private] [--ig] [--link URL]
"""
import argparse
import datetime as dt
import json
import re
from pathlib import Path

from .config import OUTPUT_DIR
from . import store

RESEARCH = Path(__file__).with_name("research_notes.md")


def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:40]


def make(topic=None, script_path=None, handle="@yourhandle", music=None):
    from .script_gen import generate_script, heuristic_hook_score
    from .render import render
    if script_path:
        script = json.loads(Path(script_path).read_text(encoding="utf-8-sig"))
        folder = Path(script_path).parent
    else:
        notes = RESEARCH.read_text(encoding="utf-8-sig") if RESEARCH.exists() else ""
        script = generate_script(topic, notes)
        # blend LLM score with local heuristic and make sure beat 0 = winning hook
        for h in script["hooks"]:
            h["final"] = round(0.6 * h.get("score", 50) + 0.4 * heuristic_hook_score(h["text"]))
        best = max(script["hooks"], key=lambda h: h["final"])
        script["beats"][0]["voice"] = best["text"]
        script["chosen_hook"] = best
        folder = OUTPUT_DIR / f"{dt.date.today()}_{slugify(script.get('topic') or topic)}"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "script.json").write_text(json.dumps(script, ensure_ascii=False, indent=2), encoding="utf-8")
    mp4 = render(script, folder / "video.mp4", handle=handle, music=Path(music) if music else None)
    hooks = "\n".join(f"{h.get('final', h.get('score'))}  {h['text']}" for h in
                      sorted(script["hooks"], key=lambda h: -h.get("final", h.get("score", 0)))[:3])
    store.telegram(f"New video ready: {script['yt_title']}\nTop hooks:\n{hooks}\n\nslug: {folder.name}", mp4)
    print("DONE:", mp4)
    return folder


def publish(slug, yt_privacy="unlisted", ig=False, link=""):
    folder = OUTPUT_DIR / slug
    script = json.loads((folder / "script.json").read_text(encoding="utf-8-sig"))
    mp4, cover = folder / "video.mp4", folder / "video_cover.jpg"
    if yt_privacy:
        from . import youtube_api as yt
        desc = script["yt_description"] + (f"\n\nLink: {link}" if link else "")
        vid = yt.upload(mp4, script["yt_title"], desc, script["yt_tags"], yt_privacy, cover)
        store.log_post(slug, "youtube", vid, script, link)
        try:
            yt.pin_style_comment(vid, script["pinned_comment"])
        except Exception as e:
            print("[yt] comment skipped:", e)
        store.telegram(f"YouTube uploaded ({yt_privacy}): https://youtube.com/shorts/{vid}")
    if ig:
        from . import instagram_api as igapi
        cap = script["ig_caption"] + "\n\n" + " ".join("#" + h.lstrip("#") for h in script["hashtags"])
        mid = igapi.publish_reel(mp4, cap)
        store.log_post(slug, "instagram", mid, script, link)
        store.telegram(f"Instagram Reel published: {mid}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("make")
    m.add_argument("--topic")
    m.add_argument("--script")
    m.add_argument("--handle", default="@yourhandle")
    m.add_argument("--music")
    p = sub.add_parser("publish")
    p.add_argument("--slug", required=True)
    p.add_argument("--yt", default="unlisted", choices=["public", "unlisted", "private", ""])
    p.add_argument("--ig", action="store_true")
    p.add_argument("--link", default="")
    a = ap.parse_args()
    if a.cmd == "make":
        make(a.topic, a.script, a.handle, a.music)
    else:
        publish(a.slug, a.yt, a.ig, a.link)

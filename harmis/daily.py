"""Daily autopilot (v2 — Studio Editorial Engine):
  research -> 5 Kallaway-structured Editorial scripts -> render -> schedule uploads at peak IST times.
  python -m harmis.daily plan      # writes N Editorial scripts from topics.txt via multi-model LLM router
  python -m harmis.daily render    # renders every planned script not yet rendered (Editorial engine)
  python -m harmis.daily publish   # YouTube: uploads with publishAt (peak slots). Instagram: posts due slots
  python -m harmis.daily all       # plan + render + publish
"""
import datetime as dt
import json
import re
import sys
from pathlib import Path

from .config import OUTPUT_DIR, ROOT
from . import store

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
SLOTS = [(8, 30), (12, 30), (17, 30), (19, 45), (21, 30)]   # 5 Super-Viral Peak IST slots/day (365-day cadence)
PER_DAY = 5
THEMES = ["emerald", "crimson", "cyan", "amber", "violet"]
BGMS = ["bgm_walking_963.mp3"]  # Locked to user-approved 10/10 warm acoustic studio groove
KEYWORDS = ["BUILD", "VOICE", "NOTES", "AGENT", "STUDENT"]
NEERAJ_DEEP = "9b953e7b-86a8-42f0-b625-1434fb15392b"

EDITORIAL_SYSTEM = """You are a senior viral short-form director for @neuralvortex_ai (Hindi/Hinglish tech, AI tools,
scam safety, student freebies, productivity). Reverse-engineer top 1M+ viral Reels into a 12-beat rapid-cut Reel (<= 2.8s per beat!):
- EVERY beat MUST be 8-12 spoken words (~2.5-2.9 seconds MAX) so the visual hook, camera, and SFX change every <= 3 seconds!
- 100% LITERAL VISUAL-TO-SCRIPT MATCH: Every single beat's visual object, numbers, labels, and cards MUST depict the EXACT tool, price, URL, or action spoken in that 3-second line — ZERO generic filler ('Standard 1x / System 10x').
- Beat 0 (canvas "grid", sfx "audio/pro_air_whoosh.mp3"): Proof-First 0-2.5s Hook — show the finished live result/shocking number FIRST.
- Beat 1 (canvas "dark", sfx "audio/pro_marker_line.mp3"): Price/Time Trap Slice — what 99% waste vs ₹0/60s fix.
- Beat 2 (canvas "grid", sfx "audio/pro_type_hard.mp3"): Frictionless Trigger — 1-word keyword hook.
- Beat 3 (canvas "dark", sfx "audio/pro_ui_pop.mp3"): Exact Tool / Repo / Mechanism Name.
- Beat 4 (canvas "dark", sfx "audio/pro_zoom_swipe.mp3"): Step 01 Concrete Action on real interface.
- Beat 5 (canvas "grid", sfx "audio/pro_shutter.mp3"): Rehook 1 Twist — 'Lekin 90% log yahan galti karte hain...'
- Beat 6 (canvas "dark", sfx "audio/pro_shimmer.mp3"): Hero Payoff Reveal — live output metrics.
- Beat 7 (canvas "grid", sfx "audio/pro_paper_turn.mp3"): Step 02 Exact Prompt / Setting / Safeguard.
- Beat 8 (canvas "dark", sfx "audio/pro_switch_tap.mp3"): Rehook 2 — Hidden Pro Trick / Zero-Cost Proof.
- Beat 9 (canvas "dark", sfx "audio/pro_ui_success.mp3"): Step 03 Live Verification / Mobile Proof.
- Beat 10 (canvas "dark", sfx "audio/pro_hit_exciting.mp3"): 3 Concrete Use-Cases (Students / Creators / Clients).
- Beat 11 (canvas "grid", sfx "audio/pro_chime.mp3"): Value-Ramp CTA — free 4-page PDF guide, comment 1-word keyword & follow @neuralvortex_ai.

Rules:
- Voice: warm, conversational Hinglish — Hindi words in Devanagari, English tech terms in Latin, strictly 8-12 words per beat so every cut lands under 3.0s!
- Caption: matching crisp Roman Hinglish (Latin script only) for adaptive 1-2 word micro-captions.
- Title tokens: short punchy headline split into 2-4 tokens; highlight 1 key word with style "underline"|"serif"|"green"|"redbox"|"red".
- Only REAL, verifiable facts; zero fabricated stats or fake URLs. Return ONLY valid JSON."""

EDITORIAL_SCHEMA = """{"topic": str, "keyword": str (1 uppercase word e.g. BUILD|VOICE|NOTES|AGENT|STUDENT|SAFE),
 "accent_words": [str (8-12 punchy Roman caption words to accent)],
 "beats": [
   {"canvas": "dark"|"grid", "kicker": str (optional short uppercase label),
    "title": [{"t": str, "style": optional "serif"|"redbox"|"underline"|"green"|"red"}],
    "voice": str (8-12 words MAX), "caption": str,
    "sfx": "audio/pro_air_whoosh.mp3"|"audio/pro_marker_line.mp3"|"audio/pro_type_hard.mp3"|"audio/pro_ui_pop.mp3"|"audio/pro_zoom_swipe.mp3"|"audio/pro_shutter.mp3"|"audio/pro_shimmer.mp3"|"audio/pro_paper_turn.mp3"|"audio/pro_switch_tap.mp3"|"audio/pro_ui_success.mp3"|"audio/pro_hit_exciting.mp3"|"audio/pro_chime.mp3",
    "visual": one of:
      {"type":"blueprint_cliff","sections":[{"label":str,"active":bool}],"phoneTitle":str,"phoneSub":str,"badge":str}
      {"type":"stat_split","label":str,"countTo":int,"prefix":str,"suffix":str,"sub":str,"danger":bool,"leftBadge":str,"leftVal":str,"leftSub":str,"rightBadge":str,"rightVal":str,"rightSub":str}
      {"type":"frosted_pillars","active":-1,"items":[{"num":"01","title":str,"sub":str},{"num":"02","title":str,"sub":str},{"num":"03","title":str,"sub":str}]}
      {"type":"radar","center":str,"good":[{"x":-155,"y":-95,"label":str},{"x":115,"y":-40,"label":str},{"x":-45,"y":135,"label":str}],"bad":[{"x":-310,"y":-230,"label":str},{"x":295,"y":-210,"label":str},{"x":270,"y":230,"label":str}]}
      {"type":"tactic_cycle","items":[{"icon":str,"title":str,"desc":str} (3 items)]}
      {"type":"phone_grid","cards":[{"title":str,"line":str,"win":bool} (4 cards, exactly 1 win:true)]}
      {"type":"snapback_arc","context":str,"arcLabel":str,"snapLabel":str}
      {"type":"proof_cta","cardTitle":str,"cardSub":str,"countTo":int,"prefix":str,"suffix":str,"metric":str}
   } ... 12 rapid beats (~2.7s each = ~33s total); final beat MUST use canvas "grid" and visual "proof_cta"
 ],
 "guide": {"slug": str, "category": str, "title": str, "subtitle": str, "summary": str,
   "steps": [str, str, str],
   "pages": [{"title": str, "cards": [{"h": str, "p": str, "pill": str, "tone": "g"|"b"|"o"|"r"}], "steps": [str]} (4 pages)]},
 "ig_caption": str, "yt_title": str (<=60 chars, ends with #shorts), "yt_description": str, "yt_tags": [str]}"""


def slug_of(t):
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")[:40]


def _register_drop(g: dict, pdf_name: str):
    """Append newly built PDF guide to site/drops.json for the free Link-in-Bio Vault."""
    drops_f = ROOT / "site" / "drops.json"
    if not drops_f.exists():
        return
    try:
        db = json.loads(drops_f.read_text(encoding="utf-8-sig"))
        drops = db.get("drops", [])
        if any(d.get("id") == g["slug"] for d in drops):
            return
        drops.insert(0, {
            "id": g["slug"],
            "date": dt.datetime.now(IST).strftime("%d %b %Y"),
            "category": g.get("category", "Guide"),
            "title": f"{g['title']} (PDF)",
            "summary": g.get("summary") or g.get("subtitle", ""),
            "steps": g.get("steps", [])[:3],
            "url": f"guides/{pdf_name}",
            "cta": "Open Free Guide (PDF) →",
            "note": "Free PDF · Follow @neuralvortex_ai",
        })
        db["drops"] = drops
        drops_f.write_text(json.dumps(db, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception as e:
        print("[plan] drops.json update skipped:", e)


def replenish_topics(min_left=10):
    """Auto-generate fresh viral Hinglish tech/AI/safety topics when queue runs low (365-day autonomy)."""
    from .llm_router import generate
    topics_f = ROOT / "topics.txt"
    used_f = ROOT / "topics_used.txt"
    topics = [t.strip() for t in topics_f.read_text(encoding="utf-8").splitlines() if t.strip()]
    used = set(used_f.read_text(encoding="utf-8").splitlines()) if used_f.exists() else set()
    left = [t for t in topics if t not in used]
    if len(left) >= min_left:
        return left
    prompt = (f"Generate 15 fresh, verifiable, high-retention viral short-video topics for an Indian Hinglish "
              f"tech/AI/student-freebies/cyber-safety channel (@neuralvortex_ai). Mix 5 sub-niches: free AI tools, "
              f"scam safety alerts, free cloud/dev perks, hidden Android/Windows/Chrome tricks, free govt/tech certificates. "
              f"Avoid duplicating these existing topics: {topics[-20:]}. "
              f"Return JSON: {{\"topics\": [\"topic 1\", ...]}}")
    try:
        res = json.loads(generate(prompt, json_mode=True, temperature=0.9))
        new_ones = [x.strip() for x in res.get("topics", []) if x.strip() and x.strip() not in topics]
        if new_ones:
            with open(topics_f, "a", encoding="utf-8") as f:
                f.write("\n" + "\n".join(new_ones) + "\n")
            left.extend(new_ones)
            print(f"[plan] replenished +{len(new_ones)} topics")
    except Exception as e:
        print("[plan] topic replenish skipped:", str(e)[:100])
    return left


def plan(n=PER_DAY):
    from .llm_router import generate
    sys.path.insert(0, str(ROOT / "tools"))
    from guide_builder import build as build_guide
    used_f = ROOT / "topics_used.txt"
    todo = replenish_topics(min_left=n + 5)[:n]
    day = dt.datetime.now(IST).date()
    made = []
    for idx, t in enumerate(todo):
        kw = KEYWORDS[idx % len(KEYWORDS)]
        theme = THEMES[idx % len(THEMES)]
        prompt = (f"Topic: {t}\nPreferred CTA keyword: {kw}\n"
                  f"Use only verified real facts. Vary visual types across beats (no repeating same visual back-to-back).\n"
                  f"Schema:\n{EDITORIAL_SCHEMA}")
        data = json.loads(generate(prompt, system=EDITORIAL_SYSTEM, json_mode=True, temperature=0.8))
        slug = f"{day}_{slug_of(data.get('topic') or t)}"
        g = data.pop("guide", None)
        if g and g.get("pages"):
            g["slug"] = slug_of(g.get("slug") or slug)
            guide_out = build_guide(g)
            pdf_name = guide_out.with_suffix(".pdf").name
            data["guide_pdf"] = f"guides/{pdf_name}"
            _register_drop(g, pdf_name)
        folder = OUTPUT_DIR / slug
        folder.mkdir(parents=True, exist_ok=True)
        data.update(
            slug=slug,
            engine="editorial",
            theme=theme,
            bgm=BGMS[idx % len(BGMS)],
            keyword=data.get("keyword") or kw,
            handle="@neuralvortex_ai",
            voice_id=NEERAJ_DEEP,
            speed=1.04,
            status="planned",
        )
        (folder / "script.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        with open(used_f, "a", encoding="utf-8") as f:
            f.write(t + "\n")
        made.append(folder)
        print("[plan]", folder, f"theme={theme}", f"kw={data['keyword']}")
    store.telegram(f"📝 Planned {len(made)} Editorial scripts for {day}:\n" + "\n".join(p.name for p in made))
    return made


def _scripts(status):
    for p in sorted(OUTPUT_DIR.glob("*/script.json")):
        s = json.loads(p.read_text(encoding="utf-8-sig"))
        if s.get("status", "planned" if not (p.parent / "video.mp4").exists() else "rendered") == status:
            yield p, s


def _set(p, s, **kw):
    s.update(kw)
    p.write_text(json.dumps(s, ensure_ascii=False, indent=2), encoding="utf-8")


def render_all():
    from .blueprint import build as build_blueprint
    from .cinema import build as build_cinema
    from .editorial import build as build_editorial
    from .opus_film import build as build_opus
    from .story import build as build_story
    for p, s in list(_scripts("planned")):
        beats = s.get("beats") or []
        if not beats:
            continue
        eng = s.get("engine") or ("opus" if beats[0].get("kind") else ("editorial" if "canvas" in beats[0] else "story"))
        fn = {
            "opus": build_opus,
            "blueprint": build_blueprint,
            "cinema": build_cinema,
            "editorial": build_editorial,
        }.get(eng, build_story)
        try:
            fn(p.resolve())
            _set(p, s, status="rendered")
            store.telegram(f"🎬 Rendered ({eng}): {s.get('yt_title')}", p.parent / "video.mp4")
        except Exception as e:
            print("[render] failed", p, e)
            store.telegram(f"⚠️ Render failed: {p.parent.name}: {e}")


def publish():
    """Autonomous publisher:
    - YouTube: first video goes PUBLIC immediately if none published today, rest scheduled into peak IST slots.
    - Instagram: Graph API Trial Reel when IG_ACCESS_TOKEN is set (decoupled from YouTube!).
    - Telegram: pushes due rendered/scheduled video + caption + PDF to mobile if not pushed yet."""
    import os
    os.environ.setdefault("HARMIS_HEADLESS", "1")
    from . import youtube_api as yt
    now = dt.datetime.now(IST)
    slots = []
    d = now.date()
    while len(slots) < 12:
        for h, m in SLOTS:
            t = dt.datetime(d.year, d.month, d.day, h, m, tzinfo=IST)
            if t > now + dt.timedelta(minutes=20):
                slots.append(t)
        d += dt.timedelta(days=1)
    taken = {s.get("publish_at") for _, s in _scripts("scheduled") if s.get("publish_at")}
    free = [t for t in slots if t.isoformat() not in taken]

    yt_ok = (ROOT / "secrets" / "youtube_token.json").exists()
    first_public_done = False
    for p, s in list(_scripts("rendered")):
        folder = p.parent
        t = free.pop(0) if free else (now + dt.timedelta(hours=2))
        if yt_ok:
            try:
                if not first_public_done:
                    vid = yt.upload(folder / "video.mp4", s["yt_title"], s["yt_description"], s.get("yt_tags", []),
                                    privacy="public", thumbnail=folder / "cover.jpg", publish_at=None)
                    first_public_done = True
                    store.log_post(folder.name, "youtube", vid, s)
                    _set(p, s, status="scheduled", publish_at=now.isoformat(), youtube_id=vid)
                    store.telegram(f"🟢 YouTube PUBLIC LIVE: https://youtube.com/shorts/{vid}")
                else:
                    vid = yt.upload(folder / "video.mp4", s["yt_title"], s["yt_description"], s.get("yt_tags", []),
                                    privacy="private", thumbnail=folder / "cover.jpg", publish_at=t)
                    store.log_post(folder.name, "youtube", vid, s)
                    _set(p, s, status="scheduled", publish_at=t.isoformat(), youtube_id=vid)
                    store.telegram(f"📅 YouTube scheduled {t:%d %b %H:%M} IST: https://youtube.com/shorts/{vid}")
            except Exception as e:
                print("[publish] youtube failed", e)
                store.telegram(f"⚠️ YouTube upload failed ({folder.name}): {e}")
        else:
            # Assign slot so Instagram & Telegram delivery still run autonomously without YouTube blocking!
            if not s.get("publish_at"):
                slot_t = now if not first_public_done else t
                first_public_done = True
                _set(p, s, publish_at=slot_t.isoformat())

    # Instagram Graph API (Trial Reels first -> main feed auto-graduation)
    if os.getenv("IG_ACCESS_TOKEN") and os.getenv("IG_USER_ID"):
        try:
            from . import instagram_api as ig
            for status_key in ("scheduled", "rendered"):
                for p, s in list(_scripts(status_key)):
                    pub_at = s.get("publish_at")
                    if s.get("instagram_id") or (pub_at and dt.datetime.fromisoformat(pub_at) > now + dt.timedelta(minutes=5)):
                        continue
                    mid = ig.publish_reel(p.parent / "video.mp4", s["ig_caption"], trial=True)
                    store.log_post(p.parent.name, "instagram", mid, s)
                    _set(p, s, instagram_id=mid)
                    store.telegram(f"📸 Instagram Trial Reel LIVE: {s.get('yt_title')} ({mid})")
        except Exception as e:
            print("[publish] instagram api skipped:", e)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"
    if cmd in ("plan", "all"):
        plan()
    if cmd in ("render", "all"):
        render_all()
    if cmd in ("publish", "all"):
        publish()

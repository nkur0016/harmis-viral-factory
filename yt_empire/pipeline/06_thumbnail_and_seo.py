"""Stage 06: 1280x720 High-CTR Thumbnail & Tier-1 SEO / 2026 Compliance Metadata (`06_thumbnail_and_seo.py`).

Generates:
  - `thumbnail.png` & `thumbnail.jpg` (1280x720, max 3 bold words, high contrast, single 3D/curiosity focal point)
  - `metadata.json` containing:
      * 3 High-CTR grammatical Title Options (<60 chars, curiosity + specificity, zero clickbait mismatch)
      * 2 Thumbnail Concepts
      * Tier-1 SEO Description (keyword-rich first 2 lines, exact chapter timestamps, Related Video funnel link)
      * US Peak Upload Schedule (`12:00–17:00 EST` -> UTC ISO-8601)
      * `"contains_altered_or_synthetic_media": true` (2026 AI Disclosure Law)
"""
from __future__ import annotations

import datetime as dt
import json
import math
import re
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from PIL import Image, ImageDraw

from .common import llm_json, load_channels_config, sanitize_for_monetization


def _fmt_chapter_ts(sec: float) -> str:
    s = max(0, int(round(sec)))
    return f"{s // 60:02d}:{s % 60:02d}"


def _compute_us_peak_publish_utc(hhmm_est: str) -> tuple[str, str]:
    try:
        tz = ZoneInfo("America/New_York")
    except Exception:
        tz = dt.timezone(dt.timedelta(hours=-5))
    now_est = dt.datetime.now(tz)
    hh, mm = [int(x) for x in hhmm_est.split(":")]
    target = now_est.replace(hour=hh, minute=mm, second=0, microsecond=0)
    if target < now_est + dt.timedelta(minutes=20):
        target += dt.timedelta(days=1)
    utc_dt = target.astimezone(dt.timezone.utc)
    return target.strftime("%Y-%m-%d %H:%M %Z"), utc_dt.strftime("%Y-%m-%dT%H:%M:%S.000Z")


def render_ctr_thumbnail(ch_cfg: dict[str, Any], three_words: list[str], metric_badge: str, run_dir: Path) -> tuple[Path, Path]:
    from importlib import import_module
    vis_mod = import_module("pipeline.04_visual_asset_engine")

    p = ch_cfg["visual_style"]["palette"]
    bg = vis_mod._hex(p["bg"])
    acc = vis_mod._hex(p["accent"])
    sec = vis_mod._hex(p["secondary"])
    hi = vis_mod._hex(p["highlight"])
    ink = vis_mod._hex(p["ink"])

    W, H = 1280, 720
    im = Image.new("RGB", (W, H), bg[:3])
    ref_imgs = sorted((run_dir / "assets_ref").glob("ref_*.jpg"))
    if ref_imgs:
        try:
            rp = vis_mod._fit_photo_cover(ref_imgs[0], W, H)
            from PIL import ImageEnhance, ImageFilter
            rp = ImageEnhance.Brightness(rp.filter(ImageFilter.GaussianBlur(radius=6))).enhance(0.32)
            im = Image.blend(im, rp, alpha=0.65)
        except Exception:
            pass
    im = im.convert("RGBA")
    dr = ImageDraw.Draw(im, "RGBA")

    fx, fy = int(W * 0.77), int(H * 0.52)
    dr.ellipse([fx - 240, fy - 240, fx + 240, fy + 240], fill=(bg[0], bg[1], bg[2], 205), outline=acc, width=9)
    for frac, col, w_ring in [(0.82, sec, 12), (0.60, acc, 12), (0.38, (217, 119, 6, 255), 12), (0.18, hi, 14)]:
        rr = int(240 * frac)
        dr.ellipse([fx - rr, fy - rr, fx + rr, fy + rr], fill=bg if frac < 0.2 else None, outline=col, width=w_ring)
    dr.ellipse([fx - 22, fy - 22, fx + 22, fy + 22], fill=hi)

    f_badge, bw, _ = vis_mod._fit_font(dr, metric_badge[:18].upper(), 420, start_size=34, min_size=22, bold=True)
    dr.rounded_rectangle([64, 58, 64 + bw + 48, 122], radius=12, fill=acc)
    dr.text((88, 70), metric_badge[:18].upper(), font=f_badge, fill=ink)

    words_clean = [w.upper()[:11] for w in three_words[:3] if w.strip()] or ["550", "CABLES", "SEVERED"]
    y_cursor = 165
    for idx, word in enumerate(words_clean[:3]):
        f_w, _, _ = vis_mod._fit_font(dr, word, 620, start_size=116, min_size=64, bold=True)
        fill_c = hi if idx == len(words_clean[:3]) - 1 else ink
        dr.text((68, y_cursor + 6), word, font=f_w, fill=(0, 0, 0, 215))
        dr.text((64, y_cursor), word, font=f_w, fill=fill_c)
        y_cursor += 150

    png_p = run_dir / "thumbnail.png"
    jpg_p = run_dir / "thumbnail.jpg"
    rgb = im.convert("RGB")
    rgb.save(png_p)
    rgb.save(jpg_p, quality=95)
    return png_p, jpg_p


def generate_thumbnail_and_seo(
    channel_id: str,
    topic_data: dict[str, Any],
    storyboard: dict[str, Any],
    render_manifest: dict[str, Any],
    run_dir: Path,
) -> dict[str, Any]:
    ch_cfg = load_channels_config()["channels"][channel_id]
    topic = sanitize_for_monetization(topic_data["selected_topic"])
    angle = sanitize_for_monetization(topic_data["unique_angle"])

    dollar_match = re.search(r"\$[0-9,.]+\s*[A-Za-z]*", topic)
    badge = (dollar_match.group(0).strip() if dollar_match else "CRITICAL LIMIT").upper()[:18]

    titles: list[str] = []
    thumb_c1 = ["ONE", "POINT", "FAILURE"]
    thumb_c2 = ["ZERO", "BACKUP", "LEFT"]
    try:
        seo_res = llm_json(
            f"Topic: {topic}\nUnique Angle: {angle}\nBenchmark: {ch_cfg['benchmark_channel']}\n"
            "Generate 3 grammatical, high-CTR US-English YouTube titles STRICTLY under 57 characters each, "
            "and two 3-word thumbnail text concepts (3 short uppercase words each).\n"
            'Return JSON: {"titles":["...","...","..."],"thumb_1":["W1","W2","W3"],"thumb_2":["W1","W2","W3"]}',
            system="YouTube Packaging Director. Output valid JSON only.",
            temperature=0.5,
        )
        for t in seo_res.get("titles") or []:
            ct = sanitize_for_monetization(str(t))[:58].strip()
            if len(ct) >= 18:
                titles.append(ct)
        if isinstance(seo_res.get("thumb_1"), list) and len(seo_res["thumb_1"]) == 3:
            thumb_c1 = [str(w).upper()[:10] for w in seo_res["thumb_1"]]
        if isinstance(seo_res.get("thumb_2"), list) and len(seo_res["thumb_2"]) == 3:
            thumb_c2 = [str(w).upper()[:10] for w in seo_res["thumb_2"]]
    except Exception:
        pass

    if len(titles) < 3:
        clean_base = topic[:55].rstrip(" ,.:;-")
        titles = [
            clean_base[:57],
            f"{clean_base[:42]} Explained"[:57],
            f"The Hidden Math: {clean_base[:38]}"[:57],
        ]
    titles = [t[:58] for t in titles[:3]]
    t1 = titles[0]
    short_title = f"{t1[:49]} #shorts"[:59]

    png_p, jpg_p = render_ctr_thumbnail(ch_cfg, thumb_c1, metric_badge=badge, run_dir=run_dir)

    long_scenes = storyboard["long"]["scenes"]
    acts = storyboard["long"]["acts"]
    chapter_lines: list[str] = []
    for act in acts:
        a_idx = act["act_index"]
        first_sc = next((s for s in long_scenes if int(s["act_index"]) == a_idx), None)
        ts = "00:00" if a_idx == 1 else _fmt_chapter_ts(float(first_sc["start_sec"]) if first_sc else (a_idx - 1) * 90)
        chapter_lines.append(f"{ts} {act['title']}")

    short_est, short_utc = _compute_us_peak_publish_utc(ch_cfg["schedule_est"]["short_est"])
    long_est, long_utc = _compute_us_peak_publish_utc(ch_cfg["schedule_est"]["long_est"])
    long_mins = max(8, int(round(float((render_manifest.get("long_output") or {}).get("duration_sec", 540.0)) / 60.0)))

    credit_lines: list[str] = []
    attr_p = run_dir / "assets_ref" / "attribution.json"
    if attr_p.exists():
        try:
            creds = json.loads(attr_p.read_text(encoding="utf-8"))
            for c in creds[:14]:
                credit_lines.append(f"• {c.get('file')} — {c.get('artist')} ({c.get('license')})")
        except Exception:
            pass
    if not credit_lines:
        credit_lines.append("• Archival & engineering reference photographs via Wikimedia Commons (CC BY / CC BY-SA / Public Domain).")

    long_desc = "\n".join([
        f"{topic} — {angle}",
        f"An educational engineering, physics, and economic systems breakdown by {ch_cfg['name']}.",
        "",
        "CHAPTERS:",
        *chapter_lines,
        "",
        "IMAGE & REFERENCE CREDITS (Wikimedia Commons):",
        *credit_lines,
        "",
        "EDUCATIONAL & SYNTHETIC MEDIA DISCLOSURE:",
        "This documentary presents researched educational & mechanical analysis only (not personalized financial, medical, or legal advice). Visual simulations and narration include AI-assisted / procedural rendering.",
    ])

    short_desc = "\n".join([
        f"{topic} — watch the full {long_mins}-minute breakdown via the pinned Related Video above!",
        f"{angle}",
        "#science #engineering #howitworks #3danimation #shorts",
    ])

    meta = {
        "channel_id": channel_id,
        "channel_name": ch_cfg["name"],
        "benchmark_modeled": ch_cfg["benchmark_channel"],
        "title_options_under_60_chars": titles,
        "selected_long_title": t1,
        "selected_short_title": short_title,
        "thumbnail_concepts": [
            {
                "concept_id": 1,
                "three_words": thumb_c1,
                "focal_point": "3D cross-section core with high-contrast warning glow",
                "rendered_png": str(png_p),
                "rendered_jpg": str(jpg_p),
            },
            {
                "concept_id": 2,
                "three_words": thumb_c2,
                "focal_point": "Split-screen normal baseline vs extreme threshold gauge",
            },
        ],
        "long_description": long_desc,
        "short_description": short_desc,
        "chapters": chapter_lines,
        "tags": [
            "how it works",
            "3d science explainer",
            "engineering breakdown",
            "what happens if",
            "system economics",
            ch_cfg["name"].lower(),
        ],
        "schedule": {
            "target_window": "12:00-17:00 EST (US Tier-1 Peak)",
            "short_publish_est": short_est,
            "short_publish_at_utc": short_utc,
            "long_publish_est": long_est,
            "long_publish_at_utc": long_utc,
        },
        "related_video_funnel": {
            "short_points_to_long": True,
            "long_video_url": "PENDING_UPLOAD_AUTO_LINKED_BY_STAGE_08",
        },
        "contains_altered_or_synthetic_media": True,
        "self_declared_made_for_kids": False,
        "ymyl_educational_only": True,
    }
    (run_dir / "metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return meta

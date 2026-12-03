#!/usr/bin/env python3
"""Build a dedicated YouTube Channel Brand Kit for a Desi 2D Toonz comedy channel.

Generates (at Rs. 0 cost, crisp Skia C++ vector cartoon art):
  - avatar_800x800.png       (800x800 high-contrast circle-safe comic mascot avatar)
  - banner_2560x1440.png     (2560x1440 YouTube channel art with strict 1546x423 center mobile safe zone)
  - brand_kit.json           (Channel name, handle, viral Hindi/Hinglish bio, SEO tags, upload cadence, Monetization checklist)
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import skia

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import desi_toonz_engine as engine  # noqa: E402


def render_avatar(out_png: Path, channel_badge: str = "DESITOONZ") -> None:
    W = H = 800
    surf = skia.Surface(W, H)
    c = surf.getCanvas()

    # Vibrant warm comic sunburst backdrop
    c.drawRect(skia.Rect.MakeXYWH(0, 0, W, H), engine.fill_paint(engine.rgba(250, 204, 21)))
    cx, cy = W / 2.0, H / 2.0
    for i in range(16):
        a0 = math.radians(i * 22.5)
        a1 = a0 + math.radians(11.25)
        p = skia.Path()
        p.moveTo(cx, cy)
        p.lineTo(cx + math.cos(a0) * 650, cy + math.sin(a0) * 650)
        p.lineTo(cx + math.cos(a1) * 650, cy + math.sin(a1) * 650)
        p.close()
        c.drawPath(p, engine.fill_paint(engine.rgba(249, 115, 22)))

    # Subtle inner radial spotlight ring
    c.drawCircle(cx, cy, 340, engine.stroke_paint(engine.rgba(255, 255, 255, 90), 16.0))

    # Hero mascot (Bantu, expressive comedic grin / chaotic point)
    engine.draw_character(
        c,
        "bantu",
        cx,
        525,
        scale=2.25,
        facing=1,
        expr="shock",
        mouth="shout_tongue",
        pose="panic",
        gaze_x=0.0,
        sweat=True,
    )

    # Crisp bottom ribbon badge (inside circle-safe area!)
    c.drawRRect(
        skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(125, 615, 550, 108), 26, 26),
        engine.fill_paint(engine.rgba(220, 38, 38)),
    )
    c.drawRRect(
        skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(125, 615, 550, 108), 26, 26),
        engine.stroke_paint(engine.INK, 8.0),
    )
    engine.draw_outlined_text(
        c, channel_badge.upper(), cx, 690, 62, engine.rgba(254, 240, 138), engine.INK, 10.0, align="center"
    )

    out_png.parent.mkdir(parents=True, exist_ok=True)
    surf.makeImageSnapshot().save(str(out_png), skia.kPNG)


def render_banner(out_png: Path, channel_name: str = "DESITOONZ LAB", tagline: str = "MIDDLE CLASS 2D COMEDY  |  NEW EPISODES WEEKLY") -> None:
    W, H = 2560, 1440
    surf = skia.Surface(W, H)
    c = surf.getCanvas()

    # Full TV backdrop: Indian living room tinted + energetic comic rays
    c.save()
    c.scale(W / 1920.0, H / 1080.0)
    engine.draw_background(c, "living_room", 1920, 1080)
    c.restore()
    c.drawRect(skia.Rect.MakeXYWH(0, 0, W, H), engine.fill_paint(engine.rgba(16, 18, 36, 182)))

    # Center 1546x423 YouTube Mobile/Desktop Safe Strip (x=507..2053, y=508..931)
    safe_y, safe_h = 490, 460
    c.drawRect(skia.Rect.MakeXYWH(0, safe_y, W, safe_h), engine.fill_paint(engine.rgba(250, 204, 21)))
    cx, cy = W / 2.0, H / 2.0
    c.save()
    c.clipRect(skia.Rect.MakeXYWH(0, safe_y, W, safe_h))
    for i in range(24):
        a0 = math.radians(i * 15)
        a1 = a0 + math.radians(7.5)
        p = skia.Path()
        p.moveTo(cx, cy)
        p.lineTo(cx + math.cos(a0) * 1800, cy + math.sin(a0) * 1800)
        p.lineTo(cx + math.cos(a1) * 1800, cy + math.sin(a1) * 1800)
        p.close()
        c.drawPath(p, engine.fill_paint(engine.rgba(245, 158, 11)))

    # Left duo inside safe zone: Mummy & Papa yelling inward (wide spacing, zero arm overlap!)
    engine.draw_character(c, "mummy", 585, 835, scale=1.18, facing=1, expr="angry", mouth="shout_tongue", pose="point", gaze_x=0.6, veins=True)
    engine.draw_character(c, "papa", 815, 835, scale=1.22, facing=1, expr="angry", mouth="angry_teeth", pose="shrug", gaze_x=0.6, veins=True)

    # Right duo inside safe zone: Bantu panicking + Chintu laughing (wide spacing!)
    engine.draw_character(c, "bantu", 1745, 835, scale=1.22, facing=-1, expr="shock", mouth="shout_tongue", pose="panic", gaze_x=-0.5, sweat=True)
    engine.draw_character(c, "chintu", 1980, 835, scale=1.18, facing=-1, expr="happy", mouth="wide_o", pose="idle", gaze_x=-0.6)
    c.restore()

    # Thick ink borders framing the safe strip
    c.drawLine(0, safe_y, W, safe_y, engine.stroke_paint(engine.INK, 10.0))
    c.drawLine(0, safe_y + safe_h, W, safe_y + safe_h, engine.stroke_paint(engine.INK, 10.0))

    # Center bold comic logo plaque (dead-center inside mobile safe zone x=960..1600)
    c.drawRRect(
        skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(945, 575, 670, 215), 32, 32),
        engine.fill_paint(engine.rgba(220, 38, 38)),
    )
    c.drawRRect(
        skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(945, 575, 670, 215), 32, 32),
        engine.stroke_paint(engine.INK, 10.0),
    )
    engine.draw_outlined_text(c, channel_name.upper(), cx, 695, 92, engine.rgba(254, 240, 138), engine.INK, 14.0, align="center")
    engine.draw_outlined_text(c, tagline.upper(), cx, 760, 27, engine.WHITE, engine.INK, 6.0, align="center")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    surf.makeImageSnapshot().save(str(out_png), skia.kPNG)


def main() -> int:
    ap = argparse.ArgumentParser(description="Build DesiToonz Lab YouTube Channel Brand Kit")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--name", type=str, default="DesiToonz Lab")
    ap.add_argument("--handle", type=str, default="@DesiToonzLab")
    args = ap.parse_args()

    out_dir = args.out.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    avatar_p = out_dir / "avatar_800x800.png"
    banner_p = out_dir / "banner_2560x1440.png"
    render_avatar(avatar_p, channel_badge=args.name.split()[0])
    render_banner(banner_p, channel_name=args.name)

    brand = {
        "channel_slot": "in6_desitoonz_lab",
        "channel_name": args.name,
        "handle": args.handle,
        "niche": "Indian 2D Multi-Character Family & School Storytime Comedy (HardToonz / RGB Bucket / KirtiChow style)",
        "language": "Hindi / Hinglish",
        "primary_format": "16:9 1080p 24fps (6-10 min episodes for high RPM + 30-40s 9:16 hook Shorts funnel)",
        "cast": ["Bantu (Teen Narrator)", "Papa Ji (Desi Dad)", "Mummy Ji (Desi Mom)", "Chintu (Chaotic Friend)", "Shukla Sir (Strict Teacher)"],
        "description": (
            f"Welcome to {args.name} — India's funniest original 2D animated family & school comedy universe!\n\n"
            "Bantu, Papa Ji, Mummy Ji, Chintu aur Shukla Sir ke har roz ke middle-class kaand, "
            "bijli bill drama, exam results, aur Indian parents ke savage dialogues — crisp 2D cartoon animation mein!\n\n"
            "Har hafte naye full 2D comedy episodes aur daily funny Shorts.\n"
            "Subscribe thoko aur bell icon dabao — kyunki agla episode TUMHARE ghar ki kahani ho sakti hai!"
        ),
        "channel_tags": [
            "indian 2d animation",
            "hindi comedy cartoon",
            "middle class family comedy",
            "desi animation",
            "indian storytime animation",
            "funny cartoon hindi",
            "school comedy animation",
            "bantu comedy",
            "desitoonz lab",
        ],
        "assets": {
            "avatar": str(avatar_p),
            "banner": str(banner_p),
        },
        "publishing_safety": "NEVER publish PUBLIC without explicit owner YES. Upload as UNLISTED first for preview.",
    }
    (out_dir / "brand_kit.json").write_text(json.dumps(brand, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(brand, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

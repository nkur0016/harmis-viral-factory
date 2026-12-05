#!/usr/bin/env python3
"""Desi 2D Toonz Studio V2 — Unified-Silhouette Skeletal 2D Character, Prop & Perspective Set Engine.

Upgraded V2 Studio Architecture (modeled on @Hardtoonz22 38M/39M episodes + vector_rig unified silhouette):
  - Zero floating "pill capsules" or stitched circle seams:
      * Tapered convex-hull limb capsules unioned via `skia.Op(..., kUnion_PathOp)` + Two-Pass Ink Silhouette Outlining
      * Organic chubby-cheek cartoon head contours + layered back/front flowing hair locks with cel specular arcs
      * Full articulated skeleton: sloped shoulders, short/rolled sleeves, hands-on-hips, point, facepalm, run cycle, seated posture, ground shadows
      * Hand-held story props: polythene-wrapped steel tiffin, samosa dona with chutney, wooden ruler, newspaper, boiled lauki bowl
  - 4 Rich 3/4-Perspective Painted Indian Environments + Foreground Depth Layers:
      * `bedroom_morning`: Corner perspective walls, wooden bed + bolster + quilt, carved door with kundi, switchboard, ceiling fan + rotating shadow
      * `living_room`: Morning/Evening lighting, 3-seater wooden sofa, TV unit, calendar, coffee table (chai or boiled lauki bowl)
      * `street_van`: Indian colony houses, balconies, neem tree, Sharma Halwai steaming samosa stall + 3/4-angle Yellow MAGIC School Van (normal or punctured tire!)
      * `classroom`: Sunlit Indian schoolroom, chalkboard, teacher podium + foreground wooden student desks & notebooks
  - Clean unobstructed 16:9 cinema frames (zero meme-caption spam at top) + subtle warm cinematic vignette
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import numpy as np
import skia

INK = skia.Color(22, 20, 28)
WHITE = skia.Color(255, 255, 255)
BLACK = skia.Color(0, 0, 0)


def rgba(r: int, g: int, b: int, a: int = 255) -> int:
    return skia.Color(r, g, b, a)


def fill_paint(color: int) -> skia.Paint:
    return skia.Paint(Color=color, AntiAlias=True, Style=skia.Paint.kFill_Style)


def stroke_paint(color: int = INK, width: float = 4.0) -> skia.Paint:
    return skia.Paint(
        Color=color,
        AntiAlias=True,
        Style=skia.Paint.kStroke_Style,
        StrokeWidth=width,
        StrokeJoin=skia.Paint.kRound_Join,
        StrokeCap=skia.Paint.kRound_Cap,
    )


_TF_CACHE: dict[tuple[str, bool], skia.Typeface] = {}
_SURF_CACHE: dict[tuple[int, int], skia.Surface] = {}


def get_typeface(bold: bool = True, devanagari: bool = False, display: bool = True) -> skia.Typeface:
    key = ("hi" if devanagari else ("disp" if display else "sans"), bold)
    if key in _TF_CACHE:
        return _TF_CACHE[key]
    if devanagari:
        candidates = [
            r"C:\Windows\Fonts\NirmalaB.ttf" if bold else r"C:\Windows\Fonts\Nirmala.ttf",
            r"C:\Windows\Fonts\NirmalaUI.ttf",
            r"C:\Windows\Fonts\mangalb.ttf",
        ]
    elif display:
        candidates = [
            r"C:\Windows\Fonts\impact.ttf" if bold else r"C:\Windows\Fonts\arialbd.ttf",
            r"C:\Windows\Fonts\arialbd.ttf",
            r"C:\Windows\Fonts\segoeuib.ttf",
        ]
    else:
        candidates = [
            r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
            r"C:\Windows\Fonts\segoeuib.ttf",
        ]
    for fp in candidates:
        if Path(fp).exists():
            tf = skia.Typeface.MakeFromFile(fp)
            if tf is not None:
                _TF_CACHE[key] = tf
                return tf
    tf = skia.Typeface.MakeDefault()
    _TF_CACHE[key] = tf
    return tf


def draw_outlined_text(
    canvas: skia.Canvas,
    text: str,
    x: float,
    y: float,
    size: float,
    fill_col: int = rgba(254, 240, 138),
    outline_col: int = INK,
    outline_w: float = 7.0,
    align: str = "left",
    devanagari: bool = False,
    display: bool = True,
) -> None:
    tf = get_typeface(bold=True, devanagari=devanagari, display=display)
    font = skia.Font(tf, size)
    w = font.measureText(text)
    dx = x - w / 2.0 if align == "center" else (x - w if align == "right" else x)
    canvas.drawString(text, dx + 3, y + 4, font, fill_paint(rgba(0, 0, 0, 145)))
    canvas.drawString(text, dx, y, font, stroke_paint(outline_col, outline_w))
    canvas.drawString(text, dx, y, font, fill_paint(fill_col))


# ---------------------------------------------------------------------------
# GEOMETRY & UNIFIED SILHOUETTE PRIMITIVES (`skia.Op` UNION — ZERO SEAMS!)
# ---------------------------------------------------------------------------
def union_paths(paths: list[skia.Path]) -> skia.Path:
    if not paths:
        return skia.Path()
    acc = skia.Path(paths[0])
    for p in paths[1:]:
        try:
            acc = skia.Op(acc, p, skia.PathOp.kUnion_PathOp)
        except Exception:
            acc.addPath(p)
    return acc


def capsule_path(ax: float, ay: float, r1: float, bx: float, by: float, r2: float) -> skia.Path:
    """Smooth tapered limb segment: exact CW convex hull of circle(a, r1) and circle(b, r2)."""
    dx, dy = bx - ax, by - ay
    d = math.hypot(dx, dy)
    if d < 1e-3:
        p = skia.Path()
        p.addCircle(ax, ay, max(r1, r2))
        return p
    ang = math.atan2(dy, dx)
    s = max(-0.995, min(0.995, (r1 - r2) / d))
    t = math.acos(s)
    x1, y1 = ax + r1 * math.cos(ang + t), ay + r1 * math.sin(ang + t)
    x2, y2 = bx + r2 * math.cos(ang + t), by + r2 * math.sin(ang + t)
    x3, y3 = bx + r2 * math.cos(ang - t), by + r2 * math.sin(ang - t)
    x4, y4 = ax + r1 * math.cos(ang - t), ay + r1 * math.sin(ang - t)

    quad = skia.Path()
    cross = (x2 - x1) * (y3 - y1) - (y2 - y1) * (x3 - x1)
    if cross >= 0:
        quad.moveTo(x1, y1); quad.lineTo(x2, y2); quad.lineTo(x3, y3); quad.lineTo(x4, y4)
    else:
        quad.moveTo(x1, y1); quad.lineTo(x4, y4); quad.lineTo(x3, y3); quad.lineTo(x2, y2)
    quad.close()

    c1 = skia.Path(); c1.addCircle(ax, ay, r1)
    c2 = skia.Path(); c2.addCircle(bx, by, r2)
    return union_paths([quad, c1, c2])


def draw_unified(canvas: skia.Canvas, path: skia.Path, fill_col: int, ink_w: float = 6.8, shadow_col: int | None = None, shadow_dx: float = 14.0) -> None:
    """Two-pass unified silhouette draw: outer ink contour first, then crisp cel fill + optional hard cel shadow."""
    canvas.drawPath(path, stroke_paint(INK, ink_w))
    canvas.drawPath(path, fill_paint(fill_col))
    if shadow_col is not None:
        canvas.save()
        canvas.clipPath(path)
        b = path.computeTightBounds()
        canvas.drawRect(
            skia.Rect.MakeXYWH(b.fLeft + b.width() * 0.58 + shadow_dx * 0.2, b.fTop - 10, b.width() * 0.55, b.height() + 20),
            fill_paint(shadow_col),
        )
        canvas.restore()


# ---------------------------------------------------------------------------
# CHARACTER SPECS (6 DISTINCT ORIGINAL INDIAN CAST MEMBERS)
# ---------------------------------------------------------------------------
CHARACTERS: dict[str, dict[str, Any]] = {
    "bantu": {
        "display": "Bantu",
        "skin": rgba(241, 194, 152),
        "skin_sh": rgba(214, 158, 114),
        "hair": rgba(24, 28, 38),
        "hair_hi": rgba(58, 68, 92),
        "shirt": rgba(46, 204, 113),       # Bright @Hardtoonz22-inspired lime-emerald tee
        "shirt_sh": rgba(34, 166, 90),
        "accent": rgba(250, 224, 52),      # Sunny yellow chest band + nara drawstring
        "pants": rgba(26, 72, 56),
        "pants_sh": rgba(18, 52, 40),
        "shoe": rgba(240, 244, 248),
        "shoulder_w": 74,
        "waist_w": 62,
        "torso_h": 148,
        "leg_h": 122,
        "head_rx": 78,
        "head_ry": 74,
        "style": "teen_swoop",
    },
    "mummy": {
        "display": "Mummy Ji",
        "skin": rgba(242, 198, 158),
        "skin_sh": rgba(215, 164, 122),
        "hair": rgba(22, 20, 28),
        "hair_hi": rgba(54, 48, 66),
        "shirt": rgba(126, 58, 182),       # Rich violet Indian blouse
        "shirt_sh": rgba(98, 42, 146),
        "accent": rgba(218, 28, 92),       # Crimson-magenta saree pallu & pleats!
        "pants": rgba(190, 22, 78),
        "pants_sh": rgba(152, 16, 62),
        "shoe": rgba(180, 110, 52),
        "shoulder_w": 70,
        "waist_w": 64,
        "torso_h": 146,
        "leg_h": 128,
        "head_rx": 74,
        "head_ry": 72,
        "style": "mom_saree",
    },
    "papa": {
        "display": "Papa Ji",
        "skin": rgba(228, 176, 132),
        "skin_sh": rgba(196, 140, 96),
        "hair": rgba(32, 34, 42),
        "hair_hi": rgba(68, 72, 86),
        "shirt": rgba(224, 236, 248),      # Crisp sky-cream collared office/home shirt
        "shirt_sh": rgba(192, 210, 228),
        "accent": rgba(168, 42, 42),       # Maroon sweater-vest / tie accent
        "pants": rgba(48, 56, 72),
        "pants_sh": rgba(34, 40, 54),
        "shoe": rgba(78, 46, 28),
        "shoulder_w": 86,
        "waist_w": 82,
        "torso_h": 158,
        "leg_h": 124,
        "head_rx": 82,
        "head_ry": 78,
        "style": "dad_mustache",
    },
    "chintu": {
        "display": "Chintu",
        "skin": rgba(234, 184, 140),
        "skin_sh": rgba(204, 148, 106),
        "hair": rgba(46, 32, 24),
        "hair_hi": rgba(84, 60, 46),
        "shirt": rgba(250, 196, 28),       # Mustard sporty ringer tee
        "shirt_sh": rgba(218, 162, 16),
        "accent": rgba(30, 58, 138),       # Navy collar & schoolbag straps
        "pants": rgba(38, 52, 78),
        "pants_sh": rgba(26, 38, 58),
        "shoe": rgba(220, 38, 38),
        "shoulder_w": 68,
        "waist_w": 58,
        "torso_h": 140,
        "leg_h": 116,
        "head_rx": 74,
        "head_ry": 71,
        "style": "friend_curly",
    },
    "bhaiya_ji": {
        "display": "Van Bhaiya Ji",
        "skin": rgba(198, 140, 94),
        "skin_sh": rgba(166, 110, 68),
        "hair": rgba(24, 20, 18),
        "hair_hi": rgba(58, 50, 46),
        "shirt": rgba(198, 172, 120),      # Khaki Indian van-driver uniform
        "shirt_sh": rgba(168, 142, 92),
        "accent": rgba(214, 40, 40),       # Red gamcha around neck
        "pants": rgba(122, 102, 68),
        "pants_sh": rgba(96, 78, 50),
        "shoe": rgba(54, 38, 26),
        "shoulder_w": 88,
        "waist_w": 80,
        "torso_h": 158,
        "leg_h": 124,
        "head_rx": 84,
        "head_ry": 79,
        "style": "van_driver",
    },
    "shukla_sir": {
        "display": "Shukla Sir",
        "skin": rgba(222, 170, 126),
        "skin_sh": rgba(190, 138, 96),
        "hair": rgba(74, 78, 88),
        "hair_hi": rgba(112, 118, 130),
        "shirt": rgba(244, 240, 228),      # Formal cream full-sleeve shirt + olive Nehru vest
        "shirt_sh": rgba(216, 210, 194),
        "accent": rgba(94, 104, 76),       # Olive Nehru waistcoat
        "pants": rgba(58, 62, 54),
        "pants_sh": rgba(42, 46, 38),
        "shoe": rgba(42, 32, 26),
        "shoulder_w": 82,
        "waist_w": 76,
        "torso_h": 156,
        "leg_h": 126,
        "head_rx": 80,
        "head_ry": 78,
        "style": "teacher_bald",
    },
}


# ---------------------------------------------------------------------------
# 1. HAND-HELD STORY PROPS (DRAWN IN HAND COORDINATE SPACE!)
# ---------------------------------------------------------------------------
def draw_hand_prop(canvas: skia.Canvas, prop_name: str, hx: float, hy: float, facing: int = 1) -> None:
    if not prop_name or prop_name == "none":
        return
    canvas.save()
    canvas.translate(hx, hy)
    canvas.scale(float(facing), 1.0)

    if prop_name == "tiffin":
        # Classic Indian steel 2-tier tiffin wrapped in translucent polythene bag!
        poly = skia.Path()
        poly.moveTo(-26, -12); poly.quadTo(-42, 24, -30, 68); poly.lineTo(32, 68); poly.quadTo(44, 24, 26, -12); poly.close()
        canvas.drawPath(poly, fill_paint(rgba(224, 242, 254, 195)))
        canvas.drawPath(poly, stroke_paint(INK, 3.5))
        # Steel tiffin tiers inside
        canvas.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-24, 14, 48, 48), 8, 8), fill_paint(rgba(203, 213, 225)))
        canvas.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-24, 14, 48, 48), 8, 8), stroke_paint(INK, 3.2))
        canvas.drawLine(-24, 38, 24, 38, stroke_paint(INK, 2.8))
        # Yellow oil drop stain at corner for comedy setup!
        canvas.drawCircle(20, 58, 7, fill_paint(rgba(234, 179, 8, 215)))

    elif prop_name == "samosa":
        # Paper dona bowl + 2 golden hot samosas + green chutney!
        dona = skia.Path()
        dona.moveTo(-36, 4); dona.lineTo(36, 4); dona.lineTo(24, 30); dona.lineTo(-24, 30); dona.close()
        canvas.drawPath(dona, fill_paint(rgba(236, 222, 192)))
        canvas.drawPath(dona, stroke_paint(INK, 3.4))
        for sx_off, rot in ((-10, -12), (12, 14)):
            canvas.save(); canvas.translate(sx_off, 2); canvas.rotate(rot)
            sm = skia.Path(); sm.moveTo(0, -28); sm.lineTo(20, 6); sm.lineTo(-20, 6); sm.close()
            canvas.drawPath(sm, fill_paint(rgba(217, 142, 42)))
            canvas.drawPath(sm, stroke_paint(INK, 3.2))
            canvas.restore()
        # Green chutney splash
        canvas.drawOval(skia.Rect.MakeXYWH(-8, -4, 24, 10), fill_paint(rgba(34, 197, 94)))

    elif prop_name == "ruler":
        # Shukla Sir's terrifying wooden danda / ruler
        canvas.save(); canvas.rotate(-38)
        r = skia.Rect.MakeXYWH(-8, -115, 16, 125)
        canvas.drawRRect(skia.RRect.MakeRectXY(r, 4, 4), fill_paint(rgba(180, 114, 52)))
        canvas.drawRRect(skia.RRect.MakeRectXY(r, 4, 4), stroke_paint(INK, 3.6))
        canvas.restore()

    elif prop_name == "newspaper":
        paper = skia.Rect.MakeXYWH(-10, -34, 78, 62)
        canvas.drawRRect(skia.RRect.MakeRectXY(paper, 4, 4), fill_paint(rgba(248, 246, 238)))
        canvas.drawRRect(skia.RRect.MakeRectXY(paper, 4, 4), stroke_paint(INK, 3.4))
        for ly in (-20, -8, 4, 16):
            canvas.drawLine(0, ly, 56, ly, stroke_paint(rgba(100, 116, 139), 2.8))

    elif prop_name == "lauki_bowl":
        bowl = skia.Path()
        bowl.moveTo(-42, -2); bowl.lineTo(42, -2); bowl.quadTo(34, 34, 0, 34); bowl.quadTo(-34, 34, -42, -2); bowl.close()
        canvas.drawOval(skia.Rect.MakeXYWH(-38, -14, 76, 24), fill_paint(rgba(163, 217, 138)))
        canvas.drawOval(skia.Rect.MakeXYWH(-38, -14, 76, 24), stroke_paint(INK, 3.0))
        canvas.drawPath(bowl, fill_paint(rgba(203, 213, 225)))
        canvas.drawPath(bowl, stroke_paint(INK, 3.6))

    canvas.restore()


# ---------------------------------------------------------------------------
# 2. UNIFIED-SILHOUETTE SKELETAL CHARACTER RENDERER (`draw_character`)
# ---------------------------------------------------------------------------
def _build_hand_path(wx: float, wy: float, ang_rad: float, mode: str = "open", flip: float = 1.0) -> skia.Path:
    c, s = math.cos(ang_rad), math.sin(ang_rad)

    def pt(u: float, v: float) -> tuple[float, float]:
        v_f = v * flip
        return (wx + u * c - v_f * s, wy + u * s + v_f * c)

    palm_c = pt(10.0, 0.0)
    palm = skia.Path()
    palm.addCircle(palm_c[0], palm_c[1], 14.5)
    parts = [palm]

    if mode == "fist":
        kn = pt(16.0, 2.0)
        k_p = skia.Path(); k_p.addCircle(kn[0], kn[1], 12.0)
        parts.append(k_p)
    elif mode == "point":
        p0, p1 = pt(14.0, -3.0), pt(38.0, -3.0)
        parts.append(capsule_path(p0[0], p0[1], 6.2, p1[0], p1[1], 4.8))
        th0, th1 = pt(8.0, -10.0), pt(18.0, -18.0)
        parts.append(capsule_path(th0[0], th0[1], 5.5, th1[0], th1[1], 4.4))
    else:
        # Expressive 4 spread cartoon fingers + thumb (unified silhouette — zero stick lines!)
        for fv, fl in ((-11.0, 27.0), (-3.5, 31.0), (4.0, 29.0), (11.0, 24.0)):
            f0 = pt(12.0, fv * 0.65)
            f1 = pt(fl, fv * 1.25)
            parts.append(capsule_path(f0[0], f0[1], 5.2, f1[0], f1[1], 4.0))
        t0, t1 = pt(6.0, -10.0), pt(17.0, -22.0)
        parts.append(capsule_path(t0[0], t0[1], 5.6, t1[0], t1[1], 4.2))
    return union_paths(parts)


def _draw_articulated_arm(
    canvas: skia.Canvas,
    sx: float,
    sy: float,
    ex: float,
    ey: float,
    wx: float,
    wy: float,
    sleeve_col: int,
    sleeve_sh: int,
    skin_col: int,
    skin_sh: int,
    hand_mode: str = "open",
    flip: float = 1.0,
    long_sleeve: bool = False,
    prop_name: str = "none",
    facing: int = 1,
) -> None:
    ang_fore = math.atan2(wy - ey, wx - ex)
    upper = capsule_path(sx, sy, 16.5, ex, ey, 13.5)
    fore = capsule_path(ex, ey, 13.0, wx, wy, 10.5)
    hand = _build_hand_path(wx, wy, ang_fore, mode=hand_mode, flip=flip)

    if long_sleeve:
        sleeve_full = union_paths([upper, fore])
        draw_unified(canvas, hand, skin_col, ink_w=6.2, shadow_col=skin_sh)
        draw_unified(canvas, sleeve_full, sleeve_col, ink_w=6.6, shadow_col=sleeve_sh)
    else:
        # Short t-shirt / blouse sleeve covering top 58% of upper arm
        mx, my = sx + (ex - sx) * 0.60, sy + (ey - sy) * 0.60
        sleeve_cap = capsule_path(sx, sy, 19.5, mx, my, 17.5)
        skin_limb = union_paths([upper, fore, hand])
        draw_unified(canvas, skin_limb, skin_col, ink_w=6.4, shadow_col=skin_sh)
        draw_unified(canvas, sleeve_cap, sleeve_col, ink_w=6.6, shadow_col=sleeve_sh)

    if prop_name and prop_name != "none":
        draw_hand_prop(canvas, prop_name, wx + math.cos(ang_fore) * 18.0, wy + math.sin(ang_fore) * 18.0, facing=facing)


def _organic_head_path(hrx: float, hry: float) -> skia.Path:
    """Chubby-cheeked @Hardtoonz22 cartoon head contour (wider soft lower cheeks, tapered forehead, merged ears)."""
    p = skia.Path()
    p.moveTo(0, -hry)
    p.cubicTo(hrx * 0.72, -hry, hrx * 0.96, -hry * 0.45, hrx * 1.02, 8.0)
    p.cubicTo(hrx * 1.08, hry * 0.62, hrx * 0.68, hry * 1.02, 0, hry * 1.02)
    p.cubicTo(-hrx * 0.68, hry * 1.02, -hrx * 1.08, hry * 0.62, -hrx * 1.02, 8.0)
    p.cubicTo(-hrx * 0.96, -hry * 0.45, -hrx * 0.72, -hry, 0, -hry)
    p.close()

    le = skia.Path(); le.addOval(skia.Rect.MakeXYWH(-hrx * 1.02 - 14, -12, 26, 34))
    re = skia.Path(); re.addOval(skia.Rect.MakeXYWH(hrx * 1.02 - 12, -12, 26, 34))
    return union_paths([p, le, re])


def _back_hair_path(style: str, hrx: float, hry: float, facing: int) -> skia.Path | None:
    if style == "teen_swoop":
        # Fluffy neck/side flick locks behind ears (matches @Hardtoonz22 family_38M hero!)
        p = skia.Path()
        p.moveTo(-hrx * 0.95, -24)
        p.quadTo(-hrx * 1.28, -4, -hrx * 1.18, 28)
        p.quadTo(-hrx * 0.92, 24, -hrx * 0.82, 8)
        p.lineTo(hrx * 0.82, 8)
        p.quadTo(hrx * 0.95, 26, hrx * 1.22, 24)
        p.quadTo(hrx * 1.28, -6, hrx * 0.95, -26)
        p.close()
        return p
    if style == "mom_saree":
        # Classic high Indian hair Juda bun behind crown!
        bun = skia.Path()
        bun.addCircle(-facing * 26.0, -hry - 18.0, 34.0)
        return bun
    if style == "teacher_bald":
        # Side grey hair tufts behind ears (no circle seams on face!)
        l_t = skia.Path(); l_t.addCircle(-hrx * 0.96, -24.0, 20.0)
        r_t = skia.Path(); r_t.addCircle(hrx * 0.96, -24.0, 20.0)
        return union_paths([l_t, r_t])
    return None


def _front_hair_path(style: str, hrx: float, hry: float, facing: int) -> skia.Path | None:
    if style == "teen_swoop":
        p = skia.Path()
        p.moveTo(-hrx * 1.05, -2)
        p.quadTo(-hrx * 1.32, -hry * 0.48, -hrx * 0.90, -hry * 0.90)
        p.quadTo(-hrx * 1.02, -hry * 1.22, -hrx * 0.40, -hry * 1.16)
        p.quadTo(-6, -hry * 1.42, 28, -hry * 1.20)
        p.quadTo(hrx * 0.92, -hry * 1.28, hrx * 1.20, -hry * 0.80)
        p.quadTo(hrx * 1.30, -hry * 0.46, hrx * 1.04, -2)
        p.quadTo(hrx * 0.62, -hry * 0.56, 22, -hry * 0.44)
        p.quadTo(0, -hry * 0.68, -20, -hry * 0.44)
        p.quadTo(-hrx * 0.60, -hry * 0.58, -hrx * 1.05, -2)
        p.close()
        return p
    if style == "mom_saree":
        p = skia.Path()
        p.moveTo(-hrx * 1.0, -2)
        p.cubicTo(-hrx * 1.04, -hry * 0.80, -hrx * 0.52, -hry * 1.14, 0, -hry * 1.12)
        p.cubicTo(hrx * 0.52, -hry * 1.14, hrx * 1.04, -hry * 0.80, hrx * 1.0, -2)
        p.quadTo(hrx * 0.54, -hry * 0.56, 0, -hry * 0.68)
        p.quadTo(-hrx * 0.54, -hry * 0.56, -hrx * 1.0, -2)
        p.close()
        return p
    if style == "dad_mustache":
        p = skia.Path()
        p.moveTo(-hrx * 1.02, 0)
        p.cubicTo(-hrx * 1.08, -hry * 0.72, -hrx * 0.55, -hry * 1.10, 0, -hry * 1.06)
        p.cubicTo(hrx * 0.55, -hry * 1.10, hrx * 1.08, -hry * 0.72, hrx * 1.02, 0)
        p.quadTo(hrx * 0.68, -hry * 0.64, 18, -hry * 0.66)
        p.quadTo(-18, -hry * 0.72, -hrx * 1.02, 0)
        p.close()
        return p
    if style == "friend_curly":
        # ONE unified curly cloud via skia.Op union — zero internal circle rings!
        circles = []
        for cx_h, cy_h, r_h in ((-54, -48, 30), (-26, -68, 34), (8, -74, 35), (40, -64, 32), (60, -44, 27)):
            cp = skia.Path()
            cp.addCircle(cx_h, cy_h, r_h)
            circles.append(cp)
        return union_paths(circles)
    return None


def draw_character(
    canvas: skia.Canvas,
    char_id: str,
    cx: float,
    cy: float,
    scale: float = 1.0,
    facing: int = 1,
    expr: str = "normal",
    mouth: str = "closed",
    pose: str = "idle",         # idle, point, shrug, rant, think, panic, hips, run, hold
    stance: str = "stand",      # stand, sit, run
    prop_hand: str = "none",
    blink: bool = False,
    gaze_x: float = 0.0,
    squash: tuple[float, float] = (1.0, 1.0),
    talk_bob: float = 0.0,
    sweat: bool = False,
    veins: bool = False,
    frame_idx: int = 0,
) -> None:
    """Render a full-body or medium-shot unified-silhouette 2D cartoon character anchored at chest/waist `(cx, cy)`."""
    spec = CHARACTERS.get(char_id, CHARACTERS["bantu"])
    skin, skin_sh = spec["skin"], spec["skin_sh"]
    hair, hair_hi = spec["hair"], spec["hair_hi"]
    shirt, shirt_sh, accent = spec["shirt"], spec["shirt_sh"], spec["accent"]
    pants, pants_sh, shoe = spec["pants"], spec["pants_sh"], spec["shoe"]
    sh_w, wa_w = float(spec["shoulder_w"]), float(spec["waist_w"])
    torso_h, leg_h = float(spec["torso_h"]), float(spec["leg_h"])
    hrx, hry = float(spec["head_rx"]), float(spec["head_ry"])
    style = spec["style"]
    long_sl = style in ("teacher_bald",)

    run_phase = frame_idx * 0.72 if (stance == "run" or pose == "run") else 0.0
    run_bounce = abs(math.sin(run_phase)) * -14.0 if (stance == "run" or pose == "run") else 0.0

    canvas.save()
    canvas.translate(cx, cy + run_bounce)
    canvas.scale(scale * squash[0], scale * squash[1])
    if stance == "run" or pose == "run":
        canvas.rotate(facing * 9.0)

    # ---- 0. GROUND CONTACT SHADOW + ARTICULATED LEGS / SAREE PLEATS ----
    hip_y = torso_h - 6.0
    foot_ground_y = hip_y + (leg_h * 0.62 if stance == "sit" else leg_h)
    canvas.drawOval(
        skia.Rect.MakeXYWH(-wa_w * 1.05, foot_ground_y - 10 - run_bounce * 0.5, wa_w * 2.1, 26),
        fill_paint(rgba(16, 18, 26, 68)),
    )

    if style == "mom_saree" and stance != "run":
        # Flowing full-length Indian saree skirt with vertical pleats!
        sk = skia.Path()
        sk.moveTo(-wa_w * 0.88, hip_y - 10)
        sk.lineTo(wa_w * 0.88, hip_y - 10)
        sk.lineTo(wa_w * 1.08, hip_y + leg_h - 6)
        sk.lineTo(-wa_w * 1.08, hip_y + leg_h - 6)
        sk.close()
        draw_unified(canvas, sk, pants, ink_w=6.4, shadow_col=pants_sh)
        # Saree center pleat lines + gold bottom zari border
        canvas.save()
        canvas.clipPath(sk)
        canvas.drawRect(skia.Rect.MakeXYWH(-wa_w * 1.2, hip_y + leg_h - 24, wa_w * 2.4, 18), fill_paint(rgba(245, 178, 38)))
        for px_l in (-18, 0, 18):
            canvas.drawLine(px_l, hip_y, px_l * 1.25, hip_y + leg_h - 8, stroke_paint(INK, 2.6))
        canvas.restore()
    else:
        # Articulated 2-segment legs (pelvis + left/right thigh -> knee -> ankle + shoes)
        pelvis = capsule_path(-wa_w * 0.52, hip_y, 24.0, wa_w * 0.52, hip_y, 24.0)
        leg_parts = [pelvis]
        feet_pts: list[tuple[float, float]] = []
        for side_i, side_s in enumerate((-1.0, 1.0)):
            hx_l = side_s * wa_w * 0.44
            if stance == "sit":
                kx_l = hx_l + facing * 42.0 + side_s * 10.0
                ky_l = hip_y + 26.0
                ax_l = kx_l + facing * 8.0
                ay_l = ky_l + 56.0
            elif stance == "run" or pose == "run":
                sw = math.sin(run_phase + side_i * math.pi)
                kx_l = hx_l + sw * 46.0
                ky_l = hip_y + leg_h * 0.48 - abs(sw) * 10.0
                ax_l = kx_l - facing * max(0.0, -sw * 38.0) + sw * 28.0
                ay_l = hip_y + leg_h - 14.0 - max(0.0, sw) * 22.0
            else:
                kx_l = hx_l + side_s * 6.0
                ky_l = hip_y + leg_h * 0.50
                ax_l = hx_l + side_s * 10.0
                ay_l = hip_y + leg_h - 12.0
            leg_parts.append(capsule_path(hx_l, hip_y, 21.0, kx_l, ky_l, 17.5))
            leg_parts.append(capsule_path(kx_l, ky_l, 17.0, ax_l, ay_l, 13.5))
            feet_pts.append((ax_l, ay_l))

        draw_unified(canvas, union_paths(leg_parts), pants, ink_w=6.4, shadow_col=pants_sh)
        # Shoes
        for ax_l, ay_l in feet_pts:
            sh_p = capsule_path(ax_l - facing * 6.0, ay_l + 4.0, 13.0, ax_l + facing * 24.0, ay_l + 6.0, 11.5)
            draw_unified(canvas, sh_p, shoe, ink_w=5.8)

        # Signature @Hardtoonz22 yellow pajama drawstring (`nara`) on Bantu!
        if style == "teen_swoop":
            canvas.drawLine(0, hip_y - 4, -10, hip_y + 26, stroke_paint(INK, 6.5))
            canvas.drawLine(0, hip_y - 4, 12, hip_y + 24, stroke_paint(INK, 6.5))
            canvas.drawLine(0, hip_y - 4, -10, hip_y + 26, stroke_paint(accent, 3.6))
            canvas.drawLine(0, hip_y - 4, 12, hip_y + 24, stroke_paint(accent, 3.6))

    # ---- 1. SOLVE ARM JOINT COORDINATES (`shoulder -> elbow -> wrist`) ----
    lsx, lsy = -sh_w * 0.86, 26.0
    rsx, rsy = sh_w * 0.86, 26.0
    sl_col = accent if style == "friend_curly" else shirt
    sl_sh = shirt_sh

    # Default arm pose coordinates: (lex, ley, lwx, lwy, lmode, rex, rey, rwx, rwy, rmode)
    if pose == "hips" or (style == "mom_saree" and pose in ("idle", "angry")):
        # Classic Indian Mummy `kamar pe haath` (both elbows bent outward, hands resting on waist!)
        arms_cfg = (lsx - 46, 82, -wa_w * 0.78, 128, "fist", rsx + 46, 82, wa_w * 0.78, 128, "fist")
    elif pose == "run" or stance == "run":
        sw = math.sin(run_phase)
        arms_cfg = (
            lsx - 28 + sw * 42, 74 - sw * 18, lsx + sw * 68, 42 - sw * 32, "fist",
            rsx + 28 - sw * 42, 74 + sw * 18, rsx - sw * 68, 42 + sw * 32, "fist",
        )
    elif pose == "point":
        if facing >= 0:
            arms_cfg = (lsx - 30, 88, -wa_w * 0.72, 132, "fist", rsx + 56, 36, rsx + 128, 6, "point")
        else:
            arms_cfg = (lsx - 56, 36, lsx - 128, 6, "point", rsx + 30, 88, wa_w * 0.72, 132, "fist")
    elif pose == "hold":
        if facing >= 0:
            arms_cfg = (lsx - 26, 92, lsx - 14, 146, "open", rsx + 42, 78, rsx + 92, 54, "open")
        else:
            arms_cfg = (lsx - 42, 78, lsx - 92, 54, "open", rsx + 26, 92, rsx + 14, 146, "open")
    elif pose == "shrug":
        arms_cfg = (lsx - 52, 86, lsx - 106, 34, "open", rsx + 52, 86, rsx + 106, 34, "open")
    elif pose == "rant":
        arms_cfg = (lsx - 58, -2, lsx - 94, -76, "open", rsx + 58, -2, rsx + 94, -76, "open")
    elif pose == "think":
        arms_cfg = (lsx - 32, 92, -wa_w * 0.68, 134, "fist", rsx + 42, 82, 20, -18, "fist")
    elif pose == "panic":
        arms_cfg = (lsx - 68, 6, -hrx - 18, -56, "open", rsx + 68, 6, hrx + 18, -56, "open")
    else:
        arms_cfg = (lsx - 24, 88, lsx - 16, 148, "open", rsx + 24, 88, rsx + 16, 148, "open")

    lex, ley, lwx, lwy, lmode, rex, rey, rwx, rwy, rmode = arms_cfg

    cross_front = pose in ("hips", "think", "panic", "hold") or (prop_hand not in ("", "none"))
    if not cross_front:
        _draw_articulated_arm(canvas, lsx, lsy, lex, ley, lwx, lwy, sl_col, sl_sh, skin, skin_sh, lmode, -1.0, long_sl, "none", facing)
        _draw_articulated_arm(canvas, rsx, rsy, rex, rey, rwx, rwy, sl_col, sl_sh, skin, skin_sh, rmode, 1.0, long_sl, prop_hand, facing)
    elif facing >= 0:
        _draw_articulated_arm(canvas, lsx, lsy, lex, ley, lwx, lwy, sl_col, sl_sh, skin, skin_sh, lmode, -1.0, long_sl, "none", facing)
    else:
        _draw_articulated_arm(canvas, rsx, rsy, rex, rey, rwx, rwy, sl_col, sl_sh, skin, skin_sh, rmode, 1.0, long_sl, "none", facing)

    # ---- 2. UNIFIED NECK + SLOPED SHOULDERS + TORSO ----
    torso_p = skia.Path()
    torso_p.moveTo(-24, 4)
    torso_p.quadTo(-sh_w * 0.55, 4, -sh_w, 22)
    torso_p.quadTo(-wa_w * 1.02, torso_h * 0.55, -wa_w * 0.92, torso_h)
    torso_p.quadTo(0, torso_h + 12, wa_w * 0.92, torso_h)
    torso_p.quadTo(wa_w * 1.02, torso_h * 0.55, sh_w, 22)
    torso_p.quadTo(sh_w * 0.55, 4, 24, 4)
    torso_p.close()

    neck_p = capsule_path(0, -22, 19.5, 0, 14, 21.0)
    draw_unified(canvas, neck_p, skin_sh, ink_w=6.2)
    draw_unified(canvas, torso_p, shirt, ink_w=6.6, shadow_col=shirt_sh)

    # Character-specific clothing craftsmanship clipped cleanly inside torso!
    canvas.save()
    canvas.clipPath(torso_p)
    # Crew collar skin V/scoop
    canvas.drawOval(skia.Rect.MakeXYWH(-24, -8, 48, 24), fill_paint(skin_sh))
    canvas.drawOval(skia.Rect.MakeXYWH(-24, -8, 48, 24), stroke_paint(INK, 3.4))

    if style == "teen_swoop":
        # @Hardtoonz22 signature yellow horizontal chest band!
        canvas.drawRect(skia.Rect.MakeXYWH(-sh_w - 10, 62, (sh_w + 10) * 2, 42), fill_paint(accent))
        canvas.drawLine(-sh_w - 10, 62, sh_w + 10, 62, stroke_paint(INK, 3.4))
        canvas.drawLine(-sh_w - 10, 104, sh_w + 10, 104, stroke_paint(INK, 3.4))
    elif style == "mom_saree":
        # Rich diagonal crimson-magenta saree pallu with pleats & gold border!
        pallu = skia.Path()
        pallu.moveTo(-sh_w - 8, 2); pallu.lineTo(-8, 4); pallu.lineTo(wa_w + 14, torso_h + 10); pallu.lineTo(-wa_w * 0.35, torso_h + 10); pallu.close()
        canvas.drawPath(pallu, fill_paint(accent))
        canvas.drawLine(-8, 4, wa_w + 14, torso_h + 10, stroke_paint(rgba(250, 190, 42), 8.0))
        canvas.drawPath(pallu, stroke_paint(INK, 3.4))
        canvas.drawLine(-sh_w * 0.65, 18, wa_w * 0.45, torso_h, stroke_paint(rgba(136, 14, 58), 2.8))
    elif style == "dad_mustache":
        # Collared shirt placket + pocket + maroon vest trim
        canvas.drawLine(0, 16, 0, torso_h, stroke_paint(INK, 2.8))
        for by_btn in (44, 78, 112):
            canvas.drawCircle(0, by_btn, 3.2, fill_paint(INK))
        canvas.drawRect(skia.Rect.MakeXYWH(20, 48, 34, 36), stroke_paint(INK, 2.8))
        canvas.drawLine(30, 38, 30, 52, stroke_paint(accent, 4.5))
    elif style == "friend_curly":
        # School backpack straps over shoulders!
        for sx_st in (-42, 42):
            canvas.drawRect(skia.Rect.MakeXYWH(sx_st - 9, 4, 18, torso_h - 18), fill_paint(accent))
            canvas.drawRect(skia.Rect.MakeXYWH(sx_st - 9, 4, 18, torso_h - 18), stroke_paint(INK, 2.8))
    elif style == "van_driver":
        # Red North Indian gamcha scarf draped around Bhaiya Ji's neck!
        gam = skia.Path()
        gam.moveTo(-38, 4); gam.quadTo(0, 38, 38, 4); gam.lineTo(48, 56); gam.quadTo(0, 74, -48, 56); gam.close()
        canvas.drawPath(gam, fill_paint(accent))
        canvas.drawPath(gam, stroke_paint(INK, 3.4))
    elif style == "teacher_bald":
        # Olive Nehru waistcoat over cream shirt
        vest = skia.Path()
        vest.moveTo(-sh_w, 4); vest.lineTo(-18, 4); vest.lineTo(0, 48); vest.lineTo(18, 4); vest.lineTo(sh_w, 4)
        vest.lineTo(wa_w, torso_h + 10); vest.lineTo(-wa_w, torso_h + 10); vest.close()
        canvas.drawPath(vest, fill_paint(accent))
        canvas.drawPath(vest, stroke_paint(INK, 3.4))
    canvas.restore()

    # ---- 3. HEAD + LAYERED HAIR + EXPRESSIVE @HARDTOONZ22 FACE ----
    canvas.save()
    canvas.translate(0, -76.0 + talk_bob)
    if expr == "angry":
        canvas.rotate(facing * 3.0)
    elif expr == "smug":
        canvas.rotate(-facing * 3.2)

    # 3a. Back hair silhouette behind head
    bh = _back_hair_path(style, hrx, hry, facing)
    if bh is not None:
        draw_unified(canvas, bh, hair, ink_w=6.4)
        if style == "mom_saree":
            # Gold hair gajra / pin accent on bun
            canvas.drawArc(
                skia.Rect.MakeXYWH(-facing * 26.0 - 26, -hry - 38, 52, 36),
                200, 140, False, stroke_paint(rgba(250, 204, 21), 5.5),
            )

    # 3b. Organic chubby-cheek head
    head_p = _organic_head_path(hrx, hry)
    draw_unified(canvas, head_p, skin, ink_w=6.4, shadow_col=skin_sh)

    # Subtle inner ear curve + gold jhumkas for Mummy Ji
    for ex_e in (-hrx * 1.02, hrx * 1.02):
        canvas.drawArc(skia.Rect.MakeXYWH(ex_e - 6, -4, 12, 16), 40, 180, False, stroke_paint(skin_sh, 3.0))
        if style == "mom_saree":
            canvas.drawCircle(ex_e, 22, 8.5, fill_paint(rgba(250, 190, 32)))
            canvas.drawCircle(ex_e, 22, 8.5, stroke_paint(INK, 2.6))

    # Stubble dots clipped inside lower jaw for Papa & Van Bhaiya Ji
    if style in ("dad_mustache", "van_driver"):
        canvas.save()
        canvas.clipPath(head_p)
        step_d = 9 if style == "van_driver" else 12
        for sx_d in range(-54, 56, step_d):
            for sy_d in (26, 38, 50, 62) if style == "van_driver" else (40, 52, 62):
                canvas.drawCircle(sx_d, sy_d, 2.1 if style == "van_driver" else 1.6, fill_paint(rgba(52, 38, 30, 185)))
        canvas.restore()

    if style == "teacher_bald":
        canvas.drawOval(skia.Rect.MakeXYWH(-28, -hry + 12, 34, 14), fill_paint(rgba(255, 255, 255, 115)))

    # 3c. Front hair locks + cel specular highlight band!
    fh = _front_hair_path(style, hrx, hry, facing)
    if fh is not None:
        draw_unified(canvas, fh, hair, ink_w=6.2)
        canvas.save()
        canvas.clipPath(fh)
        canvas.drawArc(
            skia.Rect.MakeXYWH(-hrx * 0.65, -hry * 0.96, hrx * 1.3, 32),
            200, 140, False, stroke_paint(hair_hi, 6.5),
        )
        canvas.restore()

    if style == "mom_saree":
        canvas.drawCircle(facing * 4.0, -36.0, 6.8, fill_paint(rgba(220, 38, 38)))
        canvas.drawCircle(facing * 4.0, -36.0, 6.8, stroke_paint(INK, 2.0))

    # 3d. Twin Touching Expressive Cartoon Eyes
    eye_y = -8.0
    erx, ery = (31.0, 30.0) if expr == "shock" else (26.5, 25.5)
    lex, rex = -24.0 + facing * 5.0, 24.0 + facing * 5.0

    if expr in ("deadpan", "angry", "shock"):
        for ex in (lex, rex):
            canvas.drawArc(
                skia.Rect.MakeXYWH(ex - erx * 0.60, eye_y + ery * 0.58, erx * 1.20, 12),
                20, 140, False, stroke_paint(rgba(136, 84, 118, 135), 2.8),
            )

    if blink:
        for ex in (lex, rex):
            canvas.drawArc(skia.Rect.MakeXYWH(ex - erx + 4, eye_y - 6, (erx - 4) * 2, 16), 15, 150, False, stroke_paint(INK, 4.6))
    elif expr == "happy":
        for ex in (lex, rex):
            canvas.drawArc(skia.Rect.MakeXYWH(ex - erx + 5, eye_y - 10, (erx - 5) * 2, 24), 195, 150, False, stroke_paint(INK, 5.0))
    else:
        for ex in (lex, rex):
            er = skia.Rect.MakeXYWH(ex - erx, eye_y - ery, erx * 2, ery * 2)
            canvas.drawOval(er, fill_paint(WHITE))
            if expr == "shock" and veins:
                canvas.drawLine(ex - erx + 5, eye_y - 5, ex - 9, eye_y - 1, stroke_paint(rgba(220, 38, 38), 2.0))
                canvas.drawLine(ex + erx - 5, eye_y + 7, ex + 9, eye_y + 3, stroke_paint(rgba(220, 38, 38), 2.0))

            px = ex + max(-9.5, min(9.5, gaze_x * 9.0 + facing * 2.5))
            py = eye_y + (1.5 if expr != "shock" else 0.0)
            pr = 3.8 if expr == "shock" else 6.8
            canvas.drawCircle(px, py, pr, fill_paint(INK))
            if pr > 4.5:
                canvas.drawCircle(px - 2.0, py - 2.2, 2.2, fill_paint(WHITE))

            if expr in ("deadpan", "smug"):
                lid_h = ery * (0.88 if expr == "deadpan" else 0.68)
                canvas.save()
                ec = skia.Path(); ec.addOval(er)
                canvas.clipPath(ec)
                canvas.drawRect(skia.Rect.MakeXYWH(ex - erx - 2, eye_y - ery - 2, erx * 2 + 4, lid_h), fill_paint(skin))
                canvas.drawLine(ex - erx, eye_y - ery + lid_h, ex + erx, eye_y - ery + lid_h, stroke_paint(INK, 3.8))
                canvas.restore()

            canvas.drawOval(er, stroke_paint(INK, 3.8))

        # Expressive Brows
        if expr == "angry":
            canvas.drawLine(lex - 22, eye_y - ery - 4, lex + 20, eye_y - ery + 12, stroke_paint(INK, 7.2))
            canvas.drawLine(rex - 20, eye_y - ery + 12, rex + 22, eye_y - ery - 4, stroke_paint(INK, 7.2))
        elif expr == "shock":
            for ex in (lex, rex):
                rb = skia.Rect.MakeXYWH(ex - 20, eye_y - ery - 14, 40, 14)
                canvas.drawArc(rb, 200, 140, False, stroke_paint(skin, 8.5))
                canvas.drawArc(rb, 200, 140, False, stroke_paint(INK, 5.2))
        elif expr == "smug":
            canvas.drawLine(lex - 20, eye_y - ery - 3, lex + 20, eye_y - ery - 3, stroke_paint(INK, 5.2))
            canvas.drawArc(skia.Rect.MakeXYWH(rex - 20, eye_y - ery - 13, 40, 14), 200, 140, False, stroke_paint(INK, 5.2))
        else:
            canvas.drawLine(lex - 18, eye_y - ery - 5, lex + 16, eye_y - ery - 7, stroke_paint(INK, 4.8))
            canvas.drawLine(rex - 16, eye_y - ery - 7, rex + 18, eye_y - ery - 5, stroke_paint(INK, 4.8))

    # Nose
    nx, ny = facing * 4.5, eye_y + ery * 0.72
    np_p = skia.Path()
    np_p.moveTo(nx, ny - 3); np_p.quadTo(nx + facing * 9.0, ny + 4.0, nx - facing * 2.0, ny + 7.5)
    canvas.drawPath(np_p, stroke_paint(INK, 3.4))

    # Glasses
    if style == "friend_curly":
        for ex in (lex, rex):
            canvas.drawCircle(ex, eye_y, erx + 4, stroke_paint(INK, 4.4))
        canvas.drawLine(lex + erx + 3, eye_y, rex - erx - 3, eye_y, stroke_paint(INK, 4.0))
    elif style in ("teacher_bald", "dad_mustache"):
        for ex in (lex, rex):
            canvas.drawRRect(
                skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(ex - erx - 3, eye_y - ery + 3, (erx + 3) * 2, ery * 1.75), 7, 7),
                stroke_paint(INK, 3.8 if style == "dad_mustache" else 4.4),
            )
        canvas.drawLine(lex + erx + 2, eye_y, rex - erx - 2, eye_y, stroke_paint(INK, 3.6))

    # 3e. Lip-Sync Mouth Visemes
    mx, my = facing * 5.0, 34.0
    if mouth == "closed":
        if expr == "angry":
            canvas.drawArc(skia.Rect.MakeXYWH(mx - 20, my - 3, 40, 18), 200, 140, False, stroke_paint(INK, 4.0))
        elif expr == "deadpan":
            canvas.drawLine(mx - 20, my + 2, mx + 20, my + 2, stroke_paint(INK, 4.0))
        else:
            canvas.drawArc(skia.Rect.MakeXYWH(mx - 18, my - 9, 36, 18), 15, 150, False, stroke_paint(INK, 4.0))
    elif mouth == "smirk":
        p = skia.Path(); p.moveTo(mx - 20, my + 2); p.quadTo(mx + 6, my + 12, mx + 24, my - 6)
        canvas.drawPath(p, stroke_paint(INK, 4.2))
    elif mouth == "angry_teeth":
        r = skia.Rect.MakeXYWH(mx - 28, my - 11, 56, 25)
        canvas.drawRRect(skia.RRect.MakeRectXY(r, 9, 9), fill_paint(WHITE))
        canvas.drawLine(mx - 26, my + 1, mx + 26, my + 1, stroke_paint(INK, 2.6))
        for tx in (mx - 13, mx, mx + 13):
            canvas.drawLine(tx, my - 10, tx, my + 13, stroke_paint(INK, 2.2))
        canvas.drawRRect(skia.RRect.MakeRectXY(r, 9, 9), stroke_paint(INK, 3.8))
    elif mouth == "mid_a":
        r = skia.Rect.MakeXYWH(mx - 20, my - 9, 40, 25)
        canvas.drawOval(r, fill_paint(rgba(110, 24, 38)))
        canvas.drawArc(skia.Rect.MakeXYWH(mx - 14, my + 2, 28, 14), 190, 160, True, fill_paint(rgba(244, 114, 132)))
        canvas.drawOval(r, stroke_paint(INK, 3.8))
    elif mouth == "wide_o":
        r = skia.Rect.MakeXYWH(mx - 22, my - 12, 44, 34)
        canvas.drawOval(r, fill_paint(rgba(96, 18, 32)))
        canvas.drawOval(skia.Rect.MakeXYWH(mx - 13, my + 5, 26, 14), fill_paint(rgba(244, 114, 132)))
        canvas.drawOval(r, stroke_paint(INK, 4.0))
    elif mouth == "shout_tongue":
        r = skia.Rect.MakeXYWH(mx - 30, my - 12, 60, 38)
        canvas.drawRRect(skia.RRect.MakeRectXY(r, 15, 15), fill_paint(rgba(96, 18, 32)))
        canvas.drawRect(skia.Rect.MakeXYWH(mx - 22, my - 11, 44, 9), fill_paint(WHITE))
        canvas.drawOval(skia.Rect.MakeXYWH(mx - 16, my + 9, 32, 15), fill_paint(rgba(248, 113, 133)))
        canvas.drawRRect(skia.RRect.MakeRectXY(r, 15, 15), stroke_paint(INK, 4.0))

    # Mustaches
    if style in ("dad_mustache", "teacher_bald", "van_driver"):
        span_m = 62 if style == "van_driver" else 44
        mp = skia.Path()
        mp.moveTo(mx, my - 12)
        mp.cubicTo(mx - 18, my - 26, mx - span_m, my - 14, mx - span_m - 4, my + 6)
        mp.cubicTo(mx - 32, my + 10, mx - 12, my - 1, mx, my - 1)
        mp.cubicTo(mx + 12, my - 1, mx + 32, my + 10, mx + span_m + 4, my + 6)
        mp.cubicTo(mx + span_m, my - 14, mx + 18, my - 26, mx, my - 12)
        mp.close()
        canvas.drawPath(mp, fill_paint(hair))
        canvas.drawPath(mp, stroke_paint(INK, 3.6))

    if sweat:
        swp = skia.Path()
        swx, swy = hrx - 8, -44
        swp.moveTo(swx, swy - 20); swp.quadTo(swx + 14, swy + 4, swx, swy + 12); swp.quadTo(swx - 14, swy + 4, swx, swy - 20)
        canvas.drawPath(swp, fill_paint(rgba(125, 211, 252)))
        canvas.drawPath(swp, stroke_paint(INK, 2.8))
    if veins:
        vx_v, vy_v = -hrx + 22, -48
        for ang in (0, 90, 180, 270):
            canvas.save(); canvas.translate(vx_v, vy_v); canvas.rotate(ang)
            vp = skia.Path(); vp.moveTo(3, -10); vp.quadTo(3, -3, 10, -3)
            canvas.drawPath(vp, stroke_paint(rgba(220, 38, 38), 4.0))
            canvas.restore()

    canvas.restore()  # end head

    # ---- 4. FRONT CROSSING ARM ON TOP OF TORSO (ONLY WHEN CROSSING CHEST OR HOLDING PROP!) ----
    if cross_front:
        if facing >= 0:
            _draw_articulated_arm(canvas, rsx, rsy, rex, rey, rwx, rwy, sl_col, sl_sh, skin, skin_sh, rmode, 1.0, long_sl, prop_hand, facing)
        else:
            _draw_articulated_arm(canvas, lsx, lsy, lex, ley, lwx, lwy, sl_col, sl_sh, skin, skin_sh, lmode, -1.0, long_sl, prop_hand, facing)

    canvas.restore()  # end character


# ---------------------------------------------------------------------------
# 3. FOUR RICH 3/4-PERSPECTIVE INDIAN ENVIRONMENTS + FOREGROUND PROPS
# ---------------------------------------------------------------------------
def draw_bg_bedroom_morning(canvas: skia.Canvas, W: int = 1920, H: int = 1080, frame_idx: int = 0, fan_on: bool = False) -> None:
    """3/4 Perspective Indian Bedroom: corner wall, wooden floor, bed with bolster & quilt, carved door, switchboard, ceiling fan."""
    # Back wall (warm mango-cream) + Left angled perspective wall
    canvas.drawRect(skia.Rect.MakeXYWH(0, 0, W, 700), fill_paint(rgba(244, 226, 168)))
    lw = skia.Path()
    lw.moveTo(0, 0); lw.lineTo(430, 0); lw.lineTo(430, 665); lw.lineTo(0, 810); lw.close()
    canvas.drawPath(lw, fill_paint(rgba(224, 196, 134)))
    canvas.drawLine(430, 0, 430, 665, stroke_paint(rgba(146, 112, 68), 4.0))

    # Diagonal warm wooden plank floor
    fl = skia.Path()
    fl.moveTo(0, 810); fl.lineTo(430, 665); fl.lineTo(W, 665); fl.lineTo(W, H); fl.lineTo(0, H); fl.close()
    canvas.drawPath(fl, fill_paint(rgba(198, 142, 86)))
    for px in range(-200, W + 300, 145):
        canvas.drawLine(px, 665, px - 240, H, stroke_paint(rgba(154, 102, 54, 150), 3.0))
    canvas.drawLine(0, 810, 430, 665, stroke_paint(INK, 4.5))
    canvas.drawLine(430, 665, W, 665, stroke_paint(INK, 4.5))

    # Left wall barred Indian window + warm morning sunbeams!
    win = skia.Path()
    win.moveTo(68, 130); win.lineTo(335, 175); win.lineTo(335, 455); win.lineTo(68, 495); win.close()
    canvas.drawPath(win, fill_paint(rgba(186, 234, 255)))
    canvas.drawPath(win, stroke_paint(rgba(104, 64, 38), 8.0))
    for gy in (250, 330, 410):
        canvas.drawLine(72, gy, 332, gy - 15, stroke_paint(rgba(78, 52, 36), 4.0))
    beam = skia.Path()
    beam.moveTo(68, 130); beam.lineTo(335, 175); beam.lineTo(980, H); beam.lineTo(320, H); beam.close()
    canvas.drawPath(beam, fill_paint(rgba(255, 248, 196, 48)))

    # Ornate Indian wooden door with brass `kundi` latch on right back wall
    dx, dy, dw, dh = 1430, 135, 310, 530
    canvas.drawRect(skia.Rect.MakeXYWH(dx - 12, dy - 12, dw + 24, dh + 12), fill_paint(rgba(116, 68, 38)))
    canvas.drawRect(skia.Rect.MakeXYWH(dx, dy, dw, dh), fill_paint(rgba(158, 98, 56)))
    canvas.drawRect(skia.Rect.MakeXYWH(dx, dy, dw, dh), stroke_paint(INK, 4.2))
    canvas.drawLine(dx + dw / 2, dy, dx + dw / 2, dy + dh, stroke_paint(INK, 3.5))
    for py_p in (dy + 34, dy + 280):
        for px_p in (dx + 22, dx + dw / 2 + 18):
            canvas.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(px_p, py_p, 115, 195), 8, 8), stroke_paint(rgba(108, 62, 32), 3.5))
    # Brass kundi latch
    canvas.drawRect(skia.Rect.MakeXYWH(dx + dw / 2 - 26, dy + 248, 52, 14), fill_paint(rgba(234, 179, 8)))
    canvas.drawRect(skia.Rect.MakeXYWH(dx + dw / 2 - 26, dy + 248, 52, 14), stroke_paint(INK, 2.5))

    # Wall Switchboard next to door (with red fan switch!)
    sbx, sby = 1265, 320
    canvas.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(sbx, sby, 118, 82), 8, 8), fill_paint(rgba(248, 250, 252)))
    canvas.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(sbx, sby, 118, 82), 8, 8), stroke_paint(INK, 3.2))
    canvas.drawCircle(sbx + 32, sby + 41, 15, fill_paint(rgba(226, 232, 240)))
    canvas.drawCircle(sbx + 32, sby + 41, 15, stroke_paint(INK, 2.5))
    canvas.drawRect(skia.Rect.MakeXYWH(sbx + 68, sby + 24, 24, 34), fill_paint(rgba(220, 38, 38)))
    canvas.drawRect(skia.Rect.MakeXYWH(sbx + 68, sby + 24, 24, 34), stroke_paint(INK, 2.5))

    # Wall Clock reading 7:05 AM!
    cx_ck, cy_ck = 1090, 175
    canvas.drawCircle(cx_ck, cy_ck, 56, fill_paint(WHITE))
    canvas.drawCircle(cx_ck, cy_ck, 56, stroke_paint(rgba(124, 58, 24), 7.5))
    canvas.drawCircle(cx_ck, cy_ck, 60, stroke_paint(INK, 3.0))
    canvas.drawLine(cx_ck, cy_ck, cx_ck - 18, cy_ck + 26, stroke_paint(INK, 4.5))   # 7 hour hand
    canvas.drawLine(cx_ck, cy_ck, cx_ck + 12, cy_ck - 36, stroke_paint(rgba(220, 38, 38), 3.4))

    # Wooden Indian Palang / Bed with striped bedsheet, red bolster & blanket!
    bx, by, bw, bh = 460, 515, 760, 275
    # Headboard
    canvas.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(bx, by - 95, 44, bh + 95), 10, 10), fill_paint(rgba(122, 68, 36)))
    canvas.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(bx, by - 95, 44, bh + 95), 10, 10), stroke_paint(INK, 4.2))
    # Mattress with colorful Indian stripes
    mat_r = skia.Rect.MakeXYWH(bx + 28, by, bw - 28, 135)
    canvas.drawRRect(skia.RRect.MakeRectXY(mat_r, 18, 18), fill_paint(rgba(234, 246, 238)))
    canvas.save(); canvas.clipRRect(skia.RRect.MakeRectXY(mat_r, 18, 18))
    for sx_m in range(bx + 40, bx + bw, 68):
        canvas.drawRect(skia.Rect.MakeXYWH(sx_m, by, 32, 140), fill_paint(rgba(74, 168, 142, 175)))
    canvas.restore()
    canvas.drawRRect(skia.RRect.MakeRectXY(mat_r, 18, 18), stroke_paint(INK, 4.2))
    # Red pillow / bolster
    canvas.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(bx + 52, by - 36, 155, 58), 24, 24), fill_paint(rgba(220, 62, 78)))
    canvas.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(bx + 52, by - 36, 155, 58), 24, 24), stroke_paint(INK, 3.8))
    # Wooden bed frame & legs
    canvas.drawRect(skia.Rect.MakeXYWH(bx + 20, by + 115, bw - 16, 46), fill_paint(rgba(136, 78, 42)))
    canvas.drawRect(skia.Rect.MakeXYWH(bx + 20, by + 115, bw - 16, 46), stroke_paint(INK, 4.0))
    for lx_b in (bx + 26, bx + bw - 38):
        canvas.drawRect(skia.Rect.MakeXYWH(lx_b, by + 161, 32, 86), fill_paint(rgba(112, 62, 32)))
        canvas.drawRect(skia.Rect.MakeXYWH(lx_b, by + 161, 32, 86), stroke_paint(INK, 3.8))

    # Overhead 3-Blade Ceiling Fan + Sweeping Shadow!
    rot_deg = frame_idx * (15.0 if fan_on else 1.5)
    canvas.drawLine(860, 0, 860, 68, stroke_paint(INK, 7.0))
    for b in range(3):
        ang = math.radians(rot_deg + b * 120.0)
        bx_f = 860 + math.cos(ang) * 195
        by_f = 74 + math.sin(ang) * 34
        bp = capsule_path(860, 74, 12, bx_f, by_f, 18)
        draw_unified(canvas, bp, rgba(240, 236, 224), ink_w=4.5)
    canvas.drawCircle(860, 74, 24, fill_paint(rgba(226, 218, 198)))
    canvas.drawCircle(860, 74, 24, stroke_paint(INK, 4.0))


def draw_bg_living_room(canvas: skia.Canvas, W: int = 1920, H: int = 1080, tod: str = "morning") -> None:
    """3/4 Perspective Indian Living Room (morning sunlight OR evening warm lamp lighting)."""
    wall_col = rgba(238, 222, 172) if tod == "morning" else rgba(214, 186, 146)
    side_col = rgba(164, 214, 204) if tod == "morning" else rgba(132, 176, 168)
    canvas.drawRect(skia.Rect.MakeXYWH(0, 0, W, 695), fill_paint(wall_col))
    sw_p = skia.Path()
    sw_p.moveTo(0, 0); sw_p.lineTo(360, 0); sw_p.lineTo(360, 675); sw_p.lineTo(0, 795); sw_p.close()
    canvas.drawPath(sw_p, fill_paint(side_col))
    canvas.drawLine(360, 0, 360, 675, stroke_paint(rgba(110, 128, 118), 4.0))

    # Tiled floor + Maroon Desi Rug
    fl = skia.Path()
    fl.moveTo(0, 795); fl.lineTo(360, 675); fl.lineTo(W, 675); fl.lineTo(W, H); fl.lineTo(0, H); fl.close()
    canvas.drawPath(fl, fill_paint(rgba(236, 204, 166)))
    for tx in range(0, W + 240, 170):
        canvas.drawLine(tx, 675, tx - 190, H, stroke_paint(rgba(186, 146, 104, 125), 2.5))
    canvas.drawLine(0, 795, 360, 675, stroke_paint(INK, 4.2))
    canvas.drawLine(360, 675, W, 675, stroke_paint(INK, 4.2))

    rug = skia.Path()
    rug.moveTo(390, 775); rug.lineTo(1640, 775); rug.lineTo(1780, 1045); rug.lineTo(250, 1045); rug.close()
    canvas.drawPath(rug, fill_paint(rgba(164, 48, 72)))
    canvas.drawPath(rug, stroke_paint(INK, 3.8))
    rug_in = skia.Path()
    rug_in.moveTo(445, 800); rug_in.lineTo(1585, 800); rug_in.lineTo(1700, 1015); rug_in.lineTo(330, 1015); rug_in.close()
    canvas.drawPath(rug_in, stroke_paint(rgba(245, 188, 92), 4.0))

    # Framed wall photo + Hindi Calendar + Wall Clock
    canvas.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(520, 115, 195, 145), 8, 8), fill_paint(rgba(128, 72, 38)))
    canvas.drawRect(skia.Rect.MakeXYWH(536, 131, 163, 113), fill_paint(rgba(196, 228, 248)))
    canvas.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(520, 115, 195, 145), 8, 8), stroke_paint(INK, 3.6))

    cal_x, cal_y = 1480, 115
    canvas.drawRect(skia.Rect.MakeXYWH(cal_x, cal_y, 155, 210), fill_paint(WHITE))
    canvas.drawRect(skia.Rect.MakeXYWH(cal_x, cal_y, 155, 48), fill_paint(rgba(220, 38, 38)))
    canvas.drawString("2026", cal_x + 42, cal_y + 34, skia.Font(get_typeface(bold=True, display=False), 26), fill_paint(rgba(254, 240, 138)))
    canvas.drawRect(skia.Rect.MakeXYWH(cal_x, cal_y, 155, 210), stroke_paint(INK, 3.4))

    canvas.drawCircle(1120, 168, 54, fill_paint(WHITE))
    canvas.drawCircle(1120, 168, 54, stroke_paint(rgba(120, 53, 15), 7.0))
    canvas.drawCircle(1120, 168, 58, stroke_paint(INK, 3.0))
    if tod == "evening":
        canvas.drawLine(1120, 168, 1138, 196, stroke_paint(INK, 4.5))  # 5:00 PM
        canvas.drawLine(1120, 168, 1120, 130, stroke_paint(rgba(220, 38, 38), 3.2))
    else:
        canvas.drawLine(1120, 168, 1102, 194, stroke_paint(INK, 4.5))  # 7:12 AM
        canvas.drawLine(1120, 168, 1148, 152, stroke_paint(rgba(220, 38, 38), 3.2))

    # Plush 3-Seater Wooden Sofa with Rose-Pink Cushions (@Hardtoonz22 family_38M style!)
    sx, sy, sw, sh = 430, 425, 1120, 315
    canvas.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(sx + 36, sy, sw - 72, 205), 24, 24), fill_paint(rgba(226, 112, 124)))
    for div_x in (sx + sw * 0.36, sx + sw * 0.64):
        canvas.drawLine(div_x, sy + 14, div_x, sy + 195, stroke_paint(rgba(178, 72, 86), 4.0))
    canvas.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(sx + 36, sy, sw - 72, 205), 24, 24), stroke_paint(INK, 4.2))
    canvas.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(sx + 24, sy + 180, sw - 48, 92), 18, 18), fill_paint(rgba(212, 94, 108)))
    canvas.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(sx + 24, sy + 180, sw - 48, 92), 18, 18), stroke_paint(INK, 4.2))
    canvas.drawRect(skia.Rect.MakeXYWH(sx + 26, sy + 262, sw - 52, 44), fill_paint(rgba(124, 68, 36)))
    canvas.drawRect(skia.Rect.MakeXYWH(sx + 26, sy + 262, sw - 52, 44), stroke_paint(INK, 4.0))
    for ax in (sx, sx + sw - 58):
        canvas.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(ax, sy + 98, 58, 212), 14, 14), fill_paint(rgba(142, 80, 42)))
        canvas.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(ax, sy + 98, 58, 212), 14, 14), stroke_paint(INK, 4.2))


def draw_bg_street_van(
    canvas: skia.Canvas,
    W: int = 1920,
    H: int = 1080,
    frame_idx: int = 0,
    flat_tire: bool = False,
    van_gone: bool = False,
    van_moving: bool = False,
) -> None:
    """Sunny Indian Colony Street + Sharma Halwai Samosa Stall + 3/4-Angle Yellow MAGIC School Van!"""
    # Sky + fluffy cumulus clouds
    canvas.drawRect(skia.Rect.MakeXYWH(0, 0, W, 650), fill_paint(rgba(142, 214, 252)))
    for cx_c, cy_c in ((310, 110), (980, 88), (1580, 120)):
        for dx_c, dy_c, r_c in ((-55, 10, 38), (0, -8, 52), (58, 8, 42)):
            canvas.drawCircle(cx_c + dx_c, cy_c + dy_c, r_c, fill_paint(rgba(255, 255, 255, 235)))

    # Background colorful 2-story Indian colony houses + neem tree + utility wires!
    houses = [
        (40, 230, 380, 410, rgba(246, 198, 176)),
        (430, 195, 420, 445, rgba(244, 224, 158)),
        (1340, 215, 540, 425, rgba(186, 230, 212)),
    ]
    for hx, hy, hw, hh, hcol in houses:
        canvas.drawRect(skia.Rect.MakeXYWH(hx, hy, hw, hh), fill_paint(hcol))
        canvas.drawRect(skia.Rect.MakeXYWH(hx, hy, hw, hh), stroke_paint(INK, 3.6))
        # Balcony ledge + windows
        canvas.drawRect(skia.Rect.MakeXYWH(hx - 8, hy + hh * 0.45, hw + 16, 18), fill_paint(rgba(255, 255, 255)))
        canvas.drawRect(skia.Rect.MakeXYWH(hx - 8, hy + hh * 0.45, hw + 16, 18), stroke_paint(INK, 3.0))
        for wx_h in (hx + 45, hx + hw - 135):
            canvas.drawRect(skia.Rect.MakeXYWH(wx_h, hy + 48, 86, 98), fill_paint(rgba(125, 192, 232)))
            canvas.drawRect(skia.Rect.MakeXYWH(wx_h, hy + 48, 86, 98), stroke_paint(INK, 3.0))

    # Green Neem Tree behind footpath
    for tx_t, ty_t, tr_t in ((1020, 350, 92), (1110, 320, 104), (1195, 360, 86)):
        canvas.drawCircle(tx_t, ty_t, tr_t, fill_paint(rgba(74, 168, 88)))
        canvas.drawCircle(tx_t, ty_t, tr_t, stroke_paint(INK, 3.5))
    canvas.drawRect(skia.Rect.MakeXYWH(1095, 415, 38, 225), fill_paint(rgba(116, 72, 42)))

    # SHARMA HALWAI HOT SAMOSA STALL (Left Midground — crucial Act 2 story location!)
    st_x, st_y = 88, 395
    canvas.drawRect(skia.Rect.MakeXYWH(st_x, st_y + 62, 340, 185), fill_paint(rgba(254, 243, 199)))
    canvas.drawRect(skia.Rect.MakeXYWH(st_x, st_y + 62, 340, 185), stroke_paint(INK, 3.8))
    # Red & white striped halwai awning + signboard
    aw = skia.Path()
    aw.moveTo(st_x - 18, st_y + 66); aw.lineTo(st_x + 358, st_y + 66); aw.lineTo(st_x + 332, st_y + 18); aw.lineTo(st_x + 8, st_y + 18); aw.close()
    canvas.drawPath(aw, fill_paint(rgba(220, 38, 38)))
    canvas.drawPath(aw, stroke_paint(INK, 3.6))
    canvas.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(st_x + 22, st_y - 28, 296, 48), 8, 8), fill_paint(rgba(250, 204, 21)))
    canvas.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(st_x + 22, st_y - 28, 296, 48), 8, 8), stroke_paint(INK, 3.5))
    draw_outlined_text(canvas, "SHARMA SAMOSA", st_x + 170, st_y + 7, 30, rgba(185, 28, 28), WHITE, 3.5, align="center")
    # Black iron kadhai + golden samosa stack + rising steam wisps!
    canvas.drawArc(skia.Rect.MakeXYWH(st_x + 54, st_y + 135, 110, 56), 0, 180, True, fill_paint(rgba(38, 42, 48)))
    for sm_i in range(4):
        canvas.drawCircle(st_x + 225 + sm_i * 20, st_y + 152 - (sm_i % 2) * 14, 14, fill_paint(rgba(217, 142, 42)))
    for sw_i in range(3):
        sy_st = st_y + 115 - ((frame_idx * 3 + sw_i * 18) % 45)
        canvas.drawArc(skia.Rect.MakeXYWH(st_x + 80 + sw_i * 26, sy_st, 18, 26), 90, 180, False, stroke_paint(rgba(255, 255, 255, 170), 3.0))

    # Footpath + Asphalt Colony Road
    canvas.drawRect(skia.Rect.MakeXYWH(0, 635, W, 42), fill_paint(rgba(203, 213, 225)))
    canvas.drawLine(0, 635, W, 635, stroke_paint(INK, 3.8))
    canvas.drawRect(skia.Rect.MakeXYWH(0, 677, W, H - 677), fill_paint(rgba(74, 80, 92)))
    canvas.drawLine(0, 677, W, 677, stroke_paint(INK, 4.2))
    for rx in range(40, W, 240):
        canvas.drawRect(skia.Rect.MakeXYWH(rx, 865, 125, 16), fill_paint(rgba(248, 250, 252, 210)))

    if van_gone:
        # Tiny receding yellow van far down the road on the right (for Beat 13-14 when van leaves them behind!!)
        vx_far = min(1720.0, 1420.0 + (frame_idx % 48) * 6.5)
        canvas.save()
        canvas.translate(vx_far, 585)
        canvas.scale(0.32, 0.32)
        _draw_yellow_magic_van(canvas, 0, 0, flat_tire=False, bounce=math.sin(frame_idx * 1.4) * 5.0)
        canvas.restore()
        # Dust clouds behind speeding van!
        for dc in range(3):
            canvas.drawCircle(vx_far - 35 - dc * 28, 695 - dc * 6, 22 - dc * 4, fill_paint(rgba(226, 232, 240, 180)))
        return

    bounce = math.sin(frame_idx * 1.1) * 5.5 if van_moving else 0.0
    _draw_yellow_magic_van(canvas, 760.0, 315.0, flat_tire=flat_tire, bounce=bounce)


def _draw_yellow_magic_van(canvas: skia.Canvas, vx: float, vy: float, flat_tire: bool = False, bounce: float = 0.0) -> None:
    """Detailed 3/4-perspective Indian Yellow 'MAGIC' School Van."""
    canvas.save()
    canvas.translate(vx, vy + bounce)
    if flat_tire:
        canvas.rotate(-3.2)  # Tilted down toward punctured front-left wheel!

    # Ground shadow under van
    canvas.drawOval(skia.Rect.MakeXYWH(20, 385, 920, 56), fill_paint(rgba(18, 20, 28, 95)))

    # 3/4 Van body polygon (sloped front windshield + tall boxy passenger cabin)
    body = skia.Path()
    body.moveTo(85, 50)
    body.lineTo(885, 38)
    body.quadTo(930, 38, 935, 86)
    body.lineTo(940, 355)
    body.lineTo(18, 365)
    body.lineTo(14, 215)
    body.lineTo(85, 50)
    body.close()
    canvas.drawPath(body, fill_paint(rgba(246, 192, 26)))
    # Lower darker ochre cel shade + black school-bus stripe
    canvas.save()
    canvas.clipPath(body)
    canvas.drawRect(skia.Rect.MakeXYWH(0, 255, 960, 120), fill_paint(rgba(222, 162, 14)))
    canvas.drawRect(skia.Rect.MakeXYWH(0, 228, 960, 26), fill_paint(rgba(30, 34, 44)))
    canvas.restore()
    canvas.drawPath(body, stroke_paint(INK, 5.5))

    # Angled front windshield + headlights + front grille (`MAGIC` plate!)
    ws = skia.Path()
    ws.moveTo(96, 68); ws.lineTo(245, 68); ws.lineTo(235, 198); ws.lineTo(38, 198); ws.close()
    canvas.drawPath(ws, fill_paint(rgba(176, 226, 250)))
    canvas.drawPath(ws, stroke_paint(INK, 4.5))
    # Front grille + headlights + number plate
    canvas.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(34, 262, 128, 52), 8, 8), fill_paint(rgba(34, 38, 46)))
    canvas.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(18, 265, 26, 36), 6, 6), fill_paint(rgba(254, 249, 195)))
    canvas.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(162, 265, 36, 36), 6, 6), fill_paint(rgba(254, 249, 195)))
    canvas.drawRect(skia.Rect.MakeXYWH(52, 324, 96, 28), fill_paint(WHITE))
    canvas.drawRect(skia.Rect.MakeXYWH(52, 324, 96, 28), stroke_paint(INK, 2.8))
    canvas.drawString("MAGIC", 64, 346, skia.Font(get_typeface(bold=True, display=False), 21), fill_paint(INK))

    # 3 Side Windows packed with squished cartoon kids & schoolbags!
    for idx_w, wx_w in enumerate((285, 505, 715)):
        wr = skia.Rect.MakeXYWH(wx_w, 72, 185, 132)
        canvas.drawRRect(skia.RRect.MakeRectXY(wr, 14, 14), fill_paint(rgba(186, 232, 252)))
        canvas.save()
        canvas.clipRRect(skia.RRect.MakeRectXY(wr, 14, 14))
        for kx_off, skin_k in ((55, rgba(234, 184, 140)), (130, rgba(218, 166, 122))):
            canvas.drawCircle(wx_w + kx_off, 162, 34, fill_paint(skin_k))
            canvas.drawCircle(wx_w + kx_off, 162, 34, stroke_paint(INK, 3.2))
            canvas.drawCircle(wx_w + kx_off - 9, 156, 8, fill_paint(WHITE))
            canvas.drawCircle(wx_w + kx_off + 9, 156, 8, fill_paint(WHITE))
            canvas.drawCircle(wx_w + kx_off - 9, 156, 3, fill_paint(INK))
            canvas.drawCircle(wx_w + kx_off + 9, 156, 3, fill_paint(INK))
        canvas.restore()
        canvas.drawRRect(skia.RRect.MakeRectXY(wr, 14, 14), stroke_paint(INK, 4.5))

    draw_outlined_text(canvas, "MAGIC SCHOOL VAN", 585, 304, 42, WHITE, INK, 6.5, align="center")

    # Front & Rear Wheels (Front tire squashed flat with air-hiss lines if `flat_tire=True`!)
    if flat_tire:
        fw = skia.Path()
        fw.moveTo(195, 342); fw.quadTo(265, 315, 335, 342); fw.lineTo(352, 398); fw.lineTo(178, 398); fw.close()
        canvas.drawPath(fw, fill_paint(rgba(30, 32, 38)))
        canvas.drawPath(fw, stroke_paint(INK, 5.0))
        canvas.drawCircle(265, 368, 22, fill_paint(rgba(203, 213, 225)))
        # Puncture air hiss lines!
        for ang_h in (-135, -95, -55):
            rh = math.radians(ang_h)
            canvas.drawLine(265 + math.cos(rh) * 44, 340 + math.sin(rh) * 28, 265 + math.cos(rh) * 82, 340 + math.sin(rh) * 58, stroke_paint(WHITE, 4.0))
    else:
        canvas.drawCircle(265, 368, 58, fill_paint(rgba(30, 32, 38)))
        canvas.drawCircle(265, 368, 58, stroke_paint(INK, 5.2))
        canvas.drawCircle(265, 368, 25, fill_paint(rgba(203, 213, 225)))

    canvas.drawCircle(785, 364, 58, fill_paint(rgba(30, 32, 38)))
    canvas.drawCircle(785, 364, 58, stroke_paint(INK, 5.2))
    canvas.drawCircle(785, 364, 25, fill_paint(rgba(203, 213, 225)))
    canvas.restore()


def draw_bg_classroom(canvas: skia.Canvas, W: int = 1920, H: int = 1080) -> None:
    """3/4 Perspective Indian Classroom with sunlit corridor windows, chalkboard & teacher podium."""
    # Upper cream wall + lower sage-green Indian school wainscot
    canvas.drawRect(skia.Rect.MakeXYWH(0, 0, W, 430), fill_paint(rgba(242, 236, 210)))
    canvas.drawRect(skia.Rect.MakeXYWH(0, 430, W, 285), fill_paint(rgba(142, 182, 154)))
    canvas.drawLine(0, 430, W, 430, stroke_paint(rgba(88, 122, 98), 4.0))

    # Left perspective window wall
    lw = skia.Path()
    lw.moveTo(0, 0); lw.lineTo(295, 0); lw.lineTo(295, 695); lw.lineTo(0, 825); lw.close()
    canvas.drawPath(lw, fill_paint(rgba(124, 164, 138)))
    canvas.drawLine(295, 0, 295, 695, stroke_paint(INK, 4.0))
    for wy_c in (120, 360):
        w_p = skia.Path()
        w_p.moveTo(45, wy_c); w_p.lineTo(245, wy_c + 24); w_p.lineTo(245, wy_c + 185); w_p.lineTo(45, wy_c + 195); w_p.close()
        canvas.drawPath(w_p, fill_paint(rgba(196, 236, 255)))
        canvas.drawPath(w_p, stroke_paint(INK, 4.0))

    # Classroom stone tile floor
    fl = skia.Path()
    fl.moveTo(0, 825); fl.lineTo(295, 695); fl.lineTo(W, 695); fl.lineTo(W, H); fl.lineTo(0, H); fl.close()
    canvas.drawPath(fl, fill_paint(rgba(208, 218, 212)))
    for fx in range(280, W + 240, 180):
        canvas.drawLine(fx, 695, fx - 160, H, stroke_paint(rgba(164, 178, 170), 2.5))
    canvas.drawLine(295, 695, W, 695, stroke_paint(INK, 4.2))

    # Large Dark-Green Blackboard + Chalk Ledge
    bx, by, bw, bh = 420, 92, 1180, 375
    canvas.drawRect(skia.Rect.MakeXYWH(bx - 16, by - 16, bw + 32, bh + 32), fill_paint(rgba(134, 82, 44)))
    canvas.drawRect(skia.Rect.MakeXYWH(bx - 16, by - 16, bw + 32, bh + 32), stroke_paint(INK, 4.4))
    canvas.drawRect(skia.Rect.MakeXYWH(bx, by, bw, bh), fill_paint(rgba(32, 88, 62)))
    canvas.drawRect(skia.Rect.MakeXYWH(bx, by, bw, bh), stroke_paint(INK, 3.4))
    tf = get_typeface(bold=True, display=False)
    canvas.drawString("CLASS 10-B  |  ATTENDANCE: 8:00 AM SHARP!", bx + 54, by + 68, skia.Font(tf, 34), fill_paint(rgba(241, 245, 249, 220)))
    canvas.drawString("LATE COMERS = STAND OUTSIDE + CALL PARENTS", bx + 54, by + 142, skia.Font(tf, 30), fill_paint(rgba(254, 240, 138, 210)))


def draw_foreground_props(canvas: skia.Canvas, bg_name: str, beat: dict[str, Any], W: int = 1920, H: int = 1080) -> None:
    """Foreground depth furniture drawn OVER characters' lower legs so characters sit naturally inside the room!"""
    shot = beat.get("shot", "two_shot")
    if shot in ("extreme_macro_face", "psychedelic_panic", "split_diagonal", "insert_prop_gag"):
        return

    if bg_name == "classroom" and beat.get("desks_fg", False):
        # Wooden Indian school desks with open notebooks in front of seated students!
        for dx_d in (360, 880):
            top = skia.Path()
            top.moveTo(dx_d, 760); top.lineTo(dx_d + 410, 760); top.lineTo(dx_d + 440, 815); top.lineTo(dx_d - 30, 815); top.close()
            canvas.drawPath(top, fill_paint(rgba(168, 108, 58)))
            canvas.drawPath(top, stroke_paint(INK, 4.2))
            canvas.drawRect(skia.Rect.MakeXYWH(dx_d - 18, 815, 446, 165), fill_paint(rgba(138, 84, 42)))
            canvas.drawRect(skia.Rect.MakeXYWH(dx_d - 18, 815, 446, 165), stroke_paint(INK, 4.2))
            # Open white notebook on desk
            nb = skia.Rect.MakeXYWH(dx_d + 130, 772, 130, 32)
            canvas.drawRRect(skia.RRect.MakeRectXY(nb, 4, 4), fill_paint(WHITE))
            canvas.drawRRect(skia.RRect.MakeRectXY(nb, 4, 4), stroke_paint(INK, 2.6))

    elif bg_name == "living_room" and beat.get("table_prop") == "lauki_feast":
        # Foreground wooden coffee table with a GIANT steaming steel pot of boiled green Lauki (Act 3 Finale Payoff!)
        tx, ty = 690, 815
        canvas.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(tx, ty, 540, 48), 10, 10), fill_paint(rgba(142, 82, 42)))
        canvas.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(tx, ty, 540, 48), 10, 10), stroke_paint(INK, 4.2))
        canvas.drawRect(skia.Rect.MakeXYWH(tx + 36, ty + 48, 34, 150), fill_paint(rgba(116, 64, 32)))
        canvas.drawRect(skia.Rect.MakeXYWH(tx + 470, ty + 48, 34, 150), fill_paint(rgba(116, 64, 32)))
        # Giant bowl of green boiled Lauki!
        draw_hand_prop(canvas, "lauki_bowl", tx + 270, ty - 22, facing=1)


def draw_background(canvas: skia.Canvas, bg_name: str, W: int = 1920, H: int = 1080, frame_idx: int = 0, beat: dict[str, Any] | None = None) -> None:
    b = beat or {}
    if bg_name == "bedroom_morning":
        draw_bg_bedroom_morning(canvas, W, H, frame_idx=frame_idx, fan_on=bool(b.get("fan_on", False)))
    elif bg_name in ("street_van", "school_van"):
        draw_bg_street_van(
            canvas, W, H,
            frame_idx=frame_idx,
            flat_tire=bool(b.get("flat_tire", False)),
            van_gone=bool(b.get("van_gone", False)),
            van_moving=bool(b.get("van_moving", False)),
        )
    elif bg_name == "classroom":
        draw_bg_classroom(canvas, W, H)
    else:
        draw_bg_living_room(canvas, W, H, tod=str(b.get("tod", "morning")))


def draw_cinematic_vignette(canvas: skia.Canvas, W: int = 1920, H: int = 1080) -> None:
    """Subtle soft edge vignette so every frame reads with broadcast depth (never flat MS-Paint corners)."""
    shader = skia.GradientShader.MakeRadial(
        center=(W * 0.5, H * 0.5),
        radius=W * 0.66,
        colors=[rgba(0, 0, 0, 0), rgba(0, 0, 0, 0), rgba(14, 12, 22, 68)],
        positions=[0.0, 0.72, 1.0],
    )
    p = skia.Paint(AntiAlias=True)
    p.setShader(shader)
    canvas.drawRect(skia.Rect.MakeXYWH(0, 0, W, H), p)


# ---------------------------------------------------------------------------
# 4. COMIC FRAME FX & 10 CAMERA SHOTS
# ---------------------------------------------------------------------------
def draw_speed_lines(canvas: skia.Canvas, W: int, H: int, frame_idx: int, color: int = rgba(255, 255, 255, 175)) -> None:
    cx, cy = W / 2.0, H / 2.0
    for i in range(32):
        ang = math.radians(i * 11.25 + (frame_idx % 3) * 3.5)
        r_in = 360 + ((i * 53 + frame_idx * 17) % 130)
        r_out = 1220
        p = skia.Path()
        p.moveTo(cx + math.cos(ang) * r_in, cy + math.sin(ang) * r_in)
        p.lineTo(cx + math.cos(ang - 0.022) * r_out, cy + math.sin(ang - 0.022) * r_out)
        p.lineTo(cx + math.cos(ang + 0.022) * r_out, cy + math.sin(ang + 0.022) * r_out)
        p.close()
        canvas.drawPath(p, fill_paint(color))


def draw_prop_gag(canvas: skia.Canvas, beat: dict[str, Any], local_t: float, dur: float, W: int = 1920, H: int = 1080) -> None:
    prop = beat.get("prop") or {}
    headline = str(prop.get("headline", "HOMEWORK INSPECTION"))
    big_num = str(prop.get("big_value", "CAUGHT RED-HANDED!!"))
    sub_lines = list(prop.get("lines") or [])

    canvas.drawRect(skia.Rect.MakeXYWH(0, 0, W, H), fill_paint(rgba(245, 192, 28)))
    cx, cy = W / 2.0, H / 2.0
    for i in range(18):
        a0 = math.radians(i * 20 + local_t * 22.0)
        a1 = a0 + math.radians(10)
        p = skia.Path(); p.moveTo(cx, cy)
        p.lineTo(cx + math.cos(a0) * 1400, cy + math.sin(a0) * 1400)
        p.lineTo(cx + math.cos(a1) * 1400, cy + math.sin(a1) * 1400); p.close()
        canvas.drawPath(p, fill_paint(rgba(234, 146, 18)))

    pop = min(1.0, local_t / 0.16)
    sc = 0.86 + 0.16 * math.sin(pop * math.pi * 0.65)
    canvas.save()
    canvas.translate(cx, cy); canvas.rotate(-2.2); canvas.scale(sc, sc)

    paper = skia.Rect.MakeXYWH(-500, -335, 1000, 670)
    canvas.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-484, -318, 1000, 670), 22, 22), fill_paint(rgba(0, 0, 0, 85)))
    canvas.drawRRect(skia.RRect.MakeRectXY(paper, 22, 22), fill_paint(rgba(255, 252, 240)))
    canvas.drawRRect(skia.RRect.MakeRectXY(paper, 22, 22), stroke_paint(INK, 7.5))
    canvas.drawRect(skia.Rect.MakeXYWH(-496, -331, 992, 104), fill_paint(rgba(214, 38, 38)))
    draw_outlined_text(canvas, headline.upper(), 0, -260, 54, rgba(254, 240, 138), INK, 6.5, align="center")

    for ly in range(-165, 285, 68):
        canvas.drawLine(-445, ly, 445, ly, stroke_paint(rgba(148, 163, 184, 140), 2.2))

    draw_outlined_text(canvas, big_num, 0, -76, 102, rgba(214, 38, 38), INK, 9.0, align="center")
    for idx, line in enumerate(sub_lines[:3]):
        if local_t >= idx * 0.28:
            draw_outlined_text(canvas, f">> {line}", -425, 48 + idx * 80, 40, rgba(30, 41, 59), WHITE, 4.0, align="left", display=False)

    if local_t >= min(0.70, dur * 0.42):
        canvas.save(); canvas.translate(250, 195); canvas.rotate(-13)
        sr = skia.Rect.MakeXYWH(-195, -50, 390, 100)
        canvas.drawRRect(skia.RRect.MakeRectXY(sr, 14, 14), stroke_paint(rgba(214, 38, 38), 7.5))
        draw_outlined_text(canvas, str(prop.get("stamp", "PAPA CALLED!!")), 0, 17, 46, rgba(214, 38, 38), WHITE, 4.0, align="center")
        canvas.restore()
    canvas.restore()


def pick_mouth_viseme(rms_val: float, expr: str, frame_idx: int) -> str:
    if rms_val < 0.030:
        if expr == "smug":
            return "smirk"
        if expr == "angry":
            return "angry_teeth" if (frame_idx % 10 < 4) else "closed"
        return "closed"
    if rms_val < 0.082:
        return "mid_a"
    if rms_val < 0.155:
        return "wide_o" if (frame_idx % 4 < 2) else "mid_a"
    return "angry_teeth" if expr == "angry" and (frame_idx % 3 == 0) else "shout_tongue"


def render_frame_rgb(
    beat: dict[str, Any],
    frame_idx: int,
    local_t: float,
    dur: float,
    rms_val: float,
    W: int = 1920,
    H: int = 1080,
) -> np.ndarray:
    surf_key = (W, H)
    surface = _SURF_CACHE.get(surf_key)
    if surface is None:
        surface = skia.Surface(W, H)
        _SURF_CACHE[surf_key] = surface
    canvas = surface.getCanvas()
    canvas.clear(INK)

    shot = beat.get("shot", "two_shot")
    bg = beat.get("bg", "living_room")
    speaker = beat.get("speaker", "bantu")
    listener = beat.get("listener", "papa")
    expr = beat.get("expr", "normal")
    listener_expr = beat.get("listener_expr", "deadpan")
    pose = beat.get("pose", "idle")
    listener_pose = beat.get("listener_pose", "idle")
    stance = beat.get("stance", "stand")
    listener_stance = beat.get("listener_stance", "stand")
    prop_hand = str(beat.get("prop_hand") or "none")
    listener_prop = str(beat.get("listener_prop") or "none")
    cast_in_room = beat.get("cast") or ["mummy", "bantu", "papa"]

    # Mid-beat gesture/camera emphasis on beats >= 2.6s so ZERO static holds occur!
    mid_snap = (dur >= 2.6) and (local_t >= dur * 0.52) and stance != "run"
    if mid_snap and pose not in ("hold", "run", "hips"):
        alt_poses = {"idle": "point", "point": "rant", "rant": "shrug", "shrug": "point", "think": "point", "panic": "rant"}
        pose = alt_poses.get(pose, pose)
    mid_zoom = 1.08 if (mid_snap and shot in ("two_shot", "wide_room", "ots_reverse")) else 1.0

    sp_blink = ((frame_idx + 17) % 74) < 3
    li_blink = ((frame_idx + 49) % 83) < 3

    snap_dt = local_t - (dur * 0.52) if mid_snap else local_t
    if 0.0 <= snap_dt < 0.06:
        squash = (1.06, 0.95)
    elif 0.06 <= snap_dt < 0.12:
        squash = (0.98, 1.03)
    else:
        squash = (1.0, 1.0)

    mouth = pick_mouth_viseme(rms_val, expr, frame_idx)
    talk_bob = -5.0 * min(1.0, rms_val * 5.0) * abs(math.sin(frame_idx * 0.9)) if rms_val >= 0.030 else 0.0
    sweat = bool(beat.get("sweat", expr == "shock"))
    veins = bool(beat.get("veins", expr == "angry"))

    shake_x = shake_y = 0.0
    if beat.get("shake") and local_t < 0.26:
        decay = 1.0 - (local_t / 0.26)
        shake_x = math.sin(frame_idx * 2.9) * 14.0 * decay
        shake_y = math.cos(frame_idx * 3.7) * 10.0 * decay

    # ---- SHOT ROUTING ----
    if shot == "insert_prop_gag":
        canvas.save()
        canvas.translate(shake_x, shake_y)
        draw_prop_gag(canvas, beat, local_t, dur, W, H)
        canvas.restore()

    elif shot == "psychedelic_panic":
        canvas.drawRect(skia.Rect.MakeXYWH(0, 0, W, H), fill_paint(rgba(18, 52, 68)))
        for ring_i in range(11, 0, -1):
            rad_r = ring_i * 115.0 - ((frame_idx * 14) % 115)
            col_r = rgba(42, 138, 126) if ring_i % 2 == 0 else rgba(26, 78, 104)
            canvas.drawCircle(W / 2, H / 2, max(12.0, rad_r), fill_paint(col_r))
        draw_speed_lines(canvas, W, H, frame_idx, rgba(250, 224, 21, 170))
        for qx, qy, qtxt in ((340, 310, "?"), (1560, 290, "?!"), (390, 740, "!"), (1520, 720, "?")):
            bob_q = math.sin(frame_idx * 0.35 + qx) * 14.0
            draw_outlined_text(canvas, qtxt, qx, qy + bob_q, 108, rgba(134, 239, 172), INK, 10.0, align="center")
        canvas.save()
        canvas.translate(shake_x, shake_y)
        draw_character(canvas, speaker, 960, 760, scale=1.95, facing=1, expr=expr, mouth=mouth, pose=pose, stance="stand", prop_hand=prop_hand, blink=sp_blink, squash=squash, talk_bob=talk_bob, sweat=True, veins=True, frame_idx=frame_idx)
        canvas.restore()

    elif shot == "extreme_macro_face":
        canvas.save()
        canvas.translate(shake_x * 1.2, shake_y * 1.2)
        draw_background(canvas, bg, W, H, frame_idx=frame_idx, beat=beat)
        canvas.drawRect(skia.Rect.MakeXYWH(0, 0, W, H), fill_paint(rgba(12, 16, 28, 70)))
        draw_character(canvas, speaker, 960, 1080, scale=3.35, facing=1, expr=expr, mouth=mouth, pose="idle", blink=sp_blink, squash=squash, talk_bob=talk_bob * 1.15, sweat=sweat, veins=veins, frame_idx=frame_idx)
        canvas.restore()

    elif shot == "split_diagonal":
        draw_background(canvas, bg, W, H, frame_idx=frame_idx, beat=beat)
        canvas.drawRect(skia.Rect.MakeXYWH(0, 0, W, H), fill_paint(rgba(15, 23, 42, 95)))
        draw_character(canvas, listener, 520, 360, scale=1.42, facing=1, expr="smug" if listener == "chintu" else "angry", mouth="smirk" if listener == "chintu" else "angry_teeth", pose="hold" if listener_prop != "none" else "point", prop_hand=listener_prop, blink=li_blink, gaze_x=0.7, frame_idx=frame_idx)

        bot_p = skia.Path(); bot_p.moveTo(0, 620); bot_p.lineTo(W, 470); bot_p.lineTo(W, H); bot_p.lineTo(0, H); bot_p.close()
        canvas.save(); canvas.clipPath(bot_p)
        canvas.drawRect(skia.Rect.MakeXYWH(0, 0, W, H), fill_paint(rgba(254, 240, 138)))
        draw_speed_lines(canvas, W, H, frame_idx, rgba(249, 115, 22, 85))
        draw_character(canvas, speaker, 1340, 815, scale=1.58, facing=-1, expr=expr, mouth=mouth, pose=pose, prop_hand=prop_hand, blink=sp_blink, gaze_x=-0.7, squash=squash, talk_bob=talk_bob, sweat=True, frame_idx=frame_idx)
        canvas.restore()

        mid_p = skia.Path(); mid_p.moveTo(0, 445); mid_p.lineTo(W, 305); mid_p.lineTo(W, 485); mid_p.lineTo(0, 625); mid_p.close()
        canvas.save(); canvas.clipPath(mid_p)
        canvas.drawRect(skia.Rect.MakeXYWH(0, 0, W, H), fill_paint(rgba(214, 38, 38)))
        draw_character(canvas, "mummy", 960, 665, scale=2.45, facing=1, expr="angry", mouth="closed", pose="hips", veins=True, frame_idx=frame_idx)
        canvas.restore()
        canvas.drawLine(-20, 445, W + 20, 305, stroke_paint(INK, 12.0))
        canvas.drawLine(-20, 625, W + 20, 485, stroke_paint(INK, 12.0))

    elif shot == "host_cutin":
        draw_background(canvas, bg, W, H, frame_idx=frame_idx, beat=beat)
        draw_character(canvas, listener, 1360, 560, scale=1.15, facing=-1, expr=listener_expr, mouth="closed", pose=listener_pose, stance=listener_stance, frame_idx=frame_idx)
        draw_foreground_props(canvas, bg, beat, W, H)
        canvas.drawRect(skia.Rect.MakeXYWH(0, 0, W, H), fill_paint(rgba(10, 14, 26, 138)))
        slide_p = min(1.0, local_t / 0.16)
        ease_out = 1.0 - (1.0 - slide_p) ** 3
        hy = 1220 - ease_out * 430
        draw_character(canvas, speaker, 720, hy, scale=1.82, facing=1, expr=expr, mouth=mouth, pose=pose, prop_hand=prop_hand, blink=sp_blink, squash=squash, talk_bob=talk_bob, sweat=sweat, veins=veins, frame_idx=frame_idx)

    elif shot == "punch_closeup":
        zoom = 1.0 + min(0.08, local_t * 0.04)
        canvas.save()
        canvas.translate(W / 2 + shake_x, H / 2 + shake_y)
        canvas.scale(zoom, zoom)
        canvas.translate(-W / 2, -H / 2)
        draw_background(canvas, bg, W, H, frame_idx=frame_idx, beat=beat)
        if beat.get("speedlines", False):
            canvas.drawRect(skia.Rect.MakeXYWH(0, 0, W, H), fill_paint(rgba(220, 38, 38, 52) if expr == "angry" else rgba(15, 23, 42, 48)))
            draw_speed_lines(canvas, W, H, frame_idx, rgba(254, 240, 138, 155) if expr == "angry" else rgba(255, 255, 255, 145))
        draw_character(canvas, speaker, 960, 760, scale=2.05, facing=1, expr=expr, mouth=mouth, pose=pose, prop_hand=prop_hand, blink=sp_blink, squash=squash, talk_bob=talk_bob, sweat=sweat, veins=veins, frame_idx=frame_idx)
        canvas.restore()
        if local_t < 0.045 and beat.get("flash", False):
            canvas.drawRect(skia.Rect.MakeXYWH(0, 0, W, H), fill_paint(rgba(255, 255, 255, 145)))

    elif shot == "ots_reverse":
        canvas.save()
        canvas.translate(W / 2 + shake_x, H / 2 + shake_y)
        canvas.scale(mid_zoom, mid_zoom)
        canvas.translate(-W / 2, -H / 2)
        draw_background(canvas, bg, W, H, frame_idx=frame_idx, beat=beat)
        draw_character(canvas, speaker, 1190, 620, scale=1.48, facing=-1, expr=expr, mouth=mouth, pose=pose, stance=stance, prop_hand=prop_hand, blink=sp_blink, gaze_x=-0.6, squash=squash, talk_bob=talk_bob, sweat=sweat, veins=veins, frame_idx=frame_idx)
        draw_foreground_props(canvas, bg, beat, W, H)
        # Foreground listener back-of-head & shoulder silhouette on left third
        canvas.save()
        canvas.translate(290, 900)
        sh_sil = capsule_path(-160, 40, 115, 160, 40, 115)
        hd_sil = skia.Path(); hd_sil.addCircle(0, -155, 128)
        draw_unified(canvas, union_paths([sh_sil, hd_sil]), rgba(28, 24, 36), ink_w=8.0)
        canvas.restore()
        canvas.restore()

    elif shot == "wide_room":
        zoom = (1.0 + (local_t / max(0.5, dur)) * 0.04) * mid_zoom
        canvas.save()
        canvas.translate(W / 2 + shake_x, H / 2 + shake_y)
        canvas.scale(zoom, zoom)
        canvas.translate(-W / 2, -H / 2)
        draw_background(canvas, bg, W, H, frame_idx=frame_idx, beat=beat)

        n = max(1, len(cast_in_room))
        if stance == "run" or beat.get("chase_motion"):
            # Dynamic left-to-right colony street sprint!
            prog = local_t / max(0.5, dur)
            xs = [360 + prog * 540 + i * 260 for i in range(n)]
        else:
            xs = [460 + i * (1000 / max(1, n - 1)) for i in range(n)] if n > 1 else [960]

        sp_idx = cast_in_room.index(speaker) if speaker in cast_in_room else 0
        for i, cid in enumerate(cast_in_room):
            is_sp = (cid == speaker)
            c_facing = 1 if (stance == "run" or i < sp_idx) else (-1 if i > sp_idx else (1 if i == 0 else -1))
            c_gaze = 0.0 if is_sp else (0.7 if sp_idx > i else -0.7)
            c_stance = stance if is_sp else listener_stance
            y_pos = 595.0 if c_stance != "sit" else 635.0
            draw_character(
                canvas, cid, xs[i], y_pos,
                scale=1.18 if is_sp else 1.12,
                facing=c_facing,
                expr=expr if is_sp else listener_expr,
                mouth=mouth if is_sp else "closed",
                pose=pose if is_sp else listener_pose,
                stance=c_stance,
                prop_hand=prop_hand if is_sp else (listener_prop if cid == listener else "none"),
                blink=sp_blink if is_sp else li_blink,
                gaze_x=c_gaze,
                squash=squash if is_sp else (1.0, 1.0),
                talk_bob=talk_bob if is_sp else 0.0,
                sweat=sweat if is_sp else False,
                veins=veins if is_sp else False,
                frame_idx=frame_idx + i * 7,
            )
        draw_foreground_props(canvas, bg, beat, W, H)
        canvas.restore()

    else:
        # `two_shot`: Medium tight 2-character dialogue banter with grounded knees/legs!
        zoom = (1.0 + (local_t / max(0.5, dur)) * 0.03) * mid_zoom
        canvas.save()
        canvas.translate(W / 2 + shake_x, H / 2 + shake_y)
        canvas.scale(zoom, zoom)
        canvas.translate(-W / 2, -H / 2)
        draw_background(canvas, bg, W, H, frame_idx=frame_idx, beat=beat)
        left_ch, right_ch = (speaker, listener) if beat.get("speaker_side", "left") == "left" else (listener, speaker)
        for side, cid, x_pos, fac in (("left", left_ch, 595, 1), ("right", right_ch, 1325, -1)):
            is_sp = (cid == speaker)
            c_stance = stance if is_sp else listener_stance
            draw_character(
                canvas, cid, x_pos, 645.0,
                scale=1.46 if is_sp else 1.38,
                facing=fac,
                expr=expr if is_sp else listener_expr,
                mouth=mouth if is_sp else "closed",
                pose=pose if is_sp else listener_pose,
                stance=c_stance,
                prop_hand=prop_hand if is_sp else listener_prop,
                blink=sp_blink if is_sp else li_blink,
                gaze_x=0.6 if side == "left" else -0.6,
                squash=squash if is_sp else (1.0, 1.0),
                talk_bob=talk_bob if is_sp else 0.0,
                sweat=sweat if is_sp else False,
                veins=veins if is_sp else False,
                frame_idx=frame_idx,
            )
        draw_foreground_props(canvas, bg, beat, W, H)
        canvas.restore()

    # Subtle broadcast vignette on all non-prop-card shots
    if shot != "insert_prop_gag":
        draw_cinematic_vignette(canvas, W, H)

    # Comic sound-effect word ONLY when explicitly marked `sfx_text` (zero cheesy top banner spam!)
    sfx_txt = str(beat.get("sfx_text") or "").strip()
    if sfx_txt and local_t < 0.85:
        pop_p = min(1.0, local_t / 0.12)
        psc = 0.70 + 0.35 * math.sin(pop_p * math.pi * 0.65)
        canvas.save()
        canvas.translate(960, 128); canvas.rotate(-3.0); canvas.scale(psc, psc)
        draw_outlined_text(canvas, sfx_txt.upper(), 0, 0, 68, rgba(254, 240, 138), INK, 10.0, align="center")
        canvas.restore()

    img = surface.makeImageSnapshot()
    arr = np.asarray(img.toarray(colorType=skia.kRGB_888x_ColorType), dtype=np.uint8)
    return arr[:, :, :3].copy()


def render_comic_thumbnail(
    out_path: Path,
    title_lines: list[str],
    hero_char: str = "bantu",
    villain_left: str = "mummy",
    villain_right: str = "bhaiya_ji",
    bg: str = "street_van",
) -> None:
    """Render a clean, non-overlapping 1280x720 high-CTR @Hardtoonz22 comic thumbnail."""
    W, H = 1280, 720
    surface = skia.Surface(W, H)
    canvas = surface.getCanvas()

    canvas.save()
    canvas.scale(W / 1920.0, H / 1080.0)
    draw_background(canvas, bg, 1920, 1080, beat={"flat_tire": True})
    canvas.restore()
    canvas.drawRect(skia.Rect.MakeXYWH(0, 0, W, H), fill_paint(rgba(14, 18, 38, 155)))

    spot = skia.Path()
    spot.moveTo(860, -40); spot.lineTo(1280, H); spot.lineTo(440, H); spot.close()
    canvas.drawPath(spot, fill_paint(rgba(250, 204, 21, 52)))

    # Position characters cleanly on RIGHT 58% (`x=680..1220`) so left stacked title NEVER overlaps faces!
    draw_character(canvas, villain_left, 735, 345, scale=1.08, facing=1, expr="angry", mouth="shout_tongue", pose="hips", veins=True)
    draw_character(canvas, villain_right, 1095, 345, scale=1.12, facing=-1, expr="angry", mouth="angry_teeth", pose="point", veins=True)
    draw_character(canvas, hero_char, 915, 575, scale=1.62, facing=1, expr="shock", mouth="shout_tongue", pose="panic", prop_hand="samosa", sweat=True, veins=True)

    colors = [rgba(254, 240, 138), rgba(248, 113, 113), WHITE, rgba(74, 222, 128)]
    y0 = 175
    for idx, line in enumerate(title_lines[:4]):
        canvas.save()
        canvas.translate(46, y0 + idx * 124)
        canvas.rotate(-3.0)
        draw_outlined_text(canvas, line.upper(), 0, 0, 96 if idx != 1 else 104, colors[idx % len(colors)], INK, 14.0, align="left")
        canvas.restore()

    out_path.parent.mkdir(parents=True, exist_ok=True)
    surface.makeImageSnapshot().save(str(out_path), skia.kJPEG)

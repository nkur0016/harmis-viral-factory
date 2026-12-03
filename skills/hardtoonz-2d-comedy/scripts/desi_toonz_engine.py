#!/usr/bin/env python3
"""Desi 2D Toonz Studio — Native Skia C++ 2D Multi-Character Puppet, Lip-Sync & Camera-FX Engine.

Renders crisp 24fps cel-shaded Indian 2D comedy animation (`1920x1080` 16:9 or `1080x1920` 9:16)
with:
  - 5 original expressive Indian cartoon characters (Bantu, Papa Ji, Mummy Ji, Chintu, Shukla Sir)
  - Oversized touching cartoon eyes, 6 expressions, organic blinking, pupil gaze tracking
  - 6 audio-RMS-driven mouth visemes (true frame-accurate lip-sync)
  - 6 pose-to-pose snap arm/hand gestures with 3-frame squash-and-stretch overshoot
  - 3 multi-layer cel-shaded Indian room backgrounds (living_room, classroom, round_table)
  - All 7 HardToonz-measured camera shots & frame FX:
      wide_room, two_shot, ots_reverse, punch_closeup (shake + speed-lines + flash),
      host_cutin (4th-wall roast over dimmed scene), split_diagonal (3-panel comic strip),
      insert_prop_gag (animated Indian bill / handwritten note / sunburst title card)
  - High-CTR 1280x720 comic thumbnail generator
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import numpy as np
import skia

INK = skia.Color(20, 20, 26)
WHITE = skia.Color(255, 255, 255)
BLACK = skia.Color(0, 0, 0)


def rgba(r: int, g: int, b: int, a: int = 255) -> int:
    return skia.Color(r, g, b, a)


def fill_paint(color: int) -> skia.Paint:
    return skia.Paint(Color=color, AntiAlias=True, Style=skia.Paint.kFill_Style)


def stroke_paint(color: int = INK, width: float = 4.5) -> skia.Paint:
    return skia.Paint(
        Color=color,
        AntiAlias=True,
        Style=skia.Paint.kStroke_Style,
        StrokeWidth=width,
        StrokeJoin=skia.Paint.kRound_Join,
        StrokeCap=skia.Paint.kRound_Cap,
    )


_TF_CACHE: dict[tuple[str, bool], skia.Typeface] = {}
_BG_CACHE: dict[tuple[str, int, int], skia.Image] = {}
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
            r"C:\Windows\Fonts\mangal.ttf",
            "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf",
        ]
    elif display:
        candidates = [
            r"C:\Windows\Fonts\impact.ttf" if bold else r"C:\Windows\Fonts\arialbd.ttf",
            r"C:\Windows\Fonts\arialbd.ttf",
            r"C:\Windows\Fonts\segoeuib.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ]
    else:
        candidates = [
            r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
            r"C:\Windows\Fonts\segoeuib.ttf",
            r"C:\Windows\Fonts\calibrib.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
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
    outline_w: float = 8.0,
    align: str = "left",
    devanagari: bool = False,
    display: bool = True,
) -> None:
    tf = get_typeface(bold=True, devanagari=devanagari, display=display)
    font = skia.Font(tf, size)
    w = font.measureText(text)
    dx = x - w / 2.0 if align == "center" else (x - w if align == "right" else x)
    # Drop shadow
    canvas.drawString(text, dx + 4, y + 5, font, fill_paint(rgba(0, 0, 0, 160)))
    # Thick outline
    canvas.drawString(text, dx, y, font, stroke_paint(outline_col, outline_w))
    # Crisp fill
    canvas.drawString(text, dx, y, font, fill_paint(fill_col))


# ---------------------------------------------------------------------------
# CHARACTER PALETTE & ANATOMY SPECS (100% ORIGINAL DESITOONZ CAST)
# ---------------------------------------------------------------------------
CHARACTERS: dict[str, dict[str, Any]] = {
    "bantu": {
        "display": "Bantu",
        "skin": rgba(235, 187, 144),
        "skin_sh": rgba(206, 150, 106),
        "hair": rgba(22, 24, 34),
        "shirt": rgba(37, 99, 235),       # Cobalt blue hoodie
        "shirt_sh": rgba(29, 78, 216),
        "accent": rgba(249, 115, 22),     # Bright orange stripe
        "body_w": 152,
        "head_rx": 86,
        "head_ry": 80,
        "style": "teen_spiky",
    },
    "papa": {
        "display": "Papa Ji",
        "skin": rgba(226, 173, 128),
        "skin_sh": rgba(194, 138, 95),
        "hair": rgba(34, 36, 44),
        "shirt": rgba(242, 230, 200),     # Cream kurta + maroon vest
        "shirt_sh": rgba(215, 198, 165),
        "accent": rgba(153, 27, 27),      # Maroon sweater-vest
        "body_w": 196,
        "head_rx": 92,
        "head_ry": 86,
        "style": "dad_mustache",
    },
    "mummy": {
        "display": "Mummy Ji",
        "skin": rgba(238, 192, 152),
        "skin_sh": rgba(210, 158, 116),
        "hair": rgba(24, 22, 28),
        "shirt": rgba(15, 118, 110),      # Emerald-teal saree
        "shirt_sh": rgba(13, 94, 88),
        "accent": rgba(245, 158, 11),     # Gold saree border
        "body_w": 160,
        "head_rx": 84,
        "head_ry": 80,
        "style": "mom_saree",
    },
    "chintu": {
        "display": "Chintu",
        "skin": rgba(230, 180, 136),
        "skin_sh": rgba(198, 144, 102),
        "hair": rgba(42, 30, 24),
        "shirt": rgba(234, 179, 8),       # Mustard varsity tee
        "shirt_sh": rgba(202, 138, 4),
        "accent": rgba(30, 41, 59),       # Dark slate sleeves
        "body_w": 146,
        "head_rx": 82,
        "head_ry": 78,
        "style": "friend_glasses",
    },
    "shukla_sir": {
        "display": "Shukla Sir",
        "skin": rgba(220, 168, 125),
        "skin_sh": rgba(188, 134, 92),
        "hair": rgba(70, 72, 82),
        "shirt": rgba(107, 112, 92),      # Olive safari shirt
        "shirt_sh": rgba(84, 89, 71),
        "accent": rgba(180, 83, 9),       # Pen + pocket trim
        "body_w": 176,
        "head_rx": 88,
        "head_ry": 86,
        "style": "teacher_bald",
    },
    "bhaiya_ji": {
        "display": "Van Bhaiya Ji",
        "skin": rgba(196, 138, 92),
        "skin_sh": rgba(164, 108, 66),
        "hair": rgba(26, 22, 20),
        "shirt": rgba(194, 168, 118),     # Khaki driver shirt
        "shirt_sh": rgba(162, 136, 88),
        "accent": rgba(220, 38, 38),      # Red gamcha / collar trim
        "body_w": 192,
        "head_rx": 94,
        "head_ry": 88,
        "style": "van_driver",
    },
}


# ---------------------------------------------------------------------------
# MULTI-LAYER INDIAN 2D BACKGROUNDS (1920x1080)
# ---------------------------------------------------------------------------
def draw_bg_living_room(canvas: skia.Canvas, W: int = 1920, H: int = 1080) -> None:
    # 1. Warm Indian mustard-cream wall
    canvas.drawRect(skia.Rect.MakeXYWH(0, 0, W, 720), fill_paint(rgba(244, 221, 156)))
    # Subtle wall upper molding & cel shadow strip
    canvas.drawRect(skia.Rect.MakeXYWH(0, 0, W, 38), fill_paint(rgba(226, 198, 128)))
    canvas.drawLine(0, 720, W, 720, stroke_paint(rgba(120, 90, 56), 4.0))

    # 2. Checkered pastel floor tiles
    canvas.drawRect(skia.Rect.MakeXYWH(0, 720, W, H - 720), fill_paint(rgba(244, 211, 172)))
    tile_w, tile_h = 160, 90
    for row in range(4):
        y = 720 + row * tile_h
        for col in range(13):
            x = col * tile_w - (row % 2) * 40
            if (row + col) % 2 == 0:
                canvas.drawRect(skia.Rect.MakeXYWH(x, y, tile_w, tile_h), fill_paint(rgba(232, 186, 140)))
            canvas.drawRect(skia.Rect.MakeXYWH(x, y, tile_w, tile_h), stroke_paint(rgba(182, 134, 92, 120), 2.0))

    # 3. Left sunlit window with teal curtains
    wx, wy, ww, wh = 120, 95, 420, 320
    canvas.drawRect(skia.Rect.MakeXYWH(wx, wy, ww, wh), fill_paint(rgba(186, 230, 253)))
    canvas.drawRect(skia.Rect.MakeXYWH(wx, wy + wh - 75, ww, 75), fill_paint(rgba(134, 239, 172)))
    # Window bars
    for gx in (wx + 140, wx + 280):
        canvas.drawLine(gx, wy, gx, wy + wh, stroke_paint(rgba(96, 66, 44), 6.0))
    canvas.drawLine(wx, wy + wh // 2, wx + ww, wy + wh // 2, stroke_paint(rgba(96, 66, 44), 6.0))
    canvas.drawRect(skia.Rect.MakeXYWH(wx, wy, ww, wh), stroke_paint(rgba(78, 52, 34), 8.0))
    # Teal curtains left & right
    for cx0, cw in ((wx - 34, 96), (wx + ww - 62, 96)):
        canvas.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(cx0, wy - 18, cw, wh + 80), 14, 14), fill_paint(rgba(54, 181, 172)))
        canvas.drawLine(cx0 + cw * 0.35, wy - 10, cx0 + cw * 0.35, wy + wh + 56, stroke_paint(rgba(30, 128, 122), 3.0))
        canvas.drawLine(cx0 + cw * 0.68, wy - 10, cx0 + cw * 0.68, wy + wh + 56, stroke_paint(rgba(30, 128, 122), 3.0))
        canvas.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(cx0, wy - 18, cw, wh + 80), 14, 14), stroke_paint(INK, 3.5))
    canvas.drawRect(skia.Rect.MakeXYWH(wx - 50, wy - 28, ww + 100, 14), fill_paint(rgba(120, 74, 42)))
    canvas.drawRect(skia.Rect.MakeXYWH(wx - 50, wy - 28, ww + 100, 14), stroke_paint(INK, 3.0))

    # 4. Iconic Indian Wall Calendar ("MAY 2026") + Electric Switchboard + Framed Photo
    cal_x, cal_y = 1480, 110
    canvas.drawRect(skia.Rect.MakeXYWH(cal_x, cal_y, 170, 230), fill_paint(WHITE))
    canvas.drawRect(skia.Rect.MakeXYWH(cal_x, cal_y, 170, 52), fill_paint(rgba(220, 38, 38)))
    tf_cal = get_typeface(bold=True, display=False)
    canvas.drawString("MAY 2026", cal_x + 20, cal_y + 36, skia.Font(tf_cal, 27), fill_paint(rgba(254, 240, 138)))
    for r in range(5):
        for c in range(7):
            dot_col = rgba(220, 38, 38) if c == 0 else rgba(55, 65, 81)
            canvas.drawCircle(cal_x + 18 + c * 22, cal_y + 76 + r * 30, 4.5, fill_paint(dot_col))
    canvas.drawRect(skia.Rect.MakeXYWH(cal_x, cal_y, 170, 230), stroke_paint(INK, 3.5))

    # Switchboard
    sb_x, sb_y = 1710, 360
    canvas.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(sb_x, sb_y, 130, 86), 8, 8), fill_paint(rgba(248, 250, 252)))
    canvas.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(sb_x, sb_y, 130, 86), 8, 8), stroke_paint(INK, 3.0))
    for i in range(4):
        canvas.drawRect(skia.Rect.MakeXYWH(sb_x + 16 + i * 26, sb_y + 22, 16, 40), fill_paint(rgba(203, 213, 225)))
        canvas.drawRect(skia.Rect.MakeXYWH(sb_x + 16 + i * 26, sb_y + 22, 16, 40), stroke_paint(INK, 2.0))

    # Wall clock center-right
    canvas.drawCircle(1160, 175, 62, fill_paint(WHITE))
    canvas.drawCircle(1160, 175, 62, stroke_paint(rgba(120, 53, 15), 8.0))
    canvas.drawCircle(1160, 175, 66, stroke_paint(INK, 3.0))
    canvas.drawLine(1160, 175, 1160, 135, stroke_paint(INK, 4.5))
    canvas.drawLine(1160, 175, 1192, 185, stroke_paint(rgba(220, 38, 38), 3.5))

    # 5. Maroon Desi Rug
    rug = skia.Path()
    rug.moveTo(220, 800); rug.lineTo(1700, 800); rug.lineTo(1820, 1050); rug.lineTo(100, 1050); rug.close()
    canvas.drawPath(rug, fill_paint(rgba(164, 52, 74)))
    canvas.drawPath(rug, stroke_paint(INK, 3.5))
    rug_in = skia.Path()
    rug_in.moveTo(280, 825); rug_in.lineTo(1640, 825); rug_in.lineTo(1740, 1020); rug_in.lineTo(180, 1020); rug_in.close()
    canvas.drawPath(rug_in, stroke_paint(rgba(245, 185, 110), 4.0))

    # 6. Classic Indian Striped Wooden Sofa (center back)
    sx, sy, sw, sh = 260, 445, 1380, 345
    # Backrest cushions
    canvas.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(sx + 40, sy, sw - 80, 235), 26, 26), fill_paint(rgba(246, 232, 200)))
    # Vertical terracotta stripes on sofa cover
    for stx in range(sx + 90, sx + sw - 90, 180):
        canvas.drawRect(skia.Rect.MakeXYWH(stx, sy + 6, 46, 224), fill_paint(rgba(217, 119, 87, 170)))
    canvas.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(sx + 40, sy, sw - 80, 235), 26, 26), stroke_paint(INK, 4.5))
    # Seat cushion
    canvas.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(sx + 25, sy + 205, sw - 50, 105), 20, 20), fill_paint(rgba(232, 212, 174)))
    canvas.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(sx + 25, sy + 205, sw - 50, 105), 20, 20), stroke_paint(INK, 4.5))
    # Wooden sofa base + armrests
    canvas.drawRect(skia.Rect.MakeXYWH(sx + 30, sy + 295, sw - 60, 48), fill_paint(rgba(124, 68, 36)))
    canvas.drawRect(skia.Rect.MakeXYWH(sx + 30, sy + 295, sw - 60, 48), stroke_paint(INK, 4.0))
    for ax in (sx, sx + sw - 68):
        canvas.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(ax, sy + 115, 68, 228), 16, 16), fill_paint(rgba(138, 76, 40)))
        canvas.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(ax, sy + 115, 68, 228), 16, 16), stroke_paint(INK, 4.5))


def draw_bg_classroom(canvas: skia.Canvas, W: int = 1920, H: int = 1080) -> None:
    canvas.drawRect(skia.Rect.MakeXYWH(0, 0, W, 740), fill_paint(rgba(162, 188, 160)))
    canvas.drawRect(skia.Rect.MakeXYWH(0, 740, W, H - 740), fill_paint(rgba(216, 236, 228)))
    for i in range(0, W, 160):
        canvas.drawLine(i, 740, i - 120, H, stroke_paint(rgba(148, 178, 168), 2.5))
    # Green Chalkboard
    bx, by, bw, bh = 310, 110, 1300, 420
    canvas.drawRect(skia.Rect.MakeXYWH(bx - 18, by - 18, bw + 36, bh + 36), fill_paint(rgba(132, 82, 44)))
    canvas.drawRect(skia.Rect.MakeXYWH(bx - 18, by - 18, bw + 36, bh + 36), stroke_paint(INK, 4.5))
    canvas.drawRect(skia.Rect.MakeXYWH(bx, by, bw, bh), fill_paint(rgba(34, 94, 66)))
    canvas.drawRect(skia.Rect.MakeXYWH(bx, by, bw, bh), stroke_paint(INK, 3.5))
    tf = get_typeface(bold=True)
    canvas.drawString("DESI HIGH SCHOOL  |  CLASS 10-B", bx + 60, by + 76, skia.Font(tf, 42), fill_paint(rgba(241, 245, 249, 215)))
    canvas.drawString("1) FEES = Rs. 5000     2) MARKS = ???", bx + 60, by + 160, skia.Font(tf, 34), fill_paint(rgba(254, 240, 138, 200)))
    canvas.drawString("3) PARENTS MEETING TOMORROW!", bx + 60, by + 230, skia.Font(tf, 34), fill_paint(rgba(252, 165, 165, 210)))


def draw_bg_round_table(canvas: skia.Canvas, W: int = 1920, H: int = 1080) -> None:
    # Warm moody desi podcast studio
    canvas.drawRect(skia.Rect.MakeXYWH(0, 0, W, H), fill_paint(rgba(44, 38, 66)))
    # Wood slat backdrop panels
    for x in range(80, W - 80, 110):
        canvas.drawRect(skia.Rect.MakeXYWH(x, 60, 68, 680), fill_paint(rgba(58, 48, 84)))
    # Hanging warm bulbs
    for bx in (320, 960, 1600):
        canvas.drawLine(bx, 0, bx, 120, stroke_paint(INK, 5.0))
        canvas.drawCircle(bx, 135, 78, fill_paint(rgba(250, 204, 21, 32)))
        canvas.drawCircle(bx, 135, 22, fill_paint(rgba(254, 240, 138)))
        canvas.drawCircle(bx, 135, 22, stroke_paint(INK, 3.5))
    # Neon studio sign
    canvas.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(640, 74, 640, 92), 20, 20), fill_paint(rgba(24, 20, 42)))
    canvas.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(640, 74, 640, 92), 20, 20), stroke_paint(rgba(250, 204, 21), 5.0))
    draw_outlined_text(canvas, "MIDDLE CLASS ROUND TABLE", 960, 136, 44, rgba(254, 240, 138), INK, 6.0, align="center")
    # Big wooden round table foreground
    canvas.drawOval(skia.Rect.MakeXYWH(-140, 730, W + 280, 540), fill_paint(rgba(148, 86, 44)))
    canvas.drawOval(skia.Rect.MakeXYWH(-140, 730, W + 280, 540), stroke_paint(INK, 6.0))


def draw_bg_stormy_school(canvas: skia.Canvas, W: int = 1920, H: int = 1080, frame_idx: int = 0) -> None:
    """Dark thriller fake-out stormy school gate + rain + muddy puddle & frog (@Hardtoonz22 39M-view hook DNA)."""
    canvas.drawRect(skia.Rect.MakeXYWH(0, 0, W, H), fill_paint(rgba(34, 42, 48)))
    # Storm clouds
    for cx_c, cy_c, rx_c in ((260, 130, 240), (680, 95, 310), (1180, 115, 290), (1640, 130, 260)):
        canvas.drawOval(skia.Rect.MakeXYWH(cx_c - rx_c, cy_c - 85, rx_c * 2, 170), fill_paint(rgba(24, 30, 36)))
    # Imposing school building silhouette with eerie lit windows
    canvas.drawRect(skia.Rect.MakeXYWH(240, 210, 1440, 520), fill_paint(rgba(68, 56, 58)))
    canvas.drawRect(skia.Rect.MakeXYWH(240, 210, 1440, 520), stroke_paint(INK, 4.5))
    canvas.drawRect(skia.Rect.MakeXYWH(720, 150, 480, 580), fill_paint(rgba(82, 66, 68)))
    canvas.drawRect(skia.Rect.MakeXYWH(720, 150, 480, 580), stroke_paint(INK, 4.5))
    for wy in (250, 390, 530):
        for wx in (310, 460, 590, 1250, 1380, 1510):
            lit = rgba(190, 225, 235, 130) if (wx + wy) % 3 == 0 else rgba(38, 46, 52)
            canvas.drawRect(skia.Rect.MakeXYWH(wx, wy, 78, 86), fill_paint(lit))
            canvas.drawRect(skia.Rect.MakeXYWH(wx, wy, 78, 86), stroke_paint(INK, 3.0))
    # School arch sign + iron gate bars
    canvas.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(760, 185, 400, 64), 10, 10), fill_paint(rgba(28, 32, 38)))
    draw_outlined_text(canvas, "ST. TENSION HIGH SCHOOL", 960, 230, 30, rgba(226, 232, 240), INK, 4.0, align="center")
    # Wet ground + muddy puddle + little green frog
    canvas.drawRect(skia.Rect.MakeXYWH(0, 730, W, H - 730), fill_paint(rgba(42, 48, 44)))
    canvas.drawOval(skia.Rect.MakeXYWH(520, 835, 860, 145), fill_paint(rgba(88, 98, 58)))
    canvas.drawOval(skia.Rect.MakeXYWH(520, 835, 860, 145), stroke_paint(INK, 3.0))
    # Cute deadpan frog sitting by puddle
    canvas.drawOval(skia.Rect.MakeXYWH(450, 865, 76, 52), fill_paint(rgba(74, 142, 68)))
    canvas.drawOval(skia.Rect.MakeXYWH(450, 865, 76, 52), stroke_paint(INK, 3.5))
    canvas.drawCircle(468, 864, 10, fill_paint(WHITE)); canvas.drawCircle(468, 864, 4, fill_paint(INK))
    canvas.drawCircle(494, 864, 10, fill_paint(WHITE)); canvas.drawCircle(494, 864, 4, fill_paint(INK))
    # Animated diagonal rain streaks
    for i in range(44):
        rx = ((i * 97 + frame_idx * 31) % (W + 200)) - 100
        ry = ((i * 137 + frame_idx * 58) % H)
        canvas.drawLine(rx, ry, rx - 22, ry + 58, stroke_paint(rgba(186, 230, 253, 120), 2.5))


def draw_bg_bedroom_morning(canvas: skia.Canvas, W: int = 1920, H: int = 1080, frame_idx: int = 0) -> None:
    """Indian middle-class morning bedroom with striped dari mattress + rotating ceiling fan shadow (@Hardtoonz22 38M DNA)."""
    canvas.drawRect(skia.Rect.MakeXYWH(0, 0, W, 640), fill_paint(rgba(218, 224, 162)))
    canvas.drawRect(skia.Rect.MakeXYWH(0, 640, W, H - 640), fill_paint(rgba(196, 148, 96)))
    canvas.drawLine(0, 640, W, 640, stroke_paint(INK, 4.0))
    # Wooden almirah & door in back
    canvas.drawRect(skia.Rect.MakeXYWH(640, 110, 560, 530), fill_paint(rgba(146, 92, 54)))
    canvas.drawRect(skia.Rect.MakeXYWH(640, 110, 560, 530), stroke_paint(INK, 4.5))
    canvas.drawLine(920, 110, 920, 640, stroke_paint(INK, 4.0))
    # Striped desi floor dari / mattress
    dari = skia.Path()
    dari.moveTo(260, 690); dari.lineTo(1660, 690); dari.lineTo(1820, 1060); dari.lineTo(100, 1060); dari.close()
    canvas.drawPath(dari, fill_paint(rgba(226, 238, 224)))
    canvas.save(); canvas.clipPath(dari)
    for sx in range(140, 1800, 92):
        col_s = rgba(94, 156, 132) if (sx // 92) % 2 == 0 else rgba(212, 184, 122)
        canvas.drawRect(skia.Rect.MakeXYWH(sx, 680, 46, 400), fill_paint(col_s))
    canvas.restore()
    canvas.drawPath(dari, stroke_paint(INK, 4.5))
    # Rotating overhead ceiling fan shadow sweeping across room!
    fan_cx, fan_cy = 960.0, 180.0
    for b in range(3):
        ang = math.radians(frame_idx * 14.0 + b * 120.0)
        p = skia.Path()
        p.moveTo(fan_cx, fan_cy)
        p.lineTo(fan_cx + math.cos(ang - 0.14) * 950, fan_cy + math.sin(ang - 0.14) * 620)
        p.lineTo(fan_cx + math.cos(ang + 0.14) * 950, fan_cy + math.sin(ang + 0.14) * 620)
        p.close()
        canvas.drawPath(p, fill_paint(rgba(20, 24, 30, 38)))


def draw_bg_school_van(canvas: skia.Canvas, W: int = 1920, H: int = 1080, frame_idx: int = 0) -> None:
    """Bouncing yellow Indian 'MAGIC' school van on morning street (@Hardtoonz22 39M iconic van scene)."""
    # Bright morning sky + scrolling road
    canvas.drawRect(skia.Rect.MakeXYWH(0, 0, W, 680), fill_paint(rgba(147, 218, 252)))
    for cx_c in (320, 1040, 1620):
        sx_c = ((cx_c - frame_idx * 4) % (W + 300)) - 150
        canvas.drawOval(skia.Rect.MakeXYWH(sx_c, 95, 280, 85), fill_paint(rgba(255, 255, 255, 220)))
    # Houses & trees scrolling past
    canvas.drawRect(skia.Rect.MakeXYWH(0, 430, W, 250), fill_paint(rgba(238, 196, 154)))
    canvas.drawRect(skia.Rect.MakeXYWH(0, 680, W, H - 680), fill_paint(rgba(82, 86, 94)))
    canvas.drawLine(0, 680, W, 680, stroke_paint(INK, 4.5))
    for rx in range(0, W + 240, 240):
        dx = ((rx - frame_idx * 26) % (W + 240)) - 120
        canvas.drawRect(skia.Rect.MakeXYWH(dx, 860, 130, 18), fill_paint(rgba(250, 204, 21)))
    # Bouncing Yellow 'MAGIC' School Van center-right
    bounce = math.sin(frame_idx * 0.9) * 7.0
    vx, vy = 560.0, 340.0 + bounce
    van_r = skia.Rect.MakeXYWH(vx, vy, 860, 410)
    canvas.drawRRect(skia.RRect.MakeRectXY(van_r, 38, 38), fill_paint(rgba(245, 190, 28)))
    canvas.drawRRect(skia.RRect.MakeRectXY(van_r, 38, 38), stroke_paint(INK, 6.0))
    # Van windows packed with cartoon student silhouettes
    for wx in (vx + 70, vx + 330, vx + 590):
        wr = skia.Rect.MakeXYWH(wx, vy + 52, 210, 150)
        canvas.drawRRect(skia.RRect.MakeRectXY(wr, 16, 16), fill_paint(rgba(186, 230, 253)))
        canvas.drawCircle(wx + 68, vy + 140, 38, fill_paint(rgba(230, 180, 136)))
        canvas.drawCircle(wx + 68, vy + 140, 38, stroke_paint(INK, 3.5))
        canvas.drawCircle(wx + 142, vy + 145, 36, fill_paint(rgba(222, 168, 124)))
        canvas.drawCircle(wx + 142, vy + 145, 36, stroke_paint(INK, 3.5))
        canvas.drawRRect(skia.RRect.MakeRectXY(wr, 16, 16), stroke_paint(INK, 5.0))
    draw_outlined_text(canvas, "MAGIC SCHOOL VAN", vx + 430, vy + 285, 52, WHITE, INK, 8.0, align="center")
    # Wheels (front wheel slightly squashed/wobbling for puncture gag!)
    for wx_w, is_flat in ((vx + 175, True), (vx + 685, False)):
        if is_flat:
            canvas.drawOval(skia.Rect.MakeXYWH(wx_w - 74, vy + 355 - bounce * 0.5, 148, 96), fill_paint(rgba(30, 32, 38)))
            canvas.drawOval(skia.Rect.MakeXYWH(wx_w - 74, vy + 355 - bounce * 0.5, 148, 96), stroke_paint(INK, 5.5))
        else:
            canvas.drawCircle(wx_w, vy + 398, 66, fill_paint(rgba(30, 32, 38)))
            canvas.drawCircle(wx_w, vy + 398, 66, stroke_paint(INK, 5.5))
        canvas.drawCircle(wx_w, vy + 398, 26, fill_paint(rgba(203, 213, 225)))


def draw_background(canvas: skia.Canvas, bg_name: str, W: int = 1920, H: int = 1080, frame_idx: int = 0) -> None:
    if bg_name == "stormy_school":
        draw_bg_stormy_school(canvas, W, H, frame_idx)
        return
    if bg_name == "bedroom_morning":
        draw_bg_bedroom_morning(canvas, W, H, frame_idx)
        return
    if bg_name == "school_van":
        draw_bg_school_van(canvas, W, H, frame_idx)
        return

    key = (bg_name, W, H)
    img = _BG_CACHE.get(key)
    if img is None:
        surf = skia.Surface(W, H)
        bc = surf.getCanvas()
        if bg_name == "classroom":
            draw_bg_classroom(bc, W, H)
        elif bg_name == "round_table":
            draw_bg_round_table(bc, W, H)
        else:
            draw_bg_living_room(bc, W, H)
        img = surf.makeImageSnapshot()
        _BG_CACHE[key] = img
    canvas.drawImage(img, 0, 0)


# ---------------------------------------------------------------------------
# 2D VECTOR CHARACTER PUPPET RIG (CRISP INK + CEL SHADING + LIP-SYNC + POSES)
# ---------------------------------------------------------------------------
def _draw_hand(canvas: skia.Canvas, hx: float, hy: float, skin: int, mode: str = "open", flip: float = 1.0) -> None:
    canvas.save()
    canvas.translate(hx, hy)
    canvas.scale(flip, 1.0)
    if mode == "point":
        # Pointing hand with outstretched index finger
        canvas.drawOval(skia.Rect.MakeXYWH(-20, -18, 42, 38), fill_paint(skin))
        canvas.drawOval(skia.Rect.MakeXYWH(-20, -18, 42, 38), stroke_paint(INK, 4.0))
        canvas.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(10, -14, 42, 15), 7, 7), fill_paint(skin))
        canvas.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(10, -14, 42, 15), 7, 7), stroke_paint(INK, 3.8))
    elif mode == "fist":
        canvas.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-22, -20, 44, 40), 14, 14), fill_paint(skin))
        canvas.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-22, -20, 44, 40), 14, 14), stroke_paint(INK, 4.0))
        for fy in (-6, 6):
            canvas.drawLine(-10, fy, 12, fy, stroke_paint(INK, 2.8))
    else:
        # Expressive open palm with 4 cartoon fingers
        for ang, fl in ((-32, 30), (-10, 34), (12, 32), (34, 26)):
            rad = math.radians(ang)
            fx, fy = math.cos(rad) * fl, math.sin(rad) * fl - 6
            canvas.drawLine(0, 0, fx, fy, stroke_paint(INK, 15.0))
            canvas.drawLine(0, 0, fx, fy, stroke_paint(skin, 8.0))
        canvas.drawCircle(0, 0, 20, fill_paint(skin))
        canvas.drawCircle(0, 0, 20, stroke_paint(INK, 4.0))
    canvas.restore()


def _draw_arm(
    canvas: skia.Canvas,
    sx: float,
    sy: float,
    ex: float,
    ey: float,
    hx: float,
    hy: float,
    sleeve_col: int,
    skin_col: int,
    hand_mode: str = "open",
    flip: float = 1.0,
) -> None:
    # Thick upper sleeve + lower forearm with crisp ink outline
    p = skia.Path()
    p.moveTo(sx, sy); p.quadTo(ex, ey, hx, hy)
    canvas.drawPath(p, stroke_paint(INK, 34.0))
    canvas.drawPath(p, stroke_paint(skin_col, 25.0))
    # Sleeve half
    ps = skia.Path()
    ps.moveTo(sx, sy); ps.lineTo((sx + ex) * 0.55, (sy + ey) * 0.55)
    canvas.drawPath(ps, stroke_paint(INK, 40.0))
    canvas.drawPath(ps, stroke_paint(sleeve_col, 31.0))
    _draw_hand(canvas, hx, hy, skin_col, mode=hand_mode, flip=flip)


def draw_character(
    canvas: skia.Canvas,
    char_id: str,
    cx: float,
    cy: float,
    scale: float = 1.0,
    facing: int = 1,            # 1 = faces right, -1 = faces left
    expr: str = "normal",       # normal, deadpan, angry, shock, happy, smug
    mouth: str = "closed",      # closed, smirk, mid_a, wide_o, angry_teeth, shout_tongue
    pose: str = "idle",         # idle, point, shrug, rant, think, panic
    blink: bool = False,
    gaze_x: float = 0.0,        # -1..1 pupil glance direction
    squash: tuple[float, float] = (1.0, 1.0),
    talk_bob: float = 0.0,
    sweat: bool = False,
    veins: bool = False,
) -> None:
    spec = CHARACTERS.get(char_id, CHARACTERS["bantu"])
    skin, skin_sh = spec["skin"], spec["skin_sh"]
    hair = spec["hair"]
    shirt, shirt_sh, accent = spec["shirt"], spec["shirt_sh"], spec["accent"]
    bw = spec["body_w"]
    hrx, hry = spec["head_rx"], spec["head_ry"]
    style = spec["style"]

    canvas.save()
    canvas.translate(cx, cy)
    canvas.scale(scale * squash[0], scale * squash[1])

    # ---- 1. TORSO & OUTFIT (anchored around y=0..220) ----
    torso_rect = skia.Rect.MakeXYWH(-bw / 2, 10, bw, 220)
    canvas.drawRRect(skia.RRect.MakeRectXY(torso_rect, 46, 46), fill_paint(shirt))
    # Right-side cel shadow band
    sh_rect = skia.Rect.MakeXYWH(bw * 0.14, 14, bw * 0.36, 212)
    canvas.save()
    canvas.clipRRect(skia.RRect.MakeRectXY(torso_rect, 46, 46))
    canvas.drawRect(sh_rect, fill_paint(shirt_sh))

    # Outfit details (distinct per character!)
    if style == "teen_spiky":
        # Orange hoodie stripe + hood collar + drawstrings
        canvas.drawRect(skia.Rect.MakeXYWH(-bw / 2, 86, bw, 38), fill_paint(accent))
        canvas.drawLine(-bw / 2, 86, bw / 2, 86, stroke_paint(INK, 3.5))
        canvas.drawLine(-bw / 2, 124, bw / 2, 124, stroke_paint(INK, 3.5))
        canvas.drawLine(-20, 26, -20, 72, stroke_paint(WHITE, 4.0))
        canvas.drawLine(20, 26, 20, 72, stroke_paint(WHITE, 4.0))
    elif style == "dad_mustache":
        # Maroon Indian sweater-vest over cream kurta
        vest = skia.Path()
        vest.moveTo(-bw * 0.44, 16); vest.lineTo(-28, 16); vest.lineTo(0, 74); vest.lineTo(28, 16); vest.lineTo(bw * 0.44, 16)
        vest.lineTo(bw * 0.48, 230); vest.lineTo(-bw * 0.48, 230); vest.close()
        canvas.drawPath(vest, fill_paint(accent))
        canvas.drawPath(vest, stroke_paint(INK, 3.8))
    elif style == "mom_saree":
        # Diagonal saree pallu with gold border
        pallu = skia.Path()
        pallu.moveTo(-bw * 0.55, 16); pallu.lineTo(-bw * 0.08, 16); pallu.lineTo(bw * 0.55, 225); pallu.lineTo(bw * 0.05, 225); pallu.close()
        canvas.drawPath(pallu, fill_paint(rgba(17, 94, 89)))
        canvas.drawLine(-bw * 0.08, 16, bw * 0.55, 225, stroke_paint(accent, 11.0))
        canvas.drawPath(pallu, stroke_paint(INK, 3.5))
    elif style == "friend_glasses":
        # Varsity letter badge on yellow tee
        canvas.drawCircle(-26, 86, 24, fill_paint(accent))
        canvas.drawCircle(-26, 86, 24, stroke_paint(INK, 3.0))
    elif style == "teacher_bald":
        # Safari shirt placket + chest pocket with pen
        canvas.drawLine(0, 20, 0, 220, stroke_paint(INK, 3.0))
        canvas.drawRect(skia.Rect.MakeXYWH(22, 66, 40, 44), fill_paint(shirt_sh))
        canvas.drawRect(skia.Rect.MakeXYWH(22, 66, 40, 44), stroke_paint(INK, 3.0))
        canvas.drawLine(34, 52, 34, 70, stroke_paint(rgba(220, 38, 38), 5.0))
    canvas.restore()
    canvas.drawRRect(skia.RRect.MakeRectXY(torso_rect, 46, 46), stroke_paint(INK, 4.8))

    # ---- 2. ARMS / SNAP POSES ----
    sl_col = accent if style == "friend_glasses" else shirt
    lsx, lsy = -bw * 0.44, 58
    rsx, rsy = bw * 0.44, 58
    if pose == "idle":
        _draw_arm(canvas, lsx, lsy, lsx - 28, 130, lsx - 8, 185, sl_col, skin, "open", -1)
        _draw_arm(canvas, rsx, rsy, rsx + 28, 130, rsx + 8, 185, sl_col, skin, "open", 1)
    elif pose == "point":
        if facing >= 0:
            _draw_arm(canvas, lsx, lsy, lsx - 32, 132, lsx - 10, 182, sl_col, skin, "fist", -1)
            _draw_arm(canvas, rsx, rsy, rsx + 70, 48, rsx + 148, 22, sl_col, skin, "point", 1)
        else:
            _draw_arm(canvas, lsx, lsy, lsx - 70, 48, lsx - 148, 22, sl_col, skin, "point", -1)
            _draw_arm(canvas, rsx, rsy, rsx + 32, 132, rsx + 10, 182, sl_col, skin, "fist", 1)
    elif pose == "shrug":
        _draw_arm(canvas, lsx, lsy, lsx - 68, 92, lsx - 122, 32, sl_col, skin, "open", -1)
        _draw_arm(canvas, rsx, rsy, rsx + 68, 92, rsx + 122, 32, sl_col, skin, "open", 1)
    elif pose == "rant":
        _draw_arm(canvas, lsx, lsy, lsx - 65, -4, lsx - 102, -74, sl_col, skin, "fist", -1)
        _draw_arm(canvas, rsx, rsy, rsx + 65, -4, rsx + 102, -74, sl_col, skin, "open", 1)
    elif pose == "think":
        _draw_arm(canvas, lsx, lsy, lsx - 32, 132, lsx - 12, 182, sl_col, skin, "open", -1)
        _draw_arm(canvas, rsx, rsy, rsx + 48, 98, 24, 24, sl_col, skin, "fist", -1)
    elif pose == "panic":
        _draw_arm(canvas, lsx, lsy, lsx - 82, 8, -hrx - 24, -46, sl_col, skin, "open", -1)
        _draw_arm(canvas, rsx, rsy, rsx + 82, 8, hrx + 24, -46, sl_col, skin, "open", 1)

    # ---- 3. NECK + HEAD (with expressive talk bob!) ----
    canvas.save()
    canvas.translate(0, -74 + talk_bob)
    if expr in ("angry", "rant"):
        canvas.rotate(facing * 2.5)
    elif expr == "smug":
        canvas.rotate(-facing * 3.0)

    # Neck
    canvas.drawRect(skia.Rect.MakeXYWH(-22, 52, 44, 42), fill_paint(skin_sh))
    canvas.drawRect(skia.Rect.MakeXYWH(-22, 52, 44, 42), stroke_paint(INK, 4.0))

    # Back hair bun for Mummy Ji
    if style == "mom_saree":
        canvas.drawCircle(-facing * (hrx * 0.78), -26, 36, fill_paint(hair))
        canvas.drawCircle(-facing * (hrx * 0.78), -26, 36, stroke_paint(INK, 4.5))
        canvas.drawLine(-facing * (hrx * 0.95), -46, -facing * (hrx * 0.62), -10, stroke_paint(accent, 5.0))

    # Ears
    for ex in (-hrx + 2, hrx - 2):
        canvas.drawOval(skia.Rect.MakeXYWH(ex - 15, -16, 30, 38), fill_paint(skin))
        canvas.drawOval(skia.Rect.MakeXYWH(ex - 15, -16, 30, 38), stroke_paint(INK, 4.2))
        if style == "mom_saree":
            # Tiny gold jhumka earring
            canvas.drawCircle(ex, 22, 9, fill_paint(accent))
            canvas.drawCircle(ex, 22, 9, stroke_paint(INK, 2.5))

    # Head base oval with cel shadow
    head_rect = skia.Rect.MakeXYWH(-hrx, -hry, hrx * 2, hry * 2)
    canvas.drawOval(head_rect, fill_paint(skin))
    canvas.save()
    head_clip = skia.Path(); head_clip.addOval(head_rect)
    canvas.clipPath(head_clip)
    canvas.drawOval(skia.Rect.MakeXYWH(hrx * 0.35, -hry, hrx * 1.1, hry * 2.2), fill_paint(skin_sh))
    # Chin/cheek stubble for Papa Ji & Legendary Van Bhaiya Ji
    if style in ("dad_mustache", "van_driver"):
        step_d = 10 if style == "van_driver" else 12
        for sx_d in range(-56, 58, step_d):
            for sy_d in (28, 42, 54, 66) if style == "van_driver" else (42, 54, 64):
                canvas.drawCircle(sx_d, sy_d, 2.3 if style == "van_driver" else 1.8, fill_paint(rgba(52, 38, 30, 195)))
    canvas.restore()
    canvas.drawOval(head_rect, stroke_paint(INK, 4.8))

    # ---- 4. SIGNATURE HAIR STYLES ----
    if style == "teen_spiky":
        hp = skia.Path()
        hp.moveTo(-hrx - 6, -18)
        hp.quadTo(-hrx - 14, -hry - 24, -20, -hry - 28)
        hp.lineTo(14, -hry - 42); hp.lineTo(34, -hry - 18)
        hp.lineTo(74, -hry - 30); hp.quadTo(hrx + 18, -hry + 10, hrx + 4, -14)
        hp.quadTo(hrx * 0.55, -62, 10, -58)
        hp.quadTo(-26, -70, -hrx - 6, -18)
        hp.close()
        canvas.drawPath(hp, fill_paint(hair))
        canvas.drawPath(hp, stroke_paint(INK, 4.5))
    elif style == "dad_mustache":
        # Thick wavy side hair + small forehead tuft
        hp = skia.Path()
        hp.moveTo(-hrx - 10, 4)
        hp.quadTo(-hrx - 18, -hry - 18, 0, -hry - 14)
        hp.quadTo(hrx + 18, -hry - 18, hrx + 10, 4)
        hp.quadTo(hrx * 0.72, -48, 0, -48)
        hp.quadTo(-hrx * 0.72, -48, -hrx - 10, 4)
        hp.close()
        canvas.drawPath(hp, fill_paint(hair))
        canvas.drawPath(hp, stroke_paint(INK, 4.5))
    elif style == "mom_saree":
        hp = skia.Path()
        hp.moveTo(-hrx - 4, 2)
        hp.quadTo(-hrx - 6, -hry - 16, 0, -hry - 14)
        hp.quadTo(hrx + 6, -hry - 16, hrx + 4, 2)
        hp.quadTo(hrx * 0.65, -46, 0, -52)
        hp.quadTo(-hrx * 0.65, -46, -hrx - 4, 2)
        hp.close()
        canvas.drawPath(hp, fill_paint(hair))
        canvas.drawPath(hp, stroke_paint(INK, 4.5))
        # Red bindi
        canvas.drawCircle(0, -40, 7.5, fill_paint(rgba(220, 38, 38)))
        canvas.drawCircle(0, -40, 7.5, stroke_paint(INK, 2.0))
    elif style == "friend_glasses":
        # Curly bouncy mop hair
        for hx_c, hy_c, hr_c in ((-56, -54, 34), (-22, -74, 38), (22, -74, 38), (56, -54, 34), (0, -82, 32)):
            canvas.drawCircle(hx_c, hy_c, hr_c, fill_paint(hair))
            canvas.drawCircle(hx_c, hy_c, hr_c, stroke_paint(INK, 4.2))
    elif style == "teacher_bald":
        # Bald shine + side hair tufts
        canvas.drawOval(skia.Rect.MakeXYWH(-28, -hry + 12, 36, 16), fill_paint(rgba(255, 255, 255, 110)))
        for sx_h in (-hrx - 2, hrx + 2):
            canvas.drawCircle(sx_h, -24, 20, fill_paint(hair))
            canvas.drawCircle(sx_h, -24, 20, stroke_paint(INK, 4.0))

    # ---- 5. SIGNATURE GIANT TOUCHING WHITE CARTOON EYES ----
    eye_y = -12
    erx, ery = 30.0, 29.0
    if expr == "shock":
        erx, ery = 36.0, 35.0
    lex, rex = -27.0 + facing * 5.0, 27.0 + facing * 5.0

    # Subtle under-eye comedic bags for deadpan/stress (hug lower eyelid tightly!)
    if expr in ("deadpan", "angry", "shock"):
        for ex in (lex, rex):
            canvas.drawArc(
                skia.Rect.MakeXYWH(ex - erx * 0.62, eye_y + ery * 0.55, erx * 1.24, 14),
                20,
                140,
                False,
                stroke_paint(rgba(124, 78, 128, 145), 3.4),
            )

    if blink:
        for ex in (lex, rex):
            canvas.drawOval(skia.Rect.MakeXYWH(ex - erx, eye_y - ery, erx * 2, ery * 2), fill_paint(skin))
            canvas.drawLine(ex - erx + 4, eye_y + 2, ex + erx - 4, eye_y + 2, stroke_paint(INK, 5.0))
    elif expr == "happy":
        for ex in (lex, rex):
            canvas.drawArc(skia.Rect.MakeXYWH(ex - erx + 6, eye_y - 10, (erx - 6) * 2, 28), 195, 150, False, stroke_paint(INK, 5.5))
    else:
        for ex in (lex, rex):
            canvas.drawOval(skia.Rect.MakeXYWH(ex - erx, eye_y - ery, erx * 2, ery * 2), fill_paint(WHITE))
            # Shock bloodshot veins!
            if expr == "shock" and veins:
                canvas.drawLine(ex - erx + 5, eye_y - 6, ex - 10, eye_y - 2, stroke_paint(rgba(220, 38, 38), 2.2))
                canvas.drawLine(ex + erx - 5, eye_y + 8, ex + 10, eye_y + 4, stroke_paint(rgba(220, 38, 38), 2.2))
            # Pupil (darts toward gaze_x!)
            px = ex + max(-11.0, min(11.0, gaze_x * 10.0 + facing * 3.0))
            py = eye_y + (2.0 if expr != "shock" else 0.0)
            pr = 4.2 if expr == "shock" else 7.5
            canvas.drawCircle(px, py, pr, fill_paint(INK))
            if pr > 5:
                canvas.drawCircle(px - 2.2, py - 2.2, 2.3, fill_paint(WHITE))

            # Half-closed eyelids for deadpan / smug
            if expr in ("deadpan", "smug"):
                lid_h = ery * (0.92 if expr == "deadpan" else 0.72)
                canvas.save()
                ec = skia.Path(); ec.addOval(skia.Rect.MakeXYWH(ex - erx, eye_y - ery, erx * 2, ery * 2))
                canvas.clipPath(ec)
                canvas.drawRect(skia.Rect.MakeXYWH(ex - erx - 2, eye_y - ery - 2, erx * 2 + 4, lid_h), fill_paint(skin))
                canvas.drawLine(ex - erx, eye_y - ery + lid_h, ex + erx, eye_y - ery + lid_h, stroke_paint(INK, 4.2))
                canvas.restore()

            canvas.drawOval(skia.Rect.MakeXYWH(ex - erx, eye_y - ery, erx * 2, ery * 2), stroke_paint(INK, 4.5))

        # Eyebrows (expressive thick comic slashes — crisp skin halo when crossing dark hair!)
        if expr == "angry":
            canvas.drawLine(lex - 26, eye_y - ery - 4, lex + 24, eye_y - ery + 14, stroke_paint(INK, 8.5))
            canvas.drawLine(rex - 24, eye_y - ery + 14, rex + 26, eye_y - ery - 4, stroke_paint(INK, 8.5))
        elif expr == "shock":
            for ex in (lex, rex):
                r_b = skia.Rect.MakeXYWH(ex - 22, eye_y - ery - 16, 44, 16)
                canvas.drawArc(r_b, 200, 140, False, stroke_paint(skin, 11.0))
                canvas.drawArc(r_b, 200, 140, False, stroke_paint(INK, 6.2))
        elif expr == "smug":
            canvas.drawLine(lex - 22, eye_y - ery - 2, lex + 22, eye_y - ery - 2, stroke_paint(INK, 6.0))
            canvas.drawArc(skia.Rect.MakeXYWH(rex - 22, eye_y - ery - 14, 44, 16), 200, 140, False, stroke_paint(INK, 6.0))
        else:
            canvas.drawLine(lex - 20, eye_y - ery - 6, lex + 18, eye_y - ery - 8, stroke_paint(INK, 5.5))
            canvas.drawLine(rex - 18, eye_y - ery - 8, rex + 20, eye_y - ery - 6, stroke_paint(INK, 5.5))

    # Crisp HardToonz-style comic nose right below eye bridge
    nx, ny = facing * 4.0, eye_y + ery * 0.72
    np_nose = skia.Path()
    np_nose.moveTo(nx, ny - 4)
    np_nose.quadTo(nx + facing * 10, ny + 4, nx - facing * 2, ny + 8)
    canvas.drawPath(np_nose, stroke_paint(INK, 3.8))

    # Glasses for Chintu & Shukla Sir
    if style == "friend_glasses":
        for ex in (lex, rex):
            canvas.drawCircle(ex, eye_y, erx + 5, stroke_paint(rgba(20, 20, 26), 5.5))
        canvas.drawLine(lex + erx + 4, eye_y, rex - erx - 4, eye_y, stroke_paint(INK, 5.0))
    elif style == "teacher_bald":
        for ex in (lex, rex):
            canvas.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(ex - erx - 4, eye_y - ery + 2, (erx + 4) * 2, ery * 1.85), 8, 8), stroke_paint(INK, 4.8))

    # ---- 6. MOUTH VISEMES (REAL AUDIO-RMS LIP-SYNC!) ----
    mx = facing * 6.0
    my = 34.0
    if mouth == "closed":
        if expr == "angry":
            canvas.drawArc(skia.Rect.MakeXYWH(mx - 22, my - 4, 44, 20), 200, 140, False, stroke_paint(INK, 4.5))
        elif expr == "deadpan":
            canvas.drawLine(mx - 22, my + 2, mx + 22, my + 2, stroke_paint(INK, 4.5))
        else:
            canvas.drawArc(skia.Rect.MakeXYWH(mx - 20, my - 10, 40, 20), 15, 150, False, stroke_paint(INK, 4.5))
    elif mouth == "smirk":
        p = skia.Path(); p.moveTo(mx - 22, my + 2); p.quadTo(mx + 6, my + 12, mx + 26, my - 6)
        canvas.drawPath(p, stroke_paint(INK, 4.5))
    elif mouth == "angry_teeth":
        r = skia.Rect.MakeXYWH(mx - 30, my - 12, 60, 28)
        canvas.drawRRect(skia.RRect.MakeRectXY(r, 10, 10), fill_paint(WHITE))
        canvas.drawLine(mx - 28, my + 2, mx + 28, my + 2, stroke_paint(INK, 3.0))
        for tx in (mx - 14, mx, mx + 14):
            canvas.drawLine(tx, my - 11, tx, my + 15, stroke_paint(INK, 2.5))
        canvas.drawRRect(skia.RRect.MakeRectXY(r, 10, 10), stroke_paint(INK, 4.5))
    elif mouth == "mid_a":
        r = skia.Rect.MakeXYWH(mx - 22, my - 10, 44, 28)
        canvas.drawOval(r, fill_paint(rgba(110, 24, 38)))
        canvas.drawArc(skia.Rect.MakeXYWH(mx - 15, my + 2, 30, 16), 190, 160, True, fill_paint(rgba(244, 114, 132)))
        canvas.drawOval(r, stroke_paint(INK, 4.2))
    elif mouth == "wide_o":
        r = skia.Rect.MakeXYWH(mx - 24, my - 14, 48, 38)
        canvas.drawOval(r, fill_paint(rgba(96, 18, 32)))
        canvas.drawOval(skia.Rect.MakeXYWH(mx - 14, my + 6, 28, 16), fill_paint(rgba(244, 114, 132)))
        canvas.drawOval(r, stroke_paint(INK, 4.5))
    elif mouth == "shout_tongue":
        r = skia.Rect.MakeXYWH(mx - 34, my - 14, 68, 44)
        canvas.drawRRect(skia.RRect.MakeRectXY(r, 18, 18), fill_paint(rgba(96, 18, 32)))
        canvas.drawRect(skia.Rect.MakeXYWH(mx - 24, my - 13, 48, 11), fill_paint(WHITE))
        canvas.drawOval(skia.Rect.MakeXYWH(mx - 18, my + 10, 36, 18), fill_paint(rgba(248, 113, 133)))
        canvas.drawRRect(skia.RRect.MakeRectXY(r, 18, 18), stroke_paint(INK, 4.6))

    # Mustache OVER upper lip for Papa Ji, Shukla Sir & Giant Handlebar for Van Bhaiya Ji
    if style in ("dad_mustache", "teacher_bald", "van_driver"):
        span_m = 68 if style == "van_driver" else 50
        mp = skia.Path()
        mp.moveTo(mx, my - 14)
        mp.cubicTo(mx - 22, my - 30, mx - span_m, my - 16, mx - span_m - 4, my + 8)
        mp.cubicTo(mx - 36, my + 12, mx - 14, my - 1, mx, my - 1)
        mp.cubicTo(mx + 14, my - 1, mx + 36, my + 12, mx + span_m + 4, my + 8)
        mp.cubicTo(mx + span_m, my - 16, mx + 22, my - 30, mx, my - 14)
        mp.close()
        canvas.drawPath(mp, fill_paint(hair))
        canvas.drawPath(mp, stroke_paint(INK, 4.2))

    # ---- 7. COMIC EMOTE PROPS (Sweat drop / Anger vein!) ----
    if sweat:
        swp = skia.Path()
        swx, swy = hrx - 8, -48
        swp.moveTo(swx, swy - 22); swp.quadTo(swx + 16, swy + 4, swx, swy + 14); swp.quadTo(swx - 16, swy + 4, swx, swy - 22)
        canvas.drawPath(swp, fill_paint(rgba(125, 211, 252)))
        canvas.drawPath(swp, stroke_paint(INK, 3.0))
    if veins:
        vx, vy = -hrx + 24, -52
        for ang in (0, 90, 180, 270):
            canvas.save(); canvas.translate(vx, vy); canvas.rotate(ang)
            vp = skia.Path(); vp.moveTo(4, -12); vp.quadTo(4, -4, 12, -4)
            canvas.drawPath(vp, stroke_paint(rgba(220, 38, 38), 4.5))
            canvas.restore()

    canvas.restore()  # end head
    canvas.restore()  # end character


# ---------------------------------------------------------------------------
# COMIC FRAME FX (SPEEDLINES, FLASH, PROP GAG, SPLIT DIAGONAL)
# ---------------------------------------------------------------------------
def draw_speed_lines(canvas: skia.Canvas, W: int, H: int, frame_idx: int, color: int = rgba(255, 255, 255, 180)) -> None:
    cx, cy = W / 2.0, H / 2.0
    for i in range(36):
        ang = math.radians(i * 10 + (frame_idx % 3) * 3.3)
        r_in = 340 + ((i * 53 + frame_idx * 17) % 140)
        r_out = 1250
        p = skia.Path()
        p.moveTo(cx + math.cos(ang) * r_in, cy + math.sin(ang) * r_in)
        p.lineTo(cx + math.cos(ang - 0.025) * r_out, cy + math.sin(ang - 0.025) * r_out)
        p.lineTo(cx + math.cos(ang + 0.025) * r_out, cy + math.sin(ang + 0.025) * r_out)
        p.close()
        canvas.drawPath(p, fill_paint(color))


def draw_prop_gag(canvas: skia.Canvas, beat: dict[str, Any], local_t: float, dur: float, W: int = 1920, H: int = 1080) -> None:
    prop = beat.get("prop") or {}
    kind = prop.get("kind", "bill")
    headline = str(prop.get("headline", "BIJLI BILL"))
    big_num = str(prop.get("big_value", "Rs. 14,850!!"))
    sub_lines = list(prop.get("lines") or ["AC = 24 HOURS", "PAPA KA BP = 200+"])

    # Vibrant sunburst background
    canvas.drawRect(skia.Rect.MakeXYWH(0, 0, W, H), fill_paint(rgba(250, 204, 21)))
    cx, cy = W / 2.0, H / 2.0
    for i in range(18):
        a0 = math.radians(i * 20 + local_t * 25.0)
        a1 = a0 + math.radians(10)
        p = skia.Path(); p.moveTo(cx, cy)
        p.lineTo(cx + math.cos(a0) * 1400, cy + math.sin(a0) * 1400)
        p.lineTo(cx + math.cos(a1) * 1400, cy + math.sin(a1) * 1400); p.close()
        canvas.drawPath(p, fill_paint(rgba(245, 158, 11)))

    if kind == "title_burst":
        pop = min(1.0, local_t / 0.14)
        sc = 0.72 + 0.34 * math.sin(pop * math.pi * 0.65)
        canvas.save(); canvas.translate(cx, cy); canvas.scale(sc, sc)
        draw_outlined_text(canvas, headline.upper(), 0, -40, 128, WHITE, INK, 16.0, align="center")
        draw_outlined_text(canvas, big_num.upper(), 0, 110, 148, rgba(239, 68, 68), INK, 16.0, align="center")
        canvas.restore()
        return

    # Giant Indian Bill / Handwritten Note Pop-Up Paper Card
    pop = min(1.0, local_t / 0.16)
    sc = 0.85 + 0.18 * math.sin(pop * math.pi * 0.65)
    canvas.save()
    canvas.translate(cx, cy)
    canvas.rotate(-2.5)
    canvas.scale(sc, sc)

    paper = skia.Rect.MakeXYWH(-470, -340, 940, 680)
    canvas.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-455, -325, 940, 680), 22, 22), fill_paint(rgba(0, 0, 0, 90)))
    canvas.drawRRect(skia.RRect.MakeRectXY(paper, 22, 22), fill_paint(rgba(255, 251, 235)))
    canvas.drawRRect(skia.RRect.MakeRectXY(paper, 22, 22), stroke_paint(INK, 8.0))
    # Header bar
    canvas.drawRect(skia.Rect.MakeXYWH(-466, -336, 932, 108), fill_paint(rgba(220, 38, 38)))
    draw_outlined_text(canvas, headline.upper(), 0, -262, 58, rgba(254, 240, 138), INK, 7.0, align="center")

    # Ruled paper lines
    for ly in range(-170, 290, 68):
        canvas.drawLine(-420, ly, 420, ly, stroke_paint(rgba(148, 163, 184, 150), 2.5))

    # Big red figure
    draw_outlined_text(canvas, big_num, 0, -78, 122, rgba(220, 38, 38), INK, 10.0, align="center")

    # Progressive reveal of sub-lines (pure ASCII '>>' + crisp bold sans so zero tofu glyphs!)
    for idx, line in enumerate(sub_lines[:3]):
        if local_t >= idx * 0.32:
            draw_outlined_text(canvas, f">> {line}", -395, 48 + idx * 82, 42, rgba(30, 41, 59), WHITE, 4.0, align="left", display=False)

    # Comic red stamp slams down halfway through
    if local_t >= min(0.75, dur * 0.45):
        canvas.save(); canvas.translate(230, 195); canvas.rotate(-14)
        sr = skia.Rect.MakeXYWH(-195, -52, 390, 104)
        canvas.drawRRect(skia.RRect.MakeRectXY(sr, 14, 14), stroke_paint(rgba(220, 38, 38), 8.0))
        draw_outlined_text(canvas, str(prop.get("stamp", "SHOCKED!!")), 0, 18, 48, rgba(220, 38, 38), WHITE, 4.0, align="center")
        canvas.restore()

    canvas.restore()


def pick_mouth_viseme(rms_val: float, expr: str, frame_idx: int) -> str:
    if rms_val < 0.032:
        if expr == "smug":
            return "smirk"
        if expr == "angry":
            return "angry_teeth" if (frame_idx % 8 < 4) else "closed"
        return "closed"
    if rms_val < 0.085:
        return "mid_a"
    if rms_val < 0.16:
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
    return_rgba: bool = False,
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
    cast_in_room = beat.get("cast") or ["mummy", "bantu", "papa"]

    # HardToonz mid-beat emphasis snap: on longer beats (>2.5s), swap pose & punch zoom +10% on second half!
    mid_snap = (dur >= 2.5) and (local_t >= dur * 0.52)
    if mid_snap:
        alt_poses = {"idle": "point", "point": "rant", "rant": "shrug", "shrug": "point", "think": "point", "panic": "rant"}
        pose = alt_poses.get(pose, pose)
    mid_zoom = 1.11 if (mid_snap and shot in ("two_shot", "wide_room", "ots_reverse")) else 1.0

    # Deterministic organic blinking (~every 3.1s for 120ms)
    sp_blink = ((frame_idx + 17) % 74) < 3
    li_blink = ((frame_idx + 49) % 83) < 3

    # 3-frame squash-and-stretch overshoot pop on beat entry (and on mid-beat snap!)
    snap_dt = local_t - (dur * 0.52) if mid_snap else local_t
    if 0.0 <= snap_dt < 0.06:
        squash = (1.07, 0.94)
    elif 0.06 <= snap_dt < 0.12:
        squash = (0.98, 1.03)
    else:
        squash = (1.0, 1.0)

    mouth = pick_mouth_viseme(rms_val, expr, frame_idx)
    talk_bob = -6.0 * min(1.0, rms_val * 5.0) * abs(math.sin(frame_idx * 0.9)) if rms_val >= 0.032 else 0.0
    sweat = bool(beat.get("sweat", expr == "shock"))
    veins = bool(beat.get("veins", expr == "angry"))

    # Camera shake (damped 240ms burst on punchlines!)
    shake_x = shake_y = 0.0
    if beat.get("shake") and local_t < 0.28:
        decay = 1.0 - (local_t / 0.28)
        shake_x = math.sin(frame_idx * 2.9) * 16.0 * decay
        shake_y = math.cos(frame_idx * 3.7) * 12.0 * decay

    # ---- SHOT ROUTING (ALL 10 HARDTOONZ 39M-VIEW SHOTS!) ----
    if shot == "insert_prop_gag":
        canvas.save()
        canvas.translate(shake_x, shake_y)
        draw_prop_gag(canvas, beat, local_t, dur, W, H)
        canvas.restore()

    elif shot == "dutch_storm_hook":
        # @Hardtoonz22 39M-view signature thriller fake-out hook (-8.5 deg Dutch tilt + rain + 2-frame lightning flash!)
        zoom = 1.08 + (local_t / max(0.5, dur)) * 0.08
        canvas.save()
        canvas.translate(W / 2 + shake_x, H / 2 + shake_y)
        canvas.rotate(-7.5)
        canvas.scale(zoom, zoom)
        canvas.translate(-W / 2, -H / 2)
        draw_background(canvas, bg, W, H, frame_idx=frame_idx)
        draw_character(canvas, speaker, 960, 820, scale=1.55, facing=1, expr=expr, mouth=mouth, pose=pose, blink=sp_blink, gaze_x=0.0, squash=squash, talk_bob=talk_bob, sweat=True)
        canvas.restore()
        # 2-frame ice-white lightning thunder illumination flash!
        if (0.28 <= local_t <= 0.37) or (dur > 1.8 and 1.15 <= local_t <= 1.24):
            canvas.drawRect(skia.Rect.MakeXYWH(0, 0, W, H), fill_paint(rgba(224, 242, 254, 195)))

    elif shot == "psychedelic_panic":
        # @Hardtoonz22 38M-view Frame 11 hypnotic concentric rings + rotating yellow anime rays + floating neon '?' icons!
        canvas.drawRect(skia.Rect.MakeXYWH(0, 0, W, H), fill_paint(rgba(18, 52, 68)))
        for ring_i in range(11, 0, -1):
            rad_r = ring_i * 115.0 - ((frame_idx * 14) % 115)
            col_r = rgba(42, 138, 126) if ring_i % 2 == 0 else rgba(26, 78, 104)
            canvas.drawCircle(W / 2, H / 2, max(12.0, rad_r), fill_paint(col_r))
        draw_speed_lines(canvas, W, H, frame_idx, rgba(250, 224, 21, 185))
        # Floating neon green '?' & '!' icons around panicking character
        for qx, qy, qtxt in ((340, 310, "?"), (1560, 290, "?!"), (390, 740, "!"), (1520, 720, "?")):
            bob_q = math.sin(frame_idx * 0.35 + qx) * 14.0
            draw_outlined_text(canvas, qtxt, qx, qy + bob_q, 118, rgba(134, 239, 172), INK, 12.0, align="center")
        canvas.save()
        canvas.translate(shake_x, shake_y)
        draw_character(canvas, speaker, 960, 860, scale=2.25, facing=1, expr=expr, mouth=mouth, pose=pose, blink=sp_blink, gaze_x=0.0, squash=squash, talk_bob=talk_bob, sweat=True, veins=True)
        canvas.restore()

    elif shot == "extreme_macro_face":
        # @Hardtoonz22 39M-view Frame 14 screen-filling 3.75x macro face closeup (eyes + mustache + screaming/deadpan mouth!)
        canvas.save()
        canvas.translate(shake_x * 1.3, shake_y * 1.3)
        draw_background(canvas, bg, W, H, frame_idx=frame_idx)
        canvas.drawRect(skia.Rect.MakeXYWH(0, 0, W, H), fill_paint(rgba(12, 16, 28, 75)))
        draw_character(canvas, speaker, 960, 1160, scale=3.85, facing=1, expr=expr, mouth=mouth, pose="idle", blink=sp_blink, gaze_x=0.0, squash=squash, talk_bob=talk_bob * 1.2, sweat=sweat, veins=veins)
        canvas.restore()

    elif shot == "split_diagonal":
        # 3-panel slanted comic strip (HardToonz signature confrontation!)
        # Panel 1 (Top): Accuser / Angry parent
        draw_background(canvas, bg, W, H, frame_idx=frame_idx)
        canvas.drawRect(skia.Rect.MakeXYWH(0, 0, W, H), fill_paint(rgba(15, 23, 42, 110)))
        draw_character(canvas, listener, 540, 390, scale=1.55, facing=1, expr="angry", mouth="angry_teeth", pose="point", blink=li_blink, gaze_x=0.8, veins=True)
        # Panel 3 (Bottom): Panicking culprit
        bot_p = skia.Path(); bot_p.moveTo(0, 620); bot_p.lineTo(W, 470); bot_p.lineTo(W, H); bot_p.lineTo(0, H); bot_p.close()
        canvas.save(); canvas.clipPath(bot_p)
        canvas.drawRect(skia.Rect.MakeXYWH(0, 0, W, H), fill_paint(rgba(254, 240, 138)))
        draw_speed_lines(canvas, W, H, frame_idx, rgba(249, 115, 22, 95))
        draw_character(canvas, speaker, 1320, 880, scale=1.75, facing=-1, expr=expr, mouth=mouth, pose=pose, blink=sp_blink, gaze_x=-0.7, squash=squash, talk_bob=talk_bob, sweat=True)
        canvas.restore()
        # Panel 2 (Center narrow dramatic eyes strip!)
        mid_p = skia.Path(); mid_p.moveTo(0, 445); mid_p.lineTo(W, 305); mid_p.lineTo(W, 485); mid_p.lineTo(0, 625); mid_p.close()
        canvas.save(); canvas.clipPath(mid_p)
        canvas.drawRect(skia.Rect.MakeXYWH(0, 0, W, H), fill_paint(rgba(220, 38, 38)))
        draw_character(canvas, "mummy" if "mummy" not in (speaker, listener) else listener, 960, 690, scale=2.65, facing=1, expr="angry", mouth="closed", pose="idle", gaze_x=0.0, veins=True)
        canvas.restore()
        # Crisp thick comic gutter bars
        canvas.drawLine(-20, 445, W + 20, 305, stroke_paint(INK, 14.0))
        canvas.drawLine(-20, 625, W + 20, 485, stroke_paint(INK, 14.0))

    elif shot == "host_cutin":
        # Signature 4th-wall Host Cut-In over 48%-dimmed room
        draw_background(canvas, bg, W, H, frame_idx=frame_idx)
        draw_character(canvas, listener, 1380, 640, scale=1.05, facing=-1, expr=listener_expr, mouth="closed", pose=listener_pose)
        canvas.drawRect(skia.Rect.MakeXYWH(0, 0, W, H), fill_paint(rgba(10, 14, 26, 145)))
        # Slide-up pop from bottom over first 0.16s
        slide_p = min(1.0, local_t / 0.16)
        ease_out = 1.0 - (1.0 - slide_p) ** 3
        hy = 1280 - ease_out * 430
        draw_character(canvas, speaker, 720, hy, scale=2.05, facing=1, expr=expr, mouth=mouth, pose=pose, blink=sp_blink, gaze_x=0.0, squash=squash, talk_bob=talk_bob, sweat=sweat, veins=veins)

    elif shot == "punch_closeup":
        # Instant hard 1.35x punch-zoom + shake + comic speed-lines!
        zoom = 1.0 + min(0.08, local_t * 0.04)
        canvas.save()
        canvas.translate(W / 2 + shake_x, H / 2 + shake_y)
        canvas.scale(zoom, zoom)
        canvas.translate(-W / 2, -H / 2)
        draw_background(canvas, bg, W, H, frame_idx=frame_idx)
        if beat.get("speedlines", True):
            canvas.drawRect(skia.Rect.MakeXYWH(0, 0, W, H), fill_paint(rgba(220, 38, 38, 70) if expr == "angry" else rgba(15, 23, 42, 65)))
            draw_speed_lines(canvas, W, H, frame_idx, rgba(254, 240, 138, 170) if expr == "angry" else rgba(255, 255, 255, 165))
        draw_character(canvas, speaker, 960, 860, scale=2.45, facing=1, expr=expr, mouth=mouth, pose=pose, blink=sp_blink, gaze_x=0.0, squash=squash, talk_bob=talk_bob, sweat=sweat, veins=veins)
        canvas.restore()
        # 1-frame white comic impact flash on frame 0
        if local_t < 0.045 and beat.get("flash", True):
            canvas.drawRect(skia.Rect.MakeXYWH(0, 0, W, H), fill_paint(rgba(255, 255, 255, 165)))

    elif shot == "ots_reverse":
        # Over-The-Shoulder reverse shot (dark foreground shoulder + facing speaker)
        canvas.save()
        canvas.translate(W / 2 + shake_x, H / 2 + shake_y)
        canvas.scale(mid_zoom, mid_zoom)
        canvas.translate(-W / 2, -H / 2)
        draw_background(canvas, bg, W, H, frame_idx=frame_idx)
        draw_character(canvas, speaker, 1220, 740, scale=1.78, facing=-1, expr=expr, mouth=mouth, pose=pose, blink=sp_blink, gaze_x=-0.6, squash=squash, talk_bob=talk_bob, sweat=sweat, veins=veins)
        # Darkened foreground listener back-of-head & shoulder on left third
        canvas.save()
        canvas.translate(310, 880)
        canvas.drawOval(skia.Rect.MakeXYWH(-230, -80, 460, 380), fill_paint(rgba(32, 26, 36)))
        canvas.drawOval(skia.Rect.MakeXYWH(-230, -80, 460, 380), stroke_paint(INK, 7.0))
        canvas.drawCircle(0, -180, 145, fill_paint(rgba(24, 20, 28)))
        canvas.drawCircle(0, -180, 145, stroke_paint(INK, 7.0))
        canvas.restore()
        canvas.restore()

    elif shot == "wide_room":
        # Establishing multi-character room shot (3-4 characters seated/standing, subtle push-in)
        zoom = (1.0 + (local_t / max(0.5, dur)) * 0.045) * mid_zoom
        canvas.save()
        canvas.translate(W / 2 + shake_x, H / 2 + shake_y)
        canvas.scale(zoom, zoom)
        canvas.translate(-W / 2, -H / 2)
        draw_background(canvas, bg, W, H, frame_idx=frame_idx)
        n = max(1, len(cast_in_room))
        xs = [460 + i * (1000 / max(1, n - 1)) for i in range(n)] if n > 1 else [960]
        sp_idx = cast_in_room.index(speaker) if speaker in cast_in_room else 0
        for i, cid in enumerate(cast_in_room):
            is_sp = (cid == speaker)
            c_facing = 1 if i < sp_idx else (-1 if i > sp_idx else (1 if i == 0 else -1))
            c_gaze = 0.0 if is_sp else (0.7 if sp_idx > i else -0.7)
            draw_character(
                canvas,
                cid,
                xs[i],
                650 if bg != "round_table" else 690,
                scale=1.18 if is_sp else 1.10,
                facing=c_facing,
                expr=expr if is_sp else listener_expr,
                mouth=mouth if is_sp else "closed",
                pose=pose if is_sp else listener_pose,
                blink=sp_blink if is_sp else li_blink,
                gaze_x=c_gaze,
                squash=squash if is_sp else (1.0, 1.0),
                talk_bob=talk_bob if is_sp else 0.0,
                sweat=sweat if is_sp else False,
                veins=veins if is_sp else False,
            )
        canvas.restore()

    else:
        # Default `two_shot`: Medium tight 2-character dialogue banter!
        zoom = (1.0 + (local_t / max(0.5, dur)) * 0.03) * mid_zoom
        canvas.save()
        canvas.translate(W / 2 + shake_x, H / 2 + shake_y)
        canvas.scale(zoom, zoom)
        canvas.translate(-W / 2, -H / 2)
        draw_background(canvas, bg, W, H, frame_idx=frame_idx)
        left_ch, right_ch = (speaker, listener) if beat.get("speaker_side", "left") == "left" else (listener, speaker)
        for side, cid, x_pos, fac in (("left", left_ch, 590, 1), ("right", right_ch, 1330, -1)):
            is_sp = (cid == speaker)
            draw_character(
                canvas,
                cid,
                x_pos,
                730,
                scale=1.62 if is_sp else 1.50,
                facing=fac,
                expr=expr if is_sp else listener_expr,
                mouth=mouth if is_sp else "closed",
                pose=pose if is_sp else listener_pose,
                blink=sp_blink if is_sp else li_blink,
                gaze_x=0.6 if side == "left" else -0.6,
                squash=squash if is_sp else (1.0, 1.0),
                talk_bob=talk_bob if is_sp else 0.0,
                sweat=sweat if is_sp else False,
                veins=veins if is_sp else False,
            )
        canvas.restore()

    # ---- OPTIONAL COMIC CALLOUT POP (UPPER CORNER — NEVER CLUTTERS FACES!) ----
    pop_txt = str(beat.get("callout") or "").strip()
    if pop_txt and shot != "insert_prop_gag":
        pop_p = min(1.0, local_t / 0.14)
        psc = 0.65 + 0.40 * math.sin(pop_p * math.pi * 0.65)
        canvas.save()
        canvas.translate(960, 118)
        canvas.rotate(-2.0)
        canvas.scale(psc, psc)
        draw_outlined_text(canvas, pop_txt.upper(), 0, 0, 68, rgba(254, 240, 138), INK, 11.0, align="center")
        canvas.restore()

    # ---- CLEAN 16:9 CINEMA MODE (@Hardtoonz22 uses clean unobstructed 2D frames by default!) ----
    sub_txt = str(beat.get("subtitle") or beat.get("text") or "").strip()
    if sub_txt and beat.get("show_subtitles", False):
        sp_name = CHARACTERS.get(speaker, {}).get("display", speaker.title())
        # Keep to crisp max 58 chars per line, wrap to 2 lines max
        words = sub_txt.split()
        lines: list[str] = []
        cur = ""
        for w in words:
            if len(cur) + len(w) + 1 <= 52:
                cur = f"{cur} {w}".strip()
            else:
                lines.append(cur)
                cur = w
        if cur:
            lines.append(cur)
        lines = lines[:2]
        y_base = H - (92 if len(lines) == 1 else 132)
        # Speaker name pill
        pill_col = CHARACTERS.get(speaker, {}).get("accent", rgba(249, 115, 22))
        canvas.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(840, y_base - 66, 240, 42), 14, 14), fill_paint(pill_col))
        canvas.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(840, y_base - 66, 240, 42), 14, 14), stroke_paint(INK, 3.5))
        draw_outlined_text(canvas, sp_name.upper(), 960, y_base - 35, 26, WHITE, INK, 4.0, align="center")
        for idx, ln in enumerate(lines):
            draw_outlined_text(canvas, ln, 960, y_base + idx * 54, 44, WHITE, INK, 8.5, align="center")

    if return_rgba:
        return np.asarray(surface.toarray(colorType=skia.kRGBA_8888_ColorType), dtype=np.uint8)
    img = surface.makeImageSnapshot()
    arr = np.asarray(img.toarray(colorType=skia.kRGB_888x_ColorType), dtype=np.uint8)
    return arr[:, :, :3].copy()


def render_frame_rgba(
    beat: dict[str, Any],
    frame_idx: int,
    local_t: float,
    dur: float,
    rms_val: float,
    W: int = 1920,
    H: int = 1080,
) -> np.ndarray:
    """Fast RGBA8888 renderer using cached surface & backgrounds (zero slice-copy overhead)."""
    return render_frame_rgb(beat, frame_idx, local_t, dur, rms_val, W=W, H=H, return_rgba=True)


def render_comic_thumbnail(
    out_path: Path,
    title_lines: list[str],
    hero_char: str = "bantu",
    villain_left: str = "mummy",
    villain_right: str = "papa",
    bg: str = "living_room",
) -> None:
    """Render a HardToonz-grade 1280x720 high-CTR comic thumbnail (stacked yellow/red title + panicked hero + angry parents)."""
    W, H = 1280, 720
    surface = skia.Surface(W, H)
    canvas = surface.getCanvas()

    # Dramatic darkened spotlight backdrop
    canvas.save()
    canvas.scale(W / 1920.0, H / 1080.0)
    draw_background(canvas, bg, 1920, 1080)
    canvas.restore()
    canvas.drawRect(skia.Rect.MakeXYWH(0, 0, W, H), fill_paint(rgba(14, 18, 42, 168)))

    # Warm dramatic overhead spotlight cone
    spot = skia.Path()
    spot.moveTo(640, -40); spot.lineTo(1180, H); spot.lineTo(280, H); spot.close()
    canvas.drawPath(spot, fill_paint(rgba(250, 204, 21, 58)))
    draw_speed_lines(canvas, W, H, 1, rgba(249, 115, 22, 42))

    # Angry parents looming behind
    draw_character(canvas, villain_left, 650, 340, scale=1.18, facing=1, expr="angry", mouth="shout_tongue", pose="rant", gaze_x=0.5, veins=True)
    draw_character(canvas, villain_right, 1060, 345, scale=1.22, facing=-1, expr="angry", mouth="angry_teeth", pose="point", gaze_x=-0.5, veins=True)

    # Panicking veiny-eyed hero front-center-right!
    draw_character(canvas, hero_char, 840, 620, scale=1.88, facing=1, expr="shock", mouth="shout_tongue", pose="panic", gaze_x=0.0, sweat=True, veins=True)

    # Stacked bold comic title on left (HardToonz 3-4 word formula!)
    colors = [rgba(254, 240, 138), rgba(248, 113, 113), WHITE, rgba(254, 240, 138)]
    y0 = 185
    for idx, line in enumerate(title_lines[:4]):
        canvas.save()
        canvas.translate(56, y0 + idx * 124)
        canvas.rotate(-3.5)
        draw_outlined_text(canvas, line.upper(), 0, 0, 108 if idx != 1 else 118, colors[idx % len(colors)], INK, 16.0, align="left")
        canvas.restore()

    out_path.parent.mkdir(parents=True, exist_ok=True)
    surface.makeImageSnapshot().save(str(out_path), skia.kJPEG)

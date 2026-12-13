"""Ultra-Fast Native Skia C++ Multi-Skill 1080x1920 Viral Shorts/Reels Renderer (~30-45s per full 40s Short!).

Pipes raw RGBA frames directly from parallel Skia C++ surfaces into FFmpeg (zero disk JPEG thrashing,
zero headless browser IPC overhead) while delivering craft from all 5 installed skills:
  - `viral-reel-factory`: Keynote hard-shadow cards, pattern-interrupt light/dark swings, typing Auto-DM box
  - `cinematic-film`: Archival Wikimedia Polaroid prints, red pushpins, slamming ink stamps, paper/board worlds
  - `motionmaxxing`: Decelerating easeOutQuart arrivals (~9f), kinetic counters, animated bar charts, zero HUD chrome
  - `video-shotcraft`: Real 2x website screenshots framed in 2.5D macOS PageCam windows with focus drift
  - `3dviz-pro-max`: 6 deterministic Z-sorted 3D procedural meshes (helix, neural_net, turbine, planet, arch_bridge, shield_radar)
"""
from __future__ import annotations

import concurrent.futures
import math
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import skia

W, H = 1080, 1920

# ------------------------------------------------------------------ Helpers & Easing
def _clamp(v: float, a: float, b: float) -> float:
    return a if v < a else (b if v > b else v)


def _ease_out_cubic(x: float) -> float:
    t = _clamp(x, 0.0, 1.0)
    return 1.0 - (1.0 - t) ** 3


def _ease_out_quart(x: float) -> float:
    t = _clamp(x, 0.0, 1.0)
    return 1.0 - (1.0 - t) ** 4


def _ease_in_out(x: float) -> float:
    t = _clamp(x, 0.0, 1.0)
    return 2 * t * t if t < 0.5 else 1 - ((-2 * t + 2) ** 2) / 2


def _hex_rgb(hx: str, fallback=(15, 23, 42)) -> tuple[int, int, int]:
    h = str(hx or "").strip().lstrip("#")
    if len(h) == 6:
        try:
            return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
        except ValueError:
            pass
    return fallback


def _col(rgb: tuple[int, int, int], alpha: int = 255) -> int:
    return skia.Color(rgb[0], rgb[1], rgb[2], int(_clamp(alpha, 0, 255)))


def _is_light_rgb(rgb: tuple[int, int, int]) -> bool:
    return (0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2]) > 155


def _resolve_theme(palette: dict, style: str, is_light: bool) -> dict:
    p_bg = _hex_rgb(palette.get("bg", "#0B1120"))
    p_surf = _hex_rgb(palette.get("surface", "#151E32"))
    p_acc = _hex_rgb(palette.get("accent", "#059669"))
    p_hi = _hex_rgb(palette.get("highlight", "#F59E0B"))
    if is_light:
        if _is_light_rgb(p_bg):
            bg = p_bg
        elif style == "paper_3d":
            bg = (244, 239, 228)
        elif style == "motionmaxxing_biz":
            bg = (255, 253, 247)
        else:
            bg = (250, 251, 253)
        return {
            "bg": bg,
            "surface": (255, 255, 255),
            "ink": (15, 23, 42),
            "muted": (71, 85, 105),
            "accent": p_acc,
            "highlight": p_hi,
            "is_light": True,
        }
    bg = p_bg if not _is_light_rgb(p_bg) else (11, 17, 32)
    surf = p_surf if not _is_light_rgb(p_surf) else (21, 30, 50)
    return {
        "bg": bg,
        "surface": surf,
        "ink": (248, 250, 252),
        "muted": (203, 213, 225),
        "accent": p_acc,
        "highlight": p_hi,
        "is_light": False,
    }


def _load_fonts() -> dict[str, skia.Typeface]:
    """Load crisp cross-platform Windows/Linux fonts with full Unicode (including ₹) coverage."""
    def _pick(candidates: list[str], weight=skia.FontStyle.kBold_Weight):
        style = skia.FontStyle(weight, skia.FontStyle.kNormal_Width, skia.FontStyle.kUpright_Slant)
        for name in candidates:
            tf = skia.Typeface(name, style)
            if tf is not None:
                return tf
        return skia.Typeface.MakeDefault()

    return {
        "display": _pick(["Segoe UI", "Arial", "DejaVu Sans", "Liberation Sans"], skia.FontStyle.kBlack_Weight),
        "bold": _pick(["Segoe UI", "Arial", "DejaVu Sans", "Liberation Sans"], skia.FontStyle.kBold_Weight),
        "regular": _pick(["Segoe UI", "Arial", "DejaVu Sans", "Liberation Sans"], skia.FontStyle.kNormal_Weight),
        "serif": _pick(["Georgia", "EB Garamond", "DejaVu Serif", "Times New Roman"], skia.FontStyle.kBold_Weight),
        "mono": _pick(["Consolas", "DejaVu Sans Mono", "Courier New"], skia.FontStyle.kBold_Weight),
    }


def _wrap_text(text: str, font: skia.Font, max_w: float, max_lines: int = 3) -> list[str]:
    words = str(text or "").split()
    if not words:
        return []
    lines: list[str] = []
    cur = words[0]
    for w in words[1:]:
        cand = cur + " " + w
        if font.measureText(cand) <= max_w:
            cur = cand
        else:
            lines.append(cur)
            cur = w
            if len(lines) >= max_lines - 1:
                break
    if cur:
        # Append remaining if we broke early
        used = sum(len(ln.split()) for ln in lines) + len(cur.split())
        if used < len(words):
            rem = cur + " " + " ".join(words[used:])
            while len(rem) > 4 and font.measureText(rem + "…") > max_w:
                rem = rem[:-1]
            cur = rem.rstrip() + "…"
        lines.append(cur)
    return lines[:max_lines]


def _draw_centered_text(canvas, text: str, cx: float, y: float, font: skia.Font, color: int, shadow: bool = False):
    w = font.measureText(text)
    x = cx - w / 2.0
    if shadow:
        sp = skia.Paint(Color=skia.Color(0, 0, 0, 120), AntiAlias=True)
        canvas.drawString(text, x, y + 4, font, sp)
    p = skia.Paint(Color=color, AntiAlias=True)
    canvas.drawString(text, x, y, font, p)


def _draw_card(canvas, rect: skia.Rect, th: dict, radius: float = 28.0):
    if th["is_light"]:
        # Keynote hard-offset accent drop shadow (viral-reel-factory signature)
        sh_rect = skia.Rect.MakeXYWH(rect.fLeft + 12, rect.fTop + 12, rect.width(), rect.height())
        canvas.drawRoundRect(sh_rect, radius, radius, skia.Paint(Color=_col(th["accent"], 255), AntiAlias=True))
        canvas.drawRoundRect(rect, radius, radius, skia.Paint(Color=_col(th["surface"], 255), AntiAlias=True))
        canvas.drawRoundRect(
            rect, radius, radius,
            skia.Paint(Color=_col((15, 23, 42), 255), AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=4.5),
        )
    else:
        # Soft dark elevation shadow + glowing accent rim (motionmaxxing dark studio)
        sh_rect = skia.Rect.MakeXYWH(rect.fLeft, rect.fTop + 18, rect.width(), rect.height())
        canvas.drawRoundRect(sh_rect, radius, radius, skia.Paint(Color=skia.Color(0, 0, 0, 130), AntiAlias=True))
        canvas.drawRoundRect(rect, radius, radius, skia.Paint(Color=_col(th["surface"], 248), AntiAlias=True))
        canvas.drawRoundRect(
            rect, radius, radius,
            skia.Paint(Color=_col(th["accent"], 145), AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=3.0),
        )


# ------------------------------------------------------------------ World Backdrop
def _draw_world_bg(canvas, t: float, style: str, beat_canvas: str, th: dict):
    canvas.drawPaint(skia.Paint(Color=_col(th["bg"], 255)))

    # Living ambient light sweep (clipped to local 520px radius circle instead of full 2M-pixel shader -> 4x faster!)
    lx = W * 0.5 + math.sin(t * 0.65) * 165.0
    ly = H * 0.36 + math.cos(t * 0.48) * 140.0
    a0 = 42 if th["is_light"] else 62
    a1 = 20 if th["is_light"] else 24
    glow_r = 560.0
    shader = skia.GradientShader.MakeRadial(
        center=(lx, ly),
        radius=glow_r,
        colors=[_col(th["accent"], a0), _col(th["highlight"], a1), _col(th["bg"], 0)],
        positions=[0.0, 0.55, 1.0],
    )
    canvas.drawCircle(lx, ly, glow_r, skia.Paint(Shader=shader))

    # Distinct surface texture per visual world
    if style in ("blueprint_3d", "vigyan_3d", "motionmaxxing_shotcraft") or beat_canvas == "grid":
        grid_col = _col((15, 23, 42), 18) if th["is_light"] else _col(th["accent"], 30)
        gp = skia.Paint(Color=grid_col, AntiAlias=False, StrokeWidth=1.5)
        step = 68
        off = (t * 14.0) % step
        x = -step + off
        while x < W + step:
            canvas.drawLine(x, 0, x, H, gp)
            x += step
        y = -step + off
        while y < H + step:
            canvas.drawLine(0, y, W, y, gp)
            y += step
    elif style == "cosmos_3d":
        sp = skia.Paint(Color=skia.Color(241, 245, 249, 145), AntiAlias=True)
        for i in range(60):
            sx = (i * 197.3 + t * (8 + (i % 5) * 4)) % W
            sy = (i * 353.7) % H
            canvas.drawCircle(sx, sy, 1.4 + (i % 3) * 1.1, sp)
    elif style in ("paper_3d", "archival_slate", "evidence_board"):
        # Subtle archival ruling + dashed red/gold evidence string across depth
        line_col = _col((120, 100, 80), 22) if th["is_light"] else _col((255, 255, 255), 16)
        lp = skia.Paint(Color=line_col, StrokeWidth=1.2)
        for yy in range(180, H - 200, 96):
            canvas.drawLine(48, yy, W - 48, yy, lp)
        # Diagonal archival string accent
        str_p = skia.Paint(
            Color=_col(th["accent"], 90),
            AntiAlias=True,
            Style=skia.Paint.kStroke_Style,
            StrokeWidth=4.5,
            PathEffect=skia.DashPathEffect.Make([18.0, 14.0], t * 18.0),
        )
        canvas.drawLine(-20, 340 + math.sin(t) * 16, W + 20, 1490 + math.cos(t) * 16, str_p)
    else:
        # Keynote / editorial concentric studio depth rings
        rp = skia.Paint(
            Color=_col((15, 23, 42), 14) if th["is_light"] else _col((255, 255, 255), 18),
            AntiAlias=True,
            Style=skia.Paint.kStroke_Style,
            StrokeWidth=3.0,
        )
        pulse = 1.0 + math.sin(t * 1.1) * 0.03
        canvas.drawCircle(W * 0.5, 920, 340 * pulse, rp)
        canvas.drawCircle(W * 0.5, 920, 500 * pulse, rp)


# ------------------------------------------------------------------ 6 Custom 3D Procedural Engines (3dviz-pro-max)
def _draw_3d_viewport(canvas, rect: skia.Rect, t: float, mode: str, label: str, th: dict, fonts: dict):
    canvas.save()
    canvas.clipRRect(skia.RRect.MakeRectXY(rect, 28, 28), doAntiAlias=True)

    # Always deep studio blueprint backdrop so 3D geometry pops with high contrast
    v_bg = (9, 17, 34) if th["is_light"] else th["bg"]
    v_surf = (18, 34, 62) if th["is_light"] else th["surface"]
    cx, cy = rect.centerX(), rect.centerY() - 18
    rad_sh = skia.GradientShader.MakeRadial(
        center=(cx, cy), radius=rect.width() * 0.65,
        colors=[_col(v_surf, 255), _col(v_bg, 255)],
    )
    canvas.drawRect(rect, skia.Paint(Shader=rad_sh))

    # Perspective ground grid
    gp = skia.Paint(Color=_col(th["accent"], 42), AntiAlias=True, StrokeWidth=1.5)
    for i in range(-6, 7):
        canvas.drawLine(cx + i * 76, rect.fBottom - 16, cx + i * 24, rect.fTop + rect.height() * 0.68, gp)
    for j in range(5):
        yy = rect.fTop + rect.height() * (0.68 + j * 0.072)
        canvas.drawLine(rect.fLeft + 44, yy, rect.fRight - 44, yy, gp)

    rx = 0.42 + math.sin(t * 0.8) * 0.14
    ry = t * 1.05
    crx, srx = math.cos(rx), math.sin(rx)
    cry, sry = math.cos(ry), math.sin(ry)

    def proj(x: float, y: float, z: float) -> tuple[float, float, float, float]:
        x1 = x * cry - z * sry
        z1 = x * sry + z * cry
        y2 = y * crx - z1 * srx
        z2 = y * srx + z1 * crx
        f = 540.0 / (540.0 + z2 + 240.0)
        return cx + x1 * f, cy + y2 * f, z2, f

    acc_col = _col(th["accent"], 255)
    hi_col = _col(th["highlight"], 255)
    w_col = skia.Color(248, 250, 252, 240)

    if mode == "helix":
        pts_a, pts_b = [], []
        for i in range(22):
            a = i * 0.48 + t * 1.7
            yy = (i - 10.5) * 20.0
            pts_a.append(proj(math.cos(a) * 130, yy, math.sin(a) * 130))
            pts_b.append(proj(math.cos(a + math.pi) * 130, yy, math.sin(a + math.pi) * 130))
        rung_p = skia.Paint(Color=_col(th["highlight"], 185), AntiAlias=True, StrokeWidth=4.5)
        for pa, pb in zip(pts_a, pts_b):
            canvas.drawLine(pa[0], pa[1], pb[0], pb[1], rung_p)
        for pts, col in ((pts_a, acc_col), (pts_b, hi_col)):
            lp = skia.Paint(Color=col, AntiAlias=True, StrokeWidth=9.0, Style=skia.Paint.kStroke_Style)
            path = skia.Path()
            path.moveTo(pts[0][0], pts[0][1])
            for pt in pts[1:]:
                path.lineTo(pt[0], pt[1])
            canvas.drawPath(path, lp)
            dp = skia.Paint(Color=col, AntiAlias=True)
            for pt in pts:
                canvas.drawCircle(pt[0], pt[1], 11.0 * pt[3], dp)

    elif mode == "neural_net":
        layers = [-210, 0, 210]
        nodes = []
        for li, lx in enumerate(layers):
            cnt = 4 if li == 1 else 3
            ln = []
            for ni in range(cnt):
                yy = (ni - (cnt - 1) / 2.0) * 118.0
                zz = math.sin(li * 1.4 + ni * 1.1) * 75.0
                ln.append(proj(lx, yy, zz))
            nodes.append(ln)
        ep = skia.Paint(Color=_col(th["accent"], 110), AntiAlias=True, StrokeWidth=3.0)
        pp = skia.Paint(Color=hi_col, AntiAlias=True)
        for li in range(len(nodes) - 1):
            for idx_a, a in enumerate(nodes[li]):
                for idx_b, b in enumerate(nodes[li + 1]):
                    canvas.drawLine(a[0], a[1], b[0], b[1], ep)
                    # Pulsing token packet traveling edge
                    prog = (t * 1.35 + (idx_a * 0.27 + idx_b * 0.19 + li * 0.4)) % 1.0
                    px = a[0] + (b[0] - a[0]) * prog
                    py = a[1] + (b[1] - a[1]) * prog
                    canvas.drawCircle(px, py, 5.5, pp)
        np_acc = skia.Paint(Color=acc_col, AntiAlias=True)
        np_hi = skia.Paint(Color=hi_col, AntiAlias=True)
        np_rim = skia.Paint(Color=w_col, AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=3.5)
        for li, ln in enumerate(nodes):
            for pt in ln:
                r = 22.0 * pt[3]
                canvas.drawCircle(pt[0], pt[1], r, np_hi if li == 1 else np_acc)
                canvas.drawCircle(pt[0], pt[1], r, np_rim)

    elif mode == "planet":
        R = 178.0
        lp = skia.Paint(Color=_col(th["accent"], 125), AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=2.5)
        for lat in (-60, -30, 0, 30, 60):
            rr = math.cos(math.radians(lat)) * R
            yy = math.sin(math.radians(lat)) * R
            path = skia.Path()
            for k in range(37):
                a = (k / 36.0) * math.tau
                pt = proj(math.cos(a) * rr, yy, math.sin(a) * rr)
                if k == 0:
                    path.moveTo(pt[0], pt[1])
                else:
                    path.lineTo(pt[0], pt[1])
            canvas.drawPath(path, lp)
        for lon in range(0, 180, 30):
            la = math.radians(lon)
            path = skia.Path()
            for k in range(37):
                a = (k / 36.0) * math.tau
                pt = proj(math.cos(la) * math.sin(a) * R, math.cos(a) * R, math.sin(la) * math.sin(a) * R)
                if k == 0:
                    path.moveTo(pt[0], pt[1])
                else:
                    path.lineTo(pt[0], pt[1])
            canvas.drawPath(path, lp)
        # Orbital ring + probe
        orb_p = skia.Paint(Color=hi_col, AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=5.5)
        orb = skia.Path()
        for k in range(65):
            a = (k / 64.0) * math.tau
            pt = proj(math.cos(a) * 265, math.sin(a) * 58, math.sin(a) * 265)
            if k == 0:
                orb.moveTo(pt[0], pt[1])
            else:
                orb.lineTo(pt[0], pt[1])
        canvas.drawPath(orb, orb_p)
        sa = t * 2.1
        sat = proj(math.cos(sa) * 265, math.sin(sa) * 58, math.sin(sa) * 265)
        canvas.drawCircle(sat[0], sat[1], 15.0, skia.Paint(Color=hi_col, AntiAlias=True))

    elif mode == "shield_radar":
        # Concentric radar rings + sweeping beam + rotating octagonal shield
        for rr in (85, 155, 225):
            canvas.drawCircle(
                cx, cy, rr,
                skia.Paint(Color=_col(th["accent"], 95), AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=3.0),
            )
        sweep = t * 2.4
        canvas.drawLine(
            cx, cy, cx + math.cos(sweep) * 225, cy + math.sin(sweep) * 225,
            skia.Paint(Color=hi_col, AntiAlias=True, StrokeWidth=6.0),
        )
        # Rotating 3D shield vertices
        s_pts = [
            proj(0, -165, 0), proj(135, -90, 28), proj(120, 45, 18),
            proj(0, 175, 0), proj(-120, 45, -18), proj(-135, -90, -28),
        ]
        sp = skia.Path()
        sp.moveTo(s_pts[0][0], s_pts[0][1])
        for pt in s_pts[1:]:
            sp.lineTo(pt[0], pt[1])
        sp.close()
        canvas.drawPath(sp, skia.Paint(Color=_col(th["accent"], 58), AntiAlias=True))
        canvas.drawPath(sp, skia.Paint(Color=acc_col, AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=7.0))
        canvas.drawCircle(cx, cy, 16, skia.Paint(Color=hi_col, AntiAlias=True))

    elif mode == "arch_bridge":
        # 3D Roman Arch / Truss stress vector diagram
        deck_l = [proj(x, 65, -70) for x in range(-220, 240, 55)]
        deck_r = [proj(x, 65, 70) for x in range(-220, 240, 55)]
        arch_l = [proj(x, 65 - math.cos(x / 220.0 * math.pi * 0.5) * 185, -70) for x in range(-220, 240, 55)]
        arch_r = [proj(x, 65 - math.cos(x / 220.0 * math.pi * 0.5) * 185, 70) for x in range(-220, 240, 55)]
        p_acc = skia.Paint(Color=acc_col, AntiAlias=True, StrokeWidth=5.0)
        p_hi = skia.Paint(Color=hi_col, AntiAlias=True, StrokeWidth=6.0)
        for i in range(len(deck_l)):
            canvas.drawLine(deck_l[i][0], deck_l[i][1], deck_r[i][0], deck_r[i][1], p_acc)
            canvas.drawLine(deck_l[i][0], deck_l[i][1], arch_l[i][0], arch_l[i][1], p_acc)
            canvas.drawLine(deck_r[i][0], deck_r[i][1], arch_r[i][0], arch_r[i][1], p_acc)
            canvas.drawLine(arch_l[i][0], arch_l[i][1], arch_r[i][0], arch_r[i][1], p_hi)
            if i + 1 < len(deck_l):
                canvas.drawLine(deck_l[i][0], deck_l[i][1], deck_l[i+1][0], deck_l[i+1][1], p_acc)
                canvas.drawLine(deck_r[i][0], deck_r[i][1], deck_r[i+1][0], deck_r[i+1][1], p_acc)
                canvas.drawLine(arch_l[i][0], arch_l[i][1], arch_l[i+1][0], arch_l[i+1][1], p_hi)
                canvas.drawLine(arch_r[i][0], arch_r[i][1], arch_r[i+1][0], arch_r[i+1][1], p_hi)
    else:
        # turbine: 3D cutaway housing cube + coaxial multi-stage spinning compressor blades
        s = 152.0
        verts = [
            proj(-s, -s, -s), proj(s, -s, -s), proj(s, s, -s), proj(-s, s, -s),
            proj(-s, -s, s), proj(s, -s, s), proj(s, s, s), proj(-s, s, s),
        ]
        faces = [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6), (0, 3, 7, 4), (1, 2, 6, 5)]
        ordered = sorted(enumerate(faces), key=lambda kv: sum(verts[i][2] for i in kv[1]) / 4.0, reverse=True)
        for fidx, f in ordered:
            path = skia.Path()
            path.moveTo(verts[f[0]][0], verts[f[0]][1])
            for vi in f[1:]:
                path.lineTo(verts[vi][0], verts[vi][1])
            path.close()
            c_base = th["accent"] if fidx % 2 == 0 else th["highlight"]
            canvas.drawPath(path, skia.Paint(Color=_col(c_base, 44), AntiAlias=True))
            canvas.drawPath(path, skia.Paint(Color=_col(c_base, 235), AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=4.5))
        # Spinning rotor blades
        ctr = proj(0, 0, 0)
        bp = skia.Paint(Color=hi_col, AntiAlias=True, StrokeWidth=9.0, StrokeCap=skia.Paint.kRound_Cap)
        for b in range(8):
            a = b * (math.tau / 8.0) + t * 3.8
            tip = proj(math.cos(a) * 105, math.sin(a) * 105, 0)
            canvas.drawLine(ctr[0], ctr[1], tip[0], tip[1], bp)
        canvas.drawCircle(ctr[0], ctr[1], 18.0, skia.Paint(Color=w_col, AntiAlias=True))

    # Label badge at bottom inside 3D viewport
    if label:
        f_lbl = skia.Font(fonts["bold"], 28)
        lw = f_lbl.measureText(label.upper()) + 46
        lrect = skia.Rect.MakeXYWH(cx - lw / 2, rect.fBottom - 76, lw, 52)
        canvas.drawRoundRect(lrect, 12, 12, skia.Paint(Color=hi_col, AntiAlias=True))
        _draw_centered_text(canvas, label.upper(), cx, rect.fBottom - 40, f_lbl, skia.Color(15, 23, 42, 255))

    canvas.restore()
    # Frame border
    border_col = _col((15, 23, 42), 255) if th["is_light"] else _col(th["accent"], 170)
    canvas.drawRoundRect(
        rect, 28, 28,
        skia.Paint(Color=border_col, AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=4.0),
    )


# ------------------------------------------------------------------ Beat Visual Widgets
def _draw_headline(canvas, beat: dict, th: dict, fonts: dict, ent: float, style: str):
    is_mood = style == "cinema_mood_story"
    raw_hl = str(beat.get("headline", ""))
    headline = raw_hl if is_mood else raw_hl.upper()
    accent_word = str(beat.get("accent_word", "")).lower()
    subline = str(beat.get("subline", ""))

    tf = fonts["serif"] if (is_mood or style in ("paper_3d", "archival_slate", "evidence_board")) else fonts["display"]
    f_hl = skia.Font(tf, 64 if is_mood else 74)
    lines = _wrap_text(headline, f_hl, W - 150, max_lines=2)

    dy = (1.0 - ent) * 44.0
    alpha = int(_clamp(ent * 1.4, 0.0, 1.0) * 255)
    y = (230.0 if is_mood else 215.0) + dy

    for ln in lines:
        if is_mood:
            if not th["is_light"]:
                canvas.drawString(ln, (W - f_hl.measureText(ln)) * 0.5, y + 4, f_hl, skia.Paint(Color=skia.Color(0, 0, 0, int(alpha * 0.65)), AntiAlias=True))
            _draw_centered_text(canvas, ln, W * 0.5, y, f_hl, _col(th["ink"], alpha))
            y += 82.0
            continue
        words = ln.split()
        # Measure whole line with highlight padding
        space_w = f_hl.measureText(" ")
        parts = []
        tot_w = 0.0
        for idx, w in enumerate(words):
            clean = re.sub(r"[^a-z0-9₹$%]", "", w.lower())
            is_hl = bool(accent_word and clean and (clean in accent_word or accent_word in clean))
            ww = f_hl.measureText(w)
            pad = 22.0 if is_hl else 0.0
            parts.append((w, ww, is_hl, pad))
            tot_w += ww + pad * 2 + (space_w if idx > 0 else 0.0)

        x = (W - tot_w) / 2.0
        for idx, (w, ww, is_hl, pad) in enumerate(parts):
            if idx > 0:
                x += space_w
            if is_hl:
                pill = skia.Rect.MakeXYWH(x, y - 66, ww + pad * 2, 82)
                canvas.drawRoundRect(pill, 14, 14, skia.Paint(Color=_col(th["highlight"], alpha), AntiAlias=True))
                canvas.drawString(w, x + pad, y, f_hl, skia.Paint(Color=_col((15, 23, 42), alpha), AntiAlias=True))
                x += ww + pad * 2
            else:
                if not th["is_light"]:
                    canvas.drawString(w, x, y + 4, f_hl, skia.Paint(Color=skia.Color(0, 0, 0, int(alpha * 0.45)), AntiAlias=True))
                canvas.drawString(w, x, y, f_hl, skia.Paint(Color=_col(th["ink"], alpha), AntiAlias=True))
                x += ww
        y += 92.0

    if subline:
        f_sub = skia.Font(fonts["serif"] if is_mood else fonts["bold"], 30 if is_mood else 33)
        for sl in _wrap_text(subline, f_sub, W - 160, max_lines=2):
            _draw_centered_text(canvas, sl, W * 0.5, y + 10, f_sub, _col(th["muted"], int(alpha * 0.9)))
            y += 42.0


def _draw_hero_widget(canvas, beat: dict, t: float, local_t: float, span: float, th: dict, fonts: dict, images: dict, dm_kw: str):
    v = beat.get("visual") or {"type": "hero_stat", "value": "100%", "label": beat.get("headline", "")}
    vt = v.get("type", "hero_stat")
    ent = _ease_out_quart(local_t / 0.34)
    drift_y = math.sin(local_t * 1.9) * 6.0

    canvas.save()
    canvas.translate(0, (1.0 - ent) * 58.0 + drift_y)

    if vt == "vs_split":
        w_box, h_box, gap = 442.0, 520.0, 28.0
        x0 = (W - (w_box * 2 + gap)) / 2.0
        y0 = 640.0
        boxes = [
            (x0, v.get("left_tag", "OLD WAY"), v.get("left_val", "$$$"), v.get("left_desc", ""), (239, 68, 68), True),
            (x0 + w_box + gap, v.get("right_tag", "SMART WAY"), v.get("right_val", "FREE"), v.get("right_desc", ""), th["accent"], False),
        ]
        f_tag = skia.Font(fonts["bold"], 25)
        f_val = skia.Font(fonts["display"], 74)
        f_desc = skia.Font(fonts["bold"], 30)
        for bx, tag, val, desc, badge_rgb, is_left in boxes:
            rect = skia.Rect.MakeXYWH(bx, y0, w_box, h_box)
            _draw_card(canvas, rect, th, 26)
            tw = f_tag.measureText(str(tag).upper()) + 40
            trect = skia.Rect.MakeXYWH(bx + (w_box - tw) / 2, y0 + 44, tw, 46)
            canvas.drawRoundRect(trect, 23, 23, skia.Paint(Color=_col(badge_rgb, 255), AntiAlias=True))
            _draw_centered_text(canvas, str(tag).upper(), bx + w_box / 2, y0 + 76, f_tag, skia.Color(255, 255, 255, 255))

            # Fit value dynamically
            val_s = str(val)
            fv = f_val
            if fv.measureText(val_s) > w_box - 40:
                fv = skia.Font(fonts["display"], 54)
            _draw_centered_text(canvas, val_s, bx + w_box / 2, y0 + 225, fv, _col(badge_rgb, 255))

            # Animated strike-through on left "bad" value after 0.35s
            if is_left and local_t > 0.32:
                sp = _ease_out_cubic((local_t - 0.32) / 0.25)
                sx1, sx2 = bx + 66, bx + 66 + (w_box - 132) * sp
                canvas.drawLine(
                    sx1, y0 + 206, sx2, y0 + 188,
                    skia.Paint(Color=skia.Color(239, 68, 68, 220), AntiAlias=True, StrokeWidth=9.0, StrokeCap=skia.Paint.kRound_Cap),
                )

            dy = y0 + 315
            for dl in _wrap_text(str(desc), f_desc, w_box - 56, max_lines=3):
                _draw_centered_text(canvas, dl, bx + w_box / 2, dy, f_desc, _col(th["ink"], 240))
                dy += 42

    elif vt == "steps_card":
        items = (v.get("items") or [])[:3]
        x0, w_row, h_row, gap = 90.0, 900.0, 172.0, 26.0
        y0 = 600.0
        f_num = skia.Font(fonts["display"], 44)
        f_title = skia.Font(fonts["bold"], 36)
        f_sub = skia.Font(fonts["regular"], 27)
        for idx, it in enumerate(items):
            p_st = _ease_out_cubic((local_t - (0.08 + idx * 0.42)) / 0.28)
            slide_x = (1.0 - p_st) * 75.0
            ry = y0 + idx * (h_row + gap)
            rect = skia.Rect.MakeXYWH(x0 + slide_x, ry, w_row, h_row)
            _draw_card(canvas, rect, th, 22)

            badge_rgb = th["highlight"] if idx == 2 else th["accent"]
            num_ink = (15, 23, 42) if idx == 2 else (255, 255, 255)
            nrect = skia.Rect.MakeXYWH(rect.fLeft + 28, ry + 42, 86, 86)
            canvas.drawRoundRect(nrect, 18, 18, skia.Paint(Color=_col(badge_rgb, 255), AntiAlias=True))
            _draw_centered_text(canvas, f"0{idx + 1}", nrect.centerX(), ry + 101, f_num, _col(num_ink, 255))

            title_s = it.get("title", str(it)) if isinstance(it, dict) else str(it)
            sub_s = it.get("sub", "") if isinstance(it, dict) else ""
            tl = _wrap_text(title_s, f_title, w_row - 165, max_lines=2)
            ty = ry + (74 if sub_s else 96)
            for line in tl:
                canvas.drawString(line, rect.fLeft + 142, ty, f_title, skia.Paint(Color=_col(th["ink"], 255), AntiAlias=True))
                ty += 42
            if sub_s:
                sl = _wrap_text(sub_s, f_sub, w_row - 165, max_lines=1)
                if sl:
                    canvas.drawString(sl[0], rect.fLeft + 142, ty + 2, f_sub, skia.Paint(Color=_col(th["muted"], 230), AntiAlias=True))

    elif vt == "browser_cam":
        # 2.5D video-shotcraft PageCam browser window with real 2x website capture
        rect = skia.Rect.MakeXYWH(76, 560, 928, 650)
        prog = _ease_in_out(local_t / max(0.5, span))
        tilt_deg = -2.2 + 4.0 * prog
        canvas.save()
        canvas.translate(rect.centerX(), rect.centerY())
        canvas.rotate(tilt_deg)
        canvas.translate(-rect.centerX(), -rect.centerY())

        _draw_card(canvas, rect, th, 24)
        # Browser header bar
        top_rect = skia.Rect.MakeXYWH(rect.fLeft, rect.fTop, rect.width(), 58)
        canvas.save()
        canvas.clipRRect(skia.RRect.MakeRectXY(rect, 24, 24), doAntiAlias=True)
        canvas.drawRect(top_rect, skia.Paint(Color=_col((226, 232, 240) if th["is_light"] else (15, 23, 42), 255)))
        for di, dc in enumerate(((239, 68, 68), (245, 158, 11), (16, 185, 129))):
            canvas.drawCircle(rect.fLeft + 30 + di * 28, rect.fTop + 29, 8.5, skia.Paint(Color=_col(dc, 255), AntiAlias=True))
        url_rect = skia.Rect.MakeXYWH(rect.fLeft + 126, rect.fTop + 12, rect.width() - 154, 34)
        canvas.drawRoundRect(url_rect, 10, 10, skia.Paint(Color=_col((255, 255, 255) if th["is_light"] else (30, 41, 59), 255), AntiAlias=True))
        f_url = skia.Font(fonts["mono"], 20)
        canvas.drawString(str(v.get("url", "https://aistudio.google.com"))[:46], url_rect.fLeft + 16, url_rect.fTop + 24, f_url, skia.Paint(Color=_col(th["ink"], 230), AntiAlias=True))

        body_rect = skia.Rect.MakeXYWH(rect.fLeft, rect.fTop + 58, rect.width(), rect.height() - 58)
        img_key = v.get("image_path", "")
        sk_img = images.get(img_key)
        if sk_img is not None:
            # Smooth PageCam Ken Burns zoom & subtle pan across the real 2x webpage capture!
            iw, ih = sk_img.width(), sk_img.height()
            zoom = 1.06 + 0.14 * prog
            scale = max(body_rect.width() / iw, body_rect.height() / ih) * zoom
            dw, dh = iw * scale, ih * scale
            ox = body_rect.centerX() - dw / 2.0 + (0.5 - prog) * 40.0
            oy = body_rect.fTop - (dh - body_rect.height()) * (0.25 + 0.35 * prog)
            canvas.save()
            canvas.clipRect(body_rect)
            canvas.drawImageRect(sk_img, skia.Rect.MakeXYWH(ox, oy, dw, dh))
            canvas.restore()
        else:
            # Crisp dark terminal code mockup fallback
            canvas.drawRect(body_rect, skia.Paint(Color=skia.Color(15, 23, 42, 255)))
            f_badge = skia.Font(fonts["bold"], 28)
            f_code = skia.Font(fonts["mono"], 34)
            f_cap = skia.Font(fonts["bold"], 28)
            canvas.drawString(str(v.get("badge", "LIVE WORKFLOW")).upper(), body_rect.fLeft + 46, body_rect.fTop + 120, f_badge, skia.Paint(Color=_col(th["highlight"], 255), AntiAlias=True))
            cy = body_rect.fTop + 205
            for cl in _wrap_text(str(v.get("code", "$ gemini --free")), f_code, body_rect.width() - 92, max_lines=3):
                canvas.drawString(cl, body_rect.fLeft + 46, cy, f_code, skia.Paint(Color=skia.Color(248, 250, 252, 255), AntiAlias=True))
                cy += 50
            canvas.drawString(str(v.get("caption", "")), body_rect.fLeft + 46, body_rect.fBottom - 70, f_cap, skia.Paint(Color=skia.Color(148, 163, 184, 255), AntiAlias=True))
        canvas.restore()
        canvas.restore()

    elif vt == "archival_photo":
        # Full-bleed photography is rendered in background layer; add crisp optional animated accent stamp above captions
        sk_img = images.get(v.get("image_path", ""))
        if sk_img is not None:
            stamp_txt = str(v.get("stamp", "")).strip().upper()
            if stamp_txt and local_t >= 0.22:
                s_p = _ease_out_quart((local_t - 0.22) / 0.16)
                s_scale = 1.9 - 0.9 * s_p
                f_st = skia.Font(fonts["display"], 30)
                sw = f_st.measureText(stamp_txt) + 38
                sx, sy = W - sw - 64.0, 1270.0
                canvas.save()
                canvas.translate(sx + sw / 2, sy + 28)
                canvas.rotate(-6.0)
                canvas.scale(s_scale, s_scale)
                canvas.translate(-(sx + sw / 2), -(sy + 28))
                srect = skia.Rect.MakeXYWH(sx, sy, sw, 54)
                canvas.drawRoundRect(srect, 10, 10, skia.Paint(Color=skia.Color(15, 23, 42, 220), AntiAlias=True))
                canvas.drawRoundRect(srect, 10, 10, skia.Paint(Color=_col(th["highlight"], 255), AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=4.0))
                _draw_centered_text(canvas, stamp_txt, srect.centerX(), sy + 38, f_st, _col(th["highlight"], 255))
                canvas.restore()
            cap_txt = str(v.get("caption", "")).strip()
            if cap_txt:
                f_cap = skia.Font(fonts["bold"], 28)
                cw = min(W - 140.0, f_cap.measureText(cap_txt[:34]) + 44.0)
                crect = skia.Rect.MakeXYWH(64.0, 1272.0, cw, 50.0)
                canvas.drawRoundRect(crect, 25, 25, skia.Paint(Color=skia.Color(15, 23, 42, 200), AntiAlias=True))
                canvas.drawString(cap_txt[:34], 86.0, 1306.0, f_cap, skia.Paint(Color=skia.Color(248, 250, 252, 240), AntiAlias=True))
        else:
            rect = skia.Rect.MakeXYWH(105, 560, 870, 660)
            _draw_3d_viewport(canvas, rect, t, v.get("mesh", "helix"), str(v.get("caption", "EVIDENCE")), th, fonts)

    elif vt == "mesh_3d":
        rect = skia.Rect.MakeXYWH(105, 560, 870, 660)
        _draw_3d_viewport(canvas, rect, t, str(v.get("mesh", "turbine")), str(v.get("label", "3D MODEL")), th, fonts)

    elif vt == "bar_chart":
        rect = skia.Rect.MakeXYWH(90, 600, 900, 560)
        _draw_card(canvas, rect, th, 28)
        bars = (v.get("bars") or [{"label": "Before", "val": "1x", "pct": 25}, {"label": "After", "val": "10x", "pct": 95}])[:4]
        n = len(bars)
        col_w = (rect.width() - 96) / max(1, n)
        base_y = rect.fBottom - 84
        max_h = 335.0
        f_val = skia.Font(fonts["display"], 40)
        f_lbl = skia.Font(fonts["bold"], 26)
        for i, b in enumerate(bars):
            bp = _ease_out_cubic((local_t - i * 0.14) / 0.45)
            pct = _clamp(float(b.get("pct", 50)), 12.0, 100.0) / 100.0
            bh = max(24.0, max_h * pct * bp)
            bx = rect.fLeft + 48 + i * col_w + col_w * 0.16
            bw = min(150.0, col_w * 0.68)
            b_rgb = th["accent"] if i == n - 1 else th["highlight"]
            brect = skia.Rect.MakeXYWH(bx, base_y - bh, bw, bh)
            canvas.drawRoundRect(brect, 16, 16, skia.Paint(Color=_col(b_rgb, 255), AntiAlias=True))
            _draw_centered_text(canvas, str(b.get("val", "")), bx + bw / 2, base_y - bh - 16, f_val, _col(b_rgb if i == n - 1 else th["ink"], 255))
            _draw_centered_text(canvas, str(b.get("label", ""))[:14], bx + bw / 2, base_y + 42, f_lbl, _col(th["ink"], 240))

    elif vt == "dm_cta":
        rect = skia.Rect.MakeXYWH(95, 620, 890, 515)
        _draw_card(canvas, rect, th, 30)
        f_b = skia.Font(fonts["bold"], 33)
        f_t = skia.Font(fonts["display"], 68)
        f_kw = skia.Font(fonts["bold"], 44)
        f_btn = skia.Font(fonts["bold"], 32)
        f_sub = skia.Font(fonts["bold"], 29)

        _draw_centered_text(canvas, str(v.get("badge", "FREE 4-PAGE PDF KIT")).upper(), rect.centerX(), rect.fTop + 82, f_b, _col(th["accent"], 255))
        _draw_centered_text(canvas, str(v.get("title", f"COMMENT {dm_kw}")).upper(), rect.centerX(), rect.fTop + 178, f_t, _col(th["ink"], 255))

        # Typing comment input box + animated POST squash button (motionmaxxing Law 12)
        in_rect = skia.Rect.MakeXYWH(rect.fLeft + 54, rect.fTop + 238, rect.width() - 108, 114)
        in_bg = (241, 245, 249) if th["is_light"] else (11, 17, 32)
        canvas.drawRoundRect(in_rect, 22, 22, skia.Paint(Color=_col(in_bg, 255), AntiAlias=True))
        canvas.drawRoundRect(in_rect, 22, 22, skia.Paint(Color=_col(th["accent"], 255), AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=4.5))

        kw = str(v.get("keyword", dm_kw)).upper()
        n_chars = min(len(kw), int(_clamp((local_t - 0.16) / 0.11, 0, len(kw) + 1)))
        caret = "|" if int(t * 3) % 2 == 0 else ""
        canvas.drawString(kw[:n_chars] + caret, in_rect.fLeft + 34, in_rect.fTop + 72, f_kw, skia.Paint(Color=_col(th["ink"], 255), AntiAlias=True))

        # POST button squashes cleanly right after typing finishes
        press_t = 0.16 + len(kw) * 0.11 + 0.12
        btn_scale = 0.90 if (press_t <= local_t <= press_t + 0.14) else 1.0
        btn_w, btn_h = 172 * btn_scale, 74 * btn_scale
        btn_cx, btn_cy = in_rect.fRight - 108, in_rect.centerY()
        brect = skia.Rect.MakeXYWH(btn_cx - btn_w / 2, btn_cy - btn_h / 2, btn_w, btn_h)
        canvas.drawRoundRect(brect, 16, 16, skia.Paint(Color=_col(th["accent"], 255), AntiAlias=True))
        _draw_centered_text(canvas, "POST", btn_cx, btn_cy + 12, f_btn, skia.Color(255, 255, 255, 255))

        _draw_centered_text(canvas, str(v.get("sub", "Instant PDF Link in DM + Pinned Comment")), rect.centerX(), rect.fBottom - 56, f_sub, _col(th["muted"], 240))

    else:
        # hero_stat: giant animated kinetic number counter
        rect = skia.Rect.MakeXYWH(90, 650, 900, 450)
        _draw_card(canvas, rect, th, 28)
        raw_val = str(v.get("value", "100%"))
        disp_val = raw_val
        m = re.match(r"^([^0-9]*)([0-9][0-9,.]*)(.*)$", raw_val)
        if m and local_t < 0.72:
            try:
                num = float(m.group(2).replace(",", ""))
                if num > 0:
                    cur_n = int(round(num * _ease_out_cubic(local_t / 0.62)))
                    disp_val = f"{m.group(1)}{cur_n:,}{m.group(3)}"
            except ValueError:
                pass
        f_num = skia.Font(fonts["display"], 162)
        if f_num.measureText(disp_val) > 810:
            f_num = skia.Font(fonts["display"], 114)
        _draw_centered_text(canvas, disp_val, rect.centerX(), rect.fTop + 255, f_num, _col(th["accent"], 255))

        f_lbl = skia.Font(fonts["bold"], 38)
        ly = rect.fTop + 345
        for line in _wrap_text(str(v.get("label", beat.get("headline", ""))), f_lbl, 810, max_lines=2):
            _draw_centered_text(canvas, line, rect.centerX(), ly, f_lbl, _col(th["ink"], 245))
            ly += 48

    canvas.restore()


# ------------------------------------------------------------------ Captions (Safe Zone Bold Kinetic Pop)
def _draw_fullbleed_photo_bg(canvas, sk_img, v: dict, local_t: float, span: float, beat_idx: int, th: dict, fonts: dict):
    """Edge-to-edge 1080x1920 Ken Burns cinematic frame with top & bottom contrast scrims."""
    prog = _clamp(local_t / max(0.4, span), 0.0, 1.0)
    zoom = 1.04 + 0.12 * _ease_in_out(prog)
    pan_dir = 1.0 if beat_idx % 2 == 0 else -1.0
    iw, ih = max(1, sk_img.width()), max(1, sk_img.height())
    scale = max(W / float(iw), H / float(ih)) * zoom
    dw, dh = iw * scale, ih * scale
    ox = (W - dw) * 0.5 + pan_dir * (prog - 0.5) * 70.0
    oy = (H - dh) * 0.44 - prog * 28.0
    canvas.drawImageRect(sk_img, skia.Rect.MakeXYWH(ox, oy, dw, dh))

    # Top gradient scrim (protects headline legibility)
    top_sh = skia.GradientShader.MakeLinear(
        points=[(0.0, 0.0), (0.0, 660.0)],
        colors=[skia.Color(8, 12, 22, 245), skia.Color(8, 12, 22, 185), skia.Color(8, 12, 22, 0)],
        positions=[0.0, 0.58, 1.0],
    )
    canvas.drawRect(skia.Rect.MakeXYWH(0, 0, W, 660), skia.Paint(Shader=top_sh))

    # Bottom gradient scrim (protects pop captions & safe zone)
    bot_sh = skia.GradientShader.MakeLinear(
        points=[(0.0, 1140.0), (0.0, float(H))],
        colors=[skia.Color(8, 12, 22, 0), skia.Color(8, 12, 22, 185), skia.Color(8, 12, 22, 245)],
        positions=[0.0, 0.45, 1.0],
    )
    canvas.drawRect(skia.Rect.MakeXYWH(0, 1140, W, H - 1140), skia.Paint(Shader=bot_sh))

    raw_credit = v.get("credit")
    if raw_credit is None:
        raw_credit = "Wikimedia Commons"
    credit_clean = re.sub(r"[^\x20-\x7E]+", " ", str(raw_credit).split(".mw-")[0])
    credit = re.sub(r"\s+", " ", credit_clean).strip()[:28]
    if credit:
        f_cr = skia.Font(fonts["regular"], 19)
        cw = f_cr.measureText(credit) + 24.0
        canvas.drawRoundRect(
            skia.Rect.MakeXYWH(W - cw - 36.0, 44.0, cw, 34.0), 17, 17,
            skia.Paint(Color=skia.Color(0, 0, 0, 140), AntiAlias=True),
        )
        canvas.drawString(credit, W - cw - 24.0, 67.0, f_cr, skia.Paint(Color=skia.Color(226, 232, 240, 210), AntiAlias=True))


def _draw_caption(canvas, t: float, chunks: list[dict], th: dict, fonts: dict, style: str = ""):
    active = None
    for c in chunks:
        if c["start"] <= t < c["end"]:
            active = c
            break
    if not active:
        return
    words = active["text"].split()
    if not words:
        return
    is_mood = style == "cinema_mood_story"
    local = _clamp((t - active["start"]) / max(0.12, active["end"] - active["start"]), 0.0, 1.0)
    pop = (0.97 + 0.03 * _ease_out_cubic((t - active["start"]) / 0.14)) if is_mood else (0.88 + 0.14 * _ease_out_cubic((t - active["start"]) / 0.11))
    active_idx = min(len(words) - 1, int(local * len(words)))

    cap_tf = fonts["serif"] if is_mood else fonts["display"]
    f_cap = skia.Font(cap_tf, 54 if is_mood else 64)
    sp_w = f_cap.measureText(" ")
    tot_w = sum(f_cap.measureText(w) for w in words) + sp_w * max(0, len(words) - 1)
    if tot_w > W - 180:
        f_cap = skia.Font(cap_tf, 46 if is_mood else 52)
        sp_w = f_cap.measureText(" ")
        tot_w = sum(f_cap.measureText(w) for w in words) + sp_w * max(0, len(words) - 1)

    cy = 1475.0  # Clean center-lower safe zone (>= 260px above Shorts/Reels UI buttons)
    canvas.save()
    canvas.translate(W * 0.5, cy)
    canvas.scale(pop, pop)
    canvas.translate(-W * 0.5, -cy)

    stroke_p = skia.Paint(
        Color=skia.Color(0, 0, 0, 235 if is_mood else 245),
        AntiAlias=True,
        Style=skia.Paint.kStroke_Style,
        StrokeWidth=7.5 if is_mood else 10.5,
        StrokeJoin=skia.Paint.kRound_Join,
    )
    shadow_p = skia.Paint(Color=skia.Color(0, 0, 0, 165), AntiAlias=True)

    x = (W - tot_w) / 2.0
    baseline = cy + 20.0
    for idx, w in enumerate(words):
        ww = f_cap.measureText(w)
        is_act = idx == active_idx
        col = (
            (skia.Color(252, 211, 77, 255) if is_mood else skia.Color(250, 204, 21, 255))
            if is_act
            else skia.Color(248, 250, 252, 255)
        )
        if is_act:
            canvas.save()
            canvas.translate(x + ww * 0.5, cy)
            act_sc = 1.04 if is_mood else 1.10
            canvas.scale(act_sc, act_sc)
            canvas.translate(-(x + ww * 0.5), -cy)
            canvas.drawString(w, x, baseline + 6.0, f_cap, shadow_p)
            canvas.drawString(w, x, baseline, f_cap, stroke_p)
            canvas.drawString(w, x, baseline, f_cap, skia.Paint(Color=col, AntiAlias=True))
            canvas.restore()
        else:
            canvas.drawString(w, x, baseline + 5.0, f_cap, shadow_p)
            canvas.drawString(w, x, baseline, f_cap, stroke_p)
            canvas.drawString(w, x, baseline, f_cap, skia.Paint(Color=col, AntiAlias=True))
        x += ww + sp_w

    canvas.restore()


# ------------------------------------------------------------------ Parallel Segment Worker
def _render_segment_worker(args: tuple) -> str:
    spec, seg_mp4, start_f, end_f, fps, cover_frame_idx, cover_out = args
    seg_mp4 = Path(seg_mp4)
    fonts = _load_fonts()
    # Preload referenced local images (real web captures & Wikimedia archival photos)
    images: dict[str, skia.Image] = {}
    for b in spec["beats"]:
        ip = (b.get("visual") or {}).get("image_path", "")
        if ip and ip not in images and Path(ip).exists():
            try:
                images[ip] = skia.Image.open(str(ip))
            except Exception:
                pass

    # Explicit kRGBA_8888_ColorType guarantees identical true RGB colors on BOTH Windows and Linux!
    info = skia.ImageInfo.Make(W, H, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType)
    surf = skia.Surface.MakeRaster(info)
    palette = spec["palette"]
    style = spec["short_style"]
    dm_kw = spec.get("dm_keyword", "AI")
    beats = spec["beats"]
    chunks = spec.get("caption_chunks", [])

    use_4k = os.getenv("HARMIS_4K_UHD", "1") != "0"
    if use_4k and sys.platform == "win32":
        try:
            import ctypes

            class _MS(ctypes.Structure):
                _fields_ = [
                    ("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
                ]

            _m = _MS(); _m.dwLength = ctypes.sizeof(_MS)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(_m)) and (_m.ullAvailPageFile / (1024 ** 3)) < 2.8:
                use_4k = False
        except Exception:
            pass
    series_badge = str(spec.get("series_badge", "")).strip()
    total_dur_est = max(1.0, float(beats[-1]["end"])) if beats else 25.0
    raw_buf = bytearray(W * H * 4)

    raw_lut = str(spec.get("lut_path") or "").strip()
    lut_file = Path(raw_lut) if raw_lut and Path(raw_lut).exists() else None
    lut_vf = ""
    if lut_file is not None:
        from .cinema_visuals import build_cinema_grade_vf
        lut_vf = build_cinema_grade_vf(lut_file, grain_strength=3)

    def _pipe_frames(target_mp4: Path, upscale_inline: bool) -> None:
        vf_parts: list[str] = []
        # Apply .cube LUT at 1080x1920 BEFORE 4K Lanczos upscale (4x faster on CPU with identical look!)
        if lut_vf and (upscale_inline or not use_4k):
            vf_parts.append(lut_vf)
        if upscale_inline:
            vf_parts.append("scale=2160:3840:flags=lanczos,unsharp=5:5:0.45:5:5:0.0")
        vf_args = (
            ["-vf", ",".join(vf_parts), "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709"]
            if vf_parts
            else []
        )
        err_log = target_mp4.with_suffix(".ffmpeg.log")
        target_mp4.unlink(missing_ok=True)
        log_fp = open(err_log, "w", encoding="utf-8", errors="replace")
        proc = subprocess.Popen(
            [
                "ffmpeg", "-y", "-v", "error",
                "-f", "rawvideo", "-vcodec", "rawvideo",
                "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(fps),
                "-i", "pipe:0",
                *vf_args,
                "-c:v", "libx264", "-preset", "veryfast", "-rc-lookahead", "4", "-refs", "2", "-bf", "2", "-threads", "1",
                "-crf", "20" if upscale_inline else ("16" if use_4k else "19"),
                "-maxrate", "16M" if upscale_inline else ("12M" if use_4k else "8M"),
                "-bufsize", "18M" if upscale_inline else "16M",
                "-pix_fmt", "yuv420p",
                str(target_mp4),
            ],
            stdin=subprocess.PIPE,
            stderr=log_fp,
        )
        assert proc.stdin is not None
        rc = -1
        try:
            for f in range(start_f, end_f):
                t = f / float(fps)
                beat_idx = len(beats) - 1
                beat = beats[-1]
                for idx_b, b in enumerate(beats):
                    if b["start"] <= t < b["end"]:
                        beat_idx = idx_b
                        beat = b
                        break
                b_vis = beat.get("visual") or {}
                photo_img = images.get(b_vis.get("image_path", "")) if b_vis.get("type") == "archival_photo" else None
                b_canvas = beat.get("canvas", "dark")
                is_light = (
                    False if photo_img is not None
                    else (
                        b_canvas == "light"
                        or (style == "blueprint_keynote" and b_canvas != "dark")
                        or (style == "paper_3d" and b_canvas != "dark")
                        or (style == "motionmaxxing_biz" and b_canvas != "dark")
                    )
                )
                th = _resolve_theme(palette, style, is_light)
                local_t = max(0.0, t - beat["start"])
                span = max(0.45, beat["end"] - beat["start"])
                ent = _ease_out_quart(local_t / 0.22)

                # Alternating directional power4 camera transitions + Ken Burns push
                trans_mode = str(beat.get("transition") or ("zoom_through", "whip_left", "whip_right", "flash_impact")[beat_idx % 4]).lower()
                tp = _ease_out_quart(local_t / 0.22)
                trans_x = 0.0
                if trans_mode == "whip_left":
                    trans_x = (1.0 - tp) * 145.0
                    whip_zoom = 1.05 - 0.05 * tp
                elif trans_mode == "whip_right":
                    trans_x = -(1.0 - tp) * 145.0
                    whip_zoom = 1.05 - 0.05 * tp
                elif trans_mode == "zoom_through":
                    whip_zoom = 1.24 - 0.24 * tp
                else:
                    whip_zoom = 1.15 - 0.15 * tp
                push_zoom = 0.05 * _clamp(local_t / span, 0.0, 1.0)
                micro_punch = 0.045 * _ease_out_cubic((local_t - span * 0.70) / 0.12) if local_t >= span * 0.70 else 0.0
                cam_scale = whip_zoom + push_zoom + micro_punch
                shake_x, shake_y = 0.0, 0.0
                if (beat_idx == 0 or trans_mode == "flash_impact" or str(beat.get("sfx", "")).lower() in ("impact", "riser_drop")) and local_t < 0.22:
                    damp = math.exp(-local_t * 17.0)
                    shake_x = math.sin(local_t * 58.0) * 14.0 * damp
                    shake_y = math.cos(local_t * 49.0) * 10.0 * damp

                c = surf.getCanvas()
                if photo_img is not None:
                    c.drawPaint(skia.Paint(Color=skia.Color(8, 12, 22, 255)))
                    c.save()
                    c.translate(W * 0.5 + shake_x + trans_x, H * 0.5 + shake_y)
                    c.scale(cam_scale, cam_scale)
                    c.translate(-W * 0.5, -H * 0.5)
                    _draw_fullbleed_photo_bg(c, photo_img, b_vis, local_t, span, beat_idx, th, fonts)
                    c.restore()
                else:
                    _draw_world_bg(c, t, style, b_canvas, th)

                c.save()
                c.translate(W * 0.5 + shake_x + trans_x, H * 0.5 + shake_y)
                c.scale(cam_scale, cam_scale)
                c.translate(-W * 0.5, -H * 0.5)
                _draw_headline(c, beat, th, fonts, ent, style)
                _draw_hero_widget(c, beat, t, local_t, span, th, fonts, images, dm_kw)
                c.restore()

                # Top-left Series / Breaking / Comedy Mode Pill (if set on spec or beat; hidden in cinema_mood_story)
                top_tag = "" if style == "cinema_mood_story" else str(beat.get("top_badge") or series_badge).strip().upper()
                if top_tag:
                    f_top = skia.Font(fonts["display"], 25)
                    tw_t = f_top.measureText(top_tag) + 42.0
                    trect = skia.Rect.MakeXYWH(48.0, 44.0, tw_t, 46.0)
                    c.drawRoundRect(trect, 23, 23, skia.Paint(Color=_col(th["accent"], 238), AntiAlias=True))
                    c.drawString(top_tag, 69.0, 76.0, f_top, skia.Paint(Color=skia.Color(255, 255, 255, 255), AntiAlias=True))

                # Render mid-beat overlay pill ONLY when beat explicitly specifies overlay_tag (zero generic slop)
                vtype_cur = (beat.get("visual") or {}).get("type", "")
                custom_ov = "" if style == "cinema_mood_story" else str(beat.get("overlay_tag", "")).strip().upper()
                mid_trig = span * 0.42
                if custom_ov and span > 1.15 and local_t >= mid_trig and vtype_cur != "dm_cta":
                    mp = _clamp((local_t - mid_trig) / 0.14, 0.0, 1.0)
                    m_scale = 1.24 - 0.24 * _ease_out_cubic(mp)
                    f_mid = skia.Font(fonts["display"], 28)
                    mw = f_mid.measureText(custom_ov) + 52.0
                    my = 1345.0
                    c.save()
                    c.translate(W * 0.5, my)
                    c.scale(m_scale, m_scale)
                    c.translate(-W * 0.5, -my)
                    mrect = skia.Rect.MakeXYWH((W - mw) / 2.0, my - 25.0, mw, 50.0)
                    c.drawRoundRect(mrect, 25, 25, skia.Paint(Color=_col(th["highlight"], int(245 * mp)), AntiAlias=True))
                    c.drawString(
                        custom_ov, (W - mw) / 2.0 + 26.0, my + 10.0, f_mid,
                        skia.Paint(Color=skia.Color(15, 23, 42, int(255 * mp)), AntiAlias=True),
                    )
                    c.restore()

                _draw_caption(c, t, chunks, th, fonts, style=style)

                # Crisp 2-frame optical cut flash + top retention progress bar
                if beat_idx > 0 and local_t < 0.065:
                    fl_a = int(52.0 * (1.0 - local_t / 0.065))
                    c.drawRect(skia.Rect.MakeXYWH(0, 0, W, H), skia.Paint(Color=skia.Color(255, 255, 255, fl_a)))

                prog_w = W * _clamp(t / total_dur_est, 0.0, 1.0)
                c.drawRect(skia.Rect.MakeXYWH(0, 0, W, 9), skia.Paint(Color=skia.Color(0, 0, 0, 110)))
                c.drawRect(skia.Rect.MakeXYWH(0, 0, prog_w, 9), skia.Paint(Color=_col(th["highlight"], 245)))

                if cover_out and f == cover_frame_idx:
                    surf.makeImageSnapshot().save(str(cover_out), skia.kJPEG, 92)

                surf.readPixels(info, raw_buf, W * 4, 0, 0)
                proc.stdin.write(raw_buf)
        finally:
            try:
                proc.stdin.close()
            except Exception:
                pass
            rc = proc.wait()
            log_fp.close()
        if rc != 0:
            tail = err_log.read_text(encoding="utf-8", errors="replace")[-800:] if err_log.exists() else ""
            target_mp4.unlink(missing_ok=True)
            raise RuntimeError(f"FFmpeg segment encode failed (rc={rc}) for {target_mp4}: {tail}")
        err_log.unlink(missing_ok=True)

    try:
        _pipe_frames(seg_mp4, upscale_inline=use_4k)
    except (BrokenPipeError, OSError, RuntimeError) as exc:
        if not use_4k:
            raise
        print(f"[skia_shorts] Inline 4K pipe fallback to 2-stage low-RAM upscale: {exc}", flush=True)
        seg_mp4.unlink(missing_ok=True)
        seg_mp4.with_suffix(".ffmpeg.log").unlink(missing_ok=True)
        seg_1080 = seg_mp4.with_name(seg_mp4.stem + "_1080.mp4")
        _pipe_frames(seg_1080, upscale_inline=False)
        del surf, raw_buf
        images.clear()
        up_log = seg_mp4.with_suffix(".upscale.log")
        up_vf = "scale=2160:3840:flags=lanczos,unsharp=5:5:0.45:5:5:0.0" + (f",{lut_vf}" if lut_vf else "")
        with open(up_log, "w", encoding="utf-8", errors="replace") as ulog:
            up = subprocess.run(
                [
                    "ffmpeg", "-y", "-v", "error", "-i", str(seg_1080),
                    "-vf", up_vf,
                    "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                    "-c:v", "libx264", "-preset", "veryfast", "-rc-lookahead", "4", "-refs", "2", "-bf", "2", "-threads", "1",
                    "-crf", "20", "-maxrate", "16M", "-bufsize", "18M", "-pix_fmt", "yuv420p",
                    str(seg_mp4),
                ],
                stderr=ulog,
            )
        seg_1080.unlink(missing_ok=True)
        if up.returncode != 0:
            tail = up_log.read_text(encoding="utf-8", errors="replace")[-800:] if up_log.exists() else ""
            seg_mp4.unlink(missing_ok=True)
            raise RuntimeError(f"FFmpeg 2-stage 4K upscale failed (rc={up.returncode}) for {seg_mp4}: {tail}")
        up_log.unlink(missing_ok=True)
    return str(seg_mp4)


def render_short_skia(
    spec: dict,
    audio_path: Path,
    out_mp4: Path,
    cover_out: Path,
    total_dur: float,
    fps: int = 30,
    workers: int = 6,
) -> Path:
    """Render full 1080x1920 30fps Short directly from Skia C++ into FFmpeg (parallel segments + lossless mux)."""
    work_dir = out_mp4.parent
    seg_dir = work_dir / "_segs"
    if seg_dir.exists():
        shutil.rmtree(seg_dir)
    seg_dir.mkdir(parents=True)

    total_frames = max(30, int(math.ceil(total_dur * fps)))
    n_workers = max(1, min(workers, os.cpu_count() or 4, 6))
    if sys.platform == "win32":
        try:
            import ctypes

            class _MemStatus(ctypes.Structure):
                _fields_ = [
                    ("dwLength", ctypes.c_ulong),
                    ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong),
                    ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong),
                    ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong),
                    ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
                ]

            ms = _MemStatus()
            ms.dwLength = ctypes.sizeof(_MemStatus)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(ms)):
                avail_pf_gb = ms.ullAvailPageFile / (1024 ** 3)
                avail_ram_gb = ms.ullAvailPhys / (1024 ** 3)
                # Keep 4K multi-worker RAM bounded on Windows so FFmpeg never hits Errno 22 pipe drop
                if avail_pf_gb < 3.5 or avail_ram_gb < 3.5 or os.getenv("HARMIS_4K_UHD", "1") != "0":
                    n_workers = 1
                else:
                    n_workers = max(1, min(n_workers, 2, int(max(1.0, (avail_pf_gb - 1.5) / 1.1))))
        except Exception:
            pass
    chunk = math.ceil(total_frames / n_workers)
    cover_frame = min(total_frames - 1, max(12, int(fps * 0.65)))

    tasks = []
    seg_paths: list[Path] = []
    for i in range(n_workers):
        sf = i * chunk
        ef = min(total_frames, (i + 1) * chunk)
        if sf < ef:
            sp = seg_dir / f"seg_{i:02d}.mp4"
            seg_paths.append(sp)
            c_out = str(cover_out) if (sf <= cover_frame < ef) else ""
            tasks.append((spec, str(sp), sf, ef, fps, cover_frame, c_out))

    if len(tasks) == 1:
        _render_segment_worker(tasks[0])
    else:
        with concurrent.futures.ProcessPoolExecutor(max_workers=len(tasks)) as pool:
            list(pool.map(_render_segment_worker, tasks))

    # Lossless concat + mux audio
    clist = seg_dir / "concat.txt"
    clist.write_text("".join(f"file '{p.resolve().as_posix()}'\n" for p in seg_paths), encoding="utf-8")
    r = subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error",
            "-f", "concat", "-safe", "0", "-i", str(clist),
            "-i", str(audio_path),
            "-c:v", "copy", "-c:a", "copy", "-shortest", "-movflags", "+faststart",
            str(out_mp4),
        ],
        capture_output=True, text=True,
    )
    shutil.rmtree(seg_dir, ignore_errors=True)
    if r.returncode != 0:
        raise RuntimeError(f"Final mux failed: {r.stderr[-1200:]}")
    return out_mp4

"""Custom Interactive & Data-Driven Skia Items extending `cinematic-skill`'s `engine.py`.

Adds senior-motion-designer visual items directly onto the continuous 4K Skia camera world:
  1. InteractiveQuizBoard — Live 3-2-1 circular countdown gauge, A/B/C options, clock ticks,
     and animated winner reveal + camera shake stamp!
  2. ComparisonMeter      — Smoothly animated multi-bar evidence proof meter with rolling values.
  3. TimelineRibbon       — Horizontal tactile chronology strip with glowing milestone nodes.
  4. BlueprintSchematic   — Technical cross-section / force-vector engineering plate drawn live.
  5. EditorialPlate       — High-craft archival visual plate with pin, thematic vector artwork,
     and bold caption tag (works 100% offline or paired with Wikimedia Commons photos).
"""
from __future__ import annotations

import math
import pathlib
import sys

import skia

# Resolve `cinematic-skill`'s engine.py from Project Harmis tools (self-contained for CI & local)
_REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
_ENGINE_DIR = _REPO_ROOT / "tools" / "cinematic-skill" / "skills" / "cinematic-film" / "scripts"
if not _ENGINE_DIR.exists():
    _ENGINE_DIR = pathlib.Path(r"d:\cinematic-skill\skills\cinematic-film\scripts")
if str(_ENGINE_DIR) not in sys.path:
    sys.path.insert(0, str(_ENGINE_DIR))

import engine as E  # noqa: E402


def _wrap_lines(res, text: str, max_w: float, size: float, font: str = "label") -> list[str]:
    words = (text or "").split()
    if not words:
        return []
    lines, cur = [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if E.text_width(res, trial, size, font) > max_w and cur:
            lines.append(cur)
            cur = w
        else:
            cur = trial
    if cur:
        lines.append(cur)
    return lines


class InteractiveQuizBoard(E.Item):
    """Interactive audience challenge board with 3-2-1 live countdown ring + winner reveal."""
    z = 35

    def __init__(
        self,
        x: float,
        y: float,
        w: float,
        question: str,
        options: list[str],
        correct_idx: int,
        t_in: float,
        t_reveal: float,
        t_out: float | None = None,
        accent: tuple[int, int, int] = (200, 38, 30),
        highlight: tuple[int, int, int] = (246, 206, 46),
        dark_mode: bool = True,
        sfx: bool = True,
    ):
        super().__init__(t_in, t_out, None, sfx)
        self.x, self.y, self.w = x, y, w
        self.h = w * 0.62
        self.question = question
        self.options = (options + ["Option A", "Option B", "Option C"])[:3]
        self.correct_idx = max(0, min(2, int(correct_idx)))
        self.t_reveal = max(t_in + 1.8, t_reveal)
        self.accent = accent
        self.highlight = highlight
        self.dark = dark_mode

    def bounds(self, res):
        r = max(self.w, self.h) * 0.85 + 300
        return skia.Rect.MakeLTRB(self.x - r, self.y - r, self.x + r, self.y + r)

    def cues(self):
        cd_dur = max(1.0, self.t_reveal - self.t_in - 0.5)
        return [
            ("pop", self.t_in, 0.85, {}),
            ("clock", self.t_in + 0.45, 0.75, {"dur": round(min(4.0, cd_dur), 2)}),
            ("stamp", self.t_reveal, 1.0, {}),
        ]

    def shakes(self):
        return [(self.t_reveal + 0.05, 14.0, 0.32)]

    def draw(self, c, res, t):
        u = E.ease_out_back(E.ramp(t, self.t_in, 0.45), 1.15)
        a = E.ramp(t, self.t_in, 0.16) * self.fade(t)
        if a <= 0:
            return
        W, H = self.w, self.h
        bg = (22, 26, 34) if self.dark else (248, 244, 236)
        card_bg = (34, 40, 52) if self.dark else (236, 230, 218)
        fg = (248, 246, 240) if self.dark else (28, 24, 20)
        muted = (165, 174, 188) if self.dark else (105, 96, 86)

        c.save()
        c.translate(self.x, self.y + (1 - u) * 90)
        s = 0.92 + 0.08 * u
        c.scale(s, s)

        rr = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-W / 2, -H / 2, W, H), 38, 38)
        c.drawRRect(rr.makeOffset(12, 28), E.paint((0, 0, 0), 0.52 * a, blur=42))
        c.drawRRect(rr, E.paint(bg, a))
        c.drawRRect(rr, E.paint(self.accent, 0.9 * a, stroke=8))

        # Top badge (auto-padded width so text never touches borders)
        badge_txt = "PAUSE & GUESS  •  COMMENT BELOW"
        badge_fs = H * 0.038
        badge_tw = E.text_width(res, badge_txt, badge_fs, "cond", 0.07)
        badge_w, badge_h = badge_tw + 84, H * 0.105
        bx, by = -W / 2 + 56, -H / 2 + 48
        c.drawRoundRect(skia.Rect.MakeXYWH(bx, by, badge_w, badge_h), 14, 14, E.paint(self.highlight, a))
        E.draw_text(
            c, res, badge_txt,
            bx + badge_w / 2, by + badge_h * 0.67, badge_fs, "cond", (18, 16, 14), a, 0.07, "center",
        )

        # Live 3-2-1 circular countdown ring (cleanly inset inside card frame)
        ring_cx, ring_cy, ring_r = W / 2 - 138, -H / 2 + 132, H * 0.088
        rem = max(0.0, self.t_reveal - t)
        total_cd = max(0.5, self.t_reveal - self.t_in - 0.3)
        frac = E.clamp(rem / total_cd)
        c.drawCircle(ring_cx, ring_cy, ring_r, E.paint(card_bg, a))
        c.drawCircle(ring_cx, ring_cy, ring_r, E.paint(muted, 0.35 * a, stroke=12))
        if t < self.t_reveal:
            arc = skia.Path()
            arc.addArc(
                skia.Rect.MakeXYWH(ring_cx - ring_r, ring_cy - ring_r, ring_r * 2, ring_r * 2),
                -90, 360 * frac,
            )
            c.drawPath(arc, E.paint(self.highlight, a, stroke=12))
            sec_num = max(1, min(3, int(math.ceil(frac * 3.0))))
            E.draw_text(c, res, str(sec_num), ring_cx, ring_cy + ring_r * 0.38, ring_r * 1.05, "cond", fg, a, 0.0, "center")
        else:
            c.drawCircle(ring_cx, ring_cy, ring_r, E.paint((34, 197, 94), a, stroke=12))
            E.draw_text(c, res, "OK", ring_cx, ring_cy + ring_r * 0.34, ring_r * 0.85, "cond", (34, 197, 94), a, 0.04, "center")

        # Question text
        q_size = H * 0.082
        q_lines = _wrap_lines(res, self.question, W - 260, q_size, "label")[:2]
        qy = -H / 2 + H * 0.27
        for ln in q_lines:
            E.draw_text(c, res, ln, -W / 2 + 56, qy, q_size, "label", fg, a, 0.01, "left")
            qy += q_size * 1.24

        # 3 option rows
        rev_u = E.ease_out_cubic(E.ramp(t, self.t_reveal, 0.35))
        opt_top = -H / 2 + H * 0.45
        row_h = H * 0.142
        gap = H * 0.032
        letters = ("A", "B", "C")
        for i, opt in enumerate(self.options):
            oy = opt_top + i * (row_h + gap)
            oa = a * E.ramp(t, self.t_in + 0.18 + i * 0.14, 0.25)
            is_right = (i == self.correct_idx)
            ox = -W / 2 + 56
            ow = W - 112
            orrect = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(ox, oy, ow, row_h), 20, 20)

            fill_col = card_bg
            stroke_col = muted
            stroke_w = 4.0
            row_alpha = oa
            if rev_u > 0:
                if is_right:
                    fill_col = (22, 101, 52) if self.dark else (220, 252, 231)
                    stroke_col = (34, 197, 94)
                    stroke_w = 10.0
                else:
                    row_alpha = oa * (1.0 - 0.52 * rev_u)

            c.drawRRect(orrect, E.paint(fill_col, row_alpha))
            c.drawRRect(orrect, E.paint(stroke_col, 0.85 * row_alpha, stroke=stroke_w))

            # Letter pill
            pill_r = row_h * 0.34
            px = ox + 58
            py = oy + row_h / 2
            pill_col = (34, 197, 94) if (rev_u > 0.2 and is_right) else self.accent
            c.drawCircle(px, py, pill_r, E.paint(pill_col, row_alpha))
            E.draw_text(c, res, letters[i], px, py + pill_r * 0.38, pill_r * 1.15, "cond", (255, 255, 255), row_alpha, 0.0, "center")

            txt_col = (255, 255, 255) if (self.dark or (rev_u > 0.2 and is_right and self.dark)) else fg
            import re as _re
            clean_opt = _re.sub(r"^[A-Ca-c]\s*[:.\-\)]\s*", "", opt).strip()
            E.draw_text(c, res, clean_opt[:54], ox + 124, py + row_h * 0.19, row_h * 0.41, "labelm", txt_col, row_alpha, 0.0, "left")

            if rev_u > 0 and not is_right:
                c.drawLine(ox + 120, py, ox + 120 + (ow - 160) * rev_u, py, E.paint((220, 50, 45), 0.85 * oa, stroke=7))

            if rev_u > 0.1 and is_right:
                tag_w = 240
                tx = ox + ow - tag_w - 24
                c.drawRoundRect(skia.Rect.MakeXYWH(tx, py - 30, tag_w, 60), 12, 12, E.paint((34, 197, 94), rev_u * a))
                E.draw_text(c, res, "VERIFIED", tx + tag_w / 2, py + 14, 38, "cond", (10, 20, 14), rev_u * a, 0.08, "center")

        c.restore()


class ComparisonMeter(E.Item):
    """Animated side-by-side / multi-bar evidence proof chart."""
    z = 26

    def __init__(
        self,
        x: float,
        y: float,
        w: float,
        title: str,
        bars: list[tuple[str, float, str]],
        t_in: float,
        t_out: float | None = None,
        accent: tuple[int, int, int] = (56, 189, 248),
        highlight: tuple[int, int, int] = (246, 206, 46),
        dark_mode: bool = True,
        sfx: bool = True,
    ):
        super().__init__(t_in, t_out, None, sfx)
        self.x, self.y, self.w = x, y, w
        self.h = w * 0.56
        self.title = title
        self.bars = bars[:4]
        self.max_val = max((abs(b[1]) for b in self.bars), default=1.0) or 1.0
        self.accent = accent
        self.highlight = highlight
        self.dark = dark_mode

    def bounds(self, res):
        r = max(self.w, self.h) * 0.85 + 260
        return skia.Rect.MakeLTRB(self.x - r, self.y - r, self.x + r, self.y + r)

    def cues(self):
        return [("pop", self.t_in, 0.7, {}), ("ticks", self.t_in + 0.25, 0.55, {})]

    def draw(self, c, res, t):
        u = E.ease_out_cubic(E.ramp(t, self.t_in, 0.45))
        a = E.ramp(t, self.t_in, 0.16) * self.fade(t)
        if a <= 0:
            return
        W, H = self.w, self.h
        bg = (18, 26, 38) if self.dark else (246, 242, 232)
        fg = (246, 244, 238) if self.dark else (28, 24, 20)
        track = (38, 48, 66) if self.dark else (218, 212, 200)

        c.save()
        c.translate(self.x, self.y + (1 - u) * 70)
        rr = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-W / 2, -H / 2, W, H), 30, 30)
        c.drawRRect(rr.makeOffset(10, 22), E.paint((0, 0, 0), 0.48 * a, blur=34))
        c.drawRRect(rr, E.paint(bg, a))
        c.drawRRect(rr, E.paint(self.accent, 0.7 * a, stroke=6))

        E.draw_text(c, res, self.title.upper(), -W / 2 + 54, -H / 2 + 128, H * 0.082, "cond", self.highlight, a, 0.06, "left")

        n = max(1, len(self.bars))
        top = -H / 2 + H * 0.28
        slot = (H * 0.64) / n
        for i, (label, val, suffix) in enumerate(self.bars):
            bu = E.ease_out_cubic(E.ramp(t, self.t_in + 0.22 + i * 0.18, 0.95))
            yy = top + i * slot
            bar_x = -W / 2 + 54
            bar_w = W - 108
            bar_h = min(56, slot * 0.38)
            E.draw_text(c, res, label, bar_x, yy + 32, slot * 0.25, "label", fg, a, 0.01, "left")
            cur_v = val * bu
            is_int = abs(val - round(val)) < 1e-6
            val_str = f"{round(cur_v):,}{suffix}" if (is_int or abs(val) >= 10) else f"{cur_v:.1f}{suffix}"
            E.draw_text(c, res, val_str, bar_x + bar_w, yy + 32, slot * 0.27, "cond", self.highlight if i == 0 else self.accent, a, 0.04, "right")

            ty = yy + 48
            c.drawRoundRect(skia.Rect.MakeXYWH(bar_x, ty, bar_w, bar_h), 12, 12, E.paint(track, a))
            fill_w = max(16.0, bar_w * (abs(val) / self.max_val) * bu)
            bar_col = self.highlight if i == 0 else self.accent
            c.drawRoundRect(skia.Rect.MakeXYWH(bar_x, ty, fill_w, bar_h), 12, 12, E.paint(bar_col, a))

        c.restore()


class TimelineRibbon(E.Item):
    """Horizontal chronology strip with milestones popping in sequentially."""
    z = 25

    def __init__(
        self,
        x: float,
        y: float,
        w: float,
        milestones: list[tuple[str, str]],
        t_in: float,
        dur: float = 2.4,
        t_out: float | None = None,
        accent: tuple[int, int, int] = (212, 163, 56),
        text_rgb: tuple[int, int, int] = (246, 243, 236),
        sfx: bool = True,
    ):
        super().__init__(t_in, t_out, None, sfx)
        self.x, self.y, self.w = x, y, w
        self.milestones = milestones[:5]
        self.dur = max(0.8, dur)
        self.accent = accent
        self.text_rgb = text_rgb

    def bounds(self, res):
        return skia.Rect.MakeLTRB(self.x - self.w * 0.65, self.y - 520, self.x + self.w * 0.65, self.y + 520)

    def cues(self):
        n = max(1, len(self.milestones))
        return [("pop", self.t_in + i * (self.dur / n), 0.55, {}) for i in range(n)]

    def draw(self, c, res, t):
        a = self.fade(t)
        if a <= 0 or t < self.t_in:
            return
        n = max(1, len(self.milestones))
        x0 = self.x - self.w / 2
        x1 = self.x + self.w / 2
        prog = E.ease_out_cubic(E.ramp(t, self.t_in, self.dur))

        # Spine line
        c.drawLine(x0, self.y, x0 + (x1 - x0) * prog, self.y, E.paint(self.accent, 0.92 * a, stroke=12))
        c.drawLine(x0, self.y, x1, self.y, E.paint(self.text_rgb, 0.2 * a, stroke=4))

        for i, (year, desc) in enumerate(self.milestones):
            fx = i / max(1, n - 1) if n > 1 else 0.5
            mx = x0 + (x1 - x0) * fx
            mt = self.t_in + i * (self.dur / n)
            mu = E.ease_out_back(E.ramp(t, mt, 0.4), 1.3)
            ma = E.ramp(t, mt, 0.15) * a
            if ma <= 0:
                continue
            c.drawCircle(mx, self.y, 44 * mu, E.paint(self.accent, 0.25 * ma, blur=16))
            c.drawCircle(mx, self.y, 26 * mu, E.paint(self.accent, ma))
            c.drawCircle(mx, self.y, 11 * mu, E.paint((255, 255, 255), ma))

            above = (i % 2 == 0)
            sign = -1 if above else 1
            c.drawLine(mx, self.y + sign * 30, mx, self.y + sign * 115, E.paint(self.accent, 0.7 * ma, stroke=5))
            yr_y = self.y + sign * 165
            E.draw_text(c, res, str(year), mx, yr_y, 76, "cond", self.accent, ma, 0.05, "center")
            E.draw_text(c, res, str(desc)[:24], mx, yr_y + (56 if not above else -72), 42, "labelm", self.text_rgb, 0.92 * ma, 0.01, "center")


class BlueprintSchematic(E.Item):
    """Technical engineering / science vector schematic drawn onto the world."""
    z = 18

    def __init__(
        self,
        x: float,
        y: float,
        w: float,
        title: str,
        callouts: list[str],
        t_in: float,
        kind: str = "arch",
        t_out: float | None = None,
        line_rgb: tuple[int, int, int] = (186, 230, 253),
        accent: tuple[int, int, int] = (249, 115, 22),
        sfx: bool = True,
    ):
        super().__init__(t_in, t_out, None, sfx)
        self.x, self.y, self.w = x, y, w
        self.h = w * 0.64
        self.title = title
        self.callouts = (callouts + ["LOAD VECTOR", "PRESSURE SEAL", "STRUCTURAL CORE"])[:3]
        self.kind = kind
        self.line_rgb = line_rgb
        self.accent = accent

    def bounds(self, res):
        r = max(self.w, self.h) * 0.85 + 250
        return skia.Rect.MakeLTRB(self.x - r, self.y - r, self.x + r, self.y + r)

    def cues(self):
        return [("pencil", self.t_in, 0.65, {"dur": 1.1})]

    def draw(self, c, res, t):
        u = E.ease_out_cubic(E.ramp(t, self.t_in, 1.15))
        a = E.ramp(t, self.t_in, 0.2) * self.fade(t)
        if a <= 0:
            return
        W, H = self.w, self.h
        c.save()
        c.translate(self.x, self.y)

        # Drafting frame
        rect = skia.Rect.MakeXYWH(-W / 2, -H / 2, W, H)
        c.drawRect(rect, E.paint((10, 22, 44), 0.72 * a))
        c.drawRect(rect, E.paint(self.line_rgb, 0.85 * a, stroke=6))
        c.drawRect(rect.makeInset(24, 24), E.paint(self.line_rgb, 0.35 * a, stroke=2.5))

        # Schematic title block
        E.draw_text(c, res, f"SCHEMATIC // {self.title.upper()[:34]}", -W / 2 + 48, -H / 2 + 86, 52, "mono", self.accent, a, 0.06, "left")

        # Main live-drawn geometric cross-section
        p = skia.Path()
        if self.kind == "depth":
            # Ocean / pressure chamber cross-section (cleanly cleared above bottom labels)
            p.addCircle(0, -24, H * 0.23)
            p.addCircle(0, -24, H * 0.15)
            for ang in range(0, 360, 45):
                rad = math.radians(ang)
                p.moveTo(math.cos(rad) * H * 0.30, -24 + math.sin(rad) * H * 0.30)
                p.lineTo(math.cos(rad) * H * 0.245, -24 + math.sin(rad) * H * 0.245)
        elif self.kind == "helix":
            # Bio / wave mechanism
            for k in range(42):
                fx = -W * 0.34 + W * 0.68 * (k / 41)
                fy = 20 + math.sin(k * 0.42) * H * 0.19
                (p.moveTo if k == 0 else p.lineTo)(fx, fy)
            for k in range(42):
                fx = -W * 0.34 + W * 0.68 * (k / 41)
                fy = 20 - math.sin(k * 0.42) * H * 0.19
                (p.moveTo if k == 0 else p.lineTo)(fx, fy)
        else:
            # Structural arch / bridge / mechanism
            p.moveTo(-W * 0.35, H * 0.24)
            p.lineTo(-W * 0.35, -H * 0.05)
            p.quadTo(0, -H * 0.36, W * 0.35, -H * 0.05)
            p.lineTo(W * 0.35, H * 0.24)
            p.moveTo(-W * 0.24, H * 0.24)
            p.quadTo(0, -H * 0.16, W * 0.24, H * 0.24)
            p.moveTo(0, -H * 0.22)
            p.lineTo(0, H * 0.24)

        c.drawPath(E.partial_path(p, u), E.paint(self.line_rgb, 0.95 * a, stroke=8))

        # Pulsing focal callout ring + 3 labeled leader specs
        pulse = 1.0 + 0.14 * math.sin((t - self.t_in) * 5.0)
        c.drawCircle(0, -H * 0.04, 34 * pulse, E.paint(self.accent, 0.32 * a, blur=12))
        c.drawCircle(0, -H * 0.04, 16, E.paint(self.accent, a))

        anchors = [
            (-W * 0.34, H * 0.35),
            (0.0, H * 0.35),
            (W * 0.34, H * 0.35),
        ]
        for i, (ax, ay) in enumerate(anchors):
            ca = a * E.ramp(t, self.t_in + 0.45 + i * 0.16, 0.3)
            c.drawCircle(ax, ay - 44, 10, E.paint(self.accent, ca))
            E.draw_text(c, res, self.callouts[i].upper()[:22], ax, ay + 6, 36, "mono", self.line_rgb, ca, 0.05, "center")

        c.restore()


class EditorialPlate(E.Item):
    """Tactile archival visual plate with pin, thematic vector art, and caption tag (100% self-contained)."""
    z = 12

    def __init__(
        self,
        x: float,
        y: float,
        w: float,
        headline: str,
        subline: str,
        t_in: float,
        rot: float = 0.0,
        motif: str = "evidence",
        accent: tuple[int, int, int] = (176, 30, 26),
        highlight: tuple[int, int, int] = (246, 206, 46),
        t_out: float | None = None,
        pin: bool = True,
        sfx: bool = True,
    ):
        super().__init__(t_in, t_out, None, sfx)
        self.x, self.y, self.w = x, y, w
        self.h = w * 0.72
        self.headline = headline
        self.subline = subline
        self.rot = rot
        self.motif = motif
        self.accent = accent
        self.highlight = highlight
        self.pin = pin

    def bounds(self, res):
        r = max(self.w, self.h) * 0.85 + 260
        return skia.Rect.MakeLTRB(self.x - r, self.y - r, self.x + r, self.y + r)

    def cues(self):
        return [("pop", self.t_in, 0.75, {})]

    def draw(self, c, res, t):
        s, a, lift = E.drop_anim(t, self.t_in)
        a *= self.fade(t)
        if a <= 0:
            return
        W, H = self.w, self.h
        c.save()
        c.translate(self.x, self.y)
        c.rotate(self.rot + 2.8 * lift)
        c.scale(s, s)

        off = 18 + 65 * lift
        c.drawRect(skia.Rect.MakeXYWH(-W / 2 + off * 0.4, -H / 2 + off, W, H), E.paint((0, 0, 0), 0.55 * a, blur=24 + 45 * lift))
        E.paper_fill(c, res, skia.Rect.MakeXYWH(-W / 2, -H / 2, W, H), a, 1.0)

        # Inner dark editorial window
        pad = W * 0.048
        iw, ih = W - 2 * pad, H * 0.68
        ix, iy = -iw / 2, -H / 2 + pad
        c.drawRect(skia.Rect.MakeXYWH(ix, iy, iw, ih), E.paint((24, 24, 28), a))

        # Subtle grid + motif graphic inside the plate
        cx, cy = 0.0, iy + ih * 0.5
        for gx in range(-4, 5):
            c.drawLine(cx + gx * iw * 0.11, iy, cx + gx * iw * 0.11, iy + ih, E.paint((255, 255, 255), 0.07 * a, stroke=2))
        for gy in range(-2, 3):
            c.drawLine(ix, cy + gy * ih * 0.22, ix + iw, cy + gy * ih * 0.22, E.paint((255, 255, 255), 0.07 * a, stroke=2))

        pulse = E.ease_out_cubic(E.ramp(t, self.t_in + 0.15, 0.7))
        if self.motif == "wave":
            path = skia.Path()
            for k in range(36):
                px = ix + iw * 0.1 + iw * 0.8 * (k / 35)
                py = cy + math.sin(k * 0.55 + t * 1.4) * ih * 0.26
                (path.moveTo if k == 0 else path.lineTo)(px, py)
            c.drawPath(E.partial_path(path, pulse), E.paint(self.highlight, a, stroke=10))
        elif self.motif == "target":
            for rr in (0.36, 0.24, 0.12):
                c.drawCircle(cx, cy, ih * rr * pulse, E.paint(self.accent if rr < 0.2 else self.highlight, 0.88 * a, stroke=7))
            c.drawLine(cx - ih * 0.42, cy, cx + ih * 0.42, cy, E.paint((240, 240, 240), 0.5 * a, stroke=3))
            c.drawLine(cx, cy - ih * 0.42, cx, cy + ih * 0.42, E.paint((240, 240, 240), 0.5 * a, stroke=3))
        else:
            # Archival route / cluster map visual
            pts = [(-iw * 0.3, ih * 0.15), (-iw * 0.08, -ih * 0.18), (iw * 0.14, ih * 0.08), (iw * 0.3, -ih * 0.16)]
            path = skia.Path()
            for idx, (px, py) in enumerate(pts):
                (path.moveTo if idx == 0 else path.lineTo)(cx + px, cy + py)
            c.drawPath(E.partial_path(path, pulse), E.paint(self.highlight, a, stroke=9))
            for idx, (px, py) in enumerate(pts):
                c.drawCircle(cx + px, cy + py, 16, E.paint(self.accent if idx == len(pts) - 1 else (246, 243, 236), a))

        # Highlighter streak & caption in bottom margin
        E.draw_text(c, res, self.headline.upper()[:34], -W / 2 + pad, H / 2 - H * 0.145, H * 0.072, "cond", E.INK, a, 0.04, "left")
        E.draw_text(c, res, self.subline[:54], -W / 2 + pad, H / 2 - H * 0.055, H * 0.045, "mono", (90, 78, 66), a, 0.03, "left")

        if self.pin:
            E.draw_pin(c, 0, -H / 2 + pad * 0.55, r=max(26, 0.02 * W), rgb=self.accent, a=a)

        c.restore()

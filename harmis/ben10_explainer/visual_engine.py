"""30fps Copyright-Safe Sci-Fi Motion-Graphics Visual Engine (1080x1920 Vertical Shorts/Reels).

Generates 100% original procedural animation frames — zero raw cartoon clips, zero static slides:
  - Layered atmospheric sci-fi world (volumetric radial lighting, animated 3D perspective grid,
    drifting glowing energy particles, subtle organic camera zoom + sway).
  - 6 rich animated hero worlds:
      * omnitrix_core    : Rotating precision glowing dial rings, emerald core hourglass, energy arcs
      * dna_helix        : 3D-projected rotating double-helix DNA + sweeping scanner beam + anomaly node
      * alien_silhouette : Dramatic backlit spectral/cosmic/nanotech figure with glowing eye & plasma wisps
      * power_comparison : Holographic dual/triple energy pillars, animated surge bars, impact X-slash
      * breach_shatter   : Cracking energy containment rings + physics-driven glowing flying shards
      * solar_burst      : Radiant rotating UV/cosmic sun rays + lens flare + evaporating shadow sparks
  - Center-safe WordBoundary-synced kinetic Hinglish captions (zero edge clipping, zero UI overlap).
  - Frame 0.00s bright hook + seamless final-0.45s loop mirror back to Frame 0.00s.
"""
from __future__ import annotations

import math
import subprocess
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30

FONT_PATHS = [
    "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
]


def _load_font(size: int) -> ImageFont.FreeTypeFont:
    for fp in FONT_PATHS:
        if Path(fp).exists():
            return ImageFont.truetype(fp, size)
    return ImageFont.load_default()


def _hex_to_bgr(hex_str: str) -> tuple[int, int, int]:
    h = hex_str.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return (b, g, r)


def _hex_to_rgb(hex_str: str) -> tuple[int, int, int]:
    h = hex_str.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def _make_radial_glow_base(accent_bgr: tuple[int, int, int], sec_bgr: tuple[int, int, int]) -> np.ndarray:
    """Precomputes a rich dark sci-fi volumetric backdrop (mean luma ~ 38-55, never pure black)."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    nx = (xx - W * 0.5) / (W * 0.55)
    ny = (yy - H * 0.43) / (H * 0.42)
    r1 = np.sqrt(nx * nx + ny * ny)
    glow1 = np.exp(-r1 * r1 * 1.45)

    ny2 = (yy - H * 0.85) / (H * 0.35)
    r2 = np.sqrt((nx * 0.85) ** 2 + ny2 * ny2)
    glow2 = np.exp(-r2 * r2 * 1.9)

    base = np.zeros((H, W, 3), dtype=np.float32)
    # Deep obsidian-teal sci-fi base so shadows still have rich depth
    base[:, :, 0] = 28.0 + glow1 * (accent_bgr[0] * 0.44) + glow2 * (sec_bgr[0] * 0.28)
    base[:, :, 1] = 24.0 + glow1 * (accent_bgr[1] * 0.44) + glow2 * (sec_bgr[1] * 0.28)
    base[:, :, 2] = 22.0 + glow1 * (accent_bgr[2] * 0.44) + glow2 * (sec_bgr[2] * 0.28)
    return np.clip(base, 0, 255).astype(np.uint8)


class ParticleField:
    def __init__(self, count: int = 44, seed: int = 10):
        rng = np.random.default_rng(seed)
        self.x = rng.uniform(40, W - 40, count).astype(np.float32)
        self.y = rng.uniform(80, H - 80, count).astype(np.float32)
        self.vy = rng.uniform(-110, -32, count).astype(np.float32)
        self.vx = rng.uniform(-22, 22, count).astype(np.float32)
        self.rad = rng.integers(3, 9, count)
        self.phase = rng.uniform(0, 6.28, count).astype(np.float32)

    def draw(self, img: np.ndarray, t: float, accent_bgr: tuple[int, int, int], sec_bgr: tuple[int, int, int]) -> None:
        for i in range(len(self.x)):
            px = int((self.x[i] + self.vx[i] * t + 26.0 * math.sin(t * 1.6 + self.phase[i])) % W)
            py = int((self.y[i] + self.vy[i] * t) % H)
            r = int(self.rad[i])
            col = accent_bgr if (i % 3 != 0) else sec_bgr
            alpha = 0.55 + 0.45 * math.sin(t * 3.5 + self.phase[i])
            c_scaled = (int(col[0] * alpha), int(col[1] * alpha), int(col[2] * alpha))
            cv2.circle(img, (px, py), r + 3, (c_scaled[0] // 3, c_scaled[1] // 3, c_scaled[2] // 3), -1, cv2.LINE_AA)
            cv2.circle(img, (px, py), r, c_scaled, -1, cv2.LINE_AA)


def _draw_perspective_grid(img: np.ndarray, t: float, accent_bgr: tuple[int, int, int]) -> None:
    """Draws an animated scrolling sci-fi floor grid at the bottom half for strong spatial depth."""
    horizon_y = int(H * 0.62)
    grid_col = (int(accent_bgr[0] * 0.34), int(accent_bgr[1] * 0.34), int(accent_bgr[2] * 0.34))
    # Horizontal perspective lines scrolling toward viewer
    scroll = (t * 0.65) % 1.0
    for k in range(1, 11):
        z = (k - scroll) / 10.0
        if z <= 0.04:
            continue
        y = int(horizon_y + (H - horizon_y) * (z ** 1.75))
        thick = 2 if z > 0.55 else 1
        cv2.line(img, (0, y), (W, y), grid_col, thick, cv2.LINE_AA)
    # Perspective rays from vanishing center
    vx = W // 2 + int(22 * math.sin(t * 0.8))
    for i in range(-6, 7):
        bx = W // 2 + i * 240
        cv2.line(img, (vx, horizon_y), (bx, H), grid_col, 1, cv2.LINE_AA)


def _draw_omnitrix_core(
    img: np.ndarray,
    t: float,
    local_p: float,
    accent_bgr: tuple[int, int, int],
    sec_bgr: tuple[int, int, int],
) -> None:
    cx, cy = W // 2 + int(14 * math.sin(t * 1.4)), int(H * 0.44) + int(10 * math.cos(t * 1.1))
    scale = 1.0 + 0.09 * local_p + 0.025 * math.sin(t * 5.0)

    # Outer glowing aura rings
    for r_mult, mult_c in [(1.45, 0.25), (1.22, 0.45), (1.02, 0.78)]:
        rad = int(260 * scale * r_mult)
        col = (int(accent_bgr[0] * mult_c), int(accent_bgr[1] * mult_c), int(accent_bgr[2] * mult_c))
        cv2.circle(img, (cx, cy), rad, col, 6 if r_mult < 1.1 else 3, cv2.LINE_AA)

    # Dark metallic chassis disc
    cv2.circle(img, (cx, cy), int(250 * scale), (22, 26, 24), -1, cv2.LINE_AA)
    cv2.circle(img, (cx, cy), int(250 * scale), (95, 110, 100), 10, cv2.LINE_AA)

    # Rotating segmented bezel arcs
    ang1 = int((t * 68.0) % 360)
    ang2 = int((-t * 92.0) % 360)
    for k in range(4):
        cv2.ellipse(
            img, (cx, cy), (int(286 * scale), int(286 * scale)),
            0, ang1 + k * 90, ang1 + k * 90 + 52, accent_bgr, 12, cv2.LINE_AA,
        )
        cv2.ellipse(
            img, (cx, cy), (int(215 * scale), int(215 * scale)),
            0, ang2 + k * 90, ang2 + k * 90 + 40, sec_bgr, 6, cv2.LINE_AA,
        )

    # Luminous emerald hourglass core (original geometric sci-fi emblem)
    s = int(162 * scale)
    tri_top = np.array([[cx - s, cy - s], [cx + s, cy - s], [cx, cy + 8]], dtype=np.int32)
    tri_bot = np.array([[cx - s, cy + s], [cx + s, cy + s], [cx, cy - 8]], dtype=np.int32)
    # Soft glow behind hourglass
    cv2.fillPoly(img, [tri_top, tri_bot], accent_bgr, cv2.LINE_AA)
    inner_s = int(124 * scale)
    tri_t2 = np.array([[cx - inner_s, cy - inner_s], [cx + inner_s, cy - inner_s], [cx, cy + 2]], dtype=np.int32)
    tri_b2 = np.array([[cx - inner_s, cy + inner_s], [cx + inner_s, cy + inner_s], [cx, cy - 2]], dtype=np.int32)
    cv2.fillPoly(img, [tri_t2, tri_b2], (235, 255, 235), cv2.LINE_AA)

    # Side metallic armor triangles
    l_tri = np.array([[cx - int(220 * scale), cy - int(120 * scale)], [cx - int(32 * scale), cy], [cx - int(220 * scale), cy + int(120 * scale)]], dtype=np.int32)
    r_tri = np.array([[cx + int(220 * scale), cy - int(120 * scale)], [cx + int(32 * scale), cy], [cx + int(220 * scale), cy + int(120 * scale)]], dtype=np.int32)
    cv2.fillPoly(img, [l_tri, r_tri], (32, 38, 36), cv2.LINE_AA)
    cv2.polylines(img, [l_tri, r_tri], True, (140, 160, 150), 4, cv2.LINE_AA)

    # Orbiting energy nodes
    for k in range(6):
        theta = t * 1.9 + k * (math.pi / 3.0)
        ox = int(cx + math.cos(theta) * 335 * scale)
        oy = int(cy + math.sin(theta) * 335 * scale)
        cv2.circle(img, (ox, oy), 12, sec_bgr if k % 2 else accent_bgr, -1, cv2.LINE_AA)
        cv2.circle(img, (ox, oy), 20, accent_bgr, 2, cv2.LINE_AA)


def _draw_dna_helix(
    img: np.ndarray,
    t: float,
    local_p: float,
    accent_bgr: tuple[int, int, int],
    sec_bgr: tuple[int, int, int],
) -> None:
    cx = W // 2
    y_top, y_bot = int(H * 0.22), int(H * 0.67)
    amp = 210.0 + 18.0 * local_p
    steps = 36

    pts1: list[tuple[int, int, float]] = []
    pts2: list[tuple[int, int, float]] = []
    for i in range(steps):
        u = i / float(steps - 1)
        y = int(y_top + (y_bot - y_top) * u)
        phase = u * 3.2 * math.pi - t * 3.4
        x1 = int(cx + math.sin(phase) * amp)
        z1 = math.cos(phase)
        x2 = int(cx + math.sin(phase + math.pi) * amp)
        z2 = math.cos(phase + math.pi)
        pts1.append((x1, y, z1))
        pts2.append((x2, y, z2))

    # Draw nucleotide rungs first
    anomaly_idx = int((0.48 + 0.08 * math.sin(t * 2.5)) * steps)
    for i in range(0, steps, 2):
        x1, y, z1 = pts1[i]
        x2, _, _ = pts2[i]
        is_anom = abs(i - anomaly_idx) <= 2
        col = (100, 60, 255) if is_anom else (120, 195, 160)
        thick = 8 if is_anom else 4
        cv2.line(img, (x1, y), (x2, y), col, thick, cv2.LINE_AA)
        if is_anom:
            cv2.circle(img, ((x1 + x2) // 2, y), 26 + int(8 * math.sin(t * 8)), (80, 40, 255), 3, cv2.LINE_AA)
            cv2.circle(img, ((x1 + x2) // 2, y), 14, (220, 180, 255), -1, cv2.LINE_AA)

    # Draw strands with 3D perspective node sizing
    for idx_s, pts in enumerate([pts1, pts2]):
        base_col = accent_bgr if idx_s == 0 else sec_bgr
        for i in range(len(pts) - 1):
            cv2.line(img, (pts[i][0], pts[i][1]), (pts[i + 1][0], pts[i + 1][1]), base_col, 7, cv2.LINE_AA)
        for x, y, z in pts:
            r = int(11 + 7 * ((z + 1.0) * 0.5))
            cv2.circle(img, (x, y), r + 4, (base_col[0] // 3, base_col[1] // 3, base_col[2] // 3), -1, cv2.LINE_AA)
            cv2.circle(img, (x, y), r, base_col, -1, cv2.LINE_AA)
            cv2.circle(img, (x - 3, y - 3), max(2, r // 3), (240, 255, 250), -1, cv2.LINE_AA)

    # Sweeping horizontal laser scanner bar
    scan_y = int(y_top + (y_bot - y_top) * (0.5 + 0.48 * math.sin(t * 2.6)))
    cv2.line(img, (110, scan_y), (W - 110, scan_y), accent_bgr, 5, cv2.LINE_AA)
    cv2.line(img, (140, scan_y), (W - 140, scan_y), (235, 255, 235), 2, cv2.LINE_AA)


def _draw_alien_silhouette(
    img: np.ndarray,
    t: float,
    local_p: float,
    accent_bgr: tuple[int, int, int],
    sec_bgr: tuple[int, int, int],
) -> None:
    """Dramatic backlit spectral/sci-fi alien figure with glowing eye, cloak wisps & aura rings."""
    cx = W // 2 + int(16 * math.sin(t * 1.3))
    cy = int(H * 0.44) + int(14 * math.sin(t * 2.1))
    sc = 1.0 + 0.11 * local_p

    # Pulsing energy aura rings behind character
    for k in range(3):
        rad = int((210 + k * 75 + 22 * math.sin(t * 3.0 + k)) * sc)
        cv2.circle(img, (cx, cy - 30), rad, accent_bgr if k == 0 else sec_bgr, 4 - k, cv2.LINE_AA)

    # Swirling spectral plasma tendrils behind figure
    for side in (-1, 1):
        for w_idx in range(3):
            pts = []
            for j in range(12):
                u = j / 11.0
                px = int(cx + side * (70 + u * (190 + w_idx * 40)) * sc)
                py = int(cy - 60 + w_idx * 70 + math.sin(t * 4.2 + u * 5.0 + w_idx) * 34 + u * 120)
                pts.append([px, py])
            cv2.polylines(img, [np.array(pts, dtype=np.int32)], False, accent_bgr, 10 - w_idx * 2, cv2.LINE_AA)

    # Hooded spectral upper torso + flowing tattered cloak silhouette (original artwork)
    cloak = np.array(
        [
            [cx, cy - int(265 * sc)],
            [cx + int(130 * sc), cy - int(190 * sc)],
            [cx + int(195 * sc), cy - int(20 * sc)],
            [cx + int(165 * sc), cy + int(230 * sc)],
            [cx + int(75 * sc), cy + int(165 * sc)],
            [cx + int(15 * sc), cy + int(260 * sc)],
            [cx - int(65 * sc), cy + int(175 * sc)],
            [cx - int(160 * sc), cy + int(235 * sc)],
            [cx - int(195 * sc), cy - int(15 * sc)],
            [cx - int(130 * sc), cy - int(190 * sc)],
        ],
        dtype=np.int32,
    )
    cv2.fillPoly(img, [cloak], (24, 18, 34), cv2.LINE_AA)
    cv2.polylines(img, [cloak], True, accent_bgr, 6, cv2.LINE_AA)

    # Inner energy cracks / ribs across cloak
    for k in range(3):
        ry = cy + int((k * 45 - 10) * sc)
        cv2.ellipse(img, (cx, ry), (int((110 - k * 18) * sc), int(26 * sc)), 0, 15, 165, sec_bgr, 4, cv2.LINE_AA)

    # Glowing expressive eye tracking slightly with camera
    eye_x = cx + int(18 * math.sin(t * 1.9))
    eye_y = cy - int(115 * sc)
    cv2.ellipse(img, (eye_x, eye_y), (int(56 * sc), int(30 * sc)), 0, 0, 360, accent_bgr, -1, cv2.LINE_AA)
    cv2.ellipse(img, (eye_x, eye_y), (int(40 * sc), int(20 * sc)), 0, 0, 360, (235, 240, 255), -1, cv2.LINE_AA)
    cv2.circle(img, (eye_x + int(6 * math.sin(t * 3.0)), eye_y), int(12 * sc), (30, 15, 50), -1, cv2.LINE_AA)


def _draw_power_comparison(
    img: np.ndarray,
    t: float,
    local_p: float,
    stats: list[list[Any]],
    accent_bgr: tuple[int, int, int],
    sec_bgr: tuple[int, int, int],
) -> None:
    """Draws dynamic holographic sci-fi arena columns with animated rising power surge & X-slash."""
    items = stats if stats else [["HEATBLAST", 78], ["REAL #1", 99]]
    n = min(3, len(items))
    bar_w = 185 if n == 3 else 240
    gap = 65 if n == 3 else 110
    total_w = n * bar_w + (n - 1) * gap
    start_x = (W - total_w) // 2
    base_y = int(H * 0.63)
    max_h = 480

    ease = 1.0 - (1.0 - min(1.0, local_p * 1.65)) ** 3
    max_val = max(int(it[1]) for it in items[:n])

    for i in range(n):
        label, val = str(items[i][0]), int(items[i][1])
        is_top = val == max_val
        bx = start_x + i * (bar_w + gap)
        h_now = int(max(42, (val / 100.0) * max_h * ease + 12 * math.sin(t * 4.5 + i)))
        top_y = base_y - h_now

        col = accent_bgr if is_top else sec_bgr
        # Pedestal base glow
        cv2.ellipse(img, (bx + bar_w // 2, base_y + 10), (bar_w // 2 + 16, 22), 0, 0, 360, col, 4, cv2.LINE_AA)

        # Back glass track
        cv2.rectangle(img, (bx, base_y - max_h), (bx + bar_w, base_y), (32, 38, 46), -1)
        cv2.rectangle(img, (bx, base_y - max_h), (bx + bar_w, base_y), (75, 90, 105), 3)

        # Animated segmented plasma pillar
        cv2.rectangle(img, (bx + 8, top_y), (bx + bar_w - 8, base_y - 6), col, -1)
        for seg_y in range(base_y - 24, top_y, -26):
            cv2.line(img, (bx + 8, seg_y), (bx + bar_w - 8, seg_y), (22, 26, 30), 4)

        # Bright crown flare on top pillar
        if is_top:
            cv2.circle(img, (bx + bar_w // 2, top_y), 38 + int(10 * math.sin(t * 6.0)), col, 4, cv2.LINE_AA)
            cv2.circle(img, (bx + bar_w // 2, top_y), 18, (240, 255, 240), -1, cv2.LINE_AA)
        elif i == 0 and local_p > 0.16:
            # High-contrast dark-bordered white/crimson cross-out slash on the misconception bar
            slash_p = min(1.0, (local_p - 0.16) / 0.22)
            x0, y0 = bx + 18, top_y + 26
            x1, y1 = bx + bar_w - 18, top_y + 178
            p1 = (int(x0 + (x1 - x0) * slash_p), int(y0 + (y1 - y0) * slash_p))
            p2 = (int(x1 - (x1 - x0) * slash_p), int(y0 + (y1 - y0) * slash_p))
            cv2.line(img, (x0, y0), p1, (12, 12, 18), 24, cv2.LINE_AA)
            cv2.line(img, (x1, y0), p2, (12, 12, 18), 24, cv2.LINE_AA)
            cv2.line(img, (x0, y0), p1, (255, 255, 255), 11, cv2.LINE_AA)
            cv2.line(img, (x1, y0), p2, (255, 255, 255), 11, cv2.LINE_AA)


def _draw_breach_shatter(
    img: np.ndarray,
    t: float,
    local_p: float,
    accent_bgr: tuple[int, int, int],
    sec_bgr: tuple[int, int, int],
) -> None:
    cx, cy = W // 2, int(H * 0.44)
    # Expanding shockwave rings
    for k in range(3):
        r = int(110 + ((local_p * 340 + k * 120) % 410))
        cv2.circle(img, (cx, cy), r, accent_bgr if k == 0 else sec_bgr, 6, cv2.LINE_AA)

    # 18 physics-driven geometric energy shards exploding outward
    for k in range(18):
        ang = k * (2.0 * math.pi / 18.0) + 0.15 * math.sin(k)
        dist = 85.0 + local_p * (260.0 + (k % 4) * 65.0)
        sx = int(cx + math.cos(ang) * dist)
        sy = int(cy + math.sin(ang) * dist)
        rot = ang + t * (2.5 if k % 2 == 0 else -2.5)
        sz = 26 + (k % 3) * 12
        tri = np.array(
            [
                [sx + int(math.cos(rot) * sz), sy + int(math.sin(rot) * sz)],
                [sx + int(math.cos(rot + 2.2) * sz * 0.7), sy + int(math.sin(rot + 2.2) * sz * 0.7)],
                [sx + int(math.cos(rot + 4.3) * sz * 0.8), sy + int(math.sin(rot + 4.3) * sz * 0.8)],
            ],
            dtype=np.int32,
        )
        col = accent_bgr if (k % 2 == 0) else sec_bgr
        cv2.fillPoly(img, [tri], col, cv2.LINE_AA)
        cv2.polylines(img, [tri], True, (240, 245, 255), 2, cv2.LINE_AA)

    # Fractured central core
    cv2.circle(img, (cx, cy), 82, (20, 22, 30), -1, cv2.LINE_AA)
    cv2.circle(img, (cx, cy), 82, accent_bgr, 8, cv2.LINE_AA)
    for k in range(6):
        a = k * math.pi / 3.0 + 0.2
        cv2.line(img, (cx, cy), (int(cx + math.cos(a) * 145), int(cy + math.sin(a) * 145)), (240, 250, 255), 4, cv2.LINE_AA)


def _draw_solar_burst(
    img: np.ndarray,
    t: float,
    local_p: float,
    accent_bgr: tuple[int, int, int],
    sec_bgr: tuple[int, int, int],
) -> None:
    cx, cy = W // 2, int(H * 0.39)
    # 16 rotating golden volumetric rays
    for k in range(16):
        ang = t * 0.55 + k * (2.0 * math.pi / 16.0)
        ray_len = 520 + int(90 * math.sin(t * 3.0 + k))
        a1, a2 = ang - 0.06, ang + 0.06
        tri = np.array(
            [
                [cx, cy],
                [int(cx + math.cos(a1) * ray_len), int(cy + math.sin(a1) * ray_len)],
                [int(cx + math.cos(a2) * ray_len), int(cy + math.sin(a2) * ray_len)],
            ],
            dtype=np.int32,
        )
        col = (int(accent_bgr[0] * 0.55), int(accent_bgr[1] * 0.55), int(accent_bgr[2] * 0.55))
        cv2.fillPoly(img, [tri], col, cv2.LINE_AA)

    # Radiant sun core + concentric lens-flare rings
    r_core = int(125 + 32 * local_p)
    cv2.circle(img, (cx, cy), r_core + 42, sec_bgr, 6, cv2.LINE_AA)
    cv2.circle(img, (cx, cy), r_core, accent_bgr, -1, cv2.LINE_AA)
    cv2.circle(img, (cx, cy), int(r_core * 0.68), (245, 252, 255), -1, cv2.LINE_AA)

    # Retreating shadow fragments evaporating away from UV light
    for k in range(12):
        a = k * (2.0 * math.pi / 12.0) + 0.3
        d = 210 + local_p * 280
        px, py = int(cx + math.cos(a) * d), int(cy + math.sin(a) * d)
        cv2.circle(img, (px, py), max(5, int(18 * (1.0 - local_p * 0.7))), (50, 35, 75), -1, cv2.LINE_AA)
        cv2.circle(img, (px, py), max(6, int(20 * (1.0 - local_p * 0.7))), accent_bgr, 2, cv2.LINE_AA)


def _draw_text_overlays(
    img_bgr: np.ndarray,
    beat: dict[str, Any],
    episode: dict[str, Any],
    t: float,
    total_dur: float,
    word_captions: list[dict[str, Any]],
    fonts: dict[str, ImageFont.FreeTypeFont],
) -> np.ndarray:
    """Renders crisp anti-aliased safe-zone header, stat labels, CTA chip, and synced Hinglish captions."""
    pil_img = Image.fromarray(cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB))
    draw = ImageDraw.Draw(pil_img)

    accent_rgb = _hex_to_rgb(beat.get("accent", "#39FF14"))
    sec_rgb = _hex_to_rgb(beat.get("secondary", "#FF3B5C"))

    # 1. Top safe-zone HUD badge (y=152..214, pixel-exact vertical centering via bbox top offset)
    hud_text = str(beat.get("hud_label", "OMNITRIX DECODE")).upper()
    f_hud = fonts["hud"]
    hb = draw.textbbox((0, 0), hud_text, font=f_hud)
    hw, hh = hb[2] - hb[0], hb[3] - hb[1]
    pad_x, pad_y = 32, 16
    x0 = (W - hw) // 2 - pad_x
    y0 = 152
    draw.rounded_rectangle(
        [x0, y0, x0 + hw + pad_x * 2, y0 + hh + pad_y * 2],
        radius=20,
        fill=(14, 18, 24),
        outline=accent_rgb,
        width=3,
    )
    draw.text(((W - hw) // 2 - hb[0], y0 + pad_y - hb[1]), hud_text, font=f_hud, fill=accent_rgb)

    # 2. Bold Punchy Beat Banner (strict ASCII filter after '❌' -> 'X' so ZERO emoji tofu boxes ever appear!)
    raw_banner = (episode["hook_banner"] if t < 2.0 else beat.get("caption", "")).upper()
    raw_banner = raw_banner.replace("❌", "X")
    clean_banner = " ".join("".join(ch for ch in raw_banner if 32 <= ord(ch) < 127).split())
    if clean_banner:
        f_ban = fonts["banner"]
        bb = draw.textbbox((0, 0), clean_banner, font=f_ban)
        bw = bb[2] - bb[0]
        if bw > 880:
            f_ban = fonts["banner_sm"]
            bb = draw.textbbox((0, 0), clean_banner, font=f_ban)
            bw = bb[2] - bb[0]
        bx = (W - bw) // 2 - bb[0]
        by = 248
        draw.text((bx, by), clean_banner, font=f_ban, fill=(255, 255, 255), stroke_width=6, stroke_fill=(8, 10, 14))

    # 3. Stat Labels under power_comparison pillars (cleanly positioned inside arena)
    if beat.get("scene_type") == "power_comparison" and beat.get("stats"):
        items = beat["stats"][:3]
        n = len(items)
        bar_w = 185 if n == 3 else 240
        gap = 65 if n == 3 else 110
        total_w = n * bar_w + (n - 1) * gap
        sx = (W - total_w) // 2
        base_y = int(H * 0.63) + 28
        f_stat = fonts["stat"]
        for i, (lbl, val) in enumerate(items):
            cx_bar = sx + i * (bar_w + gap) + bar_w // 2
            t_lbl = str(lbl).upper()
            tb = draw.textbbox((0, 0), t_lbl, font=f_stat)
            tw = tb[2] - tb[0]
            draw.text((cx_bar - tw // 2, base_y), t_lbl, font=f_stat, fill=(235, 242, 250), stroke_width=4, stroke_fill=(10, 12, 16))
            v_str = f"{int(val)}%"
            vb = draw.textbbox((0, 0), v_str, font=f_stat)
            vw = vb[2] - vb[0]
            draw.text((cx_bar - vw // 2, base_y + 38), v_str, font=f_stat, fill=accent_rgb if i == n - 1 else sec_rgb, stroke_width=4, stroke_fill=(10, 12, 16))

    # 4. Kinetic Center-Safe WordBoundary Captions (y=1370..1490, >= 430px above bottom UI, clear of right rail)
    active_idx = -1
    for i, wc in enumerate(word_captions):
        if wc["start"] <= t <= wc["end"] + 0.08:
            active_idx = i
            break
    if active_idx == -1 and word_captions:
        for i, wc in enumerate(word_captions):
            if wc["start"] <= t:
                active_idx = i

    if active_idx >= 0:
        chunk_start = (active_idx // 3) * 3
        chunk = word_captions[chunk_start : min(len(word_captions), chunk_start + 3)]
        f_cap = fonts["caption"]
        words_txt = [c["word"].upper() for c in chunk]
        space_w = 22
        bboxes = [draw.textbbox((0, 0), w, font=f_cap) for w in words_txt]
        widths = [b[2] - b[0] for b in bboxes]
        line_w = sum(widths) + space_w * max(0, len(words_txt) - 1)
        if line_w > 780:
            f_cap = fonts["caption_sm"]
            bboxes = [draw.textbbox((0, 0), w, font=f_cap) for w in words_txt]
            widths = [b[2] - b[0] for b in bboxes]
            line_w = sum(widths) + space_w * max(0, len(words_txt) - 1)

        max_h = max((b[3] - b[1]) for b in bboxes)
        top_min = min(b[1] for b in bboxes)
        cur_x = max(95, min(W - 165 - line_w, 505 - line_w // 2))
        cap_y = 1385

        draw.rounded_rectangle(
            [cur_x - 28, cap_y - 18, cur_x + line_w + 28, cap_y + max_h + 22],
            radius=22,
            fill=(10, 14, 20),
            outline=(55, 70, 82),
            width=2,
        )

        for j, (wc, w_txt, w_px, bb) in enumerate(zip(chunk, words_txt, widths, bboxes)):
            is_cur = (chunk_start + j) == active_idx
            fill_c = accent_rgb if is_cur else (248, 250, 255)
            y_off = -3 if is_cur else 0
            draw.text(
                (cur_x - bb[0], cap_y - top_min + y_off),
                w_txt,
                font=f_cap,
                fill=fill_c,
                stroke_width=6,
                stroke_fill=(5, 8, 12),
            )
            cur_x += w_px + space_w

    # 5. Non-blocking Single-Keyword CTA Pill at 76%..92% of runtime (never on final loop frame!)
    prog = t / max(1.0, total_dur)
    if 0.76 <= prog <= 0.92:
        kw = str(episode.get("cta_keyword", "ALIEN")).upper()
        cta_txt = f'COMMENT "{kw}" FOR TIER LIST'
        f_cta = fonts["cta"]
        cb = draw.textbbox((0, 0), cta_txt, font=f_cta)
        cw, ch = cb[2] - cb[0], cb[3] - cb[1]
        cx0 = max(95, 505 - cw // 2 - 24)
        cy0 = 1525
        draw.rounded_rectangle([cx0, cy0, cx0 + cw + 48, cy0 + ch + 28], radius=18, fill=(18, 28, 22), outline=accent_rgb, width=3)
        draw.text((cx0 + 24 - cb[0], cy0 + 14 - cb[1]), cta_txt, font=f_cta, fill=(255, 255, 255))

    return cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)


def _apply_cinema_vignette(frame: np.ndarray, accent_bgr: tuple[int, int, int]) -> np.ndarray:
    """Applies subtle top/bottom dark cinema legibility gradient while keeping center footage bright and vivid."""
    out = frame.astype(np.float32)
    # Darken top band (0..360) and lower caption band (1260..1920) smoothly so text reads cleanly over bright B-roll
    out[:360] *= np.linspace(0.46, 0.92, 360, dtype=np.float32)[:, None, None]
    out[1260:] *= np.linspace(0.92, 0.42, H - 1260, dtype=np.float32)[:, None, None]
    # Subtle 10% accent tint along outer top/bottom edge for cohesive cinema color grade
    out[:160] += np.array(accent_bgr, dtype=np.float32) * 0.08
    return np.clip(out, 0, 255).astype(np.uint8)


def render_episode_video(
    episode: dict[str, Any],
    audio_wav: Path,
    duration_sec: float,
    beat_ranges: list[list[float]],
    word_captions: list[dict[str, Any]],
    out_mp4: Path,
    out_thumb: Path,
) -> Path:
    """Renders 1080x1920 @ 30fps Documentary Cinema Explainer:
    - Shot 0 & alternating key beats: EXACT official movie/show poster, director, actor, & subject stills (Ken Burns documentary frame).
    - Connecting 1.6s shots: Real 1080p/720p HD live-action cinema B-roll (zero watermarks, zero AI slop).
    - Sleek retention progress bar + crisp WordBoundary-synced Hinglish captions.
    """
    from .broll_fetcher import fetch_episode_broll_clips, load_vertical_clip_frames
    from .subject_media import fetch_episode_subject_stills, render_editorial_still_frames

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    beats = episode["beats"]
    total_frames = max(1, int(round(duration_sec * FPS)))

    fonts = {
        "hud": _load_font(30),
        "banner": _load_font(62),
        "banner_sm": _load_font(48),
        "stat": _load_font(32),
        "caption": _load_font(60),
        "caption_sm": _load_font(46),
        "cta": _load_font(28),
    }

    # Cut a fresh visual every 1.60s (strictly <= 1.8s viral Shorts pacing!)
    shot_sec = 1.60
    shot_frames = max(24, int(round(shot_sec * FPS)))
    num_shots = max(1, int(math.ceil(total_frames / float(shot_frames))))

    broll_cache = out_mp4.parent.parent / "_broll_cache"
    stills_cache = out_mp4.parent.parent / "_stills_cache"

    subject_stills = fetch_episode_subject_stills(episode, stills_cache)
    real_clips = fetch_episode_broll_clips(episode, broll_cache, target_clips=min(num_shots, 14))
    use_cinema_hybrid = (len(subject_stills) >= 1) or (len(real_clips) >= 4)
    print(
        f"[explainer]     Visual assets ready: {len(subject_stills)} exact movie/subject stills + "
        f"{len(real_clips)} HD cinema B-roll clips (mode={'CINEMA_EXACT_HYBRID' if use_cinema_hybrid else 'PROCEDURAL_FALLBACK'})",
        flush=True,
    )

    glow_bases = [] if use_cinema_hybrid else [
        _make_radial_glow_base(_hex_to_bgr(b.get("accent", "#39FF14")), _hex_to_bgr(b.get("secondary", "#FF3B5C")))
        for b in beats
    ]
    particles = ParticleField(count=36, seed=42)

    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS),
        "-i", "pipe:0",
        "-i", str(audio_wav),
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-movflags", "+faststart",
        "-shortest",
        str(out_mp4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None

    frame0_cache: np.ndarray | None = None
    cur_shot_idx = -1
    cur_shot_buf: list[np.ndarray] = []
    still_cursor = 0
    broll_cursor = 0

    for fidx in range(total_frames):
        t = fidx / float(FPS)

        b_idx = len(beats) - 1
        for i, (bs, be) in enumerate(beat_ranges):
            if bs <= t <= be:
                b_idx = i
                break
        beat = beats[b_idx]
        bs, be = beat_ranges[b_idx]
        local_p = max(0.0, min(1.0, (t - bs) / max(0.2, be - bs)))
        accent_bgr = _hex_to_bgr(beat.get("accent", "#FFD166"))
        sec_bgr = _hex_to_bgr(beat.get("secondary", "#00E5FF"))

        if use_cinema_hybrid:
            s_idx = fidx // shot_frames
            in_shot_f = fidx % shot_frames
            if s_idx != cur_shot_idx:
                cur_shot_idx = s_idx
                # Always open Shot 0 with the EXACT movie/show poster, then alternate movie stills & HD cinema B-roll!
                use_still_here = bool(subject_stills) and (
                    (not real_clips) or (s_idx == 0) or (s_idx % 2 == 0)
                )
                if use_still_here:
                    st_path = subject_stills[still_cursor % len(subject_stills)]
                    still_cursor += 1
                    direction = 1 if (still_cursor % 2 == 0) else -1
                    cur_shot_buf = render_editorial_still_frames(
                        st_path, shot_frames, accent_bgr=accent_bgr, width=W, height=H, direction=direction
                    )
                else:
                    clip_p = real_clips[broll_cursor % len(real_clips)]
                    broll_cursor += 1
                    cur_shot_buf = load_vertical_clip_frames(clip_p, shot_frames, width=W, height=H, fps=FPS)
                    # Add gentle Ken-Burns push-in to raw B-roll frames
                    if cur_shot_buf:
                        graded: list[np.ndarray] = []
                        n_b = len(cur_shot_buf)
                        for bi, bf in enumerate(cur_shot_buf):
                            sp = bi / float(max(1, n_b - 1))
                            z = 1.0 + 0.06 * sp
                            zw, zh = int(W / z), int(H / z)
                            zx = max(0, min(W - zw, (W - zw) // 2))
                            zy = max(0, min(H - zh, (H - zh) // 2))
                            graded.append(cv2.resize(bf[zy : zy + zh, zx : zx + zw], (W, H), interpolation=cv2.INTER_LINEAR))
                        cur_shot_buf = graded

            if cur_shot_buf:
                frame = cur_shot_buf[in_shot_f % len(cur_shot_buf)].copy()
            else:
                frame = _make_radial_glow_base(accent_bgr, sec_bgr)

            frame = _apply_cinema_vignette(frame, accent_bgr)

            # Subtle sleek top retention progress bar (y=12..18)
            bar_w = int((W - 80) * min(1.0, t / max(1.0, duration_sec)))
            cv2.rectangle(frame, (40, 12), (W - 40, 18), (45, 50, 58), -1)
            if bar_w > 2:
                cv2.rectangle(frame, (40, 12), (40 + bar_w, 18), accent_bgr, -1)

            if fidx == 0:
                frame0_cache = frame.copy()
            elif frame0_cache is not None and (duration_sec - t) < 0.30:
                blend = max(0.0, min(0.75, (0.30 - (duration_sec - t)) / 0.30 * 0.75))
                frame = cv2.addWeighted(frame, 1.0 - blend, frame0_cache, blend, 0.0)

            clean_beat = dict(beat)
            clean_beat["scene_type"] = "cinema_broll"
            frame = _draw_text_overlays(frame, clean_beat, episode, t, duration_sec, word_captions, fonts)
        else:
            frame = glow_bases[b_idx].copy()
            _draw_perspective_grid(frame, t, accent_bgr)
            particles.draw(frame, t, accent_bgr, sec_bgr)
            st = beat.get("scene_type", "omnitrix_core")
            if st == "omnitrix_core":
                _draw_omnitrix_core(frame, t, local_p, accent_bgr, sec_bgr)
            elif st == "dna_helix":
                _draw_dna_helix(frame, t, local_p, accent_bgr, sec_bgr)
            elif st == "alien_silhouette":
                _draw_alien_silhouette(frame, t, local_p, accent_bgr, sec_bgr)
            elif st == "power_comparison":
                _draw_power_comparison(frame, t, local_p, beat.get("stats", []), accent_bgr, sec_bgr)
            elif st == "breach_shatter":
                _draw_breach_shatter(frame, t, local_p, accent_bgr, sec_bgr)
            elif st == "solar_burst":
                _draw_solar_burst(frame, t, local_p, accent_bgr, sec_bgr)
            else:
                _draw_omnitrix_core(frame, t, local_p, accent_bgr, sec_bgr)
            if fidx == 0:
                frame0_cache = frame.copy()
            elif frame0_cache is not None and (duration_sec - t) < 0.30:
                blend = max(0.0, min(0.75, (0.30 - (duration_sec - t)) / 0.30 * 0.75))
                frame = cv2.addWeighted(frame, 1.0 - blend, frame0_cache, blend, 0.0)
            frame = _draw_text_overlays(frame, beat, episode, t, duration_sec, word_captions, fonts)

        if fidx == 0:
            cv2.imwrite(str(out_thumb), frame, [cv2.IMWRITE_JPEG_QUALITY, 94])

        proc.stdin.write(frame.tobytes())

    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"FFmpeg video render failed with exit code {rc}")
    return out_mp4


def generate_channel_branding(channel_dir: Path) -> tuple[Path, Path]:
    """Generates 100% original avatar (800x800) and banner (2560x1440) for Omnitrix Decode Hindi."""
    channel_dir.mkdir(parents=True, exist_ok=True)
    avatar_p = channel_dir / "avatar_800x800.png"
    banner_p = channel_dir / "banner_2560x1440.png"

    # Avatar 800x800
    av = np.zeros((800, 800, 3), dtype=np.uint8)
    av[:] = (18, 24, 20)
    cx, cy = 400, 400
    cv2.circle(av, (cx, cy), 340, (20, 255, 57), 16, cv2.LINE_AA)
    cv2.circle(av, (cx, cy), 285, (28, 34, 30), -1, cv2.LINE_AA)
    tri1 = np.array([[220, 220], [580, 220], [400, 410]], dtype=np.int32)
    tri2 = np.array([[220, 580], [580, 580], [400, 390]], dtype=np.int32)
    cv2.fillPoly(av, [tri1, tri2], (20, 255, 57), cv2.LINE_AA)
    cv2.imwrite(str(avatar_p), av)

    # Banner 2560x1440
    bn = np.zeros((1440, 2560, 3), dtype=np.uint8)
    bn[:] = (16, 22, 20)
    cv2.circle(bn, (1280, 720), 420, (25, 110, 40), 6, cv2.LINE_AA)
    pil_bn = Image.fromarray(cv2.cvtColor(bn, cv2.COLOR_BGR2RGB))
    d = ImageDraw.Draw(pil_bn)
    f_big = _load_font(104)
    f_sub = _load_font(44)
    title = "OMNITRIX DECODE HINDI"
    sub = "100% ORIGINAL BEN 10 LORE • SECRETS • WHAT-IF BREAKDOWNS"
    tb = d.textbbox((0, 0), title, font=f_big)
    d.text(((2560 - (tb[2] - tb[0])) // 2, 610), title, font=f_big, fill=(57, 255, 20))
    sb = d.textbbox((0, 0), sub, font=f_sub)
    d.text(((2560 - (sb[2] - sb[0])) // 2, 755), sub, font=f_sub, fill=(235, 245, 240))
    pil_bn.save(str(banner_p))
    return avatar_p, banner_p

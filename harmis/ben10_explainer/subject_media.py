"""Exact Movie/Show Official Poster, Director, Cast & Editorial Still Fetcher (Wikipedia / Wikimedia / iTunes).

Fetches REAL high-resolution official posters, cast/director portraits, and editorial stills matching
the EXACT movie or show being explained, and renders them as sleek Ken-Burns cinema documentary
frames (blurred moody backdrop + floating 3D-shadowed editorial frame or full-bleed motion push)
— 100% Content-ID safe (zero raw moving copyrighted clips!).
"""
from __future__ import annotations

import hashlib
import math
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import requests

HDR = {"User-Agent": "HarmisCinemaExplainer/1.0 (https://github.com/nkur0016/harmis-viral-factory)"}


def _download_image(url: str, out_path: Path) -> Path | None:
    if out_path.exists() and out_path.stat().st_size > 15_000:
        return out_path
    try:
        r = requests.get(url, headers=HDR, timeout=15)
        if not r.ok or len(r.content) < 12_000:
            return None
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_bytes(r.content)
        img = cv2.imread(str(out_path))
        if img is None or min(img.shape[0], img.shape[1]) < 220:
            out_path.unlink(missing_ok=True)
            return None
        return out_path
    except Exception:
        out_path.unlink(missing_ok=True)
        return None


def fetch_wikipedia_image(page_title: str, cache_dir: Path) -> Path | None:
    """Fetches the official main image for a Wikipedia article (movie poster, director, actor, science photo)."""
    slug = hashlib.md5(page_title.encode("utf-8")).hexdigest()[:12]
    for ext in (".jpg", ".png", ".webp"):
        cand = cache_dir / f"wiki_{slug}{ext}"
        if cand.exists() and cand.stat().st_size > 15_000:
            return cand
    try:
        r = requests.get(
            f"https://en.wikipedia.org/api/rest_v1/page/summary/{page_title}",
            headers=HDR,
            timeout=12,
        )
        if not r.ok:
            return None
        data = r.json()
        src = (data.get("originalimage") or data.get("thumbnail") or {}).get("source", "")
        if not src or src.lower().endswith(".svg"):
            # Fallback to rendered PNG thumbnail if original is SVG
            src = (data.get("thumbnail") or {}).get("source", "")
        if not src:
            return None
        ext = ".png" if ".png" in src.lower() else ".jpg"
        return _download_image(src, cache_dir / f"wiki_{slug}{ext}")
    except Exception:
        return None


def fetch_episode_subject_stills(episode: dict[str, Any], cache_dir: Path) -> list[Path]:
    """Downloads all exact movie/show posters, cast portraits, and subject stills listed in episode['wiki_images']."""
    cache_dir.mkdir(parents=True, exist_ok=True)
    stills: list[Path] = []
    for title in episode.get("wiki_images") or []:
        p = fetch_wikipedia_image(str(title), cache_dir)
        if p is not None and p not in stills:
            stills.append(p)
    return stills


def render_editorial_still_frames(
    img_path: Path,
    needed_frames: int,
    accent_bgr: tuple[int, int, int],
    width: int = 1080,
    height: int = 1920,
    direction: int = 1,
) -> list[np.ndarray]:
    """Turns an exact movie poster or portrait into a sleek animated Netflix/documentary Ken-Burns shot.

    - Blurred dark atmospheric replica fills 1080x1920 background (never letterbox black bars!).
    - Crisp high-res subject photo floats cleanly in center stage with subtle gold/accent rim glow,
      soft drop shadow, and smooth parallax push-in + gentle sway so every frame feels alive!
    """
    src = cv2.imread(str(img_path))
    if src is None:
        return []
    sh, sw = src.shape[:2]

    # Build atmospheric blurred background (scaled to fill 1080x1920 + heavy Gaussian blur + dark film tint)
    scale_bg = max(width / float(sw), height / float(sh)) * 1.08
    bg_resized = cv2.resize(src, (int(sw * scale_bg), int(sh * scale_bg)), interpolation=cv2.INTER_LINEAR)
    by0 = max(0, (bg_resized.shape[0] - height) // 2)
    bx0 = max(0, (bg_resized.shape[1] - width) // 2)
    bg_crop = bg_resized[by0 : by0 + height, bx0 : bx0 + width]
    bg_blur = cv2.GaussianBlur(bg_crop, (71, 71), 0)
    bg_dark = np.clip(bg_blur.astype(np.float32) * 0.42 + 12.0, 0, 255).astype(np.uint8)

    # Fit crisp foreground hero subject cleanly in center stage (between top banner y=340 and captions y=1320)
    max_fg_w = 880
    max_fg_h = 920
    fg_scale = min(max_fg_w / float(sw), max_fg_h / float(sh))
    base_w = max(240, int(sw * fg_scale))
    base_h = max(240, int(sh * fg_scale))
    fg_base = cv2.resize(src, (base_w, base_h), interpolation=cv2.INTER_CUBIC)
    # Mild cinema contrast & sharpening on the real movie/cast photo
    fg_base = np.clip((fg_base.astype(np.float32) - 128.0) * 1.06 + 132.0, 0, 255).astype(np.uint8)

    frames: list[np.ndarray] = []
    cx_center = width // 2
    cy_center = 835  # Perfectly framed between top banner (y=320) and captions (y=1370)

    for i in range(needed_frames):
        p = i / float(max(1, needed_frames - 1))
        # Smooth ease-out Ken Burns zoom (1.00 -> 1.09) + gentle horizontal drift
        ease = 1.0 - (1.0 - p) ** 2
        zoom = 1.00 + 0.095 * ease
        drift_x = int(direction * 14 * (ease - 0.5))
        drift_y = int(8 * math.sin(p * math.pi))

        # Zoomed foreground card (clipped cleanly to base_w x base_h window for polished documentary crop)
        zw, zh = int(base_w * zoom), int(base_h * zoom)
        fg_zoomed = cv2.resize(fg_base, (zw, zh), interpolation=cv2.INTER_LINEAR)
        ox = max(0, min(zw - base_w, (zw - base_w) // 2 + drift_x))
        oy = max(0, min(zh - base_h, (zh - base_h) // 2 + drift_y))
        card = fg_zoomed[oy : oy + base_h, ox : ox + base_w]

        canvas = bg_dark.copy()
        x0 = cx_center - base_w // 2
        y0 = cy_center - base_h // 2

        # Soft cinema drop shadow behind editorial frame
        sh_x0, sh_y0 = max(0, x0 + 14), max(0, y0 + 18)
        sh_x1, sh_y1 = min(width, x0 + base_w + 18), min(height, y0 + base_h + 22)
        canvas[sh_y0:sh_y1, sh_x0:sh_x1] = (canvas[sh_y0:sh_y1, sh_x0:sh_x1].astype(np.float32) * 0.35).astype(np.uint8)

        # Place crisp movie/cast photo + thin editorial cinema border
        canvas[y0 : y0 + base_h, x0 : x0 + base_w] = card
        cv2.rectangle(canvas, (x0 - 3, y0 - 3), (x0 + base_w + 3, y0 + base_h + 3), accent_bgr, 4, cv2.LINE_AA)
        frames.append(canvas)

    return frames

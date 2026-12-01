"""Stage 04: Bespoke Procedural 3D / Vector / Chart Visual Asset Engine (`04_visual_asset_engine.py`).

Generates 100% unique, non-repetitive supersampled scene canvases per storyboard scene (ZERO recycled stock loops!):
  - Short-Form scenes: 1296x2304 (1.2x supersampled 9:16 so 60fps camera zoom/pan stays razor-sharp)
  - Long-Form scenes:  2304x1296 (1.2x supersampled 16:9 for continuous Ken Burns / pan / orbit motion)
Supports 6 distinct procedural visual archetypes (`3d_cutaway`, `metric_hud`, `comparison_chart`,
`timeline_flow`, `schematic_grid`, `callout_plate`) tailored to each channel's benchmark palette.
"""
from __future__ import annotations

import json
import math
import re
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

from .common import load_channels_config


def _hex(c: str, alpha: int = 255) -> tuple[int, int, int, int]:
    h = c.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), alpha)


def _load_font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = (
        [
            "C:/Windows/Fonts/impact.ttf",
            "C:/Windows/Fonts/arialbd.ttf",
            "C:/Windows/Fonts/segoeuib.ttf",
            "/usr/local/share/fonts/oswald/Oswald.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        ]
        if bold
        else [
            "C:/Windows/Fonts/segoeui.ttf",
            "C:/Windows/Fonts/arial.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        ]
    )
    for fp in candidates:
        if Path(fp).exists():
            try:
                return ImageFont.truetype(fp, size=size)
            except Exception:
                continue
    return ImageFont.load_default()


def _project_3d(x: float, y: float, z: float, cx: float, cy: float, yaw: float, pitch: float, scale: float) -> tuple[float, float]:
    x1 = x * math.cos(yaw) + z * math.sin(yaw)
    z1 = -x * math.sin(yaw) + z * math.cos(yaw)
    y2 = y * math.cos(pitch) - z1 * math.sin(pitch)
    z2 = y * math.sin(pitch) + z1 * math.cos(pitch)
    fov = 4.2 / max(1.4, 4.2 + z2 * 0.45)
    return (cx + x1 * scale * fov, cy + y2 * scale * fov)


def _draw_scene_canvas(
    scene: dict[str, Any],
    idx: int,
    palette: dict[str, str],
    width: int,
    height: int,
    is_short: bool,
) -> Image.Image:
    bg = _hex(palette["bg"])
    surf = _hex(palette["surface"])
    acc = _hex(palette["accent"])
    sec = _hex(palette["secondary"])
    hi = _hex(palette["highlight"])
    ink = _hex(palette["ink"])
    muted = _hex(palette["muted"])

    im = Image.new("RGBA", (width, height), bg)
    dr = ImageDraw.Draw(im, "RGBA")

    step = 64 if is_short else 72
    offset = (idx * 19) % step
    grid_col = (sec[0], sec[1], sec[2], 24)
    for gx in range(offset, width, step):
        dr.line([(gx, 0), (gx, height)], fill=grid_col, width=1)
    for gy in range(offset, height, step):
        dr.line([(0, gy), (width, gy)], fill=grid_col, width=1)

    cx = width * 0.50
    cy = height * (0.31 if is_short else 0.53)
    for r_i in range(6, 0, -1):
        rad = (min(width, height) * 0.08) * r_i
        glow_c = acc if idx % 2 == 0 else sec
        dr.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=(glow_c[0], glow_c[1], glow_c[2], 14))

    pad_x = int(width * 0.08)
    top_y = int(height * (0.08 if is_short else 0.07))
    f_kicker = _load_font(int(width * (0.028 if is_short else 0.019)), bold=True)
    f_head = _load_font(int(width * (0.068 if is_short else 0.046)), bold=True)
    f_metric = _load_font(int(width * (0.095 if is_short else 0.068)), bold=True)
    f_body = _load_font(int(width * (0.028 if is_short else 0.020)), bold=False)

    pill_txt = f"{scene['scene_id']}  •  {scene.get('sub_callout', 'SYSTEM TELEMETRY')}"
    dr.rounded_rectangle([pad_x, top_y, pad_x + int(width * (0.66 if is_short else 0.44)), top_y + int(height * 0.042)], radius=12, fill=surf, outline=acc, width=3)
    dr.text((pad_x + 20, top_y + 8), pill_txt[:38], font=f_kicker, fill=hi)
    dr.text((pad_x, top_y + int(height * 0.055)), scene.get("headline", "MECHANISM")[:28], font=f_head, fill=ink)

    vmode = scene.get("visual_mode", "3d_cutaway")
    art_cy = height * (0.31 if is_short else 0.56)
    art_w = width * (0.76 if is_short else 0.54)
    art_cx = width * (0.50 if is_short else 0.62)

    if not is_short:
        card_x1, card_y1 = pad_x, int(height * 0.30)
        card_x2, card_y2 = int(width * 0.36), int(height * 0.80)
        dr.rounded_rectangle([card_x1, card_y1, card_x2, card_y2], radius=22, fill=(surf[0], surf[1], surf[2], 230), outline=sec, width=3)
        words = scene.get("narration_line", "").split()
        lines, cur_ln = [], []
        for w in words:
            cur_ln.append(w)
            if len(" ".join(cur_ln)) > 28:
                lines.append(" ".join(cur_ln[:-1]))
                cur_ln = [w]
        if cur_ln:
            lines.append(" ".join(cur_ln))
        ty = card_y1 + 36
        dr.text((card_x1 + 28, ty), "KEY MECHANISM", font=f_kicker, fill=acc)
        ty += 48
        for ln in lines[:8]:
            dr.text((card_x1 + 28, ty), ln, font=f_body, fill=ink)
            ty += int(height * 0.038)

    if vmode == "3d_cutaway":
        yaw = 0.45 + idx * 0.31
        pitch = 0.32 + (idx % 4) * 0.08
        sc = art_w * 0.24
        for ring in range(-3, 4):
            pts = []
            r_rad = 1.15 - abs(ring) * 0.08
            for step_a in range(0, 370, 12):
                rad = math.radians(step_a)
                px, py = _project_3d(r_rad * math.cos(rad), ring * 0.34, r_rad * math.sin(rad), art_cx, art_cy, yaw, pitch, sc)
                pts.append((px, py))
            col = acc if ring == 0 else (sec if ring % 2 == 0 else hi)
            dr.line(pts, fill=col, width=5 if ring == 0 else 3)
        for rib in range(0, 360, 45):
            rad = math.radians(rib)
            rib_pts = []
            for ring in range(-3, 4):
                r_rad = 1.15 - abs(ring) * 0.08
                rib_pts.append(_project_3d(r_rad * math.cos(rad), ring * 0.34, r_rad * math.sin(rad), art_cx, art_cy, yaw, pitch, sc))
            dr.line(rib_pts, fill=(ink[0], ink[1], ink[2], 140), width=2)
        dr.ellipse([art_cx - 26, art_cy - 26, art_cx + 26, art_cy + 26], fill=hi, outline=ink, width=4)

    elif vmode == "comparison_chart":
        box_w = int(art_w * 0.88)
        box_h = int(height * (0.20 if is_short else 0.46))
        bx1, by1 = int(art_cx - box_w // 2), int(art_cy - box_h // 2)
        dr.rounded_rectangle([bx1, by1, bx1 + box_w, by1 + box_h], radius=20, fill=surf, outline=acc, width=3)
        bars = [
            ("UNCONTROLLED BASELINE", 0.28 + (idx % 3) * 0.07, acc),
            ("INDUSTRY AVERAGE", 0.54, sec),
            ("TIER-1 ENGINEERED SPEC", 0.93, hi),
        ]
        row_h = box_h // 4
        for bi, (lbl, frac, bcol) in enumerate(bars):
            ry = by1 + 26 + bi * (row_h + 12)
            dr.text((bx1 + 28, ry), lbl, font=f_kicker, fill=ink)
            bar_max = box_w - 64
            dr.rounded_rectangle([bx1 + 28, ry + 34, bx1 + 28 + bar_max, ry + 66], radius=10, fill=bg)
            dr.rounded_rectangle([bx1 + 28, ry + 34, bx1 + 28 + int(bar_max * frac), ry + 66], radius=10, fill=bcol)

    elif vmode == "metric_hud":
        nums = re.findall(r"\$?[0-9][0-9,.]*[%A-Za-z/]*", scene.get("sub_callout", "") + " " + scene.get("narration_line", ""))
        hero_val = (nums[0] if nums else f"${(idx * 45 + 120):,}").upper()[:12]
        rad = int(art_w * 0.30)
        dr.ellipse([art_cx - rad, art_cy - rad, art_cx + rad, art_cy + rad], fill=surf, outline=acc, width=8)
        dr.arc([art_cx - rad - 18, art_cy - rad - 18, art_cx + rad + 18, art_cy + rad + 18], start=-90, end=195 + (idx * 17) % 120, fill=hi, width=10)
        bbox = dr.textbbox((0, 0), hero_val, font=f_metric)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        dr.text((art_cx - tw / 2, art_cy - th / 2 - 12), hero_val, font=f_metric, fill=hi)

    elif vmode == "timeline_flow":
        steps = ["01 THRESHOLD", "02 BUFFER", "03 LOCK", "04 VERIFIED"]
        span_w = int(art_w * 0.86)
        sx0 = int(art_cx - span_w // 2)
        dr.line([(sx0, art_cy), (sx0 + span_w, art_cy)], fill=sec, width=8)
        active_step = idx % 4
        for si, st_lbl in enumerate(steps):
            px = sx0 + int(span_w * (si / 3.0))
            r_n = 32 if si == active_step else 22
            col = hi if si == active_step else acc
            dr.ellipse([px - r_n, art_cy - r_n, px + r_n, art_cy + r_n], fill=col, outline=ink, width=4)
            dr.text((px - 68, art_cy + 44 if si % 2 == 0 else art_cy - 76), st_lbl, font=f_kicker, fill=ink)

    elif vmode == "schematic_grid":
        bw, bh = int(art_w * 0.82), int(height * (0.19 if is_short else 0.44))
        x0, y0 = int(art_cx - bw // 2), int(art_cy - bh // 2)
        dr.rounded_rectangle([x0, y0, x0 + bw, y0 + bh], radius=18, fill=surf, outline=sec, width=4)
        wave_pts = []
        freq = 2.0 + (idx % 5) * 0.65
        for wx in range(x0 + 24, x0 + bw - 24, 8):
            u = (wx - x0) / max(1.0, bw)
            wy = art_cy + math.sin(u * math.pi * 2 * freq + idx) * (bh * 0.28) * math.sin(u * math.pi)
            wave_pts.append((wx, wy))
        dr.line(wave_pts, fill=hi, width=6)
        dr.line([(x0 + 24, art_cy), (x0 + bw - 24, art_cy)], fill=(muted[0], muted[1], muted[2], 110), width=2)

    else:
        bw, bh = int(art_w * 0.84), int(height * (0.19 if is_short else 0.42))
        x0, y0 = int(art_cx - bw // 2), int(art_cy - bh // 2)
        dr.rounded_rectangle([x0, y0, x0 + bw, y0 + bh], radius=24, fill=surf, outline=hi, width=5)
        dr.rectangle([x0, y0, x0 + 20, y0 + bh], fill=acc)
        dr.text((x0 + 44, y0 + 36), scene.get("sub_callout", "CRITICAL INSIGHT"), font=f_kicker, fill=hi)
        snippet = " ".join(scene.get("narration_line", "").split()[:11]) + "..."
        dr.text((x0 + 44, y0 + 92), snippet[:48], font=f_body, fill=ink)
        if len(snippet) > 48:
            dr.text((x0 + 44, y0 + 138), snippet[48:96], font=f_body, fill=muted)

    if is_short:
        fy = int(height * 0.84)
        dr.rounded_rectangle([pad_x, fy, width - pad_x, fy + 86], radius=18, fill=(surf[0], surf[1], surf[2], 225), outline=sec, width=3)
        dr.text((pad_x + 24, fy + 24), "FULL 9-MIN 3D BREAKDOWN LINKED ABOVE TITLE", font=f_kicker, fill=hi)

    return im.convert("RGB")


def generate_visual_assets(channel_id: str, storyboard: dict[str, Any], run_dir: Path) -> dict[str, Any]:
    ch_cfg = load_channels_config()["channels"][channel_id]
    palette = ch_cfg["visual_style"]["palette"]

    s_img_dir = run_dir / "assets_short"
    l_img_dir = run_dir / "assets_long"
    s_img_dir.mkdir(parents=True, exist_ok=True)
    l_img_dir.mkdir(parents=True, exist_ok=True)

    short_paths: list[str] = []
    for idx, sc in enumerate(storyboard["short"]["scenes"], start=1):
        out_p = s_img_dir / f"{sc['scene_id']}.jpg"
        img = _draw_scene_canvas(sc, idx, palette, width=1296, height=2304, is_short=True)
        img.save(out_p, quality=93)
        sc["image_path"] = str(out_p)
        short_paths.append(str(out_p))

    long_paths: list[str] = []
    for idx, sc in enumerate(storyboard["long"]["scenes"], start=1):
        out_p = l_img_dir / f"{sc['scene_id']}.jpg"
        img = _draw_scene_canvas(sc, idx + 100, palette, width=2304, height=1296, is_short=False)
        img.save(out_p, quality=92)
        sc["image_path"] = str(out_p)
        long_paths.append(str(out_p))

    (run_dir / "02_storyboard.json").write_text(json.dumps(storyboard, indent=2), encoding="utf-8")
    manifest = {
        "short_images_count": len(short_paths),
        "long_images_count": len(long_paths),
        "short_supersample_res": "1296x2304",
        "long_supersample_res": "2304x1296",
    }
    (run_dir / "04_visual_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest

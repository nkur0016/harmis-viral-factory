#!/usr/bin/env python3
"""Composite cinema-grade 800x800 Avatars & 2560x1440 YouTube Banners (1546x423 mobile-safe typography)
and viral niche setup packs for ALL 11 channels (in1..in5, us1..us5, livecut)."""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

ROOT = Path(r"C:\GAMES\project harmis")
CHANNELS_DIR = ROOT / "channels"
VAULT_KITS = Path(r"D:\Harmis-Autonomous-OS\CHANNEL_BRAND_KITS")
MASTER_JSON = CHANNELS_DIR / "viral_branding_master.json"
ASSETS_MAP_JSON = CHANNELS_DIR / "generated_art_map.json"


def hex_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def load_font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = (
        [
            r"C:\Windows\Fonts\segoeuib.ttf",
            r"C:\Windows\Fonts\arialbd.ttf",
            r"C:\Windows\Fonts\bahnschrift.ttf",
            r"C:\Windows\Fonts\calibrib.ttf",
        ]
        if bold
        else [
            r"C:\Windows\Fonts\seguisb.ttf",
            r"C:\Windows\Fonts\segoeui.ttf",
            r"C:\Windows\Fonts\arial.ttf",
        ]
    )
    for fp in candidates:
        if Path(fp).exists():
            try:
                return ImageFont.truetype(fp, size)
            except Exception:
                pass
    return ImageFont.load_default()


def fit_font(
    draw: ImageDraw.ImageDraw,
    text: str,
    max_w: int,
    start_size: int,
    min_size: int = 18,
    bold: bool = True,
) -> tuple[ImageFont.FreeTypeFont | ImageFont.ImageFont, tuple[int, int, int, int]]:
    size = start_size
    while size > min_size:
        font = load_font(size, bold=bold)
        bb = draw.textbbox((0, 0), text, font=font)
        if (bb[2] - bb[0]) <= max_w:
            return font, bb
        size -= 2
    font = load_font(min_size, bold=bold)
    bb = draw.textbbox((0, 0), text, font=font)
    return font, bb


def build_avatar(src_img: Path | None, dst_path: Path, accent_hex: str) -> None:
    W, H = 800, 800
    if src_img and src_img.exists():
        im = Image.open(src_img).convert("RGBA")
        # Center square crop
        side = min(im.width, im.height)
        left = (im.width - side) // 2
        top = (im.height - side) // 2
        im = im.crop((left, top, left + side, top + side)).resize((W, H), Image.Resampling.LANCZOS)
        im = ImageEnhance.Contrast(im).enhance(1.08)
        im = ImageEnhance.Sharpness(im).enhance(1.12)
    else:
        im = Image.new("RGBA", (W, H), (14, 18, 28, 255))

    # Crisp subtle accent circular ring (visible cleanly in YouTube's circular avatar mask)
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    ac = hex_rgb(accent_hex)
    draw.ellipse((24, 24, W - 24, H - 24), outline=(*ac, 185), width=10)
    im = Image.alpha_composite(im, overlay).convert("RGB")
    dst_path.parent.mkdir(parents=True, exist_ok=True)
    im.save(dst_path, "PNG", optimize=True)


def build_banner(
    bg_img: Path | None,
    avatar_img: Path | None,
    dst_path: Path,
    cfg: dict[str, Any],
) -> None:
    W, H = 2560, 1440
    ac = hex_rgb(cfg["accent"])
    sec = hex_rgb(cfg["secondary"])

    if bg_img and bg_img.exists():
        bg = Image.open(bg_img).convert("RGBA")
        # Cover-fit 2560x1440
        target_ratio = W / H
        src_ratio = bg.width / bg.height
        if src_ratio > target_ratio:
            new_w = int(bg.height * target_ratio)
            x0 = (bg.width - new_w) // 2
            bg = bg.crop((x0, 0, x0 + new_w, bg.height))
        else:
            new_h = int(bg.width / target_ratio)
            y0 = (bg.height - new_h) // 2
            bg = bg.crop((0, y0, bg.width, y0 + new_h))
        bg = bg.resize((W, H), Image.Resampling.LANCZOS)
    else:
        bg = Image.new("RGBA", (W, H), (10, 14, 22, 255))

    # Smooth dark center scrim inside YouTube safe band (keeps typography razor-legible on Mobile/Desktop/TV)
    scrim = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sdraw = ImageDraw.Draw(scrim)
    sdraw.rectangle((0, 0, W, H), fill=(6, 9, 16, 105))
    # Subtle focused center capsule behind safe zone (1546x423 centered: x=507..2053, y=508..931)
    sdraw.rounded_rectangle((540, 520, 2020, 920), radius=36, fill=(8, 12, 20, 165), outline=(*ac, 120), width=3)
    scrim = scrim.filter(ImageFilter.GaussianBlur(radius=1.5))
    canvas = Image.alpha_composite(bg, scrim)

    # Top & bottom subtle accent bars
    draw = ImageDraw.Draw(canvas)
    draw.rectangle((0, 0, W, 14), fill=(*ac, 240))
    draw.rectangle((0, H - 14, W, H), fill=(*ac, 240))

    # Composite circular mini-emblem on left inside safe zone (raw square crop -> single razor-crisp ring)
    text_x = 610
    if avatar_img and avatar_img.exists():
        raw_av = Image.open(avatar_img).convert("RGBA")
        side = min(raw_av.width, raw_av.height)
        lx = (raw_av.width - side) // 2
        ty = (raw_av.height - side) // 2
        av = raw_av.crop((lx, ty, lx + side, ty + side)).resize((248, 248), Image.Resampling.LANCZOS)
        mask = Image.new("L", (248, 248), 0)
        ImageDraw.Draw(mask).ellipse((0, 0, 248, 248), fill=255)
        ring = Image.new("RGBA", (264, 264), (0, 0, 0, 0))
        ImageDraw.Draw(ring).ellipse((0, 0, 263, 263), fill=(*ac, 235))
        ring.paste(av, (8, 8), mask)
        canvas.alpha_composite(ring, (592, 588))
        text_x = 898

    # Badge pill (auto-fit + exact vertical centering using bbox top offset)
    max_tw = 1975 - text_x
    badge_txt = cfg["badge"].upper()
    badge_font, bbb = fit_font(draw, badge_txt, max_tw - 48, start_size=26, min_size=18, bold=True)
    bw, bh = bbb[2] - bbb[0], bbb[3] - bbb[1]
    px, py = 22, 12
    pill_y = 574
    draw.rounded_rectangle(
        (text_x, pill_y, text_x + bw + px * 2, pill_y + bh + py * 2),
        radius=12,
        fill=(*sec, 245),
    )
    draw.text((text_x + px - bbb[0], pill_y + py - bbb[1]), badge_txt, font=badge_font, fill=(10, 14, 22, 255))

    # Main Channel Title (bold, high contrast, auto-fit, exact visual baseline spacing)
    title_txt = cfg["name"].upper()
    tfont, tbb = fit_font(draw, title_txt, max_tw, start_size=90, min_size=48, bold=True)
    title_top = pill_y + bh + py * 2 + 24
    title_draw_y = title_top - tbb[1]
    title_bottom = title_top + (tbb[3] - tbb[1])
    draw.text((text_x + 4 - tbb[0], title_draw_y + 4), title_txt, font=tfont, fill=(0, 0, 0, 215))
    draw.text((text_x - tbb[0], title_draw_y), title_txt, font=tfont, fill=(248, 250, 252, 255))

    # Tagline (clean 22px air below title visual bottom)
    tag_txt = cfg["tagline"].upper()
    sub_font, sbb = fit_font(draw, tag_txt, max_tw, start_size=29, min_size=19, bold=False)
    tag_top = title_bottom + 24
    tag_draw_y = tag_top - sbb[1]
    tag_bottom = tag_top + (sbb[3] - sbb[1])
    draw.text((text_x - sbb[0], tag_draw_y), tag_txt, font=sub_font, fill=(226, 232, 240, 248))

    # Primary Handle + CTA (clean 20px air below tagline)
    handle_txt = f"{cfg['handles'][0]}   •   SUBSCRIBE FOR DAILY DROPS"
    handle_font, hbb = fit_font(draw, handle_txt, max_tw, start_size=27, min_size=18, bold=True)
    handle_top = tag_bottom + 20
    draw.text((text_x - hbb[0], handle_top - hbb[1]), handle_txt, font=handle_font, fill=(*ac, 255))

    dst_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(dst_path, "PNG", optimize=True)


def write_setup_md(slot: str, cfg: dict[str, Any], out_dir: Path) -> None:
    md = [
        f"# {cfg['name']} ({slot.upper()} · {cfg['region']}) — Viral Channel Brand Kit\n",
        f"- **Channel Name:** `{cfg['name']}`",
        f"- **Top Handles:** `{'` · `'.join(cfg['handles'])}`",
        f"- **Country / Region:** `{cfg['country']}`",
        f"- **Tagline:** `{cfg['tagline']}`",
        f"- **Avatar (`800×800`):** `{out_dir / 'avatar_800x800.png'}`",
        f"- **Banner (`2560×1440`, 1546×423 safe-zone):** `{out_dir / 'banner_2560x1440.png'}`\n",
        "## Viral About / Channel Description (Auto-Applied via YouTube API)",
        "```text",
        cfg["description"],
        "```\n",
        "## Channel SEO Keywords (Auto-Applied via YouTube API)",
        "```text",
        cfg["keywords"],
        "```\n",
        "## 1-Click Connect & Auto-Apply Branding",
        f"- Connect Channel: `http://localhost:8765/auth/{slot}`",
        f"- Auto-Apply Banner + Bio + Keywords via API: `python tools\\apply_channel_branding.py {slot}`",
    ]
    (out_dir / "channel_setup.md").write_text("\n".join(md) + "\n", encoding="utf-8")


def main() -> int:
    master = json.loads(MASTER_JSON.read_text(encoding="utf-8"))
    art_map = json.loads(ASSETS_MAP_JSON.read_text(encoding="utf-8")) if ASSETS_MAP_JSON.exists() else {}
    VAULT_KITS.mkdir(parents=True, exist_ok=True)

    built_cards: list[tuple[str, dict[str, Any], Path, Path]] = []
    for slot, cfg in master.items():
        ch_dir = Path(r"D:\stream-clip-factory\brand") if slot == "livecut" else (CHANNELS_DIR / cfg["id"])
        ch_dir.mkdir(parents=True, exist_ok=True)
        entry = art_map.get(slot) or {}
        av_src = Path(entry["avatar"]) if entry.get("avatar") and Path(entry["avatar"]).exists() else None
        bg_src = Path(entry["banner_bg"]) if entry.get("banner_bg") and Path(entry["banner_bg"]).exists() else None
        prebuilt_bn = (
            Path(entry["prebuilt_banner"])
            if entry.get("prebuilt_banner") and Path(entry["prebuilt_banner"]).exists()
            else None
        )

        av_dst = ch_dir / "avatar_800x800.png"
        bn_dst = ch_dir / "banner_2560x1440.png"
        if prebuilt_bn and av_src:
            # Preserve bespoke already-finished banner & logo (e.g., LiveCut Verdict)
            im_av = Image.open(av_src).convert("RGB").resize((800, 800), Image.Resampling.LANCZOS)
            im_av.save(av_dst, "PNG", optimize=True)
            im_bn = Image.open(prebuilt_bn).convert("RGB").resize((2560, 1440), Image.Resampling.LANCZOS)
            im_bn.save(bn_dst, "PNG", optimize=True)
        else:
            if av_src:
                build_avatar(av_src, av_dst, cfg["accent"])
            elif not av_dst.exists():
                build_avatar(None, av_dst, cfg["accent"])
            build_banner(bg_src, av_src if av_src else (av_dst if av_dst.exists() else None), bn_dst, cfg)
        write_setup_md(slot, cfg, ch_dir)

        # Mirror clean ready pack into D:\Harmis-Autonomous-OS\CHANNEL_BRAND_KITS
        safe_name = f"{slot}_{cfg['name'].replace(' ', '_').replace('&', 'and')}"
        vdir = VAULT_KITS / safe_name
        vdir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(av_dst, vdir / "avatar_800x800.png")
        shutil.copy2(bn_dst, vdir / "banner_2560x1440.png")
        shutil.copy2(ch_dir / "channel_setup.md", vdir / "channel_setup.md")
        built_cards.append((slot, cfg, av_dst, bn_dst))
        print(f"[BRAND OK] {slot:7s} -> {cfg['name']:20s} | avatar={av_src is not None} | banner={bg_src is not None or prebuilt_bn is not None}", flush=True)

    # Build a crisp 11-Channel Master Brand Showcase Contact Sheet (2 columns x 6 rows)
    cell_w, cell_h, pad = 960, 320, 20
    cols = 2
    rows = (len(built_cards) + 1) // 2
    grid = Image.new("RGB", (cols * cell_w + (cols + 1) * pad, rows * cell_h + (rows + 1) * pad + 84), (10, 13, 20))
    gdraw = ImageDraw.Draw(grid)
    gdraw.text((pad, 20), "HARMIS 11-CHANNEL VIRAL BRAND SHOWCASE (AVATARS + 2560x1440 BANNERS)", font=load_font(34, True), fill=(248, 250, 252))
    for idx, (slot, cfg, av_p, bn_p) in enumerate(built_cards):
        r, c = divmod(idx, cols)
        x0 = pad + c * (cell_w + pad)
        y0 = 84 + pad + r * (cell_h + pad)
        # Paste center safe strip of banner (1546x423 -> scaled to 720x220) + circular avatar (200x200)
        bn = Image.open(bn_p).convert("RGB").crop((480, 480, 2080, 960)).resize((700, 210), Image.Resampling.LANCZOS)
        av = Image.open(av_p).convert("RGB").resize((210, 210), Image.Resampling.LANCZOS)
        gdraw.rounded_rectangle((x0, y0, x0 + cell_w, y0 + cell_h), radius=14, fill=(18, 24, 38), outline=hex_rgb(cfg["accent"]), width=2)
        grid.paste(av, (x0 + 18, y0 + 18))
        grid.paste(bn, (x0 + 242, y0 + 18))
        gdraw.text((x0 + 18, y0 + 244), f"{slot.upper()} · {cfg['name']}  ({cfg['handles'][0]})", font=load_font(24, True), fill=(248, 250, 252))
        gdraw.text((x0 + 18, y0 + 278), cfg["tagline"][:72], font=load_font(18, False), fill=(148, 163, 184))
    grid_path = VAULT_KITS / "BRAND_SHOWCASE_GRID.png"
    grid.save(grid_path, "PNG", optimize=True)
    print(f"[SHOWCASE OK] {grid_path}", flush=True)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

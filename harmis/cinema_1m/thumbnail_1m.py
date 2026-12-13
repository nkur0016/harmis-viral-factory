"""High-CTR 1M YouTube Thumbnail (`1280x720`) & Shorts Frame-0 Cover (`1080x1920`) Generator."""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFont

FONT_CANDIDATES = (
    r"C:\Windows\Fonts\impact.ttf",
    r"C:\Windows\Fonts\segoeuib.ttf",
    r"C:\Windows\Fonts\arialbd.ttf",
    r"C:\Windows\Fonts\calibrib.ttf",
)


def _load_font(size: int) -> ImageFont.FreeTypeFont:
    for p in FONT_CANDIDATES:
        if Path(p).exists():
            return ImageFont.truetype(p, size=size)
    return ImageFont.load_default()


def _apply_radial_vignette(img: Image.Image, strength: float = 0.55) -> Image.Image:
    w, h = img.size
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    edge_h = int(h * 0.28)
    for y in range(edge_h):
        a = int(210 * strength * ((1.0 - y / float(max(1, edge_h))) ** 1.35))
        draw.line([(0, y), (w, y)], fill=(4, 6, 12, a))
    for y in range(h - edge_h, h):
        frac = (y - (h - edge_h)) / float(max(1, edge_h))
        a = int(230 * strength * (frac ** 1.35))
        draw.line([(0, y), (w, y)], fill=(4, 6, 12, a))
    return Image.alpha_composite(img.convert("RGBA"), overlay)


def build_1m_thumbnail(
    hero_still: Path,
    out_path: Path,
    hook_words: str,
    accent_rgb: tuple[int, int, int] = (250, 204, 21),
    width: int = 1280,
    height: int = 720,
) -> Path:
    """Render a dramatic, high-CTR 1M thumbnail with 2-4 huge words over the Blender 3D hero frame."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    base = Image.open(hero_still).convert("RGB")
    bw, bh = base.size
    scale = max(width / bw, height / bh)
    nw, nh = int(round(bw * scale)), int(round(bh * scale))
    base = base.resize((nw, nh), Image.Resampling.LANCZOS)
    x0 = max(0, (nw - width) // 2)
    y0 = max(0, (nh - height) // 2)
    base = base.crop((x0, y0, x0 + width, y0 + height))

    base = ImageEnhance.Contrast(base).enhance(1.18)
    base = ImageEnhance.Color(base).enhance(1.15)
    canvas = _apply_radial_vignette(base, strength=0.72)

    words = [w.strip().upper() for w in hook_words.split() if w.strip()][:4]
    if words:
        draw = ImageDraw.Draw(canvas)
        f_sz = int(height * (0.105 if width < height else 0.145))
        font = _load_font(f_sz)
        lines: list[str] = []
        if len(words) <= 2:
            lines.append(" ".join(words))
        else:
            mid = (len(words) + 1) // 2
            lines.append(" ".join(words[:mid]))
            lines.append(" ".join(words[mid:]))

        y_start = int(height * (0.11 if width < height else 0.65))
        line_step = int(f_sz * 1.08)
        for li, ln in enumerate(lines):
            tw = draw.textlength(ln, font=font)
            tx = int((width - tw) / 2)
            ty = y_start + li * line_step
            col = (*accent_rgb, 255) if li == len(lines) - 1 else (255, 255, 255, 255)
            # Crisp dark outline + heavy drop shadow for 120px mobile legibility
            draw.text((tx + 5, ty + 6), ln, font=font, fill=(0, 0, 0, 235))
            draw.text((tx, ty), ln, font=font, fill=col, stroke_width=max(3, f_sz // 22), stroke_fill=(8, 10, 16, 255))

    canvas.convert("RGB").save(out_path, quality=92)
    return out_path

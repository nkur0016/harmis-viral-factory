"""Builds a 16:9 YouTube Long-Form compilation video from rendered Editorial Shorts + chapter timestamps.
  python -m harmis.longform output/2026-11-22_mirror-prompt-editorial output/2026-11-22_upi-scam-editorial ...
"""
import datetime as dt
import json
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .config import OUTPUT_DIR

FONT_BOLD = r"C:\Windows\Fonts\seguibl.ttf"
FONT_REG = r"C:\Windows\Fonts\segoeui.ttf"


def dur(p: Path) -> float:
    return float(subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)]
    ).strip())


def make_panel(title: str, idx: int, total: int, handle: str, out_png: Path):
    """1920x1080 Obsidian Editorial backdrop with frosted glass chapter card (9:16 video sits on left x=80..688)."""
    w, h = 1920, 1080
    im = Image.new("RGB", (w, h), (6, 6, 9))
    glow = Image.new("RGB", (w, h), (0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([1100, -180, 2000, 720], fill=(200, 95, 20))   # warm studio amber rim
    gd.ellipse([-220, 480, 680, 1280], fill=(0, 140, 210))   # cool studio cyan rim
    glow = glow.filter(ImageFilter.GaussianBlur(190))
    im = Image.blend(im, glow, 0.28)
    d = ImageDraw.Draw(im)

    # subtle engineering grid lines
    for gx in range(0, w, 64):
        d.line([(gx, 0), (gx, h)], fill=(18, 20, 28), width=1)
    for gy in range(0, h, 64):
        d.line([(0, gy), (w, gy)], fill=(18, 20, 28), width=1)

    f_tag = ImageFont.truetype(FONT_BOLD, 30)
    f_h = ImageFont.truetype(FONT_BOLD, 60)
    f_sub = ImageFont.truetype(FONT_REG, 34)

    rx = 760
    # Obsidian frosted glass card with crisp emerald border
    d.rounded_rectangle([rx, 130, 1820, 950], radius=34, fill=(14, 16, 23), outline=(24, 201, 56), width=3)
    d.rounded_rectangle([rx + 52, 190, rx + 320, 250], radius=99, fill=(24, 201, 56))
    d.text((rx + 186, 220), f"SYSTEM {idx:02d} / {total:02d}", font=f_tag, fill=(6, 6, 9), anchor="mm")

    clean_title = "".join(ch for ch in title if ord(ch) < 0x2600 or ch in "₹→")
    words, lines, cur = clean_title.split(), [], ""
    for wd in words:
        t = (cur + " " + wd).strip()
        if d.textlength(t, font=f_h) <= 960:
            cur = t
        else:
            lines.append(cur)
            cur = wd
    if cur:
        lines.append(cur)
    y = 320
    for ln in lines[:4]:
        d.text((rx + 52, y), ln, font=f_h, fill=(255, 255, 255))
        y += 82

    d.line([(rx + 52, 705), (1765, 705)], fill=(42, 48, 62), width=2)
    d.text((rx + 52, 745), f"Free PDF Playbooks & Official Links -> {handle}", font=f_sub, fill=(24, 201, 56))
    d.text((rx + 52, 810), "Daily AI Systems, Scam Shields & Tech Hacks · Subscribe", font=f_sub, fill=(175, 184, 204))
    im.save(out_png)


def build_longform(folders: list[Path], out_dir: Path, title: str):
    out_dir.mkdir(parents=True, exist_ok=True)
    segs, chapters, t = [], [], 0.0
    total = len(folders)
    for i, f in enumerate(folders, 1):
        s = json.loads((f / "script.json").read_text(encoding="utf-8-sig"))
        mp4 = f / "video.mp4"
        d = dur(mp4)
        ch_title = s["yt_title"].replace("#shorts", "").strip()
        mm, ss = divmod(int(t), 60)
        chapters.append(f"{mm:02d}:{ss:02d} {ch_title}")
        t += d

        bg = out_dir / f"bg_{i:02d}.png"
        make_panel(ch_title, i, total, s.get("handle", "@neuralvortex_ai"), bg)
        seg = out_dir / f"seg_{i:02d}.mp4"
        subprocess.run([
            "ffmpeg", "-y", "-v", "error", "-loop", "1", "-i", str(bg), "-i", str(mp4),
            "-filter_complex", "[1:v]scale=608:1080[fg];[0:v][fg]overlay=80:0:shortest=1[v]",
            "-map", "[v]", "-map", "1:a", "-c:v", "libx264", "-preset", "fast", "-crf", "18",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-r", "30", str(seg)
        ], check=True)
        segs.append(seg)

    lst = out_dir / "concat.txt"
    lst.write_text("".join(f"file '{p.resolve().as_posix()}'\n" for p in segs), encoding="utf-8")
    final = out_dir / "longform.mp4"
    subprocess.run([
        "ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst),
        "-c", "copy", "-movflags", "+faststart", str(final)
    ], check=True)

    desc = (f"{title}\n\nChapters:\n" + "\n".join(chapters) +
            "\n\nFree PDF guides & official links: https://www.instagram.com/neuralvortex_ai/\n"
            "All tools & offers belong to their official providers.")
    meta = {"yt_title": title, "yt_description": desc, "chapters": chapters, "duration_s": round(t, 1)}
    (out_dir / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    print("DONE:", final, f"({round(t, 1)}s)")
    return final


if __name__ == "__main__":
    dirs = [Path(a).resolve() for a in sys.argv[1:]]
    if not dirs:
        dirs = sorted(OUTPUT_DIR.glob("*-editorial"))
    out = OUTPUT_DIR / f"{dt.date.today()}_editorial-compilation"
    build_longform(dirs, out, "AI Systems, Scam Shields & Free Tech Hacks (Full Guide 2026)")

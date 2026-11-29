"""Faceless 9:16 renderer: animated background, pop-in headline cards, number badges,
karaoke word captions, progress bar, CTA comment bubble. Pillow frames piped into FFmpeg."""
import json
import math
import random
import subprocess
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .config import W, H, FPS
from .tts import synthesize

FONT_DIR = Path(r"C:\Windows\Fonts")
F_BLACK = str(FONT_DIR / "ariblk.ttf")
F_BOLD = str(FONT_DIR / "seguibl.ttf")
F_IMPACT = str(FONT_DIR / "impact.ttf")

BG_TOP = (8, 10, 28)
BG_BOT = (28, 6, 52)
ACCENT = (255, 214, 10)      # yellow
ACCENT2 = (0, 229, 255)      # cyan
RED = (255, 45, 85)
WHITE = (255, 255, 255)


@lru_cache(maxsize=64)
def font(path, size):
    return ImageFont.truetype(path, size)


def ffprobe_duration(p):
    out = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                   "-of", "csv=p=0", str(p)])
    return float(out.strip())


# ---------------------------------------------------------------- audio
def build_audio(beats, work: Path, gap=0.06):
    """TTS each beat separately -> exact beat boundaries. Returns (wav, timeline, words)."""
    work = Path(work).resolve()
    work.mkdir(parents=True, exist_ok=True)
    parts, timeline, words, t = [], [], [], 0.0
    for i, b in enumerate(beats):
        mp3 = work / f"beat_{i:02d}.mp3"
        ws = synthesize(b["voice"], mp3)
        d = ffprobe_duration(mp3)
        timeline.append((t, t + d + gap))
        for w in ws:
            words.append({"word": w["word"], "start": w["start"] + t, "end": w["end"] + t, "beat": i})
        parts.append(mp3)
        t += d + gap
    lst = work / "concat.txt"
    # silence pad file for the gap
    sil = work / "gap.wav"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono",
                    "-t", str(gap), sil], check=True)
    # re-encode every part to wav so concat is sample-exact
    wavs = []
    for p in parts:
        wv = p.with_suffix(".wav")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", p, "-ar", "24000", "-ac", "1", wv], check=True)
        wavs += [wv, sil]
    lst.write_text("".join(f"file '{w.as_posix()}'\n" for w in wavs), encoding="utf-8")
    voice = work / "voice.wav"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst,
                    "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000", work / "voice_only.wav"], check=True)
    # whoosh SFX on every beat cut (retention trick), synthesized -> no copyright issues
    whoosh = work / "whoosh.wav"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i",
                    "anoisesrc=d=0.35:c=pink:a=0.6", "-af",
                    "highpass=f=600,lowpass=f=5000,afade=t=in:d=0.15,afade=t=out:st=0.15:d=0.2,volume=0.35",
                    "-ar", "48000", whoosh], check=True)
    starts = [a for a, _ in timeline[1:]]
    if starts:
        inputs = ["-i", str(work / "voice_only.wav")]
        filt = []
        for k, s in enumerate(starts):
            inputs += ["-i", str(whoosh)]
            ms = max(0, int((s - 0.12) * 1000))
            filt.append(f"[{k + 1}:a]adelay={ms}|{ms}[w{k}]")
        mix = "".join(f"[w{k}]" for k in range(len(starts)))
        filt.append(f"[0:a]{mix}amix=inputs={len(starts) + 1}:duration=first:normalize=0[a]")
        subprocess.run(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", ";".join(filt),
                        "-map", "[a]", "-ar", "48000", voice], check=True)
    else:
        voice = work / "voice_only.wav"
    return voice, timeline, words, t


# ---------------------------------------------------------------- visuals
def make_background():
    """Tall gradient with glow blobs + subtle grid; scrolled slowly for motion."""
    bh = H + 600
    y = np.linspace(0, 1, bh)[:, None, None]
    top, bot = np.array(BG_TOP), np.array(BG_BOT)
    arr = (top * (1 - y) + bot * y) * np.ones((bh, W, 3))
    img = Image.fromarray(arr.astype(np.uint8))
    glow = Image.new("RGB", (W, bh), (0, 0, 0))
    g = ImageDraw.Draw(glow)
    rnd = random.Random(7)
    for _ in range(7):
        cx, cy, r = rnd.randint(0, W), rnd.randint(0, bh), rnd.randint(180, 420)
        col = rnd.choice([(90, 30, 200), (0, 120, 200), (200, 20, 120)])
        g.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col)
    glow = glow.filter(ImageFilter.GaussianBlur(160))
    img = Image.blend(img, glow, 0.45)
    d = ImageDraw.Draw(img)
    for x in range(0, W, 90):
        d.line([(x, 0), (x, bh)], fill=(40, 34, 80), width=1)
    for yy in range(0, bh, 90):
        d.line([(0, yy), (W, yy)], fill=(40, 34, 80), width=1)
    return Image.blend(Image.fromarray(arr.astype(np.uint8)), img, 0.85)


def wrap(draw, text, fnt, maxw):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=fnt) <= maxw:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def card_image(beat, keyword):
    """Headline card for one beat (RGBA)."""
    text = beat["on_screen"].upper()
    hl = (beat.get("emoji_word") or "").upper()
    kind = beat.get("kind", "point")
    size = 118 if kind == "hook" else 100
    pad = 50
    tmp = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    fnt = font(F_BLACK, size)
    while True:
        lines = wrap(tmp, text, fnt, W - 2 * pad - 80)
        if len(lines) <= 4 or size < 70:
            break
        size -= 8
        fnt = font(F_BLACK, size)
    lh = int(size * 1.18)
    top_extra = 150 if beat.get("number") else 0
    ch = len(lines) * lh + 2 * pad + top_extra
    cw = W - 80
    im = Image.new("RGBA", (cw, ch + 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    panel = (255, 255, 255, 18) if kind != "cta" else (255, 45, 85, 60)
    border = ACCENT if kind in ("hook", "reveal") else (RED if kind == "cta" else ACCENT2)
    d.rounded_rectangle([0, 0, cw - 1, ch - 1], radius=48, fill=panel, outline=border + (255,), width=6)
    y = pad
    if beat.get("number"):
        n = str(beat["number"])
        r = 62
        cx = cw // 2
        d.ellipse([cx - r, y, cx + r, y + 2 * r], fill=ACCENT + (255,))
        nf = font(F_BLACK, 72)
        d.text((cx, y + r), n, font=nf, fill=(10, 10, 20), anchor="mm")
        y += top_extra
    for line in lines:
        # word-level colouring for highlight word
        total = d.textlength(line, font=fnt)
        x = (cw - total) / 2
        for wi, w in enumerate(line.split(" ")):
            col = ACCENT if (hl and hl in w) or (keyword and keyword.upper() in w) else WHITE
            d.text((x, y), w, font=fnt, fill=col + (255,), stroke_width=6, stroke_fill=(0, 0, 0, 255))
            x += d.textlength(w + " ", font=fnt)
        y += lh
    # soft drop shadow
    shadow = Image.new("RGBA", im.size, (0, 0, 0, 0))
    shadow.paste((0, 0, 0, 140), (0, 0), im.split()[3])
    shadow = shadow.filter(ImageFilter.GaussianBlur(18))
    out = Image.new("RGBA", (cw, ch + 40), (0, 0, 0, 0))
    out.alpha_composite(shadow, (0, 16))
    out.alpha_composite(im)
    return out


def caption_groups(words, max_words=3):
    groups, cur = [], []
    for i, w in enumerate(words):
        cur.append(i)
        end_sentence = w["word"].endswith((".", "!", "?", ","))
        nxt_beat = i + 1 < len(words) and words[i + 1]["beat"] != w["beat"]
        if len(cur) >= max_words or end_sentence or nxt_beat:
            groups.append(cur)
            cur = []
    if cur:
        groups.append(cur)
    return groups


@lru_cache(maxsize=512)
def caption_image(texts: tuple, active: int):
    base = 92
    tmp = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    fnts = [font(F_IMPACT, int(base * (1.18 if i == active else 1))) for i in range(len(texts))]
    widths = [tmp.textlength(t.upper(), font=f) for t, f in zip(texts, fnts)]
    space = 26
    total = sum(widths) + space * (len(texts) - 1)
    scale = min(1.0, (W - 80) / total)
    if scale < 1:
        fnts = [font(F_IMPACT, max(40, int(f.size * scale))) for f in fnts]
        widths = [tmp.textlength(t.upper(), font=f) for t, f in zip(texts, fnts)]
        total = sum(widths) + space * (len(texts) - 1)
    im = Image.new("RGBA", (W, 200), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x = (W - total) / 2
    for i, (t, f, wd) in enumerate(zip(texts, fnts, widths)):
        col = ACCENT if i == active else WHITE
        if i == active:
            d.rounded_rectangle([x - 12, 30, x + wd + 12, 170], radius=20, fill=(0, 0, 0, 120))
        d.text((x, 100), t.upper(), font=f, fill=col, anchor="lm", stroke_width=8, stroke_fill=(0, 0, 0))
        x += wd + space
    return im


def ease_pop(t, dur=0.28):
    """0..1 scale curve with overshoot."""
    if t >= dur:
        return 1.0
    p = t / dur
    return 0.6 + 0.4 * (1 - (1 - p) ** 3) + 0.08 * math.sin(p * math.pi)


def cta_pill(keyword):
    """Persistent bottom banner like the reference creator: COMMENT "X" -> LINK IN DM."""
    text = f'COMMENT "{keyword}" FOR LINK IN DM'
    f = font(F_BLACK, 38)
    tmp = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    tw = tmp.textlength(text, font=f)
    pw, ph = int(tw + 80), 96
    im = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, pw - 1, ph - 1], radius=55, fill=(20, 12, 45, 235), outline=ACCENT + (255,), width=5)
    d.text((pw // 2, ph // 2), text, font=f, fill=WHITE, anchor="mm")
    hl_end = tmp.textlength(f'COMMENT "{keyword}"', font=f)
    # recolour keyword part
    d.text(((pw - tw) / 2, ph // 2), f'COMMENT "{keyword}"', font=f, fill=ACCENT, anchor="lm")
    return im


def cover_image(script, bg):
    """Thumbnail poster: giant headline + bottom CTA pill (reference creator's style)."""
    im = bg.crop((0, 0, W, H)).convert("RGBA")
    d = ImageDraw.Draw(im)
    head = (script.get("cover_text") or script["beats"][0]["on_screen"]).upper()
    f = font(F_BLACK, 150)
    lines = wrap(d, head, f, W - 120)
    while len(lines) > 4:
        f = font(F_BLACK, f.size - 12)
        lines = wrap(d, head, f, W - 120)
    y = 520
    for i, line in enumerate(lines):
        col = ACCENT if i == len(lines) - 1 else WHITE
        d.text((W // 2, y), line, font=f, fill=col, anchor="mm", stroke_width=10, stroke_fill=(0, 0, 0))
        y += int(f.size * 1.15)
    sub = script.get("cover_sub")
    if sub:
        sf = font(F_BLACK, 64)
        sw = d.textlength(sub.upper(), font=sf)
        d.rounded_rectangle([(W - sw) / 2 - 30, y + 20, (W + sw) / 2 + 30, y + 130], radius=24, fill=RED)
        d.text((W // 2, y + 75), sub.upper(), font=sf, fill=WHITE, anchor="mm")
    pill = cta_pill(script.get("cta_keyword", "ANYTHING"))
    im.alpha_composite(pill, ((W - pill.width) // 2, 1500))
    return im.convert("RGB")


def render(script: dict, out_mp4: Path, handle="@yourhandle", music: Path | None = None):
    work = out_mp4.with_suffix("")
    work.mkdir(parents=True, exist_ok=True)
    beats = script["beats"]
    keyword = script.get("cta_keyword", "")
    voice, timeline, words, total = build_audio(beats, work / "audio")
    total += 0.6
    (work / "timeline.json").write_text(json.dumps({"timeline": timeline, "words": words}, ensure_ascii=False, indent=1),
                                        encoding="utf-8")
    bg = make_background()
    cards = [card_image(b, keyword) for b in beats]
    # real-website screenshots as B-roll (human, non-AI look)
    beat_shot = [None] * len(beats)
    if script.get("source_url"):
        from .screen_capture import shots
        idx = [i for i, b in enumerate(beats) if b.get("shot_text")]
        try:
            caps = shots(script["source_url"], work / "shots", [beats[i]["shot_text"] for i in idx])
            grad = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            gd = ImageDraw.Draw(grad)
            for yy in range(H):
                a = 0
                if yy < 700:
                    a = int(200 * (1 - yy / 700))
                elif yy > 1150:
                    a = int(210 * min(1, (yy - 1150) / 450))
                gd.line([(0, yy), (W, yy)], fill=(5, 5, 20, a))
            prepared = []
            for pth, focus in caps:
                im = Image.open(pth).convert("RGBA").resize((W, H), Image.LANCZOS)
                im.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, 60)))
                im.alpha_composite(grad)
                prepared.append((im, focus or (0.5, 0.45)))
            for i in range(len(beats)):
                beat_shot[i] = None if beats[i].get("kind") == "hook" else prepared[0]
            for k, i in enumerate(idx):
                beat_shot[i] = prepared[k + 1]
        except Exception as e:
            print("[render] screenshots skipped:", e)
    groups = caption_groups(words)
    hf = font(F_BOLD, 40)
    pill = cta_pill(keyword) if keyword else None

    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-i", str(voice)]
    if music:
        cmd += ["-stream_loop", "-1", "-i", str(music), "-filter_complex",
                "[2:a]volume=0.10[m];[1:a][m]amix=inputs=2:duration=first:dropout_transition=0[a]",
                "-map", "0:v", "-map", "[a]"]
    else:
        cmd += ["-map", "0:v", "-map", "1:a"]
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", str(out_mp4)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    n_frames = int(total * FPS)
    for fi in range(n_frames):
        t = fi / FPS
        bi = next((i for i, (a, b) in enumerate(timeline) if a <= t < b), len(beats) - 1)
        bstart = timeline[bi][0]
        lt = t - bstart
        # background: real screenshot with slow zoom toward the focus point, else animated gradient
        if beat_shot[bi] is not None:
            shot, (fx, fy) = beat_shot[bi]
            z = 1.0 + 0.10 * min(1.0, lt / 3.0)
            cw0, ch0 = int(W / z), int(H / z)
            x0 = int(min(max(fx * W - cw0 / 2, 0), W - cw0))
            y0 = int(min(max(fy * H - ch0 / 2, 0), H - ch0))
            frame = shot.crop((x0, y0, x0 + cw0, y0 + ch0)).resize((W, H), Image.BILINEAR)
        else:
            off = int((t * 18) % 600)
            frame = bg.crop((0, off, W, off + H)).convert("RGBA")
        # beat flash on cut
        if lt < 0.08 and bi > 0:
            frame.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, 60)))
        # card pop-in
        card = cards[bi]
        s = ease_pop(lt)
        if beats[bi].get("kind") == "hook":
            s *= 1 + 0.02 * math.sin(t * 18)          # hook pulse
        if beat_shot[bi] is not None:
            s *= 0.78                                  # smaller card, screen is the star
        cw, ch = int(card.width * s), int(card.height * s)
        c = card.resize((cw, ch), Image.LANCZOS) if s != 1 else card
        cy = (330 if beat_shot[bi] is not None else 760) - ch // 2
        frame.alpha_composite(c, ((W - cw) // 2, max(70, cy)))
        # karaoke caption
        for g in groups:
            gs, ge = words[g[0]]["start"], words[g[-1]]["end"] + 0.15
            if gs <= t < ge:
                active = 0
                for k, wi in enumerate(g):
                    if words[wi]["start"] <= t:
                        active = k
                cap = caption_image(tuple(words[wi]["word"] for wi in g), active)
                frame.alpha_composite(cap, (0, 1300))
                break
        d = ImageDraw.Draw(frame)
        # CTA arrow bounce
        if beats[bi].get("kind") == "cta":
            yb = 1560 + int(18 * math.sin(t * 8))
            d.polygon([(W // 2 - 50, yb), (W // 2 + 50, yb), (W // 2, yb + 70)], fill=ACCENT)
        elif t > 2.0 and keyword:
            frame.alpha_composite(pill, ((W - pill.width) // 2, 1620 + int(6 * math.sin(t * 4))))
            d = ImageDraw.Draw(frame)
        # progress bar + handle
        d.rectangle([0, 0, int(W * t / total), 14], fill=ACCENT)
        d.text((W // 2, H - 110), handle, font=hf, fill=(255, 255, 255, 170), anchor="mm")
        proc.stdin.write(frame.convert("RGB").tobytes())
    proc.stdin.close()
    proc.wait()
    if proc.returncode:
        raise RuntimeError("ffmpeg failed")
    # cover / thumbnail poster
    cover_image(script, bg).save(out_mp4.with_name(out_mp4.stem + "_cover.jpg"), quality=92)
    return out_mp4

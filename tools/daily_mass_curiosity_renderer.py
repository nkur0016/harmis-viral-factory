#!/usr/bin/env python3
"""Zero-GPU Cloud Mass-Curiosity Short Renderer (`daily_mass_curiosity_renderer.py`).

Used by `tools/execute_viral_breakout_live.py` inside GitHub Actions (`ubuntu-latest`)
to download pre-rendered flagship release MP4s when available OR autonomously render
1080x1920 24fps physical-object Shorts with:
  - Target physical-object Wikimedia Commons still fetching (strict junk/map/stamp blocklist)
  - High-contrast procedural physical-object diagram fallback if fewer than 2 photos found
  - Expressive neural TTS (`en-US-AndrewMultilingualNeural` / `en-IN-PrabhatNeural`)
    with >0.15s dead-silence trimming
  - 3-layer -14 LUFS sidechain-ducked ambient pulse + hook/cut SFX via ffmpeg
  - Subtitle-free Frame-0 cover (`short_cover_frame0.jpg`) + clean 2-3 word captions
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import math
import os
import re
import subprocess
import sys
import zlib
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import requests
from PIL import Image, ImageDraw, ImageEnhance, ImageFont

COMMONS_API = "https://commons.wikimedia.org/w/api.php"
HEADERS = {
    "User-Agent": "HarmisMassCuriosityStudio/3.2 (https://github.com/nkur0016/harmis-viral-factory)",
    "Accept-Language": "en-US,en;q=0.9",
}
JUNK_RE = re.compile(
    r"(\.svg|\.pdf|\.djvu|\.tif|stamp|postage|ussr|postcard|coat_of_arms|flag_of|"
    r"signature|autograph|diagram|chart|logo|icon|badge|seal_of|banknote|newspaper|"
    r"gazette|manuscript|_page|page_|transcript|statute|ordinance|messier|hubble|eris|"
    r"\bmap\b|_map|map_|plot|graph|contour|longitude|latitude|temperature|celsius|climate|"
    r"isotherm|fig[._\-\s0-9]|plate[_\-\s0-9]|engraving|drawing|sketch|illustration|"
    r"treatise|gray[0-9]|anatomy_of|book|textbook|table|schematic|xray|x-ray)",
    re.I,
)


def _load_font(size: int, mono: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    cands = (
        [
            "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf",
        ]
        if mono
        else [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        ]
    )
    for c in cands:
        if Path(c).exists():
            return ImageFont.truetype(c, size)
    return ImageFont.load_default()


def _probe_media(path: Path) -> tuple[float, bool, bool]:
    try:
        out = subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(path)],
            text=True,
            timeout=15,
        )
        data = json.loads(out)
        dur = float((data.get("format") or {}).get("duration") or 0.0)
        streams = data.get("streams") or []
        has_v = any(s.get("codec_type") == "video" for s in streams)
        has_a = any(s.get("codec_type") == "audio" for s in streams)
        return dur, has_v, has_a
    except Exception:
        return 0.0, False, False


def _download_file(url: str, dst: Path) -> bool:
    if not url:
        return False
    try:
        with requests.get(url, headers=HEADERS, stream=True, timeout=30) as r:
            if not r.ok:
                return False
            dst.parent.mkdir(parents=True, exist_ok=True)
            with dst.open("wb") as f:
                for chunk in r.iter_content(chunk_size=65536):
                    if chunk:
                        f.write(chunk)
        return dst.exists() and dst.stat().st_size > 200_000
    except Exception:
        return False


def _fetch_object_photos(queries: list[str], out_dir: Path, count: int = 4) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    found: list[Path] = []
    seen_hashes: set[str] = set()
    for q in queries:
        q_clean = re.sub(r"[^A-Za-z0-9\s\-]", " ", str(q or "")).strip()
        if not q_clean:
            continue
        params = {
            "action": "query",
            "generator": "search",
            "gsrsearch": f"{q_clean} filetype:bitmap",
            "gsrnamespace": 6,
            "gsrlimit": 8,
            "prop": "imageinfo",
            "iiprop": "url|mime",
            "iiurlwidth": 1200,
            "format": "json",
        }
        try:
            r = requests.get(COMMONS_API, params=params, headers=HEADERS, timeout=10)
            if not r.ok:
                continue
            pages = ((r.json() or {}).get("query") or {}).get("pages") or {}
            for _, pg in pages.items():
                title = str(pg.get("title") or "")
                if JUNK_RE.search(title):
                    continue
                iis = pg.get("imageinfo") or []
                if not iis:
                    continue
                ii = iis[0]
                mime = str(ii.get("mime") or "").lower()
                if mime not in ("image/jpeg", "image/png", "image/webp"):
                    continue
                dl_url = str(ii.get("thumburl") or ii.get("url") or "")
                if not dl_url or JUNK_RE.search(dl_url):
                    continue
                hsh = hashlib.sha1(dl_url.encode("utf-8")).hexdigest()[:12]
                if hsh in seen_hashes:
                    continue
                dest = out_dir / f"obj_{hsh}.jpg"
                if not dest.exists():
                    ir = requests.get(dl_url, headers=HEADERS, timeout=12)
                    if not ir.ok or len(ir.content) < 25_000:
                        continue
                    arr = np.frombuffer(ir.content, dtype=np.uint8)
                    im = cv2.imdecode(arr, cv2.IMREAD_COLOR)
                    if im is None:
                        continue
                    h, w = im.shape[:2]
                    if w < 640 or h < 420:
                        continue
                    gray = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
                    mean_l = float(np.mean(gray))
                    white_f = float(np.mean(gray > 232))
                    hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV)
                    mean_sat = float(np.mean(hsv[:, :, 1]))
                    if mean_l < 48.0 or mean_l > 205.0 or float(np.std(gray)) < 14.0:
                        continue
                    if white_f > 0.30 or mean_sat < 22.0:
                        continue
                    cv2.imwrite(str(dest), im, [cv2.IMWRITE_JPEG_QUALITY, 92])
                seen_hashes.add(hsh)
                found.append(dest)
                if len(found) >= count:
                    return found
        except Exception:
            continue
    return found


def _build_procedural_object_plate(topic_item: dict[str, Any], idx: int, out_path: Path) -> Path:
    """High-luminance physical-object cutaway visual plate when stock photos are unavailable."""
    W, H = 1080, 1920
    palettes = [
        ((18, 32, 58), (35, 110, 185), (245, 158, 11)),
        ((24, 38, 42), (20, 148, 136), (251, 146, 60)),
        ((32, 26, 48), (124, 58, 237), (56, 189, 248)),
        ((28, 34, 48), (220, 38, 38), (250, 204, 21)),
    ]
    bg_c, acc1, acc2 = palettes[idx % len(palettes)]
    y_grid = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None]
    arr = np.zeros((H, W, 3), dtype=np.uint8)
    for c in range(3):
        top_v = min(255, int(bg_c[c] * 1.8 + 42))
        bot_v = int(bg_c[c] * 1.1 + 18)
        col = np.clip(top_v * (1.0 - y_grid * 0.55) + bot_v * (y_grid * 0.55), 0, 255).astype(np.uint8)
        arr[:, :, c] = np.repeat(col, W, axis=1)

    img = Image.fromarray(arr)
    draw = ImageDraw.Draw(img, "RGBA")
    for gx in range(60, W, 90):
        draw.line([(gx, 220), (gx, 1480)], fill=(255, 255, 255, 18), width=1)
    for gy in range(240, 1480, 90):
        draw.line([(60, gy), (W - 60, gy)], fill=(255, 255, 255, 18), width=1)

    cx, cy = W // 2, 760
    r_outer = 290 + (idx % 3) * 28
    draw.ellipse([cx - r_outer, cy - r_outer, cx + r_outer, cy + r_outer], fill=(*acc1, 55), outline=(*acc2, 220), width=6)
    draw.ellipse([cx - 180, cy - 180, cx + 180, cy + 180], fill=(*acc2, 42), outline=(255, 255, 255, 200), width=4)
    for k in range(8):
        ang = math.radians(k * 45 + idx * 17)
        px = int(cx + math.cos(ang) * (r_outer + 55))
        py = int(cy + math.sin(ang) * (r_outer + 55))
        draw.line([(cx, cy), (px, py)], fill=(*acc2, 160), width=4)
        draw.ellipse([px - 14, py - 14, px + 14, py + 14], fill=(255, 255, 255, 230))

    obj_name = str((topic_item.get("physical_visual_object") or {}).get("object_name") or topic_item.get("title", ""))
    f_big = _load_font(42)
    f_sm = _load_font(26, mono=True)
    draw.rounded_rectangle([96, 400, W - 96, 510], radius=22, fill=(10, 18, 34, 210), outline=(*acc2, 255), width=3)
    draw.text((126, 430), obj_name.upper()[:34], fill=(255, 255, 255, 255), font=f_big)
    draw.text((126, 1080), f"ANATOMY / MECHANISM VIEW #{idx + 1}", fill=(226, 232, 240, 235), font=f_sm)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(str(out_path), quality=92)
    return out_path


async def _edge_tts_with_boundaries(text: str, out_mp3: Path, voice: str, rate: str = "+7%") -> list[dict[str, Any]]:
    import edge_tts

    comm = edge_tts.Communicate(text, voice=voice, rate=rate, boundary="WordBoundary")
    boundaries: list[dict[str, Any]] = []
    with out_mp3.open("wb") as f:
        async for chunk in comm.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                boundaries.append({
                    "word": chunk["text"],
                    "start": chunk["offset"] / 10_000_000.0,
                    "end": (chunk["offset"] + chunk["duration"]) / 10_000_000.0,
                })
    return boundaries


def _resolve_trending_bgm_mp3(topic_item: dict[str, Any] | None = None) -> Path | None:
    root = Path(__file__).resolve().parent.parent
    bgm_dir = root / "assets" / "trending_bgm"
    if not bgm_dir.exists():
        return None
    if topic_item:
        tfile = str((topic_item.get("bgm_config") or {}).get("track_file") or "").strip()
        if tfile:
            p = bgm_dir / tfile
            if p.exists() and p.is_file():
                return p
    m_path = bgm_dir / "manifest.json"
    tracks: list[dict[str, Any]] = []
    if m_path.exists():
        try:
            tracks = list((json.loads(m_path.read_text(encoding="utf-8")) or {}).get("tracks") or [])
        except Exception:
            tracks = []
    niche = str((topic_item or {}).get("niche") or "ch03_fast_tech_ai")
    slug = str((topic_item or {}).get("item_id") or "")
    matched = [t for t in tracks if niche in (t.get("niches") or [])] or tracks
    if matched:
        matched.sort(key=lambda t: (int(t.get("trending_rank", 99)), str(t.get("file", ""))))
        chosen = matched[zlib.crc32(slug.encode("utf-8")) % len(matched)] if slug else matched[0]
        p = bgm_dir / str(chosen.get("file") or "")
        if p.exists() and p.is_file():
            return p
    mp3s = sorted(bgm_dir.glob("*.mp3"))
    return mp3s[0] if mp3s else None


def _synth_voice_and_3layer_mix(
    lines: list[str],
    voice: str,
    work_dir: Path,
    spoken_lines: list[str] | None = None,
    topic_item: dict[str, Any] | None = None,
) -> tuple[Path, list[float], list[dict[str, Any]], float]:
    seg_wavs: list[Path] = []
    scene_durs: list[float] = []
    word_events: list[dict[str, Any]] = []
    cur_offset = 0.0
    tts_lines = spoken_lines if (spoken_lines and len(spoken_lines) == len(lines)) else lines

    for idx, disp_line in enumerate(lines):
        speak_line = tts_lines[idx]
        raw_mp3 = work_dir / f"seg_{idx:02d}.mp3"
        clean_wav = work_dir / f"seg_{idx:02d}.wav"
        bounds: list[dict[str, Any]] = []
        try:
            bounds = asyncio.run(_edge_tts_with_boundaries(speak_line, raw_mp3, voice=voice, rate="+8%"))
        except Exception:
            bounds = []

        if not raw_mp3.exists() or raw_mp3.stat().st_size < 1000:
            try:
                from gtts import gTTS

                g_lang = "hi" if re.search(r"[\u0900-\u097F]", speak_line) else "en"
                g_tld = "co.in" if ("IN" in voice or g_lang == "hi") else "com"
                gTTS(text=speak_line, lang=g_lang, tld=g_tld, slow=False).save(str(raw_mp3))
            except Exception:
                pass

        if not raw_mp3.exists() or raw_mp3.stat().st_size < 800:
            raise RuntimeError(f"TTS failed for segment {idx} ({voice})")

        atempo_af = "atempo=1.08," if not bounds else ""
        pad_tail = 0.16 if idx < len(lines) - 1 else 0.0
        pad_af = f",apad=pad_dur={pad_tail:.2f}" if pad_tail > 0.0 else ""
        subprocess.run(
            [
                "ffmpeg", "-y", "-v", "error", "-i", str(raw_mp3),
                "-af", f"{atempo_af}silenceremove=start_periods=1:start_duration=0.04:start_threshold=-42dB,"
                f"areverse,silenceremove=start_periods=1:start_duration=0.05:start_threshold=-42dB,areverse{pad_af}",
                "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", str(clean_wav),
            ],
            check=True,
            timeout=30,
        )
        dur, _, has_a = _probe_media(clean_wav)
        if not has_a or dur < 0.3:
            raise RuntimeError(f"Invalid voice WAV duration on segment {idx}")

        speak_dur = max(0.25, dur - pad_tail)
        ws = disp_line.split()
        dt_w = speak_dur / max(1, len(ws))
        for wi, w in enumerate(ws):
            word_events.append({"word": w, "start": cur_offset + wi * dt_w, "end": cur_offset + (wi + 1) * dt_w})

        seg_wavs.append(clean_wav)
        scene_durs.append(dur)
        cur_offset += dur

    concat_list = work_dir / "voice_concat.txt"
    concat_list.write_text("".join(f"file '{p.resolve().as_posix()}'\n" for p in seg_wavs), encoding="utf-8")
    voice_raw = work_dir / "voice_raw.wav"
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(concat_list), "-c", "copy", str(voice_raw)],
        check=True,
        timeout=30,
    )

    total_dur = max(1.0, sum(scene_durs))
    # Layer 2: Subtle continuous trending Drive BGM (-25.5dB under voice, smooth 580ms release) + SFX
    bgm_wav = work_dir / "bgm.wav"
    trending_mp3 = _resolve_trending_bgm_mp3(topic_item)
    if trending_mp3 is not None:
        subprocess.run(
            [
                "ffmpeg", "-y", "-v", "error",
                "-stream_loop", "-1", "-i", str(trending_mp3),
                "-t", f"{total_dur:.2f}",
                "-af", "highpass=f=65,equalizer=f=2450:t=q:w=1.3:g=-3.0,volume=-17.0dB",
                "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", str(bgm_wav),
            ],
            check=True,
            timeout=30,
        )
    else:
        subprocess.run(
            [
                "ffmpeg", "-y", "-v", "error",
                "-f", "lavfi", "-i", f"sine=frequency=110:sample_rate=48000:duration={total_dur:.2f}",
                "-f", "lavfi", "-i", f"sine=frequency=165:sample_rate=48000:duration={total_dur:.2f}",
                "-filter_complex", "[0:a][1:a]amix=inputs=2:normalize=0,lowpass=f=380,volume=-23dB[out]",
                "-map", "[out]", "-c:a", "pcm_s16le", str(bgm_wav),
            ],
            check=True,
            timeout=30,
        )

    sfx_wav = work_dir / "sfx.wav"
    cut_times = [0.0]
    acc = 0.0
    for i, sd in enumerate(scene_durs[:-1]):
        acc += sd
        if i % 2 == 0:
            cut_times.append(acc)
    inputs: list[str] = []
    f_parts: list[str] = []
    for si, ct in enumerate(cut_times[:5]):
        inputs += ["-f", "lavfi", "-i", "sine=frequency=480:sample_rate=48000:duration=0.14"]
        ms = int(round(ct * 1000))
        f_parts.append(f"[{si}:a]afade=t=in:st=0:d=0.02,afade=t=out:st=0.05:d=0.09,volume=-16dB,adelay={ms}|{ms}[s{si}]")
    mix_lbls = "".join(f"[s{si}]" for si in range(len(f_parts)))
    f_parts.append(f"{mix_lbls}amix=inputs={len(f_parts)}:normalize=0,apad=whole_dur={total_dur:.2f}[sout]")
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", ";".join(f_parts), "-map", "[sout]", "-t", f"{total_dur:.2f}", "-c:a", "pcm_s16le", str(sfx_wav)],
        check=True,
        timeout=30,
    )

    master_wav = work_dir / "master_mix.wav"
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error",
            "-i", str(voice_raw), "-i", str(bgm_wav), "-i", str(sfx_wav),
            "-filter_complex",
            "[0:a]asplit=2[vmain][vsc];"
            "[1:a][vsc]sidechaincompress=threshold=0.03:ratio=3:attack=20:release=580[bgmd];"
            "[vmain][bgmd][2:a]amix=inputs=3:weights=1 0.85 0.65:normalize=0,"
            "loudnorm=I=-14.0:TP=-1.5:LRA=11.0[m]",
            "-map", "[m]", "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", str(master_wav),
        ],
        check=True,
        timeout=60,
    )
    return master_wav, scene_durs, word_events, total_dur


def _wrap_text(draw: ImageDraw.ImageDraw, txt: str, font: ImageFont.ImageFont, max_w: int) -> list[str]:
    words = txt.split()
    lines: list[str] = []
    cur: list[str] = []
    for w in words:
        cand = " ".join(cur + [w])
        bb = draw.textbbox((0, 0), cand, font=font)
        if bb[2] - bb[0] <= max_w or not cur:
            cur.append(w)
        else:
            lines.append(" ".join(cur))
            cur = [w]
    if cur:
        lines.append(" ".join(cur))
    return lines


def render_mass_curiosity_short(topic_item: dict[str, Any], out_dir: Path) -> tuple[Path, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    item_id = str(topic_item["item_id"])
    mp4_path = out_dir / f"{item_id}.mp4"
    cover_path = out_dir / f"{item_id}_cover.jpg"

    voice_cand = list(topic_item.get("voice_candidates") or [])
    voice = voice_cand[0] if voice_cand else (
        "en-IN-PrabhatNeural" if topic_item.get("language") == "hi" else "en-US-AndrewMultilingualNeural"
    )
    lines = [str(x).strip() for x in topic_item["lines"] if str(x).strip()]
    spoken_lines = [str(x).strip() for x in (topic_item.get("spoken_lines") or lines) if str(x).strip()]
    master_wav, scene_durs, word_events, total_dur = _synth_voice_and_3layer_mix(
        lines, voice, out_dir, spoken_lines=spoken_lines, topic_item=topic_item
    )

    pvo = topic_item.get("physical_visual_object") or {}
    queries = list(pvo.get("wikimedia_queries") or []) + [str(pvo.get("object_name") or ""), str(topic_item.get("title") or "")]
    photos = _fetch_object_photos(queries, out_dir / "media", count=4)
    while len(photos) < 4:
        photos.append(_build_procedural_object_plate(topic_item, len(photos), out_dir / "media" / f"plate_{len(photos)}.jpg"))

    W, H, FPS = 1080, 1920, 24
    prep_imgs: list[np.ndarray] = []
    for p in photos:
        im = cv2.imread(str(p), cv2.IMREAD_COLOR)
        if im is None:
            continue
        im = cv2.cvtColor(im, cv2.COLOR_BGR2RGB)
        ih, iw = im.shape[:2]
        scale = max((W * 1.16) / iw, (H * 1.16) / ih)
        nw, nh = int(round(iw * scale)), int(round(ih * scale))
        rz = cv2.resize(im, (nw, nh), interpolation=cv2.INTER_AREA)
        x0 = max(0, (nw - int(W * 1.12)) // 2)
        y0 = max(0, (nh - int(H * 1.12)) // 2)
        crop = rz[y0 : y0 + int(H * 1.12), x0 : x0 + int(W * 1.12)]
        if np.mean(crop) < 62.0:
            crop = np.clip(crop.astype(np.float32) * 1.35 + 12.0, 0, 255).astype(np.uint8)
        prep_imgs.append(crop)

    total_frames = max(24, int(round(total_dur * FPS)))
    cum = [0.0]
    for d in scene_durs:
        cum.append(cum[-1] + d)
    cum[-1] = total_dur + 0.1

    f_title = _load_font(40)
    f_sub = _load_font(22, mono=True)
    f_cap = _load_font(56)
    title_str = str(topic_item.get("title") or "")
    obj_badge = str(pvo.get("object_name") or "MECHANISM").upper()[:36]

    # Prebuild subtle lower-third caption contrast scrim only (no top darkening)
    scrim = np.ones((H, 1, 1), dtype=np.float32)
    y_px = np.arange(H, dtype=np.float32)[:, None, None]
    cap_dist = np.abs(y_px - 1245.0) / 170.0
    scrim = 1.0 - 0.38 * np.clip(1.0 - cap_dist ** 2, 0.0, 1.0)

    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-s", f"{W}x{H}", "-pix_fmt", "rgb24", "-r", str(FPS),
        "-i", "-", "-i", str(master_wav),
        "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-shortest", str(mp4_path),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    assert proc.stdin is not None

    n_beats = max(1, len(cum) - 1)
    for f_idx in range(total_frames):
        t = f_idx / FPS
        in_loop = (total_dur >= 6.0) and ((total_dur - t) <= 0.45)
        beat_idx = 0
        for bi in range(n_beats):
            if cum[bi] <= t < cum[bi + 1]:
                beat_idx = bi
                break
        if t >= cum[-1]:
            beat_idx = n_beats - 1
        b_dur = max(0.2, cum[beat_idx + 1] - cum[beat_idx])
        beat_p = 0.0 if in_loop else min(1.0, max(0.0, (t - cum[beat_idx]) / b_dur))

        if in_loop:
            plate_idx = 0
        elif len(prep_imgs) >= n_beats:
            plate_idx = min(beat_idx, len(prep_imgs) - 1)
        else:
            plate_idx = min(len(prep_imgs) - 1, int(beat_idx * len(prep_imgs) / n_beats))

        src_arr = prep_imgs[plate_idx]
        sh, sw = src_arr.shape[:2]
        if beat_p < 0.52:
            p1 = beat_p / 0.52
            zoom = 1.00 + 0.07 * p1
            pan_px = 0.50 + 0.06 * (p1 - 0.5) * (1.0 if beat_idx % 2 == 0 else -1.0)
            pan_py = 0.46
        else:
            p2 = (beat_p - 0.52) / 0.48
            zoom = 1.12 + 0.08 * p2
            pan_px = 0.50 + 0.05 * (-1.0 if beat_idx % 2 == 0 else 1.0)
            pan_py = 0.44 - 0.04 * p2
        cw, ch_box = int(W / zoom * (sw / W)), int(H / zoom * (sh / H))
        cw = min(sw, max(W, cw))
        ch_box = min(sh, max(H, ch_box))
        dx = int(max(0, sw - cw) * min(1.0, max(0.0, pan_px)))
        dy = int(max(0, sh - ch_box) * min(1.0, max(0.0, pan_py)))
        patch = src_arr[dy : dy + ch_box, dx : dx + cw]
        base = cv2.resize(patch, (W, H), interpolation=cv2.INTER_LINEAR)
        base = np.clip(base.astype(np.float32) * scrim, 0, 255).astype(np.uint8)

        img = Image.fromarray(base)
        draw = ImageDraw.Draw(img, "RGBA")

        if f_idx == 0:
            img.save(str(cover_path), quality=94)

        # Clean frameless stroked captions (skip first 4 frames for clean Shorts cover)
        if f_idx >= 4 and not in_loop:
            active_idx = next((wi for wi, we in enumerate(word_events) if we["start"] <= t <= we["end"]), -1)
            if active_idx < 0:
                past = [wi for wi, we in enumerate(word_events) if we["end"] < t]
                active_idx = past[-1] if past else 0
            chunk_start = (active_idx // 3) * 3
            chunk_words = [word_events[k]["word"].upper() for k in range(chunk_start, min(len(word_events), chunk_start + 3))]
            cap_txt = " ".join(chunk_words)
            if cap_txt:
                bb = draw.textbbox((0, 0), cap_txt, font=f_cap)
                tw = bb[2] - bb[0]
                cx_t = max(48, min(W - 48 - tw, (W - tw) // 2))
                draw.text((cx_t, 1225), cap_txt, fill=(255, 255, 255, 255), font=f_cap, stroke_width=7, stroke_fill=(8, 12, 18, 255))

        proc.stdin.write(np.asarray(img, dtype=np.uint8).tobytes())

    proc.stdin.close()
    rc = proc.wait(timeout=180)
    if rc != 0 or not mp4_path.exists():
        err_b = proc.stderr.read().decode("utf-8", errors="ignore") if proc.stderr else ""
        raise RuntimeError(f"FFmpeg encode failed ({rc}): {err_b[-400:]}")
    return mp4_path, cover_path


def ensure_topic_mp4(topic_item: dict[str, Any], work_root: Path) -> tuple[Path, Path]:
    item_id = str(topic_item["item_id"])
    staged_dir = Path(__file__).resolve().parent.parent / "assets" / "mass_curiosity_wave"
    staged_mp4 = staged_dir / f"{item_id}.mp4"
    staged_cov = staged_dir / f"{item_id}_cover.jpg"
    if staged_mp4.exists() and staged_mp4.stat().st_size > 200_000:
        dur, hv, ha = _probe_media(staged_mp4)
        if hv and ha and 14.0 <= dur <= 62.0:
            return staged_mp4, staged_cov

    item_dir = work_root / item_id
    item_dir.mkdir(parents=True, exist_ok=True)
    mp4_p = item_dir / f"{item_id}.mp4"
    cov_p = item_dir / f"{item_id}_cover.jpg"

    if mp4_p.exists() and mp4_p.stat().st_size > 200_000:
        dur, hv, ha = _probe_media(mp4_p)
        if hv and ha and 14.0 <= dur <= 62.0:
            return mp4_p, cov_p

    rel_url = str(topic_item.get("release_mp4_url") or "").strip()
    if rel_url and _download_file(rel_url, mp4_p):
        cov_url = str(topic_item.get("release_cover_url") or "").strip()
        if cov_url:
            _download_file(cov_url, cov_p)
        dur, hv, ha = _probe_media(mp4_p)
        if hv and ha and 14.0 <= dur <= 62.0:
            return mp4_p, cov_p

    return render_mass_curiosity_short(topic_item, item_dir)

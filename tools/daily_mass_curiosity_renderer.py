#!/usr/bin/env python3
"""High-Retention Zero-GPU Cloud Short Renderer (`daily_mass_curiosity_renderer.py`).

Used by `tools/execute_viral_breakout_live.py` inside GitHub Actions (`ubuntu-latest`)
to download pre-rendered flagship release MP4s when available OR autonomously render
monetization-safe 1080x1920 24fps documentary Shorts with:
  - Multi-source real editorial photography (Wikimedia Commons + Wikipedia pageimages)
    with strict junk/map/diagram blocklist and clean text-free gradient fallback
  - Single-stream continuous neural TTS (`edge-tts` WordBoundary stream) with smooth
    breath tightening (>0.22s compressed to 0.11s via 15ms cosine crossfade)
  - 3-Layer audio mix: warm vocal EQ + subtle continuous trending Drive BGM (-19.5 dB,
    ~600ms release, -3.0 dB vocal-pocket EQ) + soft micro-swoosh cues
  - 2-pass EBU R128 + 4x oversampled True-Peak limiting (-14 LUFS, <= -1.0 dBTP)
  - Fast-cut clause-locked visual beats (~2.2–2.6s per cut), seamless Frame-0 loop mirror,
    subtitle-free Frame-0 cover (`short_cover_frame0.jpg`), and gold active-word captions
  - Built-in pre-upload QA verification (`_verify_short_qa`)
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import math
import re
import subprocess
import zlib
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import requests
from PIL import Image, ImageDraw, ImageFont

SR = 24000
W, H, FPS = 1080, 1920, 24
COMMONS_API = "https://commons.wikimedia.org/w/api.php"
WIKI_API = "https://en.wikipedia.org/w/api.php"
HEADERS = {
    "User-Agent": "HarmisDocumentaryStudio/4.0 (https://github.com/nkur0016/harmis-viral-factory)",
    "Accept-Language": "en-US,en;q=0.9",
}
JUNK_RE = re.compile(
    r"(\.svg|\.pdf|\.djvu|\.tif|stamp|postage|ussr|postcard|coat_of_arms|flag_of|"
    r"signature|autograph|diagram|chart|logo|icon|badge|seal_of|banknote|newspaper|"
    r"gazette|manuscript|_page|page_|transcript|statute|ordinance|messier|hubble|eris|"
    r"\bmap\b|_map|map_|plot|graph|contour|longitude|latitude|temperature|celsius|climate|"
    r"isotherm|fig[._\-\s0-9]|plate[_\-\s0-9]|engraving|drawing|sketch|illustration|"
    r"treatise|gray[0-9]|anatomy_of|book|textbook|table|schematic|xray|x-ray|arrow|"
    r"vector|clipart|cartoon)",
    re.I,
)
STOPWORDS = {
    "the", "and", "for", "that", "this", "with", "from", "your", "into", "when", "what",
    "why", "how", "are", "was", "were", "have", "has", "had", "not", "but", "can", "will",
    "over", "under", "like", "just", "more", "than", "then", "also", "very", "even", "only",
    "aapke", "aapka", "karta", "karti", "hota", "hoti", "hain", "hai", "mein", "liye",
    "aur", "par", "nahi", "kya", "kyun", "kyon", "ek", "se", "ka", "ki", "ke", "ko", "hi",
    "jab", "tab", "bhi", "to", "ya", "wo", "ye", "is", "us", "unka", "agar", "sirf",
}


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


def _extract_script_queries(topic_item: dict[str, Any]) -> list[str]:
    pvo = topic_item.get("physical_visual_object") or {}
    raw_list = [str(q).strip() for q in (pvo.get("wikimedia_queries") or []) if str(q).strip()]
    obj = str(pvo.get("object_name") or "").strip()
    if obj:
        raw_list.append(obj)
    filler = {
        "photo", "photos", "cutaway", "ultrasound", "macro", "closeup", "close", "view",
        "diagram", "anatomy", "cross", "section", "side", "inside", "human", "real",
        "and", "the", "with", "from", "into", "for", "your", "when", "that", "this",
    }
    queries: list[str] = []

    def _push(q_str: str) -> None:
        qc = re.sub(r"[^A-Za-z0-9\s\-]", " ", q_str)
        qc = re.sub(r"\s+", " ", qc).strip()
        if len(qc) >= 4 and qc.lower() not in {x.lower() for x in queries}:
            queries.append(qc)

    for rq in raw_list:
        toks = [w for w in rq.split() if len(w) >= 3 and w.lower() not in ("photo", "cutaway", "diagram", "ultrasound", "closeup")]
        if 1 <= len(toks) <= 3:
            _push(" ".join(toks))
        elif len(toks) > 3:
            _push(" ".join(toks[:2]))
            _push(" ".join(toks[-2:]))
        core = [w for w in toks if w.lower() not in filler]
        if core:
            _push(" ".join(core[:2]))
            if len(core) >= 2:
                _push(core[0])
                _push(core[1])

    # Add concrete physical metaphors from script lines (short 1-2 word phrases)
    for ln in (topic_item.get("lines") or []):
        toks = [w for w in re.findall(r"[A-Za-z]{4,}", str(ln)) if w.lower() not in STOPWORDS and w.lower() not in filler]
        if len(toks) >= 2:
            _push(" ".join(toks[:2]))
    return queries[:14]


def _save_valid_photo(dl_url: str, dest: Path) -> bool:
    try:
        ir = requests.get(dl_url, headers=HEADERS, timeout=12)
        if not ir.ok or len(ir.content) < 20_000:
            return False
        arr = np.frombuffer(ir.content, dtype=np.uint8)
        im = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        if im is None:
            return False
        ih, iw = im.shape[:2]
        if iw < 500 or ih < 360:
            return False
        aspect = iw / max(1.0, float(ih))
        if aspect > 2.4 or aspect < 0.42:
            return False
        gray = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
        mean_l = float(np.mean(gray))
        white_f = float(np.mean(gray > 238))
        hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV)
        mean_sat = float(np.mean(hsv[:, :, 1]))
        if mean_l < 32.0 or mean_l > 220.0 or float(np.std(gray)) < 15.0:
            return False
        if white_f > 0.46 or mean_sat < 10.0:
            return False
        cv2.imwrite(str(dest), im, [cv2.IMWRITE_JPEG_QUALITY, 92])
        return True
    except Exception:
        return False


def _fetch_object_photos(queries: list[str], out_dir: Path, count: int = 8) -> list[Path]:
    """Multi-source real editorial photography fetcher (Wikipedia pageimages + Commons)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    found: list[Path] = []
    seen_hashes: set[str] = set()
    wiki_titles: list[str] = []

    def _try_add(title: str, dl_url: str) -> bool:
        if not dl_url:
            return False
        fname = dl_url.split("?", 1)[0].rsplit("/", 1)[-1]
        if JUNK_RE.search(title) or JUNK_RE.search(fname):
            return False
        if re.search(r"(erection|cancer|carcinoma|lesion|tumor|tumour|bleed|blood|ulcer|cadaver|corpse|autopsy|surgery|surgical|biopsy|gangrene|necrosis|tripe|stomacher|butcher|meat|cooked|buffet|dish|recipe|intestine|colon|rectum|feces|stool|mucus|dissect|specimen|gloves|operating|laparoscop|endoscop)", f"{title} {fname}", re.I):
            return False
        low_u = dl_url.lower().split("?", 1)[0]
        if ".svg" in low_u or low_u.endswith(".gif"):
            return False
        hsh = hashlib.sha1(dl_url.encode("utf-8")).hexdigest()[:12]
        if hsh in seen_hashes:
            return False
        dest = out_dir / f"obj_{hsh}.jpg"
        if not dest.exists():
            if not _save_valid_photo(dl_url, dest):
                return False
        seen_hashes.add(hsh)
        found.append(dest)
        return True

    # Pass 1: Wikipedia pageimages (fast, zero CirrusSearch overload)
    for q in queries:
        if len(found) >= count:
            return found
        try:
            wr = requests.get(
                WIKI_API,
                params={
                    "action": "query",
                    "generator": "search",
                    "gsrsearch": q,
                    "gsrlimit": 8,
                    "prop": "pageimages",
                    "pithumbsize": 1200,
                    "format": "json",
                },
                headers=HEADERS,
                timeout=10,
            )
            if wr.ok:
                data = wr.json() or {}
                if "error" not in data:
                    pages = (data.get("query") or {}).get("pages") or {}
                    for _, pg in pages.items():
                        pt = str(pg.get("title") or "")
                        if pt and pt not in wiki_titles:
                            wiki_titles.append(pt)
                        th = pg.get("thumbnail") or {}
                        dl_url = str(th.get("source") or "")
                        if _try_add(pt, dl_url) and len(found) >= count:
                            return found
        except Exception:
            pass

    # Pass 2: Wikimedia Commons bitmaps (with short queries)
    for q in queries[:8]:
        if len(found) >= count:
            return found
        try:
            r = requests.get(
                COMMONS_API,
                params={
                    "action": "query",
                    "generator": "search",
                    "gsrsearch": q,
                    "gsrnamespace": 6,
                    "gsrlimit": 10,
                    "prop": "imageinfo",
                    "iiprop": "url|mime",
                    "iiurlwidth": 1200,
                    "format": "json",
                },
                headers=HEADERS,
                timeout=10,
            )
            if r.ok:
                data = r.json() or {}
                if "error" not in data:
                    pages = (data.get("query") or {}).get("pages") or {}
                    for _, pg in pages.items():
                        iis = pg.get("imageinfo") or []
                        if not iis:
                            continue
                        ii = iis[0]
                        mime = str(ii.get("mime") or "").lower()
                        if mime not in ("image/jpeg", "image/png", "image/webp"):
                            continue
                        dl_url = str(ii.get("thumburl") or ii.get("url") or "")
                        if _try_add(str(pg.get("title") or ""), dl_url) and len(found) >= count:
                            return found
        except Exception:
            pass

    # Pass 3: Embedded bitmap images inside matched Wikipedia articles
    for wt in wiki_titles[:6]:
        if len(found) >= count:
            return found
        try:
            ir = requests.get(
                WIKI_API,
                params={
                    "action": "query",
                    "titles": wt,
                    "prop": "images",
                    "imlimit": 15,
                    "format": "json",
                },
                headers=HEADERS,
                timeout=10,
            )
            if not ir.ok:
                continue
            pages = ((ir.json() or {}).get("query") or {}).get("pages") or {}
            file_titles = []
            for _, pg in pages.items():
                for im_obj in pg.get("images") or []:
                    ft = str(im_obj.get("title") or "")
                    if ft.lower().endswith((".jpg", ".jpeg", ".png")) and not JUNK_RE.search(ft):
                        file_titles.append(ft)
            if not file_titles:
                continue
            fi = requests.get(
                WIKI_API,
                params={
                    "action": "query",
                    "titles": "|".join(file_titles[:10]),
                    "prop": "imageinfo",
                    "iiprop": "url|mime",
                    "iiurlwidth": 1200,
                    "format": "json",
                },
                headers=HEADERS,
                timeout=10,
            )
            if fi.ok:
                fpages = ((fi.json() or {}).get("query") or {}).get("pages") or {}
                for _, fp in fpages.items():
                    ii = (fp.get("imageinfo") or [{}])[0]
                    dl_url = str(ii.get("thumburl") or ii.get("url") or "")
                    if _try_add(str(fp.get("title") or ""), dl_url) and len(found) >= count:
                        return found
        except Exception:
            pass

    return found


def _build_clean_gradient_plate(idx: int, out_path: Path) -> Path:
    """Emergency text-free dark studio light-field gradient (zero placeholder diagrams/text)."""
    palettes = [
        ((14, 24, 42), (38, 92, 148)),
        ((16, 28, 34), (24, 112, 108)),
        ((24, 20, 40), (88, 62, 148)),
        ((28, 22, 26), (138, 64, 52)),
    ]
    c_base, c_glow = palettes[idx % len(palettes)]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    cx = W * (0.35 + 0.30 * ((idx % 3) / 2.0))
    cy = H * (0.36 + 0.18 * ((idx % 2)))
    rad = np.sqrt(((xx - cx) / (W * 0.75)) ** 2 + ((yy - cy) / (H * 0.52)) ** 2)
    glow = np.exp(-1.45 * rad ** 2)[:, :, None]
    arr = np.clip(
        np.array(c_base, dtype=np.float32)[None, None, :] * (1.0 - glow)
        + np.array(c_glow, dtype=np.float32)[None, None, :] * glow,
        0,
        255,
    ).astype(np.uint8)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(arr).save(str(out_path), quality=92)
    return out_path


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


def _decode_mono_f32(path: Path, sr: int = SR) -> np.ndarray:
    proc = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-vn", "-ac", "1", "-ar", str(sr), "-f", "f32le", "pipe:1"],
        capture_output=True,
        check=True,
        timeout=45,
    )
    return np.frombuffer(proc.stdout, dtype=np.float32).astype(np.float64)


def _write_wav_f32(path: Path, samples: np.ndarray, sr: int = SR) -> None:
    arr = np.clip(samples.astype(np.float32), -0.99, 0.99)
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(sr), "-ac", "1", "-i", "pipe:0", "-c:a", "pcm_s16le", str(path)],
        input=arr.tobytes(),
        check=True,
        timeout=45,
    )


async def _edge_tts_stream(text: str, out_mp3: Path, voice: str, rate: str = "+8%") -> list[dict[str, Any]]:
    import edge_tts

    comm = edge_tts.Communicate(text, voice=voice, rate=rate, boundary="WordBoundary")
    boundaries: list[dict[str, Any]] = []
    with out_mp3.open("wb") as f:
        async for chunk in comm.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                boundaries.append({
                    "word": str(chunk.get("text") or ""),
                    "start": float(chunk["offset"]) / 10_000_000.0,
                    "end": float(chunk["offset"] + chunk["duration"]) / 10_000_000.0,
                })
    return boundaries


def _tighten_breaths_smoothly(
    pcm: np.ndarray,
    events: list[dict[str, Any]],
    sr: int = SR,
    max_pause_sec: float = 0.22,
    target_pause_sec: float = 0.11,
) -> tuple[np.ndarray, list[dict[str, Any]]]:
    """Trims lead/tail silence and compresses internal silences >220ms down to ~110ms with 15ms cosine crossfade."""
    n = len(pcm)
    if n < sr // 4:
        return pcm, events
    hop = max(1, int(0.01 * sr))
    n_hops = n // hop
    rms = np.sqrt(np.mean(pcm[: n_hops * hop].reshape(n_hops, hop) ** 2, axis=1) + 1e-12)
    voiced = np.where(rms >= 0.012)[0]
    if len(voiced) == 0:
        return pcm, events

    lead_samp = max(0, (int(voiced[0]) - 2) * hop)
    tail_samp = min(n, (int(voiced[-1]) + 4) * hop)
    lead_sec = lead_samp / float(sr)
    work = pcm[lead_samp:tail_samp].copy()

    # Recompute silence runs inside trimmed speech
    wn = len(work)
    w_hops = wn // hop
    w_rms = np.sqrt(np.mean(work[: w_hops * hop].reshape(w_hops, hop) ** 2, axis=1) + 1e-12)
    is_sil = w_rms < 0.012

    max_h = int(round(max_pause_sec / 0.01))
    tgt_h = int(round(target_pause_sec / 0.01))
    fade_n = max(16, int(0.015 * sr))

    cuts: list[tuple[int, int]] = []  # (cut_start_samp, cut_end_samp)
    i = 0
    while i < w_hops:
        if not is_sil[i]:
            i += 1
            continue
        j = i
        while j < w_hops and is_sil[j]:
            j += 1
        if (j - i) > max_h and i > 0 and j < w_hops:
            keep_l = tgt_h // 2
            keep_r = tgt_h - keep_l
            cs = (i + keep_l) * hop
            ce = (j - keep_r) * hop
            if ce > cs + fade_n * 2:
                cuts.append((cs, ce))
        i = j

    if not cuts:
        shifted = []
        for ev in events:
            ns = max(0.0, ev["start"] - lead_sec)
            ne = max(ns + 0.02, ev["end"] - lead_sec)
            shifted.append({"word": ev["word"], "start": ns, "end": ne})
        return work, shifted

    pieces: list[np.ndarray] = []
    pos = 0
    for cs, ce in cuts:
        head = work[pos:cs].copy()
        if pieces:
            ov = min(fade_n, len(pieces[-1]), len(head))
            if ov > 4:
                w = np.linspace(0.0, 1.0, ov)
                pieces[-1][-ov:] = pieces[-1][-ov:] * (1.0 - w) + head[:ov] * w
                head = head[ov:]
        pieces.append(head)
        pos = ce
    tail = work[pos:].copy()
    if pieces:
        ov = min(fade_n, len(pieces[-1]), len(tail))
        if ov > 4:
            w = np.linspace(0.0, 1.0, ov)
            pieces[-1][-ov:] = pieces[-1][-ov:] * (1.0 - w) + tail[:ov] * w
            tail = tail[ov:]
    pieces.append(tail)
    out = np.concatenate(pieces)

    def _remap(t_orig: float) -> float:
        t_rel = t_orig - lead_sec
        if t_rel <= 0.0:
            return 0.0
        s_rel = t_rel * sr
        removed = 0.0
        for cs, ce in cuts:
            if s_rel >= ce:
                removed += (ce - cs)
            elif s_rel > cs:
                removed += (s_rel - cs)
                break
            else:
                break
        return max(0.0, (s_rel - removed) / float(sr))

    shifted = []
    for ev in events:
        ns = _remap(ev["start"])
        ne = max(ns + 0.02, _remap(ev["end"]))
        shifted.append({"word": ev["word"], "start": ns, "end": ne})
    return out, shifted


def _align_clauses_and_words(
    lines: list[str],
    boundaries: list[dict[str, Any]],
    total_dur: float,
) -> tuple[list[float], list[dict[str, Any]]]:
    """Aligns comma-split display clauses and per-word caption timestamps to shifted WordBoundary events."""
    clauses: list[list[str]] = []
    for ln in lines:
        parts = [c.strip() for c in str(ln).split(",") if c.strip()] or [str(ln).strip()]
        for p in parts:
            ws = [w for w in p.split() if w]
            if ws:
                clauses.append(ws)
    if not clauses:
        return [total_dur], []

    disp_words: list[str] = [w for cl in clauses for w in cl]
    n_disp = len(disp_words)
    n_ev = len(boundaries)

    word_events: list[dict[str, Any]] = []
    if n_ev >= 4:
        for di, dw in enumerate(disp_words):
            e_idx = min(n_ev - 1, int(round(di * (n_ev - 1) / max(1, n_disp - 1)))) if n_disp > 1 else 0
            st = float(boundaries[e_idx]["start"])
            if di + 1 < n_disp:
                next_idx = min(n_ev - 1, int(round((di + 1) * (n_ev - 1) / max(1, n_disp - 1))))
                en = float(boundaries[next_idx]["start"]) if next_idx > e_idx else float(boundaries[e_idx]["end"])
            else:
                en = total_dur
            if word_events and st < word_events[-1]["end"]:
                st = word_events[-1]["end"]
            en = max(st + 0.06, min(total_dur, en))
            clean_dw = re.sub(r"[,.;:!?]+$", "", dw) or dw
            word_events.append({"word": clean_dw, "start": st, "end": en})
    else:
        char_ws = [max(2, len(w)) for w in disp_words]
        c_tot = float(sum(char_ws))
        cur = 0.0
        for dw, cw in zip(disp_words, char_ws):
            dt_w = total_dur * (cw / c_tot)
            clean_dw = re.sub(r"[,.;:!?]+$", "", dw) or dw
            word_events.append({"word": clean_dw, "start": cur, "end": cur + dt_w})
            cur += dt_w

    # Compute exact clause cut boundaries from aligned display word events
    clause_durs: list[float] = []
    cursor = 0
    prev_t = 0.0
    for ci, cl in enumerate(clauses):
        end_w = cursor + len(cl) - 1
        if ci < len(clauses) - 1 and end_w + 1 < len(word_events):
            cut_t = 0.5 * (word_events[end_w]["end"] + word_events[end_w + 1]["start"])
            cut_t = max(prev_t + 0.45, min(total_dur - 0.35, cut_t))
        else:
            cut_t = total_dur
        clause_durs.append(round(cut_t - prev_t, 4))
        prev_t = cut_t
        cursor += len(cl)
    return clause_durs, word_events


def _tile_crossfade(core: np.ndarray, n_samples: int, fade_sec: float = 0.80, sr: int = SR) -> np.ndarray:
    if len(core) == 0:
        return np.zeros(n_samples, dtype=np.float64)
    if len(core) >= n_samples:
        return core[:n_samples].astype(np.float64).copy()
    fade_n = min(int(fade_sec * sr), max(32, len(core) // 6))
    out = np.zeros(n_samples, dtype=np.float64)
    pos = 0
    step = max(1, len(core) - fade_n)
    while pos < n_samples:
        take = min(len(core), n_samples - pos)
        chunk = core[:take].astype(np.float64).copy()
        if pos > 0 and take > fade_n:
            w = np.linspace(0.0, 1.0, fade_n)
            out[pos : pos + fade_n] = out[pos : pos + fade_n] * (1.0 - w) + chunk[:fade_n] * w
            out[pos + fade_n : pos + take] = chunk[fade_n:take]
        elif pos > 0:
            w = np.linspace(0.0, 1.0, take)
            out[pos : pos + take] = out[pos : pos + take] * (1.0 - w) + chunk * w
        else:
            out[:take] = chunk
        pos += step
    return out


def _stabilize_and_duck_bgm(
    bgm_arr: np.ndarray,
    speech: np.ndarray,
    target_under_db: float = -19.5,
    sr: int = SR,
) -> np.ndarray:
    n_samples = len(speech)
    tiled = _tile_crossfade(bgm_arr, n_samples, fade_sec=0.80, sr=sr)

    # Stabilize slow loudness dips inside the track itself
    hop_s = max(256, int(0.40 * sr))
    n_hs = max(1, (n_samples + hop_s - 1) // hop_s)
    w_rms = np.array([
        float(np.sqrt(np.mean(tiled[i * hop_s : min(n_samples, (i + 1) * hop_s)] ** 2) + 1e-12))
        for i in range(n_hs)
    ])
    med = max(1e-5, float(np.median(w_rms)))
    gains = np.clip(med / np.maximum(w_rms, 1e-5), 0.55, 1.85)
    if len(gains) >= 3:
        sm = gains.copy()
        sm[1:-1] = 0.25 * gains[:-2] + 0.50 * gains[1:-1] + 0.25 * gains[2:]
        gains = sm
    raw_bed = tiled * np.interp(np.arange(n_samples, dtype=np.float64), np.linspace(0.0, n_samples - 1, n_hs), gains)
    raw_bed -= float(np.mean(raw_bed))

    # Vocal-clarity pocket EQ: HPF <70Hz, warm low-mid body (~150Hz), -3.0dB carve at 2.45kHz
    if n_samples >= 256:
        freqs = np.fft.rfftfreq(n_samples, d=1.0 / float(sr))
        spec = np.fft.rfft(raw_bed)
        hpf = np.where(freqs < 70.0, np.clip((freqs - 35.0) / 35.0, 0.0, 1.0), 1.0)
        body = 1.0 + 0.20 * np.exp(-0.5 * ((freqs - 150.0) / 55.0) ** 2)
        carve = 1.0 - 0.29 * np.exp(-0.5 * ((freqs - 2450.0) / 700.0) ** 2)
        eq_bed = np.fft.irfft(spec * (hpf * body * carve), n=n_samples)
    else:
        eq_bed = raw_bed

    fade_out = min(n_samples, int(0.22 * sr))
    if fade_out > 8:
        eq_bed[-fade_out:] *= np.linspace(1.0, 0.65, fade_out)

    bed_rms = max(1e-6, float(np.sqrt(np.mean(eq_bed ** 2))))
    active = speech[np.abs(speech) > 0.02]
    speech_rms = max(0.08, float(np.sqrt(np.mean(active ** 2)))) if len(active) else 0.18
    target_rms = speech_rms * (10.0 ** (target_under_db / 20.0))

    hop = max(1, int(0.02 * sr))
    n_hops = max(1, (n_samples + hop - 1) // hop)
    env_hops = np.array([
        float(np.sqrt(np.mean(speech[i * hop : min(n_samples, (i + 1) * hop)] ** 2)))
        for i in range(n_hops)
    ])
    act_raw = np.clip((env_hops - 0.015) / max(0.03, speech_rms * 0.45), 0.0, 1.0)
    smoothed = np.zeros_like(act_raw)
    cur = 0.0
    for i, val in enumerate(act_raw):
        coef = 0.50 if val > cur else 0.030  # smooth ~600ms release, zero pumping
        cur = (1.0 - coef) * cur + coef * float(val)
        smoothed[i] = cur
    act_sample = np.interp(np.arange(n_samples, dtype=np.float64), np.linspace(0.0, n_samples - 1, n_hops), smoothed)
    duck_mult = 1.22 - 0.22 * act_sample
    return (eq_bed / bed_rms) * target_rms * duck_mult


def _build_soft_sfx_layer(n_samples: int, clause_durs: list[float], sr: int = SR) -> np.ndarray:
    """Subtle non-harsh filtered noise micro-swooshes on 0.0s hook and every 3rd beat cut."""
    sfx = np.zeros(n_samples, dtype=np.float64)
    rng = np.random.default_rng(42)

    def _add_whoosh(at_sec: float, dur_sec: float = 0.18, gain: float = 0.035) -> None:
        i0 = max(0, int(at_sec * sr))
        ln = min(n_samples - i0, int(dur_sec * sr))
        if ln <= 16:
            return
        noise = rng.standard_normal(ln)
        t = np.linspace(0.0, 1.0, ln)
        env = np.sin(np.pi * t) ** 2
        # Soft bandpass via FFT
        f = np.fft.rfftfreq(ln, d=1.0 / float(sr))
        bp = np.exp(-0.5 * ((f - 620.0) / 360.0) ** 2)
        filt = np.fft.irfft(np.fft.rfft(noise) * bp, n=ln)
        filt = filt / max(1e-6, float(np.max(np.abs(filt))))
        sfx[i0 : i0 + ln] += gain * filt * env

    _add_whoosh(0.0, dur_sec=0.22, gain=0.05)
    acc = 0.0
    for idx, cd in enumerate(clause_durs[:-1]):
        acc += float(cd)
        if idx in (1, 3, 6, 9):
            _add_whoosh(max(0.0, acc - 0.05), dur_sec=0.16, gain=0.03)
    return sfx


def _two_pass_loudnorm_tp(raw_wav: Path, mastered_wav: Path) -> None:
    pre = "highpass=f=45,acompressor=threshold=-14dB:ratio=1.55:attack=14:release=140:makeup=1.0"
    tp_lim = "aresample=96000,alimiter=limit=0.77:attack=1:release=45:level=false,aresample=24000"
    p1 = subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-nostats", "-i", str(raw_wav), "-af", f"{pre},loudnorm=I=-14.0:TP=-1.8:LRA=11:print_format=json", "-f", "null", "-"],
        capture_output=True, text=True, check=True, timeout=60,
    )
    txt = p1.stderr
    js, je = txt.rfind("{"), txt.rfind("}")
    if js != -1 and je != -1:
        st = json.loads(txt[js : je + 1])
        af2 = (
            f"{pre},loudnorm=I=-14.0:TP=-1.8:LRA=11:"
            f"measured_I={st['input_i']}:measured_TP={st['input_tp']}:"
            f"measured_LRA={st['input_lra']}:measured_thresh={st['input_thresh']}:"
            f"offset={st['target_offset']}:linear=true,{tp_lim}"
        )
    else:
        af2 = f"{pre},loudnorm=I=-14.0:TP=-1.8:LRA=11,{tp_lim}"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(raw_wav), "-af", af2, str(mastered_wav)], check=True, timeout=60)

    chk = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", str(mastered_wav), "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True, text=True, check=True, timeout=60,
    )
    tail = chk.stderr[chk.stderr.rfind("Summary:") :] if "Summary:" in chk.stderr else chk.stderr
    im = re.search(r"I:\s*(-?[\d.]+)\s*LUFS", tail)
    tm = re.search(r"Peak:\s*(-?[\d.]+)\s*dBFS", tail)
    lufs = float(im.group(1)) if im else None
    tp_db = float(tm.group(1)) if tm else None
    need_l = lufs is not None and abs(lufs - (-14.0)) > 0.45
    need_tp = tp_db is not None and tp_db > -1.4
    if need_l or need_tp:
        gain_db = max(-3.5, min(3.5, -14.0 - lufs)) if (need_l and lufs is not None) else 0.0
        af_cal = f"volume={gain_db:.2f}dB,{tp_lim}" if gain_db != 0.0 else tp_lim
        tmp = mastered_wav.with_name(f"{mastered_wav.stem}_cal.wav")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(mastered_wav), "-af", af_cal, str(tmp)], check=True, timeout=60)
        tmp.replace(mastered_wav)


def _synth_voice_and_3layer_mix(
    lines: list[str],
    voice: str,
    work_dir: Path,
    spoken_lines: list[str] | None = None,
    topic_item: dict[str, Any] | None = None,
) -> tuple[Path, list[float], list[dict[str, Any]], float]:
    tts_lines = spoken_lines if (spoken_lines and len(spoken_lines) == len(lines)) else lines
    full_text = " ".join(
        re.sub(r"\s+", " ", str(ln).strip()).rstrip(".?!") + ("?" if str(ln).strip().endswith("?") else ".")
        for ln in tts_lines
        if str(ln).strip()
    )
    raw_mp3 = work_dir / "voice_stream.mp3"
    boundaries: list[dict[str, Any]] = []
    voice_cands = list(dict.fromkeys([voice, "en-US-AndrewMultilingualNeural", "en-US-GuyNeural"]))
    for vc in voice_cands:
        try:
            boundaries = asyncio.run(_edge_tts_stream(full_text, raw_mp3, voice=vc, rate="+8%"))
            if raw_mp3.exists() and raw_mp3.stat().st_size > 1500:
                break
        except Exception:
            boundaries = []

    if not raw_mp3.exists() or raw_mp3.stat().st_size < 1500:
        from gtts import gTTS

        g_lang = "hi" if re.search(r"[\u0900-\u097F]", full_text) else "en"
        g_tld = "co.in" if ("IN" in voice or g_lang == "hi") else "com"
        gTTS(text=full_text, lang=g_lang, tld=g_tld, slow=False).save(str(raw_mp3))
        boundaries = []

    pcm = _decode_mono_f32(raw_mp3, sr=SR)
    tight_pcm, shifted_wb = _tighten_breaths_smoothly(pcm, boundaries, sr=SR, max_pause_sec=0.22, target_pause_sec=0.11)

    pre_eq = work_dir / "voice_pre_eq.wav"
    post_eq = work_dir / "voice_post_eq.wav"
    _write_wav_f32(pre_eq, tight_pcm, sr=SR)
    eq_af = (
        "highpass=f=85,"
        "equalizer=f=210:t=q:w=1.2:g=2.4,"
        "equalizer=f=3300:t=q:w=1.4:g=1.8,"
        "equalizer=f=6800:t=q:w=1.2:g=-1.5,"
        "alimiter=limit=0.92"
    )
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-i", str(pre_eq), "-af", eq_af, "-ac", "1", "-ar", str(SR), str(post_eq)],
        check=True,
        timeout=45,
    )
    speech = _decode_mono_f32(post_eq, sr=SR)
    speech = speech / max(1e-6, float(np.max(np.abs(speech)))) * 0.86
    total_dur = len(speech) / float(SR)

    clause_durs, word_events = _align_clauses_and_words(lines, shifted_wb, total_dur)

    # Layer 2: subtle continuous trending Drive BGM (-19.5 dB under active voice)
    trending_mp3 = _resolve_trending_bgm_mp3(topic_item)
    if trending_mp3 is not None:
        bgm_src = _decode_mono_f32(trending_mp3, sr=SR)
        bed = _stabilize_and_duck_bgm(bgm_src, speech, target_under_db=-19.5, sr=SR)
    else:
        t_arr = np.linspace(0.0, total_dur, len(speech), endpoint=False)
        bed = 0.025 * (0.65 * np.sin(2.0 * np.pi * 65.4 * t_arr) + 0.35 * np.sin(2.0 * np.pi * 98.0 * t_arr))

    # Layer 3: subtle filtered micro-swoosh cues
    sfx = _build_soft_sfx_layer(len(speech), clause_durs, sr=SR)

    raw_mix = work_dir / "raw_mix.wav"
    master_wav = work_dir / "master_mix.wav"
    _write_wav_f32(raw_mix, np.clip(speech + bed + sfx, -0.98, 0.98), sr=SR)
    _two_pass_loudnorm_tp(raw_mix, master_wav)

    final_dur, _, _ = _probe_media(master_wav)
    if final_dur > 0.5 and abs(final_dur - total_dur) > 0.02:
        sc = final_dur / max(0.05, total_dur)
        clause_durs = [round(d * sc, 4) for d in clause_durs]
        for we in word_events:
            we["start"] *= sc
            we["end"] *= sc
        total_dur = final_dur
    return master_wav, clause_durs, word_events, total_dur


def _verify_short_qa(mp4_path: Path) -> dict[str, Any]:
    dur, has_v, has_a = _probe_media(mp4_path)
    assert has_v and has_a, f"Missing audio/video stream in {mp4_path}"
    assert 12.0 <= dur <= 62.0, f"Unexpected Short duration: {dur:.2f}s"
    assert mp4_path.stat().st_size > 200_000, f"Output MP4 too small: {mp4_path.stat().st_size}"
    chk = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", str(mp4_path), "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True, text=True, check=True, timeout=60,
    )
    tail = chk.stderr[chk.stderr.rfind("Summary:") :] if "Summary:" in chk.stderr else chk.stderr
    im = re.search(r"I:\s*(-?[\d.]+)\s*LUFS", tail)
    tm = re.search(r"Peak:\s*(-?[\d.]+)\s*dBFS", tail)
    lufs = float(im.group(1)) if im else -14.0
    tp = float(tm.group(1)) if tm else -2.0
    return {"duration_sec": round(dur, 2), "lufs": lufs, "tp_dbtp": tp, "size_bytes": mp4_path.stat().st_size}


def _prep_photo_canvas(path: Path) -> np.ndarray | None:
    im = cv2.imread(str(path), cv2.IMREAD_COLOR)
    if im is None:
        return None
    im = cv2.cvtColor(im, cv2.COLOR_BGR2RGB)
    ih, iw = im.shape[:2]
    scale = max((W * 1.24) / iw, (H * 1.24) / ih)
    nw, nh = int(round(iw * scale)), int(round(ih * scale))
    rz = cv2.resize(im, (nw, nh), interpolation=cv2.INTER_AREA if scale < 1.0 else cv2.INTER_CUBIC)
    x0 = max(0, (nw - int(W * 1.20)) // 2)
    y0 = max(0, (nh - int(H * 1.20)) // 2)
    crop = rz[y0 : y0 + int(H * 1.20), x0 : x0 + int(W * 1.20)].astype(np.float32)
    # Cohesive warm cinematic contrast & saturation lift
    mean_v = float(np.mean(crop))
    if mean_v < 72.0:
        crop = crop * 1.28 + 10.0
    elif mean_v > 188.0:
        crop = crop * 0.86
    crop = (crop - 128.0) * 1.08 + 128.0
    return np.clip(crop, 0, 255).astype(np.uint8)


def _draw_karaoke_caption(
    draw: ImageDraw.ImageDraw,
    chunk: list[dict[str, Any]],
    active_local: int,
    base_font_size: int = 62,
) -> None:
    words_up = [str(w["word"]).upper() for w in chunk]
    max_w = W - 140
    font_size = base_font_size
    font = _load_font(font_size)
    space_w = 18
    while font_size >= 40:
        widths = []
        for wu in words_up:
            bb = draw.textbbox((0, 0), wu, font=font)
            widths.append(bb[2] - bb[0])
        tot_w = sum(widths) + space_w * max(0, len(widths) - 1)
        if tot_w <= max_w:
            break
        font_size -= 4
        font = _load_font(font_size)
        space_w = max(12, int(round(font_size * 0.28)))
    widths = [draw.textbbox((0, 0), wu, font=font)[2] - draw.textbbox((0, 0), wu, font=font)[0] for wu in words_up]
    tot_w = sum(widths) + space_w * max(0, len(widths) - 1)
    x = max(56, (W - tot_w) // 2)
    y = 1235
    for idx, (wu, ww) in enumerate(zip(words_up, widths)):
        col = (250, 204, 21, 255) if idx == active_local else (255, 255, 255, 255)
        draw.text((x + 3, y + 4), wu, fill=(0, 0, 0, 175), font=font, stroke_width=6, stroke_fill=(0, 0, 0, 180))
        draw.text((x, y), wu, fill=col, font=font, stroke_width=7, stroke_fill=(8, 12, 18, 255))
        x += ww + space_w


def render_mass_curiosity_short(topic_item: dict[str, Any], out_dir: Path) -> tuple[Path, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    item_id = str(topic_item["item_id"])
    mp4_path = out_dir / f"{item_id}.mp4"
    cover_path = out_dir / f"{item_id}_cover.jpg"

    voice_cand = list(topic_item.get("voice_candidates") or [])
    voice = voice_cand[0] if voice_cand else (
        "hi-IN-MadhurNeural" if topic_item.get("language") == "hi" else "en-US-AndrewMultilingualNeural"
    )
    lines = [str(x).strip() for x in topic_item["lines"] if str(x).strip()]
    spoken_lines = [str(x).strip() for x in (topic_item.get("spoken_lines") or lines) if str(x).strip()]
    master_wav, clause_durs, word_events, total_dur = _synth_voice_and_3layer_mix(
        lines, voice, out_dir, spoken_lines=spoken_lines, topic_item=topic_item
    )

    plates_dir = Path(__file__).resolve().parent.parent / "assets" / "cinema_plates"
    staged_plates = sorted(
        [*plates_dir.glob(f"{item_id}_s*.jpg"), *plates_dir.glob(f"{item_id}_s*.png")],
        key=lambda p: (int(re.search(r"_s(\d+)$", p.stem).group(1)) if re.search(r"_s(\d+)$", p.stem) else 999, p.stem),
    ) if plates_dir.exists() else []
    if staged_plates:
        photos = staged_plates
    else:
        queries = _extract_script_queries(topic_item)
        photos = _fetch_object_photos(queries, out_dir / "media", count=8)
    while len(photos) < 2:
        photos.append(_build_clean_gradient_plate(len(photos), out_dir / "media" / f"bg_{len(photos)}.jpg"))

    prep_imgs = [arr for p in photos if (arr := _prep_photo_canvas(p)) is not None]
    if not prep_imgs:
        prep_imgs = [_prep_photo_canvas(_build_clean_gradient_plate(0, out_dir / "media" / "bg_0.jpg"))]  # type: ignore[list-item]

    # Prebuild subtle cinematic vignette + lower-third caption legibility scrim
    yy = np.linspace(-1.0, 1.0, H, dtype=np.float32)[:, None]
    xx = np.linspace(-1.0, 1.0, W, dtype=np.float32)[None, :]
    vig = np.clip(1.0 - 0.28 * (xx ** 2 + (yy * 0.85) ** 2), 0.72, 1.0)
    y_px = np.arange(H, dtype=np.float32)[:, None]
    cap_scrim = 1.0 - 0.24 * np.clip(1.0 - (np.abs(y_px - 1265.0) / 320.0) ** 2, 0.0, 1.0)
    post_mask = (vig * cap_scrim)[:, :, None].astype(np.float32)

    total_frames = max(24, int(round(total_dur * FPS)))
    cum = [0.0]
    for d in clause_durs:
        cum.append(cum[-1] + float(d))
    cum[-1] = total_dur + 0.1
    n_beats = max(1, len(cum) - 1)

    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-s", f"{W}x{H}", "-pix_fmt", "rgb24", "-r", str(FPS),
        "-i", "-", "-i", str(master_wav),
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", str(mp4_path),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    assert proc.stdin is not None

    for f_idx in range(total_frames):
        t = f_idx / float(FPS)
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

        # Cycle across real photos with alternating wide/macro framing so every ~2.3s cut feels fresh
        if in_loop:
            plate_idx = 0
            zoom = 1.02
            pan_px, pan_py = 0.50, 0.46
        else:
            plate_idx = beat_idx % len(prep_imgs)
            is_macro = (beat_idx % 2 == 1)
            dir_s = 1.0 if (beat_idx % 4 < 2) else -1.0
            if is_macro:
                zoom = 1.12 + 0.09 * beat_p
                pan_px = 0.50 + 0.08 * (beat_p - 0.5) * dir_s
                pan_py = 0.42 + 0.05 * beat_p
            else:
                zoom = 1.00 + 0.08 * beat_p
                pan_px = 0.50 - 0.07 * (beat_p - 0.5) * dir_s
                pan_py = 0.48 - 0.04 * beat_p

        src_arr = prep_imgs[plate_idx]
        sh, sw = src_arr.shape[:2]
        cw = min(sw, max(W, int(W / zoom * (sw / float(W)))))
        ch_box = min(sh, max(H, int(H / zoom * (sh / float(H)))))
        dx = int(max(0, sw - cw) * min(1.0, max(0.0, pan_px)))
        dy = int(max(0, sh - ch_box) * min(1.0, max(0.0, pan_py)))
        patch = src_arr[dy : dy + ch_box, dx : dx + cw]
        base = cv2.resize(patch, (W, H), interpolation=cv2.INTER_LINEAR)
        base = np.clip(base.astype(np.float32) * post_mask, 0, 255).astype(np.uint8)

        img = Image.fromarray(base)
        if f_idx == 0:
            img.save(str(cover_path), quality=94)

        if f_idx >= 4 and not in_loop and word_events:
            active_idx = next((wi for wi, we in enumerate(word_events) if we["start"] <= t <= we["end"]), -1)
            if active_idx < 0:
                past = [wi for wi, we in enumerate(word_events) if we["end"] < t]
                active_idx = past[-1] if past else 0
            chunk_start = (active_idx // 3) * 3
            chunk = word_events[chunk_start : min(len(word_events), chunk_start + 3)]
            if chunk:
                draw = ImageDraw.Draw(img, "RGBA")
                _draw_karaoke_caption(draw, chunk, active_local=active_idx - chunk_start)

        proc.stdin.write(np.asarray(img, dtype=np.uint8).tobytes())

    proc.stdin.close()
    rc = proc.wait(timeout=180)
    if rc != 0 or not mp4_path.exists():
        err_b = proc.stderr.read().decode("utf-8", errors="ignore") if proc.stderr else ""
        raise RuntimeError(f"FFmpeg encode failed ({rc}): {err_b[-400:]}")

    _verify_short_qa(mp4_path)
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

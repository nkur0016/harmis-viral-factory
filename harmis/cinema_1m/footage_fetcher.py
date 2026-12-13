"""Real HD Live-Action (Mixkit 1080p/720p) + Wikimedia/Gemini Ken-Burns Cinema Plate Fetcher."""
from __future__ import annotations

import base64
import json
import os
import re
import subprocess
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import requests

from ..network.skia_producer import fetch_commons_photos

HDR = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
MIN_BYTES = 200_000
MAX_BYTES = 95_000_000
MIN_LUMA = 42.0


def _ffprobe_duration(path: Path) -> float:
    r = subprocess.run(
        [
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1", str(path),
        ],
        capture_output=True,
        text=True,
    )
    if r.returncode != 0 or not r.stdout.strip():
        return 0.0
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


def _clip_mean_luma(path: Path) -> float:
    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        return 0.0
    vals: list[float] = []
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    for frac in (0.15, 0.50, 0.85):
        cap.set(cv2.CAP_PROP_POS_FRAMES, max(0, int(n * frac)))
        ok, frame = cap.read()
        if ok and frame is not None:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            vals.append(float(np.mean(gray)))
    cap.release()
    return sum(vals) / len(vals) if vals else 0.0


def search_mixkit(query: str, cache: dict[str, list[tuple[str, str]]]) -> list[tuple[str, str]]:
    """Fetch Mixkit stock clip (video_id, slug) matches for a search slug."""
    q_slug = re.sub(r"[^a-z0-9-]+", "-", query.lower()).strip("-") or "technology"
    if q_slug in cache:
        return cache[q_slug]
    items: list[tuple[str, str]] = []
    url = f"https://mixkit.co/free-stock-video/{q_slug}/"
    try:
        r = requests.get(url, headers=HDR, timeout=15)
        if r.ok:
            seen: set[str] = set()
            for slug, vid in re.findall(r"/free-stock-video/([a-z0-9-]+)-(\d+)/", r.text):
                if vid not in seen:
                    seen.add(vid)
                    items.append((vid, slug))
            for vid in re.findall(r"assets\.mixkit\.co/videos/(\d+)/", r.text):
                if vid not in seen:
                    seen.add(vid)
                    items.append((vid, q_slug))
    except Exception:
        pass
    cache[q_slug] = items
    return items


def download_mixkit_clip(vid: str, raw_dir: Path) -> Path | None:
    """Download 1080p (or 720p) Mixkit MP4 if valid, >200KB, and non-black."""
    raw_dir.mkdir(parents=True, exist_ok=True)
    for res in ("1080", "720"):
        p = raw_dir / f"mixkit_{vid}_{res}.mp4"
        if p.exists() and p.stat().st_size >= MIN_BYTES:
            if _ffprobe_duration(p) >= 2.0:
                return p
            p.unlink(missing_ok=True)
    for res in ("1080", "720"):
        url = f"https://assets.mixkit.co/videos/{vid}/{vid}-{res}.mp4"
        p = raw_dir / f"mixkit_{vid}_{res}.mp4"
        try:
            with requests.get(url, headers=HDR, stream=True, timeout=25) as r:
                if not r.ok:
                    continue
                cl = int(r.headers.get("content-length") or 0)
                if cl > MAX_BYTES:
                    continue
                total = 0
                with open(p, "wb") as fp:
                    for chunk in r.iter_content(chunk_size=65536):
                        if chunk:
                            fp.write(chunk)
                            total += len(chunk)
                            if total > MAX_BYTES:
                                break
                if total < MIN_BYTES or _ffprobe_duration(p) < 2.0 or _clip_mean_luma(p) < MIN_LUMA:
                    p.unlink(missing_ok=True)
                    continue
                return p
        except Exception:
            p.unlink(missing_ok=True)
    return None


def _try_gemini_cinema_still(prompt: str, out_jpg: Path) -> bool:
    """Generate a photorealistic 16:9 cinema still via Gemini Image API if configured."""
    key = (os.getenv("GEMINI_API_KEY") or "").strip()
    if not key:
        return False
    for model in ("gemini-2.5-flash-image", "gemini-2.0-flash-exp-image-generation"):
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
            body = {
                "contents": [{"parts": [{"text": f"Photorealistic dramatic cinema film still, no text, no watermark: {prompt}"}]}],
                "generationConfig": {"responseModalities": ["IMAGE", "TEXT"]},
            }
            r = requests.post(url, json=body, timeout=30)
            if not r.ok:
                continue
            for cand in (r.json().get("candidates") or []):
                for part in ((cand.get("content") or {}).get("parts") or []):
                    inl = part.get("inlineData") or part.get("inline_data")
                    if inl and inl.get("data"):
                        out_jpg.write_bytes(base64.b64decode(inl["data"]))
                        if out_jpg.stat().st_size > 20_000:
                            return True
        except Exception:
            pass
    return False


def _image_to_motion_clip(img_path: Path, out_mp4: Path, width: int, height: int, dur_sec: float = 4.0) -> Path:
    """Turn a sharp high-res photo into a smooth 30fps Ken-Burns push cinema clip."""
    n_frames = max(60, int(round(dur_sec * 30)))
    vf = (
        f"scale=2400:-2:force_original_aspect_ratio=increase,"
        f"zoompan=z='min(zoom+0.0018,1.16)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
        f"d={n_frames}:s={width}x{height}:fps=30,"
        f"eq=contrast=1.06:saturation=1.10,format=yuv420p"
    )
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error", "-loop", "1", "-i", str(img_path),
            "-vf", vf, "-t", f"{dur_sec:.2f}",
            "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17",
            "-threads", "2", "-pix_fmt", "yuv420p", str(out_mp4),
        ],
        check=True,
    )
    return out_mp4


def fetch_cinema_clips(
    queries: list[str],
    work_dir: Path,
    needed: int,
    width: int,
    height: int,
    fallback_topic: str = "",
) -> list[dict[str, Any]]:
    """Collect `needed` distinct bright HD live-action clips (with AI/Wikimedia fallback)."""
    raw_dir = work_dir / "_raw_clips"
    raw_dir.mkdir(parents=True, exist_ok=True)
    cache: dict[str, list[tuple[str, str]]] = {}
    used_ids: set[str] = set()
    collected: list[dict[str, Any]] = []

    safe_queries = list(queries) + ["science", "laboratory", "architecture", "nature", "abstract"]
    for q in safe_queries:
        if len(collected) >= needed:
            break
        matches = search_mixkit(q, cache)
        for vid, slug in matches:
            if vid in used_ids or len(collected) >= needed:
                continue
            p = download_mixkit_clip(vid, raw_dir)
            if p is not None:
                used_ids.add(vid)
                collected.append({
                    "id": f"mixkit_{vid}",
                    "query": q,
                    "source": "mixkit",
                    "local_path": str(p),
                    "clip_dur": round(_ffprobe_duration(p), 3),
                })

    if len(collected) < needed and fallback_topic:
        # Fallback 1: Wikimedia Commons archival photos -> smooth Ken-Burns motion clips
        photos = fetch_commons_photos(fallback_topic, raw_dir / "commons", limit=max(2, needed - len(collected)))
        for idx, ph in enumerate(photos):
            if len(collected) >= needed:
                break
            src_img = raw_dir / "commons" / ph["file"]
            if src_img.exists():
                mp4_out = raw_dir / f"commons_motion_{idx:02d}.mp4"
                _image_to_motion_clip(src_img, mp4_out, width=width, height=height, dur_sec=4.5)
                collected.append({
                    "id": f"commons_{idx}",
                    "query": fallback_topic,
                    "source": "wikimedia",
                    "local_path": str(mp4_out),
                    "clip_dur": 4.5,
                })

    if len(collected) < needed and fallback_topic:
        # Fallback 2: Gemini AI photoreal cinema still -> motion clip
        still_p = raw_dir / "gemini_cinema_still.jpg"
        if _try_gemini_cinema_still(fallback_topic, still_p):
            mp4_out = raw_dir / "gemini_motion_00.mp4"
            _image_to_motion_clip(still_p, mp4_out, width=width, height=height, dur_sec=4.5)
            collected.append({
                "id": "gemini_0",
                "query": fallback_topic,
                "source": "gemini_image",
                "local_path": str(mp4_out),
                "clip_dur": 4.5,
            })

    return collected

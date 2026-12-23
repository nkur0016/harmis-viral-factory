"""Real 1080p/720p Royalty-Free HD Cinema B-Roll Fetcher (Mixkit — Zero AI Slop, Zero Watermarks).

Downloads brightness-verified live-action HD stock clips for fast <=1.8s documentary cuts,
crops cleanly to 1080x1920 vertical @ 30fps with subtle cinema grading, and caches locally.
"""
from __future__ import annotations

import re
import subprocess
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import requests

HDR = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
MIN_BYTES = 150_000
MAX_BYTES = 45_000_000
MIN_LUMA = 32.0

# Curated fallback slugs guaranteed to have rich dark/cinematic Mixkit 1080p clips
FALLBACK_SLUGS = ["galaxy", "neon", "lightning", "clock", "fire", "ocean", "city-night", "space"]

_SEARCH_CACHE: dict[str, list[str]] = {}


def search_mixkit_ids(query: str) -> list[str]:
    slug = re.sub(r"[^a-z0-9-]+", "-", query.lower()).strip("-") or "galaxy"
    if slug in _SEARCH_CACHE:
        return _SEARCH_CACHE[slug]
    ids: list[str] = []
    try:
        r = requests.get(f"https://mixkit.co/free-stock-video/{slug}/", headers=HDR, timeout=12)
        if r.ok:
            seen: set[str] = set()
            for vid in re.findall(r"assets\.mixkit\.co/videos/(\d+)/", r.text):
                if vid not in seen:
                    seen.add(vid)
                    ids.append(vid)
            for vid in re.findall(r"/free-stock-video/[a-z0-9-]+-(\d+)/", r.text):
                if vid not in seen:
                    seen.add(vid)
                    ids.append(vid)
    except Exception:
        pass
    _SEARCH_CACHE[slug] = ids
    return ids


def _probe_clip(path: Path) -> tuple[float, float]:
    """Returns (duration_sec, mean_luma) and rejects clips with black frames or photosensitivity strobe flashes."""
    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        return 0.0, 0.0
    fps = float(cap.get(cv2.CAP_PROP_FPS) or 30.0)
    n_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    dur = n_frames / max(1.0, fps)
    lumas: list[float] = []
    # Sample 10 evenly spaced frames across the clip to catch dark frames & lightning strobe flashes
    for frac in (0.08, 0.16, 0.24, 0.32, 0.42, 0.52, 0.62, 0.72, 0.82, 0.90):
        cap.set(cv2.CAP_PROP_POS_FRAMES, max(0, int(n_frames * frac)))
        ok, frame = cap.read()
        if ok and frame is not None:
            lumas.append(float(np.mean(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY))))
    cap.release()
    if not lumas:
        return dur, 0.0
    if min(lumas) < 16.0:
        return dur, 0.0
    # Reject high-frequency strobe/lightning clips where adjacent samples jump wildly
    jumps = sum(1 for a, b in zip(lumas, lumas[1:]) if abs(b - a) > 36.0)
    if jumps >= 2:
        return dur, 0.0
    return dur, sum(lumas) / len(lumas)


def download_mixkit_clip(vid: str, cache_dir: Path) -> Path | None:
    cache_dir.mkdir(parents=True, exist_ok=True)
    for res in ("720", "1080"):
        p = cache_dir / f"mixkit_{vid}_{res}.mp4"
        if p.exists() and p.stat().st_size >= MIN_BYTES:
            dur, luma = _probe_clip(p)
            if dur >= 1.8 and luma >= MIN_LUMA:
                return p
            p.unlink(missing_ok=True)

    # Prefer 720p for fast reliable cloud downloads, fallback to 1080p (scaled cleanly to 1080x1920)
    for res in ("720", "1080"):
        url = f"https://assets.mixkit.co/videos/{vid}/{vid}-{res}.mp4"
        p = cache_dir / f"mixkit_{vid}_{res}.mp4"
        try:
            with requests.get(url, headers=HDR, stream=True, timeout=20) as r:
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
                if total < MIN_BYTES:
                    p.unlink(missing_ok=True)
                    continue
                dur, luma = _probe_clip(p)
                if dur < 1.8 or luma < MIN_LUMA:
                    p.unlink(missing_ok=True)
                    continue
                return p
        except Exception:
            p.unlink(missing_ok=True)
    return None


def fetch_episode_broll_clips(
    episode: dict[str, Any],
    cache_dir: Path,
    target_clips: int = 16,
) -> list[Path]:
    """Fetches a diverse set of unique real live-action HD cinema clips matching the episode's beats."""
    queries: list[str] = []
    for b in episode.get("beats", []):
        for q in (b.get("broll_queries") or []):
            if q and q not in queries:
                queries.append(str(q))
    for fb in FALLBACK_SLUGS:
        if fb not in queries:
            queries.append(fb)

    used_vids: set[str] = set()
    clips: list[Path] = []
    # Round-robin across queries so consecutive shots are always visually distinct
    query_pools: list[list[str]] = [search_mixkit_ids(q)[:6] for q in queries]

    for rank in range(6):
        if len(clips) >= target_clips:
            break
        for pool in query_pools:
            if len(clips) >= target_clips:
                break
            if rank < len(pool):
                vid = pool[rank]
                if vid in used_vids:
                    continue
                used_vids.add(vid)
                p = download_mixkit_clip(vid, cache_dir)
                if p is not None:
                    clips.append(p)
    return clips


def load_vertical_clip_frames(
    clip_path: Path,
    needed_frames: int,
    width: int = 1080,
    height: int = 1920,
    fps: int = 30,
) -> list[np.ndarray]:
    """Extracts and center-crops a real cinema clip to 1080x1920 BGR frames with vibrant cinema grade."""
    dur, _ = _probe_clip(clip_path)
    req_sec = max(1.0, needed_frames / float(fps) + 0.25)
    start_s = 0.4 if dur > (req_sec + 0.8) else 0.0

    # Vertical 9:16 crop + cinema contrast/saturation polish + slight warm/cool pop (never muddy dark!)
    vf = (
        f"fps={fps},"
        f"scale={width}:{height}:force_original_aspect_ratio=increase,"
        f"crop={width}:{height},"
        f"eq=contrast=1.08:brightness=0.03:saturation=1.18,"
        f"unsharp=5:5:0.5:3:3:0.0"
    )
    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-ss", f"{start_s:.2f}",
        "-stream_loop", "-1",
        "-i", str(clip_path),
        "-t", f"{req_sec:.2f}",
        "-vf", vf,
        "-f", "rawvideo", "-pix_fmt", "bgr24",
        "pipe:1",
    ]
    res = subprocess.run(cmd, capture_output=True, check=True, timeout=60)
    raw = res.stdout
    frame_bytes = width * height * 3
    count = min(needed_frames, len(raw) // frame_bytes)
    frames: list[np.ndarray] = []
    for i in range(count):
        arr = np.frombuffer(raw, dtype=np.uint8, count=frame_bytes, offset=i * frame_bytes).reshape((height, width, 3))
        frames.append(arr.copy())
    return frames

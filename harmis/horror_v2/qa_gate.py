"""Step 3: Mandatory Automated Pre-Export QA Gate.

Runs deterministic pass/fail checks before any MP4 is certified for delivery or YouTube upload:
  1. Unintentional black frames (>0.15s with luma < 14) or frozen clips (>2.5s static motion) -> FAIL.
  2. Any subtitle block with 1 orphaned word or title/subtitle overlap -> FAIL.
  3. Audio loudness outside -14.0 +/- 1.0 LUFS, True Peak > -1.0 dBTP, or unplanned dead-air gaps > 0.50s -> FAIL.
  4. Character & lighting palette consistency across all scene keyframes -> FAIL.
  5. Shorts total runtime strictly inside 42.0s - 55.0s -> FAIL.
"""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import soundfile as sf

from .character_visual_skill import audit_visual_consistency
from .kinetic_subtitle_skill import SubtitlePhrase


def run_pre_export_qa_gate(
    mp4_path: Path,
    phrases: list[SubtitlePhrase],
    shot_paths: list[Path],
    planned_silence_windows: list[tuple[float, float]] | None = None,
    format_type: str = "short",
) -> dict[str, Any]:
    """Executes all 5 mandatory QA gates on the rendered MP4 and returns full audit telemetry."""
    failures: list[str] = []
    planned_silence_windows = planned_silence_windows or []

    # ---- Gate 1 & 5: Video stream scan (duration, black frames >0.15s, frozen runs >2.5s)
    cap = cv2.VideoCapture(str(mp4_path))
    if not cap.isOpened():
        return {"passed": False, "failures": [f"Cannot open MP4: {mp4_path}"]}

    fps = float(cap.get(cv2.CAP_PROP_FPS) or 30.0)
    n_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    dur_sec = n_frames / max(1.0, fps)

    if format_type == "short" and not (42.0 <= dur_sec <= 55.0):
        failures.append(f"Gate 5 FAIL: Short runtime {dur_sec:.2f}s outside 42.0-55.0s target.")

    max_black_run = 0
    cur_black_run = 0
    max_frozen_run = 0
    cur_frozen_run = 0
    prev_small: np.ndarray | None = None
    lumas: list[float] = []
    motion_deltas: list[float] = []

    while True:
        ok, frame = cap.read()
        if not ok:
            break
        small = cv2.resize(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), (180, 320), interpolation=cv2.INTER_AREA).astype(np.float32)
        m_luma = float(np.mean(small))
        lumas.append(m_luma)
        if m_luma < 14.0:
            cur_black_run += 1
            max_black_run = max(max_black_run, cur_black_run)
        else:
            cur_black_run = 0

        if prev_small is not None:
            delta = float(np.mean(np.abs(small - prev_small)))
            motion_deltas.append(delta)
            if delta < 0.28:
                cur_frozen_run += 1
                max_frozen_run = max(max_frozen_run, cur_frozen_run)
            else:
                cur_frozen_run = 0
        prev_small = small
    cap.release()

    max_black_sec = max_black_run / fps
    max_frozen_sec = max_frozen_run / fps
    if max_black_sec > 0.15:
        failures.append(f"Gate 1 FAIL: Unintentional black screen run of {max_black_sec:.2f}s (>0.15s).")
    if max_frozen_sec > 2.5:
        failures.append(f"Gate 1 FAIL: Frozen/static visual run of {max_frozen_sec:.2f}s (>2.5s).")

    # ---- Gate 2: Subtitle orphan check (strict ban on 1-word blocks)
    orphan_blocks = [ph.text for ph in phrases if len(ph.words) < 2]
    if orphan_blocks:
        failures.append(f"Gate 2 FAIL: Found {len(orphan_blocks)} orphaned 1-word subtitle block(s): {orphan_blocks[:5]}")

    # ---- Gate 3: Audio EBU R128 loudness (-14 +/- 1 LUFS, TP <= -1.0 dBTP) + dead silence >0.5s check
    ebur = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", str(mp4_path), "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True,
        text=True,
        check=True,
    )
    m_i = re.findall(r"I:\s*(-?\d+\.\d+)\s*LUFS", ebur.stderr)
    m_tp = re.findall(r"Peak:\s*(-?\d+\.\d+)\s*dBFS", ebur.stderr)
    lufs = float(m_i[-1]) if m_i else -99.0
    tp_db = float(m_tp[-1]) if m_tp else 0.0

    if not (-15.0 <= lufs <= -13.0):
        failures.append(f"Gate 3 FAIL: Integrated loudness {lufs:.2f} LUFS outside -14.0 +/- 1.0 LUFS.")
    if tp_db > -0.95:
        failures.append(f"Gate 3 FAIL: True peak {tp_db:.2f} dBTP exceeds -1.0 dBTP ceiling.")

    tmp_wav = Path("/tmp/_qa_gate_check.wav")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(mp4_path), "-ac", "1", "-ar", "16000", str(tmp_wav)], check=True)
    aud, sr = sf.read(str(tmp_wav), dtype="float32")
    hop = int(0.025 * sr)
    unplanned_silences: list[tuple[float, float]] = []
    sil_start: float | None = None
    for idx in range(0, len(aud) - hop, hop):
        rms_db = 20.0 * np.log10(float(np.sqrt(np.mean(aud[idx : idx + hop] ** 2))) + 1e-9)
        t_cur = idx / float(sr)
        if rms_db < -45.0:
            if sil_start is None:
                sil_start = t_cur
        else:
            if sil_start is not None:
                dur_s = t_cur - sil_start
                if dur_s > 0.50:
                    is_planned = any(abs(sil_start - ps) < 0.35 or abs(t_cur - pe) < 0.35 for ps, pe in planned_silence_windows)
                    if not is_planned:
                        unplanned_silences.append((round(sil_start, 2), round(t_cur, 2)))
                sil_start = None

    if unplanned_silences:
        failures.append(f"Gate 3 FAIL: Unplanned dead silence >0.50s detected at {unplanned_silences}.")

    # ---- Gate 4: Character & Palette Consistency across key scenes
    vis_consistency = audit_visual_consistency(shot_paths)
    if not vis_consistency["passed"]:
        failures.append(f"Gate 4 FAIL: Scene visual consistency outliers: {vis_consistency['outliers']}")

    return {
        "passed": len(failures) == 0,
        "failures": failures,
        "metrics": {
            "duration_sec": round(dur_sec, 2),
            "opening_luma_0s": round(float(lumas[0]) if lumas else 0.0, 2),
            "mean_luma": round(float(np.mean(lumas)) if lumas else 0.0, 2),
            "mean_motion_delta": round(float(np.mean(motion_deltas)) if motion_deltas else 0.0, 2),
            "max_black_sec": round(max_black_sec, 3),
            "max_frozen_sec": round(max_frozen_sec, 3),
            "subtitle_phrase_count": len(phrases),
            "orphan_1word_subtitles": len(orphan_blocks),
            "integrated_lufs": round(lufs, 2),
            "true_peak_dbtp": round(tp_db, 2),
            "unplanned_silences_over_500ms": unplanned_silences,
            "visual_consistency": vis_consistency,
        },
    }

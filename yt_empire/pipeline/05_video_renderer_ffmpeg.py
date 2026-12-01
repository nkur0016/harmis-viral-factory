"""Stage 05: High-Speed Single-Pass Parallel Video Renderer (`05_video_renderer_ffmpeg.py`).

Builds broadcast-ready outputs matching exact 2026 technical specifications with ZERO `libass`/`fontconfig`
hangs on Windows or Linux (explicit `fontfile` `drawtext` burned directly inside parallel segment workers +
instant lossless `-c:v copy -c:a copy` mux!):
  - Short-Form (`short_final.mp4`): 1080x1920 (9:16), 60fps, H.264 (`yuv420p`, TV range `bt709`), AAC 192k (`-14.0 LUFS`),
    word-by-word highlighted kinetic captions (`#FACC15` active word highlight in UI-safe center zone `y=975..1075`),
    automatic B-cut sub-splitting so EVERY visual cut is strictly `<= 3.0s`!
  - Long-Form (`long_final.mp4`): 1920x1080 (16:9), 30fps, H.264 (`yuv420p`, TV range `bt709`), AAC 192k (`-14.0 LUFS`),
    `>=510s` (8m30s+) continuous pan/zoom camera motion with automatic B-cut sub-splitting so EVERY visual cut is `<= 12.0s`!
"""
from __future__ import annotations

import concurrent.futures
import json
import math
import os
import re
from pathlib import Path
from typing import Any

from .common import ffprobe_duration, load_capabilities, run_cmd

ALT_MOTIONS = ["zoom_pull_back", "pan_right_scan", "orbit_tilt", "zoom_push_in"]


def _resolve_bold_font_for_ffmpeg() -> str:
    """Return FFmpeg-escaped explicit TTF path (bypasses fontconfig scan completely on Windows & Linux)."""
    candidates = [
        "C:/Windows/Fonts/arialbd.ttf",
        "C:/Windows/Fonts/segoeuib.ttf",
        "C:/Windows/Fonts/impact.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/local/share/fonts/oswald/Oswald.ttf",
    ]
    for fp in candidates:
        if Path(fp).exists():
            return fp.replace("\\", "/").replace(":", r"\:")
    return ""


def _esc_drawtext(txt: str) -> str:
    s = str(txt or "")
    s = s.replace("'", "\u2019").replace("\\", "").replace(":", " -").replace('"', "").replace(",", "")
    s = s.replace("%", r"\%")
    return re.sub(r"\s+", " ", s).strip()


def _extract_scene_word_chunks(scene: dict[str, Any], dur: float) -> list[dict[str, Any]]:
    """Return 2-3 word timed chunks + active highlighted word within a single scene's local [0, dur] timeline."""
    dur = max(0.4, dur)
    words = [w for w in scene["narration_line"].split() if w.strip()]
    if not words:
        return []
    weights = [max(2, len(re.sub(r"\W+", "", w))) for w in words]
    tot_w = sum(weights)
    acc = 0.0
    word_times = []
    for w, wt in zip(words, weights):
        ws = dur * (acc / tot_w)
        acc += wt
        we = dur * (acc / tot_w)
        word_times.append({"word": w.upper(), "start": round(ws, 3), "end": round(we, 3)})

    events: list[dict[str, Any]] = []
    idx_w = 0
    while idx_w < len(word_times):
        # Group 2 words if 3 words would exceed 21 chars (prevents any right-edge caption clipping!)
        grp3 = word_times[idx_w : idx_w + 3]
        if len(grp3) == 3 and len(" ".join(x["word"] for x in grp3)) > 21:
            grp = word_times[idx_w : idx_w + 2]
        else:
            grp = grp3
        idx_w += len(grp)
        phrase = " ".join(x["word"] for x in grp)
        for active_idx, item in enumerate(grp):
            st = item["start"]
            en = grp[active_idx + 1]["start"] if active_idx + 1 < len(grp) else item["end"]
            events.append({
                "start": round(st, 3),
                "end": round(max(st + 0.05, en), 3),
                "phrase": phrase,
                "active_word": item["word"],
            })
    return events


def _render_single_segment_worker(task: tuple[str, str, float, int, int, int, str, str, str]) -> str:
    img_path, out_seg, dur, out_w, out_h, fps, motion, vcodec, extra_vf = task
    dur = max(0.45, dur)
    # Clamp vertical crop offset strictly inside [0.24*(ih-out_h) .. 0.76*(ih-out_h)] so top headers & lower fact cards NEVER clip or collide with center captions!
    if motion == "zoom_push_in":
        crop_vf = f"crop={out_w}:{out_h}:'(iw-{out_w})*0.5 + (iw-{out_w})*0.36*sin(2*PI*t/{dur*2:.2f})':'(ih-{out_h})*(0.74 - 0.48*t/{dur:.2f})'"
    elif motion == "pan_right_scan":
        crop_vf = f"crop={out_w}:{out_h}:'(iw-{out_w})*(0.10 + 0.80*t/{dur:.2f})':'(ih-{out_h})*0.50'"
    elif motion == "orbit_tilt":
        crop_vf = f"crop={out_w}:{out_h}:'(iw-{out_w})*(0.50+0.38*cos(PI*t/{dur:.2f}))':'(ih-{out_h})*(0.50+0.24*sin(PI*t/{dur:.2f}))'"
    elif motion == "zoom_pull_back":
        crop_vf = f"crop={out_w}:{out_h}:'(iw-{out_w})*(0.90 - 0.80*t/{dur:.2f})':'(ih-{out_h})*(0.26 + 0.48*t/{dur:.2f})'"
    else:
        crop_vf = f"crop={out_w}:{out_h}:'(iw-{out_w})*0.50':'(ih-{out_h})*(0.26 + 0.48*t/{dur:.2f})'"

    color_tv = "scale=in_range=pc:out_range=tv,format=yuv420p"
    full_vf = f"{crop_vf},{extra_vf},{color_tv}" if extra_vf else f"{crop_vf},{color_tv}"
    enc_args = (
        [
            "-c:v", "h264_nvenc", "-preset", "p4", "-cq", "18", "-b:v", "4500k", "-maxrate", "8000k",
            "-pix_fmt", "yuv420p", "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        ]
        if vcodec == "h264_nvenc"
        else [
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
            "-pix_fmt", "yuv420p", "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        ]
    )
    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-loop", "1", "-framerate", str(fps), "-t", f"{dur:.3f}", "-i", img_path,
        "-vf", full_vf, "-r", str(fps), *enc_args, "-an", out_seg,
    ]
    run_cmd(cmd)
    return out_seg


def _detect_working_encoder() -> str:
    caps = load_capabilities()
    pref = (caps.get("selected_fast_stack") or {}).get("video_encoder", "libx264")
    if pref == "h264_nvenc" and os.getenv("GITHUB_ACTIONS") != "true":
        try:
            run_cmd([
                "ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=black:s=320x240:d=0.2",
                "-c:v", "h264_nvenc", "-f", "null", "-",
            ])
            return "h264_nvenc"
        except Exception:
            return "libx264"
    return "libx264"


def render_short_and_long_videos(
    channel_id: str,
    storyboard: dict[str, Any],
    audio_meta: dict[str, Any],
    run_dir: Path,
    workers: int = 4,
) -> dict[str, Any]:
    vcodec = _detect_working_encoder()
    max_w = min(3, workers) if vcodec == "h264_nvenc" else max(2, min(6, workers))
    font_esc = _resolve_bold_font_for_ffmpeg()
    font_opt = f"fontfile='{font_esc}':" if font_esc else ""

    # ==================== 1. RENDER SHORT-FORM (1080x1920 @ 60fps, Every Visual Cut <= 3.0s!) ====================
    s_seg_dir = run_dir / "_segs_short"
    for old_f in s_seg_dir.glob("*.mp4"):
        old_f.unlink(missing_ok=True)
    s_seg_dir.mkdir(parents=True, exist_ok=True)
    short_scenes = storyboard["short"]["scenes"]
    s_tasks = []
    short_seg_durs: list[float] = []
    total_word_events = 0
    s_seg_idx = 0

    for idx, sc in enumerate(short_scenes):
        dur = max(0.8, float(sc["end_sec"]) - float(sc["start_sec"]))
        evts = _extract_scene_word_chunks(sc, dur)
        total_word_events += len(evts)

        # Sub-split any scene > 2.85s into <= 2.85s distinct visual cuts (primary + B-cut) so max_visual_cut_sec <= 3.0s!
        n_cuts = max(1, math.ceil(dur / 2.85))
        cut_len = dur / n_cuts
        for c_i in range(n_cuts):
            win_s = c_i * cut_len
            win_e = dur if c_i == n_cuts - 1 else (c_i + 1) * cut_len
            sub_d = max(0.45, win_e - win_s)
            short_seg_durs.append(round(sub_d, 3))

            img_use = sc.get("alt_image_path") if (c_i % 2 == 1 and sc.get("alt_image_path")) else sc["image_path"]
            mot_use = sc["camera_motion"] if c_i == 0 else ALT_MOTIONS[(idx + c_i) % len(ALT_MOTIONS)]
            dt_filters: list[str] = []
            for ev in evts:
                ov_s = max(win_s, ev["start"])
                ov_e = min(win_e, ev["end"])
                if ov_e - ov_s < 0.03:
                    continue
                loc_s = round(ov_s - win_s, 3)
                loc_e = round(ov_e - win_s, 3)
                phr = _esc_drawtext(ev["phrase"])
                act = _esc_drawtext(ev["active_word"])
                p_fs = min(56, max(34, int(920 / max(1.0, len(phr) * 0.62))))
                a_fs = min(70, max(44, int(920 / max(1.0, len(act) * 0.65))))
                dt_filters.append(
                    f"drawtext={font_opt}text='{phr}':fontsize={p_fs}:fontcolor=white:borderw=5:bordercolor=black:"
                    f"box=1:boxcolor=black@0.58:boxborderw=16:x=(w-text_w)/2:y=972:enable='between(t,{loc_s:.3f},{loc_e:.3f})'"
                )
                dt_filters.append(
                    f"drawtext={font_opt}text='{act}':fontsize={a_fs}:fontcolor=0xFACC15:borderw=6:bordercolor=black:"
                    f"x=(w-text_w)/2:y=1058:enable='between(t,{loc_s:.3f},{loc_e:.3f})'"
                )
            seg_out = s_seg_dir / f"seg_{s_seg_idx:03d}.mp4"
            s_tasks.append((img_use, str(seg_out), sub_d, 1080, 1920, 60, mot_use, vcodec, ",".join(dt_filters)))
            s_seg_idx += 1

    with concurrent.futures.ProcessPoolExecutor(max_workers=max_w) as pool:
        s_segs = list(pool.map(_render_single_segment_worker, s_tasks))

    s_concat = s_seg_dir / "concat.txt"
    s_concat.write_text("".join(f"file '{Path(p).resolve().as_posix()}'\n" for p in s_segs), encoding="utf-8")
    short_final = run_dir / "short_final.mp4"
    run_cmd([
        "ffmpeg", "-y", "-v", "error",
        "-f", "concat", "-safe", "0", "-i", str(s_concat),
        "-i", str(run_dir / "short_audio_master.m4a"),
        "-c:v", "copy", "-c:a", "copy",
        "-shortest", "-movflags", "+faststart", str(short_final),
    ])

    # ==================== 2. RENDER LONG-FORM (1920x1080 @ 30fps, Every Visual Cut <= 12.0s!) ====================
    l_seg_dir = run_dir / "_segs_long"
    for old_f in l_seg_dir.glob("*.mp4"):
        old_f.unlink(missing_ok=True)
    l_seg_dir.mkdir(parents=True, exist_ok=True)
    long_scenes = storyboard["long"]["scenes"]

    l_tasks = []
    long_seg_durs: list[float] = []
    seg_counter = 0
    for idx, sc in enumerate(long_scenes):
        t0, t1 = float(sc["start_sec"]), float(sc["end_sec"])
        dur = max(1.0, t1 - t0)
        callout_txt = _esc_drawtext(f"{sc['headline']}  |  {sc['sub_callout']}")[:54]
        n_lcuts = max(1, math.ceil(dur / 11.2))
        lcut_len = dur / n_lcuts
        for lc_i in range(n_lcuts):
            sub_d = dur - lc_i * lcut_len if lc_i == n_lcuts - 1 else lcut_len
            sub_d = max(0.8, sub_d)
            long_seg_durs.append(round(sub_d, 3))
            img_l = sc.get("alt_image_path") if (lc_i % 2 == 1 and sc.get("alt_image_path")) else sc["image_path"]
            m_kind = sc["camera_motion"] if lc_i == 0 else ALT_MOTIONS[(idx + lc_i) % len(ALT_MOTIONS)]
            seg_out = l_seg_dir / f"lseg_{seg_counter:03d}.mp4"
            dt_long = (
                f"drawtext={font_opt}text='{callout_txt}':fontsize=36:fontcolor=0xF8FAFC:borderw=3:bordercolor=black:"
                f"box=1:boxcolor=0x090E1A@0.78:boxborderw=16:x=(w-text_w)/2:y=h-92:enable='between(t,0.15,{max(0.4, sub_d - 0.15):.2f})'"
            )
            l_tasks.append((img_l, str(seg_out), sub_d, 1920, 1080, 30, m_kind, vcodec, dt_long))
            seg_counter += 1

    with concurrent.futures.ProcessPoolExecutor(max_workers=max_w) as pool:
        l_segs = list(pool.map(_render_single_segment_worker, l_tasks))

    l_concat = l_seg_dir / "concat.txt"
    l_concat.write_text("".join(f"file '{Path(p).resolve().as_posix()}'\n" for p in l_segs), encoding="utf-8")
    long_final = run_dir / "long_final.mp4"
    run_cmd([
        "ffmpeg", "-y", "-v", "error",
        "-f", "concat", "-safe", "0", "-i", str(l_concat),
        "-i", str(run_dir / "long_audio_master.m4a"),
        "-c:v", "copy", "-c:a", "copy",
        "-shortest", "-movflags", "+faststart", str(long_final),
    ])

    manifest = {
        "channel_id": channel_id,
        "encoder_used": vcodec,
        "short_output": {
            "path": str(short_final),
            "resolution": "1080x1920",
            "fps": 60,
            "duration_sec": round(ffprobe_duration(short_final), 2),
            "segments_rendered": len(s_segs),
            "max_visual_cut_sec": round(max(short_seg_durs) if short_seg_durs else 0.0, 2),
            "word_highlight_events": total_word_events,
        },
        "long_output": {
            "path": str(long_final),
            "resolution": "1920x1080",
            "fps": 30,
            "duration_sec": round(ffprobe_duration(long_final), 2),
            "segments_rendered": len(l_segs),
            "max_visual_cut_sec": round(max(long_seg_durs) if long_seg_durs else 0.0, 2),
        },
    }
    (run_dir / "project_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest

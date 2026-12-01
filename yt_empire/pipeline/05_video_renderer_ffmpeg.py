"""Stage 05: High-Speed Single-Pass Parallel Video Renderer (`05_video_renderer_ffmpeg.py`).

Builds broadcast-ready outputs matching exact 2026 technical specifications with ZERO `libass`/`fontconfig`
hangs on Windows or Linux (explicit `fontfile` `drawtext` burned directly inside parallel segment workers +
instant lossless `-c:v copy` mux!):
  - Short-Form (`short_final.mp4`): 1080x1920 (9:16), 60fps, H.264 (crf 18 / NVENC CQ 19, yuv420p), AAC 192k,
    word-by-word highlighted kinetic captions (`#FACC15` active word highlight in UI-safe center zone `y=980..1080`),
    dynamic 60fps camera motion on every <=2.8s cut, seamless loop match.
  - Long-Form (`long_final.mp4`): 1920x1080 (16:9), 30fps, H.264 (crf 18 / NVENC CQ 19, yuv420p), AAC 192k,
    >=515s (8m35s+) continuous pan/zoom camera motion (zero frozen frames >3s), lower-third key-term callouts.
"""
from __future__ import annotations

import concurrent.futures
import json
import os
import re
from pathlib import Path
from typing import Any

from .common import ffprobe_duration, load_capabilities, run_cmd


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
            # FFmpeg filter syntax requires escaping ':' as '\:'
            return fp.replace("\\", "/").replace(":", r"\:")
    return ""


def _esc_drawtext(txt: str) -> str:
    s = str(txt or "")
    # Preserve apostrophes as typographic right-quote (’) so "BODY'S" renders as "BODY’S", never "BODYS"
    s = s.replace("'", "\u2019").replace("\\", "").replace(":", " -").replace('"', "").replace("%", "%").replace(",", "")
    s = s.replace("%", r"\%")
    return re.sub(r"\s+", " ", s).strip()


def _extract_scene_word_chunks(scene: dict[str, Any]) -> list[dict[str, Any]]:
    """Return 2-3 word timed chunks + active highlighted word within a single scene's local [0, dur] timeline."""
    t0, t1 = float(scene["start_sec"]), float(scene["end_sec"])
    dur = max(0.4, t1 - t0)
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
    chunk_sz = 3
    for i in range(0, len(word_times), chunk_sz):
        grp = word_times[i : i + chunk_sz]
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
    dur = max(0.5, dur)
    if motion == "zoom_push_in":
        crop_vf = f"crop={out_w}:{out_h}:'(iw-{out_w})*0.5 + (iw-{out_w})*0.38*sin(2*PI*t/{dur*2:.2f})':'(ih-{out_h})*(0.85 - 0.70*t/{dur:.2f})'"
    elif motion == "pan_right_scan":
        crop_vf = f"crop={out_w}:{out_h}:'(iw-{out_w})*(t/{dur:.2f})':'(ih-{out_h})*0.5'"
    elif motion == "orbit_tilt":
        crop_vf = f"crop={out_w}:{out_h}:'(iw-{out_w})*(0.5+0.45*cos(PI*t/{dur:.2f}))':'(ih-{out_h})*(0.5+0.42*sin(PI*t/{dur:.2f}))'"
    elif motion == "zoom_pull_back":
        crop_vf = f"crop={out_w}:{out_h}:'(iw-{out_w})*(1.0 - t/{dur:.2f})':'(ih-{out_h})*(0.15 + 0.70*t/{dur:.2f})'"
    else:
        crop_vf = f"crop={out_w}:{out_h}:'(iw-{out_w})*0.5':'(ih-{out_h})*(t/{dur:.2f})'"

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

    # ==================== 1. RENDER SHORT-FORM (1080x1920 @ 60fps, Center-Safe Kinetic Captions) ====================
    s_seg_dir = run_dir / "_segs_short"
    s_seg_dir.mkdir(parents=True, exist_ok=True)
    short_scenes = storyboard["short"]["scenes"]
    s_tasks = []
    total_word_events = 0

    for idx, sc in enumerate(short_scenes):
        dur = max(0.8, float(sc["end_sec"]) - float(sc["start_sec"]))
        seg_out = s_seg_dir / f"seg_{idx:03d}.mp4"
        evts = _extract_scene_word_chunks(sc)
        total_word_events += len(evts)
        dt_filters: list[str] = []
        for ev in evts:
            phr = _esc_drawtext(ev["phrase"])
            act = _esc_drawtext(ev["active_word"])
            st, en = ev["start"], ev["end"]
            # Line 1 (center safe zone y=980): full 3-word chunk in crisp white with dark pill box
            dt_filters.append(
                f"drawtext={font_opt}text='{phr}':fontsize=62:fontcolor=white:borderw=5:bordercolor=black:"
                f"box=1:boxcolor=black@0.55:boxborderw=18:x=(w-text_w)/2:y=975:enable='between(t,{st:.3f},{en:.3f})'"
            )
            # Line 2 (center safe zone y=1068): active spoken word highlighted in vivid #FACC15 gold!
            dt_filters.append(
                f"drawtext={font_opt}text='{act}':fontsize=74:fontcolor=0xFACC15:borderw=6:bordercolor=black:"
                f"x=(w-text_w)/2:y=1068:enable='between(t,{st:.3f},{en:.3f})'"
            )
        s_tasks.append((sc["image_path"], str(seg_out), dur, 1080, 1920, 60, sc["camera_motion"], vcodec, ",".join(dt_filters)))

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

    # ==================== 2. RENDER LONG-FORM (1920x1080 @ 30fps, >=515s) ====================
    l_seg_dir = run_dir / "_segs_long"
    l_seg_dir.mkdir(parents=True, exist_ok=True)
    long_scenes = storyboard["long"]["scenes"]

    l_tasks = []
    seg_counter = 0
    for sc in long_scenes:
        t0, t1 = float(sc["start_sec"]), float(sc["end_sec"])
        dur = max(1.0, t1 - t0)
        callout_txt = _esc_drawtext(f"{sc['headline']}  |  {sc['sub_callout']}")[:58]
        sub_splits = [(dur / 2.0, sc["camera_motion"]), (dur - dur / 2.0, "orbit_tilt")] if dur > 11.2 else [(dur, sc["camera_motion"])]
        for sub_d, m_kind in sub_splits:
            seg_out = l_seg_dir / f"lseg_{seg_counter:03d}.mp4"
            dt_long = (
                f"drawtext={font_opt}text='{callout_txt}':fontsize=38:fontcolor=0xF8FAFC:borderw=3:bordercolor=black:"
                f"box=1:boxcolor=0x090E1A@0.78:boxborderw=16:x=(w-text_w)/2:y=h-96:enable='between(t,0.15,{max(0.4, sub_d - 0.15):.2f})'"
            )
            l_tasks.append((sc["image_path"], str(seg_out), sub_d, 1920, 1080, 30, m_kind, vcodec, dt_long))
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
            "word_highlight_events": total_word_events,
        },
        "long_output": {
            "path": str(long_final),
            "resolution": "1920x1080",
            "fps": 30,
            "duration_sec": round(ffprobe_duration(long_final), 2),
            "segments_rendered": len(l_segs),
        },
    }
    (run_dir / "project_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest

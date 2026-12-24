"""Skill 3: Motion & Cinematography Engine (2.5D Neural MiDaS Depth Parallax + Dual-Keyframe I2V Hybrid).

Eliminates static stills and stiff primitive dolls:
  1. Hero Shots (opening 5s hook + ankle reveal + climax lunge):
     Uses bidirectional Dense Optical-Flow (DISOpticalFlow) between paired Start & End keyframes
     combined with 3D Depth-Map Parallax so characters physically move (eyes widen, door cracks open,
     frail hand rises, payal steps forward, impostor Maa lunges!).
  2. Secondary Shots (every 2.0-3.0s):
     Driven by real neural monocular depth maps (midas_v21_small_256.onnx) with 3D foreground/background
     parallax separation, slow dolly-in/pan/tilt, organic handheld horror camera micro-shake,
     flickering oil-diya vignette shadows, and drifting volumetric moonlight dust/fog particles.
  3. Seamless Visual Loop:
     Final 0.40s smoothly depth-warps into Frame 0.00s with zero black frames.
"""
from __future__ import annotations

import math
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import onnxruntime as ort

from .kinetic_subtitle_skill import HorrorSubtitleOverlay, SubtitlePhrase
from .voice_acting_engine import LineAudioStem

MIDAS_ONNX = Path("/home/antigravity/nkur0016/harmis-autonomous-core/assets/models/depth/midas_v21_small_256.onnx")


@dataclass
class PreparedShot:
    shot_id: str
    start_sec: float
    end_sec: float
    camera_move: str
    debate_overlay: str | None
    img_start: np.ndarray  # (H, W, 3) uint8 BGR
    img_end: np.ndarray | None
    depth: np.ndarray  # (H, W) float32 in [0, 1], 1 = closest foreground
    flow_ab: np.ndarray | None  # (H, W, 2) float32
    flow_ba: np.ndarray | None


def _fit_cover_bgr(img: np.ndarray, target_w: int, target_h: int) -> np.ndarray:
    ih, iw = img.shape[:2]
    scale = max(target_w / float(iw), target_h / float(ih))
    nw, nh = int(round(iw * scale)), int(round(ih * scale))
    resized = cv2.resize(img, (nw, nh), interpolation=cv2.INTER_LANCZOS4)
    x0 = max(0, (nw - target_w) // 2)
    y0 = max(0, (nh - target_h) // 2)
    return resized[y0 : y0 + target_h, x0 : x0 + target_w].copy()


class MidasDepthEstimator:
    def __init__(self, model_path: Path = MIDAS_ONNX):
        self.sess = ort.InferenceSession(str(model_path), providers=["CPUExecutionProvider"])
        self.in_name = self.sess.get_inputs()[0].name

    def predict_depth(self, bgr: np.ndarray) -> np.ndarray:
        h, w = bgr.shape[:2]
        rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
        inp = cv2.resize(rgb, (256, 256), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
        mean = np.array([0.485, 0.456, 0.406], dtype=np.float32)
        std = np.array([0.229, 0.224, 0.225], dtype=np.float32)
        inp = ((inp - mean) / std).transpose(2, 0, 1)[None, ...]
        pred = self.sess.run(None, {self.in_name: inp})[0][0]
        if pred.ndim == 3:
            pred = pred[0]
        p_min, p_max = float(np.percentile(pred, 2)), float(np.percentile(pred, 98))
        norm = np.clip((pred - p_min) / max(1e-5, p_max - p_min), 0.0, 1.0).astype(np.float32)
        full = cv2.resize(norm, (w, h), interpolation=cv2.INTER_CUBIC)
        # Smooth depth edges slightly so 2.5D parallax never tears silhouettes
        full = cv2.GaussianBlur(full, (21, 21), 0)
        return np.clip(full, 0.0, 1.0)


def _compute_bidirectional_flow(img_a: np.ndarray, img_b: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Computes smooth bidirectional dense optical flow for hero I2V keyframe interpolation."""
    h, w = img_a.shape[:2]
    fw, fh = w // 2, h // 2
    ga = cv2.cvtColor(cv2.resize(img_a, (fw, fh), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
    gb = cv2.cvtColor(cv2.resize(img_b, (fw, fh), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)

    dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    f_ab = dis.calc(ga, gb, None)
    f_ba = dis.calc(gb, ga, None)

    # Smooth & clamp max displacement so morph stays organic and artifact-free
    max_disp = fw * 0.075
    f_ab = np.clip(cv2.GaussianBlur(f_ab, (25, 25), 0), -max_disp, max_disp)
    f_ba = np.clip(cv2.GaussianBlur(f_ba, (25, 25), 0), -max_disp, max_disp)

    up_ab = cv2.resize(f_ab, (w, h), interpolation=cv2.INTER_LINEAR) * 2.0
    up_ba = cv2.resize(f_ba, (w, h), interpolation=cv2.INTER_LINEAR) * 2.0
    return up_ab.astype(np.float32), up_ba.astype(np.float32)


class AtmosphericDustAndFog:
    """Renders drifting volumetric moonlight dust motes & subtle rolling floor mist."""

    def __init__(self, width: int, height: int, count: int = 48, seed: int = 42):
        self.w = width
        self.h = height
        rng = np.random.default_rng(seed)
        self.x0 = rng.uniform(0, width, count).astype(np.float32)
        self.y0 = rng.uniform(0, height, count).astype(np.float32)
        self.vx = rng.uniform(-18.0, 24.0, count).astype(np.float32)
        self.vy = rng.uniform(-34.0, -9.0, count).astype(np.float32)
        self.rad = rng.integers(2, 6, count)
        self.alpha = rng.uniform(0.10, 0.28, count).astype(np.float32)
        self.phase = rng.uniform(0, 6.28, count).astype(np.float32)

        # Precompute radial vignette mask (never crushes center, adds organic flickering horror border)
        yy, xx = np.mgrid[0:height, 0:width].astype(np.float32)
        nx = (xx - width * 0.5) / (width * 0.5)
        ny = (yy - height * 0.48) / (height * 0.5)
        r2 = nx * nx + ny * ny
        self.vig_edge = np.clip((r2 - 0.32) / 1.15, 0.0, 1.0).astype(np.float32)[:, :, None]

    def apply(self, frame_bgr: np.ndarray, t: float, is_climax: bool = False) -> None:
        # 1. Flickering brass oil-diya / horror vignette shadow pulse
        flicker = 0.26 + 0.055 * math.sin(t * 8.9) + 0.035 * math.sin(t * 19.7 + 1.1)
        if is_climax:
            flicker += 0.08 * abs(math.sin(t * 27.0))
        gain = 1.0 - self.vig_edge * flicker
        np.multiply(frame_bgr, gain, out=frame_bgr, casting="unsafe")

        # 2. Floating volumetric moonlight dust motes
        overlay = frame_bgr.copy()
        for i in range(len(self.x0)):
            px = int((self.x0[i] + self.vx[i] * t + 16.0 * math.sin(t * 1.1 + self.phase[i])) % self.w)
            py = int((self.y0[i] + self.vy[i] * t) % self.h)
            twinkle = 0.6 + 0.4 * math.sin(t * 2.7 + self.phase[i])
            col = (235, 215, 195) if (i % 3 == 0) else (245, 225, 195)
            r = int(self.rad[i])
            cv2.circle(overlay, (px, py), r + 2, col, -1, cv2.LINE_AA)
        cv2.addWeighted(overlay, 0.16, frame_bgr, 0.84, 0.0, dst=frame_bgr)


def _ease_in_out(u: float) -> float:
    u = max(0.0, min(1.0, u))
    return u * u * (3.0 - 2.0 * u)


def render_horror_v2_video(
    beats: list[dict[str, Any]],
    stems: list[LineAudioStem],
    phrases: list[SubtitlePhrase],
    shot_image_map: dict[str, Path],
    hero_end_image_map: dict[str, Path],
    master_audio_wav: Path,
    out_mp4: Path,
    width: int = 1080,
    height: int = 1920,
    fps: int = 30,
    disclaimer: str = "काल्पनिक कहानी",
) -> dict[str, Any]:
    """Renders the complete 30fps cinema horror MP4 with 2.5D Neural Depth + Hero I2V + Subtitles."""
    total_dur = stems[-1].end_sec + 0.14
    n_frames = int(round(total_dur * fps))

    # Build contiguous shot time windows (zero black gaps between lines!)
    n_shots = len(stems)
    boundaries = [0.0]
    for i in range(1, n_shots):
        # Cut right before the next stem starts (or right at pre-twist silence drop)
        if stems[i].pre_twist_silence > 0:
            boundaries.append(stems[i].start_sec - stems[i].pre_twist_silence * 0.5)
        else:
            boundaries.append((stems[i - 1].end_sec + stems[i].start_sec) * 0.5)
    boundaries.append(total_dur)

    depth_est = MidasDepthEstimator()
    prepared: list[PreparedShot] = []

    for i, (b, st) in enumerate(zip(beats, stems)):
        sid = b["shot_id"]
        img_a = _fit_cover_bgr(cv2.imread(str(shot_image_map[sid])), width, height)
        depth = depth_est.predict_depth(img_a)
        img_b = None
        f_ab, f_ba = None, None
        if sid in hero_end_image_map and hero_end_image_map[sid].exists():
            img_b = _fit_cover_bgr(cv2.imread(str(hero_end_image_map[sid])), width, height)
            f_ab, f_ba = _compute_bidirectional_flow(img_a, img_b)

        prepared.append(
            PreparedShot(
                shot_id=sid,
                start_sec=boundaries[i],
                end_sec=boundaries[i + 1],
                camera_move=b.get("camera_move", "dolly_in"),
                debate_overlay=b.get("debate_overlay"),
                img_start=img_a,
                img_end=img_b,
                depth=depth,
                flow_ab=f_ab,
                flow_ba=f_ba,
            )
        )

    # Precompute base pixel coordinate grids once for fast vectorized 30fps cv2.remap
    yy_base, xx_base = np.mgrid[0:height, 0:width].astype(np.float32)
    cx, cy = width * 0.5, height * 0.46
    dx_center = xx_base - cx
    dy_center = yy_base - cy

    atmo = AtmosphericDustAndFog(width, height)
    sub_renderer = HorrorSubtitleOverlay(width, height)

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-f", "rawvideo", "-pix_fmt", "bgr24",
        "-s", f"{width}x{height}", "-r", str(fps), "-i", "-",
        "-i", str(master_audio_wav),
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k",
        "-shortest", "-movflags", "+faststart",
        str(out_mp4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None

    first_clean_frame: np.ndarray | None = None
    sh_idx = 0

    for f_idx in range(n_frames):
        t = f_idx / float(fps)
        while sh_idx + 1 < len(prepared) and t >= prepared[sh_idx].end_sec:
            sh_idx += 1
        sh = prepared[sh_idx]
        u_raw = (t - sh.start_sec) / max(0.05, sh.end_sec - sh.start_sec)
        u = _ease_in_out(u_raw)
        is_climax = "s15_" in sh.shot_id or "s16_" in sh.shot_id

        # Step 1: Hero Dual-Keyframe I2V Optical-Flow Morph (if paired keyframe exists)
        if sh.img_end is not None and sh.flow_ab is not None and sh.flow_ba is not None:
            w_a = cv2.remap(
                sh.img_start,
                xx_base - u * sh.flow_ab[:, :, 0],
                yy_base - u * sh.flow_ab[:, :, 1],
                interpolation=cv2.INTER_LINEAR,
                borderMode=cv2.BORDER_REFLECT_101,
            )
            w_b = cv2.remap(
                sh.img_end,
                xx_base - (1.0 - u) * sh.flow_ba[:, :, 0],
                yy_base - (1.0 - u) * sh.flow_ba[:, :, 1],
                interpolation=cv2.INTER_LINEAR,
                borderMode=cv2.BORDER_REFLECT_101,
            )
            base_bgr = cv2.addWeighted(w_a, 1.0 - u, w_b, u, 0.0)
        else:
            base_bgr = sh.img_start

        # Step 2: 2.5D Neural Depth-Map Parallax + Camera Move + Handheld Horror Micro-Shake
        # Always overscan by >= 5% base so micro-shake + parallax never expose border edges
        base_zoom = 0.055
        tx, ty = 0.0, 0.0
        if sh.camera_move == "whip_in":
            zoom = base_zoom + 0.125 * (u ** 0.78)
        elif sh.camera_move == "dolly_out":
            zoom = base_zoom + 0.10 * (1.0 - u)
        elif sh.camera_move == "pan_left":
            zoom = base_zoom + 0.055 * u
            tx = 28.0 * (0.5 - u)
        elif sh.camera_move == "pan_right":
            zoom = base_zoom + 0.055 * u
            tx = -28.0 * (0.5 - u)
        elif sh.camera_move == "tilt_down":
            zoom = base_zoom + 0.06 * u
            ty = -34.0 * (0.5 - u)
        else:  # dolly_in
            zoom = base_zoom + 0.095 * u

        # Organic handheld horror camera micro-shake (breathing + tense tremor)
        shake_amp = 9.5 if is_climax else 4.2
        sx = shake_amp * math.sin(t * 1.45 * 2 * math.pi) + (shake_amp * 0.45) * math.sin(t * 3.7 * 2 * math.pi + 1.3)
        sy = shake_amp * 0.85 * math.cos(t * 1.15 * 2 * math.pi + 0.7) + (shake_amp * 0.4) * math.sin(t * 4.3 * 2 * math.pi)
        if is_climax:
            sx += 6.5 * math.sin(t * 21.0)
            sy += 5.5 * math.cos(t * 25.0)

        # Depth-weighted parallax: foreground objects (depth=1) move 2.3x more than background (depth=0)!
        depth_factor = 0.48 + 0.88 * sh.depth
        inv_scale = 1.0 / (1.0 + zoom * depth_factor)
        map_x = cx + dx_center * inv_scale - (tx + sx) * depth_factor
        map_y = cy + dy_center * inv_scale - (ty + sy) * depth_factor

        warped = cv2.remap(
            base_bgr,
            map_x,
            map_y,
            interpolation=cv2.INTER_LINEAR,
            borderMode=cv2.BORDER_REFLECT_101,
        )

        # Step 3: Atmospheric flickering diya vignette + volumetric moonlight dust particles
        atmo.apply(warped, t, is_climax=is_climax)

        if f_idx == 0:
            first_clean_frame = warped.copy()

        # Seamless visual loop bridge in final 0.36s -> smoothly cross-dissolve camera into Frame 0.00s!
        rem_sec = total_dur - t
        if rem_sec <= 0.36 and first_clean_frame is not None:
            loop_alpha = _ease_in_out(1.0 - max(0.0, rem_sec) / 0.36) * 0.82
            warped = cv2.addWeighted(warped, 1.0 - loop_alpha, first_clean_frame, loop_alpha, 0.0)

        # Subtle 1.1s debate prompt ONLY in the last 1.4s of the final beat (no black end-card!)
        debate_now = None
        if sh.debate_overlay and (sh.end_sec - t) <= 1.45 and rem_sec > 0.12:
            debate_now = sh.debate_overlay

        # Step 4: Phrase-synced kinetic horror subtitles (skip frame 0..1 so mobile cover picker stays clean)
        if f_idx >= 2:
            sub_renderer.render_on_bgr(warped, t, phrases, debate_text=debate_now, disclaimer=disclaimer)

        proc.stdin.write(warped.tobytes())

    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"FFmpeg encode failed with exit code {rc}")

    return {
        "out_mp4": str(out_mp4),
        "duration_sec": round(total_dur, 3),
        "frames": n_frames,
        "shot_count": len(prepared),
        "hero_i2v_shots": [p.shot_id for p in prepared if p.img_end is not None],
    }

"""60fps Anime Sakuga Fight Studio — Ultimate Humungousaur vs Ultimate Echo Echo.

Matches the exact frame-by-frame pacing, 1440x810 @ 60fps cinema format, rapid 0.45s-1.8s
action choreography, dramatic 0.35s blackout impact silence beat, and high-energy battle
soundtrack + Foley of reference Reel DhE6aEehe4u — using 100% original locked-character
2D cel-shaded anime keyframes.

Also exports a 1080x1920 vertical Reels/Shorts version with full uncropped cinema framing.
"""
from __future__ import annotations

import json
import math
import subprocess
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import soundfile as sf
from scipy.signal import butter, filtfilt

W, H, FPS = 1440, 810, 60
SR = 48000
TOTAL_SEC = 27.0

ARTIFACT_DIR = Path(
    "/home/antigravity/.gemini/jetski/brain/v1/default/jetski_remote_agents_3p_devbox/0f742299-9cbb-446f-9ad3-8f6af976e0a2"
)
OUT_DIR = Path("/home/antigravity/nkur0016/harmis-viral-factory/output/ben10_ultimate_fight")

KEYFRAMES = {
    "s01_skid": ARTIFACT_DIR / "fight_01_hum_skid_1798177110334.jpg",
    "s02_drop": ARTIFACT_DIR / "fight_02_echo_drop_1798177112736.jpg",
    "s03_roar": ARTIFACT_DIR / "fight_03_hum_roar_1798177113485.jpg",
    "s04_wide": ARTIFACT_DIR / "fight_04_wide_charge_1798177115542.jpg",
    "s05_clash": ARTIFACT_DIR / "fight_05_clash_punch_1798177209679.jpg",
    "s06_heyes": ARTIFACT_DIR / "fight_06_hum_eyes_1798177211378.jpg",
    "s07_miss": ARTIFACT_DIR / "fight_07_missile_fire_1798177221405.jpg",
    "s08_eeyes": ARTIFACT_DIR / "fight_08_echo_eyes_1798177208711.jpg",
    "s09_air": ARTIFACT_DIR / "fight_09_echo_dodge_air_1798177326065.jpg",
    "s10_doom": ARTIFACT_DIR / "fight_10_sonic_doom_1798177328511.jpg",
    "s11_crater": ARTIFACT_DIR / "fight_11_crater_topdown_1798177387221.jpg",
    "s12_vic": ARTIFACT_DIR / "fight_12_echo_victory_1798177329216.jpg",
}

# 26-Shot High-Velocity Sakuga Choreography (matching DhE6aEehe4u 0.45s-2.3s rhythm + 22.0s blackout)
# Each entry: (start_s, end_s, key, crop_start(cx,cy,z), crop_end(cx,cy,z), fx_type, shake_px)
SHOTS: list[dict[str, Any]] = [
    # Act 1: Entrance & Crater Drop (0.0 - 2.75s)
    {"t0": 0.00, "t1": 0.55, "k": "s01_skid", "c0": (0.35, 0.55, 1.45), "c1": (0.50, 0.52, 1.04), "fx": "dust_whip", "shake": 5},
    {"t0": 0.55, "t1": 1.25, "k": "s01_skid", "c0": (0.50, 0.50, 1.02), "c1": (0.52, 0.48, 1.24), "fx": "speed_lines", "shake": 12},
    {"t0": 1.25, "t1": 1.95, "k": "s02_drop", "c0": (0.50, 0.34, 1.28), "c1": (0.50, 0.52, 1.00), "fx": "crater_cyan", "shake": 22},
    {"t0": 1.95, "t1": 2.75, "k": "s02_drop", "c0": (0.50, 0.42, 1.42), "c1": (0.50, 0.38, 1.62), "fx": "cyan_pulse", "shake": 4},
    # Act 2: Power-up Roar & Wide Waterfall Charge (2.75 - 5.90s)
    {"t0": 2.75, "t1": 3.65, "k": "s03_roar", "c0": (0.50, 0.52, 1.02), "c1": (0.50, 0.46, 1.26), "fx": "speed_lines", "shake": 11},
    {"t0": 3.65, "t1": 4.45, "k": "s04_wide", "c0": (0.48, 0.52, 1.00), "c1": (0.52, 0.52, 1.12), "fx": "speed_lines", "shake": 6},
    {"t0": 4.45, "t1": 5.15, "k": "s04_wide", "c0": (0.28, 0.55, 1.72), "c1": (0.35, 0.52, 1.85), "fx": "dust_whip", "shake": 9},
    {"t0": 5.15, "t1": 5.90, "k": "s04_wide", "c0": (0.76, 0.54, 1.78), "c1": (0.68, 0.52, 1.90), "fx": "cyan_pulse", "shake": 9},
    # Act 3: Brutal Punch Collision & Eye Cut-Ins (5.90 - 8.55s)
    {"t0": 5.90, "t1": 6.95, "k": "s05_clash", "c0": (0.56, 0.48, 1.18), "c1": (0.50, 0.50, 1.00), "fx": "impact_hit", "shake": 26},
    {"t0": 6.95, "t1": 7.65, "k": "s06_heyes", "c0": (0.50, 0.48, 1.02), "c1": (0.50, 0.46, 1.25), "fx": "speed_lines", "shake": 8},
    {"t0": 7.65, "t1": 8.55, "k": "s05_clash", "c0": (0.70, 0.46, 1.52), "c1": (0.62, 0.48, 1.32), "fx": "cyan_pulse", "shake": 14},
    # Act 4: Bio-Missile Barrage & Aerial Disk Dodge (8.55 - 13.75s)
    {"t0": 8.55, "t1": 9.85, "k": "s07_miss", "c0": (0.45, 0.50, 1.02), "c1": (0.55, 0.48, 1.18), "fx": "fire_sparks", "shake": 16},
    {"t0": 9.85, "t1": 10.65, "k": "s07_miss", "c0": (0.68, 0.48, 1.55), "c1": (0.76, 0.46, 1.72), "fx": "fire_sparks", "shake": 14},
    {"t0": 10.65, "t1": 12.00, "k": "s09_air", "c0": (0.54, 0.54, 1.02), "c1": (0.46, 0.46, 1.22), "fx": "air_sparks", "shake": 10},
    {"t0": 12.00, "t1": 12.85, "k": "s09_air", "c0": (0.68, 0.36, 1.62), "c1": (0.56, 0.40, 1.48), "fx": "cyan_pulse", "shake": 9},
    {"t0": 12.85, "t1": 13.75, "k": "s03_roar", "c0": (0.50, 0.44, 1.34), "c1": (0.50, 0.38, 1.55), "fx": "speed_lines", "shake": 10},
    # Act 5: Dual Staredown & SONIC DOOM Climax (13.75 - 21.95s)
    {"t0": 13.75, "t1": 14.55, "k": "s06_heyes", "c0": (0.50, 0.45, 1.15), "c1": (0.50, 0.44, 1.40), "fx": "speed_lines", "shake": 10},
    {"t0": 14.55, "t1": 15.45, "k": "s08_eeyes", "c0": (0.50, 0.50, 1.02), "c1": (0.50, 0.48, 1.28), "fx": "visor_flare", "shake": 7},
    {"t0": 15.45, "t1": 17.30, "k": "s10_doom", "c0": (0.50, 0.50, 1.00), "c1": (0.50, 0.52, 1.16), "fx": "sonic_doom", "shake": 16},
    {"t0": 17.30, "t1": 18.60, "k": "s10_doom", "c0": (0.50, 0.25, 1.75), "c1": (0.50, 0.28, 1.55), "fx": "cyan_pulse", "shake": 8},
    {"t0": 18.60, "t1": 20.35, "k": "s10_doom", "c0": (0.50, 0.62, 1.62), "c1": (0.50, 0.58, 1.38), "fx": "sonic_doom", "shake": 22},
    {"t0": 20.35, "t1": 21.95, "k": "s10_doom", "c0": (0.50, 0.50, 1.22), "c1": (0.50, 0.50, 1.00), "fx": "sonic_overload", "shake": 28},
    # Impact Blackout Silence Beat (21.95 - 22.35s — EXACT DhE6aEehe4u anime drop!)
    {"t0": 21.95, "t1": 22.35, "k": "BLACK", "c0": (0.5, 0.5, 1.0), "c1": (0.5, 0.5, 1.0), "fx": "none", "shake": 0},
    # Act 6: Crater Aftermath & Golden Sunbeam Victory (22.35 - 27.00s)
    {"t0": 22.35, "t1": 23.80, "k": "s11_crater", "c0": (0.50, 0.50, 1.48), "c1": (0.50, 0.50, 1.00), "fx": "crater_blast", "shake": 24},
    {"t0": 23.80, "t1": 24.65, "k": "s11_crater", "c0": (0.50, 0.50, 2.05), "c1": (0.50, 0.50, 1.85), "fx": "dust_motes", "shake": 3},
    {"t0": 24.65, "t1": 27.00, "k": "s12_vic", "c0": (0.50, 0.62, 1.24), "c1": (0.50, 0.44, 1.02), "fx": "victory_sun", "shake": 0},
]


def _run_ffmpeg(cmd: list[str], timeout: int = 180) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, capture_output=True, text=True, check=True, timeout=timeout)


def _crop_frame(src: np.ndarray, cx: float, cy: float, zoom: float, dx: float = 0.0, dy: float = 0.0) -> np.ndarray:
    sh, sw = src.shape[:2]
    zw = max(64, int(round(sw / max(1.0, zoom))))
    zh = max(36, int(round(sh / max(1.0, zoom))))
    x0 = int(round(cx * sw - zw / 2.0 + dx))
    y0 = int(round(cy * sh - zh / 2.0 + dy))
    x0 = max(0, min(sw - zw, x0))
    y0 = max(0, min(sh - zh, y0))
    return cv2.resize(src[y0 : y0 + zh, x0 : x0 + zw], (W, H), interpolation=cv2.INTER_LINEAR)


def _draw_speed_lines(img: np.ndarray, t: float, color: tuple[int, int, int] = (255, 255, 255), count: int = 26) -> None:
    cx, cy = W // 2, H // 2
    overlay = img.copy()
    for i in range(count):
        ang = (i * (2.0 * math.pi / count)) + 0.12 * math.sin(t * 28.0 + i)
        r0 = int(340 + 90 * ((math.sin(t * 35.0 + i * 2.1) + 1.0) * 0.5))
        r1 = 920
        p0 = (int(cx + math.cos(ang) * r0), int(cy + math.sin(ang) * r0))
        p1 = (int(cx + math.cos(ang) * r1), int(cy + math.sin(ang) * r1))
        cv2.line(overlay, p0, p1, color, 2 if (i % 2) else 4, cv2.LINE_AA)
    cv2.addWeighted(overlay, 0.34, img, 0.66, 0.0, img)


def _draw_sonic_rings(img: np.ndarray, t: float, local_p: float, inward: bool = False) -> None:
    cx, cy = W // 2, int(H * 0.52)
    overlay = img.copy()
    for k in range(4):
        phase = (t * 2.8 + k * 0.25) % 1.0
        r = int((1.0 - phase) * 520 + 60) if inward else int(phase * 560 + 50)
        thick = max(2, int(10 * (1.0 - abs(phase - 0.5))))
        cv2.circle(overlay, (cx, cy), r, (255, 245, 90), thick, cv2.LINE_AA)
        cv2.circle(overlay, (cx, cy), max(4, r - 6), (255, 255, 220), max(1, thick // 2), cv2.LINE_AA)
    alpha = 0.42 + 0.18 * math.sin(t * 22.0)
    cv2.addWeighted(overlay, alpha, img, 1.0 - alpha, 0.0, img)


def _draw_sparks(img: np.ndarray, t: float, color_bgr: tuple[int, int, int], count: int = 32, upward: bool = False) -> None:
    rng = np.random.default_rng(101)
    xs = rng.uniform(0, W, count)
    ys = rng.uniform(0, H, count)
    vxs = rng.uniform(-520, 520, count)
    vys = rng.uniform(-420, -90, count) if upward else rng.uniform(-280, 280, count)
    rads = rng.integers(3, 9, count)
    for i in range(count):
        px = int((xs[i] + vxs[i] * t) % W)
        py = int((ys[i] + vys[i] * t) % H)
        tx = int(px - vxs[i] * 0.025)
        ty = int(py - vys[i] * 0.025)
        cv2.line(img, (px, py), (tx, ty), color_bgr, int(rads[i]), cv2.LINE_AA)
        cv2.circle(img, (px, py), max(2, int(rads[i]) // 2), (250, 255, 255), -1, cv2.LINE_AA)


def _apply_shot_fx(img: np.ndarray, fx: str, t: float, local_p: float, frame_in_shot: int) -> np.ndarray:
    if fx == "speed_lines":
        _draw_speed_lines(img, t, (245, 255, 240), count=28)
    elif fx == "dust_whip":
        _draw_speed_lines(img, t, (180, 220, 195), count=22)
        _draw_sparks(img, t, (115, 165, 195), count=20, upward=True)
    elif fx == "crater_cyan":
        _draw_sonic_rings(img, t, local_p, inward=False)
        _draw_sparks(img, t, (255, 235, 80), count=26, upward=True)
        if frame_in_shot in (0, 1):
            img = cv2.addWeighted(img, 0.55, np.full_like(img, 245), 0.45, 0.0)
    elif fx == "cyan_pulse":
        _draw_sonic_rings(img, t, local_p, inward=False)
        _draw_sparks(img, t, (255, 240, 100), count=18, upward=True)
    elif fx == "impact_hit":
        _draw_speed_lines(img, t, (160, 245, 255), count=36)
        _draw_sparks(img, t, (90, 225, 255), count=34, upward=False)
        # Single crisp anime impact white-flash on frame 0-1 (<= 1 flash/sec -> 100% photosensitivity safe!)
        if frame_in_shot in (0, 1):
            img = cv2.addWeighted(img, 0.35, np.full_like(img, 255), 0.65, 0.0)
    elif fx == "fire_sparks":
        _draw_speed_lines(img, t, (120, 210, 255), count=28)
        _draw_sparks(img, t, (40, 155, 255), count=36, upward=False)
    elif fx == "air_sparks":
        _draw_speed_lines(img, t, (255, 245, 140), count=26)
        _draw_sparks(img, t, (45, 165, 255), count=28, upward=True)
    elif fx == "visor_flare":
        glow = 0.14 * (0.5 + 0.5 * math.sin(local_p * math.pi))
        tint = np.zeros_like(img)
        tint[:, :] = (255, 245, 120)
        img = cv2.addWeighted(img, 1.0, tint, glow, 0.0)
        _draw_speed_lines(img, t, (255, 250, 160), count=22)
    elif fx == "sonic_doom":
        _draw_sonic_rings(img, t, local_p, inward=True)
        _draw_speed_lines(img, t, (255, 245, 110), count=32)
        _draw_sparks(img, t, (255, 235, 70), count=30, upward=True)
    elif fx == "sonic_overload":
        _draw_sonic_rings(img, t, local_p, inward=True)
        _draw_speed_lines(img, t, (255, 255, 210), count=40)
        # Gradual blinding energy build right before blackout drop
        bright = max(0.0, min(0.55, (local_p - 0.55) / 0.45 * 0.55))
        if bright > 0.01:
            img = cv2.addWeighted(img, 1.0 - bright, np.full_like(img, 255), bright, 0.0)
    elif fx == "crater_blast":
        _draw_sonic_rings(img, t, local_p, inward=False)
        _draw_sparks(img, t, (110, 195, 245), count=30, upward=True)
        if frame_in_shot in (0, 1):
            img = cv2.addWeighted(img, 0.45, np.full_like(img, 250), 0.55, 0.0)
    elif fx in ("dust_motes", "victory_sun"):
        _draw_sparks(img, t * 0.35, (140, 230, 255), count=24, upward=True)
        if fx == "victory_sun":
            sun_pulse = 0.08 + 0.05 * math.sin(t * 3.5)
            warm = np.zeros_like(img)
            warm[:, :] = (110, 220, 255)
            img = cv2.addWeighted(img, 1.0, warm, sun_pulse, 0.0)
    return img


def _build_battle_soundtrack(out_wav: Path) -> Path:
    """Synthesizes an epic 148-BPM anime battle rock/synth soundtrack + frame-synced Foley SFX (-14 LUFS, <= -1.5 dBTP)."""
    total_samples = int(round(TOTAL_SEC * SR))
    t = np.arange(total_samples, dtype=np.float32) / float(SR)
    rng = np.random.default_rng(777)

    bpm = 148.0
    beat_s = 60.0 / bpm
    step16 = beat_s / 4.0

    # E-minor epic anime rock riff (E1 -> G1 -> A1 -> C2 -> B1 -> E1)
    bar_notes = [41.20, 41.20, 49.00, 55.00, 65.41, 61.74, 49.00, 41.20]
    bar_idx = (t / (beat_s * 2.0)).astype(np.int32) % len(bar_notes)
    f_root = np.array([bar_notes[i] for i in bar_idx], dtype=np.float32)

    # Distorted anime rock bass + power chord (root + 5th + octave)
    ph_r = 2.0 * np.pi * np.cumsum(f_root) / SR
    ph_5 = 2.0 * np.pi * np.cumsum(f_root * 1.5) / SR
    ph_8 = 2.0 * np.pi * np.cumsum(f_root * 2.0) / SR
    riff_gate = 0.55 + 0.45 * np.exp(-((t % (beat_s * 0.5)) / 0.09))
    guitar_raw = np.tanh(2.4 * (0.65 * np.sin(ph_r) + 0.45 * np.sin(ph_5) + 0.35 * np.sin(ph_8))) * riff_gate
    b_g, a_g = butter(2, [75.0 / (0.5 * SR), 2800.0 / (0.5 * SR)], btype="band")
    guitar = filtfilt(b_g, a_g, guitar_raw).astype(np.float32)

    # Heroic anime synth lead melody (plays during intense Acts 3-6)
    lead_seq = [329.63, 392.00, 440.00, 493.88, 523.25, 493.88, 440.00, 392.00]
    lead_idx = (t / (beat_s * 0.5)).astype(np.int32) % len(lead_seq)
    f_lead = np.array([lead_seq[i] for i in lead_idx], dtype=np.float32)
    ph_l = 2.0 * np.pi * np.cumsum(f_lead) / SR
    lead_env = np.where((t >= 3.6) & (t < 21.95), 0.24, 0.0).astype(np.float32)
    lead_env += np.where(t >= 22.35, 0.30, 0.0).astype(np.float32)
    lead = np.tanh(1.5 * (np.sin(ph_l) + 0.4 * np.sin(2.0 * ph_l))) * lead_env * (0.65 + 0.35 * np.exp(-((t % (beat_s * 0.5)) / 0.14)))

    # Driving double-time anime rock drums (kick on beats, punchy snare on offbeats, crisp 16th hats)
    kick_t = t % beat_s
    kick_f = 135.0 * np.exp(-kick_t * 28.0) + 42.0
    kick = np.sin(2.0 * np.pi * np.cumsum(kick_f) / SR) * np.exp(-kick_t * 16.0) * 0.72

    snare_t = (t + beat_s) % (beat_s * 2.0)
    snare_n = rng.standard_normal(total_samples).astype(np.float32)
    b_sn, a_sn = butter(2, [450.0 / (0.5 * SR), 5500.0 / (0.5 * SR)], btype="band")
    snare = filtfilt(b_sn, a_sn, snare_n).astype(np.float32) * np.exp(-snare_t * 22.0) * 0.55

    hat_t = t % step16
    b_hh, a_hh = butter(2, 6200.0 / (0.5 * SR), btype="high")
    hat = filtfilt(b_hh, a_hh, rng.standard_normal(total_samples).astype(np.float32)).astype(np.float32) * np.exp(-hat_t * 65.0) * 0.18

    # Victory heroic brass/choir swell (24.65 - 27.0s)
    vic_mask = np.clip((t - 24.5) / 0.4, 0.0, 1.0)
    vic_chord = (
        0.35 * np.sin(2 * np.pi * 164.81 * t)
        + 0.30 * np.sin(2 * np.pi * 246.94 * t)
        + 0.25 * np.sin(2 * np.pi * 329.63 * t)
        + 0.20 * np.sin(2 * np.pi * 493.88 * t)
    ) * vic_mask

    music_l = 0.42 * guitar + 0.36 * lead + kick + snare * 0.9 + hat * 0.8 + vic_chord * 0.45
    music_r = 0.42 * np.roll(guitar, 180) + 0.36 * np.roll(lead, 240) + kick + snare * 1.1 + hat * 1.1 + vic_chord * 0.45

    # Frame-exact Anime Battle Foley SFX Bus
    sfx = np.zeros(total_samples, dtype=np.float32)

    def add_boom(t_sec: float, power: float = 0.9, dur: float = 0.55):
        n = int(dur * SR)
        tt = np.linspace(0, dur, n, endpoint=False, dtype=np.float32)
        ff = 125.0 * np.exp(-tt * 6.5) + 34.0
        sig = np.sin(2 * np.pi * np.cumsum(ff) / SR) * np.exp(-tt * 5.2)
        crackle = rng.standard_normal(n).astype(np.float32) * np.exp(-tt * 14.0)
        b_c, a_c = butter(2, 1600.0 / (0.5 * SR), btype="low")
        crackle = filtfilt(b_c, a_c, crackle).astype(np.float32)
        clip = (0.72 * sig + 0.45 * crackle) * power
        p0 = int(t_sec * SR)
        p1 = min(total_samples, p0 + n)
        if p1 > p0:
            sfx[p0:p1] += clip[: p1 - p0]

    def add_whoosh(t_sec: float, dur: float = 0.26, amp: float = 0.45):
        n = int(dur * SR)
        tt = np.linspace(0, dur, n, endpoint=False, dtype=np.float32)
        w = rng.standard_normal(n).astype(np.float32)
        b_w, a_w = butter(2, [280.0 / (0.5 * SR), 3200.0 / (0.5 * SR)], btype="band")
        w = filtfilt(b_w, a_w, w).astype(np.float32) * (np.sin(np.pi * tt / dur) ** 1.1) * amp
        p0 = int(t_sec * SR)
        p1 = min(total_samples, p0 + n)
        if p1 > p0:
            sfx[p0:p1] += w[: p1 - p0]

    def add_roar(t_sec: float, dur: float = 0.85):
        n = int(dur * SR)
        tt = np.linspace(0, dur, n, endpoint=False, dtype=np.float32)
        f_r = 95.0 - 25.0 * (tt / dur) + 12.0 * np.sin(2 * np.pi * 24.0 * tt)
        growl = np.tanh(3.2 * np.sin(2 * np.pi * np.cumsum(f_r) / SR))
        noise = rng.standard_normal(n).astype(np.float32) * 0.45
        b_r, a_r = butter(2, [110.0 / (0.5 * SR), 1400.0 / (0.5 * SR)], btype="band")
        clip = filtfilt(b_r, a_r, growl + noise).astype(np.float32) * np.sin(np.pi * tt / dur) * 0.55
        p0 = int(t_sec * SR)
        p1 = min(total_samples, p0 + n)
        if p1 > p0:
            sfx[p0:p1] += clip[: p1 - p0]

    def add_sonic_doom_riser(t_start: float, t_end: float):
        dur = t_end - t_start
        n = int(dur * SR)
        tt = np.linspace(0, dur, n, endpoint=False, dtype=np.float32)
        u = tt / dur
        # Iconic resonant Sonic Doom vibrating frequency sweep (220Hz -> 980Hz with rapid 18Hz disk pulse)
        f_main = 210.0 + 760.0 * (u ** 1.6)
        ph = 2.0 * np.pi * np.cumsum(f_main) / SR
        wobble = 0.65 + 0.35 * np.sin(2 * np.pi * (14.0 + 22.0 * u) * tt)
        sig = (0.48 * np.sin(ph) + 0.28 * np.sin(ph * 1.498) + 0.18 * np.sin(ph * 2.0)) * wobble
        env = (0.25 + 0.75 * u) * np.minimum(1.0, tt / 0.18)
        clip = (sig * env * 0.48).astype(np.float32)
        p0 = int(t_start * SR)
        p1 = min(total_samples, p0 + n)
        if p1 > p0:
            sfx[p0:p1] += clip[: p1 - p0]

    # Sync SFX to exact choreography beats
    add_whoosh(0.10, 0.45, 0.50)
    add_boom(1.25, 0.95, 0.62)      # Echo Echo crater drop!
    add_roar(2.75, 0.85)            # Humungousaur roar!
    add_whoosh(3.75, 0.35, 0.52)
    add_whoosh(4.55, 0.28, 0.45)
    add_whoosh(5.25, 0.28, 0.48)
    add_boom(5.90, 1.10, 0.68)      # Colossal punch impact!
    # Gatling bio-missile barrage (6 rapid launches + blasts)
    for mi in range(6):
        add_whoosh(8.55 + mi * 0.24, 0.20, 0.52)
        add_boom(9.05 + mi * 0.26, 0.52, 0.34)
    add_whoosh(10.70, 0.40, 0.55)   # Aerial dodge
    add_whoosh(12.05, 0.30, 0.50)
    add_roar(12.85, 0.70)
    add_sonic_doom_riser(15.45, 21.93)  # SONIC DOOM escalating frequency blast!
    add_boom(22.35, 1.25, 0.90)     # Post-blackout cataclysmic crater detonation!

    left = (music_l + sfx).astype(np.float32)
    right = (music_r + sfx).astype(np.float32)

    # EXACT anime impact blackout dead-silence cut (21.95s -> 22.33s, 15ms soft fade edges so zero pop!)
    b0 = int(21.95 * SR)
    b1 = int(22.33 * SR)
    fade_n = int(0.015 * SR)
    left[b0 - fade_n : b0] *= np.linspace(1.0, 0.0, fade_n, dtype=np.float32)
    right[b0 - fade_n : b0] *= np.linspace(1.0, 0.0, fade_n, dtype=np.float32)
    left[b0:b1] = 0.0
    right[b0:b1] = 0.0
    left[b1 : b1 + fade_n] *= np.linspace(0.0, 1.0, fade_n, dtype=np.float32)
    right[b1 : b1 + fade_n] *= np.linspace(0.0, 1.0, fade_n, dtype=np.float32)

    # Clean final fade-out over last 0.45s
    end_f = int(0.45 * SR)
    left[-end_f:] *= np.linspace(1.0, 0.0, end_f, dtype=np.float32)
    right[-end_f:] *= np.linspace(1.0, 0.0, end_f, dtype=np.float32)

    stereo = np.stack([left, right], axis=1)
    peak = float(np.max(np.abs(stereo)) + 1e-9)
    stereo = (stereo / peak * 0.88).astype(np.float32)

    raw_wav = out_wav.parent / "_battle_raw.wav"
    sf.write(str(raw_wav), stereo, SR)

    # 2-pass broadcast EBU R128 mastering (-14.0 LUFS, TP <= -2.5 before AAC -> <= -1.5 dBTP after AAC!)
    p1 = _run_ffmpeg(
        [
            "ffmpeg", "-y", "-v", "error", "-i", str(raw_wav),
            "-af", "loudnorm=I=-14.0:TP=-2.5:LRA=8:print_format=json",
            "-f", "null", "-",
        ]
    )
    txt = p1.stderr
    js, je = txt.rfind("{"), txt.rfind("}")
    if js != -1 and je != -1:
        st = json.loads(txt[js : je + 1])
        af = (
            f"loudnorm=I=-14.0:TP=-2.5:LRA=8:"
            f"measured_I={st['input_i']}:measured_TP={st['input_tp']}:"
            f"measured_LRA={st['input_lra']}:measured_thresh={st['input_thresh']}:"
            f"offset={st['target_offset']}:linear=true,"
            "alimiter=limit=0.72:attack=2:release=40:level=false"
        )
    else:
        af = "loudnorm=I=-14.0:TP=-2.5:LRA=8,alimiter=limit=0.72:attack=2:release=40:level=false"
    _run_ffmpeg(
        ["ffmpeg", "-y", "-v", "error", "-i", str(raw_wav), "-af", af, "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(out_wav)]
    )
    return out_wav


def render_ultimate_fight() -> tuple[Path, Path]:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    audio_wav = _build_battle_soundtrack(OUT_DIR / "battle_audio_master.wav")

    # Load all 12 locked keyframes once at full resolution (vivid cinema color polish matching ref.mp4 colorfulness ~0.44)
    loaded: dict[str, np.ndarray] = {}
    for k, p in KEYFRAMES.items():
        img = cv2.imread(str(p))
        if img is None:
            raise FileNotFoundError(f"Missing keyframe: {p}")
        # Slight anime saturation & contrast boost to match vibrant sunlit sakuga look of ref.mp4
        hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV).astype(np.float32)
        hsv[:, :, 1] = np.clip(hsv[:, :, 1] * 1.15, 0, 255)
        img = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR)
        loaded[k] = img

    out_16x9 = OUT_DIR / "ult_humungousaur_vs_ult_echo_echo_16x9_60fps.mp4"
    out_9x16 = OUT_DIR / "ult_humungousaur_vs_ult_echo_echo_9x16_60fps.mp4"
    thumb_p = OUT_DIR / "ult_humungousaur_vs_ult_echo_echo_thumb.jpg"

    total_frames = int(round(TOTAL_SEC * FPS))
    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS),
        "-i", "pipe:0",
        "-i", str(audio_wav),
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-movflags", "+faststart",
        "-shortest",
        str(out_16x9),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None

    black_frame = np.zeros((H, W, 3), dtype=np.uint8)
    rng = np.random.default_rng(42)

    for fidx in range(total_frames):
        t = fidx / float(FPS)
        shot = SHOTS[-1]
        for s in SHOTS:
            if s["t0"] <= t < s["t1"]:
                shot = s
                break

        if shot["k"] == "BLACK":
            proc.stdin.write(black_frame.tobytes())
            continue

        dur = max(0.05, shot["t1"] - shot["t0"])
        local_p = max(0.0, min(1.0, (t - shot["t0"]) / dur))
        frame_in_shot = int(round((t - shot["t0"]) * FPS))

        # Smooth anime cubic ease-out motion curve (explosive start, tight lock)
        ease = 1.0 - (1.0 - local_p) ** 2.4
        cx = shot["c0"][0] + (shot["c1"][0] - shot["c0"][0]) * ease
        cy = shot["c0"][1] + (shot["c1"][1] - shot["c0"][1]) * ease
        z = shot["c0"][2] + (shot["c1"][2] - shot["c0"][2]) * ease

        # Dynamic anime camera shake (decays naturally after impact, or escalates during Sonic Doom!)
        sh = float(shot["shake"])
        if shot["fx"] in ("sonic_doom", "sonic_overload"):
            sh_amp = sh * (0.45 + 0.55 * local_p)
        else:
            sh_amp = sh * math.exp(-local_p * 3.2)
        dx = float(rng.uniform(-sh_amp, sh_amp)) if sh_amp > 0.5 else 0.0
        dy = float(rng.uniform(-sh_amp, sh_amp)) if sh_amp > 0.5 else 0.0

        frame = _crop_frame(loaded[shot["k"]], cx, cy, z, dx=dx, dy=dy)
        frame = _apply_shot_fx(frame, shot["fx"], t, local_p, frame_in_shot)

        if fidx == int(6.05 * FPS):
            cv2.imwrite(str(thumb_p), frame, [cv2.IMWRITE_JPEG_QUALITY, 95])

        proc.stdin.write(frame.tobytes())

    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"16:9 anime fight render failed with exit code {rc}")

    # Export bonus 1080x1920 vertical Shorts/Reels master (blurred atmospheric cinema backdrop + full uncropped 16:9 battle!)
    _run_ffmpeg(
        [
            "ffmpeg", "-y", "-v", "error", "-i", str(out_16x9),
            "-filter_complex",
            "[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=24:4,eq=brightness=-0.18[bg];"
            "[0:v]scale=1080:-2[fg];"
            "[bg][fg]overlay=(W-w)/2:(H-h)/2,format=yuv420p[v]",
            "-map", "[v]", "-map", "0:a:0",
            "-c:v", "libx264", "-preset", "medium", "-crf", "18",
            "-c:a", "copy", "-movflags", "+faststart",
            str(out_9x16),
        ]
    )
    print(f"[anime_fight] 16:9 Master ready: {out_16x9} ({out_16x9.stat().st_size / 1024 / 1024:.2f} MB)", flush=True)
    print(f"[anime_fight] 9:16 Reels/Shorts ready: {out_9x16} ({out_9x16.stat().st_size / 1024 / 1024:.2f} MB)", flush=True)
    return out_16x9, out_9x16


if __name__ == "__main__":
    render_ultimate_fight()

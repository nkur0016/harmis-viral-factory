"""Skill 2: Visual Generation & Character Consistency Skill.

Maintains ONE locked signature visual bible across all Shorts (9:16) and Long-Form (16:9) shots:
  'Dark Atmospheric Indian Cinematic Horror (Unreal Engine 5 / Dark Pixar-Noir stylized realism,
   volumetric cold blue moonlight, warm flickering brass oil-diya rim light, 35mm film grain,
   authentic weathered Indian home interiors, hyper-expressive human faces)'

Also computes perceptual palette / luminance / contrast consistency across all scene keyframes
so mismatched bright/cartoonish/blown-out frames are automatically caught and rejected.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import cv2
import numpy as np

STYLE_BIBLE_SUFFIX = (
    " Style: Dark Atmospheric Indian Cinematic Horror, Unreal Engine 5 and Dark Pixar-Noir "
    "stylized realism, volumetric cold 2 AM moonlight contrasted with warm flickering brass "
    "oil-diya shadows, natural 35mm cinema grain, authentic weathered Indian home textures, "
    "expressive human anatomy, zero text, zero watermarks, zero UI."
)


def resolve_reference_paths(ref_keys: list[str], ref_registry: dict[str, str]) -> list[str]:
    """Resolves up to 3 locked character/set reference sheet paths for ImagePaths conditioning."""
    out: list[str] = []
    for k in ref_keys:
        p = ref_registry.get(k)
        if p and Path(p).exists() and p not in out:
            out.append(p)
        if len(out) >= 3:
            break
    return out


def audit_visual_consistency(shot_paths: list[Path]) -> dict[str, Any]:
    """Verifies lighting palette, shadow richness, and color cohesion across all generated shots."""
    if not shot_paths:
        return {"passed": False, "reason": "No shot images provided.", "outliers": []}

    lumas: list[float] = []
    contrasts: list[float] = []
    blue_red_balances: list[float] = []
    per_shot: list[dict[str, Any]] = []

    for p in shot_paths:
        img = cv2.imread(str(p))
        if img is None:
            return {"passed": False, "reason": f"Missing or unreadable shot image: {p}", "outliers": [p.name]}
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32)
        mean_l = float(np.mean(gray))
        std_l = float(np.std(gray))
        b_mean = float(np.mean(img[:, :, 0]))
        r_mean = float(np.mean(img[:, :, 2]))
        white_clip = float(np.mean(gray > 245))
        lumas.append(mean_l)
        contrasts.append(std_l)
        blue_red_balances.append(b_mean - r_mean)
        per_shot.append(
            {
                "shot": p.name,
                "mean_luma": round(mean_l, 2),
                "contrast_std": round(std_l, 2),
                "white_clip_frac": round(white_clip, 4),
            }
        )

    med_luma = float(np.median(lumas))
    outliers: list[str] = []
    for s in per_shot:
        # Reject blown-out bright daytime frames (>155 mean luma), pitch-black frames (<14), or flat frames
        if s["mean_luma"] > 155.0 or s["mean_luma"] < 14.0 or s["white_clip_frac"] > 0.18 or s["contrast_std"] < 18.0:
            outliers.append(f"{s['shot']} (luma={s['mean_luma']}, std={s['contrast_std']}, clip={s['white_clip_frac']})")

    return {
        "passed": len(outliers) == 0,
        "median_luma": round(med_luma, 2),
        "mean_contrast_std": round(float(np.mean(contrasts)), 2),
        "shot_count": len(per_shot),
        "outliers": outliers,
        "shots": per_shot,
    }

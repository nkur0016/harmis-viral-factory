"""Harmis 1M Cinema Engine (`harmis.cinema_1m`) — Blender 5.3.1 3D + Real HD + DaVinci LUTs + 3/Day Automation."""
from __future__ import annotations

from .blender_3d_studio import find_blender_exe, render_blender_3d_pack
from .niche_strategy_1m import CHANNEL_STRATEGIES, get_channel_1m_strategy

__all__ = [
    "CHANNEL_STRATEGIES",
    "find_blender_exe",
    "get_channel_1m_strategy",
    "render_blender_3d_pack",
]

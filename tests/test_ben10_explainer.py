"""Unit tests for the Copyright-Safe Ben 10 Explainer Pipeline."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from harmis.ben10_explainer.factory import load_episodes, select_next_episode, validate_episode_policy
from harmis.ben10_explainer.publisher import status_report
from harmis.ben10_explainer.sound_engine import SR, _sidechain_duck, _synth_scifi_bgm, _synth_sfx, _trim_silence
from harmis.ben10_explainer.visual_engine import (
    H,
    W,
    _draw_alien_silhouette,
    _draw_breach_shatter,
    _draw_dna_helix,
    _draw_omnitrix_core,
    _draw_power_comparison,
    _draw_solar_burst,
    _make_radial_glow_base,
    generate_channel_branding,
)


def test_all_queued_episodes_pass_policy_and_structure():
    episodes = load_episodes()
    assert len(episodes) >= 5
    seen_ids = set()
    for ep in episodes:
        assert ep["id"] not in seen_ids
        seen_ids.add(ep["id"])
        validate_episode_policy(ep)
        assert ep.get("cta_keyword")
        assert ep.get("ig_caption")
        assert ep.get("pinned_comment")
        assert ep.get("dm_reply")


def test_policy_rejects_missing_sources_and_banned_hooks():
    bad_no_src = {"id": "bad1", "sources": [], "beats": [{"voice": "Test hook"}] * 8}
    with pytest.raises(ValueError, match="missing canon citations"):
        validate_episode_policy(bad_no_src)

    bad_hook = {
        "id": "bad2",
        "sources": ["Ben 10 Classic S1E1"],
        "beats": [{"voice": "Hey guys aaj hum Ben 10 dekhenge"}] * 8,
    }
    with pytest.raises(ValueError, match="hook opener"):
        validate_episode_policy(bad_hook)

    bad_ai = {
        "id": "bad3",
        "title": "Ben 10 AI Secret",
        "sources": ["Ben 10 Classic S1E1"],
        "beats": [{"voice": "Omnitrix ka secret test", "hud_label": "AI MODE"}] * 8,
    }
    with pytest.raises(ValueError, match="disallowed 'AI'"):
        validate_episode_policy(bad_ai)


def test_sound_primitives_no_nan_and_sidechain_ducks():
    for kind in ("omnitrix_charge", "impact_boom", "glitch_hit", "dna_scan", "alarm", "whoosh", "solar_flare"):
        s = _synth_sfx(kind, sr=SR)
        assert s.ndim == 1 and len(s) > 1000
        assert np.all(np.isfinite(s))
        assert float(np.max(np.abs(s))) <= 1.0

    bgm = _synth_scifi_bgm(SR * 2, sr=SR)
    assert bgm.shape == (SR * 2, 2)
    loud_voice = np.ones(SR * 2, dtype=np.float32) * 0.25
    ducked = _sidechain_duck(bgm, loud_voice, sr=SR, duck_db=-10.0)
    assert float(np.sqrt(np.mean(ducked**2))) < float(np.sqrt(np.mean(bgm**2))) * 0.6


def test_silence_trimmer_compresses_long_gaps():
    tone = (np.sin(2 * np.pi * 440.0 * np.arange(SR // 2) / SR) * 0.25).astype(np.float32)
    long_gap = np.zeros(int(0.6 * SR), dtype=np.float32)
    sig = np.concatenate([tone, long_gap, tone])
    trimmed, _ = _trim_silence(sig, [], sr=SR)
    assert len(trimmed) < len(sig) - int(0.35 * SR)


def test_visual_worlds_render_non_black_frames(tmp_path: Path):
    base = _make_radial_glow_base((20, 255, 57), (92, 59, 255))
    assert base.shape == (H, W, 3)
    assert float(base.mean()) > 25.0

    for fn in (
        lambda im: _draw_omnitrix_core(im, 1.0, 0.5, (20, 255, 57), (92, 59, 255)),
        lambda im: _draw_dna_helix(im, 1.0, 0.5, (20, 255, 57), (92, 59, 255)),
        lambda im: _draw_alien_silhouette(im, 1.0, 0.5, (20, 255, 57), (92, 59, 255)),
        lambda im: _draw_power_comparison(im, 1.0, 0.5, [["A", 60], ["B", 99]], (20, 255, 57), (92, 59, 255)),
        lambda im: _draw_breach_shatter(im, 1.0, 0.5, (20, 255, 57), (92, 59, 255)),
        lambda im: _draw_solar_burst(im, 1.0, 0.5, (102, 209, 255), (28, 159, 255)),
    ):
        im = base.copy()
        fn(im)
        assert float(im.mean()) > 30.0

    av, bn = generate_channel_branding(tmp_path)
    assert av.exists() and bn.exists()


def test_select_episode_and_publisher_status():
    ep = select_next_episode("ep01_ghostfreak_dna_breach")
    assert ep["id"] == "ep01_ghostfreak_dna_breach"
    st = status_report()
    assert st["channel_slug"] == "ben10_lore_hi"

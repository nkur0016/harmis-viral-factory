"""End-to-End Orchestrator for Indian Horror Cinema V2 (Shorts 9:16 + Long-Form 16:9).

Usage:
  PYTHONPATH=. python3 -m harmis.horror_v2.pipeline --shots-dir /path/to/shots --out /path/to/out_dir
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from .foley_mix_engine import build_horror_cinema_mix
from .kinetic_subtitle_skill import align_and_chunk_subtitles
from .motion_cinema_engine import render_horror_v2_video
from .qa_gate import run_pre_export_qa_gate
from .script_hook_engine import (
    build_dadi_ki_payal_longform_blueprint,
    build_dadi_ki_payal_v2_short,
    validate_horror_script,
)
from .voice_acting_engine import synthesize_multi_voice_dialogue


def build_v2_benchmark(shots_dir: Path, out_dir: Path) -> dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    episode = build_dadi_ki_payal_v2_short()
    longform = build_dadi_ki_payal_longform_blueprint()

    errs = validate_horror_script(episode)
    if errs:
        raise RuntimeError(f"Script validation failed: {errs}")

    # 1. Synthesize 4-cast expressive neural Hindi dialogue (auto-paced to 44-51.5s)
    audio_dir = out_dir / "audio"
    voice_track, stems = synthesize_multi_voice_dialogue(episode["beats"], audio_dir, pace_scale=1.08)

    # 2. Build 3-layer horror foley + -18dB sidechain score + 0.30s shock silence + -14 LUFS master
    master_wav = build_horror_cinema_mix(voice_track, stems, audio_dir)

    # 3. Forced Whisper word alignment + Zero-Orphan Hindi Semantic Chunker + .ass export
    ass_path = out_dir / f"{episode['id']}.ass"
    phrases = align_and_chunk_subtitles(stems, out_ass_path=ass_path)

    # 4. Resolve locked scene keyframes + Hero Dual-Keyframe I2V pairs
    shot_map: dict[str, Path] = {}
    hero_end_map: dict[str, Path] = {}
    for b in episode["beats"]:
        sid = b["shot_id"]
        p_main = shots_dir / f"{sid}.jpg"
        if not p_main.exists():
            raise FileNotFoundError(f"Missing scene keyframe: {p_main}")
        shot_map[sid] = p_main
        p_end = shots_dir / f"{sid}_end.jpg"
        if p_end.exists():
            hero_end_map[sid] = p_end

    # 5. Render 30fps 1080x1920 cinema MP4 (MiDaS 3D Depth Parallax + Hero DIS Optical-Flow I2V)
    out_mp4 = out_dir / f"{episode['id']}.mp4"
    render_info = render_horror_v2_video(
        beats=episode["beats"],
        stems=stems,
        phrases=phrases,
        shot_image_map=shot_map,
        hero_end_image_map=hero_end_map,
        master_audio_wav=master_wav,
        out_mp4=out_mp4,
        width=1080,
        height=1920,
        fps=30,
        disclaimer=episode["disclaimer"],
    )

    # 6. Mandatory Step 3 Automated Pre-Export QA Gate
    planned_sil = [
        (st.start_sec - st.pre_twist_silence, st.start_sec)
        for st in stems
        if st.pre_twist_silence > 0
    ]
    qa_report = run_pre_export_qa_gate(
        mp4_path=out_mp4,
        phrases=phrases,
        shot_paths=list(shot_map.values()),
        planned_silence_windows=planned_sil,
        format_type="short",
    )

    manifest = {
        "episode_id": episode["id"],
        "packaging": episode["packaging"],
        "longform_universe_blueprint": longform,
        "render": render_info,
        "subtitles": [
            {
                "shot_id": ph.shot_id,
                "start": round(ph.start, 2),
                "end": round(ph.end, 2),
                "word_count": len(ph.words),
                "text": ph.text,
            }
            for ph in phrases
        ],
        "qa_gate": qa_report,
    }
    (out_dir / "v2_build_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    if not qa_report["passed"]:
        raise RuntimeError(f"PRE-EXPORT QA GATE FAILED: {qa_report['failures']}")
    return manifest


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots-dir", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    res = build_v2_benchmark(args.shots_dir, args.out)
    print("QA GATE PASSED:", json.dumps(res["qa_gate"]["metrics"], ensure_ascii=False))


if __name__ == "__main__":
    main()

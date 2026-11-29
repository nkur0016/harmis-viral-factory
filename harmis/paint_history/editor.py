"""V3 @MackExplains7 Fast-Cut 1080p Auto-Editor (2-3s Rhythm, Punch-In Pops & Scenic Drift).

- Tight reaction close-ups & comedy gags: crisp 4-frame 1.07 -> 1.00 punch-in pop settle!
- Environmental & stride shots: subtle smooth 1.00 -> 1.055 Ken Burns drift (zero jitter).
- Pure graphic diagrams (timelines, maps, chalkboards): instant razor-sharp hard cuts.
"""
import json
import subprocess
from pathlib import Path
from typing import Any

W, H, FPS = 1920, 1080, 30

SCENIC_DRIFT_TYPES = {
    "campfire_night", "smoke_inhale", "sunset_solitary", "bedroom_wakeup",
    "action_stride", "savannah_scene", "cave_scene", "predator_scene",
    "annotated_scene", "modern_office",
}
PUNCH_POP_TYPES = {
    "closeup_reaction", "comedy_gag_x", "white_prop_x",
    "skeptical_group", "impact_statement",
}


def _run(cmd: list[Any]):
    subprocess.run([str(c) for c in cmd], check=True)


def _render_scene_clip(
    frame_png: Path,
    dur_s: float,
    scene_type: str,
    idx: int,
    out_mp4: Path,
):
    dur_s = max(0.35, float(dur_s))
    frames = max(10, int(round(dur_s * FPS)))

    if scene_type in PUNCH_POP_TYPES:
        # Crisp 4-frame comic punch-in settle (1.07 -> 1.00) on reaction close-ups & red-X gags
        z_expr = "if(lt(on,4), 1.07 - 0.0175*on, 1.0)"
        x_expr = "iw/2-(iw/zoom/2)"
        y_expr = "ih/2-(ih/zoom/2)"
        vf = (
            f"scale=2240:1260:flags=lanczos,"
            f"zoompan=z='{z_expr}':x='{x_expr}':y='{y_expr}':d={frames}:s={W}x{H}:fps={FPS},"
            f"format=yuv420p"
        )
        _run([
            "ffmpeg", "-y", "-v", "error", "-i", frame_png, "-vf", vf,
            "-frames:v", str(frames), "-r", str(FPS),
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
            "-pix_fmt", "yuv420p", "-an", out_mp4,
        ])
    elif scene_type in SCENIC_DRIFT_TYPES:
        if idx % 2 == 0:
            z_expr = f"min(1.055, 1.0 + 0.055*on/{frames})"
        else:
            z_expr = f"max(1.0, 1.055 - 0.055*on/{frames})"
        x_expr = "iw/2-(iw/zoom/2)"
        y_expr = "ih/2-(ih/zoom/2)"
        vf = (
            f"scale=2560:1440:flags=lanczos,"
            f"zoompan=z='{z_expr}':x='{x_expr}':y='{y_expr}':d={frames}:s={W}x{H}:fps={FPS},"
            f"format=yuv420p"
        )
        _run([
            "ffmpeg", "-y", "-v", "error", "-i", frame_png, "-vf", vf,
            "-frames:v", str(frames), "-r", str(FPS),
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
            "-pix_fmt", "yuv420p", "-an", out_mp4,
        ])
    else:
        _run([
            "ffmpeg", "-y", "-v", "error",
            "-loop", "1", "-framerate", str(FPS), "-i", frame_png,
            "-t", f"{frames / FPS:.4f}",
            "-vf", f"scale={W}:{H}:flags=lanczos,format=yuv420p",
            "-frames:v", str(frames), "-r", str(FPS),
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
            "-pix_fmt", "yuv420p", "-an", out_mp4,
        ])


def assemble_video(
    script: dict[str, Any],
    audio_info: dict[str, Any],
    scene_paths: dict[str, Path],
    work_dir: Path,
    burn_captions: bool = False,
) -> Path:
    clips_dir = work_dir / "clips"
    clips_dir.mkdir(parents=True, exist_ok=True)

    timeline = audio_info["timeline"]
    clip_paths: list[Path] = []
    for idx, item in enumerate(timeline, 1):
        sid = item["id"]
        frame = scene_paths[sid]
        dur_s = max(0.35, item["end"] - item["start"])
        clip = clips_dir / f"{idx:03d}_{sid}.mp4"
        st = item.get("scene_type", "action_stride")
        _render_scene_clip(frame, dur_s, st, idx, clip)
        clip_paths.append(clip)

    concat_txt = clips_dir / "concat.txt"
    concat_txt.write_text("".join(f"file '{p.resolve().as_posix()}'\n" for p in clip_paths), encoding="utf-8")
    video_only = work_dir / "video_only.mp4"
    _run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", concat_txt, "-c", "copy", video_only])

    final_mp4 = work_dir / "video.mp4"
    mix_wav = Path(audio_info["mix_wav"])
    srt_path = Path(audio_info["srt_path"])

    if burn_captions and srt_path.exists():
        srt_esc = srt_path.resolve().as_posix().replace(":", r"\:")
        style = (
            "FontName=Arial,FontSize=20,Bold=1,PrimaryColour=&H00FFFFFF,"
            "OutlineColour=&H00000000,BackColour=&H66000000,BorderStyle=1,Outline=2.5,Shadow=1,"
            "Alignment=2,MarginV=36"
        )
        _run([
            "ffmpeg", "-y", "-v", "error", "-i", video_only, "-i", mix_wav,
            "-vf", f"subtitles='{srt_esc}':force_style='{style}'",
            "-map", "0:v", "-map", "1:a",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", final_mp4,
        ])
    else:
        _run([
            "ffmpeg", "-y", "-v", "error", "-i", video_only, "-i", mix_wav,
            "-map", "0:v", "-map", "1:a",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
            "-shortest", "-movflags", "+faststart", final_mp4,
        ])

    ch_lines = [f"{c['timestamp']} {c['title']}" for c in audio_info.get("chapters", [])]
    if ch_lines and not ch_lines[0].startswith("00:00"):
        ch_lines[0] = "00:00 " + audio_info["chapters"][0]["title"]

    lang = script.get("lang", "en")
    cta = (
        "Subscribe for more untold ancient human history explained in cartoon style!"
        if lang == "en" else
        "Aise hi mind-blowing ancient history explainers ke liye Subscribe karo!"
    )
    yt_desc = (
        f"{script.get('yt_description_hook', script['yt_title'])}\n\n"
        + ("Chapters:\n" + "\n".join(ch_lines) + "\n\n" if ch_lines else "")
        + f"{cta}\n\n"
        + " ".join(f"#{t.replace(' ', '')}" for t in script.get("yt_tags", [])[:6])
    )

    meta = {
        "format": "paint_history",
        "version": 3,
        "slug": script.get("slug"),
        "lang": lang,
        "yt_title": script["yt_title"],
        "yt_description": yt_desc,
        "yt_tags": script.get("yt_tags", []),
        "thumb_text": script.get("thumb_text"),
        "chapters": ch_lines,
        "duration_s": audio_info["duration_s"],
        "scene_count": len(timeline),
        "avg_cut_s": round(audio_info["duration_s"] / max(1, len(timeline)), 2),
        "voice": audio_info.get("voice"),
        "bgm": audio_info.get("bgm"),
        "sfx_count": audio_info.get("sfx_count"),
        "video_path": str(final_mp4),
        "thumbnail_path": str(work_dir / "thumbnail.jpg"),
        "srt_path": str(srt_path),
    }
    (work_dir / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    video_only.unlink(missing_ok=True)
    print(f"[paint_editor] DONE -> {final_mp4} ({audio_info['duration_s']}s, {len(timeline)} scenes, avg {meta['avg_cut_s']}s/cut)")
    return final_mp4

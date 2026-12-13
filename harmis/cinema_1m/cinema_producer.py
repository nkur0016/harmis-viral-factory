"""End-to-End 1M-View Cinema Producer (Blender 5.3.1 3D + Mixkit HD + DaVinci .cube LUT + Premiere/Resolve XML)."""
from __future__ import annotations

import datetime as dt
import json
import math
import os
import re
import shutil
import subprocess
import sys
import uuid
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from ..network.channels import bgm_path_for, get_channel, mark_topic_done, output_root_for, shorts_output_root_for, slugify
from ..voice_router import synthesize_human_voice
from .blender_3d_studio import render_blender_3d_pack
from .fcp7_xml_export import export_fcp7_timeline_xml
from .footage_fetcher import fetch_cinema_clips
from .niche_strategy_1m import get_channel_1m_strategy
from .thumbnail_1m import build_1m_thumbnail

AUDIO_DIR = Path(r"C:\GAMES\project harmis\studio\public\audio")
CHECK_SCRIPT = Path(
    r"C:\Users\kurve\.gemini\config\plugins\harmis-creator-os\skills\yt-retention-5niche\scripts\check_script.py"
)

SFX_FILES = {
    "impact": "impact_deep.mp3",
    "boom": "impact_epic.mp3",
    "whoosh": "whoosh_fast.mp3",
    "subdrop": "cinema_subdrop.wav",
    "tick": "pro_clock_tick.mp3",
    "riser": "cinema_riser.wav",
    "shutter": "pro_shutter.mp3",
    "ping": "cinema_ping.wav",
    "alarm": "pro_hit_exciting.mp3",
}

FONT_CANDIDATES = (
    r"C:\Windows\Fonts\segoeuib.ttf",
    r"C:\Windows\Fonts\arialbd.ttf",
    r"C:\Windows\Fonts\calibrib.ttf",
)


def _run(cmd: list[str]) -> subprocess.CompletedProcess[str]:
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"Command failed ({r.returncode}): {' '.join(map(str, cmd))}\n{r.stderr[-1800:]}")
    return r


def _ffprobe_duration(path: Path) -> float:
    out = _run([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(path),
    ]).stdout.strip()
    return float(out)


def _load_font(size: int) -> ImageFont.FreeTypeFont:
    for p in FONT_CANDIDATES:
        if Path(p).exists():
            return ImageFont.truetype(p, size=size)
    return ImageFont.load_default()


def _load_whisper_words(voice_wav: Path, beats: list[dict[str, Any]], ranges: list[tuple[float, float]]) -> list[dict[str, Any]]:
    """Extract word-level timings using faster-whisper with float32 numpy array (Windows-safe)."""
    try:
        from faster_whisper import WhisperModel

        raw = subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-i", str(voice_wav), "-ar", "16000", "-ac", "1", "-f", "f32le", "-"],
            capture_output=True,
            check=True,
        ).stdout
        audio_np = np.frombuffer(raw, dtype=np.float32)
        if audio_np.size > 1600:
            model = WhisperModel("tiny", device="cpu", compute_type="int8")
            segs, _ = model.transcribe(audio_np, word_timestamps=True, vad_filter=False)
            words: list[dict[str, Any]] = []
            for seg in segs:
                for w in (seg.words or []):
                    txt = str(w.word).strip()
                    if txt:
                        words.append({"text": txt, "start": float(w.start), "end": float(w.end)})
            if len(words) >= max(6, len(beats) * 2):
                return words
    except Exception as exc:
        print(f"[cinema_1m] faster-whisper fallback ({str(exc)[:90]})", flush=True)

    # Deterministic proportional fallback mapped directly inside each beat's real voice window
    out: list[dict[str, Any]] = []
    for b, (bs, be) in zip(beats, ranges):
        toks = [t for t in str(b["voice"]).split() if t]
        if not toks:
            continue
        span = max(0.3, be - bs)
        step = span / len(toks)
        for i, tok in enumerate(toks):
            out.append({"text": tok, "start": bs + i * step, "end": bs + (i + 1) * step})
    return out


def _group_caption_cards(words: list[dict[str, Any]], total_dur: float) -> list[dict[str, Any]]:
    cards: list[dict[str, Any]] = []
    i = 0
    while i < len(words):
        chunk = words[i:i + 3]
        if len(chunk) == 3 and sum(len(x["text"]) for x in chunk) > 17:
            chunk = words[i:i + 2]
        st = max(0.0, float(chunk[0]["start"]))
        en = min(total_dur - 0.03, float(chunk[-1]["end"]) + 0.04)
        if en > st + 0.08:
            cards.append({"start": st, "end": en, "words": [w["text"] for w in chunk]})
        i += len(chunk)
    return cards


def _fmt_ass_time(sec: float) -> str:
    sec = max(0.0, sec)
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = int(sec % 60)
    cs = int(round((sec - int(sec)) * 100))
    if cs >= 100:
        s += 1
        cs -= 100
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def _fmt_srt_time(sec: float) -> str:
    sec = max(0.0, sec)
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = int(sec % 60)
    ms = int(round((sec - int(sec)) * 1000))
    if ms >= 1000:
        s += 1
        ms -= 1000
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def _write_ass_captions(cards: list[dict[str, Any]], out_ass: Path, accent_rgb: tuple[int, int, int]) -> Path:
    """Write CapCut/Zack-D style 2-3 word spring-pop ASS captions safely inside mobile margins."""
    r, g, b = accent_rgb
    ass_accent = f"&H00{b:02X}{g:02X}{r:02X}&"
    header = (
        "[Script Info]\n"
        "ScriptType: v4.00+\n"
        "PlayResX: 1080\n"
        "PlayResY: 1920\n"
        "WrapStyle: 2\n"
        "ScaledBorderAndShadow: yes\n\n"
        "[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
        "Alignment, MarginL, MarginR, MarginV, Encoding\n"
        "Style: PopCap,Segoe UI Bold,74,&H00FFFFFF&,&H00FFFFFF&,&H00080A10&,&HA0000000&,"
        "-1,0,0,0,100,100,0,0,1,6,3,2,95,95,340,1\n\n"
        "[Events]\n"
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
    )
    lines: list[str] = [header]
    for c in cards:
        ws = c["words"]
        hi_idx = max(range(len(ws)), key=lambda idx: len(re.sub(r"\W+", "", ws[idx])))
        parts = []
        for idx, tok in enumerate(ws):
            clean = tok.replace("{", "").replace("}", "").replace("\n", " ")
            if idx == hi_idx:
                parts.append(f"{{\\c{ass_accent}}}{clean}{{\\c&H00FFFFFF&}}")
            else:
                parts.append(clean)
        body = "{\\fscx86\\fscy86\\t(0,75,\\fscx106\\fscy106)\\t(75,145,\\fscx100\\fscy100)}" + " ".join(parts)
        lines.append(f"Dialogue: 0,{_fmt_ass_time(c['start'])},{_fmt_ass_time(c['end'])},PopCap,,0,0,0,,{body}\n")
    out_ass.write_text("".join(lines), encoding="utf-8")
    return out_ass


def _write_srt(beats: list[dict[str, Any]], ranges: list[tuple[float, float]], out_srt: Path) -> Path:
    blocks: list[str] = []
    for idx, (b, (st, en)) in enumerate(zip(beats, ranges), 1):
        blocks.append(f"{idx}\n{_fmt_srt_time(st)} --> {_fmt_srt_time(en)}\n{b['voice'].strip()}\n")
    out_srt.write_text("\n".join(blocks), encoding="utf-8")
    return out_srt


def _master_cinema_audio(
    ch: dict[str, Any],
    beats: list[dict[str, Any]],
    audio_dir: Path,
    is_short: bool,
) -> tuple[Path, list[tuple[float, float]], float, list[dict[str, Any]]]:
    """Generate expressive narration, word timings, ducked cinema bed, SFX, and -14.2 LUFS M4A master."""
    audio_dir.mkdir(parents=True, exist_ok=True)
    final_mix = audio_dir / "final_mix.m4a"
    timing_cache = audio_dir / "_timing_cache.json"
    if final_mix.exists() and final_mix.stat().st_size > 20_000 and timing_cache.exists():
        tc = json.loads(timing_cache.read_text(encoding="utf-8"))
        cached_ranges = [(float(a), float(b)) for a, b in tc["ranges"]]
        if len(cached_ranges) == len(beats):
            print(f"[cinema_1m:{ch['alias']}] Reusing cached mastered audio & whisper timings ({tc['total_dur']:.2f}s)", flush=True)
            return final_mix, cached_ranges, float(tc["total_dur"]), list(tc["words"])

    lang = ch.get("language", "en")
    speed = 1.12 if is_short else 1.06
    voice_master, ranges, used_provider = synthesize_human_voice(
        beats, audio_dir, speed=speed, lang=lang, channel_alias=ch["alias"]
    )
    print(f"[cinema_1m:{ch['alias']}] Voice OK via {used_provider} ({len(beats)} beats)", flush=True)

    raw_dur = _ffprobe_duration(voice_master) + 0.05
    total_dur = max(2.0, math.floor(raw_dur * 30.0) / 30.0)
    words = _load_whisper_words(voice_master, beats, ranges)

    bgm_file = AUDIO_DIR / "cinema_tension_bed.wav"
    if not bgm_file.exists():
        bgm_file = bgm_path_for(ch["id"], is_short=is_short)

    inputs = ["-i", str(voice_master)]
    f_parts: list[str] = []
    mix_labels: list[str] = ["[0:a]"]
    in_idx = 1

    if bgm_file and bgm_file.exists():
        inputs += ["-stream_loop", "-1", "-i", str(bgm_file)]
        bgm_vol = "0.24" if is_short else "0.18"
        f_parts.append(
            f"[{in_idx}:a]atrim=0:{total_dur:.3f},asetpts=PTS-STARTPTS,"
            f"highpass=f=65,lowpass=f=6000,equalizer=f=2400:t=q:w=1.2:g=-4.5,"
            f"volume={bgm_vol},afade=t=in:d=0.25,afade=t=out:st={max(0.0, total_dur - 0.8):.3f}:d=0.75[bgraw]"
        )
        f_parts.append("[bgraw][0:a]sidechaincompress=threshold=0.024:ratio=4.5:attack=14:release=220[bgduck]")
        mix_labels.append("[bgduck]")
        in_idx += 1

    sfx_count = 0
    for idx_b, (b, (st, _)) in enumerate(zip(beats, ranges)):
        sfx_key = str(b.get("sfx") or ("impact" if idx_b == 0 else "whoosh")).lower()
        sfx_name = SFX_FILES.get(sfx_key, "whoosh_fast.mp3")
        sfx_p = AUDIO_DIR / sfx_name
        if not sfx_p.exists() or sfx_count >= 18:
            continue
        delay_ms = max(0, int(round(st * 1000)))
        vol = "0.30" if idx_b == 0 else "0.22"
        inputs += ["-i", str(sfx_p)]
        lbl = f"sx{sfx_count}"
        f_parts.append(f"[{in_idx}:a]volume={vol},adelay={delay_ms}|{delay_ms},atrim=0:{total_dur:.3f}[{lbl}]")
        mix_labels.append(f"[{lbl}]")
        in_idx += 1
        sfx_count += 1

    premix_wav = audio_dir / "_premix.wav"
    f_parts.append(
        f"{''.join(mix_labels)}amix=inputs={len(mix_labels)}:duration=first:normalize=0,"
        f"atrim=0:{max(0.5, total_dur - 0.02):.3f}[out]"
    )
    _run([
        "ffmpeg", "-y", "-v", "error", *inputs,
        "-filter_complex", ";".join(f_parts),
        "-map", "[out]", "-ar", "48000", "-ac", "2", "-c:a", "pcm_f32le", str(premix_wav),
    ])

    meas = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", str(premix_wav), "-af", "loudnorm=I=-14.2:TP=-2.2:LRA=5:print_format=json", "-f", "null", "-"],
        capture_output=True,
        text=True,
    )
    m_json = re.search(r"\{\s*\"input_i\"[\s\S]*?\}", meas.stderr)
    fade_st = max(0.0, total_dur - 0.05)
    if m_json:
        st_ln = json.loads(m_json.group(0))
        master_af = (
            f"loudnorm=I=-14.2:TP=-2.2:LRA=5:"
            f"measured_I={st_ln['input_i']}:measured_TP={st_ln['input_tp']}:"
            f"measured_LRA={st_ln['input_lra']}:measured_thresh={st_ln['input_thresh']}:"
            f"offset={st_ln['target_offset']}:linear=true,"
            f"aresample=192000,alimiter=limit=0.68:attack=5:release=120:level=disabled:latency=1,aresample=48000,"
            f"afade=t=out:st={fade_st:.3f}:d=0.03"
        )
    else:
        master_af = (
            f"loudnorm=I=-14.2:TP=-2.2:LRA=5,aresample=192000,"
            f"alimiter=limit=0.68:attack=5:release=120:level=disabled:latency=1,aresample=48000,"
            f"afade=t=out:st={fade_st:.3f}:d=0.03"
        )

    final_mix = audio_dir / "final_mix.m4a"
    _run([
        "ffmpeg", "-y", "-v", "error", "-i", str(premix_wav),
        "-af", master_af, "-c:a", "aac", "-b:a", "256k", "-ar", "48000", str(final_mix),
    ])
    premix_wav.unlink(missing_ok=True)
    timing_cache.write_text(
        json.dumps({"ranges": ranges, "total_dur": total_dur, "words": words}, ensure_ascii=False),
        encoding="utf-8",
    )
    return final_mix, ranges, total_dur, words


def _make_scrim_png(out_png: Path, width: int, height: int) -> Path:
    arr = bytearray(width * height * 4)
    y_start = int(height * 0.72)
    span = max(1, height - y_start)
    for y in range(y_start, height):
        t = (y - y_start) / float(span)
        a = int(min(145, 145 * (t ** 1.3)))
        row_off = y * width * 4
        for x in range(width):
            p = row_off + x * 4
            arr[p + 3] = a
    Image.frombytes("RGBA", (width, height), bytes(arr)).save(out_png)
    return out_png


def _make_hook_pill_png(out_png: Path, text: str, accent_rgb: tuple[int, int, int], width: int = 1080, height: int = 1920) -> Path:
    canvas = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)
    font = _load_font(42)
    label = text.strip().upper()[:28]
    tw = int(draw.textlength(label, font=font))
    pad_x = 34
    bx0 = max(60, (width - tw) // 2 - pad_x)
    bx1 = min(width - 60, bx0 + tw + pad_x * 2)
    by0, by1 = 148, 232
    draw.rounded_rectangle([bx0, by0, bx1, by1], radius=22, fill=(10, 14, 24, 220), outline=(*accent_rgb, 245), width=4)
    tx = (bx0 + bx1 - tw) // 2
    draw.text((tx, by0 + 18), label, font=font, fill=(255, 255, 255, 255))
    canvas.save(out_png)
    return out_png


def _make_chapter_banner_png(out_png: Path, title: str, accent_rgb: tuple[int, int, int]) -> Path:
    canvas = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)
    font = _load_font(44)
    txt = title.strip()[:48]
    tw = int(draw.textlength(txt, font=font))
    x0, y0 = 72, 870
    x1, y1 = min(1840, x0 + tw + 64), 958
    draw.rounded_rectangle([x0, y0, x1, y1], radius=16, fill=(10, 14, 24, 215), outline=(*accent_rgb, 240), width=3)
    draw.text((x0 + 32, y0 + 18), txt, font=font, fill=(255, 255, 255, 255))
    canvas.save(out_png)
    return out_png


def _grade_and_trim_segment(
    src_mp4: Path,
    out_mp4: Path,
    seg_dur: float,
    src_dur: float,
    width: int,
    height: int,
    lut_path: Path | None,
    zoom_in: bool,
    is_blender: bool,
    clip_idx: int,
) -> Path:
    """Render one smooth, color-graded 30fps cinema segment (zero jitter, DaVinci LUT applied)."""
    seg_d = max(0.35, seg_dur)
    if is_blender:
        vf_base = (
            f"fps=30,scale={width}:{height}:flags=lanczos,format=yuv420p"
        )
        ss = 0.0
    else:
        ss = max(0.15, min((src_dur - seg_d) * 0.35, src_dur - seg_d - 0.10)) if src_dur > seg_d + 0.30 else 0.0
        pad_w, pad_h = int(round(width * 1.08)), int(round(height * 1.08))
        if pad_w % 2:
            pad_w += 1
        if pad_h % 2:
            pad_h += 1
        sgn = 1.0 if zoom_in else -1.0
        dx = 46.0 * sgn
        dy = 34.0 * sgn
        x_expr = f"max(0,min(iw-{width},(iw-{width})*0.5+{dx:+.1f}*(t/{seg_d:.4f}-0.5)))"
        y_expr = f"max(0,min(ih-{height},(ih-{height})*0.5+{dy:+.1f}*(t/{seg_d:.4f}-0.5)))"
        vf_base = (
            f"scale={pad_w}:{pad_h}:force_original_aspect_ratio=increase,"
            f"crop={width}:{height}:'{x_expr}':'{y_expr}',"
            f"setsar=1,fps=30,unsharp=5:5:0.35:5:5:0.0,format=yuv420p"
        )

    lut_filter = ""
    if lut_path and lut_path.exists():
        lut_esc = str(lut_path).replace("\\", "/").replace(":", "\\:")
        lut_filter = f",lut3d='{lut_esc}',eq=brightness=0.02:contrast=1.04:saturation=1.08"
    else:
        lut_filter = ",eq=contrast=1.07:saturation=1.12"

    vf_full = f"{vf_base}{lut_filter},format=yuv420p"
    loop_args = ["-stream_loop", "-1"] if (is_blender and src_dur < seg_d) else []
    _run([
        "ffmpeg", "-y", "-v", "error",
        *loop_args,
        "-ss", f"{ss:.3f}", "-i", str(src_mp4),
        "-t", f"{seg_d:.4f}",
        "-an", "-vf", vf_full,
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "17",
        "-threads", "2", "-rc-lookahead", "4", "-refs", "2", "-bf", "2",
        "-pix_fmt", "yuv420p", "-color_range", "tv", "-colorspace", "bt709",
        str(out_mp4),
    ])
    return out_mp4


def _validate_short_and_dedup(slot: str, plan: dict[str, Any], strategy: dict[str, Any], is_short: bool) -> None:
    if is_short and CHECK_SCRIPT.exists():
        tmp = Path(r"C:\GAMES\project harmis\output") / f"_chk_1m_{slot}_{uuid.uuid4().hex[:6]}.json"
        tmp.parent.mkdir(parents=True, exist_ok=True)
        try:
            tmp.write_text(
                json.dumps({"lines": [b["voice"] for b in plan["beats"]], "sources": plan["sources"]}, indent=2),
                encoding="utf-8",
            )
            r = subprocess.run(
                [sys.executable, str(CHECK_SCRIPT), "--niche", strategy["niche_code"], "--format", "short", str(tmp)],
                capture_output=True,
                text=True,
            )
            print(f"[cinema_1m:{slot}] check_script ({strategy['niche_code']}) exit={r.returncode}\n{r.stdout.strip()}", flush=True)
            if r.returncode != 0 or "FAIL" in r.stdout or "WARN" in r.stdout:
                raise ValueError(f"Short script failed retention gate:\n{r.stdout}")
        finally:
            tmp.unlink(missing_ok=True)

    # Live YouTube duplicate guard (best-effort if token exists & valid)
    try:
        tools_dir = r"C:\GAMES\project harmis\tools"
        if tools_dir not in sys.path:
            sys.path.insert(0, tools_dir)
        import master_youtube_hub as hub
        from harmis.account_dedup_guard import find_duplicate_on_account

        yt = hub.get_yt_service_for_slot(slot)
        dup = find_duplicate_on_account(yt, plan["title"], is_short=is_short, allow_companion_pair=True)
        if dup is not None:
            raise ValueError(f"Duplicate title already on channel {slot}: {dup}")
        print(f"[cinema_1m:{slot}] Live YouTube dedup check OK (None) for {plan['title']!r}", flush=True)
    except ValueError:
        raise
    except Exception as exc:
        print(f"[cinema_1m:{slot}] Dedup pre-check note ({str(exc)[:90]})", flush=True)


def produce_1m_cinema(
    slot_or_id: str,
    plan: dict[str, Any],
    is_short: bool = True,
    slot_index: int = 0,
    validate_only: bool = False,
) -> Path:
    """Produce a complete 1M-view Blender-3D + Mixkit-HD + DaVinci-.cube-LUT Short or Long-Form."""
    strategy = get_channel_1m_strategy(slot_or_id)
    slot = strategy["slot"]
    ch = get_channel(slot)
    beats = [dict(b) for b in plan["beats"]]

    _validate_short_and_dedup(slot, plan, strategy, is_short=is_short)
    if validate_only:
        return Path(".")

    date_tag = dt.date.today().isoformat()
    pref = f"m1s{slot_index + 1}_" if is_short else f"m1l{slot_index + 1}_"
    slug = f"{pref}{slugify(plan['topic'], 34)}"
    root_dir = shorts_output_root_for(ch["id"]) if is_short else output_root_for(ch["id"])
    work_dir = root_dir / f"{date_tag}_{slug}"
    work_dir.mkdir(parents=True, exist_ok=True)

    W, H = (1080, 1920) if is_short else (1920, 1080)
    archetype = str(plan.get("archetype") or strategy["archetype"])
    lut_path = Path(plan["lut_path"]) if plan.get("lut_path") else Path(strategy["lut_path"])

    # 1. Master human audio + Whisper timestamps + cinema bed/SFX (-14.2 LUFS)
    final_mix, ranges, total_dur, words = _master_cinema_audio(ch, beats, work_dir / "audio", is_short=is_short)
    srt_path = _write_srt(beats, ranges, work_dir / "captions.srt")

    # 2. Single-batch Blender 5.3.1 3D Depth-Relief Pack (50 frames + reverse loop + hero still)
    b_pack = render_blender_3d_pack(
        work_dir,
        archetype=archetype,
        is_short=is_short,
        shot_dur_sec=4.0,
        hero_plate_path=plan.get("hero_plate_path"),
        plate_prompt=str(plan.get("plate_prompt") or plan["topic"]),
    )
    hero_still = Path(b_pack["hero_still"])

    # 3. 1M High-CTR Thumbnails (Shorts 9:16 cover + Long-Form 1280x720 thumbnail)
    thumb_words = str(plan.get("thumb_words") or plan.get("hook_badge") or "LOOK CLOSER")
    accent_rgb = tuple(strategy["accent_rgb"])
    thumb_16x9 = build_1m_thumbnail(hero_still, work_dir / "thumbnail.jpg", thumb_words, accent_rgb, 1280, 720)
    cover_9x16 = build_1m_thumbnail(hero_still, work_dir / "cover_9x16.jpg", thumb_words, accent_rgb, 1080, 1920)
    cover_jpg = work_dir / "cover.jpg"
    shutil.copy2(cover_9x16 if is_short else thumb_16x9, cover_jpg)

    # 4. Real HD Live-Action Mixkit Clips (+ Wikimedia/Gemini Ken-Burns fallback)
    queries = list(plan.get("mixkit_queries") or strategy["default_queries"])
    needed_clips = max(6, len(beats) - 2) if is_short else max(12, len(beats) * 2)
    hd_clips = fetch_cinema_clips(
        queries=queries,
        work_dir=work_dir,
        needed=needed_clips,
        width=W,
        height=H,
        fallback_topic=plan["topic"],
    )
    if not hd_clips:
        raise RuntimeError(f"No Mixkit/fallback live-action clips available for {plan['topic']}")

    # 5. Cut Choreography: Blender 3D Hero Hook -> Kinetic Mixkit Cuts -> Midpoint Blender Reveal -> Loop/Finale
    cuts: list[dict[str, Any]] = []
    seg_dir = work_dir / "_cinema_segs"
    if seg_dir.exists():
        shutil.rmtree(seg_dir)
    seg_dir.mkdir(parents=True)

    mid_idx = max(1, len(beats) // 2)
    last_idx = len(beats) - 1
    hd_ptr = 0
    for idx_b, (b, (bs, be)) in enumerate(zip(beats, ranges)):
        span = max(0.45, be - bs)
        # Split long beats cleanly so Shorts hold <= 2.2s and Long-Form holds <= 5.0s
        max_cut = 2.15 if is_short else 4.8
        n_sub = max(1, int(math.ceil(span / max_cut)))
        if idx_b in (0, mid_idx, last_idx) and span <= 3.6:
            n_sub = 1
        sub_dur = span / float(n_sub)

        for si in range(n_sub):
            cs = round(bs + si * sub_dur, 4)
            ce = round(bs + (si + 1) * sub_dur, 4)
            if idx_b == last_idx and si == n_sub - 1:
                ce = max(ce, total_dur + 0.15)
            if idx_b == 0 and si == 0:
                src_mp4 = Path(b_pack["shots"]["shot_0"])
                src_dur = float(b_pack["shot_dur_sec"])
                is_bl = True
            elif idx_b == mid_idx and si == 0:
                src_mp4 = Path(b_pack["shots"]["shot_1"])
                src_dur = float(b_pack["shot_dur_sec"])
                is_bl = True
            elif idx_b == last_idx and si == n_sub - 1:
                src_mp4 = Path(b_pack["shots"]["shot_2"])
                src_dur = float(b_pack["shot_dur_sec"])
                is_bl = True
            else:
                clip = hd_clips[hd_ptr % len(hd_clips)]
                hd_ptr += 1
                src_mp4 = Path(clip["local_path"])
                src_dur = float(clip["clip_dur"])
                is_bl = False

            seg_p = seg_dir / f"seg_{len(cuts):03d}.mp4"
            _grade_and_trim_segment(
                src_mp4=src_mp4,
                out_mp4=seg_p,
                seg_dur=max(0.35, ce - cs),
                src_dur=src_dur,
                width=W,
                height=H,
                lut_path=lut_path,
                zoom_in=(len(cuts) % 2 == 0),
                is_blender=is_bl,
                clip_idx=len(cuts),
            )
            cuts.append({
                "index": len(cuts),
                "beat_idx": idx_b,
                "start": cs,
                "end": ce,
                "dur": round(ce - cs, 4),
                "is_blender": is_bl,
                "clip_path": str(seg_p),
            })

    # Snap exact last segment end to total_dur video frame grid
    if cuts:
        cuts[-1]["end"] = total_dur
        cuts[-1]["dur"] = round(max(0.3, total_dur - cuts[-1]["start"]), 4)

    clist = seg_dir / "concat.txt"
    clist.write_text("".join(f"file '{Path(c['clip_path']).resolve().as_posix()}'\n" for c in cuts), encoding="utf-8")
    base_video = work_dir / "_base_cinema.mp4"
    _run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(clist), "-c", "copy", str(base_video)])

    # 6. Composite Final Video + Export Premiere/DaVinci FCP7 XML + Write Hub `meta.json`
    final_mp4 = work_dir / "video.mp4"
    ovr_dir = work_dir / "_overlays"
    ovr_dir.mkdir(parents=True, exist_ok=True)

    if is_short:
        scrim_png = _make_scrim_png(ovr_dir / "scrim.png", W, H)
        pill_png = _make_hook_pill_png(ovr_dir / "hook_pill.png", str(plan.get("hook_badge") or "LOOK CLOSER"), accent_rgb, W, H)
        cards = _group_caption_cards(words, total_dur)
        ass_path = _write_ass_captions(cards, work_dir / "captions.ass", accent_rgb)
        ass_esc = str(ass_path).replace("\\", "/").replace(":", "\\:")

        fc = (
            "[0:v][1:v]overlay=0:0:shortest=1[vsc];"
            "[vsc][2:v]overlay=0:0:enable='between(t,0,2.8)'[vpill];"
            f"[vpill]ass='{ass_esc}',format=yuv420p[vout]"
        )
        _run([
            "ffmpeg", "-y", "-v", "error",
            "-i", str(base_video),
            "-loop", "1", "-framerate", "30", "-t", f"{total_dur:.3f}", "-i", str(scrim_png),
            "-loop", "1", "-framerate", "30", "-t", "2.900", "-i", str(pill_png),
            "-i", str(final_mix),
            "-filter_complex", fc,
            "-map", "[vout]", "-map", "3:a",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
            "-threads", "2", "-rc-lookahead", "4", "-refs", "2", "-bf", "2",
            "-pix_fmt", "yuv420p", "-c:a", "copy", "-shortest", "-movflags", "+faststart",
            str(final_mp4),
        ])
    else:
        # Clean 16:9 Long-Form (zero burned captions; subtle chapter slates if provided + .srt sidecar)
        chap_inputs: list[str] = ["-i", str(base_video)]
        chap_chains: list[str] = []
        last_lbl = "[0:v]"
        ch_idx = 1
        for b, (bs, be) in zip(beats, ranges):
            ct = str(b.get("chapter_title") or "").strip()
            if not ct:
                continue
            b_png = _make_chapter_banner_png(ovr_dir / f"chap_{ch_idx:02d}.png", ct, accent_rgb)
            chap_inputs += ["-loop", "1", "-framerate", "30", "-t", f"{total_dur:.3f}", "-i", str(b_png)]
            nx_lbl = f"[vc{ch_idx}]"
            t1 = min(total_dur - 0.1, bs + 3.2)
            chap_chains.append(f"{last_lbl}[{ch_idx}:v]overlay=0:0:enable='between(t,{bs:.2f},{t1:.2f})'{nx_lbl}")
            last_lbl = nx_lbl
            ch_idx += 1

        if chap_chains:
            aud_in_idx = ch_idx
            chap_chains.append(f"{last_lbl}format=yuv420p[vout]")
            _run([
                "ffmpeg", "-y", "-v", "error",
                *chap_inputs,
                "-i", str(final_mix),
                "-filter_complex", ";".join(chap_chains),
                "-map", "[vout]", "-map", f"{aud_in_idx}:a",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                "-threads", "2", "-rc-lookahead", "4", "-refs", "2", "-bf", "2",
                "-pix_fmt", "yuv420p", "-c:a", "copy", "-shortest", "-movflags", "+faststart",
                str(final_mp4),
            ])
        else:
            _run([
                "ffmpeg", "-y", "-v", "error",
                "-i", str(base_video), "-i", str(final_mix),
                "-c:v", "copy", "-c:a", "copy", "-shortest", "-movflags", "+faststart",
                str(final_mp4),
            ])

    base_video.unlink(missing_ok=True)
    xml_path = export_fcp7_timeline_xml(
        out_xml=work_dir / "timeline_premiere_davinci.xml",
        seq_name=plan["title"],
        cuts=cuts,
        audio_path=final_mix,
        total_dur=total_dur,
        width=W,
        height=H,
        fps=30,
    )

    meta = {
        "channel_id": ch["id"],
        "alias": slot,
        "region": ch["region"],
        "channel_name": ch["name"],
        "is_short": is_short,
        "engine": "harmis_cinema_1m_blender531",
        "archetype": archetype,
        "lut": lut_path.name,
        "topic": plan["topic"],
        "title": plan["title"],
        "description": plan["description"],
        "tags": plan.get("tags") or ch.get("keywords", []),
        "category_id": ch.get("category_id", "27"),
        "pinned_comment": plan.get("pinned_comment", ""),
        "ig_caption": plan.get("ig_caption", ""),
        "ig_first_comment": plan.get("ig_first_comment", ""),
        "dm_keyword": ch.get("dm_keyword", ""),
        "sources": plan.get("sources", []),
        "duration_sec": round(_ffprobe_duration(final_mp4), 2),
        "video": str(final_mp4),
        "thumbnail": str(thumb_16x9),
        "cover": str(cover_jpg),
        "cover_9x16": str(cover_9x16),
        "srt": str(srt_path),
        "premiere_davinci_xml": str(xml_path),
        "created_at": dt.datetime.now(dt.timezone.utc).isoformat(),
    }
    (work_dir / "meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    mark_topic_done(ch["id"], plan["topic"])
    print(f"[cinema_1m:{slot}] PRODUCED 1M CINEMA ({'9:16' if is_short else '16:9'}) -> {work_dir}", flush=True)
    return work_dir

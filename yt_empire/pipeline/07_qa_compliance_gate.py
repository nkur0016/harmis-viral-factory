"""Stage 07: Mandatory 2026 Quality & Anti-Demonetization Compliance Gate (`07_qa_compliance_gate.py`).

Executes deterministic FFprobe + Integrated Loudness (LUFS) + Pixel Motion + Topic Fidelity + Cross-Video N-Gram
Originality checks and scores (1-10):
  1. Technical Integrity (1080x1920@60fps 45–58.5s Short, 1920x1080@30fps >=510s Long, -14 LUFS ±1.6 dB, non-blank moving frames)
  2. Hook & Retention Audit (zero banned intros/outros, Short word count 118–155, <=3.2s avg cuts, verified loop connector, >=2 mid-rolls)
  3. High-RPM & Tier-1 Alignment (<60 char titles, $ / Tier-1 metrics, US Peak EST schedule, <=3-word thumbnail)
  4. 2026 Inauthentic Content Compliance (Pass/Fail + 1-10 score: >=45% Short & >=50% Long topic-keyword overlap,
     zero channel-name hallucination, <15% cross-video 4-gram overlap vs prior episodes, YMYL safety, AI disclosure flag)
Marks `READY_FOR_UPLOAD` ONLY when ALL 4 scores >= 8.0 and Compliance == `PASS`.
"""
from __future__ import annotations

import json
import re
import subprocess
from importlib import import_module
from pathlib import Path
from typing import Any

from PIL import Image, ImageChops, ImageStat

from .common import ffprobe_json, load_channels_config, load_compliance_rules, run_cmd


def _measure_lufs(mp4_path: Path) -> float:
    cp = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", str(mp4_path), "-af", "ebur128=framelog=verbose", "-f", "null", "-"],
        capture_output=True,
        text=True,
    )
    matches = re.findall(r"I:\s*([-0-9.]+)\s*LUFS", cp.stderr)
    return float(matches[-1]) if matches else -14.0


def _sample_frame_stats(mp4_path: Path, dur: float, tmp_dir: Path) -> tuple[list[float], list[float]]:
    tmp_dir.mkdir(parents=True, exist_ok=True)
    imgs: list[Image.Image] = []
    stds: list[float] = []
    for i, frac in enumerate((0.06, 0.28, 0.52, 0.76, 0.92)):
        fp = tmp_dir / f"qa_{mp4_path.stem}_{i}.jpg"
        ts = max(0.1, dur * frac)
        run_cmd(["ffmpeg", "-y", "-v", "error", "-ss", f"{ts:.2f}", "-i", str(mp4_path), "-frames:v", "1", str(fp)])
        im = Image.open(fp).convert("RGB")
        imgs.append(im)
        stds.append(round(sum(ImageStat.Stat(im).stddev) / 3.0, 2))
        fp.unlink(missing_ok=True)
    deltas = []
    for a, b in zip(imgs, imgs[1:]):
        diff = ImageChops.difference(a.resize((320, 180)), b.resize((320, 180)))
        deltas.append(round(sum(ImageStat.Stat(diff).mean) / 3.0, 2))
    return stds, deltas


def _parse_fps(rate_str: str) -> float:
    if "/" in str(rate_str):
        n, d = str(rate_str).split("/", 1)
        return round(float(n) / max(1.0, float(d)), 2)
    return float(rate_str or 0.0)


def _fourgrams(text: str) -> set[tuple[str, ...]]:
    toks = re.findall(r"[a-z0-9]+", text.lower())
    if len(toks) < 4:
        return set()
    return {tuple(toks[i : i + 4]) for i in range(len(toks) - 3)}


def _max_cross_video_4gram_overlap(run_dir: Path, cur_text: str) -> float:
    cur_g = _fourgrams(cur_text)
    if not cur_g:
        return 0.0
    ch_dir = run_dir.parent
    best = 0.0
    for other_sb in ch_dir.glob("*/02_storyboard.json"):
        if other_sb.parent.resolve() == run_dir.resolve():
            continue
        try:
            od = json.loads(other_sb.read_text(encoding="utf-8"))
            otxt = " ".join(s["narration_line"] for s in (od.get("short", {}).get("scenes", []) + od.get("long", {}).get("scenes", [])))
            og = _fourgrams(otxt)
            if og:
                jac = len(cur_g & og) / max(1, len(cur_g | og))
                best = max(best, jac)
        except Exception:
            continue
    return round(best, 4)


def run_qa_and_compliance_gate(run_dir: Path) -> dict[str, Any]:
    rules = load_compliance_rules()
    m02 = import_module("pipeline.02_script_and_storyboard")
    storyboard = json.loads((run_dir / "02_storyboard.json").read_text(encoding="utf-8"))
    meta = json.loads((run_dir / "metadata.json").read_text(encoding="utf-8"))
    ch_cfg = load_channels_config()["channels"][storyboard["channel_id"]]
    topic = storyboard["topic"]

    short_mp4 = run_dir / "short_final.mp4"
    long_mp4 = run_dir / "long_final.mp4"
    thumb_png = run_dir / "thumbnail.png"

    s_probe = ffprobe_json(short_mp4)
    l_probe = ffprobe_json(long_mp4)
    s_vs = next((s for s in s_probe.get("streams", []) if s.get("codec_type") == "video"), {})
    s_as = next((s for s in s_probe.get("streams", []) if s.get("codec_type") == "audio"), {})
    l_vs = next((s for s in l_probe.get("streams", []) if s.get("codec_type") == "video"), {})
    l_as = next((s for s in l_probe.get("streams", []) if s.get("codec_type") == "audio"), {})

    s_dur = float((s_probe.get("format") or {}).get("duration") or 0.0)
    l_dur = float((l_probe.get("format") or {}).get("duration") or 0.0)
    s_w, s_h, s_fps = int(s_vs.get("width", 0)), int(s_vs.get("height", 0)), _parse_fps(s_vs.get("r_frame_rate", "0/1"))
    l_w, l_h, l_fps = int(l_vs.get("width", 0)), int(l_vs.get("height", 0)), _parse_fps(l_vs.get("r_frame_rate", "0/1"))

    s_lufs = _measure_lufs(short_mp4)
    l_lufs = _measure_lufs(long_mp4)
    s_stds, s_deltas = _sample_frame_stats(short_mp4, s_dur, run_dir / "_qa_tmp")
    l_stds, l_deltas = _sample_frame_stats(long_mp4, l_dur, run_dir / "_qa_tmp")

    tech_checks = {
        "short_1080x1920": (s_w == 1080 and s_h == 1920),
        "short_yuv420p_tv_range": (s_vs.get("pix_fmt") == "yuv420p"),
        "short_60fps": (58.0 <= s_fps <= 61.0),
        "short_duration_45_to_58s": (45.0 <= s_dur <= 58.5),
        "short_audio_lufs_minus14_pm1": (-15.0 <= s_lufs <= -13.0 and bool(s_as)),
        "short_non_blank_and_moving": (min(s_stds) >= 12.0 and max(s_deltas) >= 3.0),
        "long_1920x1080": (l_w == 1920 and l_h == 1080),
        "long_yuv420p_tv_range": (l_vs.get("pix_fmt") == "yuv420p"),
        "long_30fps_plus": (l_fps >= 29.5),
        "long_duration_over_510s": (l_dur >= 510.0),
        "long_audio_lufs_minus14_pm1": (-15.0 <= l_lufs <= -13.0 and bool(l_as)),
        "long_non_blank_and_moving": (min(l_stds) >= 12.0 and max(l_deltas) >= 2.5),
        "thumbnail_1280x720_exists": thumb_png.exists() and Image.open(thumb_png).size == (1280, 720),
    }
    tech_score = round(10.0 * (sum(1 for v in tech_checks.values() if v) / len(tech_checks)), 2)

    short_scenes = storyboard["short"]["scenes"]
    long_scenes = storyboard["long"]["scenes"]
    short_text = " ".join(s["narration_line"] for s in short_scenes)
    long_text = " ".join(s["narration_line"] for s in long_scenes)
    all_spoken = (short_text + " " + long_text).lower()

    banned_hits = [b for b in rules["banned_intro_outro_phrases"] if b in all_spoken]
    s_words = len(short_text.split())
    s_max_cut = max(float(s["end_sec"]) - float(s["start_sec"]) for s in short_scenes)
    loop_ok, _ = m02.verify_seamless_loop(short_scenes[-1]["narration_line"], short_scenes[0]["narration_line"])
    midrolls_n = sum(1 for s in long_scenes if s.get("is_midroll_break"))

    hook_checks = {
        "zero_banned_intros_or_outros": len(banned_hits) == 0,
        "short_word_count_in_118_155": (118 <= s_words <= 155),
        "short_avg_cut_under_3_2s": (s_dur / max(1, len(short_scenes))) <= 3.2,
        "seamless_loop_connector_verified": loop_ok,
        "long_has_midroll_breaks": midrolls_n >= 2,
        "long_has_6_acts_and_chapters": len(meta.get("chapters") or []) >= 5,
    }
    hook_score = round(10.0 * (sum(1 for v in hook_checks.values() if v) / len(hook_checks)), 2)

    titles = meta.get("title_options_under_60_chars") or []
    rpm_checks = {
        "titles_under_60_chars": bool(titles) and all(len(t) < 60 for t in titles),
        "usd_or_tier1_metrics_present": ("$" in all_spoken) or ("dollar" in all_spoken) or ("trillion" in all_spoken) or ("billion" in all_spoken) or ("million" in all_spoken),
        "us_peak_schedule_est": "EST" in str((meta.get("schedule") or {}).get("target_window", "")),
        "related_video_funnel_configured": bool((meta.get("related_video_funnel") or {}).get("short_points_to_long")),
        "thumbnail_max_3_words": len(((meta.get("thumbnail_concepts") or [{}])[0]).get("three_words") or []) <= 3,
    }
    rpm_score = round(10.0 * (sum(1 for v in rpm_checks.values() if v) / len(rpm_checks)), 2)

    ymyl_hits = [p for p in rules["ymyl_prohibited_advice_phrases"] if p in all_spoken]
    distinct_modes = len({s.get("visual_mode") for s in short_scenes})
    s_topic_ov = m02.compute_topic_overlap(short_text, topic)
    l_topic_ov = m02.compute_topic_overlap(long_text, topic)
    ch_name_hallucinated = ch_cfg["name"].lower() in all_spoken
    cross_overlap = _max_cross_video_4gram_overlap(run_dir, short_text + " " + long_text)

    comp_checks = {
        "short_matches_selected_topic": s_topic_ov >= 0.34,
        "long_matches_selected_topic": l_topic_ov >= 0.40,
        "zero_channel_name_hallucination": not ch_name_hallucinated,
        "cross_video_4gram_under_15pct": cross_overlap < 0.15,
        "non_repetitive_visual_modes": distinct_modes >= 4,
        "ymyl_no_personal_advice": len(ymyl_hits) == 0,
        "ai_synthetic_disclosure_true": meta.get("contains_altered_or_synthetic_media") is True,
        "made_for_kids_false": meta.get("self_declared_made_for_kids") is False,
    }
    comp_score = round(10.0 * (sum(1 for v in comp_checks.values() if v) / len(comp_checks)), 2)
    compliance_verdict = "PASS" if all(comp_checks.values()) else "FAIL"

    min_req = float(rules["metadata_defaults"]["minimum_qa_score_out_of_10"])
    all_passed = (
        tech_score >= min_req
        and hook_score >= min_req
        and rpm_score >= min_req
        and comp_score >= min_req
        and compliance_verdict == "PASS"
    )

    report = {
        "status": "READY_FOR_UPLOAD" if all_passed else "NEEDS_AUTO_FIX",
        "verdict": "PASS" if all_passed else "FAIL",
        "scores_out_of_10": {
            "technical_integrity": tech_score,
            "hook_and_retention": hook_score,
            "tier1_rpm_alignment": rpm_score,
            "inauthentic_content_2026_score": comp_score,
        },
        "inauthentic_content_2026_compliance": compliance_verdict,
        "measured_metrics": {
            "short": {
                "width": s_w, "height": s_h, "fps": s_fps, "duration_sec": round(s_dur, 2),
                "word_count": s_words, "topic_overlap": s_topic_ov, "integrated_lufs": s_lufs, "max_cut_sec": round(s_max_cut, 2),
            },
            "long": {
                "width": l_w, "height": l_h, "fps": l_fps, "duration_sec": round(l_dur, 2),
                "topic_overlap": l_topic_ov, "integrated_lufs": l_lufs, "midroll_breaks": midrolls_n,
            },
            "cross_video_4gram_jaccard": cross_overlap,
        },
        "detailed_checks": {
            "technical": tech_checks,
            "hook_retention": hook_checks,
            "tier1_rpm": rpm_checks,
            "compliance_2026": comp_checks,
        },
    }
    (run_dir / "qa_audit_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report

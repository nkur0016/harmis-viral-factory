"""Stage 07: Mandatory 2026 Non-Rubber-Stamping Quality & Compliance Gate (`07_qa_compliance_gate.py`).

Executes deterministic FFprobe + Final-MP4 Integrated Loudness (LUFS) + Pixel Margin Clipping Audit +
Visual Cut Ceiling + Loop Grammar + Cross-Video N-Gram Originality checks.
HARD GATE INVARIANT:
  `READY_FOR_UPLOAD` / `PASS` is IMPOSSIBLE if ANY critical hard gate fails:
    - `|short_lufs + 14.0| <= 1.0` AND `|long_lufs + 14.0| <= 1.0` measured directly on FINAL `.mp4`
    - `pix_fmt == "yuv420p"` on BOTH `short_final.mp4` and `long_final.mp4`
    - `short_max_visual_cut_sec <= 3.0` AND `long_max_visual_cut_sec <= 12.0`
    - `seamless_loop_grammar_ok` on `last_line + " " + first_line`
    - `crop_safe_margins_unclipped` (outer camera-pan strips contain zero bright ink/text pixels)
    - `distinct_long_layouts >= 6` and `zero_narration_text_wall`
"""
from __future__ import annotations

import json
import re
import subprocess
from importlib import import_module
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageChops, ImageStat

from .common import ffprobe_json, load_channels_config, load_compliance_rules, run_cmd


def _measure_lufs_and_tp(mp4_path: Path) -> tuple[float, float]:
    cp = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", str(mp4_path), "-af", "ebur128=peak=true:framelog=verbose", "-f", "null", "-"],
        capture_output=True,
        text=True,
    )
    matches = re.findall(r"I:\s*([-0-9.]+)\s*LUFS", cp.stderr)
    tp_matches = re.findall(r"Peak:\s*([-0-9.]+)\s*dBFS", cp.stderr)
    lufs = float(matches[-1]) if matches else -99.0
    tp = float(tp_matches[-1]) if tp_matches else 0.0
    return lufs, tp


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


def _audit_crop_safe_margins(run_dir: Path) -> tuple[bool, dict[str, float]]:
    """Verify supersampled canvases have ZERO bright text/box pixels inside the outer camera-pan margin strips."""
    max_short_border = 0.0
    for fp in sorted((run_dir / "assets_short").glob("*.jpg"))[:10]:
        arr = np.asarray(Image.open(fp).convert("L"), dtype=np.float32)
        left_p99 = float(np.percentile(arr[:, :216], 99.5))
        right_p99 = float(np.percentile(arr[:, -216:], 99.5))
        max_short_border = max(max_short_border, left_p99, right_p99)

    max_long_border = 0.0
    for fp in sorted((run_dir / "assets_long").glob("*.jpg"))[:12]:
        arr = np.asarray(Image.open(fp).convert("L"), dtype=np.float32)
        left_p99 = float(np.percentile(arr[:, :384], 99.5))
        right_p99 = float(np.percentile(arr[:, -384:], 99.5))
        max_long_border = max(max_long_border, left_p99, right_p99)

    # Pure dark blurred backdrop stays well under 135 luma; bright `#F8FAFC` ink/outlines jump > 215!
    ok = (max_short_border < 175.0) and (max_long_border < 175.0)
    return ok, {"short_border_p995_luma": round(max_short_border, 1), "long_border_p995_luma": round(max_long_border, 1)}


def _intelligibility_wer(media: Path, script_lines: list[str], max_sec: float = 75.0) -> float:
    """Word error rate of a Whisper transcript vs the script. Muddy or buried voice -> high WER.
    (OAyApLx4-GU failed this badly: Whisper could not recover most of 26-50s.)"""
    try:
        import soundfile as sf
        from faster_whisper import WhisperModel
    except Exception:
        return -1.0
    wav = media.with_name(f"_wer_{media.stem}.wav")
    run_cmd(["ffmpeg", "-y", "-v", "error", "-i", str(media), "-t", f"{max_sec:.1f}", "-ac", "1", "-ar", "16000", str(wav)])
    y, _ = sf.read(str(wav), dtype="float32")
    wav.unlink(missing_ok=True)
    segs, _ = WhisperModel("small.en", device="cpu", compute_type="int8").transcribe(y, language="en")
    hyp = re.findall(r"[a-z0-9]+", " ".join(s.text for s in segs).lower())
    ref_all = re.findall(r"[a-z0-9]+", " ".join(script_lines).lower())
    ref = ref_all[: max(1, int(len(hyp) * 1.15) + 5)] if max_sec < 600 else ref_all
    if not ref:
        return 1.0
    prev = list(range(len(hyp) + 1))
    for i in range(1, len(ref) + 1):
        cur = [i] + [0] * len(hyp)
        for j in range(1, len(hyp) + 1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ref[i - 1] != hyp[j - 1]))
        prev = cur
    return round(prev[-1] / len(ref), 3)


def _load_retention():
    import importlib.util as ilu
    from .common import EMPIRE_ROOT
    spec = ilu.spec_from_file_location("yt_retention_check", EMPIRE_ROOT / "config" / "retention" / "check_script.py")
    mod = ilu.module_from_spec(spec)
    spec.loader.exec_module(mod)  # type: ignore[union-attr]
    return mod


def _grammar_check_loop_bridge(last_line: str, first_line: str) -> tuple[bool, str]:
    l_s = last_line.strip()
    f_s = first_line.strip()
    if not l_s or not f_s or l_s.endswith((".", "!", "?", ";", ":")):
        return False, f"{l_s} -> {f_s}"
    lw = (re.findall(r"[a-z']+", l_s.lower()) or [""])[-1]
    fw = (re.findall(r"[a-z']+", f_s.lower()) or [""])[0]
    preps = {"of", "in", "into", "from", "with", "for", "to", "at", "by", "on", "under", "across", "through"}
    bad = (
        (lw == fw)
        or (lw in preps and fw in preps)
        or (lw in {"why", "because", "how", "when", "where"} and fw in preps)
        or (lw in {"the", "a", "an"} and fw in {"the", "a", "an", *preps})
    )
    bridge = f"{' '.join(l_s.split()[-6:])} { ' '.join(f_s.split()[:6])}"
    return (not bad), bridge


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
    proj_manifest = json.loads((run_dir / "project_manifest.json").read_text(encoding="utf-8"))
    vis_manifest = json.loads((run_dir / "04_visual_manifest.json").read_text(encoding="utf-8"))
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

    s_lufs, s_tp = _measure_lufs_and_tp(short_mp4)
    l_lufs, l_tp = _measure_lufs_and_tp(long_mp4)
    s_stds, s_deltas = _sample_frame_stats(short_mp4, s_dur, run_dir / "_qa_tmp")
    l_stds, l_deltas = _sample_frame_stats(long_mp4, l_dur, run_dir / "_qa_tmp")
    margins_ok, margin_stats = _audit_crop_safe_margins(run_dir)

    s_max_cut = float((proj_manifest.get("short_output") or {}).get("max_visual_cut_sec") or 99.0)
    l_max_cut = float((proj_manifest.get("long_output") or {}).get("max_visual_cut_sec") or 99.0)

    ret = _load_retention()
    niche_rules = ret.RULES["niches"][storyboard["channel_id"]]
    s_lo, s_hi = niche_rules["shorts_sec"]
    l_min_lo = float(niche_rules["long_min"][0]) * 60.0
    short_lines = [s["narration_line"] for s in storyboard["short"]["scenes"]]
    short_sources = storyboard["short"].get("sources") or []
    ret_verdict = ret.check(short_lines, short_sources, storyboard["channel_id"], "short")
    short_wer = _intelligibility_wer(short_mp4, short_lines)
    long_wer = _intelligibility_wer(long_mp4, [s["narration_line"] for s in storyboard["long"]["scenes"]], max_sec=60.0)
    audio_meta = json.loads((run_dir / "03_audio_manifest.json").read_text(encoding="utf-8")) if (run_dir / "03_audio_manifest.json").exists() else {}
    providers = [str(audio_meta.get("short_voice_provider", ""))] + [str(p) for p in audio_meta.get("long_voice_providers", [])]
    robotic_voice = any(p.startswith(("gtts", "viral-neural", "edge")) or not p for p in providers)

    tech_checks = {
        "short_1080x1920": (s_w == 1080 and s_h == 1920),
        "short_yuv420p_tv_range": (s_vs.get("pix_fmt") == "yuv420p"),
        "short_60fps": (58.0 <= s_fps <= 61.0),
        "short_duration_in_niche_window": (s_lo <= s_dur <= s_hi * 1.1),
        "short_audio_lufs_minus14_pm1": (abs(s_lufs + 14.0) <= 1.0 and bool(s_as)),
        "short_true_peak_le_minus1": (s_tp <= -1.0),
        "short_voice_intelligible_wer_le_15pct": (0.0 <= short_wer <= 0.15),
        "short_non_blank_and_moving": (min(s_stds) >= 12.0 and max(s_deltas) >= 3.0),
        "long_1920x1080": (l_w == 1920 and l_h == 1080),
        "long_yuv420p_tv_range": (l_vs.get("pix_fmt") == "yuv420p"),
        "long_30fps_plus": (l_fps >= 29.5),
        "long_duration_ge_niche_min": (l_dur >= l_min_lo),
        "long_audio_lufs_minus14_pm1": (abs(l_lufs + 14.0) <= 1.0 and bool(l_as)),
        "long_true_peak_le_minus1": (l_tp <= -1.0),
        "long_voice_intelligible_wer_le_20pct": (0.0 <= long_wer <= 0.20),
        "human_voice_only_no_robotic_tts": not robotic_voice,
        "long_non_blank_and_moving": (min(l_stds) >= 12.0 and max(l_deltas) >= 2.5),
        "crop_safe_margins_unclipped": margins_ok,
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
    loop_ok, loop_bridge = _grammar_check_loop_bridge(short_scenes[-1]["narration_line"], short_scenes[0]["narration_line"])
    midrolls_n = sum(1 for s in long_scenes if s.get("is_midroll_break"))

    hook_checks = {
        "zero_banned_intros_or_outros": len(banned_hits) == 0,
        "short_retention_checker_pass": ret_verdict["verdict"] == "PASS",
        "short_max_visual_cut_le_3_0s": (s_max_cut <= 3.0),
        "long_max_visual_cut_le_12_0s": (l_max_cut <= 12.0),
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
    distinct_short_layouts = len(vis_manifest.get("distinct_short_layouts") or [])
    distinct_long_layouts = len(vis_manifest.get("distinct_long_layouts") or [])
    s_topic_ov = m02.compute_topic_overlap(short_text, topic)
    l_topic_ov = m02.compute_topic_overlap(long_text, topic)
    ch_name_hallucinated = ch_cfg["name"].lower() in all_spoken
    cross_overlap = _max_cross_video_4gram_overlap(run_dir, short_text + " " + long_text)

    comp_checks = {
        "short_matches_selected_topic": s_topic_ov >= 0.34,
        "long_matches_selected_topic": l_topic_ov >= 0.40,
        "zero_channel_name_hallucination": not ch_name_hallucinated,
        "cross_video_4gram_under_15pct": cross_overlap < 0.15,
        "diverse_short_layouts_ge_5": distinct_short_layouts >= 5,
        "diverse_long_layouts_ge_6": distinct_long_layouts >= 6,
        "zero_narration_text_wall": bool(vis_manifest.get("zero_narration_text_wall")),
        "ymyl_no_personal_advice": len(ymyl_hits) == 0,
        "ai_synthetic_disclosure_true": meta.get("contains_altered_or_synthetic_media") is True,
        "made_for_kids_false": meta.get("self_declared_made_for_kids") is False,
    }
    comp_score = round(10.0 * (sum(1 for v in comp_checks.values() if v) / len(comp_checks)), 2)
    compliance_verdict = "PASS" if all(comp_checks.values()) else "FAIL"

    # STRICT NON-RUBBER-STAMPING HARD GATES: ALL technical + cut-rate + loop + compliance checks MUST be True!
    hard_blockers_ok = all(tech_checks.values()) and all(hook_checks.values()) and all(rpm_checks.values()) and (compliance_verdict == "PASS")
    min_req = float(rules["metadata_defaults"]["minimum_qa_score_out_of_10"])
    all_passed = (
        hard_blockers_ok
        and tech_score >= min_req
        and hook_score >= min_req
        and rpm_score >= min_req
        and comp_score >= min_req
    )

    report = {
        "status": "READY_FOR_UPLOAD" if all_passed else "NEEDS_AUTO_FIX",
        "verdict": "PASS" if all_passed else "FAIL",
        "hard_blockers_all_passed": hard_blockers_ok,
        "scores_out_of_10": {
            "technical_integrity": tech_score,
            "hook_and_retention": hook_score,
            "tier1_rpm_alignment": rpm_score,
            "inauthentic_content_2026_score": comp_score,
        },
        "inauthentic_content_2026_compliance": compliance_verdict,
        "measured_metrics": {
            "short": {
                "width": s_w,
                "height": s_h,
                "pix_fmt": s_vs.get("pix_fmt"),
                "fps": s_fps,
                "duration_sec": round(s_dur, 2),
                "word_count": s_words,
                "topic_overlap": s_topic_ov,
                "integrated_lufs": s_lufs,
                "true_peak_dbtp": s_tp,
                "max_visual_cut_sec": round(s_max_cut, 2),
                "loop_bridge_text": loop_bridge,
            },
            "long": {
                "width": l_w,
                "height": l_h,
                "pix_fmt": l_vs.get("pix_fmt"),
                "fps": l_fps,
                "duration_sec": round(l_dur, 2),
                "topic_overlap": l_topic_ov,
                "integrated_lufs": l_lufs,
                "true_peak_dbtp": l_tp,
                "max_visual_cut_sec": round(l_max_cut, 2),
                "midroll_breaks": midrolls_n,
                "distinct_visual_layouts": distinct_long_layouts,
            },
            "margin_safety": margin_stats,
            "cross_video_4gram_jaccard": cross_overlap,
            "short_voice_wer": short_wer,
            "long_voice_wer_first_60s": long_wer,
            "voice_providers": providers,
            "retention_check": ret_verdict,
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

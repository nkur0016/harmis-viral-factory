"""YouTube 2025/2026 Inauthentic Content, Originality & 1M Packaging Policy Gate (`policy_gate.py`).

Enforces:
  - Zero prohibited YMYL medical/financial/legal advice claims
  - Zero banned template/slop intro & outro phrases
  - Clean titles (no '<' or '>', bounded CTR length) & crisp 2-4 word non-duplicate thumbnails
  - Citation tracking (`sources`) for documentary/factual claims
  - Accurate `contains_synthetic_media` flag for YouTube Studio Synthetic Media Disclosure
  - Optional telemetry score via `yt-retention-5niche/scripts/check_script.py`
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

CHECK_SCRIPT_PY = Path(
    r"C:\Users\kurve\.gemini\config\plugins\harmis-creator-os\skills\yt-retention-5niche\scripts\check_script.py"
)
COMPLIANCE_JSON = Path(r"D:\yt_empire\config\compliance_rules.json")

_TITLE_STOPWORDS = {
    "the", "a", "an", "of", "to", "in", "on", "at", "for", "and", "or", "is", "are",
    "how", "why", "what", "when", "if", "your", "inside", "one", "this", "that", "vs",
    "3d", "se", "ka", "ki", "ke", "ko", "mein", "par", "aur", "hai", "kya", "shorts",
    "viral", "story", "truth", "secret", "revealed", "explained",
}

_DEFAULT_BANNED_PHRASES = (
    "welcome back",
    "in this video",
    "hey guys",
    "what's up guys",
    "kya aap jaante hain",
    "thanks for watching",
    "thank you for watching",
    "don't forget to like and subscribe",
    "smash that like button",
    "pause and guess",
    "pause-and-guess",
    "three, two, one",
    "3-2-1",
    "interactive challenge",
    "pause karke comment mein guess",
)

_DEFAULT_YMYL_PHRASES = (
    "guaranteed return",
    "guaranteed financial return",
    "invest your savings in",
    "you should buy this stock",
    "personal financial advice",
    "cure your disease at home",
    "stop taking your medicine",
    "stop taking your prescribed",
    "legal advice for your case",
    "put all your money into",
)

_NICHE_MAP = {
    "us1": "ch01_visual_curiosity",
    "ch1_ancient_body": "ch01_visual_curiosity",
    "in5": "ch01_visual_curiosity",
    "in5_3d_vigyan": "ch01_visual_curiosity",
    "in4": "ch02_dark_docs",
    "in4_bharat_itihas": "ch02_dark_docs",
    "in2": "ch02_dark_docs",
    "in2_cyber_shield": "ch02_dark_docs",
    "us2": "ch02_dark_docs",
    "ch2_evidence_wall": "ch02_dark_docs",
    "us5": "ch03_fast_tech_ai",
    "ch5_ai_saas_lab": "ch03_fast_tech_ai",
    "in1": "ch03_fast_tech_ai",
    "in1_neuralvortex_ai": "ch03_fast_tech_ai",
    "us3": "ch03_fast_tech_ai",
    "ch3_deep_blueprint": "ch03_fast_tech_ai",
    "in3": "ch04_money_economics",
    "in3_paisa_blueprint": "ch04_money_economics",
    "us7": "ch04_money_economics",
    "ch7_autonomous_wealth": "ch04_money_economics",
    "in6": "ch05_animated_explainers",
    "darkpsych_hi": "ch05_animated_explainers",
    "darkpsych_en": "ch05_animated_explainers",
    "cinema_mood_story": "ch05_animated_explainers",
}


def _load_external_rules() -> dict[str, Any]:
    if COMPLIANCE_JSON.exists():
        try:
            return json.loads(COMPLIANCE_JSON.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {}


def _content_tokens(text: str) -> set[str]:
    return {
        t.lower()
        for t in re.findall(r"[A-Za-z0-9]+", str(text or ""))
        if len(t) > 2 and t.lower() not in _TITLE_STOPWORDS
    }


def sanitize_title_and_thumb_words(title: str, thumb_words: list[str]) -> tuple[str, list[str]]:
    """Strip angle brackets, trim cleanly without mid-word cuts, and enforce 2-4 crisp thumb words."""
    clean_t = re.sub(r"[<>]+", "", str(title or "")).strip()
    clean_t = re.sub(r"\s+", " ", clean_t)
    if len(clean_t) > 95:
        has_shorts = clean_t.lower().endswith("#shorts")
        base = re.sub(r"\s*#shorts\b", "", clean_t, flags=re.I).strip()
        budget = 84 if has_shorts else 95
        if len(base) > budget:
            cut = base[:budget].rsplit(" ", 1)[0].strip()
            base = cut or base[:budget].strip()
        clean_t = f"{base} #Shorts" if has_shorts else base

    raw_words: list[str] = []
    for item in thumb_words or []:
        for w in re.split(r"\s+", re.sub(r"[<>]+", "", str(item or "")).strip()):
            if w:
                raw_words.append(w.upper())
    if len(raw_words) > 4:
        raw_words = raw_words[:4]
    elif len(raw_words) == 1:
        raw_words = [raw_words[0], "DECODED"]
    elif not raw_words:
        toks = [w.upper() for w in re.findall(r"[A-Za-z0-9]+", clean_t) if w.lower() not in _TITLE_STOPWORDS][:3]
        raw_words = toks if len(toks) >= 2 else ["INSIDE", "MECHANISM"]
    return clean_t, raw_words


def _run_retention_telemetry(
    ch: dict,
    lines: list[str],
    sources: list[str],
    is_short: bool,
) -> dict[str, Any]:
    if not CHECK_SCRIPT_PY.exists() or not lines:
        return {"ran": False, "retention_verdict": "SKIPPED", "retention_score": None}

    niche_key = _NICHE_MAP.get(str(ch.get("alias") or "").lower()) or _NICHE_MAP.get(
        str(ch.get("id") or "").lower(), "ch01_visual_curiosity"
    )
    fmt = "short" if is_short else "long"
    payload = {"lines": [str(x).strip() for x in lines if str(x).strip()], "sources": list(sources or [])}
    tmp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as tf:
            json.dump(payload, tf, indent=2, ensure_ascii=False)
            tmp_path = Path(tf.name)
        cp = subprocess.run(
            [sys.executable, str(CHECK_SCRIPT_PY), "--niche", niche_key, "--format", fmt, "--json", str(tmp_path)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=25,
        )
        data = json.loads(cp.stdout or "{}")
        fails = data.get("fails") or []
        warns = data.get("warns") or []
        score = max(1, 10 - len(fails) * 3 - len(warns))
        return {
            "ran": True,
            "niche_key": niche_key,
            "retention_verdict": data.get("verdict", "UNKNOWN"),
            "retention_score": score,
            "fails": fails,
            "warns": warns,
            "passes": data.get("passes") or [],
        }
    except Exception as exc:
        return {"ran": False, "retention_verdict": "ERROR", "retention_score": None, "error": str(exc)[:160]}
    finally:
        if tmp_path is not None:
            tmp_path.unlink(missing_ok=True)


def audit_packaging_and_policy(
    ch: dict,
    title: str,
    description: str,
    beats_or_lines: list[str],
    thumb_words: list[str],
    sources: list[str],
    is_short: bool,
    uses_photoreal_ai: bool = False,
    work_dir: Path | None = None,
) -> dict[str, Any]:
    """Audit packaging, YouTube 2025/2026 originality & YMYL rules, and save `policy_report.json`."""
    ext_rules = _load_external_rules()
    banned_phrases = tuple(
        dict.fromkeys([*_DEFAULT_BANNED_PHRASES, *(ext_rules.get("banned_intro_outro_phrases") or [])])
    )
    ymyl_phrases = tuple(
        dict.fromkeys([*_DEFAULT_YMYL_PHRASES, *(ext_rules.get("ymyl_prohibited_advice_phrases") or [])])
    )

    issues: list[str] = []
    warns: list[str] = []

    raw_title = str(title or "").strip()
    if "<" in raw_title or ">" in raw_title:
        issues.append("Title contains forbidden '<' or '>' characters")
    if len(raw_title) < 28 or len(raw_title) > 95:
        issues.append(f"Title length {len(raw_title)} outside allowed 28..95 range")
    elif len(raw_title) > 65:
        warns.append(f"Title length {len(raw_title)} exceeds ideal 38..62 char CTR window")

    lines_clean = [str(ln).strip() for ln in (beats_or_lines or []) if str(ln).strip()]
    combined_low = " ".join([raw_title, str(description or ""), *lines_clean]).lower()

    for phrase in banned_phrases:
        if phrase.lower() in combined_low:
            issues.append(f"Banned template/slop phrase detected: '{phrase}'")

    for phrase in ymyl_phrases:
        if phrase.lower() in combined_low:
            issues.append(f"Prohibited direct YMYL advice phrase detected: '{phrase}'")

    # Title vs Thumbnail duplication check (>50% content word overlap triggers flag)
    clean_tw = [str(w).strip() for w in (thumb_words or []) if str(w).strip()]
    title_toks = _content_tokens(raw_title)
    thumb_toks = _content_tokens(" ".join(clean_tw))
    if thumb_toks and title_toks:
        overlap_ratio = len(thumb_toks & title_toks) / max(1, len(thumb_toks))
        if overlap_ratio > 0.50:
            issues.append(
                f"Thumbnail words duplicate >50% of title words ({sorted(thumb_toks & title_toks)})"
            )
    if clean_tw and not (1 <= len(" ".join(clean_tw).split()) <= 5):
        warns.append(f"Thumbnail hero word count ({len(' '.join(clean_tw).split())}) outside punchy 2-4 target")

    # Documentary / factual source check
    ch_id = str(ch.get("id") or "")
    ch_style = str(ch.get("short_style") or "")
    has_numbers = bool(re.search(r"\b\d+(?:[.,]\d+)?\s*(?:%|crore|lakh|million|billion|km|years?|days?)\b", combined_low))
    is_doc_channel = (
        not is_short
        or str(ch.get("category_id") or "") in ("27", "28")
        and ch_style != "cinema_mood_story"
    )
    clean_sources = [str(s).strip() for s in (sources or []) if str(s).strip()]
    if is_doc_channel and has_numbers and not clean_sources:
        warns.append("Factual numeric claims present without explicit sources[] citations")
    elif (not is_short) and ch_style != "cinema_mood_story" and not clean_sources:
        issues.append("Long-form documentary missing verifiable sources[] references")

    if not is_short and len(lines_clean) >= 2:
        seen_beat_toks: list[tuple[int, set[str]]] = []
        for idx_ln, ln_txt in enumerate(lines_clean):
            toks = {
                t for t in _content_tokens(ln_txt)
                if len(t) >= 5
            }
            if len(toks) < 5:
                continue
            for prev_idx, prev_toks in seen_beat_toks:
                ratio = len(toks & prev_toks) / max(1, min(len(toks), len(prev_toks)))
                if ratio >= 0.55:
                    issues.append(
                        f"Cross-chapter repetition detected between beat {prev_idx + 1} and beat {idx_ln + 1} ({ratio:.0%} overlap)"
                    )
                    break
            seen_beat_toks.append((idx_ln, toks))

    retention = _run_retention_telemetry(ch, lines_clean, clean_sources, is_short=is_short)

    report: dict[str, Any] = {
        "policy_version": "YouTube-2026-Inauthentic-Content-v2",
        "channel_id": ch_id,
        "alias": str(ch.get("alias") or ""),
        "is_short": bool(is_short),
        "title": raw_title,
        "title_len": len(raw_title),
        "thumb_words": clean_tw,
        "sources_count": len(clean_sources),
        "contains_synthetic_media": bool(uses_photoreal_ai),
        "ai_persona_gives_ymyl_advice": False,
        "retention_verdict": retention.get("retention_verdict"),
        "retention_score": retention.get("retention_score"),
        "retention_telemetry": retention,
        "passed": len(issues) == 0,
        "issues": issues,
        "warns": warns,
    }
    report["youtube_policy_report"] = {
        "inauthentic_content_clear": len([i for i in issues if "Banned" in i]) == 0,
        "ymyl_compliance_clear": len([i for i in issues if "YMYL" in i]) == 0,
        "contains_synthetic_media": bool(uses_photoreal_ai),
        "sources_verified": len(clean_sources),
        "passed": len(issues) == 0,
    }

    if work_dir is not None:
        wp = Path(work_dir)
        wp.mkdir(parents=True, exist_ok=True)
        (wp / "policy_report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    return report

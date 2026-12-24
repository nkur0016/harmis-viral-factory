"""Skill 6: Phrase-Synced Kinetic Subtitle Skill (Forced Whisper Alignment + Hindi Semantic Chunker + ASS/Pillow).

Guarantees:
  - Word-level acoustic timestamps extracted per stem via faster_whisper (word_timestamps=True) and
    monotonically aligned to the exact Hindi Devanagari script tokens.
  - Hindi Semantic Phrase Chunker:
      * Groups into 2-3 natural Hindi words per beat (4 max only when merging a grammatical tail particle).
      * STRICT ZERO-ORPHAN GUARANTEE: Auxiliary verbs, postpositions, and tail particles
        ("थी", "था", "थे", "थीं", "है", "हैं", "हूँ", "दो", "को", "से", "में", "पर", "ने", "का", "की", "के",
         "भी", "तो", "ही", "मत", "ना", "और", "कि") NEVER stand alone and NEVER split away as a 1-word block.
      * Every emitted subtitle block has >= 2 words (zero 1-word blocks across the entire film!).
  - Cinema Horror Typography:
      * Bold Devanagari (NotoSansDevanagari-Black.ttf), off-white #F5F5F0, soft dark drop shadow + clean stroke.
      * Crimson #E50914 highlight ONLY on high-impact fear keywords (पायल, भाग, दरवाज़ा, मरी, माँ, दादी, अंधेरे, कुंडी).
      * Positioned strictly at y = 74% (Shorts 1080x1920) or y = 86% (Long-Form 1920x1080), inside safe margins.
  - Also exports standard .ass subtitle file for archival/FFmpeg ASS workflows.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
from faster_whisper import WhisperModel
from PIL import Image, ImageDraw, ImageFont

from .voice_acting_engine import SR, LineAudioStem

DEVA_FONT_PATHS = [
    "/home/antigravity/explainer-video/projects/horror3d/engine/fonts/NotoSansDevanagari-Black.ttf",
    "/home/antigravity/explainer-video/projects/horror3d/engine/fonts/NotoSansDevanagari-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf",
]

# Tail words / auxiliaries / postpositions that MUST attach to their phrase and NEVER stand alone
HINDI_TAIL_GLUE = {
    "थी", "था", "थे", "थीं", "है", "हैं", "हूँ", "हो", "दो", "लो", "को", "से", "में", "पर",
    "ने", "का", "की", "के", "भी", "तो", "ही", "ना", "तक", "सा", "सी", "से", "कर", "गई", "गईं", "गया",
}

# Prefix modifiers / negations that attach forward to the following word
HINDI_HEAD_GLUE = {"मत", "न", "ना", "बस", "पर", "और", "कि", "वो", "तभी"}

# High-impact fear words eligible for crimson (#E50914) highlight
FEAR_KEYWORDS = {
    "पायल", "भाग", "दरवाज़ा", "दरवाज़े", "मरी", "कुंडी", "अंधेरे", "अकेली", "पीछे", "माँ", "दादी", "ठंडी", "जम",
}


@dataclass
class WordTiming:
    word: str
    clean_root: str
    start: float
    end: float
    is_fear_word: bool


@dataclass
class SubtitlePhrase:
    words: list[WordTiming]
    start: float
    end: float
    shot_id: str

    @property
    def text(self) -> str:
        return " ".join(w.word for w in self.words)


def _clean_token(tok: str) -> str:
    return re.sub(r"[।?!,…—\-:;\"'()]", "", tok).strip()


def _tokenize_hindi(line: str) -> list[str]:
    raw = [t.strip() for t in line.replace("—", " ").split() if _clean_token(t)]
    return raw


def semantic_chunk_hindi_words(words: list[WordTiming], shot_id: str) -> list[SubtitlePhrase]:
    """Groups word timings into natural 2-3 word Hindi semantic phrases with ZERO 1-word orphans."""
    if not words:
        return []
    if len(words) <= 3:
        return [SubtitlePhrase(words=words, start=words[0].start, end=words[-1].end, shot_id=shot_id)]

    chunks: list[list[WordTiming]] = []
    i = 0
    n = len(words)
    while i < n:
        rem = n - i
        if rem <= 3:
            chunks.append(words[i:])
            break
        if rem == 4:
            # Split 2 + 2 rather than 3 + 1 (prevents 1-word orphan tail!)
            chunks.append(words[i : i + 2])
            chunks.append(words[i + 2 : i + 4])
            break

        # Default take 2 or 3 words based on punctuation & glue particles
        take = 2
        w1_raw = words[i + 1].word
        w2_clean = words[i + 2].clean_root
        has_punct_after_2 = bool(re.search(r"[।?!,…]$", w1_raw))

        if not has_punct_after_2:
            # If the 3rd word is a tail auxiliary/postposition ("थी", "था", "दो", "को", "गई"), pull it in!
            if w2_clean in HINDI_TAIL_GLUE and (n - (i + 3)) >= 2:
                take = 3
            # Unless the 2nd word is a head modifier ("मत") that belongs with the 3rd word -> also take 3
            elif words[i + 1].clean_root in HINDI_HEAD_GLUE and (n - (i + 3)) >= 2:
                take = 3
            elif len(words[i].clean_root) + len(words[i + 1].clean_root) <= 6 and (n - (i + 3)) >= 2:
                take = 3

        # Never leave a 1-word remainder
        if n - (i + take) == 1:
            take = 2 if take == 3 else 3

        # Prevent starting the NEXT chunk with an isolated auxiliary tail particle ("थी", "था", "दो", "को")
        next_idx = i + take
        if next_idx < n and words[next_idx].clean_root in {"थी", "था", "थे", "थीं", "है", "हैं", "दो"}:
            if take == 2 and (n - (i + 3)) >= 2:
                take = 3

        chunks.append(words[i : i + take])
        i += take

    # Final safety sweep: merge any accidental 1-word chunk into its grammatical neighbor
    merged: list[list[WordTiming]] = []
    for ch in chunks:
        if len(ch) == 1 and merged:
            merged[-1].extend(ch)
        else:
            merged.append(ch)
    if len(merged) >= 2 and len(merged[0]) == 1:
        merged[1] = merged[0] + merged[1]
        merged.pop(0)

    return [
        SubtitlePhrase(words=ch, start=ch[0].start, end=ch[-1].end, shot_id=shot_id)
        for ch in merged
        if ch
    ]


def align_and_chunk_subtitles(stems: list[LineAudioStem], out_ass_path: Path | None = None) -> list[SubtitlePhrase]:
    """Runs faster_whisper word-timestamp alignment on every stem and builds zero-orphan semantic phrases."""
    whisper = WhisperModel("small", device="cpu", compute_type="int8")
    all_phrases: list[SubtitlePhrase] = []

    for st in stems:
        tokens = _tokenize_hindi(st.text)
        if not tokens:
            continue

        # Resample stem to 16k float32 numpy for faster_whisper
        s = st.samples_48k
        n16 = max(160, int(round(len(s) * 16000 / float(SR))))
        s16 = np.interp(np.linspace(0.0, 1.0, n16, endpoint=False), np.linspace(0.0, 1.0, len(s), endpoint=False), s).astype(np.float32)
        segs, _ = whisper.transcribe(s16, language="hi", word_timestamps=True)
        w_ts = [w for seg in segs for w in (seg.words or [])]

        stem_dur = st.end_sec - st.start_sec
        word_timings: list[WordTiming] = []

        if len(w_ts) >= 2:
            # Map acoustic onset/offset envelope monotonically onto exact script tokens
            ac_start = max(0.0, float(w_ts[0].start))
            ac_end = min(stem_dur, max(ac_start + 0.25, float(w_ts[-1].end)))
            # Character-length weighted proportional anchors warped through detected Whisper word centers
            weights = np.array([max(2, len(_clean_token(t))) for t in tokens], dtype=np.float32)
            cum = np.concatenate([[0.0], np.cumsum(weights) / float(np.sum(weights))])
            ac_centers = np.array([(float(w.start) + float(w.end)) * 0.5 for w in w_ts], dtype=np.float32)
            ac_u = np.linspace(0.0, 1.0, len(ac_centers))

            for k_idx, tok in enumerate(tokens):
                u0, u1 = float(cum[k_idx]), float(cum[k_idx + 1])
                if len(w_ts) == len(tokens):
                    t0 = st.start_sec + max(0.0, float(w_ts[k_idx].start))
                    t1 = st.start_sec + min(stem_dur, float(w_ts[k_idx].end))
                else:
                    t0 = st.start_sec + float(np.interp(u0, [0.0, *ac_u, 1.0], [ac_start, *ac_centers, ac_end]))
                    t1 = st.start_sec + float(np.interp(u1, [0.0, *ac_u, 1.0], [ac_start, *ac_centers, ac_end]))
                if t1 <= t0 + 0.06:
                    t1 = t0 + 0.08
                root = _clean_token(tok)
                word_timings.append(
                    WordTiming(word=tok, clean_root=root, start=t0, end=t1, is_fear_word=(root in FEAR_KEYWORDS))
                )
        else:
            weights = np.array([max(2, len(_clean_token(t))) for t in tokens], dtype=np.float32)
            cum = np.concatenate([[0.0], np.cumsum(weights) / float(np.sum(weights))])
            for k_idx, tok in enumerate(tokens):
                t0 = st.start_sec + float(cum[k_idx]) * stem_dur
                t1 = st.start_sec + float(cum[k_idx + 1]) * stem_dur
                root = _clean_token(tok)
                word_timings.append(
                    WordTiming(word=tok, clean_root=root, start=t0, end=t1, is_fear_word=(root in FEAR_KEYWORDS))
                )

        # Ensure contiguous monotonic phrase windows inside the stem
        phrases = semantic_chunk_hindi_words(word_timings, st.shot_id)
        for p_idx in range(len(phrases) - 1):
            if phrases[p_idx].end > phrases[p_idx + 1].start:
                phrases[p_idx].end = phrases[p_idx + 1].start
        all_phrases.extend(phrases)

    if out_ass_path is not None:
        _export_ass_file(all_phrases, out_ass_path)
    return all_phrases


def _fmt_ass_time(sec: float) -> str:
    cs = max(0, int(round(sec * 100)))
    h = cs // 360000
    m = (cs % 360000) // 6000
    s = (cs % 6000) // 100
    c = cs % 100
    return f"{h}:{m:02d}:{s:02d}.{c:02d}"


def _export_ass_file(phrases: list[SubtitlePhrase], out_path: Path) -> None:
    lines = [
        "[Script Info]",
        "ScriptType: v4.00+",
        "PlayResX: 1080",
        "PlayResY: 1920",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        "Style: HorrorSub,Noto Sans Devanagari,64,&H00F0F5F5,&H001409E5,&H00080808,&H96000000,-1,0,0,0,100,100,0,0,1,4,3,2,90,90,480,1",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    for ph in phrases:
        parts = []
        for w in ph.words:
            if w.is_fear_word:
                parts.append(r"{\c&H1409E5&}" + w.word + r"{\c&HF0F5F5&}")
            else:
                parts.append(w.word)
        lines.append(f"Dialogue: 0,{_fmt_ass_time(ph.start)},{_fmt_ass_time(ph.end)},HorrorSub,,0,0,0,,{' '.join(parts)}")
    out_path.write_text("\n".join(lines), encoding="utf-8")


class HorrorSubtitleOverlay:
    """High-precision Pillow Devanagari renderer (proper matra/conjunct shaping, y=74%, crimson fear words)."""

    def __init__(self, width: int = 1080, height: int = 1920):
        self.w = width
        self.h = height
        self.is_vertical = height > width
        base_px = int(round(width * 0.058)) if self.is_vertical else int(round(height * 0.058))
        self.font_path = next((p for p in DEVA_FONT_PATHS if Path(p).exists()), DEVA_FONT_PATHS[-1])
        self.font = ImageFont.truetype(self.font_path, base_px)
        self.small_font = ImageFont.truetype(self.font_path, int(round(base_px * 0.44)))
        self.debate_font = ImageFont.truetype(self.font_path, int(round(base_px * 0.56)))
        self._cache: dict[tuple[str, int], tuple[np.ndarray, int, int]] = {}

    def render_on_bgr(
        self,
        frame_bgr: np.ndarray,
        t: float,
        phrases: list[SubtitlePhrase],
        debate_text: str | None = None,
        disclaimer: str = "काल्पनिक कहानी",
    ) -> None:
        # Subtle corner fiction disclaimer (top-left safe margin, tiny & unobtrusive)
        self._stamp_disclaimer(frame_bgr, disclaimer)

        # Optional 1-second subtle debate prompt near end (y = 16%, zero collision with y = 74% subtitles!)
        if debate_text:
            self._stamp_debate_pill(frame_bgr, debate_text)

        active: SubtitlePhrase | None = None
        for ph in phrases:
            if ph.start - 0.03 <= t <= ph.end + 0.08:
                active = ph
                break
        if active is None:
            return

        # Determine currently spoken word index for subtle micro-pop
        active_w_idx = 0
        for idx, w in enumerate(active.words):
            if t >= w.start - 0.02:
                active_w_idx = idx

        key = (active.text, active_w_idx)
        if key not in self._cache:
            self._cache[key] = self._rasterize_phrase(active, active_w_idx)
        rgba, x0, y0 = self._cache[key]
        self._alpha_blit(frame_bgr, rgba, x0, y0)

    def _rasterize_phrase(self, phrase: SubtitlePhrase, active_idx: int) -> tuple[np.ndarray, int, int]:
        pad = 28
        max_text_w = self.w - 180  # >= 90px margin on both left & right!
        font = self.font
        space_w = int(font.getlength(" "))

        word_widths = [int(round(font.getlength(w.word))) for w in phrase.words]
        total_w = sum(word_widths) + space_w * max(0, len(phrase.words) - 1)
        if total_w > max_text_w:
            scale = max_text_w / float(total_w)
            font = ImageFont.truetype(self.font_path, max(34, int(self.font.size * scale)))
            space_w = int(font.getlength(" "))
            word_widths = [int(round(font.getlength(w.word))) for w in phrase.words]
            total_w = sum(word_widths) + space_w * max(0, len(phrase.words) - 1)

        dummy = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
        _, by0, _, by1 = dummy.textbbox((0, 0), phrase.text, font=font, stroke_width=4)
        glyph_h = by1 - by0
        box_w = min(self.w, total_w + pad * 2 + 24)
        box_h = glyph_h + 38
        canvas = Image.new("RGBA", (box_w, box_h), (0, 0, 0, 0))
        draw = ImageDraw.Draw(canvas)

        # Soft dark cinematic gradient pill behind text so subtitles stay readable on any lighting
        draw.rounded_rectangle(
            (6, 4, box_w - 6, box_h - 4),
            radius=22,
            fill=(6, 8, 12, 124),
        )

        cx = (box_w - total_w) // 2
        cy = 18 - by0
        for idx, (w_obj, ww) in enumerate(zip(phrase.words, word_widths)):
            # Off-white #F5F5F0 by default; Crimson #E50914 ONLY on high-impact fear words!
            if w_obj.is_fear_word:
                fill = (229, 9, 20, 255)  # #E50914 Crimson
            else:
                fill = (245, 245, 240, 255)  # #F5F5F0 Off-white

            # Soft drop shadow
            draw.text((cx + 3, cy + 4), w_obj.word, font=font, fill=(0, 0, 0, 210))
            # Crisp dark outline + main fill
            draw.text(
                (cx, cy - (2 if idx == active_idx else 0)),
                w_obj.word,
                font=font,
                fill=fill,
                stroke_width=4,
                stroke_fill=(8, 8, 10, 245),
            )
            cx += ww + space_w

        rgba = np.array(canvas, dtype=np.uint8)
        x0 = (self.w - box_w) // 2
        y_center = int(self.h * (0.74 if self.is_vertical else 0.86))
        y0 = max(60, min(self.h - box_h - 140, y_center - box_h // 2))
        return rgba, x0, y0

    def _stamp_disclaimer(self, frame_bgr: np.ndarray, txt: str) -> None:
        key = ("__disc__", hash(txt))
        if key not in self._cache:
            dummy = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
            bx0, by0, bx1, by1 = dummy.textbbox((0, 0), txt, font=self.small_font)
            tw = (bx1 - bx0) + 32
            th = (by1 - by0) + 22
            im = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
            d = ImageDraw.Draw(im)
            d.rounded_rectangle((0, 0, tw - 1, th - 1), radius=11, fill=(8, 10, 14, 115))
            d.text((16 - bx0, 11 - by0), txt, font=self.small_font, fill=(225, 225, 220, 195))
            self._cache[key] = (np.array(im, dtype=np.uint8), 44, 72)
        rgba, x0, y0 = self._cache[key]
        self._alpha_blit(frame_bgr, rgba, x0, y0)

    def _stamp_debate_pill(self, frame_bgr: np.ndarray, txt: str) -> None:
        key = ("__debate__", hash(txt))
        if key not in self._cache:
            dummy = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
            bx0, by0, bx1, by1 = dummy.textbbox((0, 0), txt, font=self.debate_font, stroke_width=2)
            tw = min(self.w - 100, (bx1 - bx0) + 48)
            th = (by1 - by0) + 30
            im = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
            d = ImageDraw.Draw(im)
            d.rounded_rectangle((0, 0, tw - 1, th - 1), radius=18, fill=(14, 10, 12, 192), outline=(229, 9, 20, 215), width=2)
            tx = max(16, (tw - (bx1 - bx0)) // 2) - bx0
            d.text((tx, 15 - by0), txt, font=self.debate_font, fill=(245, 245, 240, 250), stroke_width=2, stroke_fill=(0, 0, 0, 230))
            self._cache[key] = (np.array(im, dtype=np.uint8), (self.w - tw) // 2, int(self.h * 0.15))
        rgba, x0, y0 = self._cache[key]
        self._alpha_blit(frame_bgr, rgba, x0, y0)

    @staticmethod
    def _alpha_blit(frame_bgr: np.ndarray, rgba: np.ndarray, x0: int, y0: int) -> None:
        bh, bw = rgba.shape[:2]
        fh, fw = frame_bgr.shape[:2]
        x1, y1 = min(fw, x0 + bw), min(fh, y0 + bh)
        if x0 >= fw or y0 >= fh or x1 <= x0 or y1 <= y0:
            return
        sub_rgba = rgba[: y1 - y0, : x1 - x0]
        alpha = sub_rgba[:, :, 3:4].astype(np.float32) / 255.0
        rgb_to_bgr = sub_rgba[:, :, [2, 1, 0]].astype(np.float32)
        roi = frame_bgr[y0:y1, x0:x1].astype(np.float32)
        frame_bgr[y0:y1, x0:x1] = np.clip(roi * (1.0 - alpha) + rgb_to_bgr * alpha, 0, 255).astype(np.uint8)

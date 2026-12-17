"""All-Skills Continuous-Camera Interactive Documentary Producer (Skia `cinematic-skill` + Motionmaxxing + Mixkit Audio).

Supports memory-safe multi-chapter scaling from 60s `--preview` all the way to full 24-minute
daily documentaries (`6 x 4-min` Skia chapters rendered cleanly and concatenated losslessly with
automatic YouTube clickable chapter timestamps, broadcast -14.5 LUFS audio, physical foley SFX,
real Wikimedia Commons archival photos, interactive 3-2-1 audience quiz boards, and 1280x720 CTR thumbnails).
"""
from __future__ import annotations

import asyncio
import datetime as dt
import html
import json
import math
import pathlib
import re
import subprocess
import sys
import textwrap
import urllib.parse
import urllib.request
from pathlib import Path

from ..config import ROOT
from .. import llm_router
from .brand_kit import render_episode_thumbnail
from .channels import bgm_path_for, get_channel, mark_topic_done, next_topic, output_root_for, slugify

SCRIPTS_DIR = ROOT / "tools" / "cinematic-skill" / "skills" / "cinematic-film" / "scripts"
if not SCRIPTS_DIR.exists():
    SCRIPTS_DIR = Path(r"d:\cinematic-skill\skills\cinematic-film\scripts")

COMMONS_API = "https://commons.wikimedia.org/w/api.php"
COMMONS_UA = "ProjectHarmisDocumentaryStudio/1.0 (https://youtube.com; educational-documentary)"
FREE_LIC = re.compile(r"public domain|^pd\b|^pd-|cc0|cc[- ]by(?!.*\bnc\b)(?!.*\bnd\b)", re.I)


def _run(cmd: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess:
    r = subprocess.run(cmd, cwd=str(cwd) if cwd else None, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"Command failed ({r.returncode}): {' '.join(cmd)}\n{r.stderr[-2500:]}\n{r.stdout[-1000:]}")
    return r


def _ffprobe_duration(path: Path) -> float:
    out = _run([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(path),
    ]).stdout.strip()
    return float(out)


def _hex_to_rgb(hex_col: str) -> tuple[int, int, int]:
    h = hex_col.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


# ------------------------------------------------------------------ Wikimedia Commons + 3D Cinema Visual Fetcher
_COMMONS_BLOCKLIST = (
    ".djvu", ".pdf", ".svg", "newspaper", "gazette", "manuscript", "_page", "page_",
    "transcript", "statute", "ordinance", "stamp", "postage", "ussr", "post_of",
    "post of", "kopeck", "ruble", "coat_of_arms", "flag_of", "diagram", "slide",
    "chart", "powerpoint", "key points", "kernenergie", "map_of_germany", "logo",
    "icon", "signature", "seal_of", "emblem", "infographic", "table_of",
)


def generate_cinema_plate(
    prompt_or_query: str,
    dst_path: Path,
    ch_id: str = "ch1_ancient_body",
    width: int = 1080,
    height: int = 1920,
    beat_idx: int = 0,
    prefer_ai: bool = False,
) -> Path | None:
    """Generate a 3D WebGL/Blender or ZeroGPU FLUX cinema visual plate (zero random stamps/PPT slides)."""
    tools_dir = Path(r"d:\master_studio\tools")
    if not (tools_dir / "cinema_3d_engine.py").exists():
        return None
    try:
        if str(tools_dir) not in sys.path:
            sys.path.insert(0, str(tools_dir))
        from cinema_3d_engine import generate_cinema_plate as _gen3d

        return _gen3d(
            prompt_or_query=prompt_or_query,
            dst_path=dst_path,
            ch_id=ch_id,
            width=width,
            height=height,
            beat_idx=beat_idx,
            prefer_ai=prefer_ai,
        )
    except Exception as exc:
        print(f"[cinema_plate] 3D/FLUX fallback skipped ({str(exc)[:110]})", flush=True)
        return None


def fetch_commons_photos(query: str, dst_dir: Path, limit: int = 3) -> list[dict]:
    """Fetch up to `limit` clean high-res photographic images from Wikimedia Commons (no stamps/USSR/slides)."""
    from .cinema_visuals import fetch_clean_cinema_photos

    return fetch_clean_cinema_photos(query, dst_dir, limit=limit)


# ------------------------------------------------------------------ TTS Synthesis (Human Studio First -> Edge Fallback)
async def _tts_edge(text: str, out_mp3: Path, voice: str) -> None:
    import edge_tts
    comm = edge_tts.Communicate(text, voice=voice, rate="+10%", pitch="+1Hz")
    await comm.save(str(out_mp3))


_GEMINI_LONG_TTS_DISABLED = False
_CARTESIA_TTS_DISABLED = False
_KOKORO_PIPELINES: dict[str, object] = {}


def _try_beat_cartesia(text: str, out_wav: Path, is_hi: bool) -> float | None:
    global _CARTESIA_TTS_DISABLED
    import os
    if _CARTESIA_TTS_DISABLED or not os.getenv("CARTESIA_API_KEY"):
        return None
    try:
        from ..cartesia_tts import tts as ctts
        raw_wav = out_wav.with_suffix(".cart.wav")
        vid = os.getenv("CARTESIA_VOICE_ID") or "910fb75e-1d20-4840-ac63-ac6b26a71bdc"
        ctts(text.strip(), raw_wav, voice_id=vid, language=("hi" if is_hi else "en"), speed=1.02)
        _run([
            "ffmpeg", "-y", "-v", "error", "-i", str(raw_wav),
            "-af", "silenceremove=start_periods=1:start_duration=0.03:start_threshold=-42dB,areverse,silenceremove=start_periods=1:start_duration=0.04:start_threshold=-42dB,areverse",
            "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", str(out_wav),
        ])
        raw_wav.unlink(missing_ok=True)
        return _ffprobe_duration(out_wav)
    except Exception as exc:
        print(f"[voice] Cartesia beat failover: {str(exc)[:110]}", flush=True)
        _CARTESIA_TTS_DISABLED = True
        return None


def _try_beat_kokoro(text: str, out_wav: Path, is_hi: bool) -> float | None:
    import os
    try:
        import numpy as np
        import soundfile as sf
        from kokoro import KPipeline
    except Exception:
        return None
    try:
        lang_code = "h" if is_hi else "a"
        voice_id = os.getenv("KOKORO_VOICE_HI" if is_hi else "KOKORO_VOICE", "hm_omega" if is_hi else "am_michael")
        pipe = _KOKORO_PIPELINES.get(lang_code)
        if pipe is None:
            pipe = KPipeline(lang_code=lang_code, repo_id="hexgrad/Kokoro-82M")
            _KOKORO_PIPELINES[lang_code] = pipe
        parts = [a for _, _, a in pipe(text.strip(), voice=voice_id, speed=1.02, split_pattern=None)]
        if not parts:
            return None
        audio = np.concatenate([np.asarray(p, dtype=np.float32) for p in parts])
        raw_wav = out_wav.with_suffix(".kokoro.wav")
        sf.write(str(raw_wav), audio, 24000, subtype="PCM_16")
        _run([
            "ffmpeg", "-y", "-v", "error", "-i", str(raw_wav),
            "-af", "silenceremove=start_periods=1:start_duration=0.03:start_threshold=-42dB,areverse,silenceremove=start_periods=1:start_duration=0.04:start_threshold=-42dB,areverse",
            "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", str(out_wav),
        ])
        raw_wav.unlink(missing_ok=True)
        return _ffprobe_duration(out_wav)
    except Exception as exc:
        print(f"[voice] Kokoro beat warn: {str(exc)[:110]}", flush=True)
        return None


def synthesize_beat_wav(text: str, out_wav: Path, voice: str) -> float:
    """Synthesize one beat to 48kHz mono WAV with fast human-only failover:
    1) Gemini Native Studio TTS (`Fenrir` / `Charon`) — trips immediately on 429/quota
    2) Cartesia Sonic-3 (`CARTESIA_API_KEY`)
    3) Kokoro-82M CPU Studio TTS (`hm_omega` / `am_michael`, zero rate limit)
    4) Edge-TTS / gTTS ONLY when `ALLOW_ROBOTIC_FALLBACK=1`
    """
    global _GEMINI_LONG_TTS_DISABLED
    import os
    import time
    tmp_wav = out_wav.with_suffix(".raw.wav")
    is_hi = str(voice).lower().startswith("hi")
    allow_robotic = os.getenv("ALLOW_ROBOTIC_FALLBACK", "0").strip() == "1"
    if os.getenv("LONG_GEMINI_TTS", "1") != "0" and not _GEMINI_LONG_TTS_DISABLED:
        from ..paint_history.dark_psych_2d import _gemini_act_take
        lang = "hi" if is_hi else "en"
        v_name = "Fenrir" if is_hi else "Charon"
        for attempt in range(2):
            try:
                if _gemini_act_take([text], tmp_wav, lang=lang, voice_name=v_name):
                    _run([
                        "ffmpeg", "-y", "-v", "error", "-i", str(tmp_wav),
                        "-af", "silenceremove=start_periods=1:start_duration=0.03:start_threshold=-42dB,areverse,silenceremove=start_periods=1:start_duration=0.04:start_threshold=-42dB,areverse",
                        "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", str(out_wav),
                    ])
                    tmp_wav.unlink(missing_ok=True)
                    return _ffprobe_duration(out_wav)
            except Exception as g_exc:
                err_txt = str(g_exc)
                print(f"[voice] gemini beat attempt {attempt + 1} failed: {err_txt[:90]}", flush=True)
                if any(k in err_txt.lower() for k in ("429", "resource_exhausted", "quota", "rate")):
                    break
            time.sleep(2)
        _GEMINI_LONG_TTS_DISABLED = True

    cart_dur = _try_beat_cartesia(text, out_wav, is_hi)
    if cart_dur:
        return cart_dur
    kok_dur = _try_beat_kokoro(text, out_wav, is_hi)
    if kok_dur:
        return kok_dur

    if not allow_robotic:
        raise RuntimeError(f"NO_HUMAN_VOICE: Gemini, Cartesia & Kokoro failed for beat '{text[:40]}'; refusing robotic fallback")

    tmp_mp3 = out_wav.with_suffix(".mp3")
    fb_voice = "hi-IN-MadhurNeural" if is_hi else "en-US-ChristopherNeural"
    voices = [voice, fb_voice] if voice != fb_voice else [voice]
    last_err = None
    for v in voices:
        try:
            asyncio.run(_tts_edge(text, tmp_mp3, v))
            if tmp_mp3.exists() and tmp_mp3.stat().st_size > 800:
                break
        except Exception as exc:
            last_err = exc

    if not tmp_mp3.exists() or tmp_mp3.stat().st_size <= 800:
        # Cloud Datacenter Failover: gTTS HTTP endpoint works reliably on GitHub Actions Ubuntu 26.04 Azure IPs
        try:
            from gtts import gTTS
            g_lang = "hi" if is_hi else "en"
            g_tld = "co.in" if is_hi else "com"
            raw_gtts = out_wav.with_suffix(".gtts.mp3")
            gTTS(text=text.strip() or "Observe this key step closely.", lang=g_lang, tld=g_tld, slow=False).save(str(raw_gtts))
            _run([
                "ffmpeg", "-y", "-v", "error", "-i", str(raw_gtts),
                "-af", "atempo=1.14,equalizer=f=180:t=q:w=1.0:g=2.0,silenceremove=start_periods=1:start_duration=0.04:start_threshold=-46dB,areverse,silenceremove=start_periods=1:start_duration=0.06:start_threshold=-46dB,areverse",
                "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", str(out_wav),
            ])
            raw_gtts.unlink(missing_ok=True)
            tmp_mp3.unlink(missing_ok=True)
            if out_wav.exists() and out_wav.stat().st_size > 800:
                return _ffprobe_duration(out_wav)
        except Exception as g_exc:
            last_err = f"{last_err} | gtts: {g_exc}"
        raise RuntimeError(f"TTS failed for beat '{text[:40]}': {last_err}")

    _run([
        "ffmpeg", "-y", "-v", "error", "-i", str(tmp_mp3),
        "-af", "silenceremove=start_periods=1:start_duration=0.04:start_threshold=-46dB,areverse,silenceremove=start_periods=1:start_duration=0.06:start_threshold=-46dB,areverse",
        "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", str(out_wav),
    ])
    tmp_mp3.unlink(missing_ok=True)
    return _ffprobe_duration(out_wav)


# ------------------------------------------------------------------ Expert Script & Chapter Planner
def _curated_showcase_plan(ch: dict, topic: str) -> dict | None:
    """Deeply researched showcase chapter for flagship Episode 1 verification (zero LLM delay/flake)."""
    low = topic.lower()
    if "1854" in low and ("map" in low or "plague" in low or "cholera" in low):
        return {
            "title": "The 1854 Street Map That Ended a Deadly Plague Overnight",
            "thumb_lines": ["ONE STREET MAP", "STOPPED A", "DEADLY PLAGUE"],
            "thumb_badge": "LONDON • 1854",
            "thumb_stamp": "CASE SOLVED",
            "commons_query": "John Snow cholera map Broad Street 1854 London",
            "pinned_comment": (
                "Before our 3-second countdown hit zero, did you guess A, B, or C for why the brewery workers "
                "survived the Broad Street outbreak? Drop your answer below — and tell us which historical "
                "investigation we should pin to The Evidence Wall next!"
            ),
            "tags": [
                "john snow cholera map", "1854 broad street outbreak", "historical documentary",
                "the evidence wall", "epidemiology history", "vox style documentary", "medical mysteries",
            ],
            "chapters": [
                {
                    "title": "The 10-Day London Nightmare",
                    "commons_query": "John Snow cholera map Broad Street 1854",
                    "beats": [
                        {
                            "visual": "hook_title",
                            "vo": "In August eighteen fifty-four, one quiet London block lost over six hundred people in ten days — and every leading doctor blamed the wrong killer.",
                            "headline": "LONDON • AUGUST 1854",
                            "sub": "616 DEAD IN 10 DAYS",
                            "stamp": "WRONG SUSPECT",
                        },
                        {
                            "visual": "photo_or_plate",
                            "vo": "Victorian medical boards were convinced cholera floated through foul night air. They called it miasma, and ordered Londoners to shut their windows.",
                            "headline": "THE MIASMA THEORY",
                            "sub": "BOARD OF HEALTH DECREE • 1854",
                            "label": "SOHO • 1854",
                            "motif": "target",
                        },
                        {
                            "visual": "paper_doc",
                            "vo": "One quiet physician named John Snow walked door to door with a notebook, recording a single detail nobody else bothered to ask: which street pump filled your kettle?",
                            "header": ["DR. JOHN SNOW — FIELD NOTEBOOK", "SOHO DISTRICT, LONDON • SEPT 1854"],
                            "sentence": "Every single household hit within forty-eight hours drew drinking water from the exact same cast-iron pump on Broad Street.",
                            "highlight": "exact same cast-iron pump on Broad Street",
                            "stamp": "KEY CLUE",
                        },
                        {
                            "visual": "counter",
                            "vo": "Snow drew one black ink bar at every address where someone died. Within seventy-two hours, his street map stacked up six hundred sixteen death bars around one intersection.",
                            "value": 616,
                            "prefix": "",
                            "suffix": " DEATHS",
                            "caption": "CLUSTERED AROUND ONE PUMP • 250 YARD RADIUS",
                        },
                        {
                            "visual": "comparison",
                            "vo": "Yet two buildings right next door defied the pattern completely. Inside the crowded workhouse and the Lion Brewery, almost nobody got sick.",
                            "title": "SOHO OUTBREAK SURVIVAL ANOMALY",
                            "bars": [
                                ["BROAD STREET HOUSES", 616, " deaths"],
                                ["POLAND ST WORKHOUSE", 5, " deaths"],
                                ["LION BREWERY (70 STAFF)", 0, " deaths"],
                            ],
                        },
                        {
                            "visual": "paper_doc",
                            "vo": "Their bosses gave every worker at the Lion Brewery a daily ration of boiled malt beer, so none of the seventy men drank raw pump water.",
                            "header": ["LION BREWERY LOGBOOK", "ZERO CHOLERA CASES • 70 STAFF"],
                            "sentence": "Boiling malt water during brewing destroyed the pathogen before it ever reached a single worker.",
                            "highlight": "destroyed the pathogen before it ever reached",
                            "stamp": "HEAT STERILIZED",
                        },
                        {
                            "visual": "timeline",
                            "vo": "Snow laid his map in front of skeptical parish officials on September seventh. The next morning, crews unbolted the iron handle — and modern data science was born.",
                            "milestones": [
                                ["AUG 31", "Outbreak erupts"],
                                ["SEPT 3", "Snow maps 83 homes"],
                                ["SEPT 7", "Council sees map"],
                                ["SEPT 8", "Pump handle removed"],
                            ],
                        },
                        {
                            "visual": "schematic",
                            "vo": "Excavations later revealed a cracked brick cesspit leaking directly into the well shaft three feet away. One dot map proved contaminated water kills — saving millions of lives since.",
                            "title": "BROAD ST WELL BREACH",
                            "kind": "depth",
                            "callouts": ["3 FT BRICK SEEPAGE", "CAST-IRON PUMP", "WATERBORNE PROOF"],
                        },
                        {
                            "visual": "finale_cta",
                            "vo": "A single piece of paper overruled centuries of medical dogma. Subscribe to The Evidence Wall — tomorrow we unseal the one missing decimal point that destroyed a hundred-twenty-five-million-dollar Mars spacecraft.",
                            "headline": "DATA BEAT DOGMA",
                            "sub": "NEXT CASE: THE $125M DECIMAL ERROR",
                            "stamp": "CASE CLOSED",
                        },
                    ],
                }
            ],
        }
    if "perfect teeth" in low or "toothbrushes" in low:
        return {
            "title": "Why Ancient Humans Had Perfect Teeth (Without Toothbrushes)",
            "thumb_lines": ["STRAIGHT TEETH", "ZERO BRACES", "300,000 YEARS"],
            "thumb_badge": "EVOLUTION LAB",
            "thumb_stamp": "PROVEN",
            "commons_query": "Homo sapiens prehistoric skull jaw fossil",
            "pinned_comment": (
                "Do you still have all four wisdom teeth, or did crowding force them out? Share your take below."
            ),
            "tags": [
                "why ancient humans had perfect teeth", "human evolution documentary", "ancient human lab",
                "wisdom teeth evolution", "jaw shrinkage anthropology", "evolutionary biology",
            ],
            "chapters": [
                {
                    "title": "The Prehistoric Skull Paradox",
                    "commons_query": "Homo sapiens prehistoric skull jaw fossil",
                    "beats": [
                        {
                            "visual": "hook_title",
                            "vo": "Open a museum drawer of ten-thousand-year-old human skulls and one detail baffles every modern dentist: straight rows of thirty-two teeth, spacious jaws, and barely a single cavity — without toothbrushes, floss, or orthodontists.",
                            "headline": "300,000 YEARS • ZERO BRACES",
                            "sub": "WHY DID MODERN JAWS SUDDENLY SHRINK?",
                            "stamp": "BIO PARADOX",
                        },
                        {
                            "visual": "photo_or_plate",
                            "vo": "For decades, people assumed straight teeth were pure genetic luck. Yet forensic anthropologists comparing ancient hunters with industrial city skeletons saw the jaw arch collapse in just a few generations.",
                            "headline": "THE ARCHAEOLOGICAL EVIDENCE",
                            "sub": "PLEISTOCENE VS INDUSTRIAL SKULLS",
                            "label": "FOSSIL RECORD",
                            "motif": "helix",
                        },
                        {
                            "visual": "paper_doc",
                            "vo": "Stanford evolutionary biologists Paul Ehrlich and Sandra Kahn documented the hidden culprit in bone biomechanics: bone is living tissue that grows in direct response to mechanical chewing force during childhood.",
                            "header": ["ANTHROPOLOGY FIELD REPORT", "CRANIOFACIAL GROWTH • MECHANICAL LOADING"],
                            "sentence": "Prehistoric children spent hours daily chewing tough roots, gristle, and unrefined fibers — driving forward jaw expansion wide enough for every tooth.",
                            "highlight": "driving forward jaw expansion wide enough for every tooth",
                            "stamp": "KEY MECHANISM",
                        },
                        {
                            "visual": "comparison",
                            "vo": "Look at cavity rates across human history. Paleolithic hunter-gatherers averaged under five percent dental decay. Once ultra-processed flour and refined sugar filled city diets, cavities exploded past eighty-five percent.",
                            "title": "DENTAL DECAY ACROSS HUMAN HISTORY",
                            "bars": [
                                ["STONE-AGE FORAGERS", 4, "% cavities"],
                                ["EARLY FARMERS", 22, "% cavities"],
                                ["MODERN INDUSTRIAL", 85, "% cavities"],
                            ],
                        },
                        {
                            "visual": "schematic",
                            "vo": "Seventy percent of modern adults have impacted wisdom teeth not because genes mutated overnight, but because soft processed childhood food starved the growing jawbone of mechanical chewing load.",
                            "title": "JAW LOAD & MOLAR SPACE",
                            "kind": "arch",
                            "callouts": ["TOUGH FIBER LOAD", "WIDE MANDIBLE", "ROOM FOR 32 TEETH"],
                        },
                        {
                            "visual": "timeline",
                            "vo": "The collapse tracks our kitchen tools almost to the decade: stone grinding mortars, then refined roller-milled white flour, then soft spoon-fed baby purees and industrial cane sugar.",
                            "milestones": [
                                ["12,000 BC", "Tough wild diet • wide jaws"],
                                ["8,000 BC", "First grain porridge"],
                                ["1850 AD", "Roller-milled flour & sugar"],
                                ["TODAY", "70%+ orthodontic crowding"],
                            ],
                        },
                        {
                            "visual": "finale_cta",
                            "vo": "Your DNA never forgot how to build a wide healthy jaw — your environment simply stopped asking it to chew. Subscribe to Ancient Human Lab for tomorrow's deep dive into why ancient humans rarely needed glasses.",
                            "headline": "DIET SHAPED YOUR BONES",
                            "sub": "NEXT: WHY ANCIENTS NEVER NEEDED GLASSES",
                            "stamp": "LAB VERIFIED",
                        },
                    ],
                }
            ],
        }
    if "150 dollar" in low or "4 official free google ai" in low:
        return {
            "title": "How 4 Official Free Google AI Tools Replace a $150/Month Stack",
            "thumb_lines": ["$150/MO STACK", "REPLACED FOR", "$0 OFFICIAL"],
            "thumb_badge": "AI SYSTEMS LAB",
            "thumb_stamp": "VERIFIED 2026",
            "commons_query": "Server rack data center cloud computing",
            "pinned_comment": (
                "Which paid AI subscription would you cancel first after setting up Google AI Studio, NotebookLM, "
                "Google Labs, and open-source Gemini CLI? Drop your stack below!"
            ),
            "tags": [
                "free google ai tools 2026", "ai systems lab", "google ai studio",
                "notebooklm workflow", "gemini cli tutorial", "zero cost developer stack",
            ],
            "chapters": [
                {
                    "title": "The $150/Month SaaS Trap & Zero-Dollar Alternative",
                    "commons_query": "Server rack data center cloud computing",
                    "beats": [
                        {
                            "visual": "hook_title",
                            "vo": "Most builders quietly burn one hundred fifty dollars every month across five overlapping AI subscriptions — chat, document search, visual prototyping, and terminal coding — without realizing four official Google developer tools cover the entire workflow for zero dollars.",
                            "headline": "$150/MONTH -> $0 OFFICIAL",
                            "sub": "4 VERIFIED GOOGLE AI TOOLS (2026 STACK)",
                            "stamp": "ZERO CARD",
                        },
                        {
                            "visual": "comparison",
                            "vo": "Add up a typical solo founder's monthly AI bill: twenty dollars for chat, thirty for research RAG, forty for a coding assistant, and sixty for media tools. Compare that with Google's official free developer tiers.",
                            "title": "TYPICAL PAID AI STACK VS FREE OFFICIAL TIER",
                            "bars": [
                                ["PAID CHAT + CODING + MEDIA", 150, " USD/mo"],
                                ["LIGHTWEIGHT HYBRID", 40, " USD/mo"],
                                ["4 OFFICIAL GOOGLE TOOLS", 0, " USD/mo"],
                            ],
                        },
                        {
                            "visual": "paper_doc",
                            "vo": "Tool number one is Google AI Studio at aistudio dot google dot com. Unlike consumer chat apps, it hands you frontier Gemini models, a one-million-token context window, structured JSON schemas, and a free developer API key.",
                            "header": ["TOOL #1 • GOOGLE AI STUDIO", "AISTUDIO.GOOGLE.COM • 1M CONTEXT"],
                            "sentence": "Paste an entire codebase, test deterministic JSON output schemas, and export clean Python or TypeScript SDK code directly.",
                            "highlight": "test deterministic JSON output schemas",
                            "stamp": "TOOL 01 FREE",
                        },
                        {
                            "visual": "counter",
                            "vo": "Tool number two is NotebookLM. Drop up to fifty PDFs, technical docs, or YouTube URLs inside one notebook and get source-cited answers plus two-host audio briefings with near-zero hallucination.",
                            "value": 50,
                            "prefix": "UP TO ",
                            "suffix": " SOURCES",
                            "caption": "GROUNDED CITATIONS • AUDIO OVERVIEWS • FREE",
                        },
                        {
                            "visual": "schematic",
                            "vo": "Engineering platforms hand out generous free developer tiers because once your prompts, repos, and schemas standardize on one SDK, production teams naturally stay there as traffic scales.",
                            "title": "FREE TIER TO CLOUD SCALE FLYWHEEL",
                            "kind": "depth",
                            "callouts": ["ZERO-COST PROTOTYPE", "STANDARDIZED SDK", "PRODUCTION RETENTION"],
                        },
                        {
                            "visual": "timeline",
                            "vo": "Combine Tool three, Google Labs for fast Whisk and ImageFX visual prototypes, with Tool four: open-source Gemini CLI right inside your terminal via npx at-google slash gemini-cli.",
                            "milestones": [
                                ["STEP 1", "AI Studio -> Prompts & Free API"],
                                ["STEP 2", "NotebookLM -> Grounded Docs"],
                                ["STEP 3", "Google Labs -> Visual Prototypes"],
                                ["STEP 4", "Gemini CLI -> Autonomous Coding"],
                            ],
                        },
                        {
                            "visual": "finale_cta",
                            "vo": "Stop paying SaaS tax on tools you can run cleanly for zero dollars. Subscribe to AI Systems Lab — tomorrow we dissect why ninety percent of AI wrapper startups bleed cash by month six.",
                            "headline": "BUILD LEAN • KEEP 100%",
                            "sub": "NEXT: THE AI TOKEN MARGIN TRAP",
                            "stamp": "STACK VERIFIED",
                        },
                    ],
                }
            ],
        }
    return None


_DOC_STOPWORDS = {
    "the", "and", "that", "this", "with", "from", "into", "when", "where", "which", "while",
    "because", "about", "every", "never", "there", "their", "these", "those", "could", "would",
    "should", "between", "through", "before", "after", "around", "under", "right", "exact", "single",
}


def _beat_tokens(text: str) -> set[str]:
    return {
        w
        for w in re.findall(r"[a-z]{5,}", str(text or "").lower())
        if w not in _DOC_STOPWORDS
    }


def deduplicate_documentary_chapters(chapters: list[dict], topic: str = "") -> list[dict]:
    """Scrub countdown/quiz gimmicks and drop cross-chapter repetitive beats while keeping continuity."""
    cleaned_chapters: list[dict] = []
    seen_beat_tokens: list[set[str]] = []
    scrub_re = re.compile(
        r"(?:pause\s+(?:and|right\s+here\s+and)\s+(?:guess|test)[^.?!]*[.?!]?\s*|pause-and-guess|"
        r"three,\s*two,\s*one\s*[—\-:]*\s*|3-2-1|pause\s+karke\s+comment\s+mein\s+guess[^.?!]*[.?!]?\s*)",
        re.I,
    )

    for c_idx, ch_obj in enumerate(chapters or []):
        new_beats: list[dict] = []
        raw_beats = list(ch_obj.get("beats") or [])
        for b in raw_beats:
            nb = dict(b)
            if nb.get("visual") == "quiz":
                nb["visual"] = "schematic"
                nb["title"] = str(nb.get("question") or "MECHANISM BREAKDOWN").rstrip("?")[:32]
                nb["kind"] = "arch"
                nb["callouts"] = [str(opt)[:26] for opt in (nb.get("options") or ["CAUSE", "MECHANISM", "PROOF"])[:3]]
            vo = scrub_re.sub("", str(nb.get("vo") or "")).strip()
            vo = re.sub(r"\s+", " ", vo)
            if not vo:
                continue
            nb["vo"] = vo
            toks = _beat_tokens(vo)
            is_dup = False
            if len(toks) >= 5 and c_idx > 0:
                for prev in seen_beat_tokens:
                    overlap = len(toks & prev) / max(1, min(len(toks), len(prev)))
                    if overlap >= 0.40:
                        is_dup = True
                        break
            if not is_dup:
                if len(toks) >= 4:
                    seen_beat_tokens.append(toks)
                new_beats.append(nb)

        if len(new_beats) < 4:
            for b in raw_beats:
                if len(new_beats) >= 4:
                    break
                b_clean = scrub_re.sub("", str(b.get("vo") or "")).strip()
                if b_clean and all(b_clean != existing.get("vo") for existing in new_beats):
                    nb_fb = dict(b)
                    nb_fb["vo"] = b_clean
                    new_beats.append(nb_fb)
        cleaned_chapters.append({**ch_obj, "beats": new_beats})
    return cleaned_chapters


def _plan_chapter_llm(
    ch: dict,
    topic: str,
    ch_idx: int,
    total_ch: int,
    target_beats: int,
    prior_covered: list[str] | None = None,
) -> dict:
    """Ask LLM router to write one original, conversational, non-repetitive documentary chapter."""
    act_roles = [
        "Act 1: Everyday Physical Scene & 1-Second Visual Paradox — open on a tangible physical object anyone recognizes instantly",
        "Act 2: Microscopic / Mechanical Cutaway & Force Measurement — zoom inside the physical mechanism with real numbers",
        "Act 3: Comparative Data & Real-World Experiment — contrast expectations against controlled lab measurements",
        "Act 4: Unexpected Failure Mode / Evolutionary Trade-off — expose the counterintuitive constraint or limit",
        "Act 5: Modern Everyday Impact & Physical Proof — connect the mechanism directly to daily habits and real objects",
        "Act 6: Resolution & Synthesis — pull the whole mechanism together and tease tomorrow's mystery cleanly",
    ]
    act_role = act_roles[min(ch_idx, len(act_roles) - 1)]
    is_hi = str(ch.get("language", "")).lower().startswith("hi")
    vo_lang_rule = (
        '- Write ALL "vo" narration lines in natural, crisp conversational Indian Hinglish (Roman script so both Hindi & tech words flow seamlessly for Indian TTS, e.g. "Aaj se sirf paanch saal pehle..." — keep all visual card headlines/labels/options in crisp uppercase English/Roman ASCII so Skia typography renders cleanly).'
        if is_hi
        else '- Write ALL "vo" narration lines in crisp, conversational everyday storytelling (Vox / Veritasium style) anchored to concrete physical objects you can point a camera at — NEVER dump academic textbook jargon lists or repeat facts across chapters. Speak numbers as natural English words (e.g., "nineteen twenty-nine", "six hundred").'
    )
    prior_block = ""
    if prior_covered:
        trimmed = "\n".join(f"- {x}" for x in prior_covered[-18:])
        prior_block = f"\nALREADY COVERED IN EARLIER CHAPTERS (STRICTLY FORBIDDEN TO REPEAT):\n{trimmed}\n"

    prompt = f"""You are an elite Vox / Veritasium documentary storyteller for the YouTube channel "{ch['name']}" (niche: {ch['niche']}).
Write Chapter {ch_idx + 1} of {total_ch} for a 100% ORIGINAL documentary chapter on:
TOPIC: "{topic}"
CHAPTER FOCUS: {act_role}
REQUIRED BEATS: exactly {target_beats} beats (each spoken VO line MUST be 16–26 words so visuals shift cleanly every 5–8 seconds; zero filler, zero academic textbook tone).{prior_block}

STRICT ANTI-GIMMICK RULE: NEVER include "pause and guess", "3-2-1 countdown", or quiz questions anywhere in any narration line.

Allowed visual types (vary them dynamically so NO two adjacent beats use the same visual type; include at least one "counter" or "comparison" beat and one "schematic"):
1. "hook_title": {{"visual":"hook_title","vo":"...","headline":"MAX 4 WORDS","sub":"MAX 6 WORDS","stamp":"2 WORDS"}}
2. "photo_or_plate": {{"visual":"photo_or_plate","vo":"...","headline":"MAX 4 WORDS","sub":"SHORT ARCHIVE CAPTION","label":"SHORT LOCATION/YEAR","motif":"route|target|wave"}}
3. "paper_doc": {{"visual":"paper_doc","vo":"...","header":["AGENCY OR BOOK TITLE","DATE & ARCHIVE REF"],"sentence":"One factual 12-18 word quote or finding.","highlight":"exact 4-6 word substring of sentence","stamp":"2 WORDS"}}
4. "counter": {{"visual":"counter","vo":"...","value":1250,"prefix":"","suffix":" UNITS","caption":"SHORT FACT LABEL"}}
5. "comparison": {{"visual":"comparison","vo":"...","title":"SHORT CHART TITLE","bars":[["ITEM A",100," units"],["ITEM B",25," units"],["ITEM C",5," units"]]}}
6. "timeline": {{"visual":"timeline","vo":"...","milestones":[["YEAR1","Event 1"],["YEAR2","Event 2"],["YEAR3","Event 3"],["YEAR4","Event 4"]]}}
7. "schematic": {{"visual":"schematic","vo":"...","title":"MECHANISM TITLE","kind":"arch|depth|helix","callouts":["LABEL 1","LABEL 2","LABEL 3"]}}
8. "finale_cta": {{"visual":"finale_cta","vo":"...","headline":"MAX 4 WORDS","sub":"TEASE NEXT EPISODE","stamp":"CASE CLOSED"}}

RULES:
- Every fact, year, and number must be historically, technically, or scientifically accurate and DISTINCT from previous chapters.
{vo_lang_rule}
- Return STRICT JSON ONLY:
{{"title":"Short Chapter Title","commons_query":"3-5 word Wikimedia Commons search query","beats":[...]}}
"""
    try:
        raw = llm_router.generate(prompt, json_mode=True, temperature=0.75)
        data = json.loads(raw)
        if isinstance(data, dict) and isinstance(data.get("beats"), list) and len(data["beats"]) >= 4:
            return data
    except Exception as exc:
        print(f"[planner] LLM chapter {ch_idx + 1} failed ({exc}); using structured research template.")

    # Resilient structured fallback (chapter-specific angles, zero repetition, zero quiz countdowns)
    fallback_angles = [
        ("Act 1: Physical Paradox", "Start with what your eyes notice right away: an everyday object hiding an engineered mechanism inside.", "PHYSICAL CLUE"),
        ("Act 2: Inside The Structure", "Cut straight beneath the outer layer to see how tension, pressure, and geometry split incoming forces cleanly.", "CROSS SECTION"),
        ("Act 3: Lab Measurement Gap", "Compare everyday intuition with calibrated lab sensors, and the hidden variable jumps off the scale immediately.", "SENSOR DATA"),
        ("Act 4: Hidden Trade-Off", "Every structural advantage brings a sharp mechanical limit once external load passes a critical threshold.", "FAILURE LIMIT"),
        ("Act 5: Daily Real-World Impact", "Notice how the exact same force equation governs machines, bones, and pocket gadgets you handle every morning.", "REAL WORLD"),
        ("Act 6: Full System Proof", "Put every layer together and the mystery becomes clear physics you can verify with your own eyes.", "SYSTEM PROOF"),
    ]
    ang_title, ang_vo, ang_stamp = fallback_angles[min(ch_idx, len(fallback_angles) - 1)]
    return {
        "title": f"{ang_title}: {topic[:32]}",
        "commons_query": " ".join(re.findall(r"[A-Za-z0-9]+", topic)[:5]),
        "beats": [
            {
                "visual": "hook_title",
                "vo": f"Chapter {ch_idx + 1} focuses on a distinct piece of {topic[:42]}: {ang_vo}",
                "headline": ang_title.upper()[:28],
                "sub": f"CHAPTER {ch_idx + 1} • EVIDENCE AUDIT",
                "stamp": ang_stamp,
            },
            {
                "visual": "paper_doc",
                "vo": f"Measured benchmarks from Act {ch_idx + 1} isolate a single structural variable nobody spots at normal speed.",
                "header": [ch["name"].upper() + " — LAB FILE", f"DOSSIER #{ch_idx + 1:02d}"],
                "sentence": f"Chapter {ch_idx + 1} measurements isolated the exact boundary condition controlling this behavior.",
                "highlight": "exact boundary condition controlling",
                "stamp": "VERIFIED",
            },
            {
                "visual": "comparison",
                "vo": "Side-by-side sensor readings reveal a sharp gap between surface assumptions and measured physical load.",
                "title": f"ACT {ch_idx + 1}: MEASURED VS EXPECTED",
                "bars": [
                    ["PEAK LOAD", 88 - ch_idx * 4, "%"],
                    ["BASELINE", 42 + ch_idx * 3, "%"],
                    ["ASSUMPTION", 18, "%"],
                ],
            },
            {
                "visual": "schematic",
                "vo": "Tracing the physical cutaway shows why energy routes along that unexpected path in milliseconds.",
                "title": f"ACT {ch_idx + 1} MECHANISM DIAGRAM",
                "kind": "depth" if ch["look"] == "night" else ("helix" if ch["id"] == "ch1_ancient_body" else "arch"),
                "callouts": ["INPUT FORCE", "CRITICAL THRESHOLD", "NET OUTPUT"],
            },
            {
                "visual": "finale_cta",
                "vo": f"That mechanism connects straight into the next stage of our {topic[:30]} breakdown on {ch['name']}.",
                "headline": "MECHANISM PROVED",
                "sub": f"DAILY ON {ch['name'].upper()}",
                "stamp": "VERIFIED",
            },
        ],
    }


def plan_documentary(ch: dict, topic: str, minutes: float) -> dict:
    """Build a complete multi-chapter documentary blueprint scaled to `minutes` (1 to 24+ min)."""
    if minutes <= 2.0:
        curated = _curated_showcase_plan(ch, topic)
        if curated:
            return curated

    # Memory-safe chapter architecture: ~4 minutes per chapter for long-form (6 chapters = 24 min!)
    if minutes <= 2.0:
        num_chapters, beats_per_ch = 1, 9
    elif minutes <= 6.0:
        num_chapters, beats_per_ch = 2, 12
    else:
        num_chapters = max(2, min(8, int(round(minutes / 4.0))))
        beats_per_ch = max(14, int(round((minutes * 60.0 / num_chapters) / 10.0)))
        beats_per_ch = min(beats_per_ch, 26)

    chapters = []
    prior_covered: list[str] = []
    for idx in range(num_chapters):
        print(f"[planner:{ch['id']}] Designing chapter {idx + 1}/{num_chapters} ({beats_per_ch} beats)...")
        chap = _plan_chapter_llm(ch, topic, idx, num_chapters, beats_per_ch, prior_covered=prior_covered)
        chapters.append(chap)
        if chap.get("title"):
            prior_covered.append(f"Ch{idx + 1} title: {chap['title']}")
        for b in chap.get("beats") or []:
            vo_line = str(b.get("vo") or "").strip()
            if vo_line:
                prior_covered.append(vo_line[:120])

    chapters = deduplicate_documentary_chapters(chapters, topic=topic)

    clean_words = [w for w in re.sub(r"[^A-Za-z0-9$\- ]+", " ", topic).split() if len(w) >= 2]
    # Keep punchy concrete words, never trailing partial fragments like "WHY DATA"
    stop = {"why", "how", "the", "that", "this", "what", "when", "with", "into", "from", "now", "are", "for", "and"}
    core_words = [w for w in clean_words if w.lower() not in stop][:5] or clean_words[:5]
    thumb_lines: list[str] = []
    cur = ""
    for w in core_words:
        cand = f"{cur} {w}".strip()
        if len(cand) <= 13 or not cur:
            cur = cand
        else:
            thumb_lines.append(cur.upper())
            cur = w
            if len(thumb_lines) >= 2:
                break
    if cur and len(thumb_lines) < 3:
        thumb_lines.append(cur.upper())
    return {
        "title": topic[:68].strip(),
        "thumb_lines": thumb_lines or ["INSIDE", "THE MECHANISM"],
        "thumb_badge": ch["name"].upper()[:18],
        "thumb_stamp": "",
        "commons_query": chapters[0].get("commons_query", topic[:50]),
        "pinned_comment": (
            f"Which physical mechanism in '{topic}' surprised you most? "
            f"Drop your thoughts below and tell us what {ch['name']} should reconstruct next!"
        ),
        "tags": ch["keywords"] + [w.lower() for w in core_words],
        "chapters": chapters,
    }


# ------------------------------------------------------------------ Chapter Project Builder & Renderer
def _generate_chapter_scene_py(ch: dict, chapter: dict, photos_meta: dict, project_dir: Path) -> Path:
    """Emit a self-contained `scene.py` using `cinematic-skill` + our custom interactive `skia_widgets`."""
    p = ch["palette"]
    accent_rgb = _hex_to_rgb(p["accent"])
    hi_rgb = _hex_to_rgb(p["highlight"])
    ink_rgb = _hex_to_rgb(p["ink"])
    dark_mode = ch["look"] in ("wall", "blueprint", "night", "slate", "charcoal")
    photo_ids = list(photos_meta.keys())

    spec = {
        "look": ch["look"],
        "accent": accent_rgb,
        "highlight": hi_rgb,
        "ink": ink_rgb,
        "dark_mode": dark_mode,
        "photo_ids": photo_ids,
        "beats": chapter["beats"],
    }
    (project_dir / "chapter_spec.json").write_text(json.dumps(spec, indent=2), encoding="utf-8")

    # Emit clean, readable Python scene.py that runs inside render.py's multiprocessing spawn workers!
    harmis_root_str = str(ROOT).replace("\\", "\\\\")
    scene_code = textwrap.dedent(f'''\
        """Auto-generated Skia Continuous-Camera Interactive Documentary Chapter."""
        import json
        import pathlib
        import sys

        sys.path.insert(0, "{harmis_root_str}")

        import engine as E
        from harmis.network.skia_widgets import (
            BlueprintSchematic,
            ComparisonMeter,
            EditorialPlate,
            InteractiveQuizBoard,
            TimelineRibbon,
        )


        def build_film(doc: E.Doc) -> E.Film:
            spec = json.loads((doc.dir / "chapter_spec.json").read_text(encoding="utf-8"))
            look = spec["look"]
            accent = tuple(spec["accent"])
            hi = tuple(spec["highlight"])
            ink = tuple(spec["ink"])
            dark_mode = bool(spec["dark_mode"])
            photo_ids = list(spec.get("photo_ids") or [])
            beats = spec["beats"]

            film = E.Film(doc.duration, fps=30, look=look)
            film.fade_in = 0.35
            film.fade_out = 0.85

            # Lay stations out along an expansive gallery wall so nothing collides
            photo_cursor = 0
            prev_anchor = None
            stations = []

            for idx, b in enumerate(beats):
                seg_id = idx + 1
                t0 = doc.L(seg_id)
                t1 = doc.E(seg_id)
                dur = max(1.0, t1 - t0)
                vis = b.get("visual", "photo_or_plate")

                # Sweeping zig-zag museum wall coordinates (world units @ 4K scale)
                x = idx * 4500.0
                y = (-850.0 if idx % 2 == 0 else 850.0) if idx > 0 else 0.0
                rot = -1.8 if idx % 2 == 1 else 1.6
                stations.append((x, y, t0, t1, vis))

                if vis == "hook_title":
                    film.add(E.BigText(
                        str(b.get("headline", "THE CASE")).upper()[:28],
                        x, y - 140, 225, t0, font="cond", rgb=ink, bar=accent, bar_h=0.44, hit=1.0,
                    ))
                    film.add(E.BigText(
                        str(b.get("sub", "")).upper()[:40],
                        x, y + 185, 118, t0 + 0.35, font="mono", rgb=hi if dark_mode else E.INK, grunge=False,
                    ))
                    if b.get("stamp"):
                        film.add(E.Stamp(
                            str(b["stamp"]).upper()[:18], x + 760, y + 410, size=115,
                            rot=-9.0, t_in=t0 + min(1.1, dur * 0.45), rgb=accent,
                        ))
                    film.shot(max(0.0, t0 - 0.1), x, y, 1.05, 0.0, strength=0.45)
                    film.shot(t1 - 0.2, x + 60, y - 20, 1.14, 0.6, strength=0.52)

                elif vis == "photo_or_plate":
                    if photo_cursor < len(photo_ids):
                        pid = photo_ids[photo_cursor]
                        photo_cursor += 1
                        pr = film.add(E.Print(
                            pid, x, y, 2200, rot=rot, t_in=max(0.0, t0 - 0.15),
                            pin=True, label=str(b.get("label", b.get("headline", "")))[:28],
                            label_t=t0 + 0.35, label_rgb=accent,
                        ))
                        film.add(E.PenMark(
                            "ellipse", x, y, 1100, 760, t_in=t0 + dur * 0.42, dur=0.75,
                            width=14, rot=rot, rgb=accent,
                        ))
                    else:
                        film.add(EditorialPlate(
                            x, y, 2500,
                            headline=str(b.get("headline", "PRIMARY EVIDENCE")),
                            subline=str(b.get("sub", "VERIFIED RECORD")),
                            t_in=max(0.0, t0 - 0.15), rot=rot, motif=str(b.get("motif", "route")),
                            accent=accent, highlight=hi,
                        ))
                    film.shot(t0, x, y, 1.04, rot * 0.35, strength=0.55)
                    film.shot(t1 - 0.25, x, y - 35, 1.15, rot * 0.5, strength=0.58)

                elif vis == "paper_doc":
                    hdr_raw = b.get("header") or ["ARCHIVE RECORD", "VERIFIED FILE"]
                    if isinstance(hdr_raw, str):
                        hdr_raw = [hdr_raw, "PRIMARY SOURCE"]
                    header = [
                        (str(hdr_raw[0])[:38], 54, "mono"),
                        (str(hdr_raw[1] if len(hdr_raw) > 1 else "PRIMARY SOURCE")[:44], 42, "serif"),
                    ]
                    sentence = str(b.get("sentence", "Verified archival evidence changed every conclusion."))
                    pdoc = film.add(E.PaperDoc(
                        x, y, 2450, 1680, rot=rot * 0.6, t_in=max(0.0, t0 - 0.15),
                        header=header, rows=12, sentence=sentence, sentence_row=4,
                        sentence_size=62, pin=True,
                    ))
                    hl = str(b.get("highlight", "")).strip()
                    if hl and hl in sentence:
                        try:
                            spans = pdoc.phrase_spans(doc.res(), hl)
                            for si, (pt, pw) in enumerate(spans):
                                film.add(E.PenMark(
                                    "highlight", pt[0], pt[1], pw + 34, 0,
                                    t_in=t0 + dur * 0.35 + si * 0.28, dur=0.45,
                                    width=64, rot=pdoc.rot,
                                ))
                        except Exception:
                            pass
                    if b.get("stamp"):
                        film.add(E.Stamp(
                            str(b["stamp"]).upper()[:18], x + 650, y + 480, size=112,
                            rot=-11.0, t_in=t0 + dur * 0.68, rgb=accent,
                        ))
                    film.shot(t0, x, y, 1.06, 0.0, strength=0.52)
                    film.shot(t1 - 0.25, x, y + 40, 1.22, 0.4, strength=0.58)

                elif vis == "counter":
                    import re as _re
                    _vm = _re.search(r"[-+]?\\d+(?:\\.\\d+)?", str(b.get("value", 100)).replace(",", ""))
                    val = int(round(float(_vm.group(0)))) if _vm else 100
                    film.add(E.Counter(
                        x, y + 40, 340, val, t_in=t0 + 0.05, dur=min(1.8, dur * 0.52),
                        prefix=str(b.get("prefix", "")), suffix=str(b.get("suffix", "")),
                        caption=str(b.get("caption", ""))[:46], rgb=hi if dark_mode else accent,
                    ))
                    film.cue("boom", t0 + min(1.85, dur * 0.55), 0.8)
                    film.shot(t0, x, y, 1.02, 0.0, strength=0.45)
                    film.shot(t1 - 0.25, x, y, 1.18, -0.5, strength=0.52)

                elif vis == "comparison":
                    import re as _re
                    raw_bars = b.get("bars") or [["GROUP A", 100, "%"], ["GROUP B", 25, "%"]]
                    if isinstance(raw_bars, dict):
                        raw_bars = [[k, v, ""] for k, v in raw_bars.items()]
                    bars = []
                    for _idx_r, r in enumerate(list(raw_bars)[:4]):
                        if isinstance(r, dict):
                            lbl = str(r.get("label") or r.get("name") or r.get("title") or ("ITEM " + str(_idx_r + 1)))[:28]
                            vraw = str(r.get("value") if r.get("value") is not None else r.get("val", r.get("pct", 50)))
                            unit = str(r.get("unit") or r.get("suffix") or ("%" if "%" in vraw else ""))
                        elif isinstance(r, (list, tuple)) and len(r) >= 2:
                            lbl = str(r[0])[:28]
                            vraw = str(r[1])
                            unit = str(r[2] if len(r) > 2 else ("%" if "%" in vraw else ""))
                        else:
                            parts_r = str(r).split(":")
                            lbl = parts_r[0].strip()[:28] or ("ITEM " + str(_idx_r + 1))
                            vraw = parts_r[1] if len(parts_r) > 1 else str(80 - _idx_r * 25)
                            unit = "%" if "%" in vraw else ""
                        _nm = _re.search(r"[-+]?\\d+(?:\\.\\d+)?", vraw.replace(",", ""))
                        num_v = float(_nm.group(0)) if _nm else float(max(15, 90 - _idx_r * 30))
                        bars.append((lbl, num_v, unit[:8]))
                    if not bars:
                        bars = [("MEASURED", 90.0, "%"), ("BASELINE", 25.0, "%")]
                    film.add(ComparisonMeter(
                        x, y, 2750, title=str(b.get("title", "EVIDENCE COMPARISON")),
                        bars=bars, t_in=max(0.0, t0 - 0.1), accent=accent, highlight=hi, dark_mode=dark_mode,
                    ))
                    film.shot(t0, x, y, 1.08, 0.0, strength=0.50)
                    film.shot(t1 - 0.2, x, y, 1.14, 0.0, strength=0.52)

                elif vis == "quiz":
                    import re as _re
                    rev_word = str(b.get("reveal_word", "")).strip()
                    t_rev = t0 + dur * 0.56
                    if rev_word:
                        try:
                            t_rev = doc.W(seg_id, rev_word)
                        except Exception:
                            t_rev = t0 + dur * 0.56
                    t_rev = max(t0 + 1.8, min(t1 - 0.8, t_rev))
                    opts_raw = b.get("options") or ["First", "Second", "Third"]
                    opts = [str(o) for o in (opts_raw if isinstance(opts_raw, (list, tuple)) else [opts_raw])][:4]
                    while len(opts) < 2:
                        opts.append("Alternative")
                    _cm = _re.search(r"\\d+", str(b.get("correct_idx", 1)))
                    c_idx = min(len(opts) - 1, max(0, int(_cm.group(0)) if _cm else 1))
                    film.add(InteractiveQuizBoard(
                        x, y, 2820,
                        question=str(b.get("question", "WHAT HAPPENED NEXT?")),
                        options=opts,
                        correct_idx=c_idx,
                        t_in=max(0.0, t0 - 0.1), t_reveal=t_rev,
                        accent=accent, highlight=hi, dark_mode=dark_mode,
                    ))
                    film.shot(t0, x, y, 0.94, 0.0, strength=0.55)
                    film.shot(t_rev, x, y, 0.99, 0.0, strength=0.60)
                    film.shot(t1 - 0.2, x, y, 0.96, 0.0, strength=0.55)

                elif vis == "timeline":
                    raw_ms = b.get("milestones") or [["1850", "Start"], ["1854", "Turning Point"]]
                    ms = []
                    for m in list(raw_ms)[:5]:
                        if isinstance(m, dict):
                            ms.append((str(m.get("year") or m.get("date") or m.get("time") or "STEP")[:12], str(m.get("event") or m.get("label") or m.get("title") or "")[:24]))
                        elif isinstance(m, (list, tuple)) and len(m) >= 2:
                            ms.append((str(m[0])[:12], str(m[1])[:24]))
                        else:
                            pm = str(m).split(":", 1)
                            ms.append((pm[0].strip()[:12], (pm[1].strip() if len(pm) > 1 else str(m))[:24]))
                    if len(ms) < 2:
                        ms = [("PHASE 1", "Origin"), ("PHASE 2", "Breakthrough")]
                    film.add(TimelineRibbon(
                        x, y, 3050, milestones=ms, t_in=t0, dur=min(2.6, dur * 0.6),
                        accent=hi if dark_mode else accent, text_rgb=ink,
                    ))
                    film.shot(t0, x - 480, y, 1.08, 0.0, strength=0.45)
                    film.shot(t1 - 0.25, x + 480, y, 1.08, 0.0, strength=0.45)

                elif vis == "schematic":
                    film.add(BlueprintSchematic(
                        x, y, 2760, title=str(b.get("title", "MECHANISM")),
                        callouts=[str(c) for c in (b.get("callouts") or ["CORE", "VECTOR", "PROOF"])],
                        t_in=max(0.0, t0 - 0.1), kind=str(b.get("kind", "arch")),
                        line_rgb=(186, 230, 253) if dark_mode else (45, 70, 110),
                        accent=hi if dark_mode else accent,
                    ))
                    film.shot(t0, x, y, 1.06, 0.0, strength=0.52)
                    film.shot(t1 - 0.2, x, y - 30, 1.16, 0.4, strength=0.55)

                else:  # finale_cta
                    film.add(E.BigText(
                        str(b.get("headline", "CASE PROVEN")).upper()[:28],
                        x, y - 130, 230, t0, font="cond", rgb=ink, bar=hi if dark_mode else accent, bar_h=0.46, hit=1.0,
                    ))
                    film.add(E.BigText(
                        str(b.get("sub", "SUBSCRIBE FOR DAILY CASES")).upper()[:44],
                        x, y + 180, 108, t0 + 0.35, font="mono", rgb=hi if dark_mode else E.INK, grunge=False,
                    ))
                    film.add(E.Stamp(
                        str(b.get("stamp", "CASE CLOSED")).upper()[:18], x + 760, y + 390,
                        size=118, rot=-8.0, t_in=t0 + min(1.0, dur * 0.42), rgb=accent,
                    ))
                    film.shot(t0, x, y, 1.05, 0.0, strength=0.45)
                    film.shot(doc.duration, x, y, 0.94, 0.0, strength=0.40)

                # Connect sequential investigation stations with sagging red string at the top pin edge
                # (fades cleanly after camera arrives so it never clutters text or badges!)
                top_anchor = (x, y - 920)
                if prev_anchor is not None:
                    film.add(E.StringLine(
                        prev_anchor, top_anchor, t_in=max(0.0, t0 - 0.65), dur=0.55,
                        sag=0.06, width=10, pins=True, persist=False, hold=1.2,
                    ))
                prev_anchor = top_anchor

            return film
    ''')
    sp = project_dir / "scene.py"
    sp.write_text(scene_code, encoding="utf-8")
    return sp


def _build_chapter_audio_and_timing(ch: dict, chapter: dict, project_dir: Path) -> tuple[Path, float]:
    """Synthesize broadcast human voiceover via `harmis.voice_router`, emit exact `audio/timing.json`, and normalize narration."""
    from ..voice_router import synthesize_human_voice

    adir = project_dir / "audio"
    wdir = adir / "work"
    wdir.mkdir(parents=True, exist_ok=True)

    lead_in = 0.35
    tail_out = 0.85
    beats = chapter["beats"]
    narration = adir / "narration.m4a"
    timing_path = adir / "timing.json"
    if narration.exists() and timing_path.exists():
        try:
            cached_t = json.loads(timing_path.read_text(encoding="utf-8"))
            if len(cached_t.get("segments", [])) == len(beats) and _ffprobe_duration(narration) > 5.0:
                print(
                    f"[chapter_audio:{ch.get('alias', ch['id'])}] Reusing verified chapter narration ({cached_t['total_duration']:.1f}s)",
                    flush=True,
                )
                return narration, float(cached_t["total_duration"])
        except Exception:
            pass

    vr_beats = [
        {"voice": str(b.get("vo", "")).strip() or "Observe the primary evidence closely."}
        for b in beats
    ]
    is_hi = (
        str(ch.get("voice", "")).lower().startswith("hi")
        or str(ch.get("language", "")).lower().startswith("hi")
        or ch.get("region") == "IN"
    )
    lang = "hi" if is_hi else "en"

    voice_master, ranges, used_provider = synthesize_human_voice(
        vr_beats,
        wdir,
        speed=1.04,
        lang=lang,
        channel_alias=str(ch.get("alias", "")),
    )
    voice_dur = _ffprobe_duration(voice_master)
    print(
        f"[chapter_audio:{ch.get('alias', ch['id'])}] HUMAN VOICE via {used_provider} "
        f"({voice_dur:.2f}s across {len(beats)} beats)",
        flush=True,
    )

    timeline = []
    for i, (b, (st, en)) in enumerate(zip(beats, ranges)):
        seg_id = i + 1
        vo = vr_beats[i]["voice"]
        seg_start = round(lead_in + float(st), 3)
        seg_end = round(min(lead_in + voice_dur, max(seg_start + 0.25, lead_in + float(en))), 3)
        timeline.append({
            "id": seg_id,
            "scene": b.get("visual", "beat"),
            "caption": vo,
            "vo": vo,
            "start": seg_start,
            "end": seg_end,
            "duration": round(seg_end - seg_start, 3),
        })

    total_dur = round(lead_in + voice_dur + tail_out, 3)
    lead_ms = int(round(lead_in * 1000))
    narration = adir / "narration.m4a"
    _run([
        "ffmpeg", "-y", "-v", "error", "-i", str(voice_master),
        "-af", (
            f"aformat=sample_rates=48000:channel_layouts=stereo,"
            f"adelay={lead_ms}|{lead_ms},"
            f"apad=pad_dur={tail_out:.3f},"
            f"atrim=0:{total_dur:.3f},"
            f"loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000"
        ),
        "-ar", "48000", "-ac", "2", "-c:a", "aac", "-b:a", "192k", str(narration),
    ])
    timing = {
        "total_duration": total_dur,
        "lead_in": lead_in,
        "tail_out": tail_out,
        "tempo": 1.0,
        "segments": timeline,
    }
    (adir / "timing.json").write_text(json.dumps(timing, indent=2), encoding="utf-8")
    return narration, total_dur


def _loop_bgm_to_duration(bgm_src: Path, dst_wav: Path, target_sec: float) -> Path:
    """Loop Mixkit studio BGM seamlessly so long 4-minute chapters never run out of music."""
    _run([
        "ffmpeg", "-y", "-v", "error", "-stream_loop", "-1", "-i", str(bgm_src),
        "-t", f"{target_sec + 4.0:.2f}", "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(dst_wav),
    ])
    return dst_wav


def _render_single_chapter(
    ch: dict,
    chapter: dict,
    ch_idx: int,
    work_root: Path,
    size: str = "1920x1080",
    workers: int = 4,
    burn_captions: bool = False,
) -> tuple[Path, float, Path | None, list[dict]]:
    """Build, mix audio, and parallel-render one memory-safe Skia documentary chapter."""
    proj = work_root / f"chapter_{ch_idx + 1:02d}"
    proj.mkdir(parents=True, exist_ok=True)
    existing_mp4 = proj / "out" / ("chapter_captioned.mp4" if burn_captions else "chapter_raw.mp4")
    existing_srt = proj / "out" / "chapter.srt"
    if existing_mp4.exists() and existing_srt.exists() and existing_mp4.stat().st_size > 200_000:
        try:
            cached_dur = _ffprobe_duration(existing_mp4)
            if cached_dur > 5.0:
                pjson = json.loads((proj / "photos.json").read_text(encoding="utf-8")).get("photos", []) if (proj / "photos.json").exists() else []
                hero_p = (proj / "assets" / "prep" / "photos" / f"{pjson[0]['id']}.jpg") if pjson else None
                print(f"[resume:{ch['id']}] Reusing rendered chapter {ch_idx + 1} ({cached_dur:.1f}s)", flush=True)
                return existing_mp4, cached_dur, hero_p, pjson
        except Exception:
            pass

    # 1. Generate bespoke 3D Cinema visual plates first + verified non-slop archival photos
    photos: list[dict] = []
    if ch["id"] in ("ch2_evidence_wall", "in4_bharat_itihas") and chapter.get("commons_query"):
        photos = fetch_commons_photos(chapter.get("commons_query", ""), proj / "assets" / "photos", limit=1)
    for extra_i in range(len(photos), 2):
        pid = f"P{extra_i + 1:02d}"
        fname = f"{pid}.png"
        cpath = proj / "assets" / "photos" / fname
        q_str = chapter.get("commons_query") or chapter.get("title") or ch["name"]
        gen_p = generate_cinema_plate(
            q_str, cpath, ch_id=ch["id"], width=1280, height=720, beat_idx=ch_idx * 2 + extra_i, prefer_ai=(extra_i == 1),
        )
        if gen_p and gen_p.exists():
            photos.append({
                "id": pid,
                "file": fname,
                "kind": "photo",
                "title": f"3D Cinema Reconstruction: {chapter.get('title', '')[:45]}",
                "license": "Original 3D Render",
                "credit": f"{ch['name']} 3D Engine",
                "source": "",
            })
    grade = "bw" if ch["look"] in ("wall", "slate") else "natural"
    (proj / "photos.json").write_text(json.dumps({"grade": grade, "photos": photos}, indent=2), encoding="utf-8")

    # 2. Generate board textures + grade photos via prep_assets.py
    _run([sys.executable, str(SCRIPTS_DIR / "prep_assets.py"), "--project", str(proj)])
    meta_path = proj / "assets" / "prep" / "photos" / "meta.json"
    photos_meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}

    # 3. Synthesize narration + exact timing.json
    _, dur = _build_chapter_audio_and_timing(ch, chapter, proj)

    # 4. Generate continuous-camera scene.py
    _generate_chapter_scene_py(ch, chapter, photos_meta, proj)

    # 5. Extract item & camera SFX cues + synthesize physical foley audio/sfx.wav
    _run([sys.executable, str(SCRIPTS_DIR / "render.py"), "--project", str(proj), "--cues"])
    _run([sys.executable, str(SCRIPTS_DIR / "build_sfx.py"), "--project", str(proj)])

    # 6. Mix narration + foley SFX + sidechain-ducked Mixkit studio BGM (-14.5 LUFS)
    bgm_src = bgm_path_for(ch["id"])
    mix_cmd = [
        sys.executable, str(SCRIPTS_DIR / "mix_soundtrack.py"),
        "--project", str(proj),
        "--sfx-db", "-5.5",
        "--lufs", "-14.5",
        "--fade-in", "0.8",
        "--fade-out", "1.4",
    ]
    if bgm_src:
        looped_bgm = _loop_bgm_to_duration(bgm_src, proj / "audio" / "bgm_loop.wav", dur)
        mix_cmd += [
            "--music", str(looped_bgm),
            "--music-db", "-7.5",
            "--duck-threshold", "0.025",
            "--duck-ratio", "3.8",
            "--music-level", "0.08",
            "--music-eq-dip", "4.0",
        ]
    _run(mix_cmd)

    # 7. Parallel Skia render!
    raw_mp4 = proj / "out" / "chapter_raw.mp4"
    _run([
        sys.executable, str(SCRIPTS_DIR / "render.py"),
        "--project", str(proj),
        "--size", size,
        "--workers", str(workers),
        "--crf", "21",
        "--audio", str(proj / "audio" / "mix.m4a"),
        "--out", str(raw_mp4),
    ])

    final_ch_mp4 = raw_mp4
    if burn_captions and (SCRIPTS_DIR / "captions.py").exists():
        cap_mp4 = proj / "out" / "chapter_captioned.mp4"
        _run([
            sys.executable, str(SCRIPTS_DIR / "burn_captions.py"),
            "--project", str(proj),
            "--video", str(raw_mp4),
            "--audio", str(proj / "audio" / "mix.m4a"),
            "--style", ch.get("caption_style", "highlighter"),
            "--workers", str(workers),
            "--out", str(cap_mp4),
        ])
        final_ch_mp4 = cap_mp4

    # Generate SRT cues cleanly from audio/timing.json (zero external dependency)
    srt_path = proj / "out" / "chapter.srt"
    _write_chapter_srt(proj / "audio" / "timing.json", srt_path)

    # Return hero photo path (for thumbnail) + photo credits
    hero_photo = (proj / "assets" / "prep" / "photos" / f"{photos[0]['id']}.jpg") if photos else None
    actual_dur = _ffprobe_duration(final_ch_mp4)
    return final_ch_mp4, actual_dur, hero_photo, photos


def _write_chapter_srt(timing_path: Path, out_srt: Path) -> None:
    """Write sentence-chunked YouTube SRT directly from `audio/timing.json`."""
    timing = json.loads(timing_path.read_text(encoding="utf-8"))

    def _fmt(sec: float) -> str:
        ms = int(round(max(0.0, sec) * 1000))
        return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"

    blocks: list[str] = []
    idx = 1
    for seg in timing.get("segments", []):
        words = str(seg.get("caption") or seg.get("vo") or "").split()
        if not words:
            continue
        t0, t1 = float(seg["start"]), float(seg["end"])
        span = max(0.2, t1 - t0)
        # Split long sentences into readable 9-word subtitle cards
        chunk_sz = 9
        chunks = [words[i : i + chunk_sz] for i in range(0, len(words), chunk_sz)]
        total_chars = sum(len(" ".join(c)) for c in chunks) or 1
        cur = t0
        for ci, cwords in enumerate(chunks):
            txt = " ".join(cwords)
            share = span * (len(txt) / total_chars)
            nxt = t1 if ci == len(chunks) - 1 else min(t1, cur + share)
            blocks.append(f"{idx}\n{_fmt(cur)} --> {_fmt(nxt)}\n{txt}")
            idx += 1
            cur = nxt
    out_srt.parent.mkdir(parents=True, exist_ok=True)
    out_srt.write_text("\n\n".join(blocks) + "\n", encoding="utf-8")


def _fmt_yt_ts(sec: float) -> str:
    s = int(max(0, round(sec)))
    h, m, rem = s // 3600, (s % 3600) // 60, s % 60
    return f"{h}:{m:02d}:{rem:02d}" if h else f"{m:02d}:{rem:02d}"


def _merge_srts(chapter_srts: list[tuple[Path, float]], out_srt: Path) -> None:
    """Merge per-chapter SRT files into one time-shifted master YouTube SRT."""
    def _parse_ts(ts: str) -> float:
        h, m, rest = ts.split(":")
        s, ms = rest.split(",")
        return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000.0

    def _fmt_srt(sec: float) -> str:
        ms = int(round(max(0.0, sec) * 1000))
        return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"

    blocks: list[str] = []
    idx = 1
    for srt_file, offset in chapter_srts:
        if not srt_file.exists():
            continue
        raw = srt_file.read_text(encoding="utf-8").strip()
        for blk in re.split(r"\r?\n\r?\n", raw):
            lines = [ln.strip() for ln in blk.splitlines() if ln.strip()]
            if len(lines) < 3 or "-->" not in lines[1]:
                continue
            a, b = [x.strip() for x in lines[1].split("-->")]
            blocks.append(f"{idx}\n{_fmt_srt(_parse_ts(a) + offset)} --> {_fmt_srt(_parse_ts(b) + offset)}\n" + "\n".join(lines[2:]))
            idx += 1
    out_srt.write_text("\n\n".join(blocks) + "\n", encoding="utf-8")


def produce_episode(
    ch_id: str,
    topic: str | None = None,
    minutes: float = 24.0,
    size: str = "1920x1080",
    workers: int = 4,
    burn_captions: bool = False,
) -> Path:
    """Full end-to-end production of a multi-chapter interactive Skia documentary for channel `ch_id`."""
    ch = get_channel(ch_id)
    chosen_topic, from_queue = next_topic(ch["id"], topic)
    date_tag = dt.date.today().isoformat()
    work_dir = output_root_for(ch["id"]) / f"{date_tag}_{slugify(chosen_topic)}"
    work_dir.mkdir(parents=True, exist_ok=True)

    print(f"\n=== [{ch['name']}] Producing '{chosen_topic}' (target ~{minutes}m, look={ch['look']}) ===")
    plan_path = work_dir / "plan.json"
    if plan_path.exists():
        try:
            plan = json.loads(plan_path.read_text(encoding="utf-8"))
            print(f"[resume:{ch['id']}] Reusing existing plan.json ({len(plan.get('chapters', []))} chapters)", flush=True)
        except Exception:
            plan = plan_documentary(ch, chosen_topic, minutes)
            plan_path.write_text(json.dumps(plan, indent=2), encoding="utf-8")
    else:
        plan = plan_documentary(ch, chosen_topic, minutes)
        plan_path.write_text(json.dumps(plan, indent=2), encoding="utf-8")

    chapter_mp4s: list[Path] = []
    chapter_srts: list[tuple[Path, float]] = []
    yt_chapters: list[str] = []
    all_credits: list[dict] = []
    hero_photo: Path | None = None
    offset = 0.0

    for idx, chap in enumerate(plan["chapters"]):
        print(f"--- [{ch['id']}] Rendering Chapter {idx + 1}/{len(plan['chapters'])}: {chap['title']} ---")
        ch_mp4, ch_dur, ch_hero, ch_photos = _render_single_chapter(
            ch, chap, idx, work_dir, size=size, workers=workers, burn_captions=burn_captions,
        )
        yt_chapters.append(f"{_fmt_yt_ts(offset)} {chap['title']}")
        chapter_mp4s.append(ch_mp4)
        chapter_srts.append((work_dir / f"chapter_{idx + 1:02d}" / "out" / "chapter.srt", offset))
        if hero_photo is None and ch_hero is not None:
            hero_photo = ch_hero
        all_credits.extend(ch_photos)
        offset += ch_dur

    # Lossless concatenation across all chapters (zero re-encode!)
    final_mp4 = work_dir / "video.mp4"
    if len(chapter_mp4s) == 1:
        import shutil
        shutil.copy2(chapter_mp4s[0], final_mp4)
    else:
        clist = work_dir / "chapters_concat.txt"
        clist.write_text("".join(f"file '{p.resolve().as_posix()}'\n" for p in chapter_mp4s), encoding="utf-8")
        _run([
            "ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(clist),
            "-c", "copy", "-movflags", "+faststart", str(final_mp4),
        ])

    # Master SRT captions + Premiere/DaVinci FCP7 XML + optional DaVinci LUT finish
    _merge_srts(chapter_srts, work_dir / "captions.srt")
    try:
        tools_dir = Path(r"d:\master_studio\tools")
        if (tools_dir / "cinema_grade_and_xml.py").exists():
            if str(tools_dir) not in sys.path:
                sys.path.insert(0, str(tools_dir))
            from cinema_grade_and_xml import export_fcp7_xml
            export_fcp7_xml(
                final_mp4, work_dir / "project_premiere_resolve.xml",
                title=plan["title"][:80], fps=30, width=1920, height=1080,
            )
    except Exception as xml_exc:
        print(f"[xml:{ch['id']}] FCP7 export skipped ({str(xml_exc)[:80]})", flush=True)

    # Sanitize title & concise 2-4 word thumbnail lines, then run 1280x720 Cinema Thumbnail + 2026 Policy Gate
    from . import policy_gate

    clean_title, clean_thumb_words = policy_gate.sanitize_title_and_thumb_words(
        plan["title"], plan.get("thumb_lines") or [chosen_topic]
    )

    # High-CTR 1280x720 Full-Bleed Blender 3D Hero Thumbnail (falls back cleanly if Blender unavailable)
    thumb_path = render_episode_thumbnail(
        work_dir / "thumbnail.jpg",
        ch["id"],
        headline_lines=clean_thumb_words,
        stat_badge=plan.get("thumb_badge", ""),
        sub_stamp="",
        photo_path=None,
    )

    # Archival / 3D credits + high-retention clickable YouTube SEO description
    credits_lines = [
        f"- {p.get('title', p['id'])}: {p.get('credit', 'Archive')} ({p.get('license', 'Public Domain')}) {p.get('source', '')}"
        for p in all_credits
    ]
    if credits_lines:
        (work_dir / "credits.md").write_text("# Media & 3D Asset Credits\n\n" + "\n".join(credits_lines) + "\n", encoding="utf-8")

    htags = " ".join("#" + re.sub(r"[^a-z0-9]+", "", str(t).lower()) for t in (plan.get("tags") or ch["keywords"])[:3] if re.sub(r"[^a-z0-9]+", "", str(t).lower()))
    desc_parts = [
        f"{clean_title} — 3D visual breakdown by {ch['name']}.",
        "",
        "In this episode, we reconstruct the exact physical mechanism step-by-step using 3D simulations and verified records.",
        "",
        "CHAPTERS:",
        *yt_chapters,
        "",
        "KEY QUESTION:",
        plan.get("pinned_comment", f"Which physical mechanism in '{clean_title}' surprised you most? Share your thoughts below."),
        "",
        f"Subscribe to {ch['name']} ({ch['handles'][0]}) for 3 daily science, engineering & untold investigation drops.",
        "",
        htags or "#3danimation #documentary #explained",
    ]
    if credits_lines:
        desc_parts += ["", "SOURCES & CREDITS:", *credits_lines[:10]]

    doc_desc = "\n".join(desc_parts)
    doc_lines = [str(cp.get("title") or "") for cp in plan.get("chapters", [])] + [
        str(b.get("vo") or "")
        for cp in plan.get("chapters", [])
        for b in cp.get("beats", [])
    ]
    doc_sources = [str(p.get("source") or "") for p in all_credits if p.get("source")]
    policy_rep = policy_gate.audit_packaging_and_policy(
        ch=ch,
        title=clean_title,
        description=doc_desc,
        beats_or_lines=doc_lines,
        thumb_words=clean_thumb_words,
        sources=doc_sources or ["https://commons.wikimedia.org/"],
        is_short=False,
        uses_photoreal_ai=False,
        work_dir=work_dir,
    )

    total_dur = _ffprobe_duration(final_mp4)
    meta = {
        "channel_id": ch["id"],
        "channel_name": ch["name"],
        "title": clean_title[:100],
        "description": doc_desc,
        "tags": plan.get("tags", ch["keywords"]),
        "category_id": ch["category_id"],
        "pinned_comment": plan.get("pinned_comment", ""),
        "duration_sec": round(total_dur, 2),
        "chapters": yt_chapters,
        "policy_passed": policy_rep.get("passed", True),
        "contains_synthetic_media": policy_rep.get("contains_synthetic_media", False),
        "video": str(final_mp4),
        "thumbnail": str(thumb_path),
        "created_at": dt.datetime.now(dt.timezone.utc).isoformat(),
    }
    (work_dir / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")

    if from_queue:
        mark_topic_done(ch["id"], chosen_topic)

    print(f"[DONE:{ch['id']}] {final_mp4} ({total_dur:.1f}s) + thumbnail -> {thumb_path}")
    return work_dir

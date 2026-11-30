"""Automated 10–15 Competitor Pattern & Channel-Screenshot Radar (`harmis/competitor_radar.py`).

Implements Pillar 2 of the Autonomous High-RPM YouTube & Instagram Playbook:
  1. Zero Manual Brainstorming & Zero IP Copying: Scans 12–15 top High-RPM competitor channels per niche
     using low-quota `channels(forHandle)` + `playlistItems` + `videos.list` (1 unit per 45 videos, 24h cached,
     with zero-quota YouTube RSS fallback).
  2. Visual Channel-Grid Screenshot Analysis: Optionally captures headless Chromium screenshots of competitor
     `/videos` grids (`--no-sandbox` cloud-safe) and passes BOTH the screenshots and outlier telemetry to
     Gemini Vision / `llm_router` to decode the *pattern* (hook gap, High-RPM buyer intent, repeatable-watch loop).
  3. Outputs 15 data-proven, High-RPM, Repeatable-Watch ("repetitive watch content") topics isolated strictly
     to each channel's brand, language, and account details (`channels/<ch_id>/topics.txt` + `Drive_Vault`).
"""
from __future__ import annotations

import base64
import datetime as dt
import json
import os
import re
import statistics
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

import requests

from . import llm_router
from .config import DRIVE_VAULT_DIR, ROOT, YOUTUBE_API_KEY

RADAR_DIR = DRIVE_VAULT_DIR / "Competitor_Radar"
HANDLE_CACHE_FILE = RADAR_DIR / "competitor_handle_cache.json"

# 12–15 Curated High-RPM Competitors per Flagship Channel Slot
COMPETITOR_REGISTRY: dict[str, dict[str, Any]] = {
    "in1_neuralvortex_ai": {
        "alias": "in1",
        "rpm_band": "₹350–₹900 ($6–$14 Global Blend) — AI SaaS, Cloud Dev & Workflow Automation",
        "repeatable_watch_formula": "3-Tool Exact Setup Stack + Dense Prompt/CLI Cheat-Sheet + Seamless End-to-Start Loop",
        "handles": [
            "@VarunMayya",
            "@100xEngineers",
            "@IshanSharma7390",
            "@Harkirat1",
            "@CodeWithHarry",
            "@CuttingEdgeSchool",
            "@Fireship",
            "@MattWolfe",
            "@LiamOttley",
            "@GregIsenberg",
            "@AllAboutAI",
            "@MatthewBerman",
            "@AICodeKing",
            "@WorldofAI",
        ],
    },
    "in3_paisa_blueprint": {
        "alias": "in3",
        "rpm_band": "₹450–₹1,100 ($7–$16 Global Blend) — Business Mechanics, Unit Economics & Wealth Systems",
        "repeatable_watch_formula": "Margin Breakdown Math Card + 3-Step Revenue Flywheel + Seamless Paradox Loop",
        "handles": [
            "@ThinkSchool",
            "@AdityaSainiOfficial",
            "@pranjalkamra",
            "@warikoo",
            "@LabourLawAdvisor",
            "@AkshatShrivastavaZ",
            "@Zero1byZerodha",
            "@CARachanaRanade",
            "@AssetYogi",
            "@Slidebean",
            "@CompanyMan",
            "@ColdFusion",
            "@EconomicsExplained",
            "@MagnatesMedia",
        ],
    },
    "in2_cyber_shield": {
        "alias": "in2",
        "rpm_band": "₹320–₹850 ($5–$13 Global Blend) — FinTech Security, Banking Fraud Defense & Cloud Privacy",
        "repeatable_watch_formula": "Real Scam Anatomy Split-Screen + 3-Setting Phone/Bank Lock Checklist + Loop Hook",
        "handles": [
            "@TechnicalSagar",
            "@BittenTech",
            "@LabourLawAdvisor",
            "@GyanTherapy",
            "@TechBurner",
            "@NetworkChuck",
            "@DavidBombal",
            "@JohnHammond010",
            "@MentalOutlaw",
            "@PCsecuritychannel",
            "@JimBrowning",
            "@PleasantGreen",
            "@SumitOnTech",
        ],
    },
    "ch5_ai_saas_lab": {
        "alias": "us5",
        "rpm_band": "$18–$32 US Tier-1 B2B RPM — Enterprise AI Agents, Cloud Hosting & Micro-SaaS Economics",
        "repeatable_watch_formula": "Cost-vs-Free Architecture Comparison + Copy-Paste CLI/Stack Card + Seamless Loop",
        "handles": [
            "@Fireship",
            "@t3dotgg",
            "@LiamOttley",
            "@GregIsenberg",
            "@NickSaraev",
            "@ColeMedin",
            "@IndyDevDan",
            "@AICodeKing",
            "@WorldofAI",
            "@MatthewBerman",
            "@MattWolfe",
            "@DreamsOfCode",
            "@SyntaxFM",
            "@WebDevSimplified",
        ],
    },
    "ch1_ancient_body": {
        "alias": "us1",
        "rpm_band": "$14–$24 US HealthTech/Longevity RPM — Human Performance, Bio-Systems & Evolutionary Science",
        "repeatable_watch_formula": "Ancient-vs-Modern Biomarker Chart + 3 Measurable Body Mechanisms + Seamless Loop",
        "handles": [
            "@Veritasium",
            "@kurzgesagt",
            "@hubermanlab",
            "@PeterAttiaMD",
            "@FoundMyFitness",
            "@InstituteOfHumanAnatomy",
            "@CleoAbram",
            "@RealScience",
            "@BeSmart",
            "@DrMattAndDrMike",
            "@SiimLand",
            "@Physionic",
            "@MedlifeCrisis",
        ],
    },
}


def _load_handle_cache() -> dict[str, dict[str, str]]:
    if HANDLE_CACHE_FILE.exists():
        try:
            return json.loads(HANDLE_CACHE_FILE.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {}


def _save_handle_cache(cache: dict[str, dict[str, str]]) -> None:
    RADAR_DIR.mkdir(parents=True, exist_ok=True)
    HANDLE_CACHE_FILE.write_text(json.dumps(cache, indent=2, ensure_ascii=False), encoding="utf-8")


def _resolve_competitor_channels(handles: list[str], api_key: str) -> list[dict[str, str]]:
    """Resolve `@handle` -> `{handle, channel_id, title, uploads_playlist}` using permanent local cache."""
    cache = _load_handle_cache()
    resolved: list[dict[str, str]] = []
    dirty = False

    for h in handles:
        key = h.strip()
        if key in cache and cache[key].get("uploads_playlist"):
            resolved.append(cache[key])
            continue
        if not api_key:
            continue
        try:
            r = requests.get(
                "https://www.googleapis.com/youtube/v3/channels",
                params={
                    "part": "snippet,contentDetails",
                    "forHandle": key.lstrip("@"),
                    "key": api_key,
                },
                timeout=12,
            )
            if r.ok and r.json().get("items"):
                it = r.json()["items"][0]
                entry = {
                    "handle": key,
                    "channel_id": it["id"],
                    "title": (it.get("snippet") or {}).get("title", key),
                    "uploads_playlist": ((it.get("contentDetails") or {}).get("relatedPlaylists") or {}).get("uploads", ""),
                }
                if entry["uploads_playlist"]:
                    cache[key] = entry
                    resolved.append(entry)
                    dirty = True
        except Exception:
            continue

    if dirty:
        _save_handle_cache(cache)
    return resolved


def _fetch_rss_fallback(channel_id: str, handle: str, max_items: int = 5) -> list[dict[str, Any]]:
    """Zero-quota YouTube Atom RSS feed fallback (`feeds/videos.xml`) when API key is absent or throttled."""
    out: list[dict[str, Any]] = []
    try:
        r = requests.get(
            f"https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}",
            timeout=12,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if not r.ok:
            return out
        root = ET.fromstring(r.text)
        ns = {
            "atom": "http://www.w3.org/2005/Atom",
            "yt": "http://www.youtube.com/xml/schemas/2015",
            "media": "http://search.yahoo.com/mrss/",
        }
        for entry in root.findall("atom:entry", ns)[:max_items]:
            vid_el = entry.find("yt:videoId", ns)
            title_el = entry.find("atom:title", ns)
            pub_el = entry.find("atom:published", ns)
            stat_el = entry.find(".//media:statistics", ns)
            views = int(stat_el.attrib.get("views", "0")) if stat_el is not None else 0
            if vid_el is not None and title_el is not None:
                out.append({
                    "video_id": vid_el.text or "",
                    "title": title_el.text or "",
                    "competitor_handle": handle,
                    "published_at": pub_el.text if pub_el is not None else "",
                    "views": views,
                })
    except Exception:
        pass
    return out


def scan_competitor_outliers(ch_id: str, max_competitors: int = 12, cache_hours: float = 18.0) -> dict[str, Any]:
    """Scan 10–15 High-RPM competitors for `ch_id` and compute Outlier Multiplier (`views / channel_median`)."""
    from .network.channels import get_channel

    ch = get_channel(ch_id)
    reg = COMPETITOR_REGISTRY.get(ch["id"]) or COMPETITOR_REGISTRY["in1_neuralvortex_ai"]
    RADAR_DIR.mkdir(parents=True, exist_ok=True)
    cache_file = RADAR_DIR / f"scan_{ch['alias']}.json"

    if cache_file.exists() and cache_hours > 0:
        age_h = (dt.datetime.now().timestamp() - cache_file.stat().st_mtime) / 3600.0
        if age_h <= cache_hours:
            try:
                cached = json.loads(cache_file.read_text(encoding="utf-8"))
                if cached.get("outliers"):
                    return cached
            except Exception:
                pass

    api_key = (os.getenv("YOUTUBE_API_KEY") or YOUTUBE_API_KEY or "").strip()
    handles = list(reg["handles"][:max_competitors])
    comp_channels = _resolve_competitor_channels(handles, api_key)

    video_stubs: list[dict[str, Any]] = []
    for comp in comp_channels:
        got_for_ch = 0
        if api_key and comp.get("uploads_playlist"):
            try:
                pr = requests.get(
                    "https://www.googleapis.com/youtube/v3/playlistItems",
                    params={
                        "part": "snippet",
                        "playlistId": comp["uploads_playlist"],
                        "maxResults": 6,
                        "key": api_key,
                    },
                    timeout=12,
                )
                if pr.ok:
                    for it in pr.json().get("items", []):
                        sn = it.get("snippet") or {}
                        vid = (sn.get("resourceId") or {}).get("videoId", "")
                        if vid:
                            video_stubs.append({
                                "video_id": vid,
                                "title": sn.get("title", ""),
                                "competitor_handle": comp["handle"],
                                "competitor_title": comp.get("title", comp["handle"]),
                                "published_at": sn.get("publishedAt", ""),
                            })
                            got_for_ch += 1
            except Exception:
                pass
        if got_for_ch == 0 and comp.get("channel_id"):
            video_stubs.extend(_fetch_rss_fallback(comp["channel_id"], comp["handle"], max_items=6))

    # Batch-fetch statistics in chunks of 45 IDs (only 1-2 API quota units total!)
    stats_by_id: dict[str, dict[str, Any]] = {}
    if api_key and video_stubs:
        all_ids = [v["video_id"] for v in video_stubs if v.get("video_id")]
        for i in range(0, len(all_ids), 45):
            batch_ids = all_ids[i : i + 45]
            try:
                vr = requests.get(
                    "https://www.googleapis.com/youtube/v3/videos",
                    params={
                        "part": "statistics,contentDetails",
                        "id": ",".join(batch_ids),
                        "key": api_key,
                    },
                    timeout=15,
                )
                if vr.ok:
                    for item in vr.json().get("items", []):
                        stats_by_id[item["id"]] = item
            except Exception:
                continue

    now_utc = dt.datetime.now(dt.timezone.utc)
    by_comp: dict[str, list[dict[str, Any]]] = {}
    for stub in video_stubs:
        vid = stub["video_id"]
        st_item = stats_by_id.get(vid) or {}
        st = st_item.get("statistics") or {}
        views = int(st.get("viewCount") or stub.get("views") or 0)
        likes = int(st.get("likeCount") or 0)
        comments = int(st.get("commentCount") or 0)
        days = 14.0
        if stub.get("published_at"):
            try:
                pdt = dt.datetime.fromisoformat(stub["published_at"].replace("Z", "+00:00"))
                days = max(1.0, (now_utc - pdt).total_seconds() / 86400.0)
            except Exception:
                pass
        enriched = {
            **stub,
            "url": f"https://youtu.be/{vid}",
            "views": views,
            "likes": likes,
            "comments": comments,
            "views_per_day": round(views / days, 1),
        }
        by_comp.setdefault(stub["competitor_handle"], []).append(enriched)

    all_enriched: list[dict[str, Any]] = []
    for h_key, vids in by_comp.items():
        med = statistics.median([max(1, v["views"]) for v in vids]) if vids else 1.0
        for v in vids:
            v["channel_median_views"] = int(med)
            v["outlier_multiplier"] = round(v["views"] / max(1.0, med), 2)
            all_enriched.append(v)

    all_enriched.sort(key=lambda x: (x["outlier_multiplier"], x["views_per_day"], x["views"]), reverse=True)
    payload = {
        "channel_id": ch["id"],
        "alias": ch["alias"],
        "brand_name": ch["name"],
        "rpm_band": reg["rpm_band"],
        "scanned_at_utc": now_utc.isoformat(),
        "competitors_configured": len(handles),
        "competitors_scanned": len(by_comp),
        "videos_analyzed": len(all_enriched),
        "outliers": all_enriched[:20],
    }
    cache_file.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return payload


def capture_competitor_screenshots(ch_id: str, max_screenshots: int = 3) -> list[Path]:
    """Capture headless Chromium screenshots of competitor YouTube `/videos` grids for multimodal AI pattern analysis."""
    from .network.channels import get_channel

    ch = get_channel(ch_id)
    reg = COMPETITOR_REGISTRY.get(ch["id"]) or COMPETITOR_REGISTRY["in1_neuralvortex_ai"]
    shot_dir = RADAR_DIR / "screenshots" / ch["alias"]
    shot_dir.mkdir(parents=True, exist_ok=True)

    # Reuse screenshots captured within the last 24h so cloud runs stay fast
    existing = sorted(shot_dir.glob("*.jpg"))
    if len(existing) >= max_screenshots:
        newest_age_h = (dt.datetime.now().timestamp() - existing[-1].stat().st_mtime) / 3600.0
        if newest_age_h <= 24.0:
            return existing[:max_screenshots]

    saved: list[Path] = []
    try:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as pw:
            browser = pw.chromium.launch(args=["--no-sandbox", "--disable-setuid-sandbox", "--disable-dev-shm-usage"])
            ctx = browser.new_context(
                viewport={"width": 1280, "height": 900},
                locale="en-US",
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            )
            page = ctx.new_page()
            for handle in reg["handles"][:max_screenshots]:
                clean_h = handle.lstrip("@")
                out_jpg = shot_dir / f"{clean_h}_grid.jpg"
                try:
                    page.goto(f"https://www.youtube.com/@{clean_h}/videos", wait_until="domcontentloaded", timeout=20000)
                    page.wait_for_timeout(1800)
                    page.screenshot(path=str(out_jpg), type="jpeg", quality=80)
                    if out_jpg.exists() and out_jpg.stat().st_size > 15000:
                        saved.append(out_jpg)
                except Exception:
                    continue
            browser.close()
    except Exception as exc:
        print(f"[competitor_radar:{ch['alias']}] Screenshot capture skipped cleanly ({str(exc)[:90]})")
    return saved


def _call_multimodal_gemini_vision(prompt: str, screenshots: list[Path]) -> dict[str, Any] | None:
    """Send competitor channel grid screenshots + outlier metrics directly to Gemini Flash Vision."""
    key = (os.getenv("GEMINI_API_KEY") or "").strip()
    if not key or not screenshots:
        return None
    parts: list[dict[str, Any]] = [{"text": prompt}]
    for sp in screenshots[:3]:
        if sp.exists():
            parts.append({
                "inlineData": {
                    "mimeType": "image/jpeg",
                    "data": base64.b64encode(sp.read_bytes()).decode("ascii"),
                }
            })
    for model in ("gemini-2.5-flash", "gemini-2.0-flash"):
        try:
            r = requests.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}",
                json={
                    "contents": [{"parts": parts}],
                    "generationConfig": {"responseMimeType": "application/json", "temperature": 0.65},
                },
                timeout=(8, 45),
            )
            if r.ok:
                txt = r.json()["candidates"][0]["content"]["parts"][0]["text"]
                return json.loads(txt)
        except Exception:
            continue
    return None


def refresh_topics_from_competitors(
    ch_id: str,
    capture_screens: bool = False,
    append_to_queue: bool = True,
) -> dict[str, Any]:
    """Full Pillar-2 Pipeline: Scan 12–15 competitors (+ optional screenshots) -> Extract Patterns -> Generate 15 High-RPM Repeatable Topics."""
    from .network.channels import ensure_topics_file, get_channel

    ch = get_channel(ch_id)
    reg = COMPETITOR_REGISTRY.get(ch["id"]) or COMPETITOR_REGISTRY["in1_neuralvortex_ai"]
    scan = scan_competitor_outliers(ch["id"])
    screenshots = capture_competitor_screenshots(ch["id"], max_screenshots=3) if capture_screens else []

    tf = ensure_topics_file(ch["id"])
    existing_lines = [ln.strip() for ln in tf.read_text(encoding="utf-8").splitlines() if ln.strip()]
    existing_norm = {re.sub(r"^\[(DONE|WINNER)[^\]]*\]\s*", "", ln).strip().lower() for ln in existing_lines}

    outlier_summary = "\n".join(
        f"- [{o['competitor_handle']} | {o['outlier_multiplier']}x outlier | {o['views_per_day']} views/day] {o['title']}"
        for o in (scan.get("outliers") or [])[:15]
    ) or "- Use proven High-RPM SaaS/Finance/Systems outlier archetypes."

    lang_desc = (
        "Natural Roman Hinglish (Indian high-intent tech/business audience — keep technical & financial terms in English)"
        if ch["region"] == "IN"
        else "Crisp, high-CTR US Tier-1 English"
    )
    prompt = f"""You are a High-RPM YouTube & Instagram Pattern Strategist for channel "{ch['name']}" ({ch['handles'][0]}).
TARGET NICHE & RPM BAND: {reg['rpm_band']}
REPEATABLE WATCH FORMULA: {reg['repeatable_watch_formula']}
LANGUAGE: {lang_desc}

LIVE 12–15 COMPETITOR OUTLIER GRID (DO NOT COPY TITLES OR IP — DECODE ONLY THE UNDERLYING DEMAND & HOOK PATTERN):
{outlier_summary}

RECENTLY USED TOPICS ON OUR CHANNEL (DO NOT DUPLICATE):
{existing_lines[-15:]}

TASK:
1. Identify 3 structural winning patterns across these 12–15 competitors (why viewers clicked, why High-CPM advertisers bid on these keywords, and what makes viewers rewatch 2–3x).
2. Generate our NEXT 15 100% ORIGINAL, HIGH-RPM, REPEATABLE-WATCH ("repetitive watch content") video topics tailored strictly to "{ch['name']}" ({ch['handles'][0]}, CTA keyword "{ch['dm_keyword']}").
Every topic MUST combine:
  - High advertiser RPM intent (software, cloud, business math, fintech protection, or longevity biomarkers)
  - High mass curiosity/demand
  - Built-in rewatch density (3-step blueprint, exact ₹/$ math comparison, or checklist viewers pause & replay).

Return STRICT JSON ONLY:
{{
  "winning_patterns": ["Pattern 1...", "Pattern 2...", "Pattern 3..."],
  "next_15_topics": ["Topic 1", "Topic 2", "... 15 items"]
}}"""

    parsed = _call_multimodal_gemini_vision(prompt, screenshots) if screenshots else None
    if not parsed:
        try:
            parsed = llm_router.chat_json(prompt, system="Return valid JSON with winning_patterns and next_15_topics.", temperature=0.65)
        except Exception:
            parsed = None

    raw_topics = (parsed or {}).get("next_15_topics") or []
    patterns = (parsed or {}).get("winning_patterns") or [
        "Exact ₹/$ Cost-Savings Contrast in First 2.2s ('₹12,000 Stack -> ₹0 Official Stack')",
        "3-Step Pause-worthy Visual Cheat-Sheet at 55% mark driving Saves & 1.6x Rewatches",
        "High-CPM Buyer Keywords (Cloud, API, SaaS, Margin Math, Security Lock, Biomarkers) in First 50 Chars",
    ]

    # Deterministic High-RPM Repeatable fallback topics if all LLMs are rate-limited
    if len(raw_topics) < 5:
        raw_topics = list(ch.get("topics") or [])

    added: list[str] = []
    for t in raw_topics:
        clean_t = str(t).strip()
        if clean_t and clean_t.lower() not in existing_norm:
            added.append(clean_t)
            existing_norm.add(clean_t.lower())

    if append_to_queue and added:
        with open(tf, "a", encoding="utf-8") as fh:
            fh.write("\n" + "\n".join(added[:15]) + "\n")

    report = {
        "channel_id": ch["id"],
        "alias": ch["alias"],
        "brand_name": ch["name"],
        "account_handle": ch["handles"][0],
        "dm_keyword": ch["dm_keyword"],
        "rpm_band": reg["rpm_band"],
        "generated_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "competitors_configured": scan["competitors_configured"],
        "competitors_scanned": scan["competitors_scanned"],
        "screenshots_analyzed": [str(p) for p in screenshots],
        "winning_patterns": patterns,
        "next_15_topics": added[:15] or [str(x) for x in raw_topics[:15]],
        "appended_to_topics_txt": len(added[:15]) if append_to_queue else 0,
    }
    RADAR_DIR.mkdir(parents=True, exist_ok=True)
    (RADAR_DIR / f"latest_{ch['alias']}_topics.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return report


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser(description="10–15 Competitor Pattern & Screenshot Radar")
    ap.add_argument("--target", default="all", help="Channel alias (`in1`, `in3`, `in2`, `us5`, `us1`, or `all`)")
    ap.add_argument("--screenshots", action="store_true", help="Capture live competitor channel grid screenshots via Playwright")
    ap.add_argument("--quick", action="store_true", help="Skip if channel already has >=10 unused topics")
    args = ap.parse_args()

    from .network.channels import ensure_topics_file, resolve_targets

    results = []
    for ch_item in resolve_targets(args.target):
        if args.quick:
            tf_p = ensure_topics_file(ch_item["id"])
            unused_n = sum(
                1
                for ln in tf_p.read_text(encoding="utf-8").splitlines()
                if ln.strip() and not ln.strip().startswith("#") and not ln.strip().startswith("[DONE]")
            )
            if unused_n >= 10:
                results.append({"alias": ch_item["alias"], "skipped_quick": True, "unused_topics": unused_n})
                continue
        results.append(refresh_topics_from_competitors(ch_item["id"], capture_screens=args.screenshots))
    print(json.dumps(results, indent=2, ensure_ascii=False))

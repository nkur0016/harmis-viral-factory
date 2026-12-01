"""Stage 01: Reverse-Engineering & Tier-1 High-RPM Topic Engine (`01_trend_and_topic_engine.py`).

Identifies 3 high-velocity Tier-1 search/browse topics matching the active channel's 2026 benchmark,
scores each (1-10) on:
  (a) Tier-1 Advertiser Demand (RPM potential)
  (b) Broad Curiosity Gap (CTR / VVSA potential)
  (c) Evergreen Repeat-Watch Value
Selects the #1 highest-scoring topic and outputs a 1-sentence Unique Angle.
"""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path
from typing import Any

import requests

from .common import load_channels_config, load_env, llm_json, sanitize_for_monetization

CURATED_TIER1_CANDIDATES: dict[str, list[dict[str, Any]]] = {
    "ch01_visual_curiosity": [
        {
            "topic": "What Happens Inside Your Body During a $250,000 Deep-Sea Saturation Dive",
            "tier1_rpm_demand": 9.4,
            "curiosity_vvsa_gap": 9.7,
            "evergreen_repeat_watch": 9.5,
            "unique_angle": "Tracks millisecond-by-millisecond helium-oxygen pressure physics across lungs, joints, and blood vessels—connecting why commercial divers live inside $4M steel chambers for 28 days straight.",
        },
        {
            "topic": "How Emergency Surgeons Restart a Stopped Heart Using Ice-Cold Saline ($80,000 Trauma Protocol)",
            "tier1_rpm_demand": 9.1,
            "curiosity_vvsa_gap": 9.3,
            "evergreen_repeat_watch": 9.0,
            "unique_angle": "Visualizes cellular oxygen-burn slowdown in 3D cross-section without medical jargon.",
        },
        {
            "topic": "Why Airplane Cabin Windows Have That Tiny $0.50 Bleed Hole at the Bottom",
            "tier1_rpm_demand": 8.6,
            "curiosity_vvsa_gap": 9.4,
            "evergreen_repeat_watch": 8.9,
            "unique_angle": "Shows the exact 8.2-PSI pressure load transfer across three acrylic panes at 38,000 feet.",
        },
    ],
    "ch02_dark_docs": [
        {
            "topic": "How One Typo Inside a $440 Million Wall Street Algorithm Nearly Broke the US Stock Market in 45 Minutes",
            "tier1_rpm_demand": 9.8,
            "curiosity_vvsa_gap": 9.5,
            "evergreen_repeat_watch": 9.3,
            "unique_angle": "Reconstructs Knight Capital's 2012 server room minute-by-minute as $170,000 evaporated every second.",
        },
        {
            "topic": "Inside the $2 Billion Undersea Cable Cut That Silenced Three Continents Overnight",
            "tier1_rpm_demand": 9.2,
            "curiosity_vvsa_gap": 9.4,
            "evergreen_repeat_watch": 9.1,
            "unique_angle": "3D seafloor reconstruction of fiber-optic repair ships racing against global banking settlement clocks.",
        },
        {
            "topic": "The Forgotten $125 Million NASA Mars Orbiter Destroyed by One Imperial-to-Metric Unit Mistake",
            "tier1_rpm_demand": 8.9,
            "curiosity_vvsa_gap": 9.3,
            "evergreen_repeat_watch": 9.2,
            "unique_angle": "Traces the exact pound-seconds vs newton-seconds thruster drift across 286 days in deep space.",
        },
    ],
    "ch03_fast_tech_ai": [
        {
            "topic": "Why US Startups Are Ditching $18,000/Month Cloud Bills for Bare-Metal Edge AI Stacks",
            "tier1_rpm_demand": 9.9,
            "curiosity_vvsa_gap": 9.3,
            "evergreen_repeat_watch": 9.4,
            "unique_angle": "Side-by-side latency and invoice teardown of serverless GPU wrappers vs self-hosted quantized inference.",
        },
        {
            "topic": "How Modern Databases Search 10 Billion Vectors in 4 Milliseconds (HNSW Explained)",
            "tier1_rpm_demand": 9.6,
            "curiosity_vvsa_gap": 9.1,
            "evergreen_repeat_watch": 9.5,
            "unique_angle": "Visualizes multi-layer skip-graphs like an express subway map for AI memory.",
        },
        {
            "topic": "The $0 Open-Source Developer Stack Replacing 6 Paid SaaS Subscriptions in 2026",
            "tier1_rpm_demand": 9.5,
            "curiosity_vvsa_gap": 9.4,
            "evergreen_repeat_watch": 9.2,
            "unique_angle": "Benchmarks startup RAM, cold-start latency, and MIT license freedom across six production tools.",
        },
    ],
    "ch04_money_economics": [
        {
            "topic": "How Airlines Quietly Make More Money as unregulated Banks Than Flying Planes ($28B Mileage Economics)",
            "tier1_rpm_demand": 9.9,
            "curiosity_vvsa_gap": 9.6,
            "evergreen_repeat_watch": 9.5,
            "unique_angle": "Breaks down SEC filings showing major US carriers valued below zero without their credit-card loyalty divisions.",
        },
        {
            "topic": "Why Costco Still Sells a $1.50 Hot Dog Combo While Earning $4.8 Billion From Memberships",
            "tier1_rpm_demand": 9.5,
            "curiosity_vvsa_gap": 9.5,
            "evergreen_repeat_watch": 9.4,
            "unique_angle": "Maps the loss-leader unit economics and 14% markup cap that locks in a 92.9% US renewal rate.",
        },
        {
            "topic": "The Hidden $160 Billion Credit-Card Swipe Fee Machine Built Into Every US Coffee Purchase",
            "tier1_rpm_demand": 9.8,
            "curiosity_vvsa_gap": 9.3,
            "evergreen_repeat_watch": 9.3,
            "unique_angle": "Follows a single $5 tap across issuing banks, card networks, and merchant processors in 1.4 seconds.",
        },
    ],
    "ch05_animated_explainers": [
        {
            "topic": "Why GPS Satellites Would Drift Off by $10 Billion Worth of Errors Daily Without Einstein's Time Math",
            "tier1_rpm_demand": 9.2,
            "curiosity_vvsa_gap": 9.5,
            "evergreen_repeat_watch": 9.7,
            "unique_angle": "Flat-vector visual proof of the 38-microsecond daily atomic clock gap between 12,550-mile orbit and your phone.",
        },
        {
            "topic": "How 99% of Global Financial Data Travels Inside Hair-Thin Glass Tubes Under Shark-Filled Oceans",
            "tier1_rpm_demand": 9.3,
            "curiosity_vvsa_gap": 9.4,
            "evergreen_repeat_watch": 9.5,
            "unique_angle": "Zooms inside erbium-doped optical repeaters boosted by 10,000-volt copper power lines every 50 miles.",
        },
        {
            "topic": "What Would Happen to the US Power Grid During a Carrington-Class Solar Superstorm ($2 Trillion Scenario)",
            "tier1_rpm_demand": 9.1,
            "curiosity_vvsa_gap": 9.6,
            "evergreen_repeat_watch": 9.4,
            "unique_angle": "Traces geomagnetically induced currents through 400-ton high-voltage transformers step by step.",
        },
    ],
}


def _fetch_live_benchmark_titles(ch_cfg: dict[str, Any]) -> list[str]:
    env = load_env()
    key = env.get("YOUTUBE_API_KEY", "").strip()
    if not key:
        return []
    titles: list[str] = []
    try:
        r = requests.get(
            "https://www.googleapis.com/youtube/v3/search",
            params={
                "part": "snippet",
                "q": f"{ch_cfg['benchmark_channel'].split('/')[0].strip()} {ch_cfg['niche'].split(',')[0]}",
                "type": "video",
                "order": "viewCount",
                "regionCode": "US",
                "relevanceLanguage": "en",
                "maxResults": 8,
                "key": key,
            },
            timeout=12,
        )
        if r.ok:
            for it in r.json().get("items", []):
                t = ((it.get("snippet") or {}).get("title") or "").strip()
                if t:
                    titles.append(t)
    except Exception:
        pass
    return titles


def select_best_topic(channel_id: str, run_dir: Path, custom_topic: str = "") -> dict[str, Any]:
    cfg = load_channels_config()["channels"][channel_id]
    run_dir.mkdir(parents=True, exist_ok=True)

    # Check previously produced topics in channels/<id>/history.json to prevent repeats
    hist_path = run_dir.parent / "topic_history.json"
    used_topics: set[str] = set()
    if hist_path.exists():
        try:
            used_topics = {x.lower() for x in json.loads(hist_path.read_text(encoding="utf-8"))}
        except Exception:
            used_topics = set()

    if custom_topic.strip():
        clean_t = sanitize_for_monetization(custom_topic.strip())
        chosen = {
            "topic": clean_t,
            "tier1_rpm_demand": 9.5,
            "curiosity_vvsa_gap": 9.5,
            "evergreen_repeat_watch": 9.4,
            "composite_score": 9.47,
            "unique_angle": f"Original 2026 mechanical & data-driven breakdown of '{clean_t}' built for US Tier-1 retention and repeat viewing.",
        }
        candidates = [chosen]
    else:
        live_refs = _fetch_live_benchmark_titles(cfg)
        candidates = []
        try:
            prompt = f"""Channel: {cfg['name']} (Benchmark: {cfg['benchmark_channel']})
Niche: {cfg['niche']}
Live Benchmark Reference Hits (decode pattern ONLY, zero copying): {live_refs[:6]}
Previously Used Topics (DO NOT REPEAT): {list(used_topics)[-10:]}

Propose 3 high-velocity US Tier-1 YouTube Hybrid topics (suitable for BOTH a 50s looping Short AND a 9-minute deep-dive Long-Form).
CRITICAL FACTUALITY RULE: Every dollar ($) figure or scientific number in the topic MUST be a real, verifiable fact (e.g., actual cost of a Syncardia Total Artificial Heart ~$1.4M, actual deep-sea saturation diver pay, actual submarine cable repair cost—NEVER invent fake "$50M heartbeat" metaphors). Strictly educational/analytical (no personal YMYL advice).
Score each 1.0-10.0 on tier1_rpm_demand, curiosity_vvsa_gap, evergreen_repeat_watch, and provide a 1-sentence unique_angle.
Return JSON: {{"candidates": [{{"topic":"...","tier1_rpm_demand":9.4,"curiosity_vvsa_gap":9.6,"evergreen_repeat_watch":9.3,"unique_angle":"..."}}]}}"""
            res = llm_json(prompt, system="You are a Principal US Tier-1 YouTube Growth Strategist. Output valid JSON only.")
            for c in (res.get("candidates") or [])[:3]:
                t_str = sanitize_for_monetization(str(c.get("topic", "")))
                if t_str and t_str.lower() not in used_topics:
                    s1 = float(c.get("tier1_rpm_demand", 9.0))
                    s2 = float(c.get("curiosity_vvsa_gap", 9.0))
                    s3 = float(c.get("evergreen_repeat_watch", 9.0))
                    candidates.append({
                        "topic": t_str,
                        "tier1_rpm_demand": round(s1, 2),
                        "curiosity_vvsa_gap": round(s2, 2),
                        "evergreen_repeat_watch": round(s3, 2),
                        "composite_score": round((s1 + s2 + s3) / 3.0, 2),
                        "unique_angle": sanitize_for_monetization(str(c.get("unique_angle", ""))),
                    })
        except Exception:
            candidates = []

        if not candidates:
            for item in CURATED_TIER1_CANDIDATES.get(channel_id, CURATED_TIER1_CANDIDATES["ch01_visual_curiosity"]):
                if item["topic"].lower() not in used_topics:
                    comp = round((item["tier1_rpm_demand"] + item["curiosity_vvsa_gap"] + item["evergreen_repeat_watch"]) / 3.0, 2)
                    candidates.append({**item, "composite_score": comp})
            if not candidates:
                base = CURATED_TIER1_CANDIDATES[channel_id][0]
                candidates = [{**base, "composite_score": 9.53}]

        candidates.sort(key=lambda x: x["composite_score"], reverse=True)
        chosen = candidates[0]

    used_topics.add(chosen["topic"].lower())
    hist_path.write_text(json.dumps(sorted(used_topics), indent=2), encoding="utf-8")

    out = {
        "channel_id": channel_id,
        "benchmark": cfg["benchmark_channel"],
        "generated_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "candidates_scored": candidates,
        "selected_topic": chosen["topic"],
        "unique_angle": chosen["unique_angle"],
        "scores": {
            "tier1_rpm_demand": chosen["tier1_rpm_demand"],
            "curiosity_vvsa_gap": chosen["curiosity_vvsa_gap"],
            "evergreen_repeat_watch": chosen["evergreen_repeat_watch"],
            "composite_score": chosen["composite_score"],
        },
    }
    (run_dir / "01_topic_selection.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    return out

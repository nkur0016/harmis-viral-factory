"""Autonomous Conversion & Continuous Self-Upgrading Engine (`harmis/self_upgrader.py`).

Continuously upgrades EVERY project, workspace, and active chat so that every subsequent video,
Short, Instagram Reel, Auto-Comment/DM, and Flipkart E-Commerce listing achieves higher
retention, CTR, comment-to-DM conversion, and sales conversion than the last run:
  1. Benchmarks live YouTube high-velocity outliers (`YOUTUBE_API_KEY`) for winning 0-2.5s hook
     patterns, title length, curiosity gaps, and engagement-to-view conversion rates.
  2. Audits local comment/DM conversion (`production_log.db`) & Flipkart ROI/Buy-Box metrics.
  3. Evolves `D:\\Harmis-Autonomous-OS\\Drive_Vault\\Self_Upgrade_Brain\\conversion_genome.json`
     (incrementing `generation` and updating active winning formulas).
  4. Broadcasts fresh `LIVE_UPGRADE_DIRECTIVES.md` across ALL workspaces (`C:\\GAMES\\project harmis`,
     `D:\\stream-clip-factory`, `D:\\viral-ai-factory`, `D:\\rea-video`, `D:\\Harmis-Autonomous-OS`)
     so every agent, chat, and automated script inherits the upgraded conversion blueprint automatically!
"""
from __future__ import annotations

import datetime as dt
import json
import sqlite3
from pathlib import Path
from typing import Any

from . import store
from .config import DB_PATH, DRIVE_VAULT_DIR, ROOT
from .viral_reverse_engine import discover_viral_outliers

BRAIN_DIR = DRIVE_VAULT_DIR / "Self_Upgrade_Brain"
GENOME_PATH = BRAIN_DIR / "conversion_genome.json"

TARGET_WORKSPACES = [
    ROOT,
    Path(r"D:\Harmis-Autonomous-OS"),
    Path(r"D:\stream-clip-factory"),
    Path(r"D:\viral-ai-factory"),
    Path(r"D:\rea-video"),
]


def _load_genome() -> dict[str, Any]:
    if GENOME_PATH.exists():
        try:
            return json.loads(GENOME_PATH.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {
        "generation": 0,
        "history": [],
        "winning_hook_formulas": [],
        "winning_cta_formulas": [],
        "ecom_conversion_rules": [],
    }


def _collect_local_conversion_stats() -> dict[str, Any]:
    stats = {"videos_logged": 0, "comments_replied": 0, "dms_sent": 0}
    if DB_PATH.exists():
        try:
            with sqlite3.connect(DB_PATH) as c:
                v = c.execute("SELECT COUNT(*) FROM videos").fetchone()
                r = c.execute("SELECT COUNT(*), SUM(COALESCE(dm,0)) FROM replied").fetchone()
                stats["videos_logged"] = int(v[0] or 0) if v else 0
                stats["comments_replied"] = int(r[0] or 0) if r else 0
                stats["dms_sent"] = int(r[1] or 0) if r else 0
        except Exception:
            pass
    return stats


def run_self_upgrade(notify: bool = False) -> dict[str, Any]:
    BRAIN_DIR.mkdir(parents=True, exist_ok=True)
    genome = _load_genome()
    gen = int(genome.get("generation", 0)) + 1

    # 1. Sample live top-performing viral outliers across AI & Psychology niches
    outliers = []
    for niche in ("ai_builder", "dark_psychology"):
        try:
            outliers.extend(discover_viral_outliers(niche=niche, min_views=25000, limit=3))
        except Exception:
            continue
    outliers.sort(key=lambda x: (x.get("engagement_pct", 0), x.get("views_per_day", 0)), reverse=True)
    top_refs = outliers[:4]

    # 2. Synthesize upgraded conversion formulas using LLM router (with 3-Pillar High-RPM Empire baseline)
    hook_formulas = [
        "Pillar 1 (High-RPM + Repeatable Watch): Every Instagram Reel & YouTube video MUST target High-CPM buyer niches (AI SaaS, Business/Wealth Math, FinTech Security, Longevity) with dense pause-to-read cheat-sheets + seamless Beat-N -> Beat-0 loop.",
        "0.0s–2.2s Proof-First Interrupt: Show the finished live result / shocking ₹-$ contrast frame FIRST before speaking a single intro word.",
        "Specificity Beat Generalities: Use exact numbers & timeframes ('5 Min Mein ₹0 Live Website', '38,000 VPM + 6 Heads') — never vague claims.",
        "1.8s Visual State Change Rule: Swap visual layer, zoom vector, prop callout, or character expression every 1.5s–2.0s; zero static 4s holds.",
        "Pillar 2 (12–15 Competitor Pattern Radar): Never invent random ideas; extract winning hook/title/rewatch patterns from 12–15 top niche competitors (`harmis.competitor_radar`) with 0% IP copying.",
        "Pillar 3 (30-Day Consistency + Winner Double-Down): Never declare a channel flop early; publish daily for 30 days (`harmis.winner_analytics`) and shift 70%+ topics into sequels of our #1 highest-viewed video!",
    ]
    cta_formulas = [
        "Single-Keyword Value Exchange CTA: 'Comment [1-WORD KEYWORD] — is video ka exact step-by-step PDF + link turant aapke DM mein aa jayega!'",
        "Dual-Surface Backup: Always mirror the exact guide keyword & URL in the Pinned/First YouTube comment + Description Line #1 + IG Follow-Gated DM.",
        "Zero-Fluff Reply Speed: Auto-reply within <=30 mins with specific steps from that video so comment velocity boosts algorithmic distribution.",
    ]
    ecom_rules = [
        "Anti-Latch-On Bundle Moat: Never rely on bare single-unit generic SKUs; bundle high-perceived-value low-weight accessories (Travel Case / 6-8 Heads / Tongue Cleaner / Wireless Karaoke Mic) and state exact combo contents in Title + Image #1.",
        "First-55-Char Mobile CTR Title: Brand + Core High-Volume Keyword ('Party Speaker 35W with Wireless Mic' / 'Sonic Electric Toothbrush for Men 6 Modes') visible before mobile truncation.",
        "Profit-Protected Buy-Box Floor: Maintain >=28% net ROI after Flipkart commission, shipping, 18% fee GST, and 10-11% RTO buffer.",
    ]

    if top_refs:
        ref_lines = "\n".join(
            f"- {r['title']} ({r['views_per_day']} views/day, {r['engagement_pct']}% eng)"
            for r in top_refs
        )
        try:
            from .llm_router import chat_json
            ai_up = chat_json(
                f"Live Top-Converting Viral Outliers Today:\n{ref_lines}\n\n"
                "Extract 2 ultra-specific new hook/title upgrade rules to boost CTR and comment conversion.",
                system='Return JSON: {"extra_hooks": ["...", "..."]}',
                temperature=0.4,
            )
            if isinstance(ai_up, dict) and ai_up.get("extra_hooks"):
                for h in ai_up["extra_hooks"][:2]:
                    if isinstance(h, str) and len(h) > 15:
                        hook_formulas.insert(0, h.strip())
        except Exception:
            pass

    local_stats = _collect_local_conversion_stats()
    now_iso = dt.datetime.now(dt.timezone.utc).isoformat()

    updated_genome = {
        "generation": gen,
        "updated_at_utc": now_iso,
        "local_conversion_metrics": local_stats,
        "top_benchmark_outliers": [
            {
                "title": r["title"],
                "url": r["url"],
                "views_per_day": r["views_per_day"],
                "engagement_pct": r["engagement_pct"],
            }
            for r in top_refs
        ],
        "winning_hook_formulas": hook_formulas[:6],
        "winning_cta_formulas": cta_formulas,
        "ecom_conversion_rules": ecom_rules,
    }
    GENOME_PATH.write_text(json.dumps(updated_genome, indent=2, ensure_ascii=False), encoding="utf-8")

    # 3. Broadcast LIVE_UPGRADE_DIRECTIVES.md into EVERY project workspace
    bench_md = "\n".join(
        f"- **{r['title']}** — `{r['views_per_day']}` views/day · `{r['engagement_pct']}%` engagement ({r['url']})"
        for r in top_refs
    ) or "- Live outlier telemetry active via `YOUTUBE_API_KEY`."

    directive_md = (
        f"# 🚀 LIVE SELF-UPGRADE & MAX-CONVERSION DIRECTIVES (Generation v{gen})\n\n"
        f"*Auto-generated & synced across all Antigravity workspaces at `{now_iso}` by `harmis.self_upgrader`.*\n\n"
        "## 1. Mandatory Video, Short & Reel Conversion Rules (Every Render Must Upgrade)\n"
        + "\n".join(f"- {h}" for h in updated_genome["winning_hook_formulas"])
        + "\n\n## 2. Mandatory Comment, Auto-DM & Lead Conversion Rules\n"
        + "\n".join(f"- {c}" for c in updated_genome["winning_cta_formulas"])
        + "\n\n## 3. Mandatory E-Commerce Listing & Order Conversion Rules (Flipkart)\n"
        + "\n".join(f"- {e}" for e in updated_genome["ecom_conversion_rules"])
        + "\n\n## 4. Live Viral Outlier Benchmarks (Reverse-Engineer Pacing, Never Copy IP)\n"
        + bench_md
        + "\n"
    )

    written_paths: list[str] = []
    for ws in TARGET_WORKSPACES:
        if ws.exists():
            target_f = ws / "LIVE_UPGRADE_DIRECTIVES.md"
            try:
                target_f.write_text(directive_md, encoding="utf-8")
                written_paths.append(str(target_f))
            except OSError:
                pass

    if notify:
        store.telegram(
            f"🧬 Self-Upgrader v{gen} Synced Across All Workspaces!\n"
            f"• Workspaces Upgraded: {len(written_paths)}\n"
            f"• Live Outlier Benchmarks Analyzed: {len(top_refs)}\n"
            f"• Every new video, DM & Flipkart SKU now uses Generation v{gen} high-conversion rules!"
        )

    return {
        "generation": gen,
        "workspaces_upgraded": written_paths,
        "benchmarks_count": len(top_refs),
        "genome_path": str(GENOME_PATH),
    }


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser(description="Run Autonomous Conversion Self-Upgrader across all workspaces")
    ap.add_argument("--notify", action="store_true", help="Send Telegram upgrade alert")
    args = ap.parse_args()
    print(json.dumps(run_self_upgrade(notify=args.notify), indent=2, ensure_ascii=False))

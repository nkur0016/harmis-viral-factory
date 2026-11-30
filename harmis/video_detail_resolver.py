"""Per-Video Detail Resolver for Instagram Auto-DM & YouTube Auto-Comment Engine.

Ensures that whenever any viewer comments a CTA keyword OR asks for links/details/tools/PDFs
on ANY specific YouTube video/Short or Instagram Reel across all channels, the system automatically
resolves and delivers the EXACT details promised in that specific video (steps, tools, links, PDFs).
"""
from __future__ import annotations

import json
import re
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any

from .config import DRIVE_VAULT_DIR, OUTPUT_DIR, ROOT

SITE_GUIDES_DIR = ROOT / "site" / "guides"
CATALOG_SITE_PATH = SITE_GUIDES_DIR / "catalog.json"
CATALOG_VAULT_PATH = DRIVE_VAULT_DIR / "catalog" / "video_details_catalog.json"
DEFAULT_VAULT_URL = "https://nkur0016.github.io/vault/"

DETAIL_INTENT_RE = re.compile(
    r"\b("
    r"link|links|detail|details|pdf|guide|kit|prompt|prompts|tool|tools|website|site|app|"
    r"code|github|repo|source|blueprint|template|step|steps|kaise|konsa|kaunsa|kaha|kahan|"
    r"bhejo|bhej|send|dm|inbox|share|free|build|voice|notes|agent|student|ai|scam|safe|hack|"
    r"body|files|price|order|buy"
    r")\b|"
    r"(लिंक|डिटेल|डिटेल्स|पीडीएफ|कैसे|कौनसा|भेजो|डीएम)",
    re.I,
)

COMMENT_KW_EXTRACT_RE = re.compile(
    r"""comment\s*[:\-]?\s*["'“”‘’«»]?([A-Z0-9_]{2,16})["'“”‘’«»]?""",
    re.I,
)

URL_EXTRACT_RE = re.compile(r"https?://[^\s<>()\"']+", re.I)

BUILTIN_KEYWORD_PACKS: dict[str, dict[str, str]] = {
    "BUILD": {
        "title": "Free AI Live Website 5-Min Blueprint",
        "cta_keyword": "BUILD",
        "pdf_url": f"{DEFAULT_VAULT_URL}guides/free-ai-website-kit.pdf",
        "details": "Steps: 1) Prompt layout in Google AI Studio / Bolt  2) Export clean HTML/React  3) Free 1-click live deploy on Cloudflare Pages / GitHub Pages.",
    },
    "VOICE": {
        "title": "Free Open-Source Human AI Voice Studio Kit",
        "cta_keyword": "VOICE",
        "pdf_url": f"{DEFAULT_VAULT_URL}guides/voicestudio-free-kit.pdf",
        "details": "Steps: 1) Use Gemini Flash TTS (Charon) or Sarvam Bulbul  2) Apply studio EQ (-14 LUFS)  3) Snap cuts to natural breath pauses.",
    },
    "NOTES": {
        "title": "Google NotebookLM Interactive Podcast & Mind-Map Kit",
        "cta_keyword": "NOTES",
        "pdf_url": f"{DEFAULT_VAULT_URL}guides/notebooklm-study-kit.pdf",
        "details": "Steps: 1) Upload PDF/YouTube URL in NotebookLM  2) Generate Mind-Map + Study Guide  3) Create interactive Hindi/English Audio Overview.",
    },
    "AGENT": {
        "title": "24/7 Free Autonomous AI Agent Starter Kit",
        "cta_keyword": "AGENT",
        "pdf_url": f"{DEFAULT_VAULT_URL}guides/free-ai-agent-kit.pdf",
        "details": "Steps: 1) Connect Gemini free API + GitHub Actions cron  2) Wire Cloudflare Worker webhook  3) Receive live outputs on Telegram.",
    },
    "STUDENT": {
        "title": "Rs 1L+ Free Verified Student AI & Dev Stack",
        "cta_keyword": "STUDENT",
        "pdf_url": f"{DEFAULT_VAULT_URL}guides/student-free-stack-2026.pdf",
        "details": "Includes GitHub Student Developer Pack, Copilot Pro, JetBrains, Cloud credits & Gemini workflow prompts.",
    },
    "DEEPFAKE": {
        "title": "AI Deepfake & Voice Scam Defense Playbook",
        "cta_keyword": "DEEPFAKE",
        "pdf_url": f"{DEFAULT_VAULT_URL}guides/deepfake-heist-defense.pdf",
        "details": "3-Lock Protection: 1) Family secret safe-word  2) SIM PIN + call-forwarding check (*#21#)  3) Never approve unknown collect/screen-share.",
    },
    "AI": {
        "title": "25 High-Leverage AI Builder Prompts Playbook",
        "cta_keyword": "AI",
        "pdf_url": f"{DEFAULT_VAULT_URL}guides/mirror-prompts-playbook.pdf",
        "details": "25 copy-paste system prompts for research, coding, automation, and viral content creation.",
    },
    "SCAM": {
        "title": "3-Second UPI & Cyber Scam Shield",
        "cta_keyword": "SCAM",
        "pdf_url": f"{DEFAULT_VAULT_URL}guides/upi-scam-shield.pdf",
        "details": "Remember: UPI PIN sirf paise BHEJNE ke liye lagta hai, receive karne ke liye kabhi nahi. Cyber helpline: 1930.",
    },
    "SAFE": {
        "title": "AI Voice Clone Scam Shield",
        "cta_keyword": "SAFE",
        "pdf_url": f"{DEFAULT_VAULT_URL}guides/ai-voice-scam-shield.pdf",
        "details": "Verify urgent money calls by calling back on the real saved number + asking your family safe-word.",
    },
    "HACK": {
        "title": "Phone & SIM 3-Lock Security Shield",
        "cta_keyword": "HACK",
        "pdf_url": f"{DEFAULT_VAULT_URL}guides/phone-sim-shield-2026.pdf",
        "details": "Enable SIM Lock, Google Advanced Protection / 2FA Authenticator, and check linked devices weekly.",
    },
    "GOOGLE": {
        "title": "4 Official FREE Google AI Tools Setup Kit",
        "cta_keyword": "GOOGLE",
        "pdf_url": f"{DEFAULT_VAULT_URL}guides/google-free-ai-tools-2026.pdf",
        "details": "1) Google AI Studio (aistudio.google.com)  2) NotebookLM  3) Google Labs  4) Open-Source Gemini CLI (github.com/google-gemini/gemini-cli).",
    },
    "CODE": {
        "title": "Claude + Free MCP Servers 2026 Setup Kit",
        "cta_keyword": "CODE",
        "pdf_url": f"{DEFAULT_VAULT_URL}guides/claude-mcp-free-stack-2026.pdf",
        "details": "1) modelcontextprotocol.io  2) Paste claude_desktop_config.json  3) Connect Filesystem, GitHub & Fetch at ₹0.",
    },
    "DESIGN": {
        "title": "₹25K Agency 3D Motion Websites for ₹0",
        "cta_keyword": "DESIGN",
        "pdf_url": f"{DEFAULT_VAULT_URL}guides/free-3d-web-motion-stack-2026.pdf",
        "details": "1) GSAP + ScrollTrigger (gsap.com)  2) Senior Motion Prompt in Google AI Studio  3) Free deploy on Vercel / Cloudflare Pages.",
    },
    "RESEARCH": {
        "title": "10-Hour Deep Research in 2 Min (₹0 Stack)",
        "cta_keyword": "RESEARCH",
        "pdf_url": f"{DEFAULT_VAULT_URL}guides/perplexity-deepseek-research-kit-2026.pdf",
        "details": "1) Google Scholar PDFs  2) DeepSeek R1 reasoning  3) NotebookLM page-verified citations (0 fake references).",
    },
    "ORACLE": {
        "title": "Oracle Always Free Cloud VPS 2026 Setup Guide",
        "cta_keyword": "ORACLE",
        "pdf_url": f"{DEFAULT_VAULT_URL}guides/oracle-free-tier-2026.pdf",
        "details": "2 OCPU + 12 GB Ampere A1 + 2 AMD Micro VMs + 200 GB Block Storage FREE (keep >20% active to avoid 7-day idle reclaim).",
    },
    "YUVA": {
        "title": "YUVA AI for ALL — Free Govt Certificate Guide",
        "cta_keyword": "YUVA",
        "pdf_url": f"{DEFAULT_VAULT_URL}guides/yuva-ai-certificate.pdf",
        "details": "Official IndiaAI Mission (MeitY) 4.5-hr self-paced course on FutureSkills Prime / iGOT Karmayogi — ₹0 official certificate.",
    },
    "ANDROID": {
        "title": "Android Anti-Theft 3-Lock Protection Checklist",
        "cta_keyword": "ANDROID",
        "pdf_url": f"{DEFAULT_VAULT_URL}guides/android-theft-protection.pdf",
        "details": "Settings -> Google -> All services -> Theft protection -> ON (Theft Detection Lock, Offline Lock, Remote Lock at android.com/lock).",
    },
}
BUILTIN_KEYWORD_PACKS["FREE"] = BUILTIN_KEYWORD_PACKS["STUDENT"]
BUILTIN_KEYWORD_PACKS["ANYTHING"] = BUILTIN_KEYWORD_PACKS["STUDENT"]
BUILTIN_KEYWORD_PACKS["PROMPT"] = BUILTIN_KEYWORD_PACKS["AI"]
BUILTIN_KEYWORD_PACKS["GUIDE"] = BUILTIN_KEYWORD_PACKS["AI"]
BUILTIN_KEYWORD_PACKS["LINK"] = BUILTIN_KEYWORD_PACKS["AI"]


def _clean_lines(text: str, max_lines: int = 3) -> str:
    if not text:
        return ""
    lines = []
    for raw in text.splitlines():
        s = raw.strip()
        if not s or s.startswith("#") or len(s) < 6:
            continue
        if re.match(r"^(\d+[\).\s]|[-•✅🔥👉]|step\s*\d+)", s, re.I):
            lines.append(s[:140])
        if len(lines) >= max_lines:
            break
    if lines:
        return " | ".join(lines)
    # Fallback first meaningful sentence
    flat = re.sub(r"\s+", " ", re.sub(r"#\w+", "", text)).strip()
    return flat[:200]


def extract_details_from_text(title: str = "", body: str = "") -> dict[str, Any]:
    """Extract CTA keyword, links, and concise actionable details directly from a video's own title/description/caption."""
    combined = f"{title}\n{body}".strip()
    kw_match = COMMENT_KW_EXTRACT_RE.search(combined)
    kw = kw_match.group(1).upper() if kw_match else ""

    urls = [
        u.rstrip(".,;:!?)")
        for u in URL_EXTRACT_RE.findall(combined)
        if not any(skip in u.lower() for skip in ("instagram.com/", "youtube.com/shorts", "youtu.be/"))
    ]

    builtin = BUILTIN_KEYWORD_PACKS.get(kw)
    if not builtin:
        for candidate_kw, pack in BUILTIN_KEYWORD_PACKS.items():
            if candidate_kw in ("AI", "FREE", "LINK", "GUIDE", "PROMPT", "ANYTHING"):
                continue
            # Require contextual domain match in title/body so ordinary words like 'safe' or 'build' never misfire on unrelated videos
            if candidate_kw == "BUILD" and not re.search(r"\b(website|site|deploy|bolt|landing)\b", combined, re.I):
                continue
            if candidate_kw == "VOICE" and not re.search(r"\b(voice|elevenlabs|tts|audio)\b", combined, re.I):
                continue
            if candidate_kw == "NOTES" and not re.search(r"\b(notebooklm|podcast|lecture|mind-?map)\b", combined, re.I):
                continue
            if candidate_kw == "AGENT" and not re.search(r"\b(n8n|agent|workflow|automati)\b", combined, re.I):
                continue
            if candidate_kw == "STUDENT" and not re.search(r"\b(college|student|github\s+pack|perks)\b", combined, re.I):
                continue
            if candidate_kw == "GOOGLE" and not re.search(r"\b(google\s+ai|ai\s+studio|gemini\s+cli)\b", combined, re.I):
                continue
            if candidate_kw == "DEEPFAKE" and not re.search(r"\b(deepfake|arup|210\s*crore|fake\s+video\s+call)\b", combined, re.I):
                continue
            if re.search(rf"\b{re.escape(candidate_kw)}\b", combined, re.I):
                builtin = pack
                kw = kw or candidate_kw
                break

    # Normalize any legacy 404 vault URLs to the live public vault
    urls = [
        re.sub(
            r"https?://(?:neuralvortex-ai\.github\.io/(?:vault|guides)|nkur0016\.github\.io/harmis-viral-factory)/?",
            DEFAULT_VAULT_URL,
            u,
            flags=re.I,
        )
        for u in urls
    ]

    has_guide = bool(urls or kw or builtin)
    primary_url = urls[0] if urls else (builtin["pdf_url"] if builtin else "")
    summary = _clean_lines(body) if has_guide else ""
    if has_guide and not summary and builtin:
        summary = builtin["details"]
    resolved_title = (title or "").strip() or (builtin["title"] if builtin else "")

    return {
        "has_guide": has_guide,
        "title": resolved_title[:120],
        "cta_keyword": kw,
        "primary_url": primary_url,
        "all_urls": urls[:4],
        "details": summary[:280],
    }


def build_and_save_catalog() -> dict[str, Any]:
    """Scan all local output folders, manifests, and PDF guides to build a complete per-video detail catalog."""
    entries: list[dict[str, Any]] = []
    seen_keys: set[str] = set()

    # 1. Built-in verified PDF guide packs
    for kw, pack in BUILTIN_KEYWORD_PACKS.items():
        if kw in ("FREE", "PROMPT", "GUIDE", "LINK"):
            continue
        key = f"pack:{kw}"
        seen_keys.add(key)
        entries.append({
            "key": key,
            "slug": kw.lower(),
            "title": pack["title"],
            "cta_keyword": kw,
            "primary_url": pack["pdf_url"],
            "details": pack["details"],
            "channel": "in1",
        })

    # 1b. Ingest site/drops.json (exact steps, summary, keyword & PDF url per drop)
    drops_file = ROOT / "site" / "drops.json"
    if drops_file.exists():
        try:
            drops_data = json.loads(drops_file.read_text(encoding="utf-8", errors="ignore"))
            for d in drops_data.get("drops", []):
                did = str(d.get("id") or "")
                key = f"drop:{did}"
                if not did or key in seen_keys:
                    continue
                seen_keys.add(key)
                rel_url = str(d.get("url") or "")
                full_url = rel_url if rel_url.startswith("http") else f"{DEFAULT_VAULT_URL}{rel_url.lstrip('/')}"
                steps_list = d.get("steps") or []
                step_str = " | ".join(f"{i+1}) {s}" for i, s in enumerate(steps_list[:3]))
                summary = str(d.get("summary") or "")
                detail_combined = f"{summary} — {step_str}".strip(" —") if step_str else summary
                entries.append({
                    "key": key,
                    "slug": did,
                    "title": str(d.get("title") or did),
                    "cta_keyword": str(d.get("keyword") or "LINK").upper(),
                    "primary_url": full_url,
                    "details": detail_combined[:280],
                    "channel": str(d.get("channel") or "in1"),
                })
        except Exception:
            pass

    # 2. Scan all meta.json / script.json files under C:\GAMES\project harmis\output, OpusDirector & D:\ factories
    scan_roots = [
        OUTPUT_DIR,
        Path(r"C:\Users\kurve\.gemini\antigravity\brain\0eb9c71c-1c87-40b7-99ea-eed722d37974\scratch"),
        Path(r"D:\viral-ai-factory\output"),
        Path(r"D:\stream-clip-factory\output"),
    ]
    for sroot in scan_roots:
        if not sroot.exists():
            continue
        meta_files = (
            list(sroot.glob("*/meta.json"))
            + list(sroot.glob("*/*/meta.json"))
            + list(sroot.glob("*/*/*/meta.json"))
            + list(sroot.glob("*/script.json"))
            + list(sroot.glob("*/*/script.json"))
        )
        for meta_file in meta_files:
            try:
                m = json.loads(meta_file.read_text(encoding="utf-8-sig", errors="ignore"))
            except Exception:
                continue
            title = str(m.get("title") or m.get("yt_title") or meta_file.parent.name)
            desc = str(m.get("description") or m.get("yt_description") or m.get("ig_caption") or "")
            slug = meta_file.parent.name
            key = f"meta:{slug}"
            if key in seen_keys:
                continue
            seen_keys.add(key)
            ext = extract_details_from_text(title, desc)
            guide_pdf = str(m.get("guide_pdf") or "").strip()
            local_pdf = meta_file.parent / "guide.pdf"
            if guide_pdf:
                ext["primary_url"] = guide_pdf if guide_pdf.startswith("http") else f"{DEFAULT_VAULT_URL}{guide_pdf.lstrip('/')}"
            elif local_pdf.exists() and ext["primary_url"] == DEFAULT_VAULT_URL:
                ext["primary_url"] = f"{DEFAULT_VAULT_URL}guides/{slug}.pdf"
            entries.append({
                "key": key,
                "slug": slug,
                "title": ext["title"],
                "cta_keyword": str(m.get("cta_keyword") or m.get("dm_keyword") or m.get("keyword") or ext["cta_keyword"]).upper(),
                "primary_url": str(m.get("guide_url") or m.get("link") or ext["primary_url"]),
                "details": str(m.get("dm_message") or ext["details"])[:280],
                "channel": str(m.get("alias") or m.get("channel_id") or "network"),
            })

    catalog = {
        "count": len(entries),
        "default_vault_url": DEFAULT_VAULT_URL,
        "entries": entries,
    }
    for target in (CATALOG_SITE_PATH, CATALOG_VAULT_PATH):
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(json.dumps(catalog, indent=2, ensure_ascii=False), encoding="utf-8")
        except OSError:
            pass
    return catalog


def viewer_wants_details(comment_text: str, video_keyword: str | None = None) -> bool:
    """Return True if the comment contains the video's CTA keyword (including human typos like 'Bulid' -> 'BUILD') OR asks for details/links/PDF/steps."""
    if not comment_text:
        return False
    if video_keyword:
        kw_up = video_keyword.strip().upper()
        if re.search(rf"\b{re.escape(kw_up)}\b", comment_text, re.I):
            return True
        if len(kw_up) >= 4:
            for tok in re.findall(r"[A-Za-z0-9_]{3,20}", comment_text.upper()):
                if SequenceMatcher(None, tok, kw_up).ratio() >= 0.75:
                    return True
    for known_kw in BUILTIN_KEYWORD_PACKS:
        if len(known_kw) >= 4:
            for tok in re.findall(r"[A-Za-z0-9_]{3,20}", comment_text.upper()):
                if SequenceMatcher(None, tok, known_kw).ratio() >= 0.80:
                    return True
    return bool(DETAIL_INTENT_RE.search(comment_text))


def resolve_for_video(
    title: str = "",
    description_or_caption: str = "",
    comment_text: str = "",
    db_row: tuple | None = None,
    catalog: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Return exact {has_guide, title, cta_keyword, link, details, dm_text, yt_reply} for a specific video."""
    # 1. Start from live description/caption extraction
    live = extract_details_from_text(title, description_or_caption)
    has_guide = bool(live.get("has_guide"))
    res_title = live["title"] or title
    res_kw = live["cta_keyword"]
    res_link = live["primary_url"]
    res_details = live["details"]

    # 2. Override with explicit DB row if logged at publish time: (cta_keyword, dm_message, link, meta)
    if db_row:
        db_kw, db_dm, db_link, db_meta = db_row[0], db_row[1], db_row[2], db_row[3]
        if db_kw or db_link:
            has_guide = True
        if db_kw:
            res_kw = str(db_kw).upper()
        if db_link:
            res_link = re.sub(
                r"https?://(?:neuralvortex-ai\.github\.io/(?:vault|guides)|nkur0016\.github\.io/harmis-viral-factory)/?",
                DEFAULT_VAULT_URL,
                str(db_link),
                flags=re.I,
            )
        if db_dm:
            res_details = str(db_dm).replace("{link}", res_link)
        if db_meta:
            try:
                mt = json.loads(db_meta).get("title")
                if mt:
                    res_title = str(mt)
            except Exception:
                pass

    # 3. Fuzzy-match against catalog ONLY by THIS video's own title (never let a viewer comment hijack another video's pack!)
    if title and not res_link:
        cat = catalog or (
            json.loads(CATALOG_SITE_PATH.read_text(encoding="utf-8"))
            if CATALOG_SITE_PATH.exists()
            else build_and_save_catalog()
        )
        best_ratio = 0.0
        best_entry = None
        for entry in cat.get("entries", []):
            ratio = SequenceMatcher(None, title.lower(), str(entry.get("title", "")).lower()).ratio()
            if ratio > best_ratio:
                best_ratio = ratio
                best_entry = entry
        if best_entry and best_ratio >= 0.62 and best_entry.get("primary_url"):
            has_guide = True
            res_link = re.sub(
                r"https?://(?:neuralvortex-ai\.github\.io/(?:vault|guides)|nkur0016\.github\.io/harmis-viral-factory)/?",
                DEFAULT_VAULT_URL,
                str(best_entry.get("primary_url")),
                flags=re.I,
            )
            res_details = res_details or best_entry.get("details", "")
            res_kw = res_kw or str(best_entry.get("cta_keyword") or "GUIDE").upper()

    if has_guide and not res_link:
        bp = BUILTIN_KEYWORD_PACKS.get(res_kw)
        res_link = bp["pdf_url"] if bp else DEFAULT_VAULT_URL

    if not has_guide:
        return {
            "has_guide": False,
            "title": res_title,
            "cta_keyword": "",
            "link": "",
            "details": "",
            "dm_text": "",
            "yt_reply": "",
        }

    detail_block = f"\n📌 Quick Steps: {res_details}" if res_details else ""
    dm_text = (
        f"👋 Pehle @neuralvortex_ai ko FOLLOW zaroor kar lena!\n\n"
        f"🎁 {res_title}{detail_block}\n\n"
        f"🔗 Direct PDF / Official Link:\n{res_link}\n\n"
        f"Koi bhi step atke toh yahin DM mein pooch sakte ho 🚀"
    ).strip()

    # Clean newlines and stray URLs out of inline summary so YouTube replies never cut a URL in half
    clean_inline = re.sub(r"https?://\S+", "", res_details or "")
    clean_inline = re.sub(r"\s+", " ", clean_inline).strip(" -|•:🎁🔗")
    if clean_inline.lower().startswith(res_title[:30].lower()):
        clean_inline = clean_inline[len(res_title):].strip(" -|•:🎁🔗")
    short_detail = f" ({clean_inline[:95].rstrip()})" if clean_inline else ""
    yt_reply = f"Ye rahi is video ki poori detail{short_detail} 👉 {res_link} 🔥 Subscribe zaroor kar lena!"
    if len(yt_reply) > 280:
        yt_reply = f"Ye rahi is video ki exact Free PDF Guide & steps 👉 {res_link} 🔥 Subscribe zaroor kar lena!"

    return {
        "has_guide": True,
        "title": res_title,
        "cta_keyword": res_kw or "GUIDE",
        "link": res_link,
        "details": res_details,
        "dm_text": dm_text[:950],
        "yt_reply": yt_reply[:280],
    }

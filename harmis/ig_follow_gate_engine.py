"""Safe SQLite DB Row Repair for Instagram Reel Guide Mappings (Zero Unofficial Private-API Usage)."""
from __future__ import annotations

import sqlite3
from .config import ROOT

DB_PATH = ROOT / "production_log.db"
DEFAULT_VAULT = "https://nkur0016.github.io/vault/"

EXPLICIT_REEL_PACKS: dict[str, dict[str, str]] = {
    "DgVFgGLusDA": {
        "cta_keyword": "BUILD",
        "link": f"{DEFAULT_VAULT}guides/free-ai-website-kit.pdf",
        "details": "1) Google AI Studio / Bolt mein layout prompt dalein  2) Clean HTML/React export karein  3) Cloudflare Pages / GitHub Pages par ₹0 mein 1-click live deploy karein.",
    },
    "DgCZbyVODBQ": {
        "cta_keyword": "AI",
        "link": f"{DEFAULT_VAULT}guides/mirror-prompts-playbook.pdf",
        "details": "3-Step Mirror Prompting Framework + 25 copy-paste prompts for coding, study, research & content.",
    },
    "DgCP0jyOIGP": {
        "cta_keyword": "SAFE",
        "link": f"{DEFAULT_VAULT}guides/digital-arrest-scam.pdf",
        "details": "Police/CBI/RBI kabhi WhatsApp video call par 'Digital Arrest' nahi karte. National Cyber Helpline: 1930 | cybercrime.gov.in.",
    },
    "Df-MTKxuGHo": {
        "cta_keyword": "STUDENT",
        "link": f"{DEFAULT_VAULT}guides/github-student-pack.pdf",
        "details": "College ID / Admission receipt se GitHub Copilot Pro, JetBrains IDEs, Domains & Cloud Credits ₹0 mein activate karne ke exact steps.",
    },
}


def repair_instagram_db_rows() -> int:
    if not DB_PATH.exists():
        return 0
    fixed = 0
    with sqlite3.connect(str(DB_PATH)) as con:
        for code, pack in EXPLICIT_REEL_PACKS.items():
            cur = con.execute(
                "SELECT id, cta_keyword, link, dm_message FROM posts WHERE platform='instagram' AND remote_id=?",
                (code,),
            ).fetchone()
            if cur:
                pid, kw, lnk, dm = cur
                if lnk != pack["link"] or not dm or kw == "ANYTHING":
                    con.execute(
                        "UPDATE posts SET cta_keyword=?, link=?, dm_message=? WHERE id=?",
                        (pack["cta_keyword"], pack["link"], pack["details"], pid),
                    )
                    fixed += 1
        con.commit()
    return fixed

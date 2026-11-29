"""Build the 4-page AI Deepfake Defense Playbook PDF and register in site/drops.json."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from guide_builder import build
from harmis.daily import _register_drop

SPEC = {
    "slug": "deepfake-heist-defense",
    "category": "AI Safety",
    "title": "The AI Deepfake Defense Playbook",
    "subtitle": "Lessons from the ₹210 Crore (HK$200M) Arup Deepfake Video Call Heist + The 3-Second Human Firewall.",
    "summary": "How scammers faked an entire executive Zoom room to steal $25.6M without hacking a firewall — and the exact 3-step defense for families & teams in India.",
    "steps": [
        "Set an offline 2-word Family / Team Safe Word never typed online",
        "On any urgent video/voice money request: cut the call & callback the saved number",
        "For Indian fraud emergencies: dial 1930 immediately & report at cybercrime.gov.in",
    ],
    "pages": [
        {
            "title": "01 · Anatomy of the ₹210 Crore Ghost Call (2024)",
            "cards": [
                {"h": "What Really Happened at Arup Hong Kong", "pill": "VERIFIED CASE", "tone": "r",
                 "p": "Attackers scraped public conference videos of senior executives, sent a confidential CFO email, and staged a multi-person AI deepfake video conference. Zero servers were hacked — 15 transfers drained HK$200M ($25.6M)."},
                {"h": "Why Even Smart People Fall For It", "pill": "PSYCHOLOGY", "tone": "o",
                 "p": "The analyst suspected phishing at first — but seeing multiple familiar faces & voices together triggered instant social proof and shut down skepticism."},
            ],
            "steps": [
                "Never treat seeing a face on a video call as final identity proof",
                "Extreme secrecy + urgency ('tell nobody, send now') is always a red flag",
                "Verify every high-value request through a second independent channel",
            ],
        },
        {
            "title": "02 · Spot Live AI Deepfakes In 5 Seconds",
            "cards": [
                {"h": "Visual & Motion Tell-Tales", "pill": "DETECT", "tone": "b",
                 "p": "Ask the caller to turn their head sideways 90 degrees or wave a hand slowly across their face — real-time face-swap meshes often glitch at side profiles and occlusions."},
                {"h": "Audio & Latency Clues", "pill": "AUDIO CHECK", "tone": "g",
                 "p": "Unnatural micro-delays before answering unexpected off-script questions, overly smooth background noise, or refusal to answer personal offline trivia."},
            ],
            "steps": [
                "Ask an unexpected off-script question about a shared offline memory",
                "Ask them to wave a hand slowly across their face if on video",
                "Never rely on caller ID or WhatsApp display photos",
            ],
        },
        {
            "title": "03 · The 3-Second Human Firewall",
            "cards": [
                {"h": "Rule 1 — Offline 2-Word Code", "pill": "AI-PROOF", "tone": "g",
                 "p": "Agree in person on 2 random words with parents, siblings, and finance teammates. Never send those words in WhatsApp, SMS, or email."},
                {"h": "Rule 2 — Cut & Callback", "pill": "MANDATORY", "tone": "b",
                 "p": "Disconnect the incoming panic call and dial the person back using the number already saved in your phonebook."},
            ],
            "steps": [
                "Set your 2-word code with family tonight",
                "Tell parents: no official police/CBI/ED conducts 'Digital Arrest' over video call",
                "Add dual-approval callback rules for any business payment transfer",
            ],
        },
        {
            "title": "04 · India Emergency Action Kit (Golden Hour)",
            "cards": [
                {"h": "Call 1930 Within 60 Minutes", "pill": "EMERGENCY", "tone": "r",
                 "p": "National Cyber Crime Helpline 1930 coordinates with banks to freeze stolen transfers before funds exit the banking network."},
                {"h": "Official Govt Portals", "pill": "BOOKMARK", "tone": "g",
                 "p": "Financial fraud: https://cybercrime.gov.in · Suspicious scam calls/WhatsApp: https://sancharsaathi.gov.in (Chakshu)."},
            ],
            "steps": [
                "Save 1930 on every family member's speed dial",
                "Bookmark cybercrime.gov.in and sancharsaathi.gov.in",
                "Follow @neuralvortex_ai for weekly verified AI case studies & safety shields",
            ],
            "foot": "Verified case study & safety guide by @neuralvortex_ai · Sources: Hong Kong Police, CNN, BBC, Arup (May 2024)",
        },
    ],
}

if __name__ == "__main__":
    out = build(SPEC)
    _register_drop(SPEC, out.with_suffix(".pdf").name)
    print("PDF BUILT:", out.with_suffix(".pdf"))

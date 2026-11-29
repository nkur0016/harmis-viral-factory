"""Build the 3 remaining 4-page PDFs + render Editorial Days 3, 4, 5 + build 16:9 5-Day Compilation."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from guide_builder import build as build_guide
from harmis.daily import _register_drop
from harmis.editorial import build as build_editorial
from harmis.longform import build_longform

GUIDES = [
    {
        "slug": "ai-voice-scam-shield",
        "category": "Safety",
        "title": "The Family AI Voice Scam Shield",
        "subtitle": "Stop 3-second AI voice cloning scams with a 2-word offline safe code, callback drill, and Chakshu + 1930.",
        "summary": "Set up a 2-word offline family safe code, practice the hang-up-and-callback rule, avoid silent spam recording calls, and report on Chakshu / 1930.",
        "steps": [
            "Pick a 2-word offline family safe code never typed on WhatsApp or social media",
            "On any urgent money call: hang up immediately and callback their saved number",
            "Report spam/scam numbers on sancharsaathi.gov.in (Chakshu) and dial 1930 for financial loss",
        ],
        "pages": [
            {
                "title": "01 · How 3-Second AI Voice Cloning Works",
                "cards": [
                    {"h": "Where Scammers Get Your Voice", "pill": "HIGH RISK", "tone": "r",
                     "p": "Public Instagram Reels, YouTube videos, WhatsApp voice notes, and silent spam calls where you repeatedly say 'Hello?'."},
                    {"h": "The Panic Trigger", "pill": "WARNING", "tone": "o",
                     "p": "Scammers pair a cloned voice with fake emergencies: road accident, police arrest, or lost wallet to force an instant UPI transfer."},
                ],
                "steps": [
                    "Pause 10 seconds whenever any caller demands immediate money",
                    "Never trust caller ID alone — spoofed numbers & WhatsApp DP photos are easily faked",
                    "Ask a question only the real person knows offline",
                ],
            },
            {
                "title": "02 · Set Up Your 2-Word Family Safe Word",
                "cards": [
                    {"h": "Good Safe Word Rules", "pill": "VERIFIED", "tone": "g",
                     "p": "Two random offline words (e.g., an old pet nickname + childhood street). Never post it in chats, bios, or emails."},
                    {"h": "Mandatory Callback Drill", "pill": "ESSENTIAL", "tone": "b",
                     "p": "Even if the voice sounds 100% real, hang up and dial the family member's saved contact or start a live video call."},
                ],
                "steps": [
                    "Agree on your 2-word safe code in person at dinner today",
                    "Tell parents & grandparents: no safe word = zero money sent",
                    "Practice once so nobody hesitates during real panic",
                ],
            },
            {
                "title": "03 · Handle Silent Unknown Calls Safely",
                "cards": [
                    {"h": "Stop Repeating 'Hello, Yes'", "pill": "PRIVACY", "tone": "o",
                     "p": "If an unknown call stays silent for 2 seconds, cut the line instead of giving clear spoken phrases."},
                    {"h": "Enable Built-In Call Filtering", "pill": "OFFICIAL", "tone": "g",
                     "p": "Turn ON WhatsApp Silence Unknown Callers and carrier DND / spam filtering on parents' phones."},
                ],
                "steps": [
                    "Wait 2 seconds on unknown numbers — let the caller speak first",
                    "Disconnect silent robo-calls immediately",
                    "Keep personal social profiles private if you don't publish publicly",
                ],
            },
            {
                "title": "04 · Official Indian Reporting Portals",
                "cards": [
                    {"h": "Sanchar Saathi — Chakshu", "pill": "GOVT PORTAL", "tone": "g",
                     "p": "Report suspected fraud calls/SMS/WhatsApp numbers at https://sancharsaathi.gov.in even before money is lost."},
                    {"h": "1930 + cybercrime.gov.in", "pill": "EMERGENCY", "tone": "r",
                     "p": "If any money was transferred, dial 1930 within 60 minutes (Golden Hour) to trigger bank account freeze."},
                ],
                "steps": [
                    "Save 1930 in every family phone today",
                    "Bookmark https://sancharsaathi.gov.in and https://cybercrime.gov.in",
                    "Follow @neuralvortex_ai for weekly verified AI & cyber safety guides",
                ],
                "foot": "Verified family safety kit by @neuralvortex_ai · Official govt portals: sancharsaathi.gov.in & 1930",
            },
        ],
    },
    {
        "slug": "student-free-stack-2026",
        "category": "Students",
        "title": "₹1,00,000+ Free Student AI & Dev Stack (2026)",
        "subtitle": "100% official developer, AI, cloud & govt certificate programs unlocked with a valid student ID.",
        "summary": "Claim GitHub Student Developer Pack (Copilot, JetBrains, domain, $100 Azure), Google AI Plus 1-year student offer, and MeitY YUVA AI free certificate safely.",
        "steps": [
            "Verify student status at education.github.com/pack for Copilot, JetBrains & $100 Azure",
            "Claim Google AI Plus 1-year free at gemini.google/students (set Month-11 reminder!)",
            "Enroll free in MeitY YUVA AI for ALL on FutureSkills Prime / iGOT Karmayogi",
        ],
        "pages": [
            {
                "title": "01 · GitHub Student Developer Pack (₹80,000+ Value)",
                "cards": [
                    {"h": "What You Unlock Free", "pill": "OFFICIAL", "tone": "g",
                     "p": "GitHub Copilot Student plan, JetBrains All Products Pack (PyCharm, IntelliJ, WebStorm), 1-year domain (.me/.tech), $100 Microsoft Azure credit (18+), DigitalOcean credit."},
                    {"h": "Pass Verification First Try", "pill": "PRO TIP", "tone": "b",
                     "p": "Upload a crisp, well-lit photo of your dated college ID card or fee receipt, turn ON browser location matching your campus, and enable 2FA on GitHub first."},
                ],
                "steps": [
                    "Sign in at https://education.github.com/pack",
                    "Add your school/college email (or prepare your dated student ID)",
                    "Complete verification — benefits unlock within minutes to a few days",
                ],
            },
            {
                "title": "02 · Google AI Plus — 1 Year Free For Students",
                "cards": [
                    {"h": "What's Included", "pill": "LIMITED TIME", "tone": "o",
                     "p": "Eligible 18+ university students get 2x Gemini limits, NotebookLM study boosts, and 400 GB Google One storage for 12 months at ₹0 (offer deadline: 31 Dec 2026)."},
                    {"h": "Avoid The Auto-Renew Charge", "pill": "IMPORTANT", "tone": "r",
                     "p": "After 12 months it auto-renews at ₹399/month. Immediately set a Month-11 calendar alarm to cancel before renewal."},
                ],
                "steps": [
                    "Open https://gemini.google/students using your personal Google account",
                    "Complete SheerID student verification & payment mandate",
                    "Add a calendar reminder 11 months from today: 'Review Google AI Plus'",
                ],
            },
            {
                "title": "03 · YUVA AI for ALL — Free Govt AI Certificate",
                "cards": [
                    {"h": "Backed by MeitY / IndiaAI Mission", "pill": "100% FREE", "tone": "g",
                     "p": "Self-paced 4.5-hour AI literacy program across 6 practical modules (zero coding required) with an official shareable certificate."},
                    {"h": "Beware Paid Fake Websites", "pill": "SCAM ALERT", "tone": "r",
                     "p": "Never pay any third-party site or agent for this certificate — enrollment is 100% ₹0 on official govt platforms."},
                ],
                "steps": [
                    "Visit FutureSkills Prime (futureskillsprime.in) or iGOT Karmayogi",
                    "Search 'YUVA AI for ALL' and enroll at ₹0",
                    "Finish all 6 modules + assessment and add the credential to LinkedIn",
                ],
            },
            {
                "title": "04 · Bonus Official Free Perks",
                "cards": [
                    {"h": "Canva for Education & Notion Plus", "pill": "BONUS", "tone": "b",
                     "p": "Verified school/edu emails also unlock Notion Plus educational plans, Figma Education, and Canva Education (where institution-eligible)."},
                    {"h": "Free Hosting Forever", "pill": "DEPLOY ₹0", "tone": "g",
                     "p": "Host portfolios & side projects free on GitHub Pages, Cloudflare Pages, or Vercel Hobby tier."},
                ],
                "steps": [
                    "Bookmark all official domains — never use cracked software",
                    "Keep a clean PDF copy of your current semester ID",
                    "Follow @neuralvortex_ai for new verified student drops",
                ],
                "foot": "Verified 2026 student perks by @neuralvortex_ai · Programs are run by their official providers and subject to eligibility",
            },
        ],
    },
    {
        "slug": "phone-sim-shield-2026",
        "category": "Privacy",
        "title": "The 60-Second 3-Lock Phone & SIM Shield",
        "subtitle": "Zero third-party apps needed: WhatsApp IP Protect, Android Theft Lock, and Sanchar Saathi SIM Audit.",
        "summary": "Lock down your smartphone in 60 seconds using official built-in WhatsApp privacy toggles, Android Theft Detection Lock, and the govt Sanchar Saathi portal.",
        "steps": [
            "WhatsApp Privacy -> Silence Unknown Callers + Advanced -> Protect IP Address in Calls",
            "Android Settings -> Google -> Theft Protection -> Theft Detection Lock + Offline Device Lock",
            "Visit sancharsaathi.gov.in (TAFCOP) -> check & disconnect unauthorized SIMs on your name",
        ],
        "pages": [
            {
                "title": "01 · Lock 1 — WhatsApp Call IP & Spam Shield",
                "cards": [
                    {"h": "Protect IP Address in Calls", "pill": "BUILT-IN", "tone": "g",
                     "p": "Relays WhatsApp calls through WhatsApp servers so strangers cannot extract your IP address or rough location during a call."},
                    {"h": "Silence Unknown Callers + 2FA", "pill": "ESSENTIAL", "tone": "b",
                     "p": "Stops spam & international scam rings from interrupting you while still logging missed calls; 6-digit PIN prevents SIM-swap account takeover."},
                ],
                "steps": [
                    "Open WhatsApp -> Settings -> Privacy -> Calls -> ON 'Silence unknown callers'",
                    "Privacy -> Advanced -> ON 'Protect IP address in calls'",
                    "Account -> Two-step verification -> Set a 6-digit PIN + recovery email",
                ],
            },
            {
                "title": "02 · Lock 2 — Android Theft & Offline Device Lock",
                "cards": [
                    {"h": "Theft Detection Lock (Android 10+)", "pill": "GOOGLE OFFICIAL", "tone": "g",
                     "p": "Uses on-device sensors & AI to detect sudden snatch-and-run motion and instantly locks your screen before a thief touches UPI apps."},
                    {"h": "Offline Lock + Remote Lock", "pill": "MUST-ENABLE", "tone": "o",
                     "p": "Auto-locks the phone shortly after a thief turns on Airplane Mode; Remote Lock lets you lock your phone via android.com/lock using just your verified phone number."},
                ],
                "steps": [
                    "Settings -> Google -> All services -> Theft protection",
                    "Turn ON Theft Detection Lock & Offline Device Lock",
                    "Set up Remote Lock and confirm Find Hub / Find My Device is ON (Note: not available on Android Go)",
                ],
            },
            {
                "title": "03 · Lock 3 — Sanchar Saathi SIM Card Audit (TAFCOP)",
                "cards": [
                    {"h": "Spot Fake SIMs On Your Aadhaar", "pill": "GOVT PORTAL", "tone": "r",
                     "p": "Fraudsters sometimes issue extra SIM cards using leaked KYC copies. Sanchar Saathi (DoT, Govt of India) lists every mobile number issued in your name."},
                    {"h": "Instant Disconnect Request", "pill": "OFFICIAL", "tone": "g",
                     "p": "Select any unknown number, tap 'Not My Number', and submit — telecom operators are required to re-verify and disconnect unauthorized SIMs."},
                ],
                "steps": [
                    "Open https://sancharsaathi.gov.in -> Citizen Centric Services -> Know Your Mobile Connections",
                    "Enter your 10-digit mobile number + Captcha + OTP",
                    "Review the list and report any unrecognized numbers via 'Not My Number'",
                ],
            },
            {
                "title": "04 · Bonus — Lock Your Aadhaar Biometrics",
                "cards": [
                    {"h": "Prevent AEPS Fingerprint Fraud", "pill": "BONUS SHIELD", "tone": "b",
                     "p": "Locking biometrics in the official mAadhaar app or myaadhaar.uidai.gov.in blocks unauthorized fingerprint withdrawals; unlock temporarily whenever needed."},
                    {"h": "Do This For Parents Too", "pill": "SHARE", "tone": "o",
                     "p": "Take 2 minutes this weekend to enable all 3 locks on your parents' smartphones."},
                ],
                "steps": [
                    "Turn on all 3 locks on your primary phone today",
                    "Check Sanchar Saathi once every 6 months",
                    "Follow @neuralvortex_ai for daily verified tech & privacy checklists",
                ],
                "foot": "Verified privacy guide by @neuralvortex_ai · Official links: sancharsaathi.gov.in · android.com/lock · uidai.gov.in",
            },
        ],
    },
]

SCRIPTS = [
    ROOT / "output" / "2026-11-24_ai-voice-clone-scam-editorial" / "script.json",
    ROOT / "output" / "2026-11-25_free-student-stack-editorial" / "script.json",
    ROOT / "output" / "2026-11-26_whatsapp-sanchar-shield-editorial" / "script.json",
]

ALL_5_FOLDERS = [
    ROOT / "output" / "2026-11-22_mirror-prompt-editorial",
    ROOT / "output" / "2026-11-22_upi-scam-shield-editorial",
    ROOT / "output" / "2026-11-24_ai-voice-clone-scam-editorial",
    ROOT / "output" / "2026-11-25_free-student-stack-editorial",
    ROOT / "output" / "2026-11-26_whatsapp-sanchar-shield-editorial",
]


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "all"
    if mode in ("pdfs", "all"):
        for g in GUIDES:
            out = build_guide(g)
            pdf_name = out.with_suffix(".pdf").name
            _register_drop(g, pdf_name)
            print("[5day] PDF ready:", pdf_name, flush=True)

    if mode in ("render", "all"):
        for sp in SCRIPTS:
            s = json.loads(sp.read_text(encoding="utf-8-sig"))
            mp4 = sp.parent / "video.mp4"
            if mp4.exists() and s.get("status") == "rendered":
                print("[5day] already rendered:", sp.parent.name, flush=True)
                continue
            print("[5day] rendering:", sp.parent.name, flush=True)
            build_editorial(sp.resolve())
            s["status"] = "rendered"
            sp.write_text(json.dumps(s, ensure_ascii=False, indent=2), encoding="utf-8")
            print("[5day] DONE:", sp.parent.name, flush=True)

        # Build 16:9 YouTube Long-Form compilation of all 5 Editorial videos
        if all((f / "video.mp4").exists() for f in ALL_5_FOLDERS):
            out_lf = ROOT / "output" / "2026-11-22_5-day-ai-safety-masterclass"
            build_longform(ALL_5_FOLDERS, out_lf, "5 AI Systems, Scam Shields & Free Student Tools (2026 Masterclass)")
            print("[5day] Long-Form 16:9 Masterclass DONE!", flush=True)


if __name__ == "__main__":
    main()

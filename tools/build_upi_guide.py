"""Build the 4-page UPI Scam Shield PDF guide and register in site/drops.json."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from guide_builder import build
from harmis.daily import _register_drop

SPEC = {
    "slug": "upi-scam-shield",
    "category": "Safety",
    "title": "The 3-Second UPI Scam Shield",
    "subtitle": "How to spot fake payment screenshots, collect-request traps, and freeze stolen funds fast in India.",
    "summary": "Spot fake PhonePe/GPay screenshot apps, follow the NPCI Zero-PIN rule for receiving money, and freeze fraudulent transfers via 1930 in the Golden Hour.",
    "steps": [
        "Verify credit inside your own bank/UPI app + 12-digit UTR number",
        "Never enter UPI PIN or scan a QR code to RECEIVE money",
        "Call 1930 immediately & report on cybercrime.gov.in if scammed",
    ],
    "pages": [
        {
            "title": "01 · Spot Fake UPI Payment Screenshots",
            "cards": [
                {
                    "h": "Why Green Ticks Fool People",
                    "pill": "HIGH RISK",
                    "tone": "r",
                    "p": "Spoof Android apps mimic PhonePe, GPay and Paytm layouts, play fake payment chimes, and generate realistic receipts in seconds.",
                },
                {
                    "h": "The 3-Second Bank Rule",
                    "pill": "VERIFIED",
                    "tone": "g",
                    "p": "Never trust the payer screen or plain text SMS. Always open your own bank/UPI app and confirm the credit + 12-digit UTR ID.",
                },
            ],
            "steps": [
                "Open your own UPI app or bank statement and refresh Transactions",
                "Confirm Status says Success/Completed (never Pending or Processing)",
                "Verify the 12-digit UTR / Reference Number is logged on your side",
            ],
        },
        {
            "title": "02 · The Collect Request & QR Code Trap",
            "cards": [
                {
                    "h": "NPCI / RBI Golden Rule",
                    "pill": "OFFICIAL",
                    "tone": "g",
                    "p": "Entering your UPI PIN ONLY sends money OUT of your account. You NEVER enter a PIN or scan a QR code to receive money.",
                },
                {
                    "h": "Common Scammer Scripts",
                    "pill": "WARNING",
                    "tone": "r",
                    "p": "'I sent ₹10,000 by mistake instead of ₹1,000' · 'Scan this QR to get your payment' · 'Approve this refund request'.",
                },
            ],
            "steps": [
                "Immediately Decline unknown UPI Collect Requests",
                "Never install screen-sharing apps (AnyDesk, TeamViewer, QuickSupport)",
                "If someone claims they sent extra money, confirm it inside your own bank app first",
            ],
        },
        {
            "title": "03 · Golden Hour Action Plan (If Scammed)",
            "cards": [
                {
                    "h": "Call 1930 Immediately",
                    "pill": "EMERGENCY",
                    "tone": "r",
                    "p": "Reporting within the first 60 minutes lets Cyber Crime cells alert banks and place a lien/freeze before scammers withdraw cash.",
                },
                {
                    "h": "File at cybercrime.gov.in",
                    "pill": "OFFICIAL PORTAL",
                    "tone": "b",
                    "p": "Keep Transaction ID (UTR), scammer UPI ID / phone number, exact timestamp, and bank statement screenshot ready.",
                },
            ],
            "steps": [
                "Dial 1930 (National Cyber Crime Helpline — 24x7)",
                "Submit full details at https://cybercrime.gov.in",
                "Call your bank fraud helpline to raise a UPI dispute & block compromised access",
            ],
        },
        {
            "title": "04 · Family Safety Checklist (Share This)",
            "cards": [
                {
                    "h": "Protect Parents & Shopkeepers",
                    "pill": "SHARE",
                    "tone": "o",
                    "p": "Most UPI scams succeed because scammers create urgency or rush you at the counter. Pause for 3 seconds every time.",
                },
                {
                    "h": "Save Official Contacts Now",
                    "pill": "FREE KIT",
                    "tone": "g",
                    "p": "Helpline: 1930 · Portal: cybercrime.gov.in · Telecom Fraud: sancharsaathi.gov.in · Daily guides: @neuralvortex_ai",
                },
            ],
            "steps": [
                "Save 1930 in every family member's phone under 'Cyber Police'",
                "Enable UPI daily transaction limits inside your bank app",
                "Follow @neuralvortex_ai for weekly verified safety alerts",
            ],
            "foot": "Educational safety guide by @neuralvortex_ai · Official Indian govt portals: cybercrime.gov.in & 1930",
        },
    ],
}

if __name__ == "__main__":
    out = build(SPEC)
    _register_drop(SPEC, out.with_suffix(".pdf").name)
    print("PDF BUILT:", out.with_suffix(".pdf"))

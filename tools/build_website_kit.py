"""Build the 4-page Free AI Website Starter Kit PDF (Comment BUILD) and register in site/drops.json."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from guide_builder import build
from harmis.daily import _register_drop

SPEC = {
    "slug": "free-ai-website-kit",
    "category": "AI Builder",
    "title": "Free AI Website Starter Kit (₹0 Forever)",
    "subtitle": "Copy-paste Master Prompt + 30-second Cloudflare Pages & GitHub Pages free HTTPS deploy guide.",
    "summary": "Build a sharp, mobile-responsive portfolio or business landing page in 5 minutes using free Gemini/Claude and host it free forever with HTTPS on Cloudflare Pages.",
    "steps": [
        "Copy the Master Prompt from Page 1 and fill in your name, skills & links",
        "Paste into free Gemini (gemini.google.com) or Claude (claude.ai) and save as index.html",
        "Drag & drop the folder onto Cloudflare Pages (pages.cloudflare.com) for a free live HTTPS URL",
    ],
    "pages": [
        {
            "title": "01 · Copy-Paste Master Website Prompt",
            "cards": [
                {"h": "Paste Into Free Gemini or Claude", "pill": "COPY THIS", "tone": "g",
                 "p": "'Build a single self-contained index.html portfolio website for [YOUR NAME], a [YOUR ROLE / STUDENT / FREELANCER] in [CITY]. Style: ultra-clean Apple editorial light theme, Plus Jakarta Sans font, dark-teal + gold accents, hero section, 3 featured projects, skills grid, WhatsApp/Email contact CTA, 100% mobile responsive, smooth scroll animations, zero external build tools.'"},
                {"h": "Pro Refinement Prompt (2nd Pass)", "pill": "10X UPGRADE", "tone": "b",
                 "p": "'Review the page like a senior UI designer. Improve mobile spacing, add crisp hover micro-interactions, meta OpenGraph tags, and a working contact form via Formspree free tier.'"},
            ],
            "steps": [
                "Open gemini.google.com or claude.ai (free accounts work)",
                "Paste the Master Prompt above with your real details",
                "Copy the generated code and save it inside a new folder as index.html",
            ],
        },
        {
            "title": "02 · Launch Live In 30 Seconds (₹0 Hosting Forever)",
            "cards": [
                {"h": "Option A: Cloudflare Pages (Fastest — Direct Upload)", "pill": "RECOMMENDED", "tone": "g",
                 "p": "Free unlimited bandwidth, global CDN, automatic SSL/HTTPS, and zero coding/Git needed via Drag & Drop Upload."},
                {"h": "Option B: GitHub Pages", "pill": "FREE FOREVER", "tone": "b",
                 "p": "Upload index.html to a public GitHub repo -> Settings -> Pages -> Deploy from main branch."},
            ],
            "steps": [
                "Create a free account at https://dash.cloudflare.com -> Workers & Pages -> Create -> Pages -> Upload assets",
                "Name your project (e.g. yourname) and drag & drop the folder containing index.html",
                "Click Deploy — your live HTTPS site (https://yourname.pages.dev) goes online in 30 seconds!",
            ],
        },
        {
            "title": "03 · Make It Look Like a ₹50,000 Agency Site",
            "cards": [
                {"h": "Free Contact Form (Zero Backend)", "pill": "FREE TOOL", "tone": "o",
                 "p": "Sign up free at formspree.io or web3forms.com and drop your endpoint into the HTML <form> so client inquiries arrive directly in your Gmail."},
                {"h": "Optional Free Custom Domain (Students)", "pill": "STUDENT PERK", "tone": "g",
                 "p": "Verified students can claim a 1-year free .me or .tech domain inside education.github.com/pack and connect it to Cloudflare Pages in 2 clicks."},
            ],
            "steps": [
                "Test your live URL on your own phone to verify tap targets and readability",
                "Add your live link to your Instagram Bio, LinkedIn Featured, and Resume PDF",
                "Update anytime by editing index.html and re-uploading in 10 seconds",
            ],
        },
        {
            "title": "04 · 5 More Sites You Can Build Today",
            "cards": [
                {"h": "Turn This Into Freelance Income", "pill": "EVERGREEN SKILL", "tone": "g",
                 "p": "Local gyms, cafes, tuition centers, photographers, and creators gladly pay ₹3,000–₹15,000 for a fast mobile website + Google Maps & WhatsApp booking button."},
                {"h": "Keep Upgrading With @neuralvortex_ai", "pill": "DAILY KITS", "tone": "b",
                 "p": "Follow @neuralvortex_ai for evergreen AI workflows, free builder kits, and zero-cost automation blueprints."},
            ],
            "steps": [
                "Build your own portfolio today using Page 1 & Page 2",
                "Create 2 sample demos (a local cafe + a freelancer page) to pitch clients",
                "Share this guide with a friend who still pays monthly for website builders!",
            ],
            "foot": "Evergreen AI Builder Kit by @neuralvortex_ai · 100% official free tiers (Cloudflare Pages, GitHub Pages, Gemini/Claude)",
        },
    ],
}

if __name__ == "__main__":
    out = build(SPEC)
    _register_drop(SPEC, out.with_suffix(".pdf").name)
    print("PDF BUILT:", out.with_suffix(".pdf"))

"""Build the 4-page Free 24/7 Personal AI Agent Starter Kit PDF (Comment AGENT) and register in site/drops.json."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from guide_builder import build
from harmis.daily import _register_drop

SPEC = {
    "slug": "free-ai-agent-kit",
    "category": "AI Automation",
    "title": "Build a 24/7 Personal AI Agent (₹0 Forever)",
    "subtitle": "Connect free open-source n8n + Free Google Gemini 2.5 Flash API to auto-summarize emails, run Telegram bots & automate workflows.",
    "summary": "Stop paying ₹2,500/month for Zapier or Make. Self-host open-source n8n locally or on a free cloud tier and pair it with Google AI Studio's free Gemini API key to build 24/7 personal AI agents.",
    "steps": [
        "Run n8n free locally with 1 command: npx n8n (or Docker / free Render & HuggingFace tier)",
        "Create a free Gemini API key at aistudio.google.com/apikey (no credit card required)",
        "Import any of the 3 starter workflows below -> connect Gmail, Telegram, or Google Sheets -> Activate!",
    ],
    "pages": [
        {
            "title": "01 · 2-Minute ₹0 Setup (n8n + Free Gemini API)",
            "cards": [
                {"h": "Open-Source Workflow Canvas: n8n", "pill": "FREE SELF-HOST", "tone": "g",
                 "p": "Run locally via 'npx n8n' (opens http://localhost:5678) or Docker ('docker run -p 5678:5678 n8nio/n8n'). Zero task limits, 400+ native integrations, built-in AI Agent node."},
                {"h": "Free AI Brain: Google AI Studio (Gemini 2.5 Flash)", "pill": "₹0 API KEY", "tone": "b",
                 "p": "Visit https://aistudio.google.com/apikey -> Create API Key -> paste into n8n's 'Google Gemini Chat Model' credential. Free tier covers daily personal automations at zero cost."},
            ],
            "steps": [
                "Install Node.js LTS from nodejs.org -> run 'npx n8n' in terminal",
                "Open http://localhost:5678 -> click '+' -> add 'AI Agent' node",
                "Attach 'Google Gemini Chat Model' + 'Simple Memory' + your tool (Gmail, Telegram, HTTP, Sheets)",
            ],
        },
        {
            "title": "02 · 3 High-Value Personal Agents You Can Ship Today",
            "cards": [
                {"h": "Agent 1: 8 AM Gmail + Calendar Telegram Digest", "pill": "MOST POPULAR", "tone": "g",
                 "p": "Schedule Trigger (8:00 AM) -> Gmail (Get Unread) -> Gemini AI Agent ('Summarize urgent emails in 5 bullets + draft replies') -> Send Telegram Message."},
                {"h": "Agent 2: WhatsApp / Telegram Expense & Note Logger", "pill": "1-TAP LOG", "tone": "b",
                 "p": "Telegram Trigger -> Gemini extracts amount, category & date from casual Hinglish text ('chai 40, uber 180') -> Appends row to Google Sheets automatically."},
            ],
            "steps": [
                "Create a free Telegram bot via @BotFather -> copy the Bot Token into n8n",
                "Use n8n's 'Structured Output Parser' so Gemini always outputs clean JSON fields",
                "Test with one message -> toggle the workflow switch to ACTIVE!",
            ],
        },
        {
            "title": "03 · Freelance Client Agent Blueprint (Earn ₹10K–₹25K)",
            "cards": [
                {"h": "Agent 3: Lead-Capture & Instant Qualification Bot", "pill": "HIGH DEMAND", "tone": "o",
                 "p": "Website Form / Webhook -> Gemini scores lead & drafts personalized WhatsApp/Email response -> Saves to Google Sheets CRM -> Alerts business owner instantly."},
                {"h": "Run 24/7 Even When Your Laptop Is OFF", "pill": "CLOUD FREE", "tone": "g",
                 "p": "Deploy lightweight scheduled automations on GitHub Actions (2,000 free mins/month) or Cloudflare Workers (100,000 free requests/day) with zero monthly server bill."},
            ],
            "steps": [
                "Build 1 working demo (e.g., Clinic/Gym Lead Responder) and record a 45-second Loom demo",
                "Pitch local agencies, coaches & D2C brands who lose leads after 8 PM",
                "Charge a clean one-time setup fee (₹10K–₹25K) with zero recurring Zapier bills for them",
            ],
        },
        {
            "title": "04 · Safety Rules & Next Free Kits",
            "cards": [
                {"h": "3 Production Safety Rules", "pill": "MUST READ", "tone": "r",
                 "p": "1) Never hardcode API keys inside JSON exports (use n8n Credentials). 2) Add human approval before auto-sending external emails. 3) Set max-iterations=5 on AI Agent loops."},
                {"h": "Keep Building Free AI Systems", "pill": "DAILY KITS", "tone": "g",
                 "p": "Follow @neuralvortex_ai for tested open-source AI agents, zero-cost builder stacks, and copy-paste PDF playbooks."},
            ],
            "steps": [
                "Launch 'npx n8n' today and build Agent #1 in 15 minutes",
                "Save your working workflow JSON as a template for future projects",
                "Share this PDF with a friend still paying monthly for Zapier!",
            ],
            "foot": "Evergreen AI Automation Kit by @neuralvortex_ai · Official free tools: n8n.io & aistudio.google.com",
        },
    ],
}

if __name__ == "__main__":
    out = build(SPEC)
    _register_drop(SPEC, out.with_suffix(".pdf").name)
    print("PDF BUILT:", out.with_suffix(".pdf"))

"""Build the 4-page Free NotebookLM Study & Podcast Kit PDF (Comment NOTES) and register in site/drops.json."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from guide_builder import build
from harmis.daily import _register_drop

SPEC = {
    "slug": "notebooklm-study-kit",
    "category": "AI Study & Research",
    "title": "Google NotebookLM Mastery Kit (₹0 Forever)",
    "subtitle": "Turn 2-hour YouTube lectures, 150-page PDFs & textbooks into Hindi/English AI Audio Podcasts + Mind-Maps in 60 seconds.",
    "summary": "Use Google's official free NotebookLM (notebooklm.google.com) to upload up to 50 sources per notebook, generate two-host Audio Overviews, visual Mind-Maps, exam flashcards, and zero-hallucination cited answers.",
    "steps": [
        "Open https://notebooklm.google.com (100% free with any Google account) and click New Notebook",
        "Upload your PDF, Google Docs, Slides, or paste any YouTube lecture URL (up to 50 sources)",
        "Click Studio -> Audio Overview (Customize for Hinglish/exam focus) + Mind Map -> revise 5x faster",
    ],
    "pages": [
        {
            "title": "01 · 60-Second PDF / Lecture to Podcast Workflow",
            "cards": [
                {"h": "Official Free Tool by Google", "pill": "100% FREE", "tone": "g",
                 "p": "URL: https://notebooklm.google.com | Up to 50 sources per notebook (PDFs, YouTube links, Docs, Websites, Audio files) with inline clickable citations pointing directly to the exact page."},
                {"h": "Zero Hallucination Advantage", "pill": "CITED ANSWERS", "tone": "b",
                 "p": "Unlike normal ChatGPT chats that invent facts, NotebookLM answers STRICTLY from your uploaded syllabus/book and shows numbered source badges you can click to verify."},
            ],
            "steps": [
                "Create a notebook per subject or client project (e.g., 'DSA Semester 5' or 'UPSC Polity')",
                "Drag & drop lecture PDFs + paste 2-hour YouTube playlist links directly as sources",
                "Open the Studio panel on the right -> generate Mind Map, Study Guide, Briefing Doc, and Audio Overview",
            ],
        },
        {
            "title": "02 · 5 Copy-Paste Custom Audio Host Prompts",
            "cards": [
                {"h": "Prompt 1: Hinglish Exam Revision Podcast", "pill": "COPY THIS", "tone": "g",
                 "p": "'Act as two friendly Indian mentors explaining these notes in crisp Hinglish. Focus ONLY on high-weightage exam definitions, common traps, and quick memory tricks. Keep it under 8 minutes.'"},
                {"h": "Prompt 2: Interview / Viva Rapid-Fire Grill", "pill": "PLACEMENT PREP", "tone": "b",
                 "p": "'Turn my uploaded resume and project docs into a 6-minute mock technical interview podcast. Ask tough follow-up questions and explain the strongest concise answers.'"},
            ],
            "steps": [
                "Click Audio Overview -> Customize (pencil icon) BEFORE clicking Generate",
                "Paste one of the prompts above (or change Output Language to Hindi in NotebookLM settings)",
                "Download the generated MP3 audio and listen while walking, commuting, or at the gym!",
            ],
        },
        {
            "title": "03 · Visual Mind-Maps & Interactive Q&A Mode",
            "cards": [
                {"h": "Interactive Join Mode (Interrupt the AI Hosts!)", "pill": "GAME CHANGER", "tone": "o",
                 "p": "Click 'Interactive mode' during Audio Overview playback -> tap 'Join' and ask your own doubt by voice mid-podcast. Both AI hosts pause and answer using your exact PDF!"},
                {"h": "1-Click Mind-Map + Study Guide Export", "pill": "5X FASTER", "tone": "g",
                 "p": "Click Mind Map to visualize every chapter hierarchy interactively — click any node to auto-query NotebookLM for a focused explanation & 5 practice MCQs."},
            ],
            "steps": [
                "Ask in chat: 'Create 15 likely exam MCQs with answer key and page citations from these sources'",
                "Ask: 'List the 10 concepts students most commonly confuse in this chapter in a comparison table'",
                "Click 'Save to note' on your best tables to build a permanent 1-page cheat sheet",
            ],
        },
        {
            "title": "04 · Pro Use Cases Beyond College Exams",
            "cards": [
                {"h": "Freelancers & Founders", "pill": "CLIENT RESEARCH", "tone": "b",
                 "p": "Drop 10 competitor websites + client discovery call audio into one notebook to generate a clean pitch brief and objection-handling script in 2 minutes."},
                {"h": "Keep Learning Free AI Skills", "pill": "DAILY KITS", "tone": "g",
                 "p": "Follow @neuralvortex_ai for tested, ₹0 evergreen AI workflows, free open-source tools, and ready-to-use PDF blueprints."},
            ],
            "steps": [
                "Upload one real textbook chapter or 1-hour YouTube lecture today and test Mind Map + Audio Overview",
                "Try Interactive Join mode once to hear the hosts answer your live follow-up doubt",
                "Share this PDF with a friend preparing for exams, UPSC, GATE, or placements!",
            ],
            "foot": "Evergreen AI Study Kit by @neuralvortex_ai · Official free Google tool: notebooklm.google.com",
        },
    ],
}

if __name__ == "__main__":
    out = build(SPEC)
    _register_drop(SPEC, out.with_suffix(".pdf").name)
    print("PDF BUILT:", out.with_suffix(".pdf"))

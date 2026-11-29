"""Build the 25 Mirror Prompts Playbook PDF + add to site/drops.json."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from guide_builder import build  # noqa: E402

spec = {
    "slug": "mirror-prompts-playbook",
    "title": "The 25 Mirror Prompts Playbook",
    "subtitle": "Context Lock · Expert Filter · Contrarian Flip — by @neuralvortex_ai",
    "pages": [
        {
            "title": "Page 1: The 3-Step Mirror Method",
            "cards": [
                {"h": "01 Context Lock", "p": "Never ask a 1-line question. Always give: [Audience] + [Exact Goal] + [Tone] + [Constraint].", "pill": "STEP 1", "tone": "g"},
                {"h": "02 Expert Filter", "p": "Add: 'First list the 3 mistakes beginners make on this topic, then build the solution avoiding all 3.'", "pill": "STEP 2", "tone": "b"},
                {"h": "03 Contrarian Flip", "p": "Follow-up prompt: 'Act as a brutal senior editor. Reject every generic cliché in your answer above and rewrite it 10x sharper.'", "pill": "STEP 3", "tone": "r"},
            ],
        },
        {
            "title": "Page 2: Study & Exam Mirror Prompts",
            "steps": [
                "Active Recall Quiz: 'Audience: college exam in 48h. Goal: test weak spots. First list 3 concepts students confuse in [TOPIC], then ask me 10 hard MCQs one by one.'",
                "Feynman Breakdown: 'Explain [CONCEPT] to a 16-year-old using an everyday Indian analogy. Ban textbook definitions. Then critique your own explanation for gaps.'",
                "Notes → Cheat Sheet: 'Turn these notes into a 1-page high-yield revision table: Formula | Trap to avoid | 1-line example.'",
                "Essay Sharpener: 'Reject every generic filler sentence in my draft below. Highlight weak logic and rewrite with punchy evidence.'",
                "Viva Prep: 'Act as a strict external examiner. Ask me the 7 toughest cross-questions on my project [TITLE] and score my answers.'",
            ],
        },
        {
            "title": "Page 3: Coding & Career Mirror Prompts",
            "steps": [
                "Senior Code Review: 'First list 3 silent production bugs or edge cases in this code, then refactor it cleanly with explanations.'",
                "System Design Drill: 'I have a backend interview for [ROLE]. Break down [SYSTEM] into bottlenecks first, then architecture.'",
                "Resume Bullet Rewriter: 'Reject vague words like worked on / helped with. Rewrite my 5 bullets with Action + Metric + Impact.'",
                "Debug Without Guessing: 'Before writing any fix, list 3 root-cause hypotheses ranked by probability and tell me the 1 log line to prove each.'",
                "Portfolio Project Pitch: 'Turn this GitHub repo README into a recruiter-proof 3-line summary highlighting scale, trade-offs, and results.'",
            ],
        },
        {
            "title": "Page 4: Viral Content & Business Mirror Prompts",
            "steps": [
                "Four S's Hook Lab: 'Write 10 hooks for [TOPIC] using Subject + Stakes + Simple + Superclear (under 12 words). Reject clickbait and clichés, keep top 2.'",
                "9-Part Storytelling Script: 'Structure [TOPIC] as: Hook → Lock-In (Magic Box) → Body 1 → Rehook at 22s → Body 2 → Contrarian Flip → Value-Ramp CTA.'",
                "Rehook Generator: 'Between point A and point B below, write 5 non-corny 1-sentence transitions that reset the viewer's curiosity hourglass.'",
                "Landing Page Teardown: 'Act as a skeptical buyer. List the top 5 objections stopping you from buying [OFFER], then rewrite the hero section to kill each objection.'",
                "Strict Critic Final Pass (Use on EVERYTHING): 'Read your output above. Cut 30% fluff, replace abstract nouns with concrete proof, and make the first line impossible to skip.'",
            ],
            "foot": "Follow @neuralvortex_ai for daily AI systems · Comment 'AI' on Reels for fresh playbooks.",
        },
    ],
}

png = build(spec)
print("built guide:", png.with_suffix(".pdf"))

drops_f = ROOT / "site" / "drops.json"
data = json.loads(drops_f.read_text(encoding="utf-8"))
if not any(d["id"] == "mirror-prompts-playbook" for d in data["drops"]):
    data["drops"].insert(0, {
        "id": "mirror-prompts-playbook",
        "date": "22 Nov 2026",
        "category": "AI Prompts",
        "title": "The 25 Mirror Prompts Playbook (PDF)",
        "summary": "Stop getting boring ChatGPT answers: Context Lock + Expert Filter + Contrarian Flip with ready-to-paste prompts for study, coding, and content.",
        "steps": [
            "Lock Context (Audience + Goal + Tone) before asking",
            "Ask AI for 3 beginner mistakes first to break generic templates",
            "Run the Contrarian Flip critic pass — never ship the 1st draft"
        ],
        "url": "guides/mirror-prompts-playbook.pdf",
        "cta": "Open Free Playbook (PDF) →",
        "note": "Free PDF · Follow @neuralvortex_ai"
    })
    drops_f.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print("updated drops.json")

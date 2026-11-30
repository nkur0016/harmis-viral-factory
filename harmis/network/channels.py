"""5-Channel Flagship Viral Media Network Registry (2 Best Videos/Channel/Day: 1 Long-Form + 1 Short = 10/Day).

Architecture:
- Strictly 5 high-conviction channels (`in1`, `in3`, `in2`, `us5`, `us1`) to protect API quotas & maximize quality.
- Every channel publishes EXACTLY 2 flagship videos every single day (zero missed days):
  1. 1 Best 16:9 Long-Form Interactive Documentary (8–10m, high retention + CTR thumbnail)
  2. 1 Best 9:16 Viral Short/Reel (proof-first hook, <=1.8s visual shifts, cross-linking the Long-Form + PDF Auto-DM)
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from ..config import OUTPUT_DIR, ROOT, SECRETS_DIR

CHANNELS_DIR = ROOT / "channels"
NETWORK_OUT = OUTPUT_DIR / "network"
AUDIO_ROOT = ROOT / "studio" / "public" / "audio"
AUDIO_SFX_DIR = AUDIO_ROOT / "paint_sfx"


_ALL_CHANNEL_SPECS: list[dict] = [
    # =========================================================================
    # REGION A: 5 US / TIER-1 ENGLISH CHANNELS (Hybrid: 1 Long-Form + 4 Shorts)
    # =========================================================================
    {
        "id": "ch1_ancient_body",
        "alias": "us1",
        "slot": 1,
        "region": "US",
        "timezone": "America/New_York",
        "utc_offset_hours": -5.0,
        "daily_format": "hybrid_1long_4shorts",
        "long_per_day": 1,
        "shorts_per_day": 4,
        "long_minutes": 10.0,
        "publish_slots_local": ["08:00", "11:00", "12:30", "16:00", "19:30"],  # 11:00 = long-form
        "publish_hour_ist": 21,
        "auto_dm": False,
        "pdf_guide": False,
        "dm_keyword": "BODY",
        "name": "Ancient Human Lab",
        "handles": ["@AncientHumanLab", "@PrehistoricBodyLab", "@HumanOriginLab"],
        "tagline": "HOW YOUR BODY SURVIVED 300,000 YEARS",
        "niche": "Prehistoric Biology, Human Evolution & Ancient Body Secrets",
        "skills": ["cinematic-film", "3dviz-pro-max"],
        "engine": "hybrid_motion_skia",
        "short_style": "paper_3d",
        "look": "paper",
        "caption_style": "highlighter",
        "category_id": "27",
        "language": "en",
        "voice": "en-US-ChristopherNeural",
        "short_voice": "en-US-ChristopherNeural",
        "bgm": "paint_sfx/bgm_curious.mp3",
        "short_bgm": "bgm_acoustic_724.mp3",
        "palette": {
            "bg": "#F4EFE4",
            "surface": "#1E1A16",
            "accent": "#C82820",
            "highlight": "#F59E0B",
            "ink": "#1C1917",
            "muted": "#6B6257",
        },
        "keywords": [
            "human evolution documentary", "ancient human biology", "prehistoric survival",
            "why ancient humans", "evolutionary medicine explained", "paleoanthropology",
            "interactive science explainer", "human body mysteries",
        ],
        "about": (
            "Why did Stone-Age humans have straighter teeth than we do — without a single toothbrush? "
            "Why did we lose our fur, shrink our jaws, and outlast every other human species on Earth?\n\n"
            "Ancient Human Lab breaks down 300,000 years of human biology through deeply researched, "
            "3D & archival visual documentaries.\n\n"
            "New deep-dive episode + 4 rapid biology breakthroughs every single day."
        ),
        "topics": [
            "Why Ancient Humans Had Perfect Teeth (Without Toothbrushes)",
            "Why Ancient Humans Rarely Needed Glasses (The Indoor Eye Trap)",
            "How Stone-Age Hunters Outran Cheetahs Without Being Fast",
            "Why Humans Lost Their Fur While Every Other Ape Kept Theirs",
            "How Ancient People Slept in Two Separate Shifts Every Night",
            "Why Your Wisdom Teeth No Longer Fit Inside Your Jaw",
            "How Humans Survived the Volcanic Winter That Nearly Erased Us",
            "Why Ancient Babies Rarely Had Peanut or Pollen Allergies",
            "How Prehistoric Healers Performed Brain Surgery With Flint",
            "Why Modern Humans Have Smaller Brains Than Ice-Age Humans",
            "How Walking Upright Made Human Childbirth the Hardest in Nature",
            "Why Ancient Farmers Actually Got Shorter and Sicker Than Hunters",
            "How Human Sweat Became Evolution's Greatest Superpower",
            "Why Ancient Humans Could Digest Milk Only After a Random Mutation",
            "How Fire Rewired the Human Gut and Tripled Our Brain Size",
        ],
    },
    {
        "id": "ch2_evidence_wall",
        "alias": "us2",
        "slot": 2,
        "region": "US",
        "timezone": "America/New_York",
        "utc_offset_hours": -5.0,
        "daily_format": "hybrid_1long_4shorts",
        "long_per_day": 1,
        "shorts_per_day": 4,
        "long_minutes": 12.0,
        "publish_slots_local": ["08:30", "11:30", "13:00", "16:30", "20:00"],
        "publish_hour_ist": 22,
        "auto_dm": False,
        "pdf_guide": False,
        "dm_keyword": "FILES",
        "name": "The Evidence Wall",
        "handles": ["@TheEvidenceWallDocs", "@CaseboardHistory", "@RedStringArchive"],
        "tagline": "DECLASSIFIED TURNING POINTS & REAL ARCHIVES",
        "niche": "Historical Investigations, Archival Mysteries & Real Financial Turning Points",
        "skills": ["cinematic-film", "motionmaxxing"],
        "engine": "skia_cinematic",
        "short_style": "evidence_board",
        "look": "wall",
        "caption_style": "highlighter",
        "category_id": "27",
        "language": "en",
        "voice": "en-US-GuyNeural",
        "short_voice": "en-US-GuyNeural",
        "bgm": "paint_sfx/bgm_ambient.mp3",
        "short_bgm": "bgm_tonight.mp3",
        "palette": {
            "bg": "#1B1410",
            "surface": "#2A1F18",
            "accent": "#C4231C",
            "highlight": "#F6CE2E",
            "ink": "#F4EDE0",
            "muted": "#B8A896",
        },
        "keywords": [
            "historical documentary", "evidence board explainer", "real life mysteries",
            "archival investigation", "untold history", "vox style documentary",
            "historical turning points", "investigative storytelling",
        ],
        "about": (
            "One misprinted map. One forgotten ledger line. One telegram sent ten minutes too late.\n\n"
            "The Evidence Wall pins real archival documents, verified historical records, and forensic "
            "timelines onto one continuous investigation board — connecting the exact clues that changed "
            "history forever.\n\n"
            "New investigative documentary + 4 rapid casefiles every day."
        ),
        "topics": [
            "The 1854 Street Map That Ended a Deadly Plague Overnight",
            "How One Missing Decimal Point Destroyed a 125 Million Dollar Mars Craft",
            "The Ghost Ship Found Under Full Sail With Zero Crew Aboard",
            "How a Single Fake Town on a Road Map Caught a Rival Publisher",
            "The 1911 Museum Theft That Made the Mona Lisa Famous Worldwide",
            "How One Stubborn Doctor Was Mocked for Saying Wash Your Hands",
            "The 1908 Siberian Explosion That Flattened 80 Million Trees Without a Crater",
            "How an Amateur Codebreaker Cracked a 400-Year-Old Merchant Cipher",
            "The Forgotten 1816 Summer When Snow Fell Across Europe in July",
            "How One Telegram Typo Nearly Triggered a Global Financial Panic",
            "The 1899 Library Ledger That Exposed History's Boldest Map Forger",
            "How a Broken Telegraph Cable Changed World News Forever",
            "The Island That Appeared on Official Sea Charts for 100 Years — But Never Existed",
            "How One Stamp Collector Accidentally Uncovered an International Counterfeit Ring",
            "The 1925 Race Across Frozen Alaska That Saved an Entire Town",
        ],
    },
    {
        "id": "ch3_deep_blueprint",
        "alias": "us3",
        "slot": 3,
        "region": "US",
        "timezone": "America/New_York",
        "utc_offset_hours": -5.0,
        "daily_format": "hybrid_1long_4shorts",
        "long_per_day": 1,
        "shorts_per_day": 4,
        "long_minutes": 10.0,
        "publish_slots_local": ["09:00", "12:00", "13:30", "17:00", "20:30"],
        "publish_hour_ist": 22,
        "auto_dm": False,
        "pdf_guide": False,
        "dm_keyword": "BLUEPRINT",
        "name": "Blueprint Unpacked",
        "handles": ["@BlueprintUnpacked", "@EngineeringUnpackedHQ", "@MegaBlueprintDocs"],
        "tagline": "IMPOSSIBLE ENGINEERING & HOW IT ACTUALLY WORKS",
        "niche": "Ancient Mega-Engineering, Failure Analysis & Hidden Mechanisms",
        "skills": ["cinematic-film", "3dviz-pro-max"],
        "engine": "skia_cinematic",
        "short_style": "blueprint_3d",
        "look": "blueprint",
        "caption_style": "clean",
        "category_id": "28",
        "language": "en",
        "voice": "en-US-AndrewNeural",
        "short_voice": "en-US-AndrewNeural",
        "bgm": "paint_sfx/bgm_curious.mp3",
        "short_bgm": "bgm_techhouse_130.mp3",
        "palette": {
            "bg": "#0D2448",
            "surface": "#163566",
            "accent": "#38BDF8",
            "highlight": "#F97316",
            "ink": "#F8FAFC",
            "muted": "#93C5FD",
        },
        "keywords": [
            "engineering documentary", "ancient engineering", "how things work",
            "blueprint explainer", "architecture physics", "structural failure analysis",
            "megastructures explained", "science and engineering",
        ],
        "about": (
            "Why does 2,000-year-old Roman sea concrete get STRONGER when saltwater cracks it, while "
            "modern bridges crumble in 50 years? How did medieval builders lift 40-ton cathedral stones "
            "with zero engines?\n\n"
            "Blueprint Unpacked strips down the world's greatest engineering triumphs — and catastrophic "
            "failures — directly on a live 3D drafting grid.\n\n"
            "New engineering breakdown + 4 mechanism shorts every day."
        ),
        "topics": [
            "Why 2,000-Year-Old Roman Concrete Heals Itself (While Ours Crumbles)",
            "How Ancient Persian Desert Towers Made Ice in 45 Degree Heat Without Electricity",
            "Why One Square Window Corner Broke the World's First Commercial Jetliner",
            "How the Panama Canal Lifts 100,000-Ton Ships Over Mountains Using Zero Pumps",
            "Why Japanese Pagodas Survive Magnitude-9 Earthquakes Without Nails",
            "How Roman Aqueducts Kept Water Flowing 90 Kilometers With a 1-Degree Slope",
            "Why Deep-Sea Submarines Implode in Less Than 20 Milliseconds",
            "How the Inca Fitted 100-Ton Stone Walls So Tight a Razor Blade Cannot Pass",
            "Why Modern Skyscrapers Hang Giant 700-Ton Steel Pendulums Inside Their Tops",
            "How Ancient Shipbuilders Made Wooden Hulls Watertight for 3-Year Voyages",
            "Why Suspension Bridges Can Tear Themselves Apart in a Gentle Wind",
            "How Medieval Siege Trebuchets Launched Boulders 300 Meters Using Pure Gravity",
            "Why Submarine Cables Carry 99 Percent of the Internet Across Ocean Floors",
            "How Ancient Stepwells Engineered Natural Air Conditioning Underground",
            "Why Airplane Wings Are Built to Bend Almost 90 Degrees Without Snapping",
        ],
    },
    {
        "id": "ch4_abyss_cosmos",
        "alias": "us4",
        "slot": 4,
        "region": "US",
        "timezone": "America/New_York",
        "utc_offset_hours": -5.0,
        "daily_format": "hybrid_1long_4shorts",
        "long_per_day": 1,
        "shorts_per_day": 4,
        "long_minutes": 10.0,
        "publish_slots_local": ["09:30", "12:30", "14:00", "17:30", "21:00"],
        "publish_hour_ist": 23,
        "auto_dm": False,
        "pdf_guide": False,
        "dm_keyword": "COSMOS",
        "name": "Abyss & Cosmos",
        "handles": ["@AbyssAndCosmos", "@ExtremePhysicsDocs", "@DeepAbyssCosmos"],
        "tagline": "EXTREME PHYSICS FROM OCEAN TRENCHES TO DEEP SPACE",
        "niche": "Deep Ocean Mysteries, Space Survival Physics & Extreme Earth",
        "skills": ["cinematic-film", "3dviz-pro-max"],
        "engine": "skia_cinematic",
        "short_style": "cosmos_3d",
        "look": "night",
        "caption_style": "redbar",
        "category_id": "28",
        "language": "en",
        "voice": "en-US-BrianNeural",
        "short_voice": "en-US-BrianNeural",
        "bgm": "paint_sfx/bgm_ambient.mp3",
        "short_bgm": "bgm_dream_837.mp3",
        "palette": {
            "bg": "#080D18",
            "surface": "#121C30",
            "accent": "#2DD4BF",
            "highlight": "#FBBF24",
            "ink": "#F1F5F9",
            "muted": "#94A3B8",
        },
        "keywords": [
            "deep ocean documentary", "space survival science", "mariana trench explained",
            "extreme physics", "earth science mysteries", "cosmos explainer",
            "what happens if science", "astronomy and oceanography",
        ],
        "about": (
            "11,000 meters beneath the Pacific, water crushes steel like paper — yet fragile translucent "
            "creatures glide through the pitch dark completely unharmed. 400 kilometers above Earth, "
            "a speck of paint hits with the force of a cannonball.\n\n"
            "Abyss & Cosmos explores nature's most extreme frontiers using real telemetry and 3D physics.\n\n"
            "New expedition documentary + 4 extreme physics shorts every day."
        ),
        "topics": [
            "What Actually Happens at 11,000 Meters Inside the Mariana Trench",
            "Why Space Does Not Freeze You Instantly (The Real Physics of Vacuum)",
            "The Underwater Lakes at the Bottom of the Ocean That Have Their Own Shorelines",
            "How Voyager 1 Still Talks to Earth From 24 Billion Kilometers Away",
            "Inside the Deepest Hole Humans Ever Drilled Into Earth's Crust",
            "Why Venus Kills Every Spacecraft in Under Two Hours",
            "The Hidden Ocean Trapped 600 Kilometers Beneath Earth's Surface",
            "How Astronauts Repair a Spacesuit Leak Before Oxygen Runs Out",
            "Why Rogue Waves Ten Stories Tall Appear Out of Perfectly Calm Seas",
            "What Would Actually Happen If Earth's Magnetic Field Flipped Tomorrow",
            "The Boiling Hydrothermal Vents Where Life Thrives Without Sunlight",
            "Why Saturn's Moon Titan Has Rivers and Rain Made of Liquid Methane",
            "How Scientists Hear Earthquakes Happening on the Ocean Floor",
            "The Deadliest Place in the Solar System Is Not the Sun",
            "Why Only Five Percent of Earth's Ocean Floor Has Been Explored Up Close",
        ],
    },
    {
        "id": "ch5_ai_saas_lab",
        "alias": "us5",
        "slot": 5,
        "region": "US",
        "timezone": "America/New_York",
        "utc_offset_hours": -5.0,
        "daily_format": "hybrid_1long_4shorts",
        "long_per_day": 1,
        "shorts_per_day": 4,
        "long_minutes": 10.0,
        "publish_slots_local": ["10:00", "13:00", "14:30", "18:00", "21:30"],
        "publish_hour_ist": 23,
        "auto_dm": True,
        "pdf_guide": True,
        "dm_keyword": "STACK",
        "name": "AI Systems Lab",
        "handles": ["@AISystemsLabHQ", "@SaaSWorkflowLab", "@BuildWithAILab"],
        "tagline": "HIGH-LEVERAGE AI WORKFLOWS & SAAS BREAKDOWNS",
        "niche": "US AI Automation Workflows, Free Developer Stacks & Tech Economics ($15-$30 RPM)",
        "skills": ["motionmaxxing", "video-shotcraft", "cinematic-film"],
        "engine": "skia_cinematic",
        "short_style": "motionmaxxing_shotcraft",
        "look": "charcoal",
        "caption_style": "clean",
        "category_id": "28",
        "language": "en",
        "voice": "en-US-AndrewMultilingualNeural",
        "short_voice": "en-US-AndrewNeural",
        "bgm": "bgm_techhouse_130.mp3",
        "short_bgm": "bgm_techhouse_130.mp3",
        "palette": {
            "bg": "#0B0F19",
            "surface": "#151D2F",
            "accent": "#6366F1",
            "highlight": "#22D3EE",
            "ink": "#F8FAFC",
            "muted": "#94A3B8",
        },
        "keywords": [
            "ai automation workflow", "free ai tools 2026", "saas breakdown",
            "ai coding agents", "local llm setup", "solo founder tech stack",
            "developer productivity ai", "tech economics explained",
        ],
        "about": (
            "Stop paying $200/month for stitched-together SaaS tools when open-source AI agents and "
            "free developer tiers build cleaner systems in minutes.\n\n"
            "AI Systems Lab dissects real AI workflows, live software UIs, and the hidden unit economics "
            "of modern tech — built for builders, founders, and engineers.\n\n"
            "New deep-dive system breakdown + 4 actionable workflow shorts every single day."
        ),
        "topics": [
            "How 4 Official Free Google AI Tools Replace a 150 Dollar Monthly Stack",
            "How Local AI Agents Run 24/7 on an Ordinary Laptop for Zero API Cost",
            "Why Most AI Startups Die in Month Six (The Hidden Token Margin Trap)",
            "How One Developer Replaced Five Paid SaaS Tools With Open-Source CLI Agents",
            "The 3-Layer Prompt Architecture That Cuts LLM Hallucinations by 80 Percent",
            "How NotebookLM Turns Any 200-Page PDF Into an Interactive Research Studio",
            "Inside the Free Cloudflare + GitHub Actions Stack That Hosts Apps for Zero Dollars",
            "Why Context Engineering Beats Prompt Engineering in Production AI Systems",
            "How Multi-Model LLM Routing Eliminates API Rate Limits Permanently",
            "How Solo Founders Automate Customer Support With Zero-Cost Edge Workers",
            "The Hidden GPU Economics Behind Why Free AI Tiers Actually Exist",
            "How Automated Visual QA Gates Catch Broken Code Before Users Ever See It",
            "Why Small 4B Local Models Are Quietly Beating Cloud APIs on Structured JSON",
            "How Browser Automation Agents Research Competitors in 60 Seconds Flat",
            "The Complete Zero-Cost Solo Creator Tech Stack for 2026",
        ],
    },

    # =========================================================================
    # REGION B: 5 INDIA / HINGLISH CHANNELS (5 Distinct Shorts + IG Trial Reels + Auto-DM)
    # =========================================================================
    {
        "id": "in1_neuralvortex_ai",
        "alias": "in1",
        "slot": 6,
        "region": "IN",
        "timezone": "Asia/Kolkata",
        "utc_offset_hours": 5.5,
        "daily_format": "shorts_5_autodm",
        "long_per_day": 0,
        "shorts_per_day": 5,
        "long_minutes": 0.0,
        "publish_slots_local": ["09:00", "12:30", "16:00", "19:00", "21:30"],
        "publish_hour_ist": 9,
        "auto_dm": True,
        "pdf_guide": True,
        "dm_keyword": "AI",
        "name": "NeuralVortex AI",
        "handles": ["@neuralvortex_ai", "@NeuralVortexHindi", "@VortexAITools"],
        "tagline": "FREE AI TOOLS, WORKFLOWS & SMART HACKS IN HINGLISH",
        "niche": "Free AI Tools, Builder Workflows, Coding Hacks & Student Tech Freebies (Hinglish)",
        "skills": ["viral-reel-factory", "video-shotcraft", "motionmaxxing"],
        "engine": "blueprint_v3",
        "short_style": "blueprint_keynote",
        "look": "studio",
        "caption_style": "highlighter",
        "category_id": "28",
        "language": "hi",
        "voice": "hi-IN-MadhurNeural",
        "short_voice": "hi-IN-MadhurNeural",
        "bgm": "bgm_techhouse_130.mp3",
        "short_bgm": "bgm_techhouse_130.mp3",
        "palette": {
            "bg": "#FAFBFD",
            "surface": "#FFFFFF",
            "accent": "#059669",
            "highlight": "#F59E0B",
            "ink": "#0F172A",
            "muted": "#475569",
        },
        "keywords": [
            "free ai tools hindi", "ai tools 2026 india", "google ai studio free",
            "notebooklm tutorial hindi", "ai automation hindi", "free coding tools students",
            "neuralvortex ai", "tech shorts hindi",
        ],
        "about": (
            "Mahange AI subscriptions band karo! Roz 5 practical, 100% verified FREE AI tools, "
            "automation workflows aur builder hacks — seedha 3-step blueprint + FREE PDF guide ke saath.\n\n"
            "Comment the video keyword on Instagram @neuralvortex_ai to get the complete setup kit in your DM."
        ),
        "topics": [
            "₹10,000 Ka AI Bill ₹0 Kaise Karein — 4 Official Free Google AI Tools",
            "Bina Coding 5 Minute Mein Live Portfolio Website Free AI Se Kaise Banayein",
            "PDF Ya YouTube Lecture Ko 2-Host Hindi Podcast Mein Kaise Badlein (NotebookLM)",
            "Laptop Par 100% Free Offline AI Agent 24/7 Kaise Chalayein (Ollama Guide)",
            "Students Ke Liye 5 Hidden Free Cloud & GitHub Pro Perks Jo 99% Log Miss Karte Hain",
            "Resume ATS Score 95+ Kaise Karein — 3-Step Free AI Audit Workflow",
            "Excel Aur Google Sheets Ka 3 Ghante Ka Kaam 30 Second Mein Free AI Se",
            "Free AI CLI Tool Se Din Mein 1,000 Coding Prompts Bina Credit Card Kaise Use Karein",
            "Apna Personal AI Research Assistant 10 Minute Mein Free Kaise Banayein",
            "Bina Designer Professional Pitch Deck Aur Infographic 3 Minute Mein Free",
            "English Speaking Practice Free AI Voice Coach Ke Saath Roz 15 Minute",
            "YouTube Video Ke Notes, Mind-Map Aur Quiz 1 Click Mein Free Kaise Nikalein",
            "Freelancers Ke Liye 3 Free AI Automation Systems Jo Roz 2 Ghante Bachate Hain",
            "Phone Se Hi Free AI Video Subtitles Aur Studio Voice Clean Kaise Karein",
            "Free Cloudflare + GitHub Pages Se Apna Digital Store ₹0 Hosting Par Kaise Launch Karein",
        ],
    },
    {
        "id": "in2_cyber_shield",
        "alias": "in2",
        "slot": 7,
        "region": "IN",
        "timezone": "Asia/Kolkata",
        "utc_offset_hours": 5.5,
        "daily_format": "shorts_5_autodm",
        "long_per_day": 0,
        "shorts_per_day": 5,
        "long_minutes": 0.0,
        "publish_slots_local": ["09:30", "13:00", "16:30", "19:30", "22:00"],
        "publish_hour_ist": 9,
        "auto_dm": True,
        "pdf_guide": True,
        "dm_keyword": "SAFE",
        "name": "Cyber Shield India",
        "handles": ["@CyberShieldIN", "@DigitalSurakshaLab", "@ScamAlertHinglish"],
        "tagline": "UPI, AI VOICE & DIGITAL SCAM PROTECTION IN 45 SECONDS",
        "niche": "Real Digital Safety, UPI Fraud Defense, AI Voice/Deepfake Alerts & Privacy Checks (Hinglish)",
        "skills": ["viral-reel-factory", "cinematic-film"],
        "engine": "editorial_alert",
        "short_style": "editorial_alert",
        "look": "wall",
        "caption_style": "redbar",
        "category_id": "27",
        "language": "hi",
        "voice": "hi-IN-SwaraNeural",
        "short_voice": "hi-IN-SwaraNeural",
        "bgm": "bgm_hiphop.mp3",
        "short_bgm": "bgm_hiphop.mp3",
        "palette": {
            "bg": "#0F1117",
            "surface": "#1B1F2B",
            "accent": "#EF4444",
            "highlight": "#FACC15",
            "ink": "#F8FAFC",
            "muted": "#94A3B8",
        },
        "keywords": [
            "upi scam alert india", "cyber safety hindi", "ai voice scam",
            "digital arrest fraud awareness", "whatsapp privacy settings",
            "online fraud se kaise bache", "phone security hindi", "cyber shield india",
        ],
        "about": (
            "Aaj ke digital India mein ek galat click ya fake AI voice call aapki poori savings uda sakta hai.\n\n"
            "Cyber Shield India roz 5 crisp, verified safety alerts aur step-by-step phone protection guides "
            "share karta hai — taaki aap aur aapki family 100% safe rahein.\n\n"
            "Comment SAFE for our free Family Cyber Safety Checklist PDF."
        ),
        "topics": [
            "3 Second Ki Voice Clip Se AI Clone Call Scam Kaise Hota Hai — 3 Instant Checks",
            "Digital Arrest Fake Police Video Call Ko 10 Second Mein Kaise Pehchanein",
            "UPI Collect Request Aur QR Code Trap: Paise Receive Karte Waqt PIN Kyun Nahi Lagta",
            "WhatsApp Par APK Wedding Card Ya Challan File Download Karne Se Kya Hota Hai",
            "SIM Swap Fraud Se Apna Bank Account 2 Minute Mein Lock Kaise Karein",
            "Public Airport Aur Cafe Wi-Fi Par OTP Aur Banking Kyun Khatarnak Hai",
            "Check Karein Aapke Aadhaar Par Kitne Fake SIM Active Hain (Official Sanchar Saathi Portal)",
            "Google Chrome Ki Ye 3 Hidden Privacy Settings Aaj Hi ON Karein",
            "Fake Courier Delivery Call Aur Call-Forwarding Code (*21# / *401#) Scam Explained",
            "Online Fraud Ho Jaye To Pehle 30 Minute Mein 1930 Helpline Par Kya Karna Chahiye",
            "Instagram Aur Gmail 2-Step Passkey Setup — Hackers Ko Permanent Block Kaise Karein",
            "Fake Loan App Permissions Trap: Contacts Aur Gallery Access Kaise Revoke Karein",
            "Deepfake Video Call Ko Real-Time Mein Pakadne Ke 3 Simple Tests",
            "Aadhaar Biometric Lock 60 Second Mein mAadhaar App Se Kaise Lagayein",
            "Screen-Sharing Apps (AnyDesk/TeamViewer) Se Bank Account Kaise Khali Hota Hai",
        ],
    },
    {
        "id": "in3_paisa_blueprint",
        "alias": "in3",
        "slot": 8,
        "region": "IN",
        "timezone": "Asia/Kolkata",
        "utc_offset_hours": 5.5,
        "daily_format": "shorts_5_autodm",
        "long_per_day": 0,
        "shorts_per_day": 5,
        "long_minutes": 0.0,
        "publish_slots_local": ["10:00", "13:30", "17:00", "19:30", "22:00"],
        "publish_hour_ist": 10,
        "auto_dm": True,
        "pdf_guide": True,
        "dm_keyword": "CASE",
        "name": "Paisa Blueprint",
        "handles": ["@PaisaBlueprintIN", "@BharatBizCasebook", "@BrandMechanicsIN"],
        "tagline": "INDIAN BRANDS, STARTUP MECHANICS & BUSINESS CASE STUDIES",
        "niche": "Indian Business Case Studies, Brand Strategy & Economic History (Educational, Non-YMYL Hinglish)",
        "skills": ["motionmaxxing", "cinematic-film", "viral-reel-factory"],
        "engine": "motionmaxxing_biz",
        "short_style": "motionmaxxing_biz",
        "look": "paper",
        "caption_style": "highlighter",
        "category_id": "27",
        "language": "hi",
        "voice": "hi-IN-MadhurNeural",
        "short_voice": "hi-IN-MadhurNeural",
        "bgm": "bgm_walking_963.mp3",
        "short_bgm": "bgm_walking_963.mp3",
        "palette": {
            "bg": "#FFFDF7",
            "surface": "#18181B",
            "accent": "#B45309",
            "highlight": "#10B981",
            "ink": "#18181B",
            "muted": "#52525B",
        },
        "keywords": [
            "indian business case study hindi", "startup strategy india", "how brands make money",
            "marketing psychology hindi", "economics explained india", "paisa blueprint",
            "business shorts hindi", "d2c brand breakdown",
        ],
        "about": (
            "Amul ₹2 ke margin pe ₹80,000 crore empire kaise bana? DMart bina ads ke sabse sasta kaise bechta hai? "
            "Zomato aur Blinkit ka 10-minute dark-store math kya hai?\n\n"
            "Paisa Blueprint roz 5 data-backed Indian & Global business case studies break down karta hai — "
            "pure educational strategy, zero hype.\n\n"
            "Comment CASE for our free Business Model Teardown PDF."
        ),
        "topics": [
            "DMart Bina Heavy Ads Ke Har Product Sabse Sasta Kaise Bechta Hai (3 Business Secrets)",
            "Amul Cooperative Model: Kaise Ek Chhote Gaon Ne World's Largest Dairy Brand Banaya",
            "Quick Commerce 10-Minute Delivery Dark Stores Ka Real Unit Economics Math",
            "Chai Sutta Bar Aur Haldiram Ka Franchise & Shelf-Space Dominance Formula",
            "IndiGo Airlines Ka Single-Aircraft Strategy: Kaise Har Rival Ko Peeche Chhoda",
            "Parle-G Ne 25 Saal Tak ₹5 Price Kaise Maintain Kiya (Shrinkflation vs Volume Math)",
            "Zoho Ne Bina Ek Rupya VC Funding Ke Global Billion-Dollar SaaS Kaise Banaya",
            "UPI Zero-MDR Economy: PhonePe Aur Paytm Actually Paise Kaise Kamate Hain",
            "Tanishq Aur Titan Ne Indian Jewellery Market Ko Organize Karke Trust Kaise Jeeta",
            "Airport Par Paani Ki Bottle ₹100 Ki Kyun Hoti Hai (Captive Retail Pricing Explained)",
            "Decathlon Bina Celebrity Ads Ke Har City Mein Crowd Kaise Kheenchta Hai",
            "IKEA Store Layout Psychology: Kyun Har Customer Plan Se 3x Zyada Khareedta Hai",
            "Lenskart Omnichannel Model: Online Price Aur Offline Eye-Test Ka Brilliant Combo",
            "Paper Boat Aur Boat Lifestyle Ne Storytelling Se Giant Brands Ko Kaise Haraaya",
            "Razor-and-Blade Business Model: Printer Sasta Aur Ink Mehangi Kyun Hoti Hai",
        ],
    },
    {
        "id": "in4_bharat_itihas",
        "alias": "in4",
        "slot": 9,
        "region": "IN",
        "timezone": "Asia/Kolkata",
        "utc_offset_hours": 5.5,
        "daily_format": "shorts_5_autodm",
        "long_per_day": 0,
        "shorts_per_day": 5,
        "long_minutes": 0.0,
        "publish_slots_local": ["09:15", "12:45", "16:15", "19:15", "21:45"],
        "publish_hour_ist": 9,
        "auto_dm": True,
        "pdf_guide": True,
        "dm_keyword": "HISTORY",
        "name": "Bharat Itihas Lab",
        "handles": ["@BharatItihasLab", "@AncientIndiaUnpacked", "@ItihasChroniclesIN"],
        "tagline": "UNTOLD ANCIENT INDIA, ENGINEERING & LOST EMPIRES",
        "niche": "Ancient Indian Engineering, Lost Civilizations, Maritime Empires & Real History (Hinglish)",
        "skills": ["cinematic-film", "viral-reel-factory"],
        "engine": "archival_slate",
        "short_style": "archival_slate",
        "look": "slate",
        "caption_style": "paper",
        "category_id": "27",
        "language": "hi",
        "voice": "hi-IN-MadhurNeural",
        "short_voice": "hi-IN-MadhurNeural",
        "bgm": "paint_sfx/bgm_ambient.mp3",
        "short_bgm": "paint_sfx/bgm_ambient.mp3",
        "palette": {
            "bg": "#1B2127",
            "surface": "#273039",
            "accent": "#D97706",
            "highlight": "#FCD34D",
            "ink": "#F5EFE6",
            "muted": "#9CA3AF",
        },
        "keywords": [
            "ancient india history hindi", "indus valley civilization", "chola empire navy",
            "indian architecture mysteries", "lost civilizations hindi", "history shorts hindi",
            "bharat itihas lab", "ancient engineering india",
        ],
        "about": (
            "4,500 saal pehle Lothal mein world ka pehla tidal dockyard kaise bana? "
            "Kailasa Temple upar se neeche ek hi pahad kaat kar kaise tarasha gaya?\n\n"
            "Bharat Itihas Lab verified archaeological evidence aur archival maps ke saath ancient India "
            "aur world history ke sabse hairaan kar dene wale chapters kholta hai.\n\n"
            "Comment HISTORY for our free Illustrated Timeline PDF."
        ),
        "topics": [
            "4,500 Saal Pehle Indus Valley Mein Underground Flush Drainage Kaise Bana Tha",
            "Ellora Ka Kailasa Temple: 2 Lakh Ton Chhattan Upar Se Neeche Kaise Kaati Gayi",
            "Chola Empire Ki Blue-Water Navy Jisne Southeast Asia Tak Trade Routes Control Kiye",
            "Delhi Iron Pillar: 1,600 Saal Baarish Aur Dhoop Ke Baad Bhi Jung Kyun Nahi Laga",
            "Rani Ki Vav Aur Ancient Indian Stepwells: Bina Electricity Natural Air-Conditioning",
            "Nalanda University Ki 9-Manzil Library Jahan 10,000 Students Free Padhte The",
            "Wootz Steel: Ancient South India Ki Wo Metal Jisne Damascus Swords Ko Famous Banaya",
            "Lothal Dockyard: 4,200 Saal Pehle Gujarat Mein World Ka Pehla Tidal Port",
            "Konark Sun Temple Ke 24 Pahiye Jo Aaj Bhi Exact Time Batate Hain (Sundial Science)",
            "Brihadeeswarar Temple Ke Top Par 80-Ton Granite Stone Bina Crane Kaise Pahuncha",
            "Ancient Indian Spice Trade: Kaise Ek Kali Mirch Ne Global Sea Maps Badal Diye",
            "Dholavira Water Reservoirs: Registan Mein 16 Connected Lakes Ka Genius Design",
            "Sushruta Samhita: 2,600 Saal Pehle Ancient India Mein Reconstructive Surgery Tools",
            "Angkor Wat Aur Indian Temple Architecture Ka 1,000 Saal Purana Connection",
            "Jantar Mantar Jaipur: Patthar Se Bana World Ka Sabse Bada Sundial Jo 2 Second Accurate Hai",
        ],
    },
    {
        "id": "in5_3d_vigyan",
        "alias": "in5",
        "slot": 10,
        "region": "IN",
        "timezone": "Asia/Kolkata",
        "utc_offset_hours": 5.5,
        "daily_format": "shorts_5_autodm",
        "long_per_day": 0,
        "shorts_per_day": 5,
        "long_minutes": 0.0,
        "publish_slots_local": ["09:45", "13:15", "16:45", "19:45", "22:15"],
        "publish_hour_ist": 9,
        "auto_dm": True,
        "pdf_guide": True,
        "dm_keyword": "3D",
        "name": "3D Vigyan Lab",
        "handles": ["@3DVigyanLab", "@Science3DHindi", "@HowItWorks3DIN"],
        "tagline": "EVERYDAY MACHINES, SPACE & HUMAN BODY IN 3D",
        "niche": "3D Science, How Machines Work, Space Physics & Human Body Cutaways (Hinglish)",
        "skills": ["3dviz-pro-max", "cinematic-film", "motionmaxxing"],
        "engine": "vigyan_3d_lab",
        "short_style": "vigyan_3d",
        "look": "blueprint",
        "caption_style": "clean",
        "category_id": "28",
        "language": "hi",
        "voice": "hi-IN-SwaraNeural",
        "short_voice": "hi-IN-SwaraNeural",
        "bgm": "bgm_sun_580.mp3",
        "short_bgm": "bgm_sun_580.mp3",
        "palette": {
            "bg": "#061529",
            "surface": "#0E294B",
            "accent": "#06B6D4",
            "highlight": "#F97316",
            "ink": "#F0F9FF",
            "muted": "#7DD3FC",
        },
        "keywords": [
            "3d science animation hindi", "how things work hindi", "space facts hindi",
            "human body 3d explained", "engineering physics hindi", "science shorts hindi",
            "3d vigyan lab", "curious science hindi",
        ],
        "about": (
            "Aeroplane ka engine hawa ko 1,000 km/h speed par kaise dhakelta hai? "
            "Submarine samundar ke neeche bina pichke kaise tairti hai? Dil ek din mein 1 lakh baar kaise dhadakta hai?\n\n"
            "3D Vigyan Lab har roz 5 visual 3D science & engineering explainers lata hai — simple Hinglish mein.\n\n"
            "Comment 3D for our free Visual Science Cheat-Sheet PDF."
        ),
        "topics": [
            "Jet Engine Ke Andar Hawa Ko 1,500°C Par Kaise Burn Kiya Jata Hai (3D Cutaway)",
            "Bullet Train 320 km/h Par Bhi Patari Se Kyun Nahi Utarti (Conical Wheel Physics)",
            "MRI Machine Ke Andar Giant Magnet Bina X-Ray Body Scan Kaise Karta Hai",
            "Touchscreen Kaise Samajhta Hai Ki Ungli Lagayi Hai Ya Pen (Capacitive Grid 3D)",
            "Airplane Cabin 35,000 Feet Par Oxygen Aur Pressure Kaise Maintain Karta Hai",
            "Car Ka Differential Gear Turn Lete Waqt Dono Pahiye Alag Speed Par Kaise Ghumata Hai",
            "GPS Satellite Sirf 4 Radio Signals Se Aapki 3 Meter Exact Location Kaise Batata Hai",
            "Nuclear Submarine 6 Mahine Paani Ke Neeche Oxygen Aur Peene Ka Paani Kaise Banati Hai",
            "Fiber Optic Cable Baalon Se Patle Glass Mein Poora Internet Light Speed Par Kaise Bhejta Hai",
            "Microwave Oven Khana Andar Se Garam Karta Hai Par Plate Thandi Kyun Rehti Hai",
            "Skyscraper Ke Andar 700-Ton Tuned Mass Damper Earthquake Ko Kaise Rokta Hai",
            "Noise-Cancelling Headphones Bahar Ka Shor Ulte Sound Wave Se Kaise Gayab Karte Hain",
            "Rocket Launch Par Space Mein Seedha Upar Jane Ke Bajaye Curve Kyun Leta Hai",
            "Heart Valves 100 Saal Tak Bina Ruke 3 Billion Beats Kaise Pump Karte Hain",
            "Li-Ion Battery Fast Charging Mein 80 Percent Ke Baad Slow Kyun Ho Jati Hai",
        ],
    },
    # =========================================================================
    # EXPANSION CHANNELS (SLOTS 11-15: HIGH-CONVERSION HINDI + US 2D & DEALS)
    # =========================================================================
    {
        "id": "darkpsych_hi",
        "alias": "in6",
        "slot": 11,
        "region": "IN",
        "timezone": "Asia/Kolkata",
        "utc_offset_hours": 5.5,
        "daily_format": "shorts_5_autodm",
        "long_per_day": 0,
        "shorts_per_day": 5,
        "long_minutes": 8.0,
        "publish_slots_local": ["08:30", "12:00", "15:30", "18:45", "21:15"],
        "publish_hour_ist": 20,
        "auto_dm": True,
        "pdf_guide": True,
        "dm_keyword": "MIND",
        "name": "Core Mind Hindi",
        "handles": ["@CoreMindHindi", "@MindDecodeIN", "@DarkPsychBharat"],
        "tagline": "DECODE HUMAN BEHAVIOR & MIND GAMES",
        "niche": "Dark Psychology 2D Explainers, Persuasion Defense & Body Language Secrets (Hindi)",
        "skills": ["cinematic-film", "motionmaxxing", "viral-reel-factory"],
        "engine": "editorial_alert",
        "short_style": "editorial_alert",
        "look": "wall",
        "caption_style": "highlighter",
        "category_id": "27",
        "language": "hi",
        "voice": "hi-IN-MadhurNeural",
        "short_voice": "hi-IN-MadhurNeural",
        "bgm": "paint_sfx/bgm_mystery.mp3",
        "short_bgm": "bgm_tonight.mp3",
        "palette": {
            "bg": "#0D0B14",
            "surface": "#181326",
            "accent": "#E11D48",
            "highlight": "#FACC15",
            "ink": "#F8FAFC",
            "muted": "#94A3B8",
        },
        "keywords": ["dark psychology hindi", "human behavior facts", "mind tricks hindi", "2d psychology explainer"],
        "about": "Core Mind Hindi decodes subtle psychological traps, negotiation tactics, and body language cues through high-retention 2D visual stories.\n\nComment MIND for our free Mind-Defense Playbook PDF.",
        "topics": [
            "5 Dark Psychology Tricks Jinse Log Aapki Haan Nikalwate Hain (Aur Unka Tod)",
            "Silence Power: Baat Karte Waqt 4 Second Chup Rehne Se Samne Wala Sach Kyun Bolta Hai",
            "Anchoring Effect: Mall AurMenus Aapko Mehnga Option Kharidne Par Kaise Majboor Karte Hain",
            "Gaslighting Ke 3 Chhupe Signals Jinhe Log Galti Se Apni Bhool Samajh Lete Hain",
            "Halo Effect: Pehle 7 Second Mein Brain Kisi Insaan Ko Smart Ya Weak Kaise Judge Karta Hai",
            "Foot-in-the-Door Trick: Chhoti Madad Maang Kar Log Bada Kaam Kaise Karwa Lete Hain",
        ],
    },
    {
        "id": "in7_smart_gadget_deals",
        "alias": "in7",
        "slot": 12,
        "region": "IN",
        "timezone": "Asia/Kolkata",
        "utc_offset_hours": 5.5,
        "daily_format": "shorts_5_autodm",
        "long_per_day": 0,
        "shorts_per_day": 5,
        "long_minutes": 8.0,
        "publish_slots_local": ["10:15", "13:45", "17:15", "20:00", "22:30"],
        "publish_hour_ist": 20,
        "auto_dm": True,
        "pdf_guide": True,
        "dm_keyword": "DEAL",
        "name": "Smart Gadget Lab",
        "handles": ["@SmartGadgetLabIN", "@GadgetVerdictHindi", "@TopTechFindsIN"],
        "tagline": "REAL GADGET TESTS & DIRECT BUY LINKS",
        "niche": "Smart Gadgets, Bluetooth Party Speakers, Sonic Grooming & Flipkart Best-Value Finds (Hinglish)",
        "skills": ["video-shotcraft", "motionmaxxing", "viral-reel-factory"],
        "engine": "blueprint_v3",
        "short_style": "blueprint_keynote",
        "look": "studio",
        "caption_style": "highlighter",
        "category_id": "28",
        "language": "hi",
        "voice": "hi-IN-MadhurNeural",
        "short_voice": "hi-IN-MadhurNeural",
        "bgm": "bgm_walking_963.mp3",
        "short_bgm": "bgm_walking_963.mp3",
        "palette": {
            "bg": "#F4F6FB",
            "surface": "#0F172A",
            "accent": "#2563EB",
            "highlight": "#F59E0B",
            "ink": "#0F172A",
            "muted": "#475569",
        },
        "keywords": ["best gadgets under 500 flipkart", "bluetooth party speaker with mic", "sonic electric toothbrush review hindi"],
        "about": "Smart Gadget Lab tests real everyday audio, grooming, and desk gadgets — Comment DEAL on any Short/Reel to get the exact verified Flipkart link in your DM within 5 seconds!",
        "topics": [
            "Manual Brush Vs 40,000 VPM Sonic Electric Toothbrush — 14 Din Mein Kya Farak Padta Hai",
            "₹1,500 Ke Andar Wireless Karaoke Mic Wala 35W Party Speaker House Party Test",
            "5 Smart Daily-Use Waterproof Gadgets Under ₹599 Jo Har Hostel Aur Ghar Mein Kaam Aate Hain",
            "Saste ₹200 Fake Brush Vs IPX7 DuPont 6-Mode Sonic Brush — Asli Sach",
            "TWS Dual-Pairing Kya Hota Hai? 2 Portable Speakers Ko Home Theatre Kaise Banayein",
            "Creator Starter Audio Kit: Bina Mehnge Studio Ke Phone Se Crisp Voice Aur Karaoke Setup",
        ],
    },
    {
        "id": "in8_ai_builder_playbook",
        "alias": "in8",
        "slot": 13,
        "region": "IN",
        "timezone": "Asia/Kolkata",
        "utc_offset_hours": 5.5,
        "daily_format": "shorts_5_autodm",
        "long_per_day": 0,
        "shorts_per_day": 5,
        "long_minutes": 8.0,
        "publish_slots_local": ["08:45", "12:15", "15:45", "19:00", "21:45"],
        "publish_hour_ist": 19,
        "auto_dm": True,
        "pdf_guide": True,
        "dm_keyword": "BUILD",
        "name": "AI Builder Playbook",
        "handles": ["@AIBuilderPlaybookIN", "@NoCodeBharatLab", "@AutomateWithAI_IN"],
        "tagline": "BUILD REAL APPS & AUTOMATIONS IN MINUTES",
        "niche": "No-Code AI App Building, Open-Source GitHub Tools & Freelance Automation Workflows (Hinglish)",
        "skills": ["video-shotcraft", "motionmaxxing", "viral-reel-factory"],
        "engine": "blueprint_v3",
        "short_style": "blueprint_keynote",
        "look": "studio",
        "caption_style": "highlighter",
        "category_id": "28",
        "language": "hi",
        "voice": "hi-IN-MadhurNeural",
        "short_voice": "hi-IN-MadhurNeural",
        "bgm": "bgm_walking_963.mp3",
        "short_bgm": "bgm_walking_963.mp3",
        "palette": {
            "bg": "#F2ECE1",
            "surface": "#0B1120",
            "accent": "#059669",
            "highlight": "#F59E0B",
            "ink": "#111827",
            "muted": "#6B7280",
        },
        "keywords": ["no code ai app builder hindi", "github open source ai tools", "n8n automation hindi"],
        "about": "Turn open-source GitHub repos and free AI APIs into real working apps, websites, and 24/7 automations.\n\nComment BUILD for step-by-step starter kits.",
        "topics": [
            "GitHub Ki Kisi Bhi Open-Source Repo Ko 5 Minute Mein Apne Laptop Par Kaise Chalayein",
            "Cloudflare Workers Free Plan Par 24/7 Telegram Aur Instagram Bot Bina Server Kaise Banayein",
            "Local Shop Ke Liye WhatsApp Order Catalog Website Free AI Se 10 Minute Mein Kaise Banayein",
            "Google Sheets Ko Free AI Agent Se Connect Karke Auto-Lead Tracker Kaise Banayein",
            "3 Free Open-Source Video Editing Aur Voice Tools Jo Paid SaaS Ko Replace Karte Hain",
            "Resume PDF Ko Interactive Live Portfolio Website Mein 3 Minute Mein Kaise Badlein",
        ],
    },
    {
        "id": "darkpsych_en",
        "alias": "us6",
        "slot": 14,
        "region": "US",
        "timezone": "America/New_York",
        "utc_offset_hours": -5.0,
        "daily_format": "hybrid_1long_4shorts",
        "long_per_day": 1,
        "shorts_per_day": 4,
        "long_minutes": 10.0,
        "publish_slots_local": ["08:15", "11:15", "13:45", "17:15", "20:15"],
        "publish_hour_ist": 22,
        "auto_dm": True,
        "pdf_guide": True,
        "dm_keyword": "PSYCH",
        "name": "Mind Forensics",
        "handles": ["@MindForensicsHQ", "@DarkPsychDecoded", "@BehavioralLabUS"],
        "tagline": "HOW INVISIBLE PSYCHOLOGY SHAPES EVERY CHOICE",
        "niche": "Behavioral Psychology, Persuasion Forensics & Cognitive Biases 2D Animated Explainers",
        "skills": ["cinematic-film", "motionmaxxing"],
        "engine": "skia_cinematic",
        "short_style": "evidence_board",
        "look": "wall",
        "caption_style": "highlighter",
        "category_id": "27",
        "language": "en",
        "voice": "en-US-ChristopherNeural",
        "short_voice": "en-US-ChristopherNeural",
        "bgm": "paint_sfx/bgm_mystery.mp3",
        "short_bgm": "bgm_tonight.mp3",
        "palette": {
            "bg": "#0F111A",
            "surface": "#1A1D2D",
            "accent": "#EF4444",
            "highlight": "#FBBF24",
            "ink": "#F8FAFC",
            "muted": "#94A3B8",
        },
        "keywords": ["dark psychology animated", "cognitive biases explained", "persuasion tactics 2d explainer"],
        "about": "Mind Forensics visualizes the hidden psychological levers behind persuasion, status games, and everyday decisions.\n\nNew animated breakdown daily.",
        "topics": [
            "5 Dark Psychology Tricks People Secretly Use on You (And How to Break Them)",
            "Why Staying Silent for 4 Seconds Forces Manipulators to Reveal Their Real Motive",
            "The Decoy Pricing Trap That Makes You Pick the Most Profitable Menu Item",
            "How Intermittent Reinforcement Turns Ordinary Apps Into Unbreakable Habits",
            "Why Admitting One Small Flaw Instantly Makes People Trust Everything Else You Say",
            "The Sunk Cost Trap: Why Smart People Stay Too Long in Bad Deals",
        ],
    },
    {
        "id": "ch7_autonomous_wealth",
        "alias": "us7",
        "slot": 15,
        "region": "US",
        "timezone": "America/New_York",
        "utc_offset_hours": -5.0,
        "daily_format": "hybrid_1long_4shorts",
        "long_per_day": 1,
        "shorts_per_day": 4,
        "long_minutes": 10.0,
        "publish_slots_local": ["09:15", "12:15", "15:00", "18:15", "21:15"],
        "publish_hour_ist": 23,
        "auto_dm": True,
        "pdf_guide": True,
        "dm_keyword": "SYSTEM",
        "name": "Autonomous Leverage",
        "handles": ["@AutonomousLeverageHQ", "@OnePersonSystems", "@AILeverageCasebook"],
        "tagline": "ONE-PERSON SYSTEMS & MODERN BUSINESS ECONOMICS",
        "niche": "Solo-Founder AI Systems, High-Margin Micro-SaaS Architecture & Business Case Studies",
        "skills": ["motionmaxxing", "video-shotcraft", "cinematic-film"],
        "engine": "skia_cinematic",
        "short_style": "motionmaxxing_shotcraft",
        "look": "charcoal",
        "caption_style": "highlighter",
        "category_id": "28",
        "language": "en",
        "voice": "en-US-AndrewMultilingualNeural",
        "short_voice": "en-US-AndrewMultilingualNeural",
        "bgm": "bgm_walking_963.mp3",
        "short_bgm": "bgm_walking_963.mp3",
        "palette": {
            "bg": "#090D16",
            "surface": "#111827",
            "accent": "#10B981",
            "highlight": "#38BDF8",
            "ink": "#F9FAFB",
            "muted": "#9CA3AF",
        },
        "keywords": ["ai automation systems", "one person business architecture", "micro saas economics"],
        "about": "How tiny teams and solo engineers use open-source AI, edge compute, and smart distribution to outperform 50-person agencies.\n\nComment SYSTEM for architecture blueprints.",
        "topics": [
            "How Solo Engineers Replace $4,000 Monthly SaaS Bills With Free Edge Workers",
            "Why Distribution Systems Beat Raw Code Quality in Every Micro-SaaS Market",
            "Inside the 3-Layer Automation Stack That Runs 24/7 With Zero Servers",
            "How Productized Niche Workflows Out-Earn Generic AI Chat Wrappers 10 to 1",
            "Why Boring B2B Document Pipelines Have the Lowest Churn in Software",
            "How Multi-Model Token Routing Cuts AI Inference Costs by 82 Percent",
        ],
    },
]

CHANNELS_BY_ID_ALL: dict[str, dict] = {c["id"]: c for c in _ALL_CHANNEL_SPECS}

# Strictly lock active portfolio to 5 High-RPM Flagship Channels (`in1`, `in3`, `in2`, `us5`, `us1`):
# Every channel publishes 2 Best Videos/Day (1 Long-Form + 1 Short-Form) with isolated account details & Repeatable-Watch structure.
ACTIVE_FIVE_IDS: tuple[str, ...] = (
    "in1_neuralvortex_ai",
    "in3_paisa_blueprint",
    "in2_cyber_shield",
    "ch5_ai_saas_lab",
    "ch1_ancient_body",
)

STANDALONE_HOLD_IDS: tuple[str, ...] = tuple(
    c["id"] for c in _ALL_CHANNEL_SPECS if c["id"] not in ACTIVE_FIVE_IDS
)

_FIVE_SLOTS_LOCAL: dict[str, list[str]] = {
    "in1_neuralvortex_ai": ["12:30", "19:30"],  # 12:30 IST Short -> 19:30 IST Flagship Long-Form
    "in3_paisa_blueprint": ["13:00", "20:00"],  # 13:00 IST Short -> 20:00 IST Flagship Long-Form
    "in2_cyber_shield": ["13:30", "20:30"],     # 13:30 IST Short -> 20:30 IST Flagship Long-Form
    "ch5_ai_saas_lab": ["09:30", "13:00"],      # 09:30 EST Short -> 13:00 EST Flagship Long-Form ($18-$32 RPM)
    "ch1_ancient_body": ["08:00", "11:30"],     # 08:00 EST Short -> 11:30 EST Flagship Long-Form ($14-$24 RPM)
}

_HIGH_RPM_PROFILES: dict[str, dict[str, str]] = {
    "in1_neuralvortex_ai": {
        "rpm_tier": "HIGH_RPM_AI_SAAS_DEV (₹350–₹900 / $6–$14 Global)",
        "repeatable_watch": "3-Tool Exact Setup Stack + Pause-to-Read Prompt/CLI Card + Seamless Loop",
    },
    "in3_paisa_blueprint": {
        "rpm_tier": "HIGH_RPM_WEALTH_BIZ_FINANCE (₹450–₹1,100 / $7–$16 Global)",
        "repeatable_watch": "Unit-Economics Margin Card + 3-Step Revenue Flywheel + Seamless Loop",
    },
    "in2_cyber_shield": {
        "rpm_tier": "HIGH_RPM_FINTECH_SECURITY (₹320–₹850 / $5–$13 Global)",
        "repeatable_watch": "Scam vs Lock Split-Screen + 3-Setting Banking/Phone Checklist + Loop",
    },
    "ch5_ai_saas_lab": {
        "rpm_tier": "TIER1_US_B2B_SAAS_CLOUD ($18–$32 RPM)",
        "repeatable_watch": "$150-vs-$0 Architecture Table + Copy-Paste CLI Stack + Seamless Loop",
    },
    "ch1_ancient_body": {
        "rpm_tier": "TIER1_US_LONGEVITY_BIOSYSTEMS ($14–$24 RPM)",
        "repeatable_watch": "Ancient-vs-Modern Biomarker Chart + 3 Measurable Body Mechanisms + Loop",
    },
}

CHANNEL_SPECS: list[dict] = []
for _idx, _cid in enumerate(ACTIVE_FIVE_IDS, start=1):
    _spec = dict(CHANNELS_BY_ID_ALL[_cid])
    _spec["slot"] = _idx
    _spec["daily_format"] = "best_1long_1short"
    _spec["long_per_day"] = 1
    _spec["shorts_per_day"] = 1
    _spec["long_minutes"] = 8.0
    _spec["publish_slots_local"] = list(_FIVE_SLOTS_LOCAL[_cid])
    _rpm_prof = _HIGH_RPM_PROFILES.get(_cid, {})
    _spec["rpm_tier"] = _rpm_prof.get("rpm_tier", "HIGH_RPM")
    _spec["repeatable_watch"] = _rpm_prof.get("repeatable_watch", "Dense 3-Step Checklist + Loop")
    CHANNEL_SPECS.append(_spec)

STANDALONE_SPECS: list[dict] = [dict(CHANNELS_BY_ID_ALL[_cid]) for _cid in STANDALONE_HOLD_IDS]

CHANNELS_BY_ID: dict[str, dict] = {c["id"]: c for c in CHANNEL_SPECS}


def list_channels(region: str | None = None) -> list[dict]:
    """Return active 5 flagship channels optionally filtered by region ('US', 'IN', or None for all 5)."""
    if not region or region.strip().lower() in ("all", "*"):
        return list(CHANNEL_SPECS)
    reg = region.strip().upper()
    if reg in ("INDIA", "IND"):
        reg = "IN"
    if reg in ("USA", "GLOBAL", "EN"):
        reg = "US"
    return [c for c in CHANNEL_SPECS if c["region"] == reg]


def get_channel(ch_id: str) -> dict:
    key = ch_id.strip().lower()
    if key in CHANNELS_BY_ID:
        return CHANNELS_BY_ID[key]
    # Backward compatibility for legacy ch5_hidden_empires
    if key == "ch5_hidden_empires":
        return CHANNELS_BY_ID["ch5_ai_saas_lab"]
    for c in CHANNEL_SPECS:
        if key in (
            f"ch{c['slot']}",
            str(c["slot"]),
            c.get("alias", "").lower(),
            c["name"].lower(),
        ):
            return c
    # Inactive archive fallback so older single-channel scripts don't crash if invoked manually
    if key in CHANNELS_BY_ID_ALL:
        return CHANNELS_BY_ID_ALL[key]
    for c in _ALL_CHANNEL_SPECS:
        if key in (c.get("alias", "").lower(), c["name"].lower()):
            return c
    raise SystemExit(f"Unknown channel '{ch_id}'. Active 5 channels: {', '.join(c['alias'] for c in CHANNEL_SPECS)}")


def resolve_targets(target: str) -> list[dict]:
    """Resolve 'all', 'us', 'in', comma-separated IDs, or single slot/alias/ID."""
    t = target.strip().lower()
    if t in ("all", "*"):
        return list(CHANNEL_SPECS)
    if t in ("us", "usa", "english"):
        return list_channels("US")
    if t in ("in", "india", "hindi", "hinglish"):
        return list_channels("IN")
    if "," in t:
        return [get_channel(part) for part in t.split(",") if part.strip()]
    return [get_channel(t)]


def token_path_for(ch_id: str) -> Path:
    ch = get_channel(ch_id)
    SECRETS_DIR.mkdir(parents=True, exist_ok=True)
    return SECRETS_DIR / f"yt_{ch['id']}.json"


def ig_token_path_for(ch_id: str) -> Path:
    ch = get_channel(ch_id)
    SECRETS_DIR.mkdir(parents=True, exist_ok=True)
    return SECRETS_DIR / f"ig_{ch['id']}.json"


def channel_dir(ch_id: str) -> Path:
    ch = get_channel(ch_id)
    p = CHANNELS_DIR / ch["id"]
    p.mkdir(parents=True, exist_ok=True)
    return p


def output_root_for(ch_id: str) -> Path:
    ch = get_channel(ch_id)
    p = NETWORK_OUT / ch["id"]
    p.mkdir(parents=True, exist_ok=True)
    return p


def shorts_output_root_for(ch_id: str) -> Path:
    ch = get_channel(ch_id)
    p = NETWORK_OUT / ch["id"] / "shorts"
    p.mkdir(parents=True, exist_ok=True)
    return p


def bgm_path_for(ch_id: str, is_short: bool = False) -> Path | None:
    ch = get_channel(ch_id)
    rel = ch.get("short_bgm" if is_short else "bgm") or "paint_sfx/bgm_curious.mp3"
    for cand in (AUDIO_ROOT / rel, AUDIO_SFX_DIR / rel):
        if cand.exists():
            return cand
    return None


def ensure_topics_file(ch_id: str) -> Path:
    ch = get_channel(ch_id)
    tf = channel_dir(ch["id"]) / "topics.txt"
    if not tf.exists():
        tf.write_text("\n".join(ch["topics"]) + "\n", encoding="utf-8")
    return tf


def replenish_channel_topics(ch_id: str, min_unused: int = 8) -> int:
    """Auto-replenish +15 High-RPM Repeatable-Watch topics via 12–15 Competitor Pattern Radar first (zero manual guesswork)."""
    ch = get_channel(ch_id)
    tf = ensure_topics_file(ch["id"])
    lines = [ln.strip() for ln in tf.read_text(encoding="utf-8").splitlines() if ln.strip()]
    unused = [ln for ln in lines if not ln.startswith("#") and not ln.startswith("[DONE]")]
    if len(unused) >= min_unused:
        return 0
    try:
        from ..competitor_radar import refresh_topics_from_competitors
        rep = refresh_topics_from_competitors(ch["id"], capture_screens=False, append_to_queue=True)
        added_n = int(rep.get("appended_to_topics_txt") or 0)
        if added_n > 0:
            print(f"[topics:{ch['id']}] Competitor Radar replenished +{added_n} High-RPM repeatable topics")
            return added_n
    except Exception as rad_exc:
        print(f"[topics:{ch['id']}] Competitor Radar fallback ({str(rad_exc)[:80]})")
    try:
        from ..llm_router import generate
        lang_hint = "English (US Tier-1 audience)" if ch["region"] == "US" else "natural Roman Hinglish (Indian audience)"
        prompt = (
            f"Generate 15 fresh, verifiable, High-RPM, Repeatable-Watch ('repetitive watch content') video topics for "
            f"'{ch['name']}' ({ch['handles'][0]}) in niche: {ch['niche']} ({ch.get('rpm_tier', 'HIGH_RPM')}).\n"
            f"Language: {lang_hint}.\n"
            f"Rules: High advertiser CPM keywords, 3-step pause-worthy frameworks viewers rewatch 2-3x, zero IP copying.\n"
            f"Avoid duplicating any of these recent topics: {lines[-20:]}\n"
            f"Return JSON: {{\"topics\": [\"topic 1\", ...]}}"
        )
        raw = generate(prompt, json_mode=True, temperature=0.85)
        data = json.loads(raw)
        existing_lower = {re.sub(r"^\[DONE\]\s*", "", x).lower() for x in lines}
        added = []
        for item in data.get("topics", []):
            t = str(item).strip()
            if t and t.lower() not in existing_lower:
                added.append(t)
                existing_lower.add(t.lower())
        if added:
            with open(tf, "a", encoding="utf-8") as f:
                f.write("\n" + "\n".join(added) + "\n")
            print(f"[topics:{ch['id']}] auto-replenished +{len(added)} fresh topics")
        return len(added)
    except Exception as exc:
        print(f"[topics:{ch['id']}] replenish skipped ({str(exc)[:90]})")
        return 0


def next_topic(ch_id: str, custom_topic: str | None = None) -> tuple[str, bool]:
    """Return (topic, from_queue). Auto-replenishes when queue runs low."""
    if custom_topic and custom_topic.strip():
        return custom_topic.strip(), False
    tf = ensure_topics_file(ch_id)
    lines = [ln.strip() for ln in tf.read_text(encoding="utf-8").splitlines() if ln.strip()]
    unused = [ln for ln in lines if not ln.startswith("#") and not ln.startswith("[DONE]")]
    if len(unused) < 6:
        replenish_channel_topics(ch_id, min_unused=8)
        lines = [ln.strip() for ln in tf.read_text(encoding="utf-8").splitlines() if ln.strip()]
        unused = [ln for ln in lines if not ln.startswith("#") and not ln.startswith("[DONE]")]
    if unused:
        return unused[0], True
    ch = get_channel(ch_id)
    return ch["topics"][0], False


def next_batch_topics(ch_id: str, count: int) -> list[tuple[str, bool]]:
    """Return up to `count` distinct unused topics for a daily multi-video wave."""
    tf = ensure_topics_file(ch_id)
    lines = [ln.strip() for ln in tf.read_text(encoding="utf-8").splitlines() if ln.strip()]
    unused = [ln for ln in lines if not ln.startswith("#") and not ln.startswith("[DONE]")]
    if len(unused) < count + 3:
        replenish_channel_topics(ch_id, min_unused=count + 6)
        lines = [ln.strip() for ln in tf.read_text(encoding="utf-8").splitlines() if ln.strip()]
        unused = [ln for ln in lines if not ln.startswith("#") and not ln.startswith("[DONE]")]
    picked = [(t, True) for t in unused[:count]]
    if len(picked) < count:
        ch = get_channel(ch_id)
        for fallback in ch["topics"]:
            if len(picked) >= count:
                break
            if all(p[0] != fallback for p in picked):
                picked.append((fallback, False))
    return picked


def mark_topic_done(ch_id: str, topic: str) -> None:
    tf = ensure_topics_file(ch_id)
    lines = tf.read_text(encoding="utf-8").splitlines()
    out = []
    marked = False
    for ln in lines:
        if not marked and ln.strip() == topic.strip():
            out.append(f"[DONE] {ln.strip()}")
            marked = True
        else:
            out.append(ln)
    tf.write_text("\n".join(out) + "\n", encoding="utf-8")


def slugify(text: str, max_len: int = 44) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s[:max_len].strip("-") or "episode"


def save_registry() -> Path:
    CHANNELS_DIR.mkdir(parents=True, exist_ok=True)
    reg = CHANNELS_DIR / "registry.json"
    summary = [
        {
            "id": c["id"],
            "alias": c["alias"],
            "slot": c["slot"],
            "region": c["region"],
            "timezone": c["timezone"],
            "daily_format": c["daily_format"],
            "daily_videos": c["long_per_day"] + c["shorts_per_day"],
            "long_per_day": c["long_per_day"],
            "shorts_per_day": c["shorts_per_day"],
            "publish_slots_local": c["publish_slots_local"],
            "name": c["name"],
            "handles": c["handles"],
            "niche": c["niche"],
            "skills": c["skills"],
            "look": c["look"],
            "short_style": c["short_style"],
            "engine": c["engine"],
            "language": c["language"],
            "voice": c["voice"],
            "auto_dm": c["auto_dm"],
            "pdf_guide": c["pdf_guide"],
            "dm_keyword": c["dm_keyword"],
            "token_file": f"secrets/yt_{c['id']}.json",
            "ig_token_file": f"secrets/ig_{c['id']}.json",
        }
        for c in CHANNEL_SPECS
    ]
    reg.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

    standalone_reg = CHANNELS_DIR / "standalone_registry.json"
    standalone_summary = [
        {
            "id": c["id"],
            "alias": c["alias"],
            "slot": c["slot"],
            "region": c["region"],
            "timezone": c["timezone"],
            "mode": "standalone_hold",
            "publish_slots_local": c["publish_slots_local"],
            "name": c["name"],
            "handles": c["handles"],
            "niche": c["niche"],
            "skills": c["skills"],
            "look": c["look"],
            "short_style": c["short_style"],
            "engine": c["engine"],
            "language": c["language"],
            "voice": c["voice"],
            "auto_dm": c["auto_dm"],
            "pdf_guide": c["pdf_guide"],
            "dm_keyword": c["dm_keyword"],
            "token_file": f"secrets/yt_{c['id']}.json",
            "ig_token_file": f"secrets/ig_{c['id']}.json",
        }
        for c in STANDALONE_SPECS
    ]
    standalone_reg.write_text(json.dumps(standalone_summary, indent=2, ensure_ascii=False), encoding="utf-8")
    return reg

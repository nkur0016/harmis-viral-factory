"""Build the 4-page Free VoiceStudio Open-Source Kit PDF (Comment VOICE) and register in site/drops.json."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from guide_builder import build
from harmis.daily import _register_drop

SPEC = {
    "slug": "voicestudio-free-kit",
    "category": "AI Voice & Audio",
    "title": "VoiceStudio Open-Source Kit (₹0 Local ElevenLabs)",
    "subtitle": "1-click Windows/Mac setup for github.com/debpalash/VoiceStudio + Commercial-Safe Engine Matrix + Local API.",
    "summary": "Clone voices from 5–15 seconds of speech, dub videos, and generate studio audio in 646 languages locally with zero monthly subscription using VoiceStudio.",
    "steps": [
        "Download the 1-click installer from github.com/debpalash/VoiceStudio/releases/latest",
        "Open Settings -> Models -> TTS and pick a Commercial OK engine (MOSS-TTS-Nano / CosyVoice 3 / VoxCPM2)",
        "Generate inside the desktop app or call http://localhost:3900/v1/audio/speech from Python/n8n",
    ],
    "pages": [
        {
            "title": "01 · Official GitHub Repo & 1-Click Install",
            "cards": [
                {"h": "Official Open-Source Repository", "pill": "FREE FOREVER", "tone": "g",
                 "p": "GitHub: https://github.com/debpalash/VoiceStudio | Website: https://voicestudio.sh | Direct Windows/Mac/Linux releases: github.com/debpalash/VoiceStudio/releases/latest"},
                {"h": "What You Get Locally (Zero Cloud Account)", "pill": "646 LANGUAGES", "tone": "b",
                 "p": "Voice Cloning (5–15s sample), Text-to-Voice Design, Auto Video Dubbing with synced waveforms, Audiobook Studio, Offline Whisper Transcription, and Local MCP/REST API."},
            ],
            "steps": [
                "Download the latest Windows .exe or macOS .dmg installer from Releases (Python & FFmpeg bootstrap automatically)",
                "Launch VoiceStudio -> Settings -> Performance to verify GPU / CPU acceleration",
                "Import a 7–15 second clean voice sample (only your own voice or consented speaker!)",
            ],
        },
        {
            "title": "02 · Hardware & Monetization License Guide (Read First!)",
            "cards": [
                {"h": "Commercial-Safe Engines (For Monetized YouTube/Reels)", "pill": "COMMERCIAL OK", "tone": "g",
                 "p": "MOSS-TTS-Nano (409 MB, CPU realtime 48 kHz), KittenTTS (81 MB CPU), CosyVoice 3 (Apache-2.0), VoxCPM2 (30 langs 48 kHz), GPT-SoVITS (MIT), and Gemini Flash TTS Free Tier."},
                {"h": "License Warning on Default OmniVoice Weights", "pill": "NON-COMMERCIAL", "tone": "r",
                 "p": "VoiceStudio's default k2-fsa/OmniVoice (600+ langs) is labeled Non-Commercial (CC-BY-NC) and prefers 6 GB+ VRAM. Use it for personal learning/demos; pick a green 'Commercial OK' model for monetized channels!"},
            ],
            "steps": [
                "4 GB VRAM / CPU-only laptops: Start with MOSS-TTS-Nano (409 MB) or KittenTTS (81 MB) for fast realtime runs",
                "6 GB–12 GB+ GPU / Apple Silicon (M1–M4): Unlock VoxCPM2 (48 kHz) or CosyVoice 3 for studio voice cloning",
                "Always check the green 'Commercial OK' badge inside Settings -> Models -> TTS before publishing ads/monetized videos",
            ],
        },
        {
            "title": "03 · Local OpenAI-Compatible API (Port 3900)",
            "cards": [
                {"h": "Zero-Cost Drop-In Replacement for Paid TTS APIs", "pill": "LOCAL API", "tone": "b",
                 "p": "Endpoint: POST http://localhost:3900/v1/audio/speech | Health: GET http://localhost:3900/health | Docs: http://localhost:3900/openapi.json"},
                {"h": "Copy-Paste Python / cURL Automation Snippet", "pill": "COPY CODE", "tone": "g",
                 "p": "curl http://localhost:3900/v1/audio/speech -H 'Content-Type: application/json' -d '{\"model\":\"tts-1\",\"input\":\"Namaste! Ye audio 100% local bana hai.\",\"voice\":\"default\"}' --output voice.wav"},
            ],
            "steps": [
                "Start VoiceStudio on your laptop — its local server automatically listens on http://localhost:3900",
                "Connect n8n, Python scripts, or MCP agents directly to /v1/audio/speech with zero per-character fees",
                "For 24/7 cloud automation while your laptop is OFF, pair with Google AI Studio free Gemini Flash TTS",
            ],
        },
        {
            "title": "04 · Make Any Voice Sound Like a ₹1 Lakh Studio",
            "cards": [
                {"h": "Broadcast Mastering Chain (FFmpeg)", "pill": "PRO POLISH", "tone": "o",
                 "p": "highpass=f=75, equalizer=f=170:g=2.2, equalizer=f=420:g=-1.8, equalizer=f=3100:g=2.4, acompressor=threshold=-16dB:ratio=2.6, loudnorm=I=-13.6:TP=-1.8:LRA=4.5"},
                {"h": "More Evergreen AI Tools With @neuralvortex_ai", "pill": "DAILY KITS", "tone": "g",
                 "p": "Follow @neuralvortex_ai for tested, real open-source AI tools, free builder kits, and zero-subscription creator workflows."},
            ],
            "steps": [
                "Record or select a crisp, noise-free 8-second reference voice with natural conversational pacing",
                "Layer a warm acoustic instrumental at -13.6 LUFS with sidechain ducking so the voice stays upfront",
                "Save this PDF & share with a creator friend still paying ₹1,800+/month for voiceovers!",
            ],
            "foot": "Evergreen AI Audio Kit by @neuralvortex_ai · Official open-source project: github.com/debpalash/VoiceStudio",
        },
    ],
}

if __name__ == "__main__":
    out = build(SPEC)
    _register_drop(SPEC, out.with_suffix(".pdf").name)
    print("PDF BUILT:", out.with_suffix(".pdf"))

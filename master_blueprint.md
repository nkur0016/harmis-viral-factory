# MASTER BLUEPRINT: AUTONOMOUS CONTENT FACTORY & MONETIZATION ENGINE

## 1. OBJECTIVE
Operate a 24/7 autonomous pipeline generating and publishing 5 daily videos to YouTube and Instagram with zero manual intervention, utilizing 100% free tools and APIs.

## 2. DIRECTORIES & DATABASES
- Working Directory: `./`
- SQLite Log Database: `./production_log.db`
- Temp Assets Folder: `./temp_assets/`

## 3. EXECUTION STEPS (AUTOMATED LOOP)
1. **Trend Scrape:** Fetch top viral toddler/kids/fact trends using lightweight scripts (`yt-dlp` or RSS).
2. **Gemini Script Generation:** Call `gemini-2.5-flash` using `GEMINI_API_KEY` with strict JSON schema response:
   - Fixed Character Seed: `429815`
   - Hook, 3-second scene blocks, voiceover text, and visual prompt prefix: `"3D Cocomelon style animation, Pixar cute aesthetic, vibrant colors, 8k resolution"`.
3. **Audio Synthesis:** Generate voice stems using `edge-tts` (`en-US-AnaNeural`, pitch `+15Hz`, rate `+5%`). Mix background music using `pydub`.
4. **Visual & Render Engine:** Fetch images from `https://image.pollinations.ai/prompt/...` using the fixed seed. Apply 60fps Ken Burns motion effects via OpenCV/MoviePy. Extract word timestamps using `faster-whisper` and overlay bouncy karaoke subtitles.
5. **Multi-Platform Publishing:**
   - YouTube: Upload via API (Max 3/day) or Playwright headless session (remaining uploads). Set `selfDeclaredMadeForKids: True` for safety.
   - Instagram: Upload 9:16 vertical video as Reel via `instagrapi` using session cookies with randomized human delays.
6. **Monetization Funnel:** Automatically pin a comment and description link pointing to free digital downloads/affiliate products.
7. **Community & Telegram Sync:** Check comments every 2 hours, reply via Gemini, and send status logs to Telegram via `TELEGRAM_BOT_TOKEN`.
8.
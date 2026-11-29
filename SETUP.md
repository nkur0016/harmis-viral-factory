# Project Harmis: Setup Guide

## 0. Already done
- Python + Node/Remotion (`studio/src/Editorial.tsx`) + FFmpeg + Playwright + `cinematic-film` (`Moh4696/cinematic-skill`) installed and verified
- **Studio Editorial Engine (`harmis/editorial.py` + `harmis/daily.py`):** 5 studio lighting themes (`emerald`, `crimson`, `cyan`, `amber`, `violet`), Kallaway 9-part storytelling, bespoke vector motion diagrams, 15 commercial-free Mixkit studio SFX & BGM tracks, Cartesia Sonic → `edge-tts` automatic voice failover
- **Multi-Model LLM Failover (`harmis/llm_router.py`):** FreeLLMAPI (`:3001`) / OmniRoute (`:20128`) → OpenRouter Free → Groq Free → Gemini → local Ollama
- **Never-Expire Token Guard (`harmis/token_guard.py` + `.github/workflows/token-keepalive.yml`):** Auto-refreshes YouTube OAuth + 60-day Instagram long-lived tokens
- **Live Flagship Reel on `@neuralvortex_ai`:** `output/2026-11-22_mirror-prompt-editorial/` (`https://www.instagram.com/neuralvortex_ai/reel/DgCZbyVODBQ/`) + real 4-page PDFs in `site/guides/`

## 1. Free LLM API key (any ONE unlocks 365-day auto-scripting)
Set any of these in `.env` (and GitHub Repo Secrets for 24/7 laptop-OFF cloud runs):
1. **FreeLLMAPI / OmniRoute:** `LLM_BASE_URL=http://127.0.0.1:3001/v1` (or `:20128/v1`)
2. **OpenRouter Free / Groq Free:** `OPENROUTER_API_KEY=` or `GROQ_API_KEY=`
3. **Google Gemini:** Open https://aistudio.google.com/apikey → Create API key → set `GEMINI_API_KEY=`
Test: `python -c "from harmis.llm_router import generate; print(generate('Reply OK'))"`

## 2. YouTube upload (official API)
1. Open https://console.cloud.google.com and select (or create) your project.
2. Go to **APIs & Services → Library**, find **YouTube Data API v3**, and click Enable.
3. Go to **OAuth consent screen** and choose External. Add your own Gmail under **Test users**.
4. Go to **Credentials → Create OAuth client ID** and pick type **Desktop app**. Put the ID and secret in `.env`.
5. Run once: `python -c "from harmis.youtube_api import get_service; get_service()"`. The browser opens. **You** log in and click Allow. The token is saved to `secrets/`.
6. ⚠️ Until the API project passes Google's **audit**, uploaded videos stay locked as **Private**. Submit the audit form:
   https://support.google.com/youtube/contact/yt_api_form

## 3. Instagram auto-post + comment replies + keyword DM

### Option A: Official Graph API (fully automatic, code is ready)
1. In the Instagram app, go to Settings → **Switch to Professional account** (Creator).
2. Create a Facebook Page and link the Instagram account to it.
3. Go to https://developers.facebook.com, click **Create App**, choose type **Business**, and add the **Instagram** product.
4. Get these permissions: `instagram_basic, instagram_content_publish, instagram_manage_comments, instagram_manage_messages, pages_show_list, pages_read_engagement`.
5. In Graph API Explorer, generate a token, then exchange it for a **long-lived token** (60 days).
6. Add to `.env`:
   ```
   IG_USER_ID=1784xxxxxxxxxxx
   IG_ACCESS_TOKEN=EAAG...
   ```
7. Test it: `python -c "from harmis.instagram_api import me; print(me())"`

### Option B: ManyChat (easiest way to get the "Comment ANYTHING → DM" funnel)
ManyChat is an official Meta partner. The free plan includes comment-keyword auto-DM. Setup takes about 10 minutes and needs no code. The reference creator uses this same style.

> ❌ `instagrapi` / password login is NOT used. It breaks Instagram's terms and gets accounts banned.
> You can delete `INSTAGRAM_PASSWORD` from `.env`.

## 4. Daily commands (Studio Editorial 5/day Factory)
```powershell
cd "C:\GAMES\project harmis"
# 1) Plan 5 Editorial scripts + 4-page PDF guides + drops.json via multi-model LLM router
python -m harmis.daily plan
# 2) Render all planned Editorial videos + clean covers
python -m harmis.daily render
# 3) Schedule YouTube Shorts (5 peak IST slots) + publish due Instagram Reels
python -m harmis.daily publish
# Or run a single custom Editorial script:
python -m harmis.editorial output\<slug>\script.json
# Build 16:9 chaptered YouTube long-form compilation from Editorial Shorts:
python -m harmis.longform
# Comment bot (YouTube + Instagram official APIs):
python -m harmis.comment_bot
```

## 5. 24/7 Cloud + Local Automation (Works When Laptop Is OFF)
- **GitHub Actions (Cloud 365-day factory):** `.github/workflows/daily-factory.yml` (08:00 IST daily), `token-keepalive.yml` (every 10 days), `comment-bot.yml` (every 2 hours), `pages.yml` (free PDF Vault site).
- **Cloudflare Worker (24/7 IG Follow-Gated Auto-DM):** `ig-bot/src/worker.js` — replies publicly, checks `is_user_follow_business`, and auto-DMs the PDF guide once following.
- **Local Windows Task Scheduler Backup:** Already registered under `\Harmis\*` via `powershell -ExecutionPolicy Bypass -File tools\register_tasks.ps1`.

## 6. Monetization path
- Instagram: grow with the keyword-DM funnel → brand collabs (the reference creator puts a collab email in his bio) + affiliate links in DMs.
- YouTube: Shorts → YPP (1,000 subs + 10M Shorts views in 90 days) → ad revenue share.
- DM message `{link}` → put your own affiliate / referral / digital product link here.
- Only use real, verifiable offers. Fake "free" claims get the account flagged.

## 7. MS-Paint History Long-Form Factory (`harmis.paint_history`)
Automated 16:9 (1920×1080) faceless history explainer pipeline modeled after `@MackExplains7`, `@AxenCool`, and `@PastTense01` using **100% free APIs** (Pollinations text/image + AI Horde fallback + Playwright MS-Paint infographic diagrams + `edge-tts` narration + original copyright-free music ducking).

- **Module:** `harmis/paint_history/` (`topics.py`, `scriptwriter.py`, `art_engine.py`, `audio_engine.py`, `editor.py`, `pipeline.py`)
- **Topic Queue:** `paint_topics.txt` (auto-replenishes +15 viral topics whenever <8 unused remain; tracked in `paint_topics_used.txt`)
- **Outputs:** `output/paint_history/<YYYY-MM-DD>_<lang>_<slug>/` (`video.mp4`, `thumbnail.jpg`, `thumb_01..03.jpg`, `captions.srt`, `meta.json`)

### Commands
```powershell
cd "C:\GAMES\project harmis"
# Fast ~70s English preview (no upload)
python -m harmis.paint_history all --preview --no-upload --lang en

# Full 6-8 min English video + auto-scheduled YouTube upload (18:30 IST / 09:00 EST)
python -m harmis.paint_history all --lang en

# Switch to Hindi/Hinglish for any video
python -m harmis.paint_history all --lang hi --topic "How Did Ancient Humans Survive Freezing Ice Age Winters?"

# Step-by-step control
python -m harmis.paint_history plan --lang en
python -m harmis.paint_history render
python -m harmis.paint_history publish
```

### Auto-Publish Schedules
- **Local Windows Task Scheduler:** `\Harmis\Paint History LongForm` runs `run_paint_history.ps1` every **Mon / Wed / Fri at 11:00 AM** (3 long-form videos/week). Re-register via `powershell -ExecutionPolicy Bypass -File tools\register_tasks.ps1`.
- **Cloud 24/7 GitHub Actions:** `.github/workflows/paint-history-factory.yml` runs Mon / Wed / Fri at `11:00 IST` (05:30 UTC) + supports manual trigger (`workflow_dispatch`) with custom topic, `en`/`hi` language, `full`/`preview` mode, and upload toggle.
- **One-time YouTube OAuth (required before auto-upload works):**
  ```powershell
  python -c "from harmis.youtube_api import get_service; get_service()"
  ```
  Then copy the contents of `secrets/youtube_token.json` into GitHub repo secret `YOUTUBE_TOKEN_JSON` (along with `YOUTUBE_CLIENT_ID`, `YOUTUBE_CLIENT_SECRET`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`).
- **Optional Free Speed Boosts:** Add `POLLINATIONS_API_KEY` (from enter.pollinations.ai) or `HF_TOKEN` (Hugging Face free tier) to `.env` / GitHub Secrets to bypass the 45s per-IP free Pollinations image cooldown.

# Slot 06 (IN · `in1`) Setup Pack — NeuralVortex AI

- **Region / Timezone:** `IN` (`Asia/Kolkata`)
- **Daily Schedule (09:00, 12:30, 16:00, 19:00, 21:30 local):** **India High-Velocity (5 videos/day):** 5 Staggered Shorts + Instagram Trial Reels + 4-Page PDF Auto-DM
- **Skill Engine Stack:** `viral-reel-factory, video-shotcraft, motionmaxxing` (Short Style: `blueprint_keynote`, Look: `studio`)
- **Auto-DM Keyword:** `AI` (PDF Lead Magnet: `True`)

## 1. YouTube Channel Setup (15 Seconds — Official Flow)
1. Open [YouTube Account Switcher](https://www.youtube.com/account) inside the Chrome profile you want for **`in1`**.
2. Create/rename channel to **`NeuralVortex AI`** (Handles: `@neuralvortex_ai, @NeuralVortexHindi, @VortexAITools`).
3. Upload Branding in **YouTube Studio -> Customization -> Branding**:
   - Avatar: `avatar_800x800.png`
   - Banner: `banner_2560x1440.png`
4. Verify phone number in **YouTube Studio -> Settings -> Channel -> Feature eligibility** (unlocks custom thumbnails + videos >15 min).

## 2. Copy-Paste About Bio
```text
Mahange AI subscriptions band karo! Roz 5 practical, 100% verified FREE AI tools, automation workflows aur builder hacks — seedha 3-step blueprint + FREE PDF guide ke saath.

Comment the video keyword on Instagram @neuralvortex_ai to get the complete setup kit in your DM.
```

## 3. Channel Keywords
```text
free ai tools hindi, ai tools 2026 india, google ai studio free, notebooklm tutorial hindi, ai automation hindi, free coding tools students, neuralvortex ai, tech shorts hindi
```

## 4. Connect to Antigravity (Official OAuth — Never Expires)
```powershell
cd "C:\GAMES\project harmis"
# YouTube Official OAuth (opens Chrome once -> pick account -> click Allow):
python -m harmis.network auth in1

# Optional Instagram Professional Account Graph API (Trial Reels + Auto-DM):
python -m harmis.network auth-ig in1
```
Isolated token paths: `secrets/yt_in1_neuralvortex_ai.json` and `secrets/ig_in1_neuralvortex_ai.json`

## 5. Run Daily Wave (5 Videos)
```powershell
# Preview 1 short without uploading:
python -m harmis.network daily in1 --shorts-count 1 --preview --no-upload

# Full daily 5-video wave (scheduled across staggered regional peak slots):
python -m harmis.network daily in1
```

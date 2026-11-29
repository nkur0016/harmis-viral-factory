# Slot 13 (IN · `in8`) Setup Pack — AI Builder Playbook

- **Region / Timezone:** `IN` (`Asia/Kolkata`)
- **Daily Schedule (08:45, 12:15, 15:45, 19:00, 21:45 local):** **India High-Velocity (5 videos/day):** 5 Staggered Shorts + Instagram Trial Reels + 4-Page PDF Auto-DM
- **Skill Engine Stack:** `video-shotcraft, motionmaxxing, viral-reel-factory` (Short Style: `blueprint_keynote`, Look: `studio`)
- **Auto-DM Keyword:** `BUILD` (PDF Lead Magnet: `True`)

## 1. YouTube Channel Setup (15 Seconds — Official Flow)
1. Open [YouTube Account Switcher](https://www.youtube.com/account) inside the Chrome profile you want for **`in8`**.
2. Create/rename channel to **`AI Builder Playbook`** (Handles: `@AIBuilderPlaybookIN, @NoCodeBharatLab, @AutomateWithAI_IN`).
3. Upload Branding in **YouTube Studio -> Customization -> Branding**:
   - Avatar: `avatar_800x800.png`
   - Banner: `banner_2560x1440.png`
4. Verify phone number in **YouTube Studio -> Settings -> Channel -> Feature eligibility** (unlocks custom thumbnails + videos >15 min).

## 2. Copy-Paste About Bio
```text
Turn open-source GitHub repos and free AI APIs into real working apps, websites, and 24/7 automations.

Comment BUILD for step-by-step starter kits.
```

## 3. Channel Keywords
```text
no code ai app builder hindi, github open source ai tools, n8n automation hindi
```

## 4. Connect to Antigravity (Official OAuth — Never Expires)
```powershell
cd "C:\GAMES\project harmis"
# YouTube Official OAuth (opens Chrome once -> pick account -> click Allow):
python -m harmis.network auth in8

# Optional Instagram Professional Account Graph API (Trial Reels + Auto-DM):
python -m harmis.network auth-ig in8
```
Isolated token paths: `secrets/yt_in8_ai_builder_playbook.json` and `secrets/ig_in8_ai_builder_playbook.json`

## 5. Run Daily Wave (5 Videos)
```powershell
# Preview 1 short without uploading:
python -m harmis.network daily in8 --shorts-count 1 --preview --no-upload

# Full daily 5-video wave (scheduled across staggered regional peak slots):
python -m harmis.network daily in8
```

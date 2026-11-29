# Slot 11 (IN · `in6`) Setup Pack — Core Mind Hindi

- **Region / Timezone:** `IN` (`Asia/Kolkata`)
- **Daily Schedule (08:30, 12:00, 15:30, 18:45, 21:15 local):** **India High-Velocity (5 videos/day):** 5 Staggered Shorts + Instagram Trial Reels + 4-Page PDF Auto-DM
- **Skill Engine Stack:** `cinematic-film, motionmaxxing, viral-reel-factory` (Short Style: `editorial_alert`, Look: `wall`)
- **Auto-DM Keyword:** `MIND` (PDF Lead Magnet: `True`)

## 1. YouTube Channel Setup (15 Seconds — Official Flow)
1. Open [YouTube Account Switcher](https://www.youtube.com/account) inside the Chrome profile you want for **`in6`**.
2. Create/rename channel to **`Core Mind Hindi`** (Handles: `@CoreMindHindi, @MindDecodeIN, @DarkPsychBharat`).
3. Upload Branding in **YouTube Studio -> Customization -> Branding**:
   - Avatar: `avatar_800x800.png`
   - Banner: `banner_2560x1440.png`
4. Verify phone number in **YouTube Studio -> Settings -> Channel -> Feature eligibility** (unlocks custom thumbnails + videos >15 min).

## 2. Copy-Paste About Bio
```text
Core Mind Hindi decodes subtle psychological traps, negotiation tactics, and body language cues through high-retention 2D visual stories.

Comment MIND for our free Mind-Defense Playbook PDF.
```

## 3. Channel Keywords
```text
dark psychology hindi, human behavior facts, mind tricks hindi, 2d psychology explainer
```

## 4. Connect to Antigravity (Official OAuth — Never Expires)
```powershell
cd "C:\GAMES\project harmis"
# YouTube Official OAuth (opens Chrome once -> pick account -> click Allow):
python -m harmis.network auth in6

# Optional Instagram Professional Account Graph API (Trial Reels + Auto-DM):
python -m harmis.network auth-ig in6
```
Isolated token paths: `secrets/yt_darkpsych_hi.json` and `secrets/ig_darkpsych_hi.json`

## 5. Run Daily Wave (5 Videos)
```powershell
# Preview 1 short without uploading:
python -m harmis.network daily in6 --shorts-count 1 --preview --no-upload

# Full daily 5-video wave (scheduled across staggered regional peak slots):
python -m harmis.network daily in6
```

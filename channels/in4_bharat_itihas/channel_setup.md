# Slot 09 (IN · `in4`) Setup Pack — Bharat Itihas Lab

- **Region / Timezone:** `IN` (`Asia/Kolkata`)
- **Daily Schedule (09:15, 12:45, 16:15, 19:15, 21:45 local):** **India High-Velocity (5 videos/day):** 5 Staggered Shorts + Instagram Trial Reels + 4-Page PDF Auto-DM
- **Skill Engine Stack:** `cinematic-film, viral-reel-factory` (Short Style: `archival_slate`, Look: `slate`)
- **Auto-DM Keyword:** `HISTORY` (PDF Lead Magnet: `True`)

## 1. YouTube Channel Setup (15 Seconds — Official Flow)
1. Open [YouTube Account Switcher](https://www.youtube.com/account) inside the Chrome profile you want for **`in4`**.
2. Create/rename channel to **`Bharat Itihas Lab`** (Handles: `@BharatItihasLab, @AncientIndiaUnpacked, @ItihasChroniclesIN`).
3. Upload Branding in **YouTube Studio -> Customization -> Branding**:
   - Avatar: `avatar_800x800.png`
   - Banner: `banner_2560x1440.png`
4. Verify phone number in **YouTube Studio -> Settings -> Channel -> Feature eligibility** (unlocks custom thumbnails + videos >15 min).

## 2. Copy-Paste About Bio
```text
4,500 saal pehle Lothal mein world ka pehla tidal dockyard kaise bana? Kailasa Temple upar se neeche ek hi pahad kaat kar kaise tarasha gaya?

Bharat Itihas Lab verified archaeological evidence aur archival maps ke saath ancient India aur world history ke sabse hairaan kar dene wale chapters kholta hai.

Comment HISTORY for our free Illustrated Timeline PDF.
```

## 3. Channel Keywords
```text
ancient india history hindi, indus valley civilization, chola empire navy, indian architecture mysteries, lost civilizations hindi, history shorts hindi, bharat itihas lab, ancient engineering india
```

## 4. Connect to Antigravity (Official OAuth — Never Expires)
```powershell
cd "C:\GAMES\project harmis"
# YouTube Official OAuth (opens Chrome once -> pick account -> click Allow):
python -m harmis.network auth in4

# Optional Instagram Professional Account Graph API (Trial Reels + Auto-DM):
python -m harmis.network auth-ig in4
```
Isolated token paths: `secrets/yt_in4_bharat_itihas.json` and `secrets/ig_in4_bharat_itihas.json`

## 5. Run Daily Wave (5 Videos)
```powershell
# Preview 1 short without uploading:
python -m harmis.network daily in4 --shorts-count 1 --preview --no-upload

# Full daily 5-video wave (scheduled across staggered regional peak slots):
python -m harmis.network daily in4
```

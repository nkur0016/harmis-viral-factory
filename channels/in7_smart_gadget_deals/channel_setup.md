# Slot 12 (IN · `in7`) Setup Pack — Smart Gadget Lab

- **Region / Timezone:** `IN` (`Asia/Kolkata`)
- **Daily Schedule (10:15, 13:45, 17:15, 20:00, 22:30 local):** **India High-Velocity (5 videos/day):** 5 Staggered Shorts + Instagram Trial Reels + 4-Page PDF Auto-DM
- **Skill Engine Stack:** `video-shotcraft, motionmaxxing, viral-reel-factory` (Short Style: `blueprint_keynote`, Look: `studio`)
- **Auto-DM Keyword:** `DEAL` (PDF Lead Magnet: `True`)

## 1. YouTube Channel Setup (15 Seconds — Official Flow)
1. Open [YouTube Account Switcher](https://www.youtube.com/account) inside the Chrome profile you want for **`in7`**.
2. Create/rename channel to **`Smart Gadget Lab`** (Handles: `@SmartGadgetLabIN, @GadgetVerdictHindi, @TopTechFindsIN`).
3. Upload Branding in **YouTube Studio -> Customization -> Branding**:
   - Avatar: `avatar_800x800.png`
   - Banner: `banner_2560x1440.png`
4. Verify phone number in **YouTube Studio -> Settings -> Channel -> Feature eligibility** (unlocks custom thumbnails + videos >15 min).

## 2. Copy-Paste About Bio
```text
Smart Gadget Lab tests real everyday audio, grooming, and desk gadgets — Comment DEAL on any Short/Reel to get the exact verified Flipkart link in your DM within 5 seconds!
```

## 3. Channel Keywords
```text
best gadgets under 500 flipkart, bluetooth party speaker with mic, sonic electric toothbrush review hindi
```

## 4. Connect to Antigravity (Official OAuth — Never Expires)
```powershell
cd "C:\GAMES\project harmis"
# YouTube Official OAuth (opens Chrome once -> pick account -> click Allow):
python -m harmis.network auth in7

# Optional Instagram Professional Account Graph API (Trial Reels + Auto-DM):
python -m harmis.network auth-ig in7
```
Isolated token paths: `secrets/yt_in7_smart_gadget_deals.json` and `secrets/ig_in7_smart_gadget_deals.json`

## 5. Run Daily Wave (5 Videos)
```powershell
# Preview 1 short without uploading:
python -m harmis.network daily in7 --shorts-count 1 --preview --no-upload

# Full daily 5-video wave (scheduled across staggered regional peak slots):
python -m harmis.network daily in7
```

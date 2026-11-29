# Slot 04 (US · `us4`) Setup Pack — Abyss & Cosmos

- **Region / Timezone:** `US` (`America/New_York`)
- **Daily Schedule (09:30, 12:30, 14:00, 17:30, 21:00 local):** **US Hybrid (5 videos/day):** 1 Flagship Long-Form (10 min) + 4 Staggered Shorts/Reels
- **Skill Engine Stack:** `cinematic-film, 3dviz-pro-max` (Short Style: `cosmos_3d`, Look: `night`)
- **Auto-DM Keyword:** `COSMOS` (PDF Lead Magnet: `False`)

## 1. YouTube Channel Setup (15 Seconds — Official Flow)
1. Open [YouTube Account Switcher](https://www.youtube.com/account) inside the Chrome profile you want for **`us4`**.
2. Create/rename channel to **`Abyss & Cosmos`** (Handles: `@AbyssAndCosmos, @ExtremePhysicsDocs, @DeepAbyssCosmos`).
3. Upload Branding in **YouTube Studio -> Customization -> Branding**:
   - Avatar: `avatar_800x800.png`
   - Banner: `banner_2560x1440.png`
4. Verify phone number in **YouTube Studio -> Settings -> Channel -> Feature eligibility** (unlocks custom thumbnails + videos >15 min).

## 2. Copy-Paste About Bio
```text
11,000 meters beneath the Pacific, water crushes steel like paper — yet fragile translucent creatures glide through the pitch dark completely unharmed. 400 kilometers above Earth, a speck of paint hits with the force of a cannonball.

Abyss & Cosmos explores nature's most extreme frontiers using real telemetry and 3D physics.

New expedition documentary + 4 extreme physics shorts every day.
```

## 3. Channel Keywords
```text
deep ocean documentary, space survival science, mariana trench explained, extreme physics, earth science mysteries, cosmos explainer, what happens if science, astronomy and oceanography
```

## 4. Connect to Antigravity (Official OAuth — Never Expires)
```powershell
cd "C:\GAMES\project harmis"
# YouTube Official OAuth (opens Chrome once -> pick account -> click Allow):
python -m harmis.network auth us4

# Optional Instagram Professional Account Graph API (Trial Reels + Auto-DM):
python -m harmis.network auth-ig us4
```
Isolated token paths: `secrets/yt_ch4_abyss_cosmos.json` and `secrets/ig_ch4_abyss_cosmos.json`

## 5. Run Daily Wave (5 Videos)
```powershell
# Preview 1 short without uploading:
python -m harmis.network daily us4 --shorts-count 1 --preview --no-upload

# Full daily 5-video wave (scheduled across staggered regional peak slots):
python -m harmis.network daily us4
```

# Slot 15 (US · `us7`) Setup Pack — Autonomous Leverage

- **Region / Timezone:** `US` (`America/New_York`)
- **Daily Schedule (09:15, 12:15, 15:00, 18:15, 21:15 local):** **US Hybrid (5 videos/day):** 1 Flagship Long-Form (10 min) + 4 Staggered Shorts/Reels
- **Skill Engine Stack:** `motionmaxxing, video-shotcraft, cinematic-film` (Short Style: `motionmaxxing_shotcraft`, Look: `charcoal`)
- **Auto-DM Keyword:** `SYSTEM` (PDF Lead Magnet: `True`)

## 1. YouTube Channel Setup (15 Seconds — Official Flow)
1. Open [YouTube Account Switcher](https://www.youtube.com/account) inside the Chrome profile you want for **`us7`**.
2. Create/rename channel to **`Autonomous Leverage`** (Handles: `@AutonomousLeverageHQ, @OnePersonSystems, @AILeverageCasebook`).
3. Upload Branding in **YouTube Studio -> Customization -> Branding**:
   - Avatar: `avatar_800x800.png`
   - Banner: `banner_2560x1440.png`
4. Verify phone number in **YouTube Studio -> Settings -> Channel -> Feature eligibility** (unlocks custom thumbnails + videos >15 min).

## 2. Copy-Paste About Bio
```text
How tiny teams and solo engineers use open-source AI, edge compute, and smart distribution to outperform 50-person agencies.

Comment SYSTEM for architecture blueprints.
```

## 3. Channel Keywords
```text
ai automation systems, one person business architecture, micro saas economics
```

## 4. Connect to Antigravity (Official OAuth — Never Expires)
```powershell
cd "C:\GAMES\project harmis"
# YouTube Official OAuth (opens Chrome once -> pick account -> click Allow):
python -m harmis.network auth us7

# Optional Instagram Professional Account Graph API (Trial Reels + Auto-DM):
python -m harmis.network auth-ig us7
```
Isolated token paths: `secrets/yt_ch7_autonomous_wealth.json` and `secrets/ig_ch7_autonomous_wealth.json`

## 5. Run Daily Wave (5 Videos)
```powershell
# Preview 1 short without uploading:
python -m harmis.network daily us7 --shorts-count 1 --preview --no-upload

# Full daily 5-video wave (scheduled across staggered regional peak slots):
python -m harmis.network daily us7
```

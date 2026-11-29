# Slot 03 (US · `us3`) Setup Pack — Blueprint Unpacked

- **Region / Timezone:** `US` (`America/New_York`)
- **Daily Schedule (09:00, 12:00, 13:30, 17:00, 20:30 local):** **US Hybrid (5 videos/day):** 1 Flagship Long-Form (10 min) + 4 Staggered Shorts/Reels
- **Skill Engine Stack:** `cinematic-film, 3dviz-pro-max` (Short Style: `blueprint_3d`, Look: `blueprint`)
- **Auto-DM Keyword:** `BLUEPRINT` (PDF Lead Magnet: `False`)

## 1. YouTube Channel Setup (15 Seconds — Official Flow)
1. Open [YouTube Account Switcher](https://www.youtube.com/account) inside the Chrome profile you want for **`us3`**.
2. Create/rename channel to **`Blueprint Unpacked`** (Handles: `@BlueprintUnpacked, @EngineeringUnpackedHQ, @MegaBlueprintDocs`).
3. Upload Branding in **YouTube Studio -> Customization -> Branding**:
   - Avatar: `avatar_800x800.png`
   - Banner: `banner_2560x1440.png`
4. Verify phone number in **YouTube Studio -> Settings -> Channel -> Feature eligibility** (unlocks custom thumbnails + videos >15 min).

## 2. Copy-Paste About Bio
```text
Why does 2,000-year-old Roman sea concrete get STRONGER when saltwater cracks it, while modern bridges crumble in 50 years? How did medieval builders lift 40-ton cathedral stones with zero engines?

Blueprint Unpacked strips down the world's greatest engineering triumphs — and catastrophic failures — directly on a live 3D drafting grid.

New engineering breakdown + 4 mechanism shorts every day.
```

## 3. Channel Keywords
```text
engineering documentary, ancient engineering, how things work, blueprint explainer, architecture physics, structural failure analysis, megastructures explained, science and engineering
```

## 4. Connect to Antigravity (Official OAuth — Never Expires)
```powershell
cd "C:\GAMES\project harmis"
# YouTube Official OAuth (opens Chrome once -> pick account -> click Allow):
python -m harmis.network auth us3

# Optional Instagram Professional Account Graph API (Trial Reels + Auto-DM):
python -m harmis.network auth-ig us3
```
Isolated token paths: `secrets/yt_ch3_deep_blueprint.json` and `secrets/ig_ch3_deep_blueprint.json`

## 5. Run Daily Wave (5 Videos)
```powershell
# Preview 1 short without uploading:
python -m harmis.network daily us3 --shorts-count 1 --preview --no-upload

# Full daily 5-video wave (scheduled across staggered regional peak slots):
python -m harmis.network daily us3
```

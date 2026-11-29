# Slot 01 (US · `us1`) Setup Pack — Ancient Human Lab

- **Region / Timezone:** `US` (`America/New_York`)
- **Daily Schedule (08:00, 11:00, 12:30, 16:00, 19:30 local):** **US Hybrid (5 videos/day):** 1 Flagship Long-Form (10 min) + 4 Staggered Shorts/Reels
- **Skill Engine Stack:** `cinematic-film, 3dviz-pro-max` (Short Style: `paper_3d`, Look: `paper`)
- **Auto-DM Keyword:** `BODY` (PDF Lead Magnet: `False`)

## 1. YouTube Channel Setup (15 Seconds — Official Flow)
1. Open [YouTube Account Switcher](https://www.youtube.com/account) inside the Chrome profile you want for **`us1`**.
2. Create/rename channel to **`Ancient Human Lab`** (Handles: `@AncientHumanLab, @PrehistoricBodyLab, @HumanOriginLab`).
3. Upload Branding in **YouTube Studio -> Customization -> Branding**:
   - Avatar: `avatar_800x800.png`
   - Banner: `banner_2560x1440.png`
4. Verify phone number in **YouTube Studio -> Settings -> Channel -> Feature eligibility** (unlocks custom thumbnails + videos >15 min).

## 2. Copy-Paste About Bio
```text
Why did Stone-Age humans have straighter teeth than we do — without a single toothbrush? Why did we lose our fur, shrink our jaws, and outlast every other human species on Earth?

Ancient Human Lab breaks down 300,000 years of human biology through deeply researched, 3D & archival visual documentaries.

New deep-dive episode + 4 rapid biology breakthroughs every single day.
```

## 3. Channel Keywords
```text
human evolution documentary, ancient human biology, prehistoric survival, why ancient humans, evolutionary medicine explained, paleoanthropology, interactive science explainer, human body mysteries
```

## 4. Connect to Antigravity (Official OAuth — Never Expires)
```powershell
cd "C:\GAMES\project harmis"
# YouTube Official OAuth (opens Chrome once -> pick account -> click Allow):
python -m harmis.network auth us1

# Optional Instagram Professional Account Graph API (Trial Reels + Auto-DM):
python -m harmis.network auth-ig us1
```
Isolated token paths: `secrets/yt_ch1_ancient_body.json` and `secrets/ig_ch1_ancient_body.json`

## 5. Run Daily Wave (5 Videos)
```powershell
# Preview 1 short without uploading:
python -m harmis.network daily us1 --shorts-count 1 --preview --no-upload

# Full daily 5-video wave (scheduled across staggered regional peak slots):
python -m harmis.network daily us1
```

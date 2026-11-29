# Slot 14 (US · `us6`) Setup Pack — Mind Forensics

- **Region / Timezone:** `US` (`America/New_York`)
- **Daily Schedule (08:15, 11:15, 13:45, 17:15, 20:15 local):** **US Hybrid (5 videos/day):** 1 Flagship Long-Form (10 min) + 4 Staggered Shorts/Reels
- **Skill Engine Stack:** `cinematic-film, motionmaxxing` (Short Style: `evidence_board`, Look: `wall`)
- **Auto-DM Keyword:** `PSYCH` (PDF Lead Magnet: `True`)

## 1. YouTube Channel Setup (15 Seconds — Official Flow)
1. Open [YouTube Account Switcher](https://www.youtube.com/account) inside the Chrome profile you want for **`us6`**.
2. Create/rename channel to **`Mind Forensics`** (Handles: `@MindForensicsHQ, @DarkPsychDecoded, @BehavioralLabUS`).
3. Upload Branding in **YouTube Studio -> Customization -> Branding**:
   - Avatar: `avatar_800x800.png`
   - Banner: `banner_2560x1440.png`
4. Verify phone number in **YouTube Studio -> Settings -> Channel -> Feature eligibility** (unlocks custom thumbnails + videos >15 min).

## 2. Copy-Paste About Bio
```text
Mind Forensics visualizes the hidden psychological levers behind persuasion, status games, and everyday decisions.

New animated breakdown daily.
```

## 3. Channel Keywords
```text
dark psychology animated, cognitive biases explained, persuasion tactics 2d explainer
```

## 4. Connect to Antigravity (Official OAuth — Never Expires)
```powershell
cd "C:\GAMES\project harmis"
# YouTube Official OAuth (opens Chrome once -> pick account -> click Allow):
python -m harmis.network auth us6

# Optional Instagram Professional Account Graph API (Trial Reels + Auto-DM):
python -m harmis.network auth-ig us6
```
Isolated token paths: `secrets/yt_darkpsych_en.json` and `secrets/ig_darkpsych_en.json`

## 5. Run Daily Wave (5 Videos)
```powershell
# Preview 1 short without uploading:
python -m harmis.network daily us6 --shorts-count 1 --preview --no-upload

# Full daily 5-video wave (scheduled across staggered regional peak slots):
python -m harmis.network daily us6
```

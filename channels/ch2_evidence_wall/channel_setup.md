# Slot 02 (US · `us2`) Setup Pack — The Evidence Wall

- **Region / Timezone:** `US` (`America/New_York`)
- **Daily Schedule (08:30, 11:30, 13:00, 16:30, 20:00 local):** **US Hybrid (5 videos/day):** 1 Flagship Long-Form (12 min) + 4 Staggered Shorts/Reels
- **Skill Engine Stack:** `cinematic-film, motionmaxxing` (Short Style: `evidence_board`, Look: `wall`)
- **Auto-DM Keyword:** `FILES` (PDF Lead Magnet: `False`)

## 1. YouTube Channel Setup (15 Seconds — Official Flow)
1. Open [YouTube Account Switcher](https://www.youtube.com/account) inside the Chrome profile you want for **`us2`**.
2. Create/rename channel to **`The Evidence Wall`** (Handles: `@TheEvidenceWallDocs, @CaseboardHistory, @RedStringArchive`).
3. Upload Branding in **YouTube Studio -> Customization -> Branding**:
   - Avatar: `avatar_800x800.png`
   - Banner: `banner_2560x1440.png`
4. Verify phone number in **YouTube Studio -> Settings -> Channel -> Feature eligibility** (unlocks custom thumbnails + videos >15 min).

## 2. Copy-Paste About Bio
```text
One misprinted map. One forgotten ledger line. One telegram sent ten minutes too late.

The Evidence Wall pins real archival documents, verified historical records, and forensic timelines onto one continuous investigation board — connecting the exact clues that changed history forever.

New investigative documentary + 4 rapid casefiles every day.
```

## 3. Channel Keywords
```text
historical documentary, evidence board explainer, real life mysteries, archival investigation, untold history, vox style documentary, historical turning points, investigative storytelling
```

## 4. Connect to Antigravity (Official OAuth — Never Expires)
```powershell
cd "C:\GAMES\project harmis"
# YouTube Official OAuth (opens Chrome once -> pick account -> click Allow):
python -m harmis.network auth us2

# Optional Instagram Professional Account Graph API (Trial Reels + Auto-DM):
python -m harmis.network auth-ig us2
```
Isolated token paths: `secrets/yt_ch2_evidence_wall.json` and `secrets/ig_ch2_evidence_wall.json`

## 5. Run Daily Wave (5 Videos)
```powershell
# Preview 1 short without uploading:
python -m harmis.network daily us2 --shorts-count 1 --preview --no-upload

# Full daily 5-video wave (scheduled across staggered regional peak slots):
python -m harmis.network daily us2
```

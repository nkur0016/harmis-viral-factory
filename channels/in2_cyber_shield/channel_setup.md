# Slot 07 (IN · `in2`) Setup Pack — Cyber Shield India

- **Region / Timezone:** `IN` (`Asia/Kolkata`)
- **Daily Schedule (09:30, 13:00, 16:30, 19:30, 22:00 local):** **India High-Velocity (5 videos/day):** 5 Staggered Shorts + Instagram Trial Reels + 4-Page PDF Auto-DM
- **Skill Engine Stack:** `viral-reel-factory, cinematic-film` (Short Style: `editorial_alert`, Look: `wall`)
- **Auto-DM Keyword:** `SAFE` (PDF Lead Magnet: `True`)

## 1. YouTube Channel Setup (15 Seconds — Official Flow)
1. Open [YouTube Account Switcher](https://www.youtube.com/account) inside the Chrome profile you want for **`in2`**.
2. Create/rename channel to **`Cyber Shield India`** (Handles: `@CyberShieldIN, @DigitalSurakshaLab, @ScamAlertHinglish`).
3. Upload Branding in **YouTube Studio -> Customization -> Branding**:
   - Avatar: `avatar_800x800.png`
   - Banner: `banner_2560x1440.png`
4. Verify phone number in **YouTube Studio -> Settings -> Channel -> Feature eligibility** (unlocks custom thumbnails + videos >15 min).

## 2. Copy-Paste About Bio
```text
Aaj ke digital India mein ek galat click ya fake AI voice call aapki poori savings uda sakta hai.

Cyber Shield India roz 5 crisp, verified safety alerts aur step-by-step phone protection guides share karta hai — taaki aap aur aapki family 100% safe rahein.

Comment SAFE for our free Family Cyber Safety Checklist PDF.
```

## 3. Channel Keywords
```text
upi scam alert india, cyber safety hindi, ai voice scam, digital arrest fraud awareness, whatsapp privacy settings, online fraud se kaise bache, phone security hindi, cyber shield india
```

## 4. Connect to Antigravity (Official OAuth — Never Expires)
```powershell
cd "C:\GAMES\project harmis"
# YouTube Official OAuth (opens Chrome once -> pick account -> click Allow):
python -m harmis.network auth in2

# Optional Instagram Professional Account Graph API (Trial Reels + Auto-DM):
python -m harmis.network auth-ig in2
```
Isolated token paths: `secrets/yt_in2_cyber_shield.json` and `secrets/ig_in2_cyber_shield.json`

## 5. Run Daily Wave (5 Videos)
```powershell
# Preview 1 short without uploading:
python -m harmis.network daily in2 --shorts-count 1 --preview --no-upload

# Full daily 5-video wave (scheduled across staggered regional peak slots):
python -m harmis.network daily in2
```

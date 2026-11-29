# Slot 08 (IN · `in3`) Setup Pack — Paisa Blueprint

- **Region / Timezone:** `IN` (`Asia/Kolkata`)
- **Daily Schedule (10:00, 13:30, 17:00, 19:30, 22:00 local):** **India High-Velocity (5 videos/day):** 5 Staggered Shorts + Instagram Trial Reels + 4-Page PDF Auto-DM
- **Skill Engine Stack:** `motionmaxxing, cinematic-film, viral-reel-factory` (Short Style: `motionmaxxing_biz`, Look: `paper`)
- **Auto-DM Keyword:** `CASE` (PDF Lead Magnet: `True`)

## 1. YouTube Channel Setup (15 Seconds — Official Flow)
1. Open [YouTube Account Switcher](https://www.youtube.com/account) inside the Chrome profile you want for **`in3`**.
2. Create/rename channel to **`Paisa Blueprint`** (Handles: `@PaisaBlueprintIN, @BharatBizCasebook, @BrandMechanicsIN`).
3. Upload Branding in **YouTube Studio -> Customization -> Branding**:
   - Avatar: `avatar_800x800.png`
   - Banner: `banner_2560x1440.png`
4. Verify phone number in **YouTube Studio -> Settings -> Channel -> Feature eligibility** (unlocks custom thumbnails + videos >15 min).

## 2. Copy-Paste About Bio
```text
Amul ₹2 ke margin pe ₹80,000 crore empire kaise bana? DMart bina ads ke sabse sasta kaise bechta hai? Zomato aur Blinkit ka 10-minute dark-store math kya hai?

Paisa Blueprint roz 5 data-backed Indian & Global business case studies break down karta hai — pure educational strategy, zero hype.

Comment CASE for our free Business Model Teardown PDF.
```

## 3. Channel Keywords
```text
indian business case study hindi, startup strategy india, how brands make money, marketing psychology hindi, economics explained india, paisa blueprint, business shorts hindi, d2c brand breakdown
```

## 4. Connect to Antigravity (Official OAuth — Never Expires)
```powershell
cd "C:\GAMES\project harmis"
# YouTube Official OAuth (opens Chrome once -> pick account -> click Allow):
python -m harmis.network auth in3

# Optional Instagram Professional Account Graph API (Trial Reels + Auto-DM):
python -m harmis.network auth-ig in3
```
Isolated token paths: `secrets/yt_in3_paisa_blueprint.json` and `secrets/ig_in3_paisa_blueprint.json`

## 5. Run Daily Wave (5 Videos)
```powershell
# Preview 1 short without uploading:
python -m harmis.network daily in3 --shorts-count 1 --preview --no-upload

# Full daily 5-video wave (scheduled across staggered regional peak slots):
python -m harmis.network daily in3
```

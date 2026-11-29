# Slot 10 (IN · `in5`) Setup Pack — 3D Vigyan Lab

- **Region / Timezone:** `IN` (`Asia/Kolkata`)
- **Daily Schedule (09:45, 13:15, 16:45, 19:45, 22:15 local):** **India High-Velocity (5 videos/day):** 5 Staggered Shorts + Instagram Trial Reels + 4-Page PDF Auto-DM
- **Skill Engine Stack:** `3dviz-pro-max, cinematic-film, motionmaxxing` (Short Style: `vigyan_3d`, Look: `blueprint`)
- **Auto-DM Keyword:** `3D` (PDF Lead Magnet: `True`)

## 1. YouTube Channel Setup (15 Seconds — Official Flow)
1. Open [YouTube Account Switcher](https://www.youtube.com/account) inside the Chrome profile you want for **`in5`**.
2. Create/rename channel to **`3D Vigyan Lab`** (Handles: `@3DVigyanLab, @Science3DHindi, @HowItWorks3DIN`).
3. Upload Branding in **YouTube Studio -> Customization -> Branding**:
   - Avatar: `avatar_800x800.png`
   - Banner: `banner_2560x1440.png`
4. Verify phone number in **YouTube Studio -> Settings -> Channel -> Feature eligibility** (unlocks custom thumbnails + videos >15 min).

## 2. Copy-Paste About Bio
```text
Aeroplane ka engine hawa ko 1,000 km/h speed par kaise dhakelta hai? Submarine samundar ke neeche bina pichke kaise tairti hai? Dil ek din mein 1 lakh baar kaise dhadakta hai?

3D Vigyan Lab har roz 5 visual 3D science & engineering explainers lata hai — simple Hinglish mein.

Comment 3D for our free Visual Science Cheat-Sheet PDF.
```

## 3. Channel Keywords
```text
3d science animation hindi, how things work hindi, space facts hindi, human body 3d explained, engineering physics hindi, science shorts hindi, 3d vigyan lab, curious science hindi
```

## 4. Connect to Antigravity (Official OAuth — Never Expires)
```powershell
cd "C:\GAMES\project harmis"
# YouTube Official OAuth (opens Chrome once -> pick account -> click Allow):
python -m harmis.network auth in5

# Optional Instagram Professional Account Graph API (Trial Reels + Auto-DM):
python -m harmis.network auth-ig in5
```
Isolated token paths: `secrets/yt_in5_3d_vigyan.json` and `secrets/ig_in5_3d_vigyan.json`

## 5. Run Daily Wave (5 Videos)
```powershell
# Preview 1 short without uploading:
python -m harmis.network daily in5 --shorts-count 1 --preview --no-upload

# Full daily 5-video wave (scheduled across staggered regional peak slots):
python -m harmis.network daily in5
```
